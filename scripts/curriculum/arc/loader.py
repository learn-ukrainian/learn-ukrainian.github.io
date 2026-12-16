"""Typed loaders for the active level arc and the published site arc.

Two distinct readers so callers never confuse the active build order with the
archived published-page order (#13975):

- ``load_arc(level)`` reads ``curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml``,
  validates it against ``schemas/arc.schema.json``, and re-verifies ``source.sha256``
  (plus any ``source.section_details`` entries). For A1 this is the 65-lesson Plan 4.1
  order generated from ``plans/a1-plan-v4.md``, carrying the L1–13 letter/word
  histories the lesson builder and validators read.
- ``load_published_arc(level)`` reads the order that owns the currently published
  site pages. For A1 those pages (``site/src/content/docs/a1/``,
  ``site/src/data/arc-a1.json``, ``docs/l2-uk-en/level-status.yaml``,
  ``_titles_en.yaml``, retired plans in ``_retired.yaml``, and earlier
  ``_state/`` and ``_grammar.yaml`` files) still follow the superseded 55-position
  order in ``docs/epics/fresh-build-a1-arc.md``, parsed directly on demand without
  creating a second ``_arc.yaml`` file. For A2–B2 it delegates to ``load_arc``.

Scoping rule (docs/epics/fresh-build-plan-schema.md §1): ``load_arc`` resolves
only ``curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml``. It never searches
``curriculum/l2-uk-en/plans/`` and never falls back to it; the ``arc_path`` /
``doc_path`` overrides exist for tests and must be passed explicitly.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parents[3]

ARC_PATH = "curriculum/l2-uk-en/lesson-plans/{level}/_arc.yaml"
LEGACY_A1_PUBLISHED_DOC = "docs/epics/fresh-build-a1-arc.md"
SCHEMA_PATH = "schemas/arc.schema.json"
_TIER_RANK = {"recognise": 0, "use_with_model": 1, "use_alone": 2}


class ArcStaleError(Exception):
    """The source document changed after _arc.yaml was generated."""


@dataclass(frozen=True)
class HistoryWord:
    """One VESUM-attested word entry recorded in a lesson's arc history."""

    form: str
    tier: str
    source: str
    line: int
    ruling: str | None = None
    careful_mark: bool = False


@dataclass(frozen=True)
class ArcLessonHistory:
    """Word history left behind by one arc position for downstream planned-state checks."""

    words: tuple[HistoryWord, ...]
    provisional: bool = False


@dataclass(frozen=True)
class CumulativeArcHistory:
    """Accumulated letters and word tiers across arc positions before a target position."""

    letters: dict[str, dict[str, int]]
    words: dict[str, HistoryWord]
    word_positions: dict[str, int]
    covered_positions: frozenset[int]
    provisional_positions: frozenset[int]

    @property
    def use_alone(self) -> tuple[HistoryWord, ...]:
        return tuple(w for w in self.words.values() if w.tier == "use_alone")

    @property
    def use_with_model(self) -> tuple[HistoryWord, ...]:
        return tuple(w for w in self.words.values() if w.tier == "use_with_model")

    @property
    def recognise(self) -> tuple[HistoryWord, ...]:
        return tuple(w for w in self.words.values() if w.tier == "recognise")


@dataclass(frozen=True)
class ArcPosition:
    """One position of a level arc (one record of _arc.yaml)."""

    position: int
    slug: str
    est_lessons: int
    job: str
    inventory_text: str | None
    phase: str
    skills_text: str
    skills: list[str]
    standard_line_refs: list[tuple[int, int]]
    letters: list[str] | None = None
    band_key: str | None = None
    title_uk: str | None = None
    plan_line: int | None = None
    letter_rulings: dict[str, str] | None = None
    history: ArcLessonHistory | None = None


def _parse_history(raw: dict | None) -> ArcLessonHistory | None:
    if raw is None:
        return None
    words = tuple(
        HistoryWord(
            form=item["form"],
            tier=item["tier"],
            source=item["source"],
            line=int(item["line"]),
            ruling=item.get("ruling"),
            careful_mark=bool(item.get("careful_mark", False)),
        )
        for item in raw.get("words") or []
    )
    return ArcLessonHistory(words=words, provisional=bool(raw.get("provisional", False)))


def cumulative_arc_history(arc: list[ArcPosition], before_position: int) -> CumulativeArcHistory:
    """Accumulate taught letters and word tiers for all positions ``< before_position``.

    Enforces the non-demotion rule (C6): once a word earns a higher tier
    (``use_alone`` > ``use_with_model`` > ``recognise``), a later lesson never lowers it.
    Before a letter's introducing lesson, the letter is untaught.
    """
    letters: dict[str, dict[str, int]] = {}
    words: dict[str, HistoryWord] = {}
    word_positions: dict[str, int] = {}
    covered: set[int] = set()
    provisional: set[int] = set()

    for pos in sorted((entry for entry in arc if entry.position < before_position), key=lambda e: e.position):
        for ch in pos.letters or []:
            if ch and ch not in letters:
                letters[ch] = {"position": pos.position, "lesson": 1}
        if pos.history is not None:
            covered.add(pos.position)
            if pos.history.provisional:
                provisional.add(pos.position)
            for item in pos.history.words:
                existing = words.get(item.form)
                if existing is None or _TIER_RANK[item.tier] > _TIER_RANK[existing.tier]:
                    words[item.form] = item
                    word_positions[item.form] = pos.position

    return CumulativeArcHistory(
        letters=letters,
        words=words,
        word_positions=word_positions,
        covered_positions=frozenset(covered),
        provisional_positions=frozenset(provisional),
    )


