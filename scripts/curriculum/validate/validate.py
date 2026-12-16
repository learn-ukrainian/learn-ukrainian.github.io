"""Module plan validator — library and CLI (issue #8412, Briefs A and B).

The complete §6 gate of docs/epics/fresh-build-plan-schema.md: §2 rules 1–7
with the semantics of §2a. One plan is checked against its evidence pack and
the level word store (rules 1, 2, 3, 6, 7, the inventory/introductions
equality, the single-plan part of rule 4), against every plan at an earlier
arc position (rule 4), against the level arc (rule 5), against the level
grammar registry, and against its own generated scope sidecar and its module
title. Pilots written out of order can be validated with an explicit, printed
waiver (--allow-missing-prior); --strict refuses every waiver flag and
verifies the registry is append-only over git history, so a plan that needs a
waiver can never be built or merged as buildable.

The mechanical gates M1, M3 and M5 (mechanical.py, issue #9138) are structural checks over the
plan, the arc and the word store that plan reviewers had to make by hand;
what reads a proxy is reported as a note or not_checked, never as a failure.
The review gates C1–C20 (review_gates.py, issue #9487) decide the plan defects plan
reviewers marked checkable: C1–C4, C7–C15 and C17–C20 fail; C5, C6, C16 and the form-dependent
cases of C4, C10 and C13 (and an odd-one-out feature C11 cannot compute, a recalled repeat
display in C15, a sentence C19 finds decodable earlier) are notes.

--provisional-pack is the plan-review mode (docs/epics/fresh-build-review-contracts.md
"Contract 1"): the plan still points at a pack whose sha256 it does not carry yet,
so the evidence_ref.sha256 comparison alone becomes the not_checked item
pending_promotion; every other rule runs, including the append-only registry check
that --strict adds (a provisional pass must never skip a check that plan-promote's
strict validation needs later). --write-report stores the run as the plan-review
manifest's plan-validate input.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections.abc import Mapping
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    __package__ = "scripts.curriculum.validate"

from scripts.build.fresh.a1_trial import SETTINGS_RELATIVE_PATH, A1TrialConfigError, A1TrialLesson, load_a1_trial
from scripts.build.fresh.draft_schema import load_schema
from scripts.build.fresh.gen_draft_schemas import LEVELS as DRAFT_LEVELS
from scripts.build.fresh.gen_draft_schemas import draft_schema_filename

from ..arc.loader import SCHEMA_PATH as ARC_SCHEMA_PATH
from ..evidence import lock as evidence_lock
from . import a1_reference, codes, config
from .activity_report import UNSCORED_ACTIVITY_TYPES
from .activity_report import plan_report as build_plan_report
from .cross import check_arc, check_rule4, load_level_plans, read_prior_history
from .loader import (
    PLAN_SCHEMA_PATH,
    REPO_ROOT,
    PlanError,
    check_plan_slug,
    evidence_root,
    load_plan,
    read_plan_text,
    resolve_plan_path,
    retired_plan_paths,
    sha256_of,
)
from .mechanical import check_mechanical
from .pack import load_pack, load_words, lock_digest
from .placement_table import PLACEMENT_TABLE_REL, PlacementTableError, load_placement_table
from .registry import check_append_only, check_plan_against_registry, load_registry, registry_path_for
from .report import Outcome, Report
from .review_gates import check_review_gates
from .scope import check_scope_sidecar, check_title, scope_sidecar_path, title_quantities_outcome

_CYRILLIC = re.compile(r"[А-Яа-яЇїІіЄєҐґЬь]")
_STRESS_MARKS = ("\u0301", "\u0300")  # combining acute, combining grave

REPORT_NAME = "plan-validate.report.json"

#: Where a needs entry's evidence record lives (r9): pack id prefix, or the
#: step's own paradigm block.
_NEED_ID_PREFIX = {"example": "EX-", "quote": "T-", "culture": "T-", "error": "E-", "video": "V-", "image": "I-"}

#: Exact-digest legacy hold list for the 6 promoted A1 plans predating the
#: activity-in-step-and-consolidation rule (AC-3 decision, 2026-12-06).
#: Any byte edit, any new or re-planned plan, and any --provisional-pack /
#: Contract 1 run fails closed with ACTIVITY_IN_STEP_AND_CONSOLIDATION.
_LEGACY_OVERLAP_PROMOTED_PINS: dict[tuple[str, str], str] = {
    ("a1", "sounds-letters-and-hello"): "f290cd80d3e2f273840db2fcc50cc468c093c66cc95d1462111cec4a0bc63655",
    ("a1", "who-am-i"): "fd752e73a30cd964d17050a9f1e4efeeb3214dfa4b049ba76a41a20a976bfc4f",
    ("a1", "my-family"): "b009b72f7a7ccd1a26efa2daee7f8b2dfab941254ab3e52f08cb7f05cad14335",
    ("a1", "reading-ukrainian"): "d2a83f421c29257d3ff93d3985f14714b28b6a59e776c81bef028ce929e44642",
    ("a1", "first-conversations"): "c1cdd7c323907e070d677311482e134a80e5a120fb804d3d700c970822a7ba0f",
    ("a1", "things-have-gender"): "c0b9d8b4b1b21bb71a13f75dffb80c244b36b5baabd02b8a9adb988ca490aa92",
}


#: Cyrillic is allowed only in these prose fields (rule 7, §2a "Rule 7,
#: precisely"), plus single letters in phonetics.letters / introduces.letters
#: (schema-enforced), dialogue.places[].name (r9: prose, like speaker name) and
#: the inventory vocabulary lemmas (rule 7: a lemma equals the word-store
#: record's lemma, which is Ukrainian).
def _cyrillic_allowed(path: tuple) -> bool:
    """path is the JSON path of a string value inside the plan."""
    if path in (("title",), ("subtitle",), ("focus",), ("overview_en",)):
        return True
    if path[0] == "objectives":
        return True
    if path[0] != "lessons" or len(path) < 3:
        return False
    rest = path[2:]
    # single letters in phonetics.letters and introduces.letters (schema
    # already enforces the single-letter shape)
    if rest == ("inventory", "phonetics", "letters", rest[-1]) and len(rest) == 4:
        return True
    if len(rest) == 5 and rest[0] == "steps" and rest[2:] == ("introduces", "letters", rest[-1]):
        return True
    # vocabulary lemmas equal the word-store record's lemma, which is Ukrainian
    if len(rest) == 5 and rest[:3] in (("inventory", "vocabulary", "core"), ("inventory", "vocabulary", "incidental")):
        return rest[4] == "lemma"
    if rest in (("title",), ("job",), ("rationale",)):
        return True
    if len(rest) >= 2 and rest[0] == "steps" and rest[2:] == ("teach",):
        return True
    if len(rest) >= 2 and rest[0] == "activities" and rest[2:] == ("focus",):
        return True
    # English teacher metalanguage may quote taught Ukrainian; ids remain Latin.
    if rest[0] == "steps" and rest[2:3] == ("task",):
        if rest[3:] in (("context_en",), ("instruction_en",)):
            return True
        if len(rest) == 5 and rest[3] == "success_criteria_en":
            return True
    if len(rest) == 7 and rest[0] == "steps" and rest[2:4] == ("task", "learner_reads") and rest[5] == "words":
        return True
    if rest[0] == "activities" and (
        (len(rest) == 4 and rest[2] == "options")
        or (len(rest) == 6 and rest[2] == "learner_reads" and rest[4] == "words")
    ):
        return True
    if rest[0] == "activities" and rest[2:3] == ("item_kinds",) and rest[4:5] in {
        ("target_record",), ("option_records",),
    }:
        # Letter selectors are validated against the lesson's phonetics
        # inventory by the A1 choices gate.
        return True
    if len(rest) >= 2 and rest[0] == "videos" and rest[2:] == ("use",):
        return True
    if rest[0] == "dialogue":
        if rest[1:] in (("situation",), ("setting",), ("target_grammar",)):
            return True
        if len(rest) >= 3 and rest[1] == "speakers" and rest[3:] == ("name",):
            return True
        if len(rest) >= 3 and rest[1] == "places" and rest[3:] == ("name",):
            return True
    return False


def _fail(report: Report, code: str, message: str, lesson: int | None = None, step: str | None = None) -> None:
    report.failures.append(Outcome(code, message, lesson, step))


def _always_not_checked(report: Report) -> None:
    """The not_checked items every run reports (§2a), pass or fail."""
    report.not_checked.append(
        Outcome(codes.MINUTES_CONSTANTS_UNDEFINED, codes.DESCRIPTIONS[codes.MINUTES_CONSTANTS_UNDEFINED])
    )
    report.not_checked.append(
        Outcome(
            codes.ARC_HAS_NO_STRUCTURED_GRAMMAR_OR_VOCABULARY,
            codes.DESCRIPTIONS[codes.ARC_HAS_NO_STRUCTURED_GRAMMAR_OR_VOCABULARY],
        )
    )


def _check_stress_marks(report: Report, plan_text: str) -> None:
    """U+0301 or U+0300 anywhere in the plan file fails (rule 7)."""
    for line_no, line in enumerate(plan_text.splitlines(), start=1):
        for mark in _STRESS_MARKS:
            if mark in line:
                _fail(
                    report,
                    codes.STRESS_MARK_IN_PLAN,
                    f"U+{ord(mark):04X} in {line.strip()!r} (line {line_no}); stress lives in the word store",
                )


def _check_cyrillic(report: Report, plan: dict) -> None:
    """Cyrillic outside the allowed prose fields fails (rule 7)."""

    def walk(node: object, path: tuple) -> None:
        if isinstance(node, str):
            if _CYRILLIC.search(node) and not _cyrillic_allowed(path):
                _fail(report, codes.CYRILLIC_IN_DISALLOWED_FIELD, f"{'/'.join(map(str, path))}: {node!r}")
        elif isinstance(node, dict):
            for key, value in node.items():
                walk(value, (*path, key))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, (*path, index))

    walk(plan, ())


def _activity_allowlist(report: Report, level: str, schema_path: Path | None) -> set[str] | None:
    """The level's activity type allowlist, read at run time; None when it failed."""
    schema_path = schema_path or REPO_ROOT / f"schemas/activities-{level}.schema.json"
    if not schema_path.is_file():
        _fail(
            report,
            codes.ACTIVITY_SCHEMA_UNAVAILABLE,
            f"{schema_path} does not exist; there is no fallback to another level or to activities-base",
        )
        return None
    definitions = json.loads(schema_path.read_text(encoding="utf-8")).get("definitions", {})
    allowed: set[str] = set()
    for key in definitions:
        if not key.endswith(f"-{level}"):
            _fail(
                report,
                codes.ACTIVITY_SCHEMA_MALFORMED,
                f"{schema_path} definition {key!r} lacks the -{level} suffix; "
                "there is no fallback to another level or to activities-base",
            )
            return None
        allowed.add(key[: -len(f"-{level}")])
    return allowed


