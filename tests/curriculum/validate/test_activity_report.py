"""Tests for the activity report (issue #8889 r5 §A2–A3; header §4).

Fixtures are small hand-built plan/draft dicts — plan_report only
needs the fields it reads (n, kind, activities: [{id, type, placement}]), so
fixtures here are deliberately minimal, not full schema-valid module plans
(those live in tests/curriculum/test_plan_validate.py).
"""

from __future__ import annotations

from scripts.curriculum.validate.activity_report import (
    NOT_AVAILABLE,
    draft_report,
    v1_totals,
)


def _lesson(n: int, kind: str, activities: list[dict]) -> dict:
    return {"n": n, "kind": kind, "activities": activities}


def _activity(id_: str, activity_type: str, placement: str) -> dict:
    return {"id": id_, "type": activity_type, "placement": placement}


def _plan_with_one_lesson(activities: list[dict]) -> dict:
    return {"slug": "mod-one", "lessons": [_lesson(1, "teach", activities)]}


def test_draft_report_group_sort_counts_entries_new_and_legacy_shape() -> None:
    plan = _plan_with_one_lesson([_activity("a1", "group-sort", "workbook")])
    drafts = [
        {
            "lesson": {"n": 1},
            "activities": [
                {
                    "id": "a1",
                    "groups": [
                        {"label": "masc", "entries": [{"text": "кіт", "why": "m"}]},
                        {"label": "fem", "items": ["книга"]},
                    ],
                }
            ],
        }
    ]
    report = draft_report(plan, drafts)
    assert report["lessons"][0]["response_opportunities"] == {"total": 2, "by_type": {"group-sort": 2}}
    assert report["lessons"][0]["explanation_coverage"] == {"explained": 1, "total": 2}


def test_draft_report_complete_option_why_counts_as_explained() -> None:
    # Regression for finding 5: a per-option option_why array with one entry
    # per option is a valid explanation, not only the single "explanation" or
    # "why" string.
    plan = _plan_with_one_lesson([_activity("a1", "quiz", "workbook")])
    drafts = [
        {
            "lesson": {"n": 1},
            "activities": [
                {
                    "id": "a1",
                    "items": [
                        {
                            "prompt": "?",
                            "options": ["x", "y", "z"],
                            "option_why": ["x is right", "y is wrong", "z is wrong"],
                        },
                        {
                            "prompt": "?",
                            "options": ["a", "b"],
                            "option_why": ["a is right", ""],  # partial: one entry is empty
                        },
                        {
                            "prompt": "?",
                            "options": ["p", "q"],
                            "option_why": ["p is right"],  # partial: shorter than options
                        },
                    ],
                }
            ],
        }
    ]
    report = draft_report(plan, drafts)
    assert report["lessons"][0]["explanation_coverage"] == {"explained": 1, "total": 3}


def test_draft_report_true_false_option_why_counts_as_explained() -> None:
    # Regression for finding 2 (r2): true-false carries neither "options" nor
    # "words", so it fell through _option_list to None and every option_why
    # was treated as incomplete. Its two implicit options are the statement
    # being true or false, so a complete option_why is the two-entry
    # [why_if_true, why_if_false] (header §3).
    plan = _plan_with_one_lesson([_activity("a1", "true-false", "workbook")])
    drafts = [
        {
            "lesson": {"n": 1},
            "activities": [
                {
                    "id": "a1",
                    "items": [
                        {
                            "statement": "Кияни їдять борщ.",
                            "correct": True,
                            "option_why": ["true reason", "false reason"],
                        },
                        {"statement": "Собаки літають.", "correct": False, "option_why": ["only one entry"]},
                        {"statement": "Кава гаряча.", "correct": True, "option_why": []},
                    ],
                }
            ],
        }
    ]
    report = draft_report(plan, drafts)
    assert report["lessons"][0]["explanation_coverage"] == {"explained": 1, "total": 3}


