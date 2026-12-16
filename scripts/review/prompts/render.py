"""Content-addressed reviewer prompt renderer (#8430 Part R2 item 1).

Renders reviewer prompts strictly from the inputs the review attempt manifest names
and hashes (plan review, lesson review, lesson re-review, lexical review, or settle). The pinned
files are found the way the engine records them: any object carrying a ``path`` and
a ``sha256`` anywhere in the manifest is a pin (``scripts.build.fresh.manifest
.pinned_entries``), so ``inputs.*``, ``module_digest``, ``diff``,
``previous_attempt.review`` and ``upstream_lessons[*]`` are read alike (the previous
ledger is a receipt-store pin, never read here). A file is read
only through a pin, only after its bytes match the pin's sha256, and no path is
derived from another path. A pin that the contract does not let this reviewer receive
(``eligibility``) is refused before anything is read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import jinja2
import yaml
from jinja2 import DictLoader, StrictUndefined
from jinja2.sandbox import ImmutableSandboxedEnvironment

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from lu_machinery.review.render_contract import (
    RENDER_RECORD_KEY,
    ReviewContractError,
    render_record,
    trusted_core_context,
)

from scripts.build.fresh.cli import _load_cited_records
from scripts.build.fresh.manifest import ATTEMPT_TOKEN, learner_state_sha256, pinned_entries
from scripts.build.fresh.plan_context import arc_table, neighbour_positions, snapshot_sections
from scripts.build.fresh.plan_manifest import SCOPED_INPUT_NAMES
from scripts.review.prompts.eligibility import Refusal, pin_refusals
from scripts.review.receipts.ledger import review_tools

REPO_ROOT = Path(__file__).resolve().parents[3]
PROMPTS_DIR = Path(__file__).resolve().parent

#: Pins a first-class review needs, by manifest kind; a missing one is refused by name
#: rather than rendered as an empty section.
REQUIRED_PINS: dict[str, tuple[str, ...]] = {
    "lexical": ("inputs.candidates",),
    "lesson": (
        "inputs.plan",
        "inputs.pack",
        "inputs.pack_lock",
        "inputs.words",
        "inputs.words_lock",
        "inputs.learner_state",
        "inputs.lesson",
        "inputs.provenance",
        "inputs.gate_report",
        "inputs.style_card",
        "module_digest",
    ),
    "plan": (
        "inputs.plan",
        "inputs.pack",
        "inputs.pack_lock",
        "inputs.words",
        "inputs.words_lock",
        "inputs.learner_state",
        "inputs.requirements",
        "inputs.arc",
        "inputs.arc_source",
        "inputs.decisions",
        "inputs.scope",
        "inputs.grammar",
        "inputs.validate_report",
        "inputs.pack_verify_report",
    ),
    "plan-v2": tuple(f"inputs.{name}" for name in SCOPED_INPUT_NAMES if name != "v1_totals"),
    # A schema-2 lesson manifest pins its slice of the shared module files instead of the files (#13803).
    "lesson-v2": (
        "inputs.slice",
        "inputs.learner_state",
        "inputs.lesson",
        "inputs.provenance",
        "inputs.gate_report",
        "inputs.style_card",
        "module_digest",
    ),
}

#: Shipped templates whose return schema prints an ``attempt`` block naming this attempt's
#: ``review_id``/``attempt_id`` (#8996): rendering one of these for dispatch requires both, since the
#: validator matches ledger records by what the seat echoes back in that block, not by a guess.
TEMPLATES_REQUIRING_ATTEMPT_IDS: frozenset[str] = frozenset(
    {"plan-review.md.j2", "lesson-review.md.j2", "lesson-rereview.md.j2", "lexical-review.md.j2"}
)


class RenderError(Exception):
    """Base error for prompt rendering failures."""


class InputHashMismatchError(RenderError):
    """An input file's sha256 does not match the manifest."""


class InputMissingError(RenderError):
    """An input file declared in the manifest does not exist."""


class UnauthorizedFileReadError(RenderError):
    """Attempted to read a file not declared in manifest inputs."""


class PackLockMismatchError(RenderError):
    """Pack file hash does not match its lock sidecar."""


class WordsLockMismatchError(RenderError):
    """Words file hash does not match its lock sidecar."""


class LearnerStateMismatchError(RenderError):
    """The materialized learner state does not hash to the identity the manifest records."""


class TemplateReadError(RenderError):
    """A template could not be served from the fixed set of ``*.md.j2`` files (or tried to read another file)."""


class MissingAttemptIdsError(RenderError):
    """``review_id``/``attempt_id`` are required to render a dispatchable prompt's attempt block (#8996)."""