def _check_lesson_shape(report: Report, plan: dict) -> None:
    """Rule 1, the lesson-kind rules and rule 2 (§2a)."""
    lessons = plan["lessons"]
    if not lessons:
        _fail(report, codes.LESSONS_EMPTY, "lessons is empty; a module has at least one lesson (rule 1)")
        return
    numbers = [lesson["n"] for lesson in lessons]
    if numbers != list(range(1, len(lessons) + 1)):
        _fail(
            report,
            codes.LESSON_N_NOT_CONTIGUOUS,
            f"lesson n values are {numbers}, not 1..{len(lessons)} contiguous (rule 1)",
        )

    checkpoint_module = all(lesson["kind"] == "checkpoint" for lesson in lessons)
    for index, lesson in enumerate(lessons):
        n = lesson["n"]
        last = index == len(lessons) - 1
        if lesson.get("closes_with_recap") and not last:
            _fail(
                report,
                codes.CLOSES_WITH_RECAP_NOT_LAST,
                "closes_with_recap is allowed only on the last lesson (rule 1)",
                lesson=n,
            )
        for step in lesson["steps"]:
            step_id = step["id"]
            introduces = step.get("introduces") or {}
            introduced = any(introduces.get(key) for key in ("letters", "grammar", "vocabulary"))
            if step["kind"] != "teach" and introduced:
                _fail(
                    report,
                    codes.INTRODUCES_ON_NON_TEACH_STEP,
                    f"a {step['kind']} step carries a non-empty introduces (§2a)",
                    lesson=n,
                    step=step_id,
                )
        if lesson["kind"] != "teach":
            inventory = lesson["inventory"]
            phonetics = inventory.get("phonetics") or {}
            step_introduced = any(
                any((step.get("introduces") or {}).get(key) for key in ("letters", "grammar", "vocabulary"))
                for step in lesson["steps"]
            )
            non_empty = (
                bool(phonetics.get("letters"))
                or bool(phonetics.get("sounds"))
                or bool(inventory.get("grammar"))
                or bool(inventory["vocabulary"]["core"])
                or (lesson["kind"] == "about" and step_introduced)
            )
            if non_empty:
                _fail(
                    report,
                    codes.NON_TEACH_LESSON_INTRODUCES,
                    f"a {lesson['kind']} lesson introduces nothing: phonetics, grammar and "
                    "vocabulary.core must be empty (§2a)",
                    lesson=n,
                )
            if lesson["kind"] != "about":
                for step in lesson["steps"]:
                    if step["kind"] == "teach":
                        _fail(
                            report,
                            codes.TEACH_STEP_OUTSIDE_TEACH_LESSON,
                            f"a teach step exists only in a teach or about lesson, not in a {lesson['kind']} lesson (§2a)",
                            lesson=n,
                            step=step["id"],
                        )
        if lesson["kind"] == "checkpoint":
            for step in lesson["steps"]:
                if step["kind"] != "practice":
                    _fail(
                        report,
                        codes.CHECKPOINT_STEP_KIND,
                        f"a checkpoint lesson has practice steps only, not {step['kind']} (§2a)",
                        lesson=n,
                        step=step["id"],
                    )

    if checkpoint_module:
        return  # checkpoint modules are exempt from the closing shapes (rule 1)
    last_lesson = lessons[-1]
    if last_lesson["kind"] == "recap":
        return  # closing shape (a)
    if last_lesson["kind"] in {"teach", "about"} and last_lesson.get("closes_with_recap"):
        final = last_lesson["steps"][-1] if last_lesson["steps"] else None
        introduces = (final or {}).get("introduces") or {}
        clean_recap = (
            final is not None
            and final["kind"] == "recap"
            and not any(introduces.get(key) for key in ("letters", "grammar", "vocabulary"))
        )
        if clean_recap:
            report.notes.append(
                Outcome(
                    codes.CLOSING_SHAPE_B_NEEDS_PLAN_REVIEW,
                    f"the module closes with a {last_lesson['kind']} lesson carrying closes_with_recap; "
                    "the plan review must confirm this closing shape (rule 1b)",
                    lesson=last_lesson["n"],
                )
            )
            return
        _fail(
            report,
            codes.CLOSING_SHAPE_INVALID,
            "closing shape (b) requires a final recap step that introduces nothing (rule 1)",
            lesson=last_lesson["n"],
        )
        return
    _fail(
        report,
        codes.CLOSING_SHAPE_INVALID,
        f"the last lesson is kind {last_lesson['kind']!r}; the module must close with a recap lesson "
        "or with a teach or about lesson carrying closes_with_recap (rule 1)",
        lesson=last_lesson["n"],
    )


def _step_introduces(step: dict) -> dict[str, list]:
    introduces = step.get("introduces") or {}
    return {key: list(introduces.get(key) or []) for key in ("letters", "grammar", "vocabulary")}


def _check_inventory_and_order(
    report: Report, plan: dict, *, trial_lessons: Mapping[int, object] | None = None
) -> None:
    """Inventory equals declared introductions; the single-plan part of rule 4 (§2a)."""
    for lesson in plan["lessons"]:
        n = lesson["n"]
        inventory = lesson["inventory"]
        vocabulary = inventory["vocabulary"]

        introduced_by: dict[tuple[str, str], list[str]] = {}
        for step in lesson["steps"]:
            for kind, items in _step_introduces(step).items():
                for item in items:
                    introduced_by.setdefault((kind, item), []).append(step["id"])

        if lesson["kind"] == "teach":
            # a non-teach lesson's non-empty inventory already failed NON_TEACH_LESSON_INTRODUCES
            for (kind, item), step_ids in sorted(introduced_by.items()):
                if len(step_ids) > 1:
                    _fail(
                        report,
                        codes.INTRODUCED_TWICE,
                        f"{kind} item {item!r} is introduced by two steps: {', '.join(step_ids)} (§2a)",
                        lesson=n,
                    )

            declared = {
                "letters": sorted((inventory.get("phonetics") or {}).get("letters") or []),
                "grammar": sorted(entry["id"] for entry in inventory.get("grammar") or []),
                "vocabulary": sorted(entry["evidence"] for entry in vocabulary["core"]),
            }
            introduced = {kind: sorted(item for (k, item) in introduced_by if k == kind) for kind in declared}
            for kind in ("letters", "grammar", "vocabulary"):
                missing = sorted(set(introduced[kind]) - set(declared[kind]))
                extra = sorted(set(declared[kind]) - set(introduced[kind]))
                label = {
                    "letters": "phonetics.letters",
                    "grammar": "grammar[].id",
                    "vocabulary": "vocabulary.core[].evidence",
                }[kind]
                if missing:
                    _fail(
                        report,
                        codes.INVENTORY_INTRODUCTION_MISMATCH,
                        f"introduced by steps but missing from {label}: {', '.join(missing)} (§2a)",
                        lesson=n,
                    )
                if extra:
                    _fail(
                        report,
                        codes.INVENTORY_INTRODUCTION_MISMATCH,
                        f"in {label} but introduced by no step: {', '.join(extra)} (§2a)",
                        lesson=n,
                    )

            # Within-lesson order: a used id the same lesson introduces must come
            # from an earlier step (rule 4, single-plan part).
            introduced_so_far: set[str] = set()
            for step in lesson["steps"]:
                uses = step.get("uses") or {}
                for kind in ("grammar", "vocabulary"):
                    for item in uses.get(kind) or []:
                        if (kind, item) in introduced_by and item not in introduced_so_far:
                            _fail(
                                report,
                                codes.USES_BEFORE_INTRODUCTION,
                                f"{kind} id {item} is used here but introduced by a later step of this lesson (rule 4)",
                                lesson=n,
                                step=step["id"],
                            )
                for _kind, items in _step_introduces(step).items():
                    introduced_so_far.update(items)

        # Recycled-vocabulary checks need only the current lesson; they run for
        # every lesson kind, teach or not (§2a).
        lesson_introduced_words = {item for (kind, item) in introduced_by if kind == "vocabulary"}
        recycled = list(vocabulary["recycled"])
        used_words = [
            (step["id"], item)
            for step in lesson["steps"]
            for item in ((step.get("uses") or {}).get("vocabulary") or [])
        ]
        for step_id, item in used_words:
            if item not in lesson_introduced_words and item not in recycled:
                _fail(
                    report,
                    codes.USES_NOT_RECYCLED,
                    f"vocabulary id {item} is neither introduced by this lesson nor listed in recycled (§2a)",
                    lesson=n,
                    step=step_id,
                )
        trial = (trial_lessons or {}).get(n)
        relax_recycled = bool(trial is not None and getattr(trial, "planned_word_tiers", False))
        if not relax_recycled:
            for group in ("core", "incidental"):
                for item in vocabulary.get(group) or []:
                    if isinstance(item, dict) and "tier" in item:
                        _fail(
                            report,
                            codes.A1_TRIAL_CONFIG_INVALID,
                            f"lesson {n} {group} word {item.get('evidence')!r}: vocabulary 'tier' is only permitted on active A1 trial lessons",
                            lesson=n,
                        )
        for item in recycled:
            if item in lesson_introduced_words:
                _fail(
                    report,
                    codes.RECYCLED_INTRODUCED_HERE,
                    f"recycled id {item} is introduced by this same lesson (§2a)",
                    lesson=n,
                )
            if not relax_recycled and item not in {used for _, used in used_words}:
                _fail(
                    report,
                    codes.RECYCLED_NOT_USED,
                    f"recycled id {item} is used by no step of this lesson (§2a)",
                    lesson=n,
                )


