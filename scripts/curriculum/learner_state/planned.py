"""Planned learner state at lesson grain (docs/epics/fresh-build-plan-schema.md §4, #8414).

Planned state is available at plan time, used by plan-validate and as the writer's
allowlist:
- base_ids: project-wide base layer of closed-class function words (W- ids)
- core_ids: every vocabulary.core[].evidence id of earlier plans plus core ids of
  lessons 1..lesson_n-1 of this plan, each with (position, lesson) introduced at
- grammar_ids and letters: accumulated the same way
- name_ids: speaker and place ids from every earlier plan and this plan's dialogues
  of lessons 1..lesson_n (admits names through current lesson; core stops at previous lesson; admitted for use, never counted as vocab)
- A1 v5 uses its approved entry forecast for immersion, including taught recognition
  targets. Recognition alone never adds a word to the independent-use allowlist.
- In module plans the base layer is excluded from the count. A name id counts
  only when a plan declares that record core (a declared core record stays core when it is
  also a dialogue speaker or place, #9487)
- incidental ids never enter state
- Rule 1: Planned state is ids, never lemmas. A bare lemma anywhere is a failure (bare_lemma).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from scripts.curriculum.arc.loader import (
    ArcPosition,
    ArcStaleError,
    CumulativeArcHistory,
    cumulative_arc_history,
    load_arc,
)
from scripts.curriculum.validate.loader import PlanError, active_plan_paths, load_plan

from . import codes
from .base_layer import BaseLayerError, resolve_base_ids

REPO_ROOT = Path(__file__).resolve().parents[3]
_APOSTROPHE_TRANS = str.maketrans({"\u2019": "'", "\u02bc": "'", "\u2018": "'"})


class PlannedStateError(Exception):
    """Failure outcome in planned state calculation."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


@dataclass(frozen=True)
class PlannedState:
    """Deterministic planned learner state for a specific lesson position."""

    level: str
    position: int
    lesson_n: int
    base_ids: tuple[str, ...]
    core_ids: dict[str, dict[str, int]]
    grammar_ids: dict[str, dict[str, int]]
    letters: dict[str, dict[str, int]]
    name_ids: dict[str, dict[str, int]]
    cumulative_core_count: int
    waiver: str | None = None
    lesson_kind: Any = None
    arc_history: dict[str, Any] | None = None

    @property
    def all_allowed_ids(self) -> frozenset[str]:
        """All word-store IDs allowed for natural Ukrainian in this lesson."""
        return frozenset(self.base_ids) | frozenset(self.core_ids.keys()) | frozenset(self.name_ids.keys())

    def to_dict(self) -> dict[str, Any]:
        """Machine-readable dictionary representation."""
        result: dict[str, Any] = {
            "level": self.level,
            "position": self.position,
            "lesson_n": self.lesson_n,
            "cumulative_core_count": self.cumulative_core_count,
            "base_ids": list(self.base_ids),
            "core_ids": self.core_ids,
            "grammar_ids": self.grammar_ids,
            "letters": self.letters,
            "name_ids": self.name_ids,
        }
        if self.waiver:
            result["waiver"] = self.waiver
        if self.arc_history is not None:
            result["arc_history"] = self.arc_history
        return result

    def render_text(self) -> str:
        """Human-readable text summary."""
        lines = [
            f"Planned learner state: level={self.level}, position={self.position}, lesson={self.lesson_n}",
            f"Cumulative core vocabulary count: {self.cumulative_core_count}",
            f"Base layer IDs: {len(self.base_ids)}",
            f"Core vocabulary IDs: {len(self.core_ids)}",
            f"Grammar IDs: {len(self.grammar_ids)}",
            f"Letters: {len(self.letters)}",
            f"Name IDs: {len(self.name_ids)}",
        ]
        if self.arc_history is not None:
            lines.append(
                "Arc history words: "
                f"use_alone={len(self.arc_history['use_alone'])}, "
                f"use_with_model={len(self.arc_history['use_with_model'])}, "
                f"recognise={len(self.arc_history['recognise'])}"
            )
        if self.waiver:
            lines.append(f"Waiver: {self.waiver}")
        return "\n".join(lines)


