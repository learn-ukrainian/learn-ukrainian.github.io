"""Publication rights from the existing textbook acquisition registry.

Pack provenance and inline ``publish`` claims never grant permission. Grounding
records remain usable without a right; only publication as a quote needs one.

Owned sources whose overlay entry carries ``excerpts: registry_admitted`` (#10106)
may print only excerpts the registry itself admits, by exact chunk and digest, as an
example sentence or gloss (the ``ulp_private`` display rule). Their caps,
denominators and logical units are registry data; a pack, plan or writer never
supplies a kind, a cap or a denominator.
"""

import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from . import codes

REPO_ROOT = Path(__file__).resolve().parents[3]
# Registry files, relative to the build root a caller passes as ``repo_root`` (default: this checkout).
REGISTRY_FILE = "docs/l2-uk-direct/textbook-selection.yaml"
OWNED_RIGHTS_FILE = "registry/sources/owned-rights.yaml"
REGISTRY_PATH = REPO_ROOT / REGISTRY_FILE
OWNED_RIGHTS_PATH = REPO_ROOT / OWNED_RIGHTS_FILE
EXCERPT_FIELD = "excerpts"
EXCERPT_ADMISSION = "registry_admitted"
EXCERPT_KINDS = frozenset({"example_sentence", "gloss"})
EXCERPT_ATTRIBUTION = "resource-credit"
# A textbook's explicit printed-page mapping: an offset, a spread width, or the no-folio marker.
NO_FOLIO = "printed_folio"
PAGE_MAPPING_FIELDS = ("printed_page_offset", "printed_pages_per_pdf_page", NO_FOLIO)
# Tracked Atlas site data that already prints source sentences: (path, row list key, text key, provenance key).
SITE_DATA = (
    ("site/src/data/lexicon-sentence-inventory.json", "rows", "sentence", "provenance"),
    ("site/src/data/lexicon-daily-pool.json", None, "example", "exampleProvenance"),
)


class _UniqueRightsLoader(yaml.SafeLoader):
    """A duplicate key must never withdraw a protected identity silently."""

    def construct_mapping(self, node, deep=False):
        keys = [self.construct_object(key, deep=deep) for key, _ in node.value]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate rights key")
        return super().construct_mapping(node, deep=deep)


def load_owned_rights(repo_root: Path | None = None) -> dict[str, dict]:
    """Read the mandatory rights overlay of the build root, including on injected-registry calls.

    No cache: withdrawals and malformed revisions are effective on the next
    publication check. This record can deny quotes, never grant them:
    ``excerpts: registry_admitted`` only defers to the registry's per-excerpt admission.
    """
    path = OWNED_RIGHTS_PATH if repo_root is None else repo_root / OWNED_RIGHTS_FILE
    try:
        document = yaml.load(path.read_text(encoding="utf-8"), Loader=_UniqueRightsLoader)
        entries = document.get("sources") if isinstance(document, dict) else None
        if (
            type(document.get("schema")) is not int
            or document["schema"] != 1
            or not isinstance(entries, dict)
            or not entries
        ):
            raise ValueError("invalid rights document")
        for slug, entry in entries.items():
            if (
                not isinstance(slug, str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
                or not isinstance(entry, dict)
                or entry.get("rights") not in {"owned_cite_only", "private_permission"}
                or set(entry) - {"rights", "title", "author", EXCERPT_FIELD}
                or (EXCERPT_FIELD in entry and (entry["rights"], entry[EXCERPT_FIELD]) != ("owned_cite_only", EXCERPT_ADMISSION))
                or (entry["rights"] == "private_permission" and set(entry) != {"rights"})
                or ("title" in entry and (not isinstance(entry["title"], str) or not entry["title"].strip()))
                or ("author" in entry and not isinstance(entry["author"], str))
            ):
                raise ValueError("invalid rights entry")
        return entries
    except (OSError, ValueError, TypeError, AttributeError, yaml.YAMLError):
        raise ValueError(f"{codes.OWNED_RIGHTS_UNREADABLE}: cannot validate owned rights") from None


def _owned_entry(record: dict, *, quote: bool = False, repo_root: Path | None = None) -> dict | None:
    """Resolve non-overridable denials before any textbook-selection grant."""
    entry = load_owned_rights(repo_root).get((record.get("source") or {}).get("file"))
    if entry is not None:
        if quote and entry.get(EXCERPT_FIELD) != EXCERPT_ADMISSION:
            raise ValueError(f"{codes.OWNED_QUOTE_REFUSED}: owned text is reference only")
        if entry["rights"] == "private_permission":
            raise ValueError(f"{codes.PRIVATE_CITATION_REFUSED}: private reference cannot be cited")
    return entry


@lru_cache(maxsize=8)
def _parse_registry(path: Path, fingerprint: tuple[int, int, int]) -> dict[str, Any]:
    """Parse once per file revision; the stat fingerprint invalidates withdrawals."""
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError):
        raise ValueError(f"{codes.PUBLICATION_REGISTRY_UNREADABLE}: cannot parse source registry") from None
    entries = document.get("sources") if isinstance(document, dict) else None
    if not isinstance(entries, dict) or any(not isinstance(entry, dict) for entry in entries.values()):
        raise ValueError(f"{codes.PUBLICATION_REGISTRY_UNREADABLE}: invalid sources mapping")
    for key, entry in entries.items():
        # A citable book without its own mapping would print the PDF index as a guessed page.
        mapping = {field for field in PAGE_MAPPING_FIELDS if field in entry}
        if "title_provenance" in entry and (
            not mapping or (NO_FOLIO in mapping and (mapping != {NO_FOLIO} or entry[NO_FOLIO] != "absent"))
        ):
            raise ValueError(f"{codes.PUBLICATION_REGISTRY_UNREADABLE}: {key} lacks one printed page mapping")
    return entries