def _check_activities(
    report: Report,
    plan: dict,
    allowlist: set[str] | None,
    *,
    legacy_overlap_digest: str | None = None,
    trial_lessons: Mapping[int, object] | None = None,
) -> None:
    """Rule 6 and the r9 error_refs/paradigm checks."""
    for lesson in plan["lessons"]:
        n = lesson["n"]
        activities = lesson.get("activities") or []
        if lesson["kind"] == "about":
            if activities:
                ids = ", ".join(activity["id"] for activity in activities)
                _fail(
                    report,
                    codes.ABOUT_LESSON_HAS_ACTIVITIES,
                    f"an about lesson carries no activities; found {ids} (rule 6)",
                    lesson=n,
                )
            consolidation = lesson.get("consolidation") or []
            if consolidation:
                _fail(
                    report,
                    codes.ABOUT_LESSON_HAS_ACTIVITIES,
                    f"an about lesson carries no consolidation activities; found {', '.join(consolidation)} (rule 6)",
                    lesson=n,
                )
            patterns = (lesson.get("practice") or {}).get("patterns") or []
            if patterns:
                _fail(
                    report,
                    codes.ABOUT_LESSON_HAS_ACTIVITIES,
                    f"an about lesson carries no practice.patterns; found {', '.join(patterns)} (rule 6)",
                    lesson=n,
                )
            for step in lesson["steps"]:
                step_practice = step.get("practice") or []
                if step_practice:
                    _fail(
                        report,
                        codes.ABOUT_LESSON_HAS_ACTIVITIES,
                        f"an about lesson step carries no practice activities; found {', '.join(step_practice)} (rule 6)",
                        lesson=n,
                        step=step["id"],
                    )
            continue
        seen: set[str] = set()
        defined: set[str] = set()
        for activity in activities:
            activity_id = activity["id"]
            if activity_id in seen:
                _fail(
                    report,
                    codes.DUPLICATE_ACTIVITY_ID,
                    f"activity id {activity_id!r} is defined twice (rule 6)",
                    lesson=n,
                )
            seen.add(activity_id)
            defined.add(activity_id)
            if allowlist is not None and activity["type"] not in allowlist:
                _fail(
                    report,
                    codes.UNKNOWN_ACTIVITY_TYPE,
                    f"activity {activity_id} has type {activity['type']!r}, not in the level allowlist (rule 6)",
                    lesson=n,
                )
            if activity["type"] in {"quiz", "fill-in"} and "options" not in activity:
                report.notes.append(
                    Outcome(codes.OPTIONS_MISSING, f"activity {activity_id} requires options (PR1 advisory)", n)
                )
            if activity["type"] in UNSCORED_ACTIVITY_TYPES and "options" in activity:
                report.notes.append(
                    Outcome(
                        codes.OPTIONS_FORBIDDEN, f"unscored activity {activity_id} forbids options (PR1 advisory)", n
                    )
                )
            for option in activity.get("options", []):
                if unicodedata.normalize("NFC", option) != option:
                    _fail(
                        report, codes.OPTIONS_NOT_NFC, f"activity {activity_id} option {option!r} is not NFC", lesson=n
                    )
            for selection in activity.get("learner_reads", []):
                if isinstance(selection, dict):
                    for word in selection["words"]:
                        if unicodedata.normalize("NFC", word) != word:
                            _fail(
                                report,
                                codes.LEARNER_READ_WORD_NOT_NFC,
                                f"activity {activity_id} learner_reads {selection['ref']} word {word!r} is not NFC",
                                lesson=n,
                            )
            error_refs = activity.get("error_refs")
            if activity["type"] == "error-correction" and not error_refs:
                _fail(
                    report,
                    codes.ERROR_REFS_MISSING,
                    f"activity {activity_id} is error-correction but carries no error_refs (r9)",
                    lesson=n,
                )
            if activity["type"] != "error-correction" and error_refs:
                _fail(
                    report,
                    codes.ERROR_REFS_FORBIDDEN,
                    f"activity {activity_id} is {activity['type']}, not error-correction, but carries error_refs (r9)",
                    lesson=n,
                )
        referenced: list[tuple[str, str | None]] = []
        consolidation = list(lesson.get("consolidation") or [])
        consolidation_ids = set(consolidation)
        trial = (trial_lessons or {}).get(n)
        step_freedom = bool(trial is not None and getattr(trial, "writer_step_freedom", False))
        for step in lesson["steps"]:
            step_practice = list(step.get("practice") or [])
            if step["kind"] == "teach" and not step_practice:
                if step_freedom:
                    report.notes.append(
                        Outcome(
                            codes.TEACH_STEP_WITHOUT_PRACTICE,
                            "a teach step lists no practice activity (advisory under A1 trial Change 3)",
                            n,
                            step["id"],
                        )
                    )
                else:
                    _fail(
                        report,
                        codes.TEACH_STEP_WITHOUT_PRACTICE,
                        "a teach step lists at least one practice activity (rule 6)",
                        lesson=n,
                        step=step["id"],
                    )
            referenced += [(activity_id, step["id"]) for activity_id in step_practice]
            seen_overlap: set[str] = set()
            for activity_id in step_practice:
                if activity_id in consolidation_ids and activity_id not in seen_overlap:
                    seen_overlap.add(activity_id)
                    if legacy_overlap_digest is not None:
                        report.not_checked.append(
                            Outcome(
                                codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION,
                                f"activity {activity_id!r} appears in both step {step['id']!r} practice and consolidation "
                                f"of lesson {n} (legacy promoted plan digest {legacy_overlap_digest[:12]}…; "
                                "fails on any edit or --provisional-pack)",
                                lesson=n,
                                step=step["id"],
                            )
                        )
                    else:
                        _fail(
                            report,
                            codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION,
                            f"activity {activity_id!r} appears in both step {step['id']!r} practice and consolidation "
                            f"of lesson {n}; each activity has one placement (rule 6)",
                            lesson=n,
                            step=step["id"],
                        )
        referenced += [(activity_id, None) for activity_id in consolidation]
        referenced += [(activity_id, None) for activity_id in (lesson.get("practice") or {}).get("patterns") or []]
        for activity_id, step_id in referenced:
            if activity_id not in defined:
                where = f"referenced by step {step_id}" if step_id else "referenced by consolidation/practice.patterns"
                _fail(
                    report,
                    codes.UNKNOWN_ACTIVITY_ID,
                    f"activity id {activity_id!r} ({where}) is not defined in this lesson (rule 6)",
                    lesson=n,
                )


def _check_workbook_presence(
    report: Report, plan: dict, *, trial_lessons: Mapping[int, A1TrialLesson] | None = None,
) -> None:
    """Every lesson that is neither recap nor about has a workbook activity (issue #8889 r5 §A1).

    The recap lesson (``kind: recap``) is identified structurally, not by
    position: it keeps its accepted shape (R-03, arc D4) and is not given a
    second exercise set. An ``about`` lesson (``kind: about``) is about the
    language and carries no activities at all. A "closing shape (b)" teach
    lesson that ends with a recap *step* (``closes_with_recap``) is not itself
    a recap lesson — its ``kind`` stays ``teach`` — so it still needs a
    workbook activity like any other teach lesson.
    """
    for lesson in plan["lessons"]:
        if lesson["kind"] in {"recap", "about"}:
            continue
        trial = trial_lessons.get(lesson["n"]) if trial_lessons is not None else None
        if trial is not None and trial.writer_step_freedom:
            continue
        activities = lesson.get("activities") or []
        if not any(activity["placement"] == "workbook" for activity in activities):
            _fail(
                report,
                codes.WORKBOOK_ACTIVITY_MISSING,
                f"lesson {lesson['n']} (kind {lesson['kind']!r}) has no placement: workbook activity; "
                "every lesson that is neither recap nor about has one (issue #8889 r5 §A1)",
                lesson=lesson["n"],
            )


def _check_overview_en(report: Report, plan: dict, *, provisional: bool, strict: bool) -> None:
    """Require learner-facing English overview_en on new A1 Contract 1 submissions."""
    overview = plan.get("overview_en")
    if overview is not None and plan["level"] != "a1":
        _fail(
            report,
            codes.OVERVIEW_EN_LEVEL,
            f"overview_en is A1-only: a {plan['level']} module adds no English overview "
            "(A2 is Ukrainian and the English share is never raised, requirement R-15)",
        )
        return
    if overview is not None:
        stripped = overview.strip() if isinstance(overview, str) else ""
        if len(stripped) < 40 or not re.search(r"[A-Za-z]", stripped):
            _fail(
                report,
                codes.OVERVIEW_EN_MISSING,
                "overview_en must be at least 40 characters of learner-facing English prose",
            )
        return
    if plan["level"] != "a1" or not (provisional or strict):
        return
    outcome = Outcome(
        codes.OVERVIEW_EN_MISSING,
        "module plan lacks learner-facing overview_en (required on new A1 Contract 1 submissions)",
    )
    (report.failures if provisional else report.not_checked).append(outcome)


def _check_activity_placement(
    report: Report,
    plan: dict,
    level: str,
    allowlist: set[str] | None,
    placement_table_path: Path | None,
) -> None:
    """A type's placement must be allowed by the generated placement table (issue #8889 r5 §B2).

    Skips a type the schema allowlist already rejected (UNKNOWN_ACTIVITY_TYPE
    reports that), so one bad type is never double-reported. A level the
    table does not cover (outside the CORE fresh-build levels) is
    not_checked, not failed.
    """
    try:
        table = load_placement_table(placement_table_path)
    except (OSError, PlacementTableError) as error:
        _fail(report, codes.PLACEMENT_TABLE_UNAVAILABLE, f"cannot load the placement table: {error}")
        return
    level_table = table.get("levels", {}).get(level)
    if level_table is None:
        report.not_checked.append(
            Outcome(
                codes.PLACEMENT_LEVEL_NOT_COVERED,
                f"level {level!r} is not covered by the generated placement table "
                f"(covers {sorted(table.get('levels', {}))}); the placement rule is not checked here",
            )
        )
        return
    for lesson in plan["lessons"]:
        n = lesson["n"]
        for activity in lesson.get("activities") or []:
            activity_type = activity["type"]
            if allowlist is not None and activity_type not in allowlist:
                continue
            allowed = level_table.get(activity_type, "forbidden")
            if allowed == "forbidden":
                _fail(
                    report,
                    codes.ACTIVITY_PLACEMENT_FORBIDDEN,
                    f"activity {activity['id']} has type {activity_type!r}, which the placement table "
                    f"forbids at level {level!r} (issue #8889 r5 §B2)",
                    lesson=n,
                )
            elif allowed != "both" and allowed != activity["placement"]:
                _fail(
                    report,
                    codes.ACTIVITY_PLACEMENT_NOT_ALLOWED,
                    f"activity {activity['id']} has type {activity_type!r} placed {activity['placement']!r}, "
                    f"but the placement table allows only {allowed!r} for it at level {level!r} (issue #8889 r5 §B2)",
                    lesson=n,
                )