class ReReviewIdError(RenderError):
    """A lesson re-review must reuse the previous attempt's review id: the validator accepts an inherited
    receipt only under the current review id (``validate._check_receipt``), so a new id would spend the
    attempt and then reject every valid receipt a ``persisting`` or ``resolved`` finding cites."""


class PinIneligibleError(RenderError):
    """A pinned input is not one the contract lets this reviewer receive (see ``eligibility``)."""

    def __init__(self, refusals: list[Refusal]):
        self.refusals = refusals
        super().__init__("; ".join(str(refusal) for refusal in refusals))


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def dump_yaml(content: Any) -> str:
    """Readable YAML for parsed data: Ukrainian kept as written, nothing folded across lines."""
    return yaml.safe_dump(content, allow_unicode=True, sort_keys=False, width=1 << 30).strip()


def data_fence(content: Any, lang: str = "") -> str:
    """Insert data content safely wrapped in a fence delimiter that cannot occur in the content.

    Computes a backtick fence longer than the longest run of backticks in `content`,
    with a minimum length of 3 backticks.
    """
    if isinstance(content, str):
        text = content
    elif content is None:
        text = ""
    else:
        text = dump_yaml(content)

    runs = re.findall(r"`+", text)
    max_run = max((len(r) for r in runs), default=0)
    fence = "`" * max(3, max_run + 1)
    body = text if text.endswith("\n") else text + "\n"
    tag = lang.strip()
    return f"{fence}{tag}\n{body}{fence}"


class ManifestReader:
    """Reads only files the manifest pins, each verified against its pinned sha256 before use."""

    def __init__(self, manifest: dict[str, Any], repo_root: Path):
        self.manifest = manifest
        self.repo_root = repo_root.resolve()
        self.pins: dict[str, dict[str, Any]] = dict(pinned_entries(manifest))
        self.allowed_paths: dict[Path, str] = {}
        self.files_read: list[Path] = []
        for location, entry in self.pins.items():
            path = (self.repo_root / entry["path"]).resolve()
            if not path.is_relative_to(self.repo_root):
                raise UnauthorizedFileReadError(f"pinned path escapes the repository ({location}): {entry['path']}")
            recorded = self.allowed_paths.setdefault(path, str(entry["sha256"]))
            if recorded != str(entry["sha256"]):
                raise RenderError(f"manifest pins {entry['path']} with two different hashes ({location})")

    def has(self, location: str) -> bool:
        return location in self.pins

    def pin(self, location: str) -> dict[str, Any]:
        if location not in self.pins:
            raise RenderError(f"manifest names no {location} input")
        return self.pins[location]

    def read_bytes(self, target: Path | str) -> bytes:
        p = (self.repo_root / target).resolve() if not isinstance(target, Path) or not target.is_absolute() else target
        if p not in self.allowed_paths:
            raise UnauthorizedFileReadError(f"file read not in manifest inputs: {p.as_posix()}")
        if not p.is_file():
            raise InputMissingError(f"input file missing: {p.as_posix()}")

        data = p.read_bytes()
        actual = compute_sha256(data)
        expected = self.allowed_paths[p]
        if actual != expected:
            raise InputHashMismatchError(
                f"input hash mismatch for {p.as_posix()}: expected {expected}, actual {actual}"
            )
        self.files_read.append(p)
        return data

    def read_text(self, target: Path | str) -> str:
        return self.read_bytes(target).decode("utf-8")

    def pin_text(self, location: str) -> str:
        return self.read_text(self.pin(location)["path"])

    def pin_yaml(self, location: str) -> Any:
        return yaml.safe_load(self.pin_text(location))

    def pin_json(self, location: str) -> Any:
        return json.loads(self.pin_text(location))

    def locked_text(self, data: str, lock: str, error: type[RenderError]) -> str:
        """A pinned data file whose lock (also pinned) records the same sha256 as the pin."""
        recorded = self.pin_text(lock).split()
        if not recorded or recorded[0] != self.pin(data)["sha256"]:
            raise error(f"{self.pin(data)['path']} disagrees with its lock {self.pin(lock)['path']}")
        return self.pin_text(data)


def template_sources(prompts_dir: Path) -> dict[str, tuple[str, str]]:
    """The fixed set of templates the renderer may use: every ``*.md.j2`` file directly in ``prompts_dir``.

    Maps a template's name to its source and the sha256 of its bytes. Nothing else is ever served, so
    a template cannot ``include``, ``import`` or ``extend`` a file that no manifest pins.
    """
    root = prompts_dir.resolve()
    sources: dict[str, tuple[str, str]] = {}
    for path in sorted(root.glob("*.md.j2")):
        if path.is_symlink():
            raise TemplateReadError(f"template_alias_refused: template {path.name} is a symlink")
        resolved = path.resolve()
        if resolved.parent != root or not resolved.is_file():
            raise TemplateReadError(f"template {path.name} is not a regular file of {root.as_posix()}")
        data = resolved.read_bytes()
        sources[path.name] = (data.decode("utf-8"), compute_sha256(data))
    return sources