def _load_optional_arc(level: str, plans_root: Path) -> list[ArcPosition] | None:
    """Load ``plans_root/_arc.yaml`` when present and valid, else return None."""
    arc_path = plans_root / "_arc.yaml"
    if not arc_path.is_file():
        return None
    try:
        raw = yaml.safe_load(arc_path.read_text(encoding="utf-8"))
        source_rel = (raw or {}).get("source", {}).get("path")
    except (OSError, yaml.YAMLError, AttributeError):
        return None
    doc_path: Path | None = None
    if isinstance(source_rel, str):
        candidate_roots = [plans_root.parents[3]] if len(plans_root.parents) >= 4 else []
        candidate_roots.append(REPO_ROOT)
        for root in candidate_roots:
            candidate = root / source_rel
            if candidate.is_file():
                doc_path = candidate
                break
    try:
        return load_arc(level, arc_path=arc_path, doc_path=doc_path)
    except (OSError, ValueError, ArcStaleError):
        return None


def _word_store_form_index(words_file: Path) -> dict[str, str]:
    """Map normalized Ukrainian form/lemma -> deterministic W-id from ``_words.yaml``."""
    if not words_file.is_file():
        return {}
    try:
        doc = yaml.safe_load(words_file.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    lemma_map: dict[str, str] = {}
    form_map: dict[str, str] = {}
    for rec in doc.get("words") or []:
        if not isinstance(rec, dict):
            continue
        wid = rec.get("id")
        if not isinstance(wid, str) or not wid.startswith("W-"):
            continue
        lemma = rec.get("lemma")
        if isinstance(lemma, str) and lemma.strip():
            key = lemma.strip().translate(_APOSTROPHE_TRANS).casefold()
            lemma_map.setdefault(key, wid)
        for entry in rec.get("forms") or []:
            if isinstance(entry, dict) and isinstance(entry.get("form"), str):
                fkey = entry["form"].strip().translate(_APOSTROPHE_TRANS).casefold()
                form_map.setdefault(fkey, wid)
    return {**form_map, **lemma_map}


def _serialize_arc_history(
    hist: CumulativeArcHistory,
    form_index: dict[str, str],
) -> dict[str, Any]:
    def _rows(items: tuple[Any, ...]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for item in items:
            row: dict[str, Any] = {
                "form": item.form,
                "source": item.source,
                "line": item.line,
            }
            wid = form_index.get(item.form.translate(_APOSTROPHE_TRANS).casefold())
            if wid is not None:
                row["word_id"] = wid
            if item.ruling:
                row["ruling"] = item.ruling
            if item.careful_mark:
                row["careful_mark"] = True
            rows.append(row)
        return rows

    return {
        "positions": sorted(hist.covered_positions),
        "provisional_positions": sorted(hist.provisional_positions),
        "use_alone": _rows(hist.use_alone),
        "use_with_model": _rows(hist.use_with_model),
        "recognise": _rows(hist.recognise),
    }


def _validate_id(identifier: Any, context: str) -> str:
    """Rule 1: verify that an identifier is a word-store ID (W-...), not a bare lemma."""
    if not isinstance(identifier, str) or not identifier.startswith("W-"):
        raise PlannedStateError(
            codes.BARE_LEMMA,
            f"bare lemma or invalid ID {identifier!r} found in {context}; planned state requires IDs (rule 1)",
        )
    return identifier


def planned_state(
    level: str,
    position: int,
    lesson_n: int,
    *,
    allow_missing_prior: bool = False,
    strict: bool = False,
    plans_dir: Path | None = None,
    evidence_dir: Path | None = None,
    words_path: Path | None = None,
    base_request_path: Path | None = None,
) -> PlannedState:
    """Compute planned learner state at (level, position, lesson_n).

    Reads plans through scripts.curriculum.validate.loader, discovers plans in
    lesson-plans/<level>/ (skipping names starting with _), joins base layer from
    evidence/<level>/_base.request.yaml and _words.yaml, and accumulates core vocab,
    grammar, letters, and dialogue names.
    """
    plans_root = plans_dir or (REPO_ROOT / f"curriculum/l2-uk-en/lesson-plans/{level}")
    evidence_root = evidence_dir or (REPO_ROOT / f"curriculum/l2-uk-en/evidence/{level}")

    use_package = level == "a1" and plans_dir is None
    if not use_package and not plans_root.is_dir():
        raise PlannedStateError(
            codes.PLAN_NOT_FOUND,
            f"plans directory does not exist: {plans_root}",
        )

    try:
        plan_files = [] if use_package else active_plan_paths(plans_root)
    except PlanError as err:
        raise PlannedStateError(err.code, err.message) from err

    # 1. Resolve base layer IDs
    try:
        base_ids = resolve_base_ids(
            level,
            evidence_dir=evidence_root,
            words_path=words_path,
            base_request_path=base_request_path,
        )
    except BaseLayerError as err:
        raise PlannedStateError(err.code, err.message) from err

    # 2. Discover and load all module plans in level
    plans_by_position: dict[int, dict[str, Any]] = {}
    for p_path in plan_files:
        try:
            data = load_plan(p_path)
        except PlanError as err:
            raise PlannedStateError(err.code, err.message) from err
        except Exception as err:
            raise PlannedStateError(
                codes.PLAN_YAML_INVALID,
                f"plan file {p_path} failed loading: {err}",
            ) from err

        arc_ref = data.get("arc_ref")
        if not isinstance(arc_ref, dict) or "position" not in arc_ref:
            raise PlannedStateError(
                codes.PLAN_YAML_INVALID,
                f"plan file {p_path} missing arc_ref.position",
            )
        plan_level = arc_ref.get("level")
        if plan_level != level:
            raise PlannedStateError(
                codes.PLAN_YAML_INVALID,
                f"plan file {p_path} arc_ref.level {plan_level!r} does not match requested level {level!r}",
            )
        pos = arc_ref["position"]
        if pos in plans_by_position:
            raise PlannedStateError(
                codes.PLAN_YAML_INVALID,
                f"duplicate plan for arc position {pos}: {p_path.name} and previous",
            )
        plans_by_position[pos] = data

    # 3. Check target position existence (or arc-history-backed pre-plan state for lesson 1)
    arc_positions = load_arc(level) if use_package else _load_optional_arc(level, plans_root)
    missing_prior = [p for p in range(1, position) if p not in plans_by_position]
    arc_hist: CumulativeArcHistory | None = None
    if arc_positions is not None and any(entry.history is not None for entry in arc_positions):
        arc_hist = cumulative_arc_history(
            [entry for entry in arc_positions if entry.position not in plans_by_position],
            position,
        )

    covered_missing = (
        [p for p in missing_prior if p in arc_hist.covered_positions]
        if arc_hist is not None
        else []
    )
    still_missing = [p for p in missing_prior if p not in covered_missing]

    current_plan = plans_by_position.get(position)
    if current_plan is None:
        in_arc = arc_positions is not None and any(entry.position == position for entry in arc_positions)
        if not (in_arc and arc_hist is not None and lesson_n == 1 and not still_missing):
            raise PlannedStateError(
                codes.PLAN_NOT_FOUND,
                f"no plan found for level {level} at arc position {position}",
            )

    # 4. Check prior positions (1..position-1)
    waiver: str | None = None
    if still_missing:
        if strict:
            raise PlannedStateError(
                codes.PRIOR_PLANS_MISSING,
                f"missing prior plan(s) for position(s) {still_missing}; --strict refuses waiver",
            )
        if allow_missing_prior:
            waiver = f"waived: {codes.WAIVER_PRIOR_PLANS_MISSING} (missing positions: {still_missing})"
        else:
            raise PlannedStateError(
                codes.PRIOR_PLANS_MISSING,
                f"missing prior plan(s) for position(s) {still_missing}; use --allow-missing-prior to waive",
            )

    # 5. Check target lesson existence
    if current_plan is not None:
        lessons = current_plan.get("lessons", [])
        target_lesson = next((l for l in lessons if isinstance(l, dict) and l.get("n") == lesson_n), None)
        if target_lesson is None:
            raise PlannedStateError(
                codes.LESSON_NOT_FOUND,
                f"lesson {lesson_n} not found in plan at arc position {position}",
            )
        lesson_kind: Any = target_lesson.get("kind")
    else:
        lesson_kind = "teach"

    # 6. Accumulate state
    core_ids: dict[str, dict[str, int]] = {}
    grammar_ids: dict[str, dict[str, int]] = {}
    letters: dict[str, dict[str, int]] = {}
    name_ids: dict[str, dict[str, int]] = {}
    base_id_set = set(base_ids)

    arc_by_pos = {entry.position: entry for entry in arc_positions or []}
    form_index = _word_store_form_index(words_path or (evidence_root / "_words.yaml")) if covered_missing else {}
    unmapped_use_alone: set[str] = set()

    # Walk positions 1..position in ascending order so taught-letter ordering is exact
    for pos in range(1, position + 1):
        if pos in plans_by_position:
            plan = plans_by_position[pos]
            for lesson in plan.get("lessons", []):
                if not isinstance(lesson, dict):
                    continue
                l_n = lesson.get("n")
                if l_n is None:
                    continue

                inv = lesson.get("inventory") or {}

                # Core vocabulary, grammar, letters:
                # - For pos < position: all lessons
                # - For pos == position: lessons 1..lesson_n-1
                is_prior_vocab = (pos < position) or (pos == position and l_n < lesson_n)
                if is_prior_vocab:
                    # Core vocabulary (rule 1: ids only; rule 2: incidental and non-use-alone tiers never enter)
                    from scripts.build.fresh.a1_trial import is_use_alone_word

                    vocab = inv.get("vocabulary") or {}
                    for item in vocab.get("core", []):
                        if not isinstance(item, dict):
                            continue
                        wid = item.get("evidence")
                        _validate_id(wid, f"position {pos} lesson {l_n} core vocabulary")
                        if not is_use_alone_word(item, group="core"):
                            continue
                        if wid not in core_ids:
                            core_ids[str(wid)] = {"position": pos, "lesson": l_n}

                    # Grammar
                    for g in inv.get("grammar", []):
                        if isinstance(g, dict) and "id" in g:
                            gid = str(g["id"])
                            if gid not in grammar_ids:
                                grammar_ids[gid] = {"position": pos, "lesson": l_n}

                    # Letters
                    phonetics = inv.get("phonetics") or {}
                    for ch in phonetics.get("letters", []):
                        if ch and ch not in letters:
                            letters[str(ch)] = {"position": pos, "lesson": l_n}

                # Name IDs (speaker and place ids):
                # - For pos < position: all lessons
                # - For pos == position: lessons 1..lesson_n (admits names through current lesson; core stops at previous lesson; admitted for use)
                is_prior_or_current_name = (pos < position) or (pos == position and l_n <= lesson_n)
                if is_prior_or_current_name:
                    dial = lesson.get("dialogue") or {}
                    for spk in dial.get("speakers", []):
                        if isinstance(spk, dict) and "evidence" in spk:
                            nid = spk["evidence"]
                            _validate_id(nid, f"position {pos} lesson {l_n} dialogue speaker")
                            if nid not in name_ids:
                                name_ids[str(nid)] = {"position": pos, "lesson": l_n}
                    for plc in dial.get("places", []):
                        if isinstance(plc, dict) and "evidence" in plc:
                            nid = plc["evidence"]
                            _validate_id(nid, f"position {pos} lesson {l_n} dialogue place")
                            if nid not in name_ids:
                                name_ids[str(nid)] = {"position": pos, "lesson": l_n}
        elif pos < position and pos in covered_missing:
            arc_entry = arc_by_pos.get(pos)
            if arc_entry is not None:
                for ch in arc_entry.letters or []:
                    if ch and ch not in letters:
                        letters[str(ch)] = {"position": pos, "lesson": 1}

    arc_history_payload: dict[str, Any] | None = None
    if covered_missing and arc_hist is not None:
        # Only use_alone words count as known (Council Change 2 & AC-02).
        for item in arc_hist.use_alone:
            norm = item.form.translate(_APOSTROPHE_TRANS).casefold()
            wid = form_index.get(norm)
            if wid is not None:
                if wid not in base_id_set and wid not in core_ids:
                    core_ids[wid] = {"position": arc_hist.word_positions[item.form], "lesson": 1}
            else:
                unmapped_use_alone.add(norm)
        arc_history_payload = _serialize_arc_history(arc_hist, form_index)

    # Determinism: sort id keys; letters keep the plans' introduction order (positions ascending,
    # each lesson's phonetics.letters list order), which the writer's taught-letters list shows (#9182)
    core_ids = dict(sorted(core_ids.items()))
    grammar_ids = dict(sorted(grammar_ids.items()))
    name_ids = dict(sorted(name_ids.items()))

    # Base-layer ids must not increase cumulative_core_count, even when a plan lists them
    # as core. A record a plan declares core stays core when it is also a dialogue speaker
    # or place (#9487: мама, core at position 1, is also a speaker of its recap dialogue);
    # a name that is never declared core stays in name_ids only.
    core_ids = {k: v for k, v in core_ids.items() if k not in base_id_set}

    # V5 counts the union of deliberately taught lemmas for immersion. The
    # productive allowlist above remains separate from that entry forecast.
    forecast = arc_by_pos[position].entry_core if use_package else None
    cumulative_core_count = forecast if forecast is not None else len(core_ids) + len(unmapped_use_alone)

    return PlannedState(
        level=level,
        position=position,
        lesson_n=lesson_n,
        base_ids=base_ids,
        core_ids=core_ids,
        grammar_ids=grammar_ids,
        letters=letters,
        name_ids=name_ids,
        cumulative_core_count=cumulative_core_count,
        waiver=waiver,
        lesson_kind=lesson_kind,
        arc_history=arc_history_payload,
    )