def _check_dialogue_and_needs(report: Report, plan: dict, draft_step_id: re.Pattern[str]) -> None:
    """Check step IDs, dialogue references, speaker evidence, needs and paradigm IDs."""
    for lesson in plan["lessons"]:
        n = lesson["n"]
        step_ids: list[str] = []
        seen_step_ids: set[str] = set()
        for step in lesson["steps"]:
            if not draft_step_id.search(step["id"]):
                _fail(
                    report,
                    codes.DRAFT_STEP_ID_INVALID,
                    f"step id {step['id']!r} does not match the lesson draft schema pattern {draft_step_id.pattern!r}",
                    lesson=n,
                    step=step["id"],
                )
            if step["id"] in seen_step_ids:
                _fail(
                    report,
                    codes.DUPLICATE_STEP_ID,
                    f"step id {step['id']!r} appears twice in this lesson; dialogue.step and "
                    "within-lesson ordering become ambiguous (rule 6)",
                    lesson=n,
                    step=step["id"],
                )
            seen_step_ids.add(step["id"])
            step_ids.append(step["id"])
        dialogue = lesson.get("dialogue")
        if dialogue is not None:
            if "step" not in dialogue:
                _fail(report, codes.DIALOGUE_STEP_MISSING, "the dialogue block carries no step id (r9)", lesson=n)
            elif dialogue["step"] not in step_ids:
                _fail(
                    report,
                    codes.DIALOGUE_STEP_UNKNOWN,
                    f"dialogue.step {dialogue['step']!r} is not a step of this lesson (r9)",
                    lesson=n,
                )
            for index, speaker in enumerate(dialogue.get("speakers") or []):
                if "evidence" not in speaker:
                    _fail(
                        report,
                        codes.SPEAKER_EVIDENCE_MISSING,
                        f"speaker {index + 1} ({speaker.get('name')!r}) carries no word-store evidence id (r9)",
                        lesson=n,
                    )
        paradigm_ids: set[str] = set()
        for step in lesson["steps"]:
            paradigm = step.get("paradigm")
            if paradigm is not None:
                if paradigm["id"] in paradigm_ids:
                    _fail(
                        report,
                        codes.DUPLICATE_PARADIGM_ID,
                        f"paradigm id {paradigm['id']} appears twice in this lesson (r9)",
                        lesson=n,
                        step=step["id"],
                    )
                paradigm_ids.add(paradigm["id"])
            evidence = step.get("evidence") or []
            for need in step.get("needs") or []:
                if need == "paradigm":
                    satisfied = paradigm is not None
                else:
                    satisfied = any(item.startswith(_NEED_ID_PREFIX[need]) for item in evidence)
                if not satisfied:
                    _fail(
                        report,
                        codes.NEED_KIND_UNSATISFIED,
                        f"needs lists {need!r} but the step has no matching evidence record "
                        f"({'the step carries no paradigm' if need == 'paradigm' else 'no ' + _NEED_ID_PREFIX[need] + '… id in evidence'}) (r9)",
                        lesson=n,
                        step=step["id"],
                    )


def _text_hosting_step_ids(lesson: dict) -> set[str]:
    """Steps a true-false statement is checked against.

    A text host is the step named by ``dialogue.step``, or a step whose ``needs``
    contain ``quote``. Bilingual passages and ``video`` / ``culture`` needs are
    excluded on purpose: they are not texts a statement is checked against at
    this stage.
    """
    step_ids = {step["id"] for step in lesson.get("steps") or []}
    hosts: set[str] = set()
    dialogue = lesson.get("dialogue")
    if isinstance(dialogue, dict) and dialogue.get("step") in step_ids:
        hosts.add(dialogue["step"])
    for step in lesson.get("steps") or []:
        if "quote" in (step.get("needs") or []):
            hosts.add(step["id"])
    return hosts


def _activity_is_true_false(catalog: dict, activity_id: str) -> bool:
    activity = catalog.get(activity_id)
    return isinstance(activity, dict) and activity.get("type") == "true-false"


def _check_true_false_placement(report: Report, plan: dict) -> None:
    """R-19: true-false follows a text, stays within the text count, and does not run together."""
    for lesson in plan["lessons"]:
        n = lesson["n"]
        hosts = _text_hosting_step_ids(lesson)
        by_id = {activity["id"]: activity for activity in lesson.get("activities") or []}

        practice_refs: list[tuple[str, str]] = []
        for step in lesson.get("steps") or []:
            for activity_id in step.get("practice") or []:
                if not _activity_is_true_false(by_id, activity_id):
                    continue
                practice_refs.append((step["id"], activity_id))
                if step["id"] not in hosts:
                    _fail(
                        report,
                        codes.TRUE_FALSE_NOT_POST_TEXT,
                        f"true-false activity {activity_id} is in the practice of step {step['id']}, "
                        "which hosts neither the dialogue nor a quote (R-19)",
                        lesson=n,
                        step=step["id"],
                    )
        consolidation = list(lesson.get("consolidation") or [])
        consolidation_refs = [
            activity_id for activity_id in consolidation if _activity_is_true_false(by_id, activity_id)
        ]
        if consolidation_refs and not hosts:
            for activity_id in consolidation_refs:
                _fail(
                    report,
                    codes.TRUE_FALSE_NOT_POST_TEXT,
                    f"true-false activity {activity_id} is in consolidation, and this lesson has no text-hosting step (R-19)",
                    lesson=n,
                )
        total = len(practice_refs) + len(consolidation_refs)
        if total > len(hosts):
            _fail(
                report,
                codes.TRUE_FALSE_OVER_TEXT_COUNT,
                f"{total} true-false activities (practice and consolidation together) and {len(hosts)} text-hosting steps (R-19)",
                lesson=n,
            )
        for index in range(len(consolidation) - 1):
            left, right = consolidation[index], consolidation[index + 1]
            if _activity_is_true_false(by_id, left) and _activity_is_true_false(by_id, right):
                _fail(
                    report,
                    codes.TRUE_FALSE_RUN,
                    f"true-false activities {left} and {right} are adjacent in consolidation (R-19)",
                    lesson=n,
                )


def _check_word_facts(report: Report, plan: dict, store) -> None:
    """Rule 7's lemma/forms equality and the r8 incidental forms ban."""
    for lesson in plan["lessons"]:
        n = lesson["n"]
        vocabulary = lesson["inventory"]["vocabulary"]
        for entry in vocabulary["core"]:
            record = store.records.get(entry["evidence"])
            if record is None:
                continue  # UNKNOWN_WORD_ID is reported by the resolution pass
            if entry["lemma"] != record.lemma:
                _fail(
                    report,
                    codes.LEMMA_MISMATCH,
                    f"core entry {entry['evidence']} has lemma {entry['lemma']!r}, "
                    f"the word store records {record.lemma!r} (rule 7)",
                    lesson=n,
                )
            for tag in entry["forms"]:
                if tag not in record.form_tags:
                    _fail(
                        report,
                        codes.UNKNOWN_FORM_TAG,
                        f"core entry {entry['evidence']} cites form tag {tag!r}, "
                        "which the word-store record does not list (rule 7)",
                        lesson=n,
                    )
        for entry in vocabulary["incidental"]:
            if "forms" in entry:
                _fail(
                    report,
                    codes.INCIDENTAL_FORMS_PRESENT,
                    f"incidental entry {entry['evidence']} ({entry['lemma']!r}) carries forms; an incidental "
                    "word is neither taught nor drilled, so forms is forbidden on it (rule 7, r8)",
                    lesson=n,
                )
            record = store.records.get(entry["evidence"])
            if record is not None and entry["lemma"] != record.lemma:
                _fail(
                    report,
                    codes.LEMMA_MISMATCH,
                    f"incidental entry {entry['evidence']} has lemma {entry['lemma']!r}, "
                    f"the word store records {record.lemma!r} (rule 7)",
                    lesson=n,
                )
        for step in lesson["steps"]:
            paradigm = step.get("paradigm")
            if paradigm is None:
                continue
            record = store.records.get(paradigm["word"])
            if record is None:
                continue
            for tag in paradigm["forms"]:
                if tag not in record.form_tags:
                    _fail(
                        report,
                        codes.UNKNOWN_FORM_TAG,
                        f"paradigm {paradigm['id']} cites form tag {tag!r} of {paradigm['word']}, "
                        "which the word-store record does not list (rule 7, r9)",
                        lesson=n,
                        step=step["id"],
                    )


def lesson_citations(lesson: dict, *, writer: bool = False) -> list[tuple[str | None, str]]:
    """Citation locations for plan review, or the historical lesson prompt's subset."""
    found: list[tuple[str | None, str]] = []
    inventory = lesson.get("inventory") or {}
    vocabulary = inventory.get("vocabulary") or {}
    for tier in ("core", "incidental"):
        found += [
            (None, str(entry["evidence"])) for entry in vocabulary.get(tier, [])
            if isinstance(entry, dict) and "evidence" in entry
        ]
    found += [(None, str(item)) for item in vocabulary.get("recycled") or []]
    for step in lesson.get("steps", []):
        step_id = step.get("id")
        if not writer:
            for field in ("introduces", "uses"):
                found += [(step_id, item) for item in (step.get(field) or {}).get("vocabulary") or []]
        paradigm = step.get("paradigm")
        if isinstance(paradigm, dict):
            for field in ("word", "id"):
                if field in paradigm:
                    found.append((step_id, str(paradigm[field])))
    if not writer:
        found += [(None, item) for item in (lesson.get("practice") or {}).get("stress") or []]
    dialogue = lesson.get("dialogue")
    if isinstance(dialogue, dict):
        for field in ("speakers", "places"):
            found += [
                (None, str(entry["evidence"])) for entry in dialogue.get(field) or []
                if isinstance(entry, dict) and "evidence" in entry
            ]
        found += [(None, str(item)) for item in dialogue.get("evidence") or []]

    for step in lesson.get("steps", []):
        step_id = step.get("id")
        for field in ("explains", "evidence"):
            found += [(step_id, str(item)) for item in step.get(field) or []]
        if step.get("ref"):
            found.append((step_id, str(step["ref"])))
    for activity in lesson.get("activities", []):
        found += [(None, str(item)) for item in activity.get("error_refs") or []]
        found += [(None, item) for item in activity.get("targets") or []]
        found += [
            (None, item if isinstance(item, str) else item["ref"])
            for item in activity.get("learner_reads") or []
        ]
        if activity.get("model"):
            found.append((None, str(activity["model"])))
    found += [
        (None, str(entry["id"])) for entry in inventory.get("grammar", [])
        if isinstance(entry, dict) and "id" in entry
    ]
    found += [
        (None, str(entry["evidence"])) for entry in lesson.get("videos", [])
        if isinstance(entry, dict) and "evidence" in entry
    ]
    return found