class _RecordingLoader(DictLoader):
    """Serves only the fixed template set and records the sha256 of every template it hands out."""

    def __init__(self, sources: dict[str, tuple[str, str]]):
        super().__init__({name: source for name, (source, _sha) in sources.items()})
        self._sha256 = {name: sha for name, (_source, sha) in sources.items()}
        self.loaded: dict[str, str] = {}

    def get_source(self, environment: jinja2.Environment, template: str) -> Any:
        found = super().get_source(environment, template)
        self.loaded[template] = self._sha256[template]
        return found


def resolve_template_name(manifest: dict[str, Any], template_name: str | None = None) -> str:
    """Accept any template in prompts dir; default based on manifest structure."""
    if template_name:
        name = template_name.strip()
        if not name.endswith(".j2"):
            name = f"{name}.md.j2" if not name.endswith(".md") else f"{name}.j2"
        return name

    kind = manifest.get("kind")
    if kind == "plan":
        return "plan-review.md.j2"
    if kind == "lesson":
        return "lesson-rereview.md.j2" if manifest.get("previous_attempt") else "lesson-review.md.j2"
    if kind == "settle":
        return "settle.md.j2"
    if kind == "lexical":
        return "lexical-review.md.j2"

    raise RenderError(f"unable to infer template for manifest kind: {kind!r}")


class ArcTableMissingError(RenderError):
    """The pinned arc source has no system-or-chunk table (its section 3)."""


def _learner_state_context(reader: ManifestReader, manifest: dict[str, Any]) -> dict[str, Any]:
    text = reader.pin_text("inputs.learner_state")
    document = yaml.safe_load(text)
    if not isinstance(document, dict) or "learner_state" not in document:
        raise RenderError(f"{reader.pin('inputs.learner_state')['path']} holds no learner_state")
    identity = learner_state_sha256(SimpleNamespace(to_dict=lambda: document["learner_state"]))
    recorded = (manifest.get("learner_state") or {}).get("sha256")
    if recorded != identity:
        raise LearnerStateMismatchError(
            f"learner state hashes to {identity}, the manifest records {recorded}: {reader.pin('inputs.learner_state')['path']}"
        )
    context = {
        "learner_state_sha256": identity,
        "learner_state_yaml": dump_yaml(document["learner_state"]),
    }
    if manifest.get("kind") == "lesson":
        if "immersion" not in document:
            raise RenderError(f"{reader.pin('inputs.learner_state')['path']} holds no immersion rule")
        context["immersion_yaml"] = dump_yaml(document["immersion"])
    return context


def _cited_records_context(reader: ManifestReader, plan_entries: list[dict[str, Any]]) -> dict[str, str]:
    """The records the plan entries cite, from the pinned pack and word store, as two YAML texts.

    Both files are read through their pins and verified against their locks whole (the pins stay whole
    files); only the rendered excerpt is filtered. The records are the writer's own: each entry goes through
    the writer's loader (``scripts.build.fresh.cli._load_cited_records``), so an uncited record never
    reaches a reviewer and a cited one arrives exactly as the writer received it.
    """
    pack = yaml.safe_load(reader.locked_text("inputs.pack", "inputs.pack_lock", PackLockMismatchError))
    words = yaml.safe_load(reader.locked_text("inputs.words", "inputs.words_lock", WordsLockMismatchError))
    if not isinstance(pack, dict) or not isinstance(words, dict):
        raise RenderError("the pinned pack and word store must each be a mapping")
    cited: dict[str, Any] = {}
    for entry in plan_entries:
        cited.update(_load_cited_records(entry, pack, words))
    word_ids = {rec["id"] for rec in words.get("words") or [] if isinstance(rec, dict) and "id" in rec}
    return {
        "pack_text": dump_yaml({rid: rec for rid, rec in sorted(cited.items()) if rid not in word_ids}),
        "words_text": dump_yaml({rid: rec for rid, rec in sorted(cited.items()) if rid in word_ids}),
    }