def test_draft_report_activity_missing_the_expected_key_is_not_available() -> None:
    # An uncomputable activity must not silently drop to 0 (issue #8889 r5 §A2
    # r1 finding 1): the lesson and module totals that depend on it become
    # not_available_at_this_stage instead.
    plan = _plan_with_one_lesson([_activity("a1", "quiz", "inline")])
    drafts = [{"lesson": {"n": 1}, "activities": [{"id": "a1"}]}]  # no "items"
    report = draft_report(plan, drafts)
    assert report["lessons"][0]["response_opportunities"] == NOT_AVAILABLE
    assert report["lessons"][0]["explanation_coverage"] == NOT_AVAILABLE
    assert report["module"]["response_opportunities_total"] == NOT_AVAILABLE
    assert report["module"]["workbook_response_opportunities_total"] == NOT_AVAILABLE
    assert report["module"]["inline_response_opportunities_total"] == NOT_AVAILABLE
    assert report["module"]["explanation_coverage"] == NOT_AVAILABLE


def test_draft_report_module_total_is_not_available_when_any_lesson_draft_is_missing() -> None:
    # Regression for finding 1: a missing lesson draft must not let the module
    # total silently equal the sum of the *other* lessons.
    plan = {
        "slug": "mod-one",
        "lessons": [
            _lesson(1, "teach", [_activity("a1", "quiz", "workbook")]),
            _lesson(2, "teach", [_activity("a2", "quiz", "workbook")]),
        ],
    }
    drafts = [
        {
            "lesson": {"n": 1},
            "activities": [{"id": "a1", "items": [{"prompt": "?", "options": ["x"], "explanation": "why"}]}],
        }
    ]  # lesson 2 has no draft yet
    report = draft_report(plan, drafts)
    assert report["lessons"][0]["response_opportunities"] == {"total": 1, "by_type": {"quiz": 1}}
    assert report["lessons"][1]["response_opportunities"] == NOT_AVAILABLE
    assert report["module"]["response_opportunities_total"] == NOT_AVAILABLE
    assert report["module"]["workbook_response_opportunities_total"] == NOT_AVAILABLE
    assert report["module"]["explanation_coverage"] == NOT_AVAILABLE


def test_draft_report_exposes_planned_workbook_and_rendered_placeholder_fields() -> None:
    """Defect class: draft_report drops planned_workbook or rendered_and_playable §4 fields."""
    plan = _plan_with_one_lesson([_activity("a1", "quiz", "workbook")])
    drafts = [
        {
            "lesson": {"n": 1},
            "activities": [{"id": "a1", "items": [{"prompt": "?", "options": ["x"], "explanation": "why"}]}],
        }
    ]
    draft = draft_report(plan, drafts)

    assert draft["module"]["planned_workbook_total"] == 1
    assert draft["module"]["rendered_and_playable_total"] == NOT_AVAILABLE
    assert draft["lessons"][0]["planned_workbook"] == 1
    assert draft["lessons"][0]["rendered_and_playable"] == NOT_AVAILABLE


def test_v1_totals_counts_activities_and_items_by_placement_and_type() -> None:
    """#9166: the plan-review manifest's v1 totals — activities and response opportunities by placement
    and type, with an activity whose payload lacks its unit field counted as uncounted, never guessed."""
    v1 = {
        "inline": [
            {"type": "quiz", "items": [{}, {}, {}]},
            {"type": "watch-and-repeat", "items": [{}]},
            {"type": "match-up", "pairs": [{}, {}]},
        ],
        "workbook": [
            {"type": "quiz", "items": [{}, {}]},
            {"type": "order", "items": [{}, {}, {}]},
            {"type": "fill-in"},
        ],
    }
    totals = v1_totals(v1)
    assert totals["inline"] == {
        "activities": {"total": 3, "by_type": {"match-up": 1, "quiz": 1, "watch-and-repeat": 1}},
        "response_opportunities": {"total": 5, "by_type": {"match-up": 2, "quiz": 3, "watch-and-repeat": 0}},
        "uncounted_activities": {"total": 0, "by_type": {}},
    }
    assert totals["workbook"] == {
        "activities": {"total": 3, "by_type": {"fill-in": 1, "order": 1, "quiz": 1}},
        "response_opportunities": {"total": 3, "by_type": {"order": 1, "quiz": 2}},
        "uncounted_activities": {"total": 1, "by_type": {"fill-in": 1}},
    }
    assert totals["all"]["activities"] == {
        "total": 6,
        "by_type": {"fill-in": 1, "match-up": 1, "order": 1, "quiz": 2, "watch-and-repeat": 1},
    }
    assert totals["all"]["response_opportunities"]["total"] == 8
    assert totals["all"]["uncounted_activities"] == {"total": 1, "by_type": {"fill-in": 1}}