def _word_ids_in_plan(plan: dict) -> list[tuple[int, str | None, str]]:
    """Word citations with their lesson and step locations (rule 3)."""
    return [
        (lesson["n"], step, identifier)
        for lesson in plan["lessons"]
        for step, identifier in lesson_citations(lesson)
        if identifier.startswith("W-")
    ]


def _pack_ids_in_plan(plan: dict) -> list[tuple[int, str | None, str]]:
    """Every non-W-… evidence id the plan cites, with its lesson number and step id (rule 3)."""
    found: list[tuple[int, str | None, str]] = []
    for lesson in plan["lessons"]:
        n = lesson["n"]
        for entry in lesson["inventory"].get("grammar") or []:
            found += [(n, None, item) for item in entry["evidence"]]
        for step in lesson["steps"]:
            found += [(n, step["id"], item) for item in step.get("evidence") or []]
        for activity in lesson.get("activities") or []:
            if "model" in activity:
                found.append((n, None, activity["model"]))
            found += [(n, None, item) for item in activity.get("error_refs") or []]
        for video in lesson.get("videos") or []:
            found.append((n, None, video["evidence"]))
        dialogue = lesson.get("dialogue")
        if dialogue is not None:
            found += [(n, None, item) for item in dialogue.get("evidence") or []]
    return found


def _check_error_ref_records(report: Report, plan: dict, pack) -> None:
    """error_refs resolve to E- error records of the pack, not any pack id (r9)."""
    for lesson in plan["lessons"]:
        for activity in lesson.get("activities") or []:
            for item in activity.get("error_refs") or []:
                if item in pack.ids and item not in pack.error_ids:
                    _fail(
                        report,
                        codes.ERROR_REF_NOT_ERROR_RECORD,
                        f"activity {activity['id']} cites {item} in error_refs, but {item} is not an "
                        "E- error record of the module pack (r9)",
                        lesson=lesson["n"],
                    )


def _schema_location(plan: dict, path) -> tuple[int | None, str | None]:
    """The lesson n and step id a schema error path points into, when it does."""
    lesson_no: int | None = None
    step_id: str | None = None
    parts = list(path)
    lessons = plan.get("lessons")
    if not (
        len(parts) >= 2
        and parts[0] == "lessons"
        and isinstance(parts[1], int)
        and isinstance(lessons, list)
        and 0 <= parts[1] < len(lessons)
        and isinstance(lessons[parts[1]], dict)
    ):
        return lesson_no, step_id
    lesson = lessons[parts[1]]
    n = lesson.get("n")
    lesson_no = n if isinstance(n, int) else None
    steps = lesson.get("steps")
    if (
        len(parts) >= 4
        and parts[2] == "steps"
        and isinstance(parts[3], int)
        and isinstance(steps, list)
        and 0 <= parts[3] < len(steps)
        and isinstance(steps[parts[3]], dict)
    ):
        candidate = steps[parts[3]].get("id")
        step_id = candidate if isinstance(candidate, str) else None
    return lesson_no, step_id


def _declared_pack_path(root: Path, declared: str) -> Path:
    """Resolve evidence_ref.path against the plan's curriculum/l2-uk-en root.

    The declared reference — not the conventional <slug>.yaml name — identifies
    the pack that gets checked (rule 3). A curriculum/l2-uk-en/ prefix is
    accepted; a path escaping the root fails closed as PACK_NOT_FOUND.
    """
    relative = declared.removeprefix("curriculum/l2-uk-en/")
    resolved = (root / relative).resolve()
    if resolved != root.resolve() and root.resolve() not in resolved.parents:
        raise PlanError(
            codes.PACK_NOT_FOUND,
            f"evidence_ref.path {declared!r} resolves to {resolved}, outside {root}",
        )
    return resolved


def _check_review_of_record(
    report: Report, plan_path: Path, level: str, slug: str, *, review_state_declared_unavailable: bool
) -> None:
    """--strict on a promoted plan (#12114): its committed promotion chain, then its review's dispatch binding.

    Only plan-promote writes the pack's sha256 into a plan, after an APPROVE recorded from a bound
    dispatch, so a plan carrying it must show both. The committed chain (plan-review-status
    reviewed_promoted) is in the repository and is always checked. The binding is plan-promote's
    own check (``review_binding``) on the manifest the promotion receipt names, so a later review
    attempt on another candidate manifest does not unbind the promoted plan (#13865). It reads
    host-local review state; where that is absent the run fails, unless it declares the state
    unavailable, which makes it a printed not_checked line.
    """
    from scripts.build.fresh import plan_manifest as pm
    from scripts.build.fresh.review_binding import (
        ReviewStateUnavailable,
        check_review_binding,
        promoted_manifest_sha256,
    )

    repo_root = evidence_root(plan_path).parents[1]
    try:
        status = pm.plan_review_status(level, slug, repo_root=repo_root)
    except (pm.PlanReviewError, OSError, yaml.YAMLError) as error:
        status = {"state": "unreadable", "reason": str(error)}
    if status["state"] != "reviewed_promoted":
        why = status.get("reason") or "; ".join(
            f"{path} ({reason})" for path, reason in sorted(status["stale"].items())
        )
        _fail(
            report,
            codes.PLAN_REVIEW_NOT_PROMOTED,
            f"the plan carries its pack's sha256, but plan-review-status is {status['state']}: {why}",
        )
    try:
        check_review_binding(repo_root, level, slug, manifest_sha256=promoted_manifest_sha256(repo_root, level, slug))
    except ReviewStateUnavailable as error:
        message = error.message
        if review_state_declared_unavailable:
            message += " (declared by --not-checked-when-unavailable dispatch_records)"
        outcome = Outcome(codes.REVIEW_STATE_UNAVAILABLE, message)
        (report.not_checked if review_state_declared_unavailable else report.failures).append(outcome)
    except pm.PlanReviewError as error:
        _fail(report, codes.REVIEW_UNBOUND, error.message)


def validate_plan(
    level: str,
    slug: str,
    *,
    plan_path: Path | None = None,
    pack_path: Path | None = None,
    words_path: Path | None = None,
    activity_schema_path: Path | None = None,
    placement_table_path: Path | None = None,
    allow_missing_prior: bool = False,
    strict: bool = False,
    write_scope: bool = False,
    provisional_pack: bool = False,
    plan_bytes: bytes | None = None,
    vesum_declared_unavailable: bool = False,
    review_state_declared_unavailable: bool = False,
) -> Report:
    """Validate one module plan: the complete §6 gate of §2/§2a.

    path overrides exist for tests; the lesson-plans/ root rule applies to
    plan_path regardless, and a pack_path override must match the plan's
    evidence_ref.path (rule 3). activity_schema_path overrides the activity allowlist
    schema (tests only; never a fallback level). placement_table_path overrides
    scripts/curriculum/validate/placement_table.yaml (tests only; issue #8889 r5 §B2).
    allow_missing_prior turns exactly the missing-prior-plans failure into a
    printed waiver; strict refuses waiver
    flags (the CLI enforces that) and verifies the grammar registry is append-only
    over git history; write_scope regenerates the scope sidecar instead of checking
    it. provisional_pack (plan review, before the pack hash is promoted into the
    plan) turns exactly the evidence_ref.sha256 comparison into the not_checked
    item pending_promotion and runs the append-only registry check that strict
    adds; nothing else is relaxed. plan_bytes replaces the plan file's bytes (the
    plan still lives at plan_path, and every sibling file is read from there):
    plan-promote validates the bytes it is about to publish in memory.
    vesum_declared_unavailable declares an environment without VESUM (the CI
    runner): a gate whose VESUM lookup is undecided stays a not_checked
    vesum_unavailable line under strict too, instead of failing; every other
    strict failure is unchanged. strict on a promoted plan read from disk (no
    plan_bytes: plan-promote checks the binding itself and then writes the chain)
    also requires its committed promotion chain and its review's dispatch binding
    (#12114); review_state_declared_unavailable declares an environment without
    the host-local review state (CI), where the binding stays a not_checked
    review_state_unavailable line instead of failing. Never raises
    for plan content problems — they come back as failures in the Report. The
    report's ``inputs`` records the hash of every file the run read.
    """
    report = Report(level=level, slug=slug, mode="provisional" if provisional_pack else "final")
    context: dict = {}
    try:
        return _validate_plan_run(
            report,
            context,
            level,
            slug,
            plan_path=plan_path,
            pack_path=pack_path,
            words_path=words_path,
            activity_schema_path=activity_schema_path,
            placement_table_path=placement_table_path,
            allow_missing_prior=allow_missing_prior,
            strict=strict,
            write_scope=write_scope,
            provisional_pack=provisional_pack,
            plan_bytes=plan_bytes,
            vesum_declared_unavailable=vesum_declared_unavailable,
            review_state_declared_unavailable=review_state_declared_unavailable,
        )
    finally:
        # Keep exact inputs consumed by individual gates (C29's lexical reference/config).
        report.inputs.update(_collect_inputs(context))


def _relative_input(path: Path, tree_root: Path) -> str:
    """The repo-relative posix path an input is recorded under.

    Files of the curriculum tree are relative to the tree's repository root; the
    schemas are code, so they are relative to this repository (the two are one
    root outside tests).
    """
    resolved = path.resolve()
    for root in (tree_root.resolve(), REPO_ROOT):
        try:
            return resolved.relative_to(root).as_posix()
        except ValueError:
            continue
    return resolved.as_posix()


def _draft_schema_name(level: str) -> str:
    return draft_schema_filename(level if level in DRAFT_LEVELS else None)


def _input_files(context: dict) -> set[Path]:
    """Inventory of files read by the plan validator, before filtering missing files."""
    plan_path = context["plan_path"]
    tree_root = evidence_root(plan_path).parent.parent
    pack_path, words_path = context.get("pack_path"), context.get("words_path")
    arc_path = plan_path.parent / "_arc.yaml"
    files = {
        plan_path,
        REPO_ROOT / PLAN_SCHEMA_PATH,
        REPO_ROOT / ARC_SCHEMA_PATH,
        context.get("draft_schema_path"),
        context.get("activity_schema_path"),
        context.get("placement_table_path") or REPO_ROOT / PLACEMENT_TABLE_REL,
        context.get("choice_constraints_path"),
        context.get("a1_trial_path"),
        arc_path,
        registry_path_for(plan_path),
        scope_sidecar_path(plan_path, plan_path.stem),
        *context.get("prior_plan_paths", []),
    }
    retirement_path = plan_path.parent / "_retired.yaml"
    if context.get("a1_trial_path") is not None and retirement_path.is_file():
        files.add(retirement_path)
    for path in (pack_path, words_path):
        if path is not None:
            files.update((path, Path(f"{path}.lock")))
    if arc_path.is_file():
        try:
            arc_source = (yaml.safe_load(arc_path.read_text(encoding="utf-8")) or {}).get("source", {})
        except (OSError, yaml.YAMLError, AttributeError):
            arc_source = {}
        if isinstance(arc_source, dict):
            source_rel = arc_source.get("path")
            if isinstance(source_rel, str):
                files.add(tree_root / source_rel)
            details = arc_source.get("section_details")
            if isinstance(details, list):
                for detail in details:
                    if isinstance(detail, dict) and isinstance(detail.get("path"), str):
                        files.add(tree_root / detail["path"])
    return files - {None}