def _slice_context(
    reader: ManifestReader, manifest: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, str], dict[str, Any] | None, dict[str, Any] | None]:
    """The plan entry, cited-record texts, and optional A1 trial pin from a schema-2 lesson manifest's pinned slice (#13803).

    The engine wrote the slice's records with the writer's loader, split by the word store's ids, so the two
    texts are the same ``_cited_records_context`` renders from whole files.
    """
    document = reader.pin_yaml("inputs.slice")
    try:
        if (document["level"], document["slug"], document["lesson"]) != (
            manifest["level"], manifest["slug"], int(manifest["lesson"])
        ):
            raise RenderError(f"{reader.pin('inputs.slice')['path']} is the slice of another lesson")
        entry = document["plan"]["entry"]
        pack, words = document["pack"]["records"], document["words"]["records"]
    except (KeyError, TypeError) as error:
        raise RenderError(f"{reader.pin('inputs.slice')['path']} is not a lesson slice ({error})") from error
    if not isinstance(entry, dict) or entry.get("n") != int(manifest["lesson"]):
        raise RenderError(f"the pinned slice has no lesson {manifest['lesson']}")
    if not isinstance(pack, dict) or not isinstance(words, dict):
        raise RenderError("the pinned slice's pack and word records must each be a mapping")
    a1_trial = document.get("a1_trial")
    if a1_trial is not None and not isinstance(a1_trial, dict):
        raise RenderError("the pinned slice's a1_trial section must be a mapping")
    writer_structure = document.get("writer_structure")
    if writer_structure is not None and not isinstance(writer_structure, dict):
        raise RenderError("the pinned slice's writer_structure section must be a mapping")
    return (
        entry,
        {"pack_text": dump_yaml(dict(sorted(pack.items()))), "words_text": dump_yaml(dict(sorted(words.items())))},
        a1_trial,
        writer_structure,
    )


def _lesson_context(reader: ManifestReader, manifest: dict[str, Any], review_id: str | None = None) -> dict[str, Any]:
    context: dict[str, Any] = {}
    a1_trial_pin: dict[str, Any] | None = None
    writer_structure_pin: dict[str, Any] | None = None
    if manifest.get("manifest_schema") == 2:
        entry, records, a1_trial_pin, writer_structure_pin = _slice_context(reader, manifest)
    else:
        plan = reader.pin_yaml("inputs.plan")
        found = next((row for row in plan.get("lessons", []) if row.get("n") == int(manifest["lesson"])), None)
        if found is None:
            raise RenderError(f"the pinned plan has no lesson {manifest['lesson']}")
        entry = found
        records = _cited_records_context(reader, [entry])
    a1_trial_review = False
    if a1_trial_pin is not None:
        changes = a1_trial_pin.get("changes")
        if not isinstance(changes, dict):
            raise RenderError("a1_trial pin in lesson slice is missing changes")
        if changes.get("writer_step_freedom") is True and changes.get("reviewer_judges_structure") is not True:
            raise RenderError(
                "a1_trial_change3_requires_change4: Change 3 (writer_step_freedom) cannot run without Change 4"
            )
        a1_trial_review = changes.get("reviewer_judges_structure") is True
    context["a1_trial_review"] = a1_trial_review
    context["lesson_plan_yaml"] = dump_yaml(entry)
    if writer_structure_pin is not None and isinstance(writer_structure_pin.get("structure"), dict):
        context["writer_structure_yaml"] = dump_yaml(writer_structure_pin["structure"])
    context.update(records)
    context.update(_learner_state_context(reader, manifest))
    context["lesson_content"] = reader.pin_text("inputs.lesson")
    context["provenance_text"] = reader.pin_text("inputs.provenance")
    context["activity_data_files"] = [
        {"path": item["path"], "content": reader.read_text(item["path"])}
        for item in manifest["inputs"].get("activity_data", [])
    ]
    context["gate_report_text"] = reader.pin_text("inputs.gate_report")
    context["style_card_content"] = reader.pin_text("inputs.style_card")
    context["module_digest_text"] = reader.pin_text("module_digest")
    if reader.has("inputs.decisions"):
        context["decisions_text"] = reader.pin_text("inputs.decisions")

    upstream = manifest.get("upstream_lessons") or []
    if manifest.get("recap"):
        if [row["n"] for row in upstream] != list(range(1, int(manifest["lesson"]))):
            raise RenderError("a recap manifest must pin the built lessons 1..N-1 as upstream_lessons")
        context["upstream_lessons"] = [
            {"n": row["n"], "path": row["path"], "content": reader.read_text(row["path"])} for row in upstream
        ]
    else:
        context["upstream_lessons"] = []

    context["previous_attempt_id"] = None
    if manifest.get("previous_attempt"):
        context["previous_attempt_id"] = manifest["previous_attempt"]["attempt_id"]
        context["diff_content"] = reader.pin_text("diff")
        previous = reader.pin_yaml("previous_attempt.review")
        attempt = previous.get("attempt") if isinstance(previous, dict) else None
        prior_review_id = attempt.get("review_id") if isinstance(attempt, dict) else None
        if review_id is not None and review_id != prior_review_id:
            raise ReReviewIdError(
                f"a lesson re-review reuses the previous attempt's review id {prior_review_id!r} with a new "
                f"attempt id; got review id {review_id!r}"
            )
        context["previous_findings_yaml"] = dump_yaml(
            {"checks": previous.get("checks", {}), "findings": previous.get("findings", [])}
        )
    return context