def load_registry(path: Path | None = None, *, repo_root: Path | None = None) -> dict[str, Any]:
    """Load the build root's registry (cached exact keys), preserving typed errors and isolating caller mutations."""
    path = path or (REGISTRY_PATH if repo_root is None else repo_root / REGISTRY_FILE)
    try:
        stat = path.stat()
    except OSError:
        raise ValueError(f"{codes.PUBLICATION_REGISTRY_UNREADABLE}: cannot read source registry") from None
    return deepcopy(_parse_registry(path, (stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size)))


def source_attribution(record: dict, registry: dict | None = None, *, repo_root: Path | None = None) -> str:
    """One strict Ukrainian textbook citation, required for printed quotes.

    Metadata is registry-owned. This formats a citation, never grants quote rights.
    Grade ranges keep two positive integer endpoints rather than a string grade.
    The pack's page is a PDF page index. A two-page spread cites both printed pages.
    The registry file is refused when a cited book lacks an explicit page mapping;
    ``printed_folio: absent`` declares a book with no verifiable folio, cited at its PDF index.
    """
    _owned_entry(record, repo_root=repo_root)
    entries = load_registry(repo_root=repo_root) if registry is None else registry
    source = record.get("source") or {}
    entry = entries.get(source.get("file"))
    try:
        if (
            not isinstance(entry, dict)
            or entry.get("file") != source.get("file")
            or entry.get("kind") != source.get("kind")
        ):
            raise ValueError("unregistered source")
        author, title = entry.get("author"), entry.get("title")
        provenance = entry.get("title_provenance")
        if (
            not isinstance(author, str)
            or not author.strip()
            or not isinstance(title, str)
            or not title.strip()
            or re.search(r"[A-Za-z]", title + author)
            or title == source.get("file")
            or not isinstance(provenance, dict)
            or not (provenance.get("url") or provenance.get("chunk_id"))
        ):
            raise ValueError("unconfirmed bibliography")
        grade, year, page = entry.get("grade"), entry.get("year"), source.get("page")
        if type(page) is not int or page < 1 or any(type(value) is not int or value < 1 for value in (grade, year)):
            raise ValueError("invalid grade, year or page")
        offset = entry.get("printed_page_offset", 0)
        pages_per_pdf_page = entry.get("printed_pages_per_pdf_page", 1)
        if type(offset) is not int or type(pages_per_pdf_page) is not int or pages_per_pdf_page not in (1, 2):
            raise ValueError("invalid printed page mapping")
        printed_page = pages_per_pdf_page * page - offset
        if printed_page < 1:
            raise ValueError("no positive printed page for this PDF page")
        page_label = str(printed_page)
        if pages_per_pdf_page == 2:
            page_label = f"{printed_page}–{printed_page + 1}"
        grade_end, part = entry.get("grade_end"), entry.get("part")
        if grade_end is not None and (type(grade_end) is not int or grade_end < grade):
            raise ValueError("invalid grade range")
        if part is not None and (type(part) is not int or part < 1):
            raise ValueError("invalid part")
        grades = f"{grade}–{grade_end}" if grade_end is not None else str(grade)
        part_label = f", ч. {part}" if part is not None else ""
        return f"{author}, «{title}», {grades} клас{part_label}, {year}, с. {page_label}"
    except (TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"{codes.PUBLICATION_ATTRIBUTION}: {record.get('id')} incomplete source attribution") from exc


def resource_citation(
    record: dict, registry: dict | None = None, *, repo_root: Path | None = None
) -> dict[str, str] | None:
    """Return registry-owned resource metadata without requiring quote permission.

    Sources without citable metadata are omitted; registry read failures still
    propagate. A credit never admits the record's quote or supports text.
    """
    owned = _owned_entry(record, repo_root=repo_root)
    entries = load_registry(repo_root=repo_root) if registry is None else registry
    source = record.get("source") or {}
    entry = entries.get(source.get("file"))
    if isinstance(entry, dict) and entry.get("file") == source.get("file") and entry.get("kind") == source.get("kind"):
        credit = entry.get("resource_credit")
        if isinstance(credit, dict):
            title, url = credit.get("title"), credit.get("url")
            if isinstance(title, str) and title.strip() and isinstance(url, str) and url.startswith("https://"):
                author = credit.get("author")
                if author is not None:
                    if not isinstance(author, str) or not author.strip():
                        return None
                    title = f"{author}, «{title}»"
                episode = (
                    record.get("episode_url") or record.get("url") or source.get("episode_url") or source.get("url")
                )
                description = ""
                if (
                    credit.get("episode_links")
                    and isinstance(episode, str)
                    and re.fullmatch(r"https://www\.ukrainianlessons\.com/[^\s<>\[\]()]*", episode)
                ):
                    description = f"<{episode}>"
                return {"title": title, "url": url, "description": description}
    if owned is not None and entry is None and source.get("kind") == "textbook":
        # Registry-owned bibliography only; pack text and private locators can
        # never supply a title. Owned books need no school-grade attribution.
        title = owned.get("title", "Owned reference")
        if owned.get("author"):
            title = f"{owned['author']}, «{title}»"
        return {"title": title, "url": "", "description": ""}
    try:
        return {
            "title": source_attribution(record, entries, repo_root=repo_root),
            "url": "",
            "description": "",
        }
    except ValueError:
        return None