def _collect_inputs(context: dict) -> dict[str, str]:
    """Record the plan bytes read in memory and every other input available on disk."""
    plan_path = context.get("plan_path")
    if plan_path is None:
        return {}
    tree_root = evidence_root(plan_path).parent.parent
    inputs = {
        _relative_input(path, tree_root): sha256_of(path)
        for path in sorted(_input_files(context) - {plan_path})
        if path.is_file()
    }
    if "plan_raw" in context:
        inputs[_relative_input(plan_path, tree_root)] = hashlib.sha256(context["plan_raw"]).hexdigest()
    elif plan_path.is_file():
        inputs[_relative_input(plan_path, tree_root)] = sha256_of(plan_path)
    return inputs


def provisional_input_paths(plan_path: Path, level: str, position: int) -> set[str]:
    """Required inputs of a clean provisional report using the normal level files."""
    curriculum = evidence_root(plan_path)
    level_plans = load_level_plans(plan_path.parent)
    if level_plans.failures:
        raise ValueError(level_plans.failures[0].render())
    trial_lessons = _trial_lessons(curriculum.parent.parent, level, plan_path.stem)
    if trial_lessons:
        missing = read_prior_history(plan_path, level, position, level_plans).missing
    else:
        missing = level_plans.missing_before(position)
    if missing:
        raise ValueError(f"prior plans missing at positions {', '.join(map(str, missing))}")
    files = _input_files({
        "plan_path": plan_path,
        "pack_path": curriculum / "evidence" / level / plan_path.name,
        "words_path": curriculum / "evidence" / level / "_words.yaml",
        "draft_schema_path": REPO_ROOT / "schemas" / _draft_schema_name(level),
        "activity_schema_path": REPO_ROOT / f"schemas/activities-{level}.schema.json",
        "prior_plan_paths": [path for prior, (_, _, path) in level_plans.by_position.items() if prior < position],
        "a1_trial_path": curriculum.parent.parent / SETTINGS_RELATIVE_PATH if trial_lessons else None,
    })
    if level == "a1":
        # C29 records these in addition to the general validator inventory.
        from .a1_choices import CONSTRAINTS_PATH

        files.update((a1_reference.INVENTORY_PATH, a1_reference.CLOSED_CLASS_PATH, Path(config.__file__), CONSTRAINTS_PATH))
    return {_relative_input(path, curriculum.parent.parent) for path in files}


def _trial_lessons(repo_root: Path, level: str, slug: str) -> dict[int, A1TrialLesson]:
    settings = load_a1_trial(repo_root) if level == "a1" else None
    return settings.lessons_for_module(level, slug) if settings is not None else {}


def pending_promotion(plan_sha: str, pack_sha: str) -> Outcome:
    return Outcome(
        codes.PENDING_PROMOTION,
        f"evidence_ref.sha256 is {plan_sha} and the provisional pack's "
        f"sha256 is {pack_sha}; plan-promote sets evidence_ref.sha256 to the pack's after the plan review approves",
    )


def _validate_plan_run(
    report: Report,
    context: dict,
    level: str,
    slug: str,
    *,
    plan_path: Path | None,
    pack_path: Path | None,
    words_path: Path | None,
    activity_schema_path: Path | None,
    placement_table_path: Path | None,
    allow_missing_prior: bool,
    strict: bool,
    write_scope: bool,
    provisional_pack: bool,
    plan_bytes: bytes | None,
    vesum_declared_unavailable: bool,
    review_state_declared_unavailable: bool,
) -> Report:
    _always_not_checked(report)
    try:
        plan_path = resolve_plan_path(level, slug, plan_path)
        context["plan_path"] = plan_path
        if plan_bytes is None:
            read_plan_text(plan_path)  # PLAN_NOT_FOUND when the file is absent
            plan_raw = plan_path.read_bytes()
        else:
            plan_raw = plan_bytes
        context["plan_raw"] = plan_raw
        try:
            plan_text = plan_raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise PlanError(codes.PLAN_YAML_INVALID, f"{plan_path} is not valid UTF-8: {error}") from error
        plan = load_plan(plan_path, text=plan_text)
        check_plan_slug(plan_path, slug, plan)
    except PlanError as error:
        _fail(report, error.code, error.message)
        report.not_checked.append(title_quantities_outcome(None))
        return report

    report.not_checked.append(title_quantities_outcome(plan))
    root = evidence_root(plan_path)
    tree_root = root.parent.parent
    try:
        trial_lessons = _trial_lessons(tree_root, level, slug)
    except A1TrialConfigError as trial_err:
        _fail(report, codes.A1_TRIAL_CONFIG_INVALID, str(trial_err))
        return report
    if trial_lessons:
        context["a1_trial_path"] = tree_root / SETTINGS_RELATIVE_PATH
    words_path = words_path or root / f"evidence/{level}/_words.yaml"
    context["words_path"] = words_path

    _check_stress_marks(report, plan_text)

    schema = json.loads((REPO_ROOT / PLAN_SCHEMA_PATH).read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(plan), key=str)
    if errors:
        for error in errors:
            where = "/".join(str(p) for p in error.absolute_path) or "<root>"
            lesson_no, step_id = _schema_location(plan, error.absolute_path)
            _fail(
                report,
                codes.SCHEMA_VIOLATION,
                f"the plan fails {PLAN_SCHEMA_PATH} at {where}: {error.message}",
                lesson=lesson_no,
                step=step_id,
            )
        return report

    pack = None
    store = None
    try:
        declared_pack = _declared_pack_path(root, plan["evidence_ref"]["path"])
        if pack_path is None:
            pack_path = declared_pack
        elif pack_path.resolve() != declared_pack:
            raise PlanError(
                codes.PACK_PATH_MISMATCH,
                f"pack override {pack_path} does not match evidence_ref.path "
                f"{plan['evidence_ref']['path']!r}, which resolves to {declared_pack}; "
                "the declared path must identify the checked pack (rule 3)",
            )
        context["pack_path"] = pack_path
        pack = load_pack(pack_path)
        store = load_words(words_path)
    except PlanError as error:
        _fail(report, error.code, error.message)

    if pack is not None and store is not None:
        pack_digest = sha256_of(pack_path)
        try:
            if lock_digest(pack_path, codes.PACK_LOCK_MISMATCH) != pack_digest:
                _fail(report, codes.PACK_LOCK_MISMATCH, f"{pack_path} bytes disagree with {pack_path}.lock (rule 3)")
        except PlanError as error:
            _fail(report, error.code, error.message)
        if pack_digest != plan["evidence_ref"]["sha256"] and provisional_pack:
            report.not_checked.append(pending_promotion(plan["evidence_ref"]["sha256"], pack_digest))
        elif pack_digest != plan["evidence_ref"]["sha256"]:
            _fail(
                report,
                codes.PACK_HASH_MISMATCH,
                f"{pack_path} sha256 {pack_digest[:12]}… disagrees with evidence_ref.sha256 "
                f"{plan['evidence_ref']['sha256'][:12]}… (rule 3)",
            )
        try:
            if lock_digest(words_path, codes.WORDS_LOCK_MISMATCH) != sha256_of(words_path):
                _fail(report, codes.WORDS_LOCK_MISMATCH, f"{words_path} bytes disagree with {words_path}.lock (rule 3)")
        except PlanError as error:
            _fail(report, error.code, error.message)
        if strict and plan_bytes is None and pack_digest == plan["evidence_ref"]["sha256"]:
            _check_review_of_record(
                report, plan_path, level, slug, review_state_declared_unavailable=review_state_declared_unavailable
            )

    _check_lesson_shape(report, plan)
    _check_overview_en(report, plan, provisional=provisional_pack, strict=strict)
    _check_inventory_and_order(report, plan, trial_lessons=trial_lessons)
    _check_cyrillic(report, plan)
    context["activity_schema_path"] = activity_schema_path or REPO_ROOT / f"schemas/activities-{level}.schema.json"
    allowlist = _activity_allowlist(report, level, activity_schema_path)
    plan_digest = hashlib.sha256(plan_raw).hexdigest()
    legacy_overlap_digest = (
        plan_digest
        if not provisional_pack and plan_digest == _LEGACY_OVERLAP_PROMOTED_PINS.get((level, slug))
        else None
    )
    _check_activities(
        report, plan, allowlist, legacy_overlap_digest=legacy_overlap_digest, trial_lessons=trial_lessons
    )
    context["placement_table_path"] = placement_table_path
    _check_workbook_presence(report, plan, trial_lessons=trial_lessons)
    _check_activity_placement(report, plan, level, allowlist, placement_table_path)
    draft_schema_name = _draft_schema_name(level)
    context["draft_schema_path"] = REPO_ROOT / "schemas" / draft_schema_name
    step_id_pattern = load_schema(draft_schema_name)["$defs"]["step_id"]["pattern"]
    _check_dialogue_and_needs(report, plan, re.compile(step_id_pattern))
    _check_true_false_placement(report, plan)
    report.activity_report = build_plan_report(plan)
    level_plans = load_level_plans(plan_path.parent)
    history = read_prior_history(plan_path, level, plan["arc_ref"]["position"], level_plans, words_path=words_path)
    trial_history = history if trial_lessons else None
    if level == "a1":
        from .a1_choices import CONSTRAINTS_PATH, check_choice_plans

        context["choice_constraints_path"] = CONSTRAINTS_PATH
        check_choice_plans(
            report, plan, pack, store, provisional=provisional_pack, strict=strict,
            repo_root=root.parents[1], level_plans=level_plans, allow_missing_prior=allow_missing_prior,
            prior_history=trial_history,
        )

    if pack is not None and store is not None:
        pack_ids = pack.ids
        for lesson_n, step_id, item in _pack_ids_in_plan(plan):
            if item not in pack_ids:
                _fail(
                    report,
                    codes.UNKNOWN_PACK_ID,
                    f"evidence id {item} does not exist in the module pack {pack_path.name} (rule 3)",
                    lesson=lesson_n,
                    step=step_id,
                )
        _check_error_ref_records(report, plan, pack)
        word_records = store.records
        for lesson_n, step_id, item in _word_ids_in_plan(plan):
            if item not in word_records:
                _fail(
                    report,
                    codes.UNKNOWN_WORD_ID,
                    f"word id {item} does not exist in the level word store {words_path.name} (rule 3)",
                    lesson=lesson_n,
                    step=step_id,
                )
        _check_word_facts(report, plan, store)

    # Cross-plan rules (Brief B): earlier plans and the arc (rules 4 and 5),
    # the grammar registry, the scope sidecar and the module title.
    context["prior_plan_paths"] = [
        path
        for position, (_slug, _plan, path) in level_plans.by_position.items()
        if position < plan["arc_ref"]["position"]
    ]
    check_rule4(
        report, plan, plan_path, allow_missing_prior=allow_missing_prior,
        level_plans=level_plans, history=history, use_alone_only=trial_history is not None,
    )
    arc = check_arc(report, level, plan, plan_path)
    if store is not None:
        check_mechanical(
            report,
            plan,
            level=level,
            store=store,
            arc=arc,
            level_plans=level_plans,
            words_path=words_path,
            strict=strict,
            vesum_declared_unavailable=vesum_declared_unavailable,
            prior_history=trial_history,
        )
    if store is not None and pack is not None:
        check_review_gates(
            report,
            plan,
            level=level,
            store=store,
            pack=pack,
            arc=arc,
            level_plans=level_plans,
            words_path=words_path,
            strict=strict,
            vesum_declared_unavailable=vesum_declared_unavailable,
            repo_root=evidence_root(plan_path).parents[1],
            trial_lessons=trial_lessons,
            prior_history=trial_history,
        )
    registry_path = registry_path_for(plan_path)
    registry_failures: list[Outcome] = []
    registry = load_registry(registry_path, level, registry_failures)
    report.failures.extend(registry_failures)
    check_plan_against_registry(report, plan, plan_path, registry)
    if (strict or provisional_pack) and registry is not None:
        check_append_only(report, registry_path, registry[0])
    scope_letters = check_scope_sidecar(report, plan, plan_path, write=write_scope)
    check_title(report, plan, scope_letters)
    return report


