"""The cross-plan rules: rule 4 (used means introduced earlier) and rule 5
(the plan matches the arc) — issue #8412, Brief B.

Earlier plans are found by reading every ``<slug>.yaml`` (names beginning with
``_`` skipped) under ``curriculum/l2-uk-en/lesson-plans/<level>/`` and ordering
them by their own ``arc_ref.position``. For gaps, rule 4 reads the arc histories.
Two plans claiming one position fail. A sibling that cannot be read fails
closed: its introductions cannot be trusted. ``incidental`` items never count
as introduced (introductions come from steps' ``introduces`` only, which by
design never list incidental words).

Earlier positions without a plan or an arc history fail closed.
``--allow-missing-prior`` turns exactly that failure into the printed,
machine-readable waiver ``waived: prior_plans_missing``; an id that cannot be
found in the plans that do exist then yields ``not_checked:
introduced_earlier_unverified``, never a pass.

Rule 5 is limited to what the arc carries as data (§2a): ``arc_ref`` exists in
``load_arc(level)``, the plan's slug equals the arc slug at that position, and
— only when the arc record has ``letters`` — the union of the lessons'
``phonetics.letters`` equals that list (missing and extra reported separately;
a letter introduced in two lessons fails). On a position without letters,
``phonetics.letters`` and ``introduces.letters`` must be empty everywhere.
Lesson counts are never compared with the arc's estimate, and
``not_checked: arc_has_no_structured_grammar_or_vocabulary`` is always emitted
(by validate.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from scripts.build.fresh.a1_trial import WORD_TIER_USE_ALONE

from ..arc.loader import ArcPosition, ArcStaleError, cumulative_arc_history, load_arc
from . import codes
from .loader import PlanError, active_plan_paths, evidence_root
from .report import Outcome, Report

_INTRO_KINDS = ("letters", "grammar", "vocabulary")
_APOSTROPHE_TRANS = str.maketrans({"\u2019": "'", "\u02bc": "'", "\u2018": "'"})


@dataclass
class LevelPlans:
    """Every sibling plan of a level directory, ordered by its own arc_ref.position."""

    # position -> (slug, plan dict, path); first claimant wins, deterministically
    # by file name, so a duplicate position never changes rule 4's answer
    by_position: dict[int, tuple[str, dict, Path]] = field(default_factory=dict)
    failures: list[Outcome] = field(default_factory=list)

    def missing_before(self, position: int) -> list[int]:
        return [prior for prior in range(1, position) if prior not in self.by_position]


@dataclass(frozen=True)
class PriorHistory:
    """Missing positions and taught records supplied by history for active-plan gaps."""

    missing: list[int]
    letters: set[str] = field(default_factory=set)
    word_positions: dict[str, int] = field(default_factory=dict)


def load_level_plans(level_dir: Path) -> LevelPlans:
    """Read every non-underscore ``*.yaml`` of the level directory, leniently.

    Lenient on purpose: a sibling is not being validated, only mined for its
    position and introductions — but a file that yields no usable
    ``arc_ref.position`` fails closed as PRIOR_PLAN_UNREADABLE, because rule 4
    cannot know which positions it covers.
    """
    result = LevelPlans()
    try:
        paths = active_plan_paths(level_dir)
    except PlanError as error:
        result.failures.append(Outcome(error.code, error.message))
        return result
    for path in paths:
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as error:
            result.failures.append(
                Outcome(
                    codes.PRIOR_PLAN_UNREADABLE,
                    f"{path} cannot be read ({error}); earlier introductions cannot be trusted",
                )
            )
            continue
        position = data.get("arc_ref", {}).get("position") if isinstance(data, dict) else None
        slug = data.get("slug") if isinstance(data, dict) else None
        if not isinstance(position, int) or not isinstance(slug, str):
            result.failures.append(
                Outcome(
                    codes.PRIOR_PLAN_UNREADABLE,
                    f"{path} has no usable arc_ref.position or slug; earlier introductions cannot be trusted",
                )
            )
            continue
        if position in result.by_position:
            first = result.by_position[position]
            result.failures.append(
                Outcome(
                    codes.POSITION_CLAIMED_TWICE,
                    f"arc position {position} is claimed by both {first[2].name} and {path.name}",
                )
            )
            continue
        result.by_position[position] = (slug, data, path)
    return result


def collect_introductions(plan: dict, *, use_alone_only: bool = False) -> dict[str, set[str]]:
    """Collect step introductions, using only independently taught core words for trial prior state."""
    introduced: dict[str, set[str]] = {kind: set() for kind in _INTRO_KINDS}
    for lesson in plan.get("lessons") or []:
        if not isinstance(lesson, dict):
            continue
        if use_alone_only:
            inventory = (lesson.get("inventory") or {}).get("vocabulary") or {}
            introduced["vocabulary"].update(
                item["evidence"]
                for item in inventory.get("core") or []
                if isinstance(item, dict)
                and isinstance(item.get("evidence"), str)
                and item.get("tier") in (None, WORD_TIER_USE_ALONE)
            )
        for step in lesson.get("steps") or []:
            if not isinstance(step, dict):
                continue
            introduces = step.get("introduces") or {}
            for kind in _INTRO_KINDS:
                if kind != "vocabulary" or not use_alone_only:
                    introduced[kind].update(introduces.get(kind) or [])
    return introduced


def read_prior_history(
    plan_path: Path,
    level: str,
    position: int,
    level_plans: LevelPlans,
    *,
    words_path: Path | None = None,
) -> PriorHistory:
    """Read prior letters and use_alone word IDs from ``_arc.yaml`` history for missing positions."""
    missing = level_plans.missing_before(position)
    arc_path = plan_path.parent / "_arc.yaml"
    if not missing or not arc_path.is_file():
        return PriorHistory(missing)
    curriculum = evidence_root(plan_path)
    try:
        source_rel = (yaml.safe_load(arc_path.read_text(encoding="utf-8")) or {}).get("source", {}).get("path")
        doc_path = curriculum.parent.parent / source_rel if isinstance(source_rel, str) else None
        arc = load_arc(level, arc_path=arc_path, doc_path=doc_path)
    except (OSError, ValueError, ArcStaleError, yaml.YAMLError, AttributeError):
        return PriorHistory(missing)

    hist = cumulative_arc_history(
        [entry for entry in arc if entry.position in missing and entry.history is not None], position
    )
    still_missing = [prior for prior in missing if prior not in hist.covered_positions]
    if not hist.covered_positions:
        return PriorHistory(still_missing)

    word_positions: dict[str, int] = {}
    words_file = words_path or curriculum / "evidence" / level / "_words.yaml"
    if words_file.is_file():
        try:
            words_doc = yaml.safe_load(words_file.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            words_doc = {}
        lemma_map: dict[str, str] = {}
        form_map: dict[str, str] = {}
        for rec in (words_doc.get("words") or []) if isinstance(words_doc, dict) else []:
            if not isinstance(rec, dict) or not isinstance(rec.get("id"), str):
                continue
            wid = rec["id"]
            if isinstance(rec.get("lemma"), str):
                lemma_map.setdefault(rec["lemma"].strip().translate(_APOSTROPHE_TRANS).casefold(), wid)
            for form_rec in rec.get("forms") or []:
                if isinstance(form_rec, dict) and isinstance(form_rec.get("form"), str):
                    form_map.setdefault(form_rec["form"].strip().translate(_APOSTROPHE_TRANS).casefold(), wid)
        form_index = {**form_map, **lemma_map}
        for item in hist.use_alone:
            wid = form_index.get(item.form.translate(_APOSTROPHE_TRANS).casefold())
            if wid is not None:
                origin = hist.word_positions[item.form]
                word_positions[wid] = min(origin, word_positions.get(wid, origin))
    return PriorHistory(still_missing, set(hist.letters), word_positions)


def check_rule4(
    report: Report,
    plan: dict,
    plan_path: Path,
    *,
    allow_missing_prior: bool,
    level_plans: LevelPlans | None = None,
    history: PriorHistory | None = None,
    use_alone_only: bool = False,
) -> None:
    """Rule 4: every used or recycled id was introduced in an earlier lesson of this
    plan or in the plan of an earlier arc position (§2a)."""
    level_plans = level_plans if level_plans is not None else load_level_plans(plan_path.parent)
    report.failures.extend(level_plans.failures)

    position = plan["arc_ref"]["position"]
    level = plan["arc_ref"]["level"]
    present_prior = sorted(p for p in level_plans.by_position if p < position)
    history = history if history is not None else read_prior_history(plan_path, level, position, level_plans)
    waived = False
    if history.missing:
        message = f"missing positions: {', '.join(map(str, history.missing))}"
        if allow_missing_prior:
            report.waivers.append(Outcome(codes.WAIVER_PRIOR_PLANS_MISSING, message))
            waived = True
        else:
            report.failures.append(
                Outcome(
                    codes.PRIOR_PLANS_MISSING,
                    f"positions below {position} have no plan file ({message}); rule 4 fails closed — "
                    "write the earlier plans, or re-run with --allow-missing-prior for an explicit waiver (§2a)",
                )
            )

    prior_introduced = {"letters": set(history.letters), "grammar": set(), "vocabulary": set(history.word_positions)}
    for prior_position in present_prior:
        _slug, prior_plan, _path = level_plans.by_position[prior_position]
        for kind, ids in collect_introductions(prior_plan, use_alone_only=use_alone_only).items():
            prior_introduced[kind].update(ids)

    def unverifiable(item: str, lesson_n: int, step_id: str | None, what: str) -> None:
        report.not_checked.append(
            Outcome(
                codes.INTRODUCED_EARLIER_UNVERIFIED,
                f"{what} id {item} is introduced in no plan that exists; earlier positions are "
                "missing under a waiver, so introduction cannot be verified (never a pass) (§2a)",
                lesson=lesson_n,
                step=step_id,
            )
        )

    def unknown(item: str, kind: str, lesson_n: int, step_id: str | None, what: str) -> None:
        report.failures.append(
            Outcome(
                codes.USED_NOT_INTRODUCED_EARLIER,
                f"{what} {kind} id {item} was introduced in no earlier lesson of this plan and in "
                "no plan of an earlier arc position (rule 4)",
                lesson=lesson_n,
                step=step_id,
            )
        )

    earlier_lessons: dict[str, set[str]] = {kind: set() for kind in _INTRO_KINDS}
    for lesson in plan["lessons"]:
        n = lesson["n"]
        lesson_introduced = collect_introductions({"lessons": [lesson]})
        for step in lesson["steps"]:
            uses = step.get("uses") or {}
            for kind in ("grammar", "vocabulary"):
                for item in uses.get(kind) or []:
                    if item in lesson_introduced[kind]:
                        continue  # introduced by this lesson; within-lesson order is rule 4's single-plan part
                    if item in earlier_lessons[kind] or item in prior_introduced[kind]:
                        continue
                    if waived:
                        unverifiable(item, n, step["id"], "used")
                    else:
                        unknown(item, kind, n, step["id"], "used")
        for item in lesson["inventory"]["vocabulary"]["recycled"]:
            if item in lesson_introduced["vocabulary"]:
                continue  # recycled_introduced_here (single-plan check) already fails this
            if item in earlier_lessons["vocabulary"] or item in prior_introduced["vocabulary"]:
                continue
            if waived:
                unverifiable(item, n, None, "recycled")
            else:
                unknown(item, "vocabulary", n, None, "recycled")
        for kind in _INTRO_KINDS:
            earlier_lessons[kind].update(lesson_introduced[kind])


def check_arc(report: Report, level: str, plan: dict, plan_path: Path) -> list[ArcPosition] | None:
    """Rule 5: arc_ref exists in the arc, the slug matches, and the letters agree —
    limited to what the arc carries as data (§2a).

    Returns the loaded arc (None when it is unavailable) so the mechanical
    letter rules read the same arc rule 5 checked.
    """
    arc_path = plan_path.parent / "_arc.yaml"
    if not arc_path.is_file():
        report.failures.append(
            Outcome(
                codes.ARC_UNAVAILABLE,
                f"{arc_path} does not exist; rule 5 needs the generated level arc "
                "(scripts/curriculum/arc/generate_arc.py --write)",
            )
        )
        return None
    try:
        source_rel = (yaml.safe_load(arc_path.read_text(encoding="utf-8")) or {}).get("source", {}).get("path")
    except yaml.YAMLError:
        source_rel = None
    repo_root = evidence_root(plan_path).parent.parent
    doc_path = repo_root / source_rel if isinstance(source_rel, str) else None
    try:
        arc = load_arc(level, arc_path=arc_path, doc_path=doc_path)
    except (OSError, ValueError, ArcStaleError) as error:
        report.failures.append(Outcome(codes.ARC_UNAVAILABLE, f"{arc_path}: {error}"))
        return None

    arc_ref = plan["arc_ref"]
    if arc_ref["level"] != level:
        report.failures.append(
            Outcome(
                codes.ARC_REF_UNKNOWN,
                f"arc_ref.level is {arc_ref['level']!r} but the plan is validated as level {level!r} (rule 5)",
            )
        )
        return arc
    record = next((entry for entry in arc if entry.position == arc_ref["position"]), None)
    if record is None:
        report.failures.append(
            Outcome(
                codes.ARC_REF_UNKNOWN,
                f"arc position {arc_ref['position']} does not exist in {arc_path} "
                f"(the arc has positions 1..{max(e.position for e in arc)}) (rule 5)",
            )
        )
        return arc
    if plan["slug"] != record.slug:
        report.failures.append(
            Outcome(
                codes.ARC_SLUG_MISMATCH,
                f"the plan's slug {plan['slug']!r} differs from the arc slug at position "
                f"{record.position}, {record.slug!r} (rule 5)",
            )
        )

    letters_by_lesson: list[tuple[int, list[str]]] = []
    for lesson in plan["lessons"]:
        letters = list((lesson["inventory"].get("phonetics") or {}).get("letters") or [])
        if letters:
            letters_by_lesson.append((lesson["n"], letters))
    taught = [letter for _n, letters in letters_by_lesson for letter in letters]

    if record.letters is None:
        step_letters = [
            (lesson["n"], step["id"], letter)
            for lesson in plan["lessons"]
            for step in lesson["steps"]
            for letter in (step.get("introduces") or {}).get("letters") or []
        ]
        if letters_by_lesson or step_letters:
            detail = []
            if letters_by_lesson:
                detail.append(
                    "phonetics.letters in lessons "
                    + ", ".join(f"{n} ({' '.join(letters)})" for n, letters in letters_by_lesson)
                )
            if step_letters:
                detail.append(
                    "introduces.letters in steps "
                    + ", ".join(f"{n}/{step} ({letter})" for n, step, letter in step_letters)
                )
            report.failures.append(
                Outcome(
                    codes.LETTERS_IN_NON_LITERACY_PLAN,
                    f"arc position {record.position} ({record.slug}) carries no letters, so the plan "
                    "introduces no letters; found " + "; ".join(detail) + " (rule 5)",
                )
            )
        return arc

    seen: dict[str, int] = {}
    for n, letters in letters_by_lesson:
        for letter in letters:
            if letter in seen:
                report.failures.append(
                    Outcome(
                        codes.LETTER_INTRODUCED_TWICE,
                        f"letter {letter} is introduced by both lesson {seen[letter]} and lesson {n} (rule 5)",
                        lesson=n,
                    )
                )
            else:
                seen[letter] = n
    arc_letters = set(record.letters)
    taught_set = set(taught)
    missing = sorted(arc_letters - taught_set)
    extra = sorted(taught_set - arc_letters)
    if missing:
        report.failures.append(
            Outcome(
                codes.ARC_LETTERS_MISMATCH,
                f"letters the arc assigns to position {record.position} but no lesson teaches "
                f"(missing): {' '.join(missing)} (rule 5)",
            )
        )
    if extra:
        report.failures.append(
            Outcome(
                codes.ARC_LETTERS_MISMATCH,
                f"letters the lessons teach that the arc does not assign to position "
                f"{record.position} (extra): {' '.join(extra)} (rule 5)",
            )
        )
    return arc