def quote_attribution(record: dict, registry: dict | None = None, *, repo_root: Path | None = None) -> str:
    """Validate one excerpt and return its required, source-bound attribution.

    limit_chars measures the original excerpt's Unicode characters, before
    normalization or stress annotation. No truncation or pack-provided policy.
    """
    owned = _owned_entry(record, quote=True, repo_root=repo_root)
    entries = load_registry(repo_root=repo_root) if registry is None else registry
    source = record.get("source") or {}
    entry = entries.get(source.get("file"))
    if owned is not None:
        return _admitted_excerpt(record, entry).attribution
    right = entry.get("publish") if isinstance(entry, dict) else None
    if (
        not isinstance(right, dict)
        or right.get("allowed") is not True
        or entry.get("kind") != source.get("kind")
        or entry.get("file") != source.get("file")
    ):
        raise ValueError(f"{codes.PUBLICATION_RIGHT}: {record.get('id')} source has no publication right")
    limit = right.get("limit_chars")
    quote = record.get("quote")
    if type(limit) is not int or limit < 1 or not isinstance(quote, str) or not quote:
        raise ValueError(f"{codes.PUBLICATION_RIGHT}: {record.get('id')} invalid excerpt or publication limit")
    if len(quote) > limit:
        raise ValueError(
            f"{codes.PUBLICATION_LIMIT}: {record.get('id')} excerpt has {len(quote)} characters; limit {limit}"
        )
    if right.get("attribution") != "ukrainian-short":
        raise ValueError(f"{codes.PUBLICATION_ATTRIBUTION}: {record.get('id')} unsupported attribution format")
    return source_attribution(record, entries, repo_root=repo_root)


def audio_attribution(record: dict) -> dict[str, str]:
    """Return the linked credit for a playable audio record."""
    source = record.get("audio_source")
    if source is None:
        raise ValueError(f"audio_attribution_missing: {record.get('id')} needs audio_source")

    author = source.get("author") if isinstance(source, dict) else None
    url = source.get("url") if isinstance(source, dict) else None
    publisher = record.get("channel")
    if (
        not isinstance(author, str)
        or not author.strip()
        or not isinstance(publisher, str)
        or not publisher.strip()
        or not isinstance(url, str)
        or not url.startswith("https://")
        or re.search(r"[\s\\\x00-\x1f\x7f]", url)
    ):
        raise ValueError(f"audio_attribution_invalid: {record.get('id')} needs an author, publisher and HTTPS source page")
    try:
        page = urlsplit(url)
        if not page.hostname or "%" in page.netloc or page.username is not None or page.port == 0:
            raise ValueError
    except ValueError:
        raise ValueError(f"audio_attribution_invalid: {record.get('id')} needs an HTTPS source page") from None
    return {"text": f"Audio: {author.strip()}, {publisher.strip()}", "url": url}


def quoted_records(plan: dict) -> dict[str, str]:
    """Map planned quote refs to step ids; explains-only citations are grounding."""
    refs = {}
    for lesson in plan.get("lessons", [plan]):
        for step in lesson.get("steps", []):
            if "quote" in (step.get("needs") or []):
                citations = [*(step.get("evidence") or []), *(step.get("explains") or [])]
                if step.get("ref"):
                    citations.append(step["ref"])
                refs.update({ref: step.get("id", "") for ref in citations if ref.startswith("T-")})
    return refs


# ---------------------------------------------------------------------------
# Owned attributed excerpts (#10106): registry-admitted example sentences and
# glosses under per-excerpt, per-lesson and course-wide caps.
# ---------------------------------------------------------------------------

_PUBLISH_KEYS = frozenset(
    {
        "allowed",
        "display_rule",
        "kinds",
        "limit_chars",
        "lesson",
        "lesson_group",
        "course",
        "unit",
        "canonical_chars",
        "attribution",
        "admitted_excerpts",
    }
)
_ADMISSION_KEYS = frozenset({"chunk_id", "sha256", "kind", "unit", "unit_chars"})


def nfc_length(text: str) -> int:
    """Excerpt size: NFC code points of the original excerpt, before stress annotation."""
    return len(unicodedata.normalize("NFC", text))


def _positive(value: Any) -> bool:
    return type(value) is int and value > 0


def _limit(value: Any, keys: tuple[str, str]) -> dict[str, int]:
    if not isinstance(value, dict) or set(value) != set(keys) or not all(_positive(value[key]) for key in keys):
        raise ValueError("invalid limit")
    return dict(value)


