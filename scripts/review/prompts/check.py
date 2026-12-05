"""Check a rendered reviewer prompt against the review contract (#8430 Part R2 item 1).

The contract (``docs/epics/fresh-build-review-contracts.md``, principle 4 and "The review attempt
manifest (r4)") is about **which documents** a reviewer receives: never the writer's prompt,
reasoning or self-assessment, no earlier edition, no other module's content, and nothing that the
attempt manifest does not name and hash. So this checker proves deterministic facts about documents
and never scans the text of a pinned input for leaks:

1. **Manifest and pin eligibility** (``eligibility.pin_refusals``): the manifest matches its schema (every
   required input is pinned); every pinned file is an input the contract
   lists for this manifest kind, at this module's own path for the current build. A v1 or archive
   path, another module's file, a writer file or a superseded snapshot is refused by a named code
   before anything is read. For schema-2 plan reviews, eligibility also compares the addressed shared
   context with the current tree and its provisional validation report.
2. **Exact render**: every pin's sha256 is verified, then the prompt is rendered again from the
   manifest through the same ``render.py`` path. The prompt file must equal that render byte for byte
   (and its ``.sha256`` sidecar its hash), so no appended or altered text, no fence trick, and no read
   of an unpinned file can pass.
3. **Template lint**: what the *templates* say. The renderer serves only the fixed set of ``*.md.j2``
   files of the prompts directory (a template cannot ``include``, ``import`` or ``extend`` anything
   else, and the lint refuses those tags in any case), and records the sha256 of each template it
   used beside the pinned files it read. Every ``*.md.j2`` is linted, and so is a render of the
   template in use with every pinned datum replaced by a sentinel (template-produced text only). The
   lint refuses another module's slug, a v1 path, writer or earlier-edition wording, unresolved
   placeholders and an unclosed fence. Pinned data is never text-scanned: a rebuilt lesson legitimately
   shares text with its earlier edition, and lesson content may use an English word that is also a
   module slug; neither is a contract violation.

Beyond the pins the checker reads the module manifest (for the level's slugs) and the templates, and
lists them as ``verifier_reads``; they never reach the rendered prompt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jinja2
import yaml

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from lu_machinery.review.render_contract import ReviewContractError, check_rules_dependency

from scripts.build.fresh.manifest import pinned_entries
from scripts.review.prompts.eligibility import pin_refusals
from scripts.review.prompts.render import RenderError, render, resolve_template_name

#: Jinja statements that make a template read another file; none is allowed in any template.
EXTERNAL_READ_NODES: tuple[type[jinja2.nodes.Node], ...] = (
    jinja2.nodes.Include,
    jinja2.nodes.Import,
    jinja2.nodes.FromImport,
    jinja2.nodes.Extends,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
PROMPTS_DIR = Path(__file__).resolve().parent

FORBIDDEN_V1_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"curriculum/l2-uk-en/(?:[a-c][1-2]|[a-z0-9]+)-v1/"),
    re.compile(r"curriculum/l2-uk-en/[a-c][1-2]/"),
    re.compile(r"curriculum/l2-uk-en/plans\b"),
    re.compile(r"\b(?:[a-c][1-2]|[a-z][0-9])-v1/"),
    re.compile(r"(?:^|[\s/])-v1/"),
    re.compile(r"(?<!lesson-)plans/(?:[a-c][1-2]|[a-z0-9]+)/"),
    re.compile(r"(?<!lesson-)plans/"),
    re.compile(r"lesson-plans/[^/\s]+-v1(?:/|\b)"),
)

WRITER_LEAKAGE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:lesson|recap|draft)?\s*writer prompt\b", re.IGNORECASE),
    re.compile(r"\bprompt for (?:the\s+)?(?:writer|author)\b", re.IGNORECASE),
    re.compile(r"\byou are (?:the|a)\s+(?:lesson\s+|recap\s+)?(?:writer|author)\b", re.IGNORECASE),
    re.compile(r"\bas (?:the|a)\s+(?:lesson\s+|recap\s+)?(?:writer|author)\b", re.IGNORECASE),
    re.compile(
        r"\b(?:writer|author)(?:'s)?\s+(?:prompt|instruction|direction|guidance|notes?|reasoning|reflection|assessment|self-assessment|critique|evaluation)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:instructions?|directions?|guidance|notes?)\s+for\s+(?:the\s+)?(?:writer|author)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bwriter\s+(?:direction|guidance|task|role|persona)\b", re.IGNORECASE),
    re.compile(r"\blesson-draft-v1\b"),
    re.compile(r"\bself[-_\s]*(?:assessment|evaluation|critique|check|reflection)\b", re.IGNORECASE),
    re.compile(r"\bwriter_assessment\b", re.IGNORECASE),
    re.compile(r"\bnotes?\s+to\s+(?:the\s+)?reviewer\b", re.IGNORECASE),
)

#: A first review's template must not talk of an earlier edition; a re-review's names its diff and findings.
EARLIER_EDITION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bearlier edition\b", re.IGNORECASE),
    re.compile(r"\bprevious edition\b", re.IGNORECASE),
    re.compile(r"\bearlier draft\b", re.IGNORECASE),
    re.compile(r"\bprevious draft\b", re.IGNORECASE),
    re.compile(r"\bdiff from previous attempt\b", re.IGNORECASE),
    re.compile(r"\bprevious findings\b", re.IGNORECASE),
    re.compile(r"\bearlier\s+(?:full\s+)?lesson\s+bytes\b", re.IGNORECASE),
    re.compile(r"\bearlier\s+(?:full\s+)?edition\s+bytes\b", re.IGNORECASE),
    re.compile(r"\bprevious\s+(?:full\s+)?lesson\s+bytes\b", re.IGNORECASE),
)

REREVIEW_FULL_EDITION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bearlier edition of (?:the|this) lesson\b", re.IGNORECASE),
    re.compile(r"\bprevious edition of (?:the|this) lesson\b", re.IGNORECASE),
    re.compile(r"\bfull text of previous edition\b", re.IGNORECASE),
    re.compile(r"\bearlier draft of (?:the|this) lesson\b", re.IGNORECASE),
    re.compile(r"\bprevious draft of (?:the|this) lesson\b", re.IGNORECASE),
    re.compile(r"\bearlier\s+(?:full\s+)?lesson\s+bytes\b", re.IGNORECASE),
)

PLACEHOLDER_MARKERS: tuple[str, ...] = (
    "<TODO>",
    "[TODO]",
    "TODO:",
    "<MISSING>",
    "__PLACEHOLDER__",
)

#: One-word module slugs (across the level lists of ``curriculum.yaml``) that are also ordinary English words
#: the authored templates use as prose. They are the only slugs a template may contain; a test keeps this
#: set equal to the collisions the shipped templates really have. Pinned data is never scanned, so it
#: needs no such exemption.
TEMPLATE_PROSE_SLUGS: frozenset[str] = frozenset({"comparison", "euphony", "review", "surzhyk"})

#: A module locator: the level directory of a plan, evidence pack, scope sidecar or built page, then the slug.
MODULE_LOCATOR = re.compile(
    r"(?:lesson-plans|_scope|evidence|site/src/content/docs)/(?:[a-z0-9]+-)?[a-z0-9]+/(?P<slug>[A-Za-z0-9][A-Za-z0-9-]*)"
)
#: The module manifest the level-wide slug list comes from (a verifier read, never a reviewer input).
MODULE_MANIFEST = "curriculum/l2-uk-en/curriculum.yaml"
FENCE_OPEN = re.compile(r"^ {0,3}(?P<fence>`{3,})[^`]*$")
JINJA_TAG = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.DOTALL)

#: Top-level keys that mark a fenced block as a return schema: a review (plan, lesson, re-review) names its
#: ids under ``attempt``; a settle names them at the top level.
RETURN_SCHEMA_KEYS = ("review_schema", "settle_schema", "lexical_schema")
#: A plain (unfenced) ``attempt`` key line and its indented continuation — the fallback for a prompt that has
#: no fenced return schema (a hand-written or custom prompt).
ATTEMPT_ENTRY = re.compile(r"""(?m)^["']?attempt["']?[ \t]*:[^\n]*\n?(?:^[ \t]+\S[^\n]*\n?)*""")
#: Any mention of an id key. ``previous_attempt_id`` names an earlier attempt and is not one of this
#: attempt's ids.
ID_KEY_MENTION = re.compile(r"(?<![A-Za-z0-9_])(?:review_id|attempt_id)(?![A-Za-z0-9_])")


class AttemptIdsUnreadableError(ValueError):
    """A prompt names ``review_id``/``attempt_id`` but they cannot be read unambiguously (#8996)."""


def _ids_from(mapping: object, where: str) -> tuple[str, str]:
    if not isinstance(mapping, dict):
        raise AttemptIdsUnreadableError(f"{where} is not a mapping")
    ids: list[str] = []
    for key in ("review_id", "attempt_id"):
        value = mapping.get(key)
        if value is None or isinstance(value, (dict, list)) or not str(value).strip():
            raise AttemptIdsUnreadableError(f"{where} has no readable {key}")
        ids.append(str(value))
    return ids[0], ids[1]


def _return_schemas(prompt_text: str) -> list[dict[str, Any]]:
    """Every fenced YAML block that is a return schema, each parsed as a whole YAML document.

    Parsing the whole block — not a line pattern — reads every YAML spelling (explicit ``? key`` entries,
    flow or block style, any quoting, uniform indentation). A block that names a schema key but is not valid
    YAML is refused, never skipped. A rendered prompt has exactly one (a re-review pins only the earlier
    attempt's checks and findings, not its return schema); a prompt with several is judged in
    ``parse_attempt_ids``.
    """
    schemas: list[dict[str, Any]] = []
    for _, _, language, body in _fenced_blocks(prompt_text):
        if language not in {"yaml", "yml"}:
            continue
        try:
            loaded = yaml.safe_load(body)
        except yaml.YAMLError as err:
            if any(key in body for key in RETURN_SCHEMA_KEYS):
                raise AttemptIdsUnreadableError(f"a fenced return schema is not valid YAML: {err}") from err
            continue
        if isinstance(loaded, dict) and any(key in loaded for key in RETURN_SCHEMA_KEYS):
            schemas.append(_load_id_document(body))
    return schemas


def _load_id_document(body: str) -> Any:
    """Refuse duplicate declarations, non-scalar ids and conflicting ids throughout the YAML graph.

    Walking the nodes also visits anchored mappings and merge-key values, including
    declarations that a later key would override when the document is loaded.
    """
    pending = [yaml.compose(body)]
    visited: set[int] = set()
    id_values: dict[str, set[str]] = {"review_id": set(), "attempt_id": set()}
    while pending:
        node = pending.pop()
        if node is None or id(node) in visited:
            continue
        visited.add(id(node))
        if isinstance(node, yaml.nodes.MappingNode):
            seen: set[str] = set()
            for key, value in node.value:
                if isinstance(key, yaml.nodes.ScalarNode) and key.value in {"attempt", "review_id", "attempt_id"}:
                    if key.value in seen:
                        raise AttemptIdsUnreadableError(f"duplicate {key.value} declaration")
                    seen.add(key.value)
                    if key.value in id_values:
                        if not isinstance(value, yaml.nodes.ScalarNode):
                            raise AttemptIdsUnreadableError(f"non_scalar_attempt_id: {key.value} must be a scalar")
                        id_values[key.value].add(value.value)
                        if len(id_values[key.value]) > 1:
                            raise AttemptIdsUnreadableError(f"conflicting {key.value} declarations")
                pending.append(value)
        elif isinstance(node, yaml.nodes.SequenceNode):
            pending.extend(node.value)
    return yaml.safe_load(body)


def _fenced_blocks(prompt_text: str) -> list[tuple[int, int, str, str]]:
    """Top-level Markdown fences only: nested schema examples remain pinned data."""
    blocks = []
    opening = None
    offset = 0
    for line in prompt_text.splitlines(keepends=True):
        if opening is None:
            match = FENCE_OPEN.fullmatch(line.rstrip("\r\n"))
            if match:
                fence = match.group("fence")
                opening = (offset, offset + len(line), len(fence), line.strip()[len(fence) :].strip())
        elif re.fullmatch(rf" {{0,3}}`{{{opening[2]},}}[ \t]*", line.rstrip("\r\n")):
            start, body_start, _, language = opening
            blocks.append((start, offset + len(line), language, prompt_text[body_start:offset]))
            opening = None
        offset += len(line)
    if opening is not None:
        start, body_start, _, language = opening
        blocks.append((start, len(prompt_text), language, prompt_text[body_start:]))
    return blocks


def _schema_ids(schema: dict[str, Any]) -> tuple[str, str]:
    if "review_schema" in schema or "lexical_schema" in schema:
        return _ids_from(schema.get("attempt"), "the return schema's attempt block")
    return _ids_from(schema, "the settle return schema")


def parse_attempt_ids(prompt_text: str, *, custom: bool = False) -> tuple[str | None, str | None]:
    """The ``review_id``/``attempt_id`` a rendered prompt tells its seat to echo, or ``(None, None)``.

    The ids come from the prompt's fenced return schema: under ``attempt`` for a review return (plan, lesson,
    re-review), at the top level for a settle return. Several return schemas must all name the same ids. A prompt with no fenced return schema falls back to a
    plain ``attempt`` entry. Custom admission also rejects id prose in any other
    fenced block; rendered inputs are checked by exact re-render instead.
    ``(None, None)`` means the prompt mentions neither id key anywhere. In every
    other case the ids must be read, or ``AttemptIdsUnreadableError`` is raised: an id the guard cannot read
    must never count as "no id to compare".
    """
    schemas = _return_schemas(prompt_text)
    found = {_schema_ids(schema) for schema in schemas}
    remaining = prompt_text
    for start, end, language, body in reversed(_fenced_blocks(prompt_text)):
        # Custom YAML attempt blocks need not declare a return schema. Other pinned
        # YAML (e.g. earlier findings) is data, rather than an attempt declaration.
        is_schema = False
        is_attempt = False
        if language in {"yaml", "yml"}:
            try:
                loaded = yaml.safe_load(body)
            except yaml.YAMLError as err:
                if ID_KEY_MENTION.search(body):
                    raise AttemptIdsUnreadableError("a fenced attempt entry is not valid YAML") from err
                loaded = None
            is_schema = isinstance(loaded, dict) and any(key in loaded for key in RETURN_SCHEMA_KEYS)
            is_attempt = isinstance(loaded, dict) and "attempt" in loaded
            if is_attempt and not is_schema:
                found.add(_ids_from(_load_id_document(body)["attempt"], "fenced attempt"))
        if custom and ID_KEY_MENTION.search(body) and not (is_schema or is_attempt):
            raise AttemptIdsUnreadableError(
                "a custom prompt names ids outside a readable fenced attempt or return schema"
            )
        blanked = re.sub(r"[^\r\n]", " ", remaining[start:end])
        remaining = remaining[:start] + blanked + remaining[end:]
    for entry in list(ATTEMPT_ENTRY.finditer(remaining)):
        try:
            loaded = _load_id_document(entry.group(0))
        except yaml.YAMLError as err:
            raise AttemptIdsUnreadableError(f"the prompt's attempt entry is not valid YAML: {err}") from err
        found.add(_ids_from(loaded.get("attempt") if isinstance(loaded, dict) else None, "the prompt's attempt entry"))
    remaining = ATTEMPT_ENTRY.sub("", remaining)
    if ID_KEY_MENTION.search(remaining):
        raise AttemptIdsUnreadableError(
            "the prompt mentions review_id/attempt_id outside any readable return schema or attempt entry"
        )
    if len(found) > 1:
        raise AttemptIdsUnreadableError("the prompt has conflicting attempt ids")
    return found.pop() if found else (None, None)


@dataclass(frozen=True)
class RenderedPromptCheckResult:
    passed: bool
    errors: list[str]
    prompt_sha256: str
    files_read: list[str]
    verifier_reads: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "errors": list(self.errors),
            "prompt_sha256": self.prompt_sha256,
            "files_read": list(self.files_read),
            "verifier_reads": list(self.verifier_reads),
        }


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _verify_manifest_inputs(manifest: dict[str, Any], repo_root: Path, errors: list[str]) -> dict[Path, bytes]:
    """Read every pin once: it exists inside the repository and hashes to its recorded sha256.

    Returns the verified bytes by resolved path; each lock must also agree with its data pin.
    Nothing is read twice, so a changed file is read at most once before the check fails.
    """
    root = repo_root.resolve()
    pins = dict(pinned_entries(manifest))
    verified: dict[Path, bytes] = {}
    read: dict[Path, bytes] = {}

    for location, entry in pins.items():
        p = (root / entry["path"]).resolve()
        if not p.is_relative_to(root):
            errors.append(f"unauthorized_file_read: pin {location} escapes the repository: {entry['path']}")
        elif not p.is_file():
            errors.append(f"input_missing: {entry['path']} does not exist")
        else:
            if p not in read:
                read[p] = p.read_bytes()
            data = read[p]
            actual = compute_sha256(data)
            if actual != str(entry["sha256"]):
                errors.append(f"input_hash_mismatch: {entry['path']} expected {entry['sha256']}, actual {actual}")
            else:
                verified[p] = data

    for data_location, lock_location in (("inputs.pack", "inputs.pack_lock"), ("inputs.words", "inputs.words_lock")):
        if data_location not in pins or lock_location not in pins:
            continue
        lock_path = (root / pins[lock_location]["path"]).resolve()
        if lock_path in verified:
            words = verified[lock_path].decode("ascii", errors="replace").split()
            recorded = words[0] if words else ""
            if recorded != pins[data_location]["sha256"]:
                errors.append(
                    f"input_hash_mismatch: {pins[data_location]['path']} pinned at {pins[data_location]['sha256']}, "
                    f"its lock {pins[lock_location]['path']} records {recorded}"
                )
    return verified