def load_arc(level: str, *, arc_path: Path | None = None, doc_path: Path | None = None) -> list[ArcPosition]:
    """Load the active generated arc for a level, validated against the JSON schema.

    Raises ArcStaleError when the source document (or any recorded companion
    section-detail document) no longer matches its recorded sha256 — regenerate with
    ``scripts/curriculum/arc/generate_arc.py --level <level> --write``.
    arc_path / doc_path overrides exist for tests.
    """
    arc_path = arc_path or REPO_ROOT / ARC_PATH.format(level=level)
    plans_root = (REPO_ROOT / "curriculum/l2-uk-en/plans").resolve()
    resolved_arc = arc_path.resolve()
    if resolved_arc == plans_root or plans_root in resolved_arc.parents:
        raise ValueError(
            f"arc_path {arc_path} lies under curriculum/l2-uk-en/plans/; arcs live under "
            "curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml (lesson-plans/, never plans/)"
        )
    schema = json.loads((REPO_ROOT / SCHEMA_PATH).read_text(encoding="utf-8"))
    data = yaml.safe_load(arc_path.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=str)
    if errors:
        details = "\n".join(
            f"  - at {'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}" for e in errors
        )
        raise ValueError(f"{arc_path} fails {SCHEMA_PATH}:\n{details}")

    source = data["source"]
    resolved_doc = doc_path or REPO_ROOT / source["path"]
    actual = hashlib.sha256(resolved_doc.read_bytes()).hexdigest()
    if actual != source["sha256"]:
        raise ArcStaleError(
            f"arc document {source['path']} changed (recorded sha256 {source['sha256'][:12]}…, "
            f"current {actual[:12]}…) but {arc_path} was not regenerated; run "
            f".venv/bin/python scripts/curriculum/arc/generate_arc.py --level {level} --write"
        )
    section_details = source.get("section_details") or []
    if section_details:
        if doc_path is None:
            detail_root: Path | None = REPO_ROOT
        else:
            rel_parts = Path(source["path"]).parts
            resolved_parts = resolved_doc.resolve().parts
            if len(resolved_parts) > len(rel_parts) and resolved_parts[-len(rel_parts) :] == rel_parts:
                detail_root = Path(*resolved_parts[: -len(rel_parts)])
            else:
                detail_root = None
        for detail in section_details:
            if detail_root is not None:
                detail_path = detail_root / detail["path"]
            else:
                sibling = resolved_doc.resolve().parent / Path(detail["path"]).name
                detail_path = sibling if sibling.is_file() else REPO_ROOT / detail["path"]
            detail_actual = hashlib.sha256(detail_path.read_bytes()).hexdigest()
            if detail_actual != detail["sha256"]:
                raise ArcStaleError(
                    f"section detail {detail['path']} changed (recorded sha256 {detail['sha256'][:12]}…, "
                    f"current {detail_actual[:12]}…) but {arc_path} was not regenerated; run "
                    f".venv/bin/python scripts/curriculum/arc/generate_arc.py --level {level} --write"
                )

    for record in data["positions"]:
        for ref in record["standard_line_refs"]:
            if ref[0] > ref[1]:
                raise ValueError(
                    f"{arc_path} position {record['position']} has an inverted standard_line_refs range "
                    f"{ref} (start > end); the schema cannot express start <= end, so the loader checks it"
                )

    return [
        ArcPosition(
            position=record["position"],
            slug=record["slug"],
            est_lessons=record["est_lessons"],
            job=record["job"],
            inventory_text=record["inventory_text"],
            phase=record["phase"],
            skills_text=record["skills_text"],
            skills=list(record["skills"]),
            standard_line_refs=[(start, end) for start, end in record["standard_line_refs"]],
            letters=list(record["letters"]) if "letters" in record else None,
            band_key=record.get("band_key"),
            title_uk=record.get("title_uk"),
            plan_line=record.get("plan_line"),
            letter_rulings=dict(record["letter_rulings"]) if "letter_rulings" in record else None,
            history=_parse_history(record.get("history")),
        )
        for record in data["positions"]
    ]


def load_published_arc(level: str, *, doc_path: Path | None = None) -> list[ArcPosition]:
    """Load the order that owns currently published landing/module pages.

    For A1, published pages under ``site/src/content/docs/a1/`` and
    ``site/src/data/arc-a1.json`` still reflect the superseded 55-position arc
    in ``docs/epics/fresh-build-a1-arc.md`` until the new Plan 4.1 course cuts
    over; parse that archived document directly rather than maintaining a second
    ``_arc.yaml`` order file. For A2–B2 this delegates directly to ``load_arc``.
    """
    if level != "a1":
        return load_arc(level, doc_path=doc_path)
    from .generate_arc import parse_positions

    source_path = doc_path or REPO_ROOT / LEGACY_A1_PUBLISHED_DOC
    records = parse_positions(source_path.read_text(encoding="utf-8"), level="a1")
    records[0]["band_key"] = "a1-orientation"
    return [
        ArcPosition(
            position=record["position"],
            slug=record["slug"],
            est_lessons=record["est_lessons"],
            job=record["job"],
            inventory_text=record["inventory_text"],
            phase=record["phase"],
            skills_text=record["skills_text"],
            skills=list(record["skills"]),
            standard_line_refs=[(start, end) for start, end in record["standard_line_refs"]],
            letters=list(record["letters"]) if "letters" in record else None,
            band_key=record.get("band_key"),
        )
        for record in records
    ]