def _legacy_arc_table(text: str, path: str) -> str:
    try:
        return arc_table(text, path)
    except ValueError as error:
        raise ArcTableMissingError(str(error)) from error


def _plan_context(reader: ManifestReader, manifest: dict[str, Any]) -> dict[str, Any]:
    if manifest["manifest_schema"] == 2:
        return _scoped_plan_context(reader, manifest)
    plan = reader.pin_yaml("inputs.plan")
    context: dict[str, Any] = {
        "plan_text": reader.pin_text("inputs.plan"),
        "requirements_text": reader.pin_text("inputs.requirements"),
        "arc_system_or_chunk_text": _legacy_arc_table(
            reader.pin_text("inputs.arc_source"), reader.pin("inputs.arc_source")["path"]
        ),
        "decisions_text": reader.pin_text("inputs.decisions"),
        "scope_text": reader.pin_text("inputs.scope"),
        "grammar_text": reader.pin_text("inputs.grammar"),
        "validate_report_text": reader.pin_text("inputs.validate_report"),
        "pack_verify_report_text": reader.pin_text("inputs.pack_verify_report"),
        # Optional pin (#9166): a manifest written before it has none, and the template says so.
        "v1_totals_text": reader.pin_text("inputs.v1_totals") if reader.has("inputs.v1_totals") else None,
    }
    context.update(_cited_records_context(reader, [row for row in plan.get("lessons") or [] if isinstance(row, dict)]))
    context.update(_learner_state_context(reader, manifest))
    arc = reader.pin_yaml("inputs.arc")
    context["arc_positions_yaml"] = dump_yaml(neighbour_positions(arc, manifest.get("position")))
    return context

def _scoped_plan_context(reader: ManifestReader, manifest: dict[str, Any]) -> dict[str, Any]:
    plan_text = reader.pin_text("inputs.plan")
    plan = yaml.safe_load(plan_text)
    sections = snapshot_sections(reader.read_bytes(reader.pin("inputs.shared_context")["path"]))
    pack = yaml.safe_load(reader.locked_text("inputs.pack", "inputs.pack_lock", PackLockMismatchError))
    cited: dict[str, Any] = {}
    for lesson in plan["lessons"]:
        cited.update(_load_cited_records(lesson, pack, {}))
    return {
        "plan_text": plan_text,
        "requirements_text": reader.pin_text("inputs.requirements"),
        "scope_text": reader.pin_text("inputs.scope"),
        "pack_verify_report_text": reader.pin_text("inputs.pack_verify_report"),
        "v1_totals_text": reader.pin_text("inputs.v1_totals") if reader.has("inputs.v1_totals") else None,
        "pack_text": dump_yaml(dict(sorted(cited.items()))),
        "words_text": sections["words"],
        "grammar_text": sections["grammar"],
        "decisions_text": sections["decisions"],
        "arc_positions_yaml": sections["arc_neighbours"],
        "arc_system_or_chunk_text": sections["arc_table"],
        "validate_report_text": sections["validate_outcome"],
        **_learner_state_context(reader, manifest),
    }


def _build_context(
    manifest: dict[str, Any],
    manifest_sha256: str,
    reader: ManifestReader,
    *,
    review_id: str | None,
    attempt_id: str | None,
    review_access: str,
) -> dict[str, Any]:
    kind = manifest.get("kind")
    pin_group = f"{kind}-v2" if kind in {"plan", "lesson"} and manifest.get("manifest_schema") == 2 else str(kind)
    missing = [location for location in REQUIRED_PINS.get(pin_group, ()) if not reader.has(location)]
    if missing:
        raise RenderError(f"manifest names no {', '.join(missing)} input")
    context: dict[str, Any] = {
        "manifest": manifest,
        "manifest_sha256": manifest_sha256,
        "review_tools": sorted(review_tools(review_access)),
        "review_access": review_access,
        "review_id": review_id,
        "attempt_id": attempt_id,
    }
    if kind == "lesson":
        context.update(_lesson_context(reader, manifest, review_id))
    elif kind == "plan":
        context.update(_plan_context(reader, manifest))
    elif kind == "lexical":
        context.update(_lexical_context(reader, manifest))
    elif kind == "settle":
        context.update(_settle_context(manifest))
    return context


#: Settle manifest fields that carry pinned data (the finding, the page excerpt, the prior searches) inline.
SETTLE_DATA_KEYS = ("finding_text", "disputed_spans_text", "reviewer_searches_text")