def _slug_pattern(slug: str) -> re.Pattern[str]:
    """The slug as a whole token: not part of a longer slug, identifier or hyphenated word."""
    return re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(slug)}(?![A-Za-z0-9_-])")


def _unclosed_fence(text: str) -> bool:
    """Whether a fenced block in ``text`` is never closed (a fence closes only at its own or a longer run)."""
    closing: str | None = None
    for line in text.splitlines():
        if closing is None:
            opening = FENCE_OPEN.match(line)
            if opening:
                closing = opening.group("fence")
        elif re.fullmatch(rf" {{0,3}}`{{{len(closing)},}}\s*", line):
            closing = None
    return closing is not None


def _level_slugs(manifest_doc: dict[str, Any], root: Path, verifier_reads: list[str], errors: list[str]) -> set[str]:
    """Every module slug of the manifest's level, from the module manifest (a verifier read)."""
    path = (root / MODULE_MANIFEST).resolve()
    if not path.is_file() or not path.is_relative_to(root):
        errors.append(f"module_manifest_unavailable: {MODULE_MANIFEST} is missing, so other modules' slugs are unknown")
        return set()
    verifier_reads.append(MODULE_MANIFEST)
    try:
        levels = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("levels") or {}
    except (OSError, yaml.YAMLError, AttributeError) as err:
        errors.append(f"module_manifest_unavailable: {MODULE_MANIFEST} cannot be read ({err})")
        return set()
    level = str(manifest_doc.get("level") or "")
    slugs = {
        str(module)
        for key, entry in levels.items()
        if isinstance(entry, dict) and level and level in (key, key.removesuffix("-v1"), entry.get("base_level"))
        for module in entry.get("modules") or []
        if isinstance(module, str)
    }
    if not slugs:
        errors.append(f"module_manifest_unavailable: {MODULE_MANIFEST} lists no modules for level {level!r}")
    return slugs