def validate_level(
    level: str,
    *,
    level_dir: Path | None = None,
    allow_missing_prior: bool = False,
    strict: bool = False,
    write_scope: bool = False,
    vesum_declared_unavailable: bool = False,
    review_state_declared_unavailable: bool = False,
) -> list[Report]:
    """Whole-level mode: every plan of the level, in position order (§6).

    level_dir overrides the level directory (tests only; production runs use
    the conventional curriculum/l2-uk-en/lesson-plans/<level>/).
    vesum_declared_unavailable and review_state_declared_unavailable are
    validate_plan's, for every plan.
    """
    level_dir = level_dir or REPO_ROOT / f"curriculum/l2-uk-en/lesson-plans/{level}"
    plans = load_level_plans(level_dir)
    reports = [
        validate_plan(
            level,
            plan_slug,
            plan_path=path,
            allow_missing_prior=allow_missing_prior,
            strict=strict,
            write_scope=write_scope,
            vesum_declared_unavailable=vesum_declared_unavailable,
            review_state_declared_unavailable=review_state_declared_unavailable,
        )
        for _position, (plan_slug, _plan, path) in sorted(plans.by_position.items())
    ]
    if plans.failures and not reports:
        # No plan could be ordered at all; surface the level-directory failures.
        report = Report(level=level, slug="<level>")
        report.failures.extend(plans.failures)
        reports.append(report)
    return reports


def refresh_reviewed_reports(level: str, level_dir: Path) -> list[Report]:
    """Refresh provisional reports for approved schema-2 plans with receipt-verified live bytes."""
    from scripts.build.fresh import plan_context, plan_manifest

    reports = []
    level_plans = load_level_plans(level_dir)
    if level_plans.failures:
        report = Report(level=level, slug="<level>", failures=level_plans.failures)
        return [report]
    for _position, (slug, _plan, path) in sorted(level_plans.by_position.items()):
        root = evidence_root(path).parent.parent
        review_path = plan_manifest.state_dir(root, level, slug) / plan_manifest.REVIEW_NAME
        if not review_path.exists():
            continue
        try:
            review = plan_manifest.read_review(root, level, slug)
            manifest = plan_manifest.load_manifest_of_record(root, level, slug, review["manifest_sha256"])
            if manifest["manifest_schema"] == 1:
                continue
            if (manifest["level"], manifest["slug"]) != (level, slug):
                raise ValueError("the review manifest belongs to another module")
            live = plan_context.read_tree_file(root, path)
            reviewed_sha = manifest["inputs"]["plan"]["sha256"]
            if hashlib.sha256(live).hexdigest() != reviewed_sha:
                proved, why = plan_manifest._earlier_plan_proof(root, level, slug, reviewed_sha, live)
                if not proved:
                    raise ValueError(f"the live plan is not the reviewed plan or its proven promotion ({why})")
            report = validate_plan(level, slug, plan_path=path, plan_bytes=live, provisional_pack=True)
            write_report(report, path)
        except plan_manifest.PlanReviewError as error:
            if error.code == plan_manifest.REVIEW_NOT_APPROVED:
                continue
            report = Report(level=level, slug=slug, failures=[Outcome(codes.REVIEW_UNBOUND, str(error))])
        except (OSError, ValueError, PlanError) as error:
            report = Report(level=level, slug=slug, failures=[Outcome(codes.REVIEW_UNBOUND, str(error))])
        reports.append(report)
    return reports