def _settle_context(manifest: dict[str, Any]) -> dict[str, Any]:
    """Serve a settle manifest's inline data as data context, never as manifest metadata.

    The manifest copies the finding, the disputed page text and the prior searches into itself.
    They reach the template only as their own context entries, which the template-only render
    replaces by the sentinel like every other pinned datum. The ``manifest`` the template sees
    omits them, so page text such as JSX braces is never linted as template syntax.
    """
    data = {key: manifest.get(key) for key in SETTLE_DATA_KEYS}
    missing = [key for key, value in data.items() if not isinstance(value, str)]
    if missing:
        raise RenderError(f"settle manifest names no {', '.join(missing)} text")
    return {
        "manifest": {key: value for key, value in manifest.items() if key not in SETTLE_DATA_KEYS},
        **data,
        # The one structural fact the template branches on, so the template-only render takes the same branch.
        "absence": str(data["disputed_spans_text"]).startswith("- absence: true\n"),
    }


def _lexical_context(reader: ManifestReader, manifest: dict[str, Any]) -> dict[str, Any]:
    """The public, single-word candidate export; never a private reference extraction."""
    packet = reader.pin_json("inputs.candidates")
    if (
        not isinstance(packet, dict)
        or set(packet) != {"word", "lemma", "pos", "candidates_sha256", "candidates"}
        or packet["word"] != manifest["word"]
        or not all(isinstance(packet[k], str) and packet[k].strip() for k in ("lemma", "pos"))
        or not isinstance(packet["candidates"], list)
        or not packet["candidates"]
    ):
        raise RenderError("lexical_candidates_invalid")
    encoded = json.dumps(packet["candidates"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    if compute_sha256(encoded) != packet["candidates_sha256"]:
        raise RenderError("lexical_candidates_digest_mismatch")
    fields = {"table", "id", "row_sha256", "span_index", "atom_index", "span", "labels", "definitions"}
    for candidate in packet["candidates"]:
        if (
            not isinstance(candidate, dict)
            or set(candidate) != fields
            or candidate["table"] != "dmklinger_uk_en"
            or not isinstance(candidate["row_sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", candidate["row_sha256"])
            or not all(type(candidate[k]) is int and candidate[k] >= 0 for k in ("id", "span_index", "atom_index"))
            or not isinstance(candidate["span"], str)
            or not candidate["span"].strip()
            or not all(isinstance(candidate[k], list) and all(isinstance(v, str) for v in candidate[k])
                       for k in ("labels", "definitions"))
        ):
            raise RenderError("lexical_candidates_invalid")
    return {"lexical_packet_text": json.dumps(packet, ensure_ascii=False, indent=2)}


#: Context entries that come from the manifest itself, not from the content of a pinned file.
MANIFEST_CONTEXT_KEYS = frozenset(
    {
        "manifest",
        "manifest_sha256",
        "review_tools",
        "review_access",
        "learner_state_sha256",
        "previous_attempt_id",
        "review_id",
        "attempt_id",
        "a1_trial_review",
    }
)
#: What stands for pinned content in the template-only render.
SENTINEL = "PINNED-DATUM"


def _sentinel(value: Any) -> Any:
    if isinstance(value, str):
        return SENTINEL
    if isinstance(value, dict):
        return {key: _sentinel(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_sentinel(item) for item in value] or [{"n": 1, "path": SENTINEL, "content": SENTINEL}]
    return value


def sentinel_context(context: dict[str, Any]) -> dict[str, Any]:
    """The render context with every piece of pinned content replaced by one sentinel string.

    Structure is kept (lists keep their length, an empty one gets a single item so loop bodies
    render too), so rendering it yields exactly the text the template itself produces.
    """
    return {key: value if key in MANIFEST_CONTEXT_KEYS else _sentinel(value) for key, value in context.items()}


@dataclass(frozen=True)
class Rendering:
    """A rendered prompt with what the checker needs to prove it is exact and clean."""

    prompt: str
    prompt_sha256: str
    #: The same template rendered with every pinned datum replaced by ``SENTINEL``: template-produced text only.
    template_text: str
    #: The pinned files read, then the templates rendered (each also in ``template_sha256``).
    files_read: list[Path]
    root: Path
    #: sha256 of the bytes of every template the render used, by resolved path.
    template_sha256: dict[Path, str]
    #: Trusted machinery dependencies are neither learner pins nor template text.
    machinery_dependencies: dict[str, Any]


def render(
    manifest_source: Path | str | dict[str, Any],
    template_name: str | None = None,
    *,
    repo_root: Path | None = None,
    prompts_dir: Path | None = None,
    review_id: str | None = None,
    attempt_id: str | None = None,
    review_access: str = "full",
    rules_context: tuple[str, dict[str, Any]] | None = None,
) -> Rendering:
    """Render a reviewer prompt from the manifest's pins alone.

    The manifest must match its schema and every pin must be eligible (``eligibility.pin_refusals``), then each
    file is read only through its pin and only when its bytes hash to the pinned sha256. Templates come only
    from the fixed ``*.md.j2`` set of the prompts directory, each recorded with its sha256.

    ``review_id``/``attempt_id`` (#8996) are this dispatch's identifiers, echoed into the ``attempt`` block a
    return template prints (``TEMPLATES_REQUIRING_ATTEMPT_IDS``) so the validator can match the seat's return
    against its own receipt ledger instead of a guess. Rendering one of those templates without both, or with
    either not a valid attempt token, is refused by name before anything is read.

    Historical consumers may supply a context validated by ``recorded_core_context``.
    Fresh renders use the current core; admission and launch independently require it.
    """
    if review_access not in {"full", "isolated"}:
        raise RenderError("review_access_invalid")
    try:
        core_prefix, core_dependency = trusted_core_context() if rules_context is None else rules_context
    except ReviewContractError as exc:
        raise RenderError(str(exc)) from exc
    root = (repo_root or REPO_ROOT).resolve()
    p_dir = (prompts_dir or PROMPTS_DIR).resolve()

    if isinstance(manifest_source, (str, Path)):
        mpath = (root / manifest_source).resolve() if not Path(manifest_source).is_absolute() else Path(manifest_source)
        manifest_bytes = mpath.read_bytes()
        manifest_sha256 = compute_sha256(manifest_bytes)
        manifest_doc = yaml.safe_load(manifest_bytes.decode("utf-8"))
    elif isinstance(manifest_source, dict):
        manifest_doc = manifest_source
        manifest_bytes = yaml.safe_dump(manifest_doc, allow_unicode=False, sort_keys=True).encode("utf-8")
        manifest_sha256 = manifest_doc.get("manifest_sha256") or compute_sha256(manifest_bytes)
    else:
        raise RenderError(f"invalid manifest source: {type(manifest_source)}")

    refusals = pin_refusals(manifest_doc, root)
    if refusals:
        raise PinIneligibleError(refusals)
    sources = template_sources(p_dir)
    reader = ManifestReader(manifest_doc, repo_root=root)
    resolved_template = resolve_template_name(manifest_doc, template_name)

    if resolved_template in TEMPLATES_REQUIRING_ATTEMPT_IDS:
        if not review_id or not attempt_id:
            raise MissingAttemptIdsError(
                f"{resolved_template} prints an attempt block naming review_id and attempt_id for dispatch; "
                "both are required (pass --review-id/--attempt-id, or review_id=/attempt_id= to render())"
            )
        for name, value in (("review_id", review_id), ("attempt_id", attempt_id)):
            if not ATTEMPT_TOKEN.fullmatch(value):
                raise MissingAttemptIdsError(f"{name} is not a valid attempt token: {value!r}")

    loader = _RecordingLoader(sources)
    env = ImmutableSandboxedEnvironment(
        loader=loader,
        undefined=StrictUndefined,
        autoescape=jinja2.select_autoescape(
            enabled_extensions=("html", "htm", "xml"), default_for_string=False, default=False
        ),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["fence"] = data_fence
    env.globals["fence"] = data_fence
    env.filters["data_fence"] = data_fence
    env.globals["data_fence"] = data_fence

    try:
        tmpl = env.get_template(resolved_template)
    except jinja2.TemplateNotFound as exc:
        raise RenderError(f"template not found in {p_dir.as_posix()}: {resolved_template}") from exc
    except jinja2.TemplateSyntaxError as exc:
        raise TemplateReadError(f"template {resolved_template} does not parse: {exc}") from exc

    context = _build_context(
        manifest_doc, manifest_sha256, reader, review_id=review_id, attempt_id=attempt_id, review_access=review_access
    )
    try:
        rendered = core_prefix + tmpl.render(**context)
        template_text = tmpl.render(**sentinel_context(context))
    except jinja2.TemplateNotFound as exc:
        raise TemplateReadError(
            f"template {resolved_template} names a file outside the fixed template set: {exc}"
        ) from exc
    except jinja2.TemplateError as exc:
        raise TemplateReadError(f"template {resolved_template} does not render: {exc}") from exc
    template_sha256 = {(p_dir / name).resolve(): sha for name, sha in loader.loaded.items()}
    return Rendering(
        prompt=rendered,
        prompt_sha256=compute_sha256(rendered.encode("utf-8")),
        template_text=template_text,
        files_read=[*reader.files_read, *template_sha256],
        root=root,
        template_sha256=template_sha256,
        machinery_dependencies={"rules_core": core_dependency},
    )


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()


def render_prompt(
    manifest_source: Path | str | dict[str, Any],
    template_name: str | None = None,
    *,
    repo_root: Path | None = None,
    output_path: Path | None = None,
    prompts_dir: Path | None = None,
    review_id: str | None = None,
    attempt_id: str | None = None,
    review_access: str = "full",
) -> tuple[str, str, list[Path]]:
    """Render a reviewer prompt from manifest inputs and write prompt sha256 beside it.

    With ``output_path``, the ``<prompt>.files_read.json`` sidecar also carries the render record
    (``render_contract.render_record``) a ``--review-attempt`` dispatch checks before it runs the prompt (#9163).

    Returns:
        tuple[rendered_prompt, prompt_sha256, files_read]
    """
    rendering = render(
        manifest_source,
        template_name,
        repo_root=repo_root,
        prompts_dir=prompts_dir,
        review_id=review_id,
        attempt_id=attempt_id,
        review_access=review_access,
    )
    rendered, prompt_sha256, root = rendering.prompt, rendering.prompt_sha256, rendering.root

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rendered, encoding="utf-8")
        sidecar = out.with_name(f"{out.name}.sha256")
        sidecar.write_text(f"{prompt_sha256}\n", encoding="ascii")
        files_read_sidecar = out.with_name(f"{out.name}.files_read.json")
        rel_files = [_relative(f, root) for f in rendering.files_read]
        try:
            # What a review attempt dispatching this prompt must still match (#9163): this checkout's server code
            # and the templates this render loaded.
            contract = render_record(
                REPO_ROOT,
                (prompts_dir or PROMPTS_DIR),
                {path.name: sha for path, sha in rendering.template_sha256.items()},
                prompt_sha256,
                review_id=review_id,
                attempt_id=attempt_id,
                input_root=root,
                machinery_dependencies=rendering.machinery_dependencies,
            )
        except ReviewContractError as exc:
            raise RenderError(str(exc)) from exc
        read_record = {
            "files_read": rel_files,
            "template_sha256": {_relative(path, root): sha for path, sha in rendering.template_sha256.items()},
            "verifier_reads": [],  # the checker records what verification read
            RENDER_RECORD_KEY: contract,
        }
        files_read_sidecar.write_text(json.dumps(read_record, indent=2) + "\n", encoding="utf-8")

    return rendered, prompt_sha256, rendering.files_read


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Render a reviewer prompt from the attempt's authorized, hashed manifest inputs.\n"
            "Use before formal review dispatch; keep the prompt and render record together for admission."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.review.prompts.render lesson-2.manifest.yaml --output prompt.md "
            "--review-id R --attempt-id A\n"
            "  .venv/bin/python -m scripts.review.prompts.render plan-review.manifest.yaml --output plan-prompt.md "
            "--review-id plan-R --attempt-id plan-A\n\n"
            "Outputs: prompt text (stdout by default); --output writes the prompt, .sha256 and .files_read.json, "
            "including the attempt-bound render record.\n"
            "Exit codes: 0 rendered; 1 refused; 2 invalid arguments.\n"
            "Related: scripts.review.prompts.check; "
            "docs/runbooks/formal-review-attempt-isolation.md; #9012 #9242."
        ),
    )
    parser.add_argument("manifest", help="Attempt manifest YAML, e.g. lesson-2.manifest.yaml")
    parser.add_argument(
        "--template", "-t", default=None, help="Template name, e.g. lesson-review (default: inferred from manifest)"
    )
    parser.add_argument(
        "--output", "-o", default=None, help="Output prompt path, e.g. prompt.md (default: stdout, without sidecars)"
    )
    parser.add_argument("--repo-root", default=None, help="Pinned input checkout root (default: this repository)")
    parser.add_argument(
        "--review-id",
        default=None,
        help=(
            "This attempt's review id (#8996), printed in the attempt block of a plan/lesson/re-review/lexical "
            "template so the validator can match the seat's return to its receipt ledger. Required for those "
            "kinds; refused by name if missing. Default: None. Example: --review-id rev-20260922-001"
        ),
    )
    parser.add_argument(
        "--attempt-id",
        default=None,
        help=(
            "This attempt's attempt id (#8996), printed beside --review-id in the same attempt block. "
            "Required together with --review-id for plan/lesson/re-review/lexical templates. "
            "Default: None. Example: --attempt-id claude-att-1"
        ),
    )
    parser.add_argument(
        "--review-access",
        choices=("full", "isolated"),
        default="full",
        help="Access policy for prompt bytes and tools (default: full).",
    )
    args = parser.parse_args(argv)

    root = Path(args.repo_root) if args.repo_root else REPO_ROOT
    out = Path(args.output) if args.output else None

    try:
        rendered, prompt_sha256, _ = render_prompt(
            args.manifest,
            template_name=args.template,
            repo_root=root,
            output_path=out,
            review_id=args.review_id,
            attempt_id=args.attempt_id,
            review_access=args.review_access,
        )
    except RenderError as exc:
        print(f"FAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    if out:
        print(f"Prompt written: {out} ({prompt_sha256})")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    sys.exit(main())