def _lint_template_text(
    text: str, label: str, *, own_slug: Any, foreign_slugs: set[str], rereview: bool, rendered: bool, errors: list[str]
) -> None:
    """Lint text a template produced (or, unrendered, its literal text): never pinned data."""
    for pat in FORBIDDEN_V1_PATTERNS:
        match = pat.search(text)
        if match:
            errors.append(f"forbidden_v1_path: {label} contains a v1 path matching {pat.pattern!r}: {match.group(0)!r}")
    for pat in WRITER_LEAKAGE_PATTERNS:
        match = pat.search(text)
        if match:
            errors.append(f"writer_prompt_or_assessment: {label} contains forbidden writer text: {match.group(0)!r}")
    for pat in REREVIEW_FULL_EDITION_PATTERNS if rereview else EARLIER_EDITION_PATTERNS:
        match = pat.search(text)
        if match:
            errors.append(f"earlier_edition: {label} contains earlier edition text: {match.group(0)!r}")
    # A slug the level lists is another module's unless it is this one's; an ordinary word the templates
    # use as prose (TEMPLATE_PROSE_SLUGS) is only an identifier where it stands in a module locator.
    for locator in MODULE_LOCATOR.finditer(text):
        if locator.group("slug") != own_slug:
            errors.append(f"forbidden_module_slug: {label} has a locator into another module: {locator.group(0)!r}")
    for slug in sorted(foreign_slugs - {own_slug} - TEMPLATE_PROSE_SLUGS):
        if _slug_pattern(slug).search(text):
            errors.append(f"forbidden_module_slug: {label} names another module slug {slug!r}")
    if _unclosed_fence(text):
        errors.append(f"unbalanced_data_fence: {label} opens a fenced block it never closes")
    for marker in PLACEHOLDER_MARKERS:
        if marker in text:
            errors.append(f"unresolved_placeholder: {label} contains placeholder token {marker!r}")
    if rendered:
        if "{%" in text or "%}" in text:
            errors.append(f"unresolved_placeholder: {label} has an unrendered Jinja statement tag ({{% or %}})")
        if "{{" in text or "}}" in text:
            errors.append(f"unresolved_placeholder: {label} has an unrendered Jinja expression tag ({{{{ or }}}})")
        for line in text.splitlines():
            if ": None" in line and not line.strip().startswith("#"):
                errors.append(f"unresolved_placeholder: {label} rendered a variable as 'None': {line.strip()!r}")