def report_bytes(report: Report) -> bytes:
    """The deterministic report file: sorted keys, UTF-8, a trailing newline."""
    return (json.dumps(report.to_json(), ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def report_path_for(plan_path: Path, level: str, slug: str) -> Path:
    """evidence/<level>/_state/<slug>/plan-validate.report.json beside the plan's tree."""
    return evidence_root(resolve_plan_path(level, slug, plan_path)) / "evidence" / level / "_state" / slug / REPORT_NAME


def write_report(report: Report, plan_path: Path | None) -> Path:
    """Write the plan-validate report (mode 0600, atomic). Written for any status:
    the plan-review manifest is what refuses a report that is not a clean pass."""
    path = report_path_for(plan_path, report.level, report.slug)
    evidence_lock.atomic_write(path, report_bytes(report), mode=0o600)
    return path


def _report_exit_code(report: Report) -> int:
    if report.failures:
        return 1
    return 3 if report.waivers else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="plan-validate",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Validate a module plan (plan_schema: 2): the complete plan-validate gate of\n"
            "docs/epics/fresh-build-plan-schema.md §6 — §2 rules 1–7 with the semantics of\n"
            "§2a. One plan is checked against its evidence pack and the level word store,\n"
            "against every plan at an earlier arc position (rule 4), against the level arc\n"
            "(rule 5), against the level grammar registry, and against its own generated\n"
            "scope sidecar and its module title. Do NOT use for v1 plans under plans/\n"
            "(they are rejected).\n"
            "\n"
            "A1 reference vocabulary (C29): core/incidental word-store lemmas must occur\n"
            "in the words-only reference, have a class-specific A1 closed-class attestation,\n"
            "or carry a valid typed a1_reference_exception. Closed-class passes emit a note.\n"
            "A1_REFERENCE_ENFORCEMENT in validator config is advisory until #9541 PR2;\n"
            "failure mode makes missing words and invalid exceptions fail this command.\n"
            "\n"
            "Waivers: --allow-missing-prior turns exactly the missing-earlier-plans failure\n"
            "into the printed, machine-readable waiver 'waived: prior_plans_missing' (with\n"
            "the positions), for pilots written out of order. A waived run is never clean:\n"
            "the summary line and --json say 'waived' and the exit code is 3, and an id that\n"
            "cannot be found in the plans that do exist is not_checked, never a pass.\n"
            "--strict refuses every waiver flag (exit 2) and additionally verifies that the\n"
            "grammar registry is append-only against git merge-base HEAD origin/main — the\n"
            "build preflight and CI run --strict, so a plan that needs a waiver can never be\n"
            "built or merged as buildable.\n"
            "\n"
            "VESUM: gates C12 and C23 look words up in VESUM; when it cannot be read the gate\n"
            "is undecided ('not_checked: vesum_unavailable'), and --strict fails it, since an\n"
            "undecided gate never passes. --not-checked-when-unavailable vesum declares an\n"
            "environment without VESUM (the CI runner has none): the undecided gates stay\n"
            "not_checked under --strict too, each printed with its gate id and reason, and do\n"
            "not fail the run. Every other --strict failure still fails. plan-promote never\n"
            "declares it, so a plan is promoted only with every VESUM lookup decided.\n"
            "\n"
            "Review of record (#12114): --strict on a promoted plan (evidence_ref.sha256 equal to\n"
            "the pack's) requires plan-review-status reviewed_promoted (plan_review_not_promoted)\n"
            "and runs plan-promote's dispatch-binding check: the review is the recorder's\n"
            "projection of a done full-access dispatch with its saved result, saved return and\n"
            "ok Sources receipts (review_unbound). That check reads host-local review state\n"
            "(findings database, dispatch records, Sources ledger); where it is absent the run\n"
            "fails ('review_state_unavailable') unless --not-checked-when-unavailable\n"
            "dispatch_records declares it (CI): then it is a printed not_checked line, and the\n"
            "committed chain is still checked.\n"
            "\n"
            "Plan review: --provisional-pack validates a plan whose evidence_ref.sha256 is not\n"
            "the pack's yet (the pack builder's provisional pack, before plan-promote). Every\n"
            "rule runs against the pack at evidence_ref.path; the single change is that the\n"
            "evidence_ref.sha256 comparison becomes 'not_checked: pending_promotion' recording\n"
            "both hashes instead of failing pack_hash_mismatch. The append-only registry check\n"
            "that --strict adds also runs in this mode, so a provisional pass never skips a\n"
            "check that plan-promote's strict validation needs. --provisional-pack is refused\n"
            "(exit 2) together with --strict, --allow-missing-prior and --all: a provisional\n"
            "pass is never a final one, and a waiver is never a pass. --write-report stores\n"
            "the run (mode: provisional|final and an inputs map of every file it read) as the\n"
            "plan-review manifest's plan-validate input. A schema-2 review keeps the exact outcomes\n"
            "it was shown. After updating shared inputs, --refresh-reviewed --write-report runs\n"
            "provisional validation again for the level's approved schema-2 plans.\n"
            "\n"
            "The title check: a run of two or more enumerated single letters in the module's\n"
            "title or subtitle must equal the scope letter list. 'A run of enumerated single\n"
            "letters' is a maximal sequence of two or more tokens, each exactly one UPPERCASE\n"
            "Cyrillic letter, separated only by commas, semicolons or whitespace. One letter\n"
            "alone is not a run, and a lowercase one-letter Ukrainian word (я, і, у, в, а, о)\n"
            "inside a sentence is never an enumeration. ASCII digits are never parsed; they\n"
            "are quoted in not_checked: title_quantities_not_parsed."
        ),
        epilog=(
            "Inputs:\n"
            "  curriculum/l2-uk-en/lesson-plans/<level>/<slug>.yaml     the plan (schema v2)\n"
            "  curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml       the generated level arc\n"
            "  curriculum/l2-uk-en/lesson-plans/<level>/_grammar.yaml   the grammar registry\n"
            "  curriculum/l2-uk-en/lesson-plans/<level>/_scope/<slug>.yaml  the scope sidecar\n"
            "  curriculum/l2-uk-en/evidence/<level>/<slug>.yaml(.lock)  the module pack\n"
            "  curriculum/l2-uk-en/evidence/<level>/_words.yaml(.lock)  the word store\n"
            "  schemas/module-plan-v2.schema.json, schemas/activities-<level>.schema.json\n"
            "Outputs: stdout; read-only unless --write-scope or --write-report is given. The\n"
            "scope sidecar is deterministic (fixed key order, UTF-8, trailing newline);\n"
            "--write-scope creates it with mode 0600 and a created _scope directory with mode\n"
            "0700 — no group-write or world bits. --write-report writes\n"
            "curriculum/l2-uk-en/evidence/<level>/_state/<slug>/plan-validate.report.json\n"
            "(the --json report: sorted keys, UTF-8, trailing newline, mode 0600, for any\n"
            "status).\n"
            "Exit codes: 0 = clean pass; 1 = failures; 2 = usage error, including --strict\n"
            "given together with a waiver flag; 3 = waived (no failures, but a waiver was\n"
            "used — never a clean pass). not_checked items never fail the run.\n"
            "Examples:\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 sounds-letters-and-hello\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 sounds-letters-and-hello --json\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 --all --strict\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 --all --strict --not-checked-when-unavailable vesum \\\n"
            "      --not-checked-when-unavailable dispatch_records   (CI)\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 mod-two --allow-missing-prior\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 mod-two --write-scope\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 mod-two --provisional-pack --write-report\n"
            "  .venv/bin/python -m scripts.curriculum.validate a1 --refresh-reviewed --write-report\n"
            "Related: docs/epics/fresh-build-plan-schema.md §2/§2a/§6; issues #8412, #8397.\n"
            "Outcome codes:\n" + codes.help_text()
        ),
    )
    parser.add_argument("level", help="level directory under lesson-plans/, e.g. a1")
    parser.add_argument("slug", nargs="?", default=None, help="module slug; the plan file is <slug>.yaml")
    parser.add_argument(
        "--refresh-reviewed",
        action="store_true",
        help="with --write-report, rerun provisional validation for approved schema-2 plans in level order",
    )
    parser.add_argument("--all", action="store_true", help="validate every plan of the level in position order")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="refuse every waiver flag and verify the grammar registry is append-only against "
        "git merge-base HEAD origin/main (the build preflight and CI mode)",
    )
    parser.add_argument(
        "--not-checked-when-unavailable",
        action="append",
        choices=["vesum", "dispatch_records"],
        default=[],
        metavar="SOURCE",
        help="declare an environment without SOURCE ('vesum' or 'dispatch_records'): a check left undecided "
        "because the source cannot be read stays a printed not_checked line under --strict instead of failing (CI)",
    )
    parser.add_argument(
        "--allow-missing-prior",
        action="store_true",
        help="waiver: turn the missing-earlier-plans failure into the printed waiver "
        "'waived: prior_plans_missing'; a waived run exits 3, never clean",
    )
    parser.add_argument(
        "--write-scope",
        action="store_true",
        help="write the generated scope sidecar _scope/<slug>.yaml instead of checking it byte for byte",
    )
    parser.add_argument(
        "--provisional-pack",
        action="store_true",
        help="plan-review mode: evidence_ref.sha256 not matching the pack becomes not_checked "
        "'pending_promotion' (both hashes recorded) instead of failing pack_hash_mismatch; the "
        "registry append-only check still runs; A1 submissions require overview_en and item_kinds "
        "with representable record sources; refused with --strict, --allow-missing-prior and --all",
    )
    parser.add_argument(
        "--write-report",
        action="store_true",
        help="write the report (mode, inputs map of every file read) to "
        "evidence/<level>/_state/<slug>/plan-validate.report.json for the plan-review manifest",
    )
    parser.add_argument(
        "--plan",
        type=Path,
        default=None,
        help="plan path override (tests); the lesson-plans/<level>/ root rule still applies",
    )
    parser.add_argument(
        "--pack",
        type=Path,
        default=None,
        help="pack path override (tests); must match the plan's evidence_ref.path",
    )
    parser.add_argument("--words", type=Path, default=None, help="word store path override (tests)")
    parser.add_argument(
        "--placement-table",
        type=Path,
        default=None,
        help="placement_table.yaml path override (tests); default "
        "scripts/curriculum/validate/placement_table.yaml (issue #8889 r5 §B2)",
    )
    parser.add_argument(
        "--level-dir",
        type=Path,
        default=None,
        help="level directory for --all or --refresh-reviewed (tests); default curriculum/l2-uk-en/lesson-plans/<level>/",
    )
    parser.add_argument("--json", action="store_true", help="print the machine-readable report instead of text")
    args = parser.parse_args(argv)

    if args.strict and args.allow_missing_prior:
        parser.error(
            "--strict refuses every waiver flag (--allow-missing-prior): a plan that needs a "
            "waiver cannot be built or merged as buildable (§2a)"
        )
    if args.provisional_pack and args.strict:
        parser.error(
            "--provisional-pack cannot be combined with --strict: a provisional pass is never the "
            "final one (plan-promote runs the strict validation)"
        )
    if args.provisional_pack and args.allow_missing_prior:
        parser.error("--provisional-pack refuses --allow-missing-prior: a waived run is never a pass")
    if (args.provisional_pack or args.write_report) and args.all:
        parser.error("--provisional-pack and --write-report apply to one module; name a slug, not --all")
    if args.all and args.slug:
        parser.error("--all validates every plan of the level; do not name a slug")
    if args.refresh_reviewed and (
        not args.write_report or any((
            args.slug, args.all, args.strict, args.allow_missing_prior, args.provisional_pack,
            args.write_scope, args.plan, args.pack, args.words, args.placement_table, args.not_checked_when_unavailable,
        ))
    ):
        parser.error("--refresh-reviewed requires --write-report and accepts only a level, --level-dir and --json")
    if not (args.all or args.refresh_reviewed or args.slug):
        parser.error("a slug is required unless --all or --refresh-reviewed is given")

    vesum_declared_unavailable = "vesum" in args.not_checked_when_unavailable
    review_state_declared_unavailable = "dispatch_records" in args.not_checked_when_unavailable
    if args.all or args.refresh_reviewed:
        level_dir = args.level_dir or REPO_ROOT / f"curriculum/l2-uk-en/lesson-plans/{args.level}"
        try:
            exclusions = [path.stem for path in retired_plan_paths(level_dir)]
        except PlanError as error:
            print(str(error), file=sys.stderr)
            return 1
        if args.refresh_reviewed:
            reports = refresh_reviewed_reports(args.level, level_dir)
        else:
            reports = validate_level(
                args.level,
                level_dir=args.level_dir,
                allow_missing_prior=args.allow_missing_prior,
                strict=args.strict,
                write_scope=args.write_scope,
                vesum_declared_unavailable=vesum_declared_unavailable,
                review_state_declared_unavailable=review_state_declared_unavailable,
            )
        if args.json:
            payload = {
                "level": args.level,
                "status": "pass",
                "plans": [report.to_json() for report in reports],
                "retired_exclusions": exclusions,
            }
            if any(report.failures for report in reports):
                payload["status"] = "fail"
            elif any(report.waivers for report in reports):
                payload["status"] = "waived"
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            if exclusions:
                print(f"level {args.level}: retired exclusions: {', '.join(exclusions)}")
            if not reports and args.refresh_reviewed:
                print(f"level {args.level}: zero approved schema-2 plans to refresh")
            elif not reports:
                print(f"level {args.level}: zero active plans under lesson-plans/{args.level}/; no plan-state proof")
            for report in reports:
                summary = report.status
                if report.failures:
                    summary += f" ({len(report.failures)} failures)"
                print(f"{report.level}/{report.slug}: {summary}")
                if report.status == "pass":  # a passing plan's report is not printed; its undecided checks are
                    for outcome in report.not_checked:
                        if outcome.code in (
                            codes.VESUM_UNAVAILABLE,
                            codes.REVIEW_STATE_UNAVAILABLE,
                            codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION,
                        ):
                            print(f"{report.level}/{report.slug}: NOT_CHECKED {outcome.render()}")
            for report in reports:
                if report.status != "pass":
                    print()
                    print(report.render_text())
        if any(report.failures for report in reports):
            return 1
        if any(report.waivers for report in reports):
            return 3
        return 0

    report = validate_plan(
        args.level,
        args.slug,
        plan_path=args.plan,
        pack_path=args.pack,
        words_path=args.words,
        placement_table_path=args.placement_table,
        allow_missing_prior=args.allow_missing_prior,
        strict=args.strict,
        write_scope=args.write_scope,
        provisional_pack=args.provisional_pack,
        vesum_declared_unavailable=vesum_declared_unavailable,
        review_state_declared_unavailable=review_state_declared_unavailable,
    )
    if args.write_report:
        try:
            written = write_report(report, args.plan)
        except PlanError as error:
            print(error, file=sys.stderr)
            return 1
        print(f"report written: {written}", file=sys.stderr)
    if args.json:
        print(json.dumps(report.to_json(), ensure_ascii=False, indent=2))
    else:
        print(report.render_text())
    return _report_exit_code(report)


if __name__ == "__main__":
    sys.exit(main())