@dataclass(frozen=True)
class ExcerptPolicy:
    """One source's validated excerpt policy; every number is registry data."""

    file: str
    group: str
    kinds: frozenset[str]
    excerpt_chars: int
    lesson: dict[str, int]
    lesson_group: dict[str, int]
    course: dict[str, int]
    unit: dict[str, int]
    canonical_chars: int
    admitted: dict[tuple[str, str], dict[str, Any]]
    attribution: str

    @property
    def course_cap(self) -> int:
        return min(self.course["max_chars"], self.canonical_chars // self.course["per_chars"])

    def unit_cap(self, unit_chars: int) -> int:
        return min(self.unit["max_chars"], unit_chars // self.unit["per_chars"])


def excerpt_credit(entry: dict, file: str) -> str:
    """Registry-owned author, title and public link; returns the printed attribution."""
    credit = entry.get("resource_credit") if isinstance(entry, dict) else None
    author = credit.get("author") if isinstance(credit, dict) else None
    title = credit.get("title") if isinstance(credit, dict) else None
    url = credit.get("url") if isinstance(credit, dict) else None
    if not all(isinstance(value, str) and value.strip() for value in (author, title, url)) or not str(url).startswith(
        "https://"
    ):
        raise ValueError(f"{codes.PUBLICATION_ATTRIBUTION}: {file} lacks registry author, title or public link")
    return f"{author}, «{title}»"


def excerpt_policy(entry: Any, file: str) -> ExcerptPolicy:
    """Validate one registry excerpt policy exactly; anything malformed is no right at all."""
    try:
        if not isinstance(entry, dict) or entry.get("file") != file or entry.get("kind") != "textbook":
            raise ValueError("unregistered source")
        right = entry.get("publish")
        if not isinstance(right, dict) or set(right) != _PUBLISH_KEYS or right["allowed"] is not True:
            raise ValueError("invalid publish block")
        kinds = right["kinds"]
        if (
            not isinstance(right["display_rule"], str)
            or not right["display_rule"].strip()
            or not isinstance(kinds, list)
            or len(set(kinds)) != len(kinds)
            or not set(kinds) <= EXCERPT_KINDS
            or not _positive(right["limit_chars"])
            or not _positive(right["canonical_chars"])
            or right["attribution"] != EXCERPT_ATTRIBUTION
            or not isinstance(right["admitted_excerpts"], list)
        ):
            raise ValueError("invalid policy")
        admitted: dict[tuple[str, str], dict[str, Any]] = {}
        units: dict[int, int] = {}
        chunks: dict[str, int] = {}
        for item in right["admitted_excerpts"]:
            if (
                not isinstance(item, dict)
                or set(item) != _ADMISSION_KEYS
                or not isinstance(item["chunk_id"], str)
                or not item["chunk_id"].startswith(f"{file}_")
                or not isinstance(item["sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
                or item["kind"] not in kinds
                or not _positive(item["unit"])
                or not _positive(item["unit_chars"])
                or units.setdefault(item["unit"], item["unit_chars"]) != item["unit_chars"]
                or chunks.setdefault(item["chunk_id"], item["unit"]) != item["unit"]
                or (item["chunk_id"], item["sha256"]) in admitted
            ):
                raise ValueError("invalid admission")
            admitted[item["chunk_id"], item["sha256"]] = dict(item)
        policy = ExcerptPolicy(
            file=file,
            group=right["display_rule"],
            kinds=frozenset(kinds),
            excerpt_chars=right["limit_chars"],
            lesson=_limit(right["lesson"], ("count", "chars")),
            lesson_group=_limit(right["lesson_group"], ("count", "chars")),
            course=_limit(right["course"], ("max_chars", "per_chars")),
            unit=_limit(right["unit"], ("max_chars", "per_chars")),
            canonical_chars=right["canonical_chars"],
            admitted=admitted,
            attribution="",
        )
    except KeyError, TypeError, ValueError, AttributeError:
        raise ValueError(f"{codes.PUBLICATION_RIGHT}: {file} has no valid excerpt policy") from None
    return replace(policy, attribution=excerpt_credit(entry, file))


@dataclass(frozen=True)
class Admission:
    """One quote record the registry admits, measured from its own bytes."""

    policy: ExcerptPolicy
    kind: str
    unit: int
    unit_chars: int
    chars: int

    @property
    def attribution(self) -> str:
        return self.policy.attribution


def _admitted_excerpt(record: dict, entry: Any) -> Admission:
    """Admit only an exact registry-listed example sentence or gloss; refuse every other excerpt."""
    source = record.get("source") or {}
    file, chunk_id, quote = source.get("file"), source.get("chunk_id"), record.get("quote")
    if not isinstance(file, str) or source.get("kind") != "textbook":
        raise ValueError(f"{codes.PUBLICATION_RIGHT}: {record.get('id')} source kind differs from its registry entry")
    right = entry.get("publish") if isinstance(entry, dict) else None
    listed = right.get("admitted_excerpts") if isinstance(right, dict) else None
    if not isinstance(quote, str) or not quote or not isinstance(chunk_id, str):
        quote, chunk_id = "", ""
    digest = hashlib.sha256(quote.encode("utf-8")).hexdigest()
    if (
        not quote
        or not isinstance(listed, list)
        or not any(
            isinstance(item, dict) and (item.get("chunk_id"), item.get("sha256")) == (chunk_id, digest)
            for item in listed
        )
    ):
        raise ValueError(
            f"{codes.OWNED_QUOTE_REFUSED}: {record.get('id')} owned text is reference only; "
            "the registry admits no example sentence or gloss at this chunk and digest"
        )
    policy = excerpt_policy(entry, file)
    item = policy.admitted[chunk_id, digest]
    chars = nfc_length(quote)
    if chars > policy.excerpt_chars:
        raise ValueError(
            f"{codes.PUBLICATION_LIMIT}: {record.get('id')} excerpt has {chars} characters; limit {policy.excerpt_chars}"
        )
    return Admission(policy, item["kind"], item["unit"], item["unit_chars"], chars)


def excerpt_sources(repo_root: Path | None = None) -> list[str]:
    """The overlay's exact denominator of sources that may print registry-admitted excerpts."""
    return sorted(slug for slug, entry in load_owned_rights(repo_root).items() if entry.get(EXCERPT_FIELD) == EXCERPT_ADMISSION)


@dataclass(frozen=True)
class Print:
    """One planned learner print of a pack record.

    ``path``: ``quote`` (a step that needs a quote prints each T- record it cites, once per
    step), ``example`` (a step that needs an example prints each EX- record it cites),
    ``recap`` (a recap task's ``learner_reads``) or ``activity`` (an activity's
    ``learner_reads``, once per activity, charged to the earliest step whose ``practice``
    links it, else the lesson's last step). ``selection`` holds the words a word selector
    prints, joined by `` / ``, instead of the whole record.
    """

    lesson: str
    step: str
    ref: str
    path: str
    selection: tuple[str, ...] | None = None


def _listed(mapping: dict, key: str, where: str) -> list:
    """A plan list field: absent is empty; a present non-list (null included) is a typed refusal, never empty."""
    if key not in mapping:
        return []
    value = mapping[key]
    if not isinstance(value, list):
        raise ValueError(f"{codes.PUBLICATION_PLAN_UNRESOLVED}: {where} {key} is malformed")
    return value


def _learner_reads(mapping: dict, where: str) -> list[tuple[str, tuple[str, ...] | None]]:
    """(ref, selected words or None) per declared learner read; a malformed list is a typed refusal."""
    found = []
    for selection in _listed(mapping, "learner_reads", where):
        read, words = (
            (selection.get("ref"), selection.get("words")) if isinstance(selection, dict) else (selection, None)
        )
        if not isinstance(read, str) or (
            isinstance(selection, dict)
            and (not isinstance(words, list) or not all(isinstance(word, str) for word in words))
        ):
            raise ValueError(f"{codes.PUBLICATION_PLAN_UNRESOLVED}: {where} learner_reads is malformed")
        found.append((read, None if words is None else tuple(words)))
    return found


def plan_occurrences(plan: dict) -> list[Print]:
    """Every planned print; a record printed in several places counts each time.

    A malformed plan shape is a typed refusal, never a silent undercount.
    """
    lessons = plan.get("lessons", [plan]) if isinstance(plan, dict) else None
    if not isinstance(lessons, list) or not all(isinstance(lesson, dict) for lesson in lessons):
        raise ValueError(f"{codes.PUBLICATION_PLAN_UNRESOLVED}: plan lessons are malformed")
    found = []
    for index, lesson in enumerate(lessons, 1):
        lesson_key = str(lesson.get("n", index))
        steps = _listed(lesson, "steps", f"lesson {lesson_key}")
        activities = _listed(lesson, "activities", f"lesson {lesson_key}")
        if not all(isinstance(item, dict) for item in [*steps, *activities]):
            raise ValueError(
                f"{codes.PUBLICATION_PLAN_UNRESOLVED}: lesson {lesson_key} steps or activities are malformed"
            )
        for step in steps:
            step_id = str(step.get("id", ""))
            cited = [*_listed(step, "evidence", step_id), *_listed(step, "explains", step_id), step.get("ref")]
            needs = _listed(step, "needs", step_id)
            for path, prefix in (("quote", "T-"), ("example", "EX-")):
                if path in needs:
                    for ref in dict.fromkeys(ref for ref in cited if isinstance(ref, str) and ref.startswith(prefix)):
                        found.append(Print(lesson_key, step_id, ref, path))
            task = step.get("task", {})
            if not isinstance(task, dict):
                raise ValueError(f"{codes.PUBLICATION_PLAN_UNRESOLVED}: {step_id} task is malformed")
            for read, words in _learner_reads(task, step_id):
                found.append(Print(lesson_key, step_id, read, "recap", words))
        for activity in activities:
            activity_id = activity.get("id")
            # The activity renders once, however many steps link it (review gate C21's step rule).
            linked = (
                str(step.get("id", ""))
                for step in steps
                if activity_id in _listed(step, "practice", str(step.get("id", "")))
            )
            step_id = next(linked, str(steps[-1].get("id", "")) if steps else "")
            for read, words in _learner_reads(activity, f"activity {activity_id}"):
                found.append(Print(lesson_key, step_id, read, "activity", words))
    return found


@dataclass(frozen=True)
class Usage:
    """One admitted excerpt print in one lesson of one module, measured by what prints."""

    module: str
    lesson: str
    step: str
    ref: str
    file: str
    chunk_id: str
    chars: int
    unit: int
    unit_chars: int
    policy: ExcerptPolicy


def measure(
    module: str,
    prints: list[Print],
    texts: dict[str, dict],
    registry: dict,
    examples: dict[str, dict] | None = None,
    *,
    exercises: dict[str, dict] | None = None,
    repo_root: Path | None = None,
) -> tuple[list[Usage], list[tuple[Print, str]]]:
    """Measure the owned-excerpt prints among planned prints; other sources keep their own check.

    An owned source prints only through an admitted text record: the example and exercise records of
    every source the overlay names never print, whether or not it admits excerpts (a
    withdrawn admission keeps them refused). Returns the admitted usages and the refusals
    as (print, typed message).
    """
    owned = load_owned_rights(repo_root)
    excerpt = {slug for slug, entry in owned.items() if entry.get(EXCERPT_FIELD) == EXCERPT_ADMISSION}
    usages, errors = [], []
    examples = examples or {}
    exercises = exercises or {}
    for item in prints:
        record = texts.get(item.ref) or examples.get(item.ref) or exercises.get(item.ref)
        source = record.get("source") if isinstance(record, dict) else None
        file = source.get("file") if isinstance(source, dict) else None
        if not isinstance(record, dict) or not isinstance(source, dict) or file not in owned:
            continue
        if item.ref not in texts:
            kind = "example" if item.ref in examples else "exercise"
            errors.append(
                (
                    item,
                    f"{codes.OWNED_QUOTE_REFUSED}: {item.ref} owned-source {kind} records never print; "
                    "quote a registry-admitted text record instead",
                )
            )
            continue
        if file not in excerpt:
            continue  # an owned text record outside the excerpt sources: quote_attribution refuses it
        try:
            admission = _admitted_excerpt(record, registry.get(file))
            chars = admission.chars if item.selection is None else nfc_length(" / ".join(item.selection))
            if chars > admission.policy.excerpt_chars:
                raise ValueError(
                    f"{codes.PUBLICATION_LIMIT}: {item.ref} prints {chars} characters; limit {admission.policy.excerpt_chars}"
                )
        except ValueError as exc:
            errors.append((item, str(exc)))
            continue
        usages.append(
            Usage(
                module,
                item.lesson,
                item.step,
                item.ref,
                file,
                source["chunk_id"],
                chars,
                admission.unit,
                admission.unit_chars,
                admission.policy,
            )
        )
    return usages, errors


def lesson_budget_errors(usages: list[Usage]) -> list[str]:
    """Per lesson: each source's and all named sources' print count and characters; equality passes."""
    errors = []
    lessons: dict[tuple[str, str], list[Usage]] = defaultdict(list)
    for usage in usages:
        lessons[usage.module, usage.lesson].append(usage)
    for (module, lesson), found in sorted(lessons.items()):
        by_file: dict[str, list[Usage]] = defaultdict(list)
        by_group: dict[str, list[Usage]] = defaultdict(list)
        for usage in found:
            by_file[usage.file].append(usage)
            by_group[usage.policy.group].append(usage)
        for file, items in sorted(by_file.items()):
            limit, chars = items[0].policy.lesson, sum(item.chars for item in items)
            if len(items) > limit["count"] or chars > limit["chars"]:
                errors.append(
                    f"{codes.EXCERPT_LESSON_BUDGET}: {module} lesson {lesson} prints {len(items)} excerpts, "
                    f"{chars} characters from {file}; limit {limit['count']} and {limit['chars']}"
                )
        for group, items in sorted(by_group.items()):
            limits = {tuple(sorted(item.policy.lesson_group.items())) for item in items}
            if len(limits) != 1:
                errors.append(f"{codes.PUBLICATION_RIGHT}: {group} sources disagree on the shared lesson limit")
                continue
            limit, chars = items[0].policy.lesson_group, sum(item.chars for item in items)
            if len(items) > limit["count"] or chars > limit["chars"]:
                errors.append(
                    f"{codes.EXCERPT_LESSON_BUDGET}: {module} lesson {lesson} prints {len(items)} excerpts, "
                    f"{chars} characters from {group} sources; limit {limit['count']} and {limit['chars']}"
                )
    return errors


def printed_excerpt_errors(
    draft: dict,
    lesson: dict,
    texts: dict[str, dict],
    examples: dict[str, dict] | None = None,
    *,
    repo_root: Path | None = None,
) -> list[str]:
    """Assembly: a draft prints an owned excerpt only at a planned (step, record), at most once.

    The budgets are proved over planned prints, so this keeps actual prints within them;
    an example record of any source the overlay names never prints.
    """
    owned = load_owned_rights(repo_root)
    excerpt = {slug for slug, entry in owned.items() if entry.get(EXCERPT_FIELD) == EXCERPT_ADMISSION}
    planned = {(item.step, item.ref) for item in plan_occurrences({"lessons": [lesson]}) if item.path == "quote"}
    seen: set[tuple[str, str]] = set()
    errors = []
    for step in draft.get("steps") or []:
        for block in step.get("blocks") or []:
            kind = block.get("kind") if isinstance(block, dict) else None
            ref = block.get("ref") if kind in {"quote", "example"} else None
            pool = texts if kind == "quote" else (examples or {})
            guarded = owned if kind == "example" else excerpt
            if not isinstance(ref, str) or ((pool.get(ref) or {}).get("source") or {}).get("file") not in guarded:
                continue
            key = (str(step.get("id", "")), ref)
            if kind == "example" or key not in planned or key in seen:
                errors.append(
                    f"{codes.EXCERPT_LESSON_BUDGET}: step {key[0]} prints owned excerpt {ref} "
                    "as an example, where the plan does not list it, or more than once"
                )
            seen.add(key)
    return errors


def _locator_source(locator: Any, files: list[str]) -> str | None:
    """Exact chunk-id prefix of a named source; every named chunk id is ``<file>_...``."""
    if not isinstance(locator, str):
        return None
    return next((file for file in files if locator == file or locator.startswith(f"{file}_")), "")


def site_usage(repo_root: Path | None = None) -> dict[str, Any]:
    """Metadata-only tally of tracked site-data sentences per named source and chunk locator.

    A row without a locator has unresolved provenance: it is counted against every
    named source and every logical unit (worst case), never as zero. An unreadable
    site-data file fails closed.
    """
    files = excerpt_sources(repo_root)
    repo_root = repo_root or REPO_ROOT
    per_file: dict[str, dict[str, Any]] = {file: {"rows": 0, "chars": 0, "chunks": {}} for file in files}
    unresolved = {"rows": 0, "chars": 0}
    by_path = {}
    for path, list_key, text_key, provenance_key in SITE_DATA:
        try:
            document = json.loads((repo_root / path).read_text(encoding="utf-8"))
            rows = document[list_key] if list_key else document
            if not isinstance(rows, list):
                raise ValueError("rows")
        except (OSError, ValueError, KeyError, TypeError):
            raise ValueError(f"{codes.EXCERPT_USAGE_UNRESOLVED}: cannot read site data {path}") from None
        counted = 0
        for row in rows:
            text = row.get(text_key) if isinstance(row, dict) else None
            if not isinstance(text, str) or not text:
                continue
            provenance = row.get(provenance_key)
            locator = provenance.get("locator") if isinstance(provenance, dict) else None
            file = _locator_source(locator, files)
            chars = nfc_length(text)
            if file is None:
                unresolved["rows"] += 1
                unresolved["chars"] += chars
            elif file:
                entry = per_file[file]
                entry["rows"] += 1
                entry["chars"] += chars
                entry["chunks"][locator] = entry["chunks"].get(locator, 0) + chars
                counted += 1
        by_path[path] = counted
    return {"sources": per_file, "unresolved": unresolved, "rows_by_file": by_path}


def _pack_records(pack_doc: Any) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """Validated (texts, examples, exercises) by id; a malformed pack is unresolved usage, never zero."""
    if not isinstance(pack_doc, dict):
        raise ValueError("pack is not a mapping")
    found: list[dict[str, dict]] = []
    for section in ("texts", "examples", "exercises"):
        records = pack_doc.get(section) or []
        if not isinstance(records, list) or not all(
            isinstance(record, dict)
            and isinstance(record.get("id"), str)
            and isinstance(record.get("source"), dict)
            and isinstance(record["source"].get("file"), str)
            for record in records
        ):
            raise ValueError(f"malformed {section}")
        found.append({record["id"]: record for record in records})
    return found[0], found[1], found[2]


def course_usage(
    plans_root: Path, evidence_root: Path, registry: dict, *, repo_root: Path | None = None
) -> tuple[list[Usage], list[str]]:
    """Admitted excerpt prints across every active plan of the course, read from the tree.

    Every planned print must resolve to a well-formed pack record; anything else is
    ``excerpt_usage_unresolved`` rather than an assumed zero.
    """
    from scripts.curriculum.validate.loader import active_plan_paths, read_plan_text

    usages: list[Usage] = []
    errors: list[str] = []
    for level_dir in sorted(path for path in plans_root.iterdir() if path.is_dir()) if plans_root.is_dir() else []:
        try:
            plan_paths = active_plan_paths(level_dir)
        except Exception as exc:  # a broken retirement record cannot prove usage
            errors.append(f"{codes.EXCERPT_USAGE_UNRESOLVED}: {level_dir.name}: {type(exc).__name__}")
            continue
        for plan_path in plan_paths:
            module = f"{level_dir.name}/{plan_path.stem}"
            try:
                prints = plan_occurrences(yaml.safe_load(read_plan_text(plan_path)))
            except Exception as exc:
                errors.append(f"{codes.EXCERPT_USAGE_UNRESOLVED}: {module} plan unreadable: {type(exc).__name__}")
                continue
            if not prints:
                continue
            try:
                texts, examples, exercises = _pack_records(
                    yaml.safe_load((evidence_root / level_dir.name / plan_path.name).read_text(encoding="utf-8"))
                )
            except (OSError, ValueError, yaml.YAMLError) as exc:
                errors.append(f"{codes.EXCERPT_USAGE_UNRESOLVED}: {module} pack unreadable or malformed: {exc}")
                continue
            missing = sorted({item.ref for item in prints} - texts.keys() - examples.keys() - exercises.keys())
            if missing:
                errors.append(f"{codes.EXCERPT_USAGE_UNRESOLVED}: {module} plans prints of records missing from its pack: {missing}")
                continue
            # A refused excerpt never prints; its own module's verification reports it.
            usages += measure(module, prints, texts, registry, examples, exercises=exercises, repo_root=repo_root)[0]
    return usages, errors


def course_budget_errors(usages: list[Usage], site: dict[str, Any]) -> list[str]:
    """Course-wide caps per source and per logical unit, including site data; equality passes.

    A source already at or above its cap through site data admits no new excerpt. A site
    row maps to a logical unit only through the registry's admission for its exact chunk;
    unmapped rows count against every unit of their source, unresolved rows against all.
    """
    errors = []
    unresolved = site["unresolved"]["chars"]
    by_file: dict[str, list[Usage]] = defaultdict(list)
    for usage in usages:
        by_file[usage.file].append(usage)
    for file, items in sorted(by_file.items()):
        policy = items[0].policy
        mine = site["sources"].get(file) or {"chars": 0, "chunks": {}}
        existing = mine["chars"] + unresolved
        total = existing + sum(item.chars for item in items)
        if total > policy.course_cap:
            errors.append(
                f"{codes.EXCERPT_COURSE_BUDGET}: {file} course total {total} characters "
                f"(site data {existing}); cap {policy.course_cap}"
            )
        chunk_units = {chunk: item["unit"] for (chunk, _digest), item in policy.admitted.items()}
        unmapped = sum(chars for chunk, chars in mine["chunks"].items() if chunk not in chunk_units)
        units: dict[int, list[Usage]] = defaultdict(list)
        for item in items:
            units[item.unit].append(item)
        for unit, unit_items in sorted(units.items()):
            mapped = sum(chars for chunk, chars in mine["chunks"].items() if chunk_units.get(chunk) == unit)
            site_part = mapped + unmapped + unresolved
            cap, chars = policy.unit_cap(unit_items[0].unit_chars), site_part + sum(item.chars for item in unit_items)
            if chars > cap:
                errors.append(
                    f"{codes.EXCERPT_COURSE_BUDGET}: {file} unit {unit} course total {chars} characters "
                    f"(site data {site_part}); cap {cap}"
                )
    return errors


def course_errors(
    current: list[Usage],
    *,
    registry: dict,
    replaces: tuple[str, str | None],
    repo_root: Path | None = None,
) -> list[str]:
    """Combined-tree course check for the sources ``current`` prints.

    The course is every active plan under ``repo_root`` plus tracked site data. ``replaces``
    is the (module, lesson) the caller measured itself; its on-disk usage is dropped (a
    lesson of ``None`` drops the whole module) so nothing counts twice.
    """
    if not current:
        return []
    try:
        site = site_usage(repo_root)
    except ValueError as exc:
        return [str(exc)]
    root = repo_root or REPO_ROOT
    tree, errors = course_usage(
        root / "curriculum/l2-uk-en/lesson-plans",
        root / "curriculum/l2-uk-en/evidence",
        registry,
        repo_root=repo_root,
    )
    module, lesson = replaces
    kept = [usage for usage in tree if usage.module != module or (lesson is not None and usage.lesson != lesson)]
    used = {usage.file for usage in current}
    return [*errors, *course_budget_errors([usage for usage in [*kept, *current] if usage.file in used], site)]


def lesson_print_errors(
    module: str,
    plan: dict,
    texts: dict[str, dict],
    examples: dict[str, dict],
    registry: dict,
    *,
    exercises: dict[str, dict],
    replaces: tuple[str, str | None],
    repo_root: Path | None = None,
) -> tuple[list[Usage], list[tuple[str, str]]]:
    """Every check a module's or lesson's planned prints need, as (usages, [(step, typed message)]).

    Quote-need prints keep their per-step ``quote_attribution`` check at the caller; this adds
    the right of every recap or activity print of a text record, the owned-excerpt admission of every
    other print, the lesson budgets and the combined-tree course caps (``replaces`` is the
    caller's own module or lesson). A malformed plan is one typed refusal.
    """
    try:
        prints = plan_occurrences(plan)
    except ValueError as exc:
        return [], [("", str(exc))]
    quoted = quoted_records(plan)
    found: dict[tuple[str, str], None] = {}
    for item in prints:
        if item.path in {"recap", "activity"} and item.ref in texts and item.ref not in quoted:
            try:
                quote_attribution(texts[item.ref], registry, repo_root=repo_root)
            except ValueError as exc:
                found[item.step, str(exc)] = None
    usages, refused = measure(module, prints, texts, registry, examples, exercises=exercises, repo_root=repo_root)
    for item, message in refused:
        # Only a quote-need print's refusal is already reported, by the caller's per-step check;
        # the same record's recap, activity or example print keeps its own refusal (a word selection over the limit).
        if item.path != "quote":
            found[item.step, message] = None
    step = usages[0].step if usages else ""
    for message in [
        *lesson_budget_errors(usages),
        *course_errors(usages, registry=registry, replaces=replaces, repo_root=repo_root),
    ]:
        found[step, message] = None
    return usages, list(found)


def denominator_drift(
    execute: Any, registry: dict, files: list[str] | None = None, *, repo_root: Path | None = None
) -> list[str]:
    """Database-present check: canonical full-section denominators and admitted unit sizes."""
    errors = []
    for file in files if files is not None else excerpt_sources(repo_root):
        try:
            policy = excerpt_policy(registry.get(file), file)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        sections = {
            row[0]: nfc_length(row[1] or "")
            for row in execute("SELECT section_id, full_text FROM textbook_sections WHERE source_file = ?", (file,))
        }
        if sum(sections.values()) != policy.canonical_chars:
            errors.append(
                f"{codes.EXCERPT_DENOMINATOR_DRIFT}: {file} canonical sections hold {sum(sections.values())} "
                f"characters; registry records {policy.canonical_chars}"
            )
        for item in policy.admitted.values():
            if sections.get(item["unit"]) != item["unit_chars"]:
                errors.append(
                    f"{codes.EXCERPT_DENOMINATOR_DRIFT}: {file} unit {item['unit']} is not a section of "
                    f"{item['unit_chars']} characters"
                )
    return errors


def _collapsed(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def unit_mapping_errors(execute: Any, usages: list[Usage], texts: dict[str, dict]) -> list[str]:
    """Database-present check that each printed excerpt is charged to its canonical logical unit.

    The admitted chunk's stored parent section must be the registered unit; a chunk without
    a parent maps only when exactly one section of the source contains the excerpt.
    """
    errors = []
    for usage in usages:
        quote = (texts.get(usage.ref) or {}).get("quote")
        row = execute(
            "SELECT parent_section_id FROM textbooks WHERE chunk_id = ? AND source_file = ?", (usage.chunk_id, usage.file)
        ).fetchone()
        containing = {
            section_id
            for section_id, full_text in execute(
                "SELECT section_id, full_text FROM textbook_sections WHERE source_file = ?", (usage.file,)
            )
            if isinstance(quote, str) and _collapsed(quote) in _collapsed(full_text or "")
        }
        parent = None if row is None else row[0]
        if row is None or (containing != {usage.unit} if parent is None else (parent != usage.unit or usage.unit not in containing)):
            errors.append(
                f"{codes.EXCERPT_DENOMINATOR_DRIFT}: {usage.module} {usage.ref} is not charged to its canonical "
                f"unit {usage.unit} of {usage.file}"
            )
    return errors


def course_report(
    *,
    repo_root: Path | None = None,
    registry: dict | None = None,
    plans_root: Path | None = None,
    evidence_root: Path | None = None,
    execute: Any = None,
) -> dict[str, Any]:
    """Metadata-only course report for every named source, including zero-use and unresolved provenance."""
    entries = load_registry(repo_root=repo_root) if registry is None else registry
    tree = repo_root or REPO_ROOT
    plans_root = plans_root or tree / "curriculum/l2-uk-en/lesson-plans"
    evidence_root = evidence_root or tree / "curriculum/l2-uk-en/evidence"
    errors: list[str] = []
    try:
        site = site_usage(repo_root)
    except ValueError as exc:
        errors.append(str(exc))
        site = None
    usages, usage_errors = course_usage(plans_root, evidence_root, entries, repo_root=repo_root)
    errors += usage_errors
    if site is not None:
        errors += course_budget_errors(usages, site)
    rows = []
    for file in excerpt_sources(repo_root):
        row: dict[str, Any] = {"source": file}
        try:
            policy = excerpt_policy(entries.get(file), file)
        except ValueError as exc:
            row.update(status="invalid_policy", error=str(exc))
            errors.append(str(exc))
            rows.append(row)
            continue
        lesson_items = [usage for usage in usages if usage.file == file]
        lesson_chars = sum(item.chars for item in lesson_items)
        row.update(
            display_rule=policy.group,
            kinds=sorted(policy.kinds),
            canonical_chars=policy.canonical_chars,
            course_cap=policy.course_cap,
            admitted_excerpts=len(policy.admitted),
            lesson_prints=len(lesson_items),
            lesson_chars=lesson_chars,
            modules=sorted({item.module for item in lesson_items}),
        )
        if site is None:
            row.update(status="unverified")
        else:
            site_chars = site["sources"][file]["chars"]
            worst = site_chars + site["unresolved"]["chars"] + lesson_chars
            row.update(
                site_rows=site["sources"][file]["rows"],
                site_chars=site_chars,
                unresolved_site_chars=site["unresolved"]["chars"],
                total_chars=worst,
                remaining=max(policy.course_cap - worst, 0),
                share_of_cap=round(worst / policy.course_cap, 4),
                status="over_cap"
                if worst > policy.course_cap
                else ("at_cap" if worst == policy.course_cap else "under_cap"),
                admits_new_excerpts=worst < policy.course_cap,
            )
        rows.append(row)
    denominators: Any = "not_checked"
    if execute is not None:
        drift = denominator_drift(execute, entries, repo_root=repo_root)
        errors += drift
        denominators = {"checked": True, "drift": drift}
    return {
        "report": "owned-excerpt-course-usage",
        "sources": rows,
        "unresolved_site_provenance": None if site is None else site["unresolved"],
        "site_rows_by_file": None if site is None else site["rows_by_file"],
        "denominators": denominators,
        "errors": errors,
        "status": "failed" if errors else "ok",
    }