def _template_paths(prompts_dir: Path) -> list[Path]:
    return sorted(prompts_dir.glob("*.md.j2"))


def _lint_templates(
    manifest_doc: dict[str, Any],
    used_text: str | None,
    used_name: str,
    prompts_dir: Path,
    root: Path,
    foreign_slugs: set[str],
    verifier_reads: list[str],
    errors: list[str],
) -> None:
    """Lint every template in the directory (literal text) and the render of the one in use (sentinel data)."""
    parser = jinja2.Environment(
        autoescape=jinja2.select_autoescape(
            enabled_extensions=("html", "htm", "xml"), default_for_string=False, default=False
        )
    )
    for path in _template_paths(prompts_dir):
        verifier_reads.append(path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix())
        source = path.read_text(encoding="utf-8")
        try:
            parsed = parser.parse(source)
        except jinja2.TemplateSyntaxError as err:
            errors.append(f"template_invalid: {path.name} does not parse ({err})")
            continue
        for node in parsed.find_all(EXTERNAL_READ_NODES):
            errors.append(
                f"template_external_read: {path.name} line {node.lineno} uses {type(node).__name__.lower()}, "
                "which would read a file no manifest pins"
            )
        _lint_template_text(
            JINJA_TAG.sub("", source),
            f"template {path.name}",
            own_slug=manifest_doc.get("slug"),
            foreign_slugs=foreign_slugs,
            rereview="rereview" in path.name,
            rendered=False,
            errors=errors,
        )
    if used_text is not None:
        _lint_template_text(
            used_text,
            f"the render of {used_name} without its pinned data",
            own_slug=manifest_doc.get("slug"),
            foreign_slugs=foreign_slugs,
            rereview="rereview" in used_name or bool(manifest_doc.get("previous_attempt")),
            rendered=True,
            errors=errors,
        )


def check_prompt(
    rendered_prompt: str,
    manifest_source: Path | str | dict[str, Any],
    template_name: str | None = None,
    *,
    repo_root: Path | None = None,
    files_read: list[Path | str] | None = None,
    recorded_sha256: str | None = None,
    template_sha256: dict[str, str] | None = None,
    recorded_prompts_dir: Path | None = None,
    recorded_templates: dict[str, str] | None = None,
    prompts_dir: Path | None = None,
    review_id: str | None = None,
    attempt_id: str | None = None,
    review_access: str = "full",
    machinery_dependencies: dict[str, Any] | None = None,
) -> RenderedPromptCheckResult:
    """Validate a rendered reviewer prompt: eligible pins, exact re-render, clean templates.

    ``review_id``/``attempt_id`` (#8996), when given, are the ids this attempt is expected to carry; a
    prompt whose own ``attempt:`` block names different ids fails with a named error. When not given, the
    exact re-render uses whatever the prompt's own attempt block names (or none, for a template that prints
    none), so the re-render can still match a prompt rendered for real dispatch ids.
    """
    root = (repo_root or REPO_ROOT).resolve()
    errors: list[str] = []
    verifier_reads: list[str] = []

    if isinstance(manifest_source, (str, Path)):
        mpath = (root / manifest_source).resolve() if not Path(manifest_source).is_absolute() else Path(manifest_source)
        manifest_doc = yaml.safe_load(mpath.read_text(encoding="utf-8"))
    elif isinstance(manifest_source, dict):
        manifest_doc = manifest_source
    else:
        manifest_doc = {}

    prompt_sha256 = compute_sha256(rendered_prompt.encode("utf-8"))
    files_read_str = [str(f) for f in (files_read or [])]

    def result() -> RenderedPromptCheckResult:
        return RenderedPromptCheckResult(
            passed=(len(errors) == 0),
            errors=errors,
            prompt_sha256=prompt_sha256,
            files_read=files_read_str,
            verifier_reads=verifier_reads,
        )

    if machinery_dependencies is not None:
        try:
            if set(machinery_dependencies) != {"rules_core"}:
                raise ReviewContractError("review_rules_core_dependency_missing")
            check_rules_dependency(machinery_dependencies["rules_core"], rendered_prompt)
        except ReviewContractError as exc:
            errors.append(str(exc))
            return result()

    # 1. Pin eligibility: which documents may reach the reviewer (nothing is read yet)
    errors.extend(str(refusal) for refusal in pin_refusals(manifest_doc, root))
    if errors:
        return result()

    # 2. Every pin's hash is verified before any pinned content is used for anything else
    verified = _verify_manifest_inputs(manifest_doc, root, errors)
    if errors:
        return result()

    # 2b. The prompt's own attempt block (#8996), if it prints one, must agree with the ids this attempt
    # is expected to carry; a mismatch is refused by name rather than surfacing as an opaque render diff.
    try:
        # Rendered inputs may contain arbitrary id prose: only the authored return
        # schema supplies ids. Exact re-render below verifies all prompt bytes.
        found = {_schema_ids(schema) for schema in _return_schemas(rendered_prompt)}
        if len(found) > 1:
            raise AttemptIdsUnreadableError("the prompt has conflicting return schemas")
        prompt_review_id, prompt_attempt_id = found.pop() if found else (None, None)
    except AttemptIdsUnreadableError as err:
        errors.append(f"attempt_ids_unreadable: {err}")
        prompt_review_id = prompt_attempt_id = None
    if review_id is not None and prompt_review_id is not None and review_id != prompt_review_id:
        errors.append(
            f"review_id_mismatch: the prompt's attempt.review_id is {prompt_review_id!r}, expected {review_id!r}"
        )
    if attempt_id is not None and prompt_attempt_id is not None and attempt_id != prompt_attempt_id:
        errors.append(
            f"attempt_id_mismatch: the prompt's attempt.attempt_id is {prompt_attempt_id!r}, expected {attempt_id!r}"
        )
    effective_review_id = review_id if review_id is not None else prompt_review_id
    effective_attempt_id = attempt_id if attempt_id is not None else prompt_attempt_id

    # 3. Exact render: the same render.py path, the same manifest, byte for byte
    used_text: str | None = None
    used_templates: dict[Path, str] = {}
    try:
        rendering = render(
            manifest_source,
            template_name,
            repo_root=root,
            prompts_dir=prompts_dir,
            review_id=effective_review_id,
            attempt_id=effective_attempt_id,
            review_access=review_access,
        )
    except RenderError as err:
        errors.append(f"render_failed: {type(err).__name__}: {err}")
    else:
        used_text = rendering.template_text
        used_templates = rendering.template_sha256
        if rendered_prompt != rendering.prompt:
            first = next(
                (i for i, (a, b) in enumerate(zip(rendered_prompt, rendering.prompt, strict=False)) if a != b),
                min(len(rendered_prompt), len(rendering.prompt)),
            )
            errors.append(
                f"prompt_not_exact_render: the prompt ({prompt_sha256}) differs from the render of the manifest "
                f"({rendering.prompt_sha256}) at character {first}"
            )
        if recorded_sha256 is not None and recorded_sha256 != rendering.prompt_sha256:
            errors.append(
                f"prompt_sha256_mismatch: the sidecar records {recorded_sha256}, the render of the manifest is "
                f"{rendering.prompt_sha256}"
            )

    # Relocate only exact loader paths between checkouts. Input pins retain their
    # original containment checks; resolving template paths here would erase aliases.
    def recorded_path(value: Path | str) -> Path:
        path = root / value
        if recorded_prompts_dir is not None and path.parent == recorded_prompts_dir:
            return (prompts_dir or PROMPTS_DIR).resolve() / path.name
        resolved = path.resolve()
        if recorded_prompts_dir is not None and resolved in used_templates:
            errors.append("template_identity_mismatch: a recorded template path is not an exact loader path")
        return resolved

    # The dependency set comes from our render, never from the record's claim.
    if recorded_templates is not None and recorded_templates != {p.name: sha for p, sha in used_templates.items()}:
        errors.append(
            "template_sha256_mismatch: the recorded loader names/hashes differ from the templates the render used"
        )

    # The recorded reads are the verified pins and the templates the render used, each template with its sha256
    if files_read is not None:
        recorded_paths = {recorded_path(f) for f in files_read}
        for fp in sorted(recorded_paths - set(verified) - set(used_templates)):
            errors.append(f"unauthorized_file_read: file {fp.as_posix()} was read but is not in manifest inputs")
        for fp in sorted(set(used_templates) - recorded_paths):
            errors.append(f"template_read_not_recorded: the render used template {fp.as_posix()}, the reads omit it")
    if template_sha256 is not None and {recorded_path(k): v for k, v in template_sha256.items()} != used_templates:
        errors.append(
            "template_sha256_mismatch: the recorded template hashes differ from the templates the render used"
        )

    # 4. Template lint: the level's other slugs come from the module manifest (a verifier read)
    foreign = _level_slugs(manifest_doc, root, verifier_reads, errors)
    used_name = resolve_template_name(manifest_doc, template_name)
    _lint_templates(
        manifest_doc,
        used_text,
        used_name,
        (prompts_dir or PROMPTS_DIR).resolve(),
        root,
        foreign,
        verifier_reads,
        errors,
    )
    return result()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verify prompt bytes against an exact re-render and the manifest's authorized input pins.\n"
            "Use after rendering; this check does not launch a reviewer or replace dispatch admission."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.review.prompts.check prompt.md --manifest lesson-2.manifest.yaml "
            "--review-id R --attempt-id A\n"
            "  .venv/bin/python -m scripts.review.prompts.check plan-prompt.md --manifest plan-review.manifest.yaml\n\n"
            "Outputs: PASS/FAIL and validation details on stdout; no files written. "
            "Requires the prompt's .sha256 and files_read sidecars.\n"
            "Exit codes: 0 valid; 1 refused; 2 invalid arguments.\n"
            "Related: scripts.review.prompts.render; "
            "docs/runbooks/formal-review-attempt-isolation.md; #9012."
        ),
    )
    parser.add_argument("prompt_file", help="Rendered prompt markdown file, e.g. prompt.md")
    parser.add_argument("--manifest", "-m", required=True, help="Attempt manifest YAML, e.g. lesson-2.manifest.yaml")
    parser.add_argument(
        "--template", "-t", default=None, help="Template name, e.g. lesson-review (default: inferred from manifest)"
    )
    parser.add_argument("--repo-root", default=None, help="Pinned input checkout root (default: this repository)")
    parser.add_argument("--prompts-dir", default=None, help="Test template directory (default: scripts/review/prompts)")
    parser.add_argument(
        "--files-read",
        default=None,
        help="Path to files_read sidecar (default: <prompt_file>.files_read.json)",
    )
    parser.add_argument(
        "--review-id",
        default=None,
        help=(
            "This attempt's expected review id (#8996); a prompt whose attempt block names a different one "
            "fails with review_id_mismatch. Default: None (read from the prompt's own attempt block instead). "
            "Example: --review-id rev-20260922-001"
        ),
    )
    parser.add_argument(
        "--attempt-id",
        default=None,
        help=(
            "This attempt's expected attempt id (#8996); a prompt whose attempt block names a different one "
            "fails with attempt_id_mismatch. Default: None (read from the prompt's own attempt block instead). "
            "Example: --attempt-id claude-att-1"
        ),
    )
    parser.add_argument(
        "--review-access", choices=("full", "isolated"), default="full", help="Prompt access policy (default: full)."
    )
    args = parser.parse_args(argv)

    root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    prompt_path = (
        (root / args.prompt_file).resolve() if not Path(args.prompt_file).is_absolute() else Path(args.prompt_file)
    )
    if not prompt_path.is_file():
        print(f"FAIL: Prompt file does not exist: {prompt_path}")
        return 1
    prompt_text = prompt_path.read_text(encoding="utf-8")

    # The CLI must read the files_read sidecar and the prompt's sha256 sidecar, and must not run without them
    files_read_path = None
    if args.files_read:
        files_read_path = (
            (root / args.files_read).resolve() if not Path(args.files_read).is_absolute() else Path(args.files_read)
        )
    else:
        for cand_name in (f"{prompt_path.name}.files_read.json", f"{prompt_path.name}.files_read"):
            cand = prompt_path.with_name(cand_name)
            if cand.is_file():
                files_read_path = cand
                break

    if files_read_path is None or not files_read_path.is_file():
        print(f"FAIL: Missing required files_read sidecar for {prompt_path.name}: CLI must not run without it")
        return 1
    sha_sidecar = prompt_path.with_name(f"{prompt_path.name}.sha256")
    if not sha_sidecar.is_file():
        print(f"FAIL: Missing required sha256 sidecar for {prompt_path.name}: CLI must not run without it")
        return 1
    recorded = sha_sidecar.read_text(encoding="ascii").strip()
    if recorded != compute_sha256(prompt_text.encode("utf-8")):
        print(f"FAIL: The sha256 sidecar {sha_sidecar.name} does not match the prompt file")
        return 1

    try:
        sidecar = json.loads(files_read_path.read_text(encoding="utf-8"))
        if (
            not isinstance(sidecar, dict)
            or not isinstance(sidecar.get("files_read"), list)
            or not isinstance(sidecar.get("template_sha256"), dict)
        ):
            print(
                f"FAIL: files_read sidecar {files_read_path} is not a JSON object with a files_read list "
                "and a template_sha256 map"
            )
            return 1
        contract = sidecar.get("render_contract")
        if not isinstance(contract, dict) or not isinstance(contract.get("machinery_dependencies"), dict):
            print("FAIL: Missing or malformed trusted machinery dependencies in render_contract")
            return 1
        files_read_list = [root / p for p in sidecar["files_read"]]
    except Exception as exc:
        print(f"FAIL: Unable to read files_read sidecar {files_read_path}: {exc}")
        return 1

    result = check_prompt(
        prompt_text,
        manifest_source=args.manifest,
        template_name=args.template,
        repo_root=root,
        files_read=files_read_list,
        recorded_sha256=recorded,
        template_sha256=sidecar.get("template_sha256"),
        review_id=args.review_id,
        attempt_id=args.attempt_id,
        review_access=args.review_access,
        prompts_dir=Path(args.prompts_dir) if args.prompts_dir else None,
        machinery_dependencies=contract["machinery_dependencies"],
    )

    sidecar["verifier_reads"] = [path for path in result.verifier_reads if path not in sidecar["files_read"]]
    files_read_path.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")

    if not result.passed:
        print("FAIL: Rendered prompt check failed with errors:")
        for err in result.errors:
            print(f"  - {err}")
        return 1

    print(f"PASS: Prompt check passed ({result.prompt_sha256})")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
