"""Tests for the module plan validator's single-plan rules (issue #8412, Brief A).

Fixtures are built in test code and written into a tmp curriculum tree
(curriculum/l2-uk-en/lesson-plans/<level>/ + evidence/<level>/). No fixture
contains Ukrainian word forms beyond single letters copied from
docs/epics/fresh-build-plan-schema.md §2 (А, О): lemma values are ASCII
placeholders the fixture word store defines, and no fixture carries a stress
mark except the two fixtures that must fail for one. The one Cyrillic token
("мама") is copied from the schema document's §2 example; it fails rule 7 in a
disallowed field and passes as an inventory lemma that matches the word store.

Brief B made the validator the complete §6 gate, so the fixture world also
carries what the cross-plan rules read: a prior position-1 plan (mod-zero,
which introduces W-003 — the word the base fixture recycles), a generated
fixture arc (_arc.yaml + its source document) whose position 2 matches the
fixture plan, a grammar registry derived from the plan's introductions, and
the generated scope sidecar. These are derived from the (mutated) plan so the
Brief A cases stay neutral to the cross-plan rules; fixtures that exercise the
cross-plan rules themselves live in test_plan_validate_cross.py.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

import pytest
import yaml

from scripts.curriculum.validate import codes, quote_bytes
from scripts.curriculum.validate.scope import compute_scope, write_scope_sidecar
from scripts.curriculum.validate.validate import Report, validate_plan
from scripts.curriculum.validate.validate import main as validate_main

pytestmark = pytest.mark.reads_content

REPO_ROOT = Path(__file__).resolve().parents[2]
LEVEL = "a1"
SLUG = "mod-one"

NOT_CHECKED = {
    codes.MINUTES_CONSTANTS_UNDEFINED,
    codes.ARC_HAS_NO_STRUCTURED_GRAMMAR_OR_VOCABULARY,
    codes.TITLE_QUANTITIES_NOT_PARSED,
}

LETTER_A = "А"  # copied from docs/epics/fresh-build-plan-schema.md §2
LETTER_O = "О"  # copied from docs/epics/fresh-build-plan-schema.md §2
LEMMA_MAMA = "мама"  # copied from docs/epics/fresh-build-plan-schema.md §2

PRIOR_SLUG = "mod-zero"
ARC_DOC_REL = "docs/epics/fresh-build-a1-arc.md"


def base_plan() -> dict:
    """The valid literacy fixture, also carrying all six revision-9 fields."""
    return {
        "plan_schema": 2,
        "module": SLUG,
        "level": LEVEL,
        "sequence": 1,
        "slug": SLUG,
        "version": "1",
        "title": "Module one title",
        "arc_ref": {"level": LEVEL, "position": 2},
        "evidence_ref": {"path": f"curriculum/l2-uk-en/evidence/{LEVEL}/{SLUG}.yaml", "sha256": "0" * 64},
        "lessons": [
            {
                "n": 1,
                "slug": "lesson-one",
                "title": "Lesson one",
                "kind": "teach",
                "job": "Learner can do thing one.",
                "rationale": "Why here, why in this order.",
                "word_target": 10,
                "inventory": {
                    "phonetics": {"letters": [LETTER_A, LETTER_O], "sounds": []},
                    "grammar": [{"id": "G-a1-001", "point": "First grammar point.", "evidence": ["T-001"]}],
                    "vocabulary": {
                        "core": [{"lemma": "lemma-one", "evidence": "W-001", "forms": ["tag-a", "tag-b"]}],
                        "incidental": [{"lemma": "lemma-two", "evidence": "W-002"}],
                        "recycled": ["W-003"],
                    },
                },
                "steps": [
                    {
                        "id": "s1",
                        "kind": "teach",
                        "teach": "The first letter.",
                        "introduces": {"letters": [LETTER_A], "grammar": [], "vocabulary": []},
                        "uses": {"grammar": [], "vocabulary": []},
                        "evidence": ["T-001", "EX-001"],
                        "practice": ["a1"],
                        "needs": ["example", "paradigm"],
                        "paradigm": {"id": "P-01", "word": "W-001", "forms": ["tag-a"]},
                    },
                    {
                        "id": "s2",
                        "kind": "teach",
                        "teach": "The second letter and the first point.",
                        "introduces": {"letters": [LETTER_O], "grammar": ["G-a1-001"], "vocabulary": ["W-001"]},
                        "uses": {"grammar": [], "vocabulary": ["W-003"]},
                        "evidence": ["T-002"],
                        "practice": ["a2"],
                    },
                    {
                        "id": "s3",
                        "kind": "practice",
                        "teach": "Dialogue practice.",
                        "introduces": {"letters": [], "grammar": [], "vocabulary": []},
                        "uses": {"grammar": ["G-a1-001"], "vocabulary": ["W-001"]},
                        "evidence": ["T-003"],
                        "practice": ["a3"],
                    },
                ],
                "consolidation": [],
                "activities": [
                    {
                        "id": "a1",
                        "type": "quiz",
                        "placement": "inline",
                        "focus": f"Checks the letters. {LETTER_A} {LETTER_O}",
                    },
                    {
                        "id": "a2",
                        "type": "error-correction",
                        "placement": "workbook",
                        "focus": f"Fix the errors with {LETTER_A} and {LETTER_O}.",
                        "error_refs": ["E-001"],
                    },
                    {"id": "a3", "type": "quiz", "placement": "inline", "focus": "Checks the pairs.", "model": "X-001"},
                ],
                "videos": [{"evidence": "V-001", "use": "After step two."}],
                "dialogue": {
                    "step": "s3",
                    "situation": "At a table; the incidental W-002 comes up in passing (#9487 C16).",
                    "setting": "A room with a table.",
                    "speakers": [
                        {"name": "Name One", "role": "host", "gender": "f", "evidence": "W-004"},
                        {"name": "Name Two", "role": "guest", "gender": "m", "evidence": "W-005"},
                    ],
                    "places": [{"name": "Place One", "evidence": "W-006"}],
                    "register": "informal",
                    "target_grammar": "Shows the first point.",
                    "evidence": ["T-003", "EX-001"],
                },
                "practice": {"vocabulary": "core", "stress": ["W-001"], "patterns": ["a1"]},
            },
            {
                "n": 2,
                "slug": "lesson-two",
                "title": "Lesson two",
                "kind": "recap",
                "job": "Review the module.",
                "rationale": "Closes the module.",
                "word_target": 5,
                "inventory": {"grammar": [], "vocabulary": {"core": [], "incidental": [], "recycled": ["W-001"]}},
                "steps": [
                    {
                        "id": "s1",
                        "kind": "practice",
                        "task": {'id': 'recap-closure', 'action': 'read_and_use', 'context_en': 'A familiar situation.', 'instruction_en': 'Use the taught model for the situation.', 'response_mode': 'spoken_or_written', 'success_criteria_en': ['Use an appropriate taught expression.'], 'learner_reads': []},
                        "uses": {"grammar": ["G-a1-001"], "vocabulary": ["W-001"]},
                        "evidence": ["T-001"],
                        "practice": ["a1"],
                    }
                ],
                "activities": [
                    {
                        "id": "a1",
                        "type": "quiz",
                        "placement": "inline",
                        "focus": "Apply a taught model to the context.",
                    },
                    {"id": "a2", "type": "quiz", "placement": "workbook", "focus": "Review workbook quiz."},
                ],
                # The recap's first-person story (A1 arc D4; #9487 C7): a dialogue block with one narrator.
                "dialogue": {
                    "step": "s1",
                    "situation": "The narrator retells the module.",
                    "setting": "One short story.",
                    "speakers": [{"name": "Name One", "role": "narrator", "gender": "f", "evidence": "W-004"}],
                    "register": "informal",
                    "target_grammar": "Retells the first point.",
                    "evidence": ["T-001"],
                },
            },
        ],
    }


def base_pack() -> dict:
    return {
        "evidence_schema": 1,
        "module": f"{LEVEL}/{SLUG}",
        "texts": [{"id": "T-001"}, {"id": "T-002"}, {"id": "T-003"}],
        "exercises": [{"id": "X-001"}],
        "examples": [{"id": "EX-001"}],
        "errors": [{"id": "E-001"}],
        # The lesson's letter recording models the letters it introduces (#9487 C27).
        "videos": [{"id": "V-001", "models": {"letters": [LETTER_A, LETTER_O], "words": [], "segment": None}}],
        "standard": [{"id": "S-001"}],
    }


def base_words() -> dict:
    def record(number: int, lemma: str, tags: list[str]) -> dict:
        return {
            "id": f"W-{number:03d}",
            "lemma": lemma,
            "cefr": {"level": "A1"},
            "forms": [{"tags": tag} for tag in tags],
        }

    return {
        "words": [
            record(1, "lemma-one", ["tag-a", "tag-b", "tag-c"]),
            record(2, "lemma-two", ["tag-a"]),
            record(3, "lemma-three", ["tag-a"]),
            record(4, "name-one", ["tag-a"]),
            record(5, "name-two", ["tag-a"]),
            record(6, "place-one", ["tag-a"]),
            record(7, "lemma-seven", ["tag-a", "tag-b"]),
            record(8, "lemma-eight", ["tag-a"]),
            record(9, "lemma-nine", ["tag-a"]),
        ]
    }


def prior_plan() -> dict:
    """The position-1 plan: introduces W-003, which the base fixture recycles.

    It is never validated, only mined for its position and introductions
    (rule 4), so it needs no pack of its own.
    """
    return {
        "plan_schema": 2,
        "slug": PRIOR_SLUG,
        "arc_ref": {"level": LEVEL, "position": 1},
        "lessons": [
            {
                "n": 1,
                "slug": "prior-lesson",
                "kind": "teach",
                "inventory": {"vocabulary": {"core": [], "incidental": [], "recycled": []}},
                "steps": [
                    {
                        "id": "s1",
                        "kind": "teach",
                        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-003"]},
                    }
                ],
            }
        ],
    }


def fixture_arc_document(slug: str) -> str:
    """An arc source shaped like docs/epics/fresh-build-a1-arc.md: prose sections around the section 3 table."""
    return (
        f"# fixture arc document for {slug}\n\n"
        "## 2. Decisions\n\nD1 - fixture decision text.\n\n"
        "## 3. Grammar at A1: system or chunk\n\n"
        "| Item | Status at A1 | Where (position) | Standard |\n"
        "| --- | --- | --- | --- |\n"
        "| Fixture item one | system | 1-2 | fixture standard one |\n"
        "| Fixture item two | chunk only | 2 | fixture standard two |\n\n"
        "## 5. The positions\n\nPosition 1: fixture-only prose that is not the table.\n"
    )


def fixture_arc(plan: dict) -> dict:
    """A generated-looking arc whose position 2 matches the (mutated) fixture plan.

    Derived from the plan so Brief A fixtures stay neutral to rule 5; fixtures
    that exercise rule 5 itself live in test_plan_validate_cross.py.
    """
    scope = compute_scope(plan, LEVEL, plan["slug"])

    def record(position: int, slug: str, letters: list[str]) -> dict:
        entry = {
            "position": position,
            "slug": slug,
            "est_lessons": 2,
            "job": f"Job of {slug}.",
            "inventory_text": None,
            "phase": "A1.1",
            "skills_text": "W",
            "skills": ["W"],
            "standard_line_refs": [],
        }
        if letters:
            entry["letters"] = letters
        return entry

    return {
        "arc_schema": 1,
        "level": LEVEL,
        "source": {"path": ARC_DOC_REL, "sha256": "0" * 64},  # rebound by write_world
        "est_lessons_total": 4,
        "positions": [
            record(1, PRIOR_SLUG, []),
            record(2, plan["slug"], scope["letters"]["list"]),
        ],
    }


def derived_registry(plan: dict) -> list[dict]:
    """Registry records matching the plan's own grammar introductions (§2a)."""
    records = []
    for lesson in plan["lessons"]:
        if lesson["kind"] != "teach":
            continue
        for entry in lesson["inventory"].get("grammar") or []:
            records.append(
                {
                    "id": entry["id"],
                    "point": entry["point"],
                    "introduced_at": {"position": plan["arc_ref"]["position"], "lesson": lesson["slug"]},
                }
            )
    return records


@dataclass(frozen=True)
class World:
    plan_path: Path
    pack_path: Path
    words_path: Path


def _dump(data: object) -> bytes:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False).encode("utf-8")


def write_world(root: Path, plan: dict, pack: dict, words: dict, slug: str = SLUG) -> World:
    from tests.build.test_fresh_assemble import seed_publication_registry

    seed_publication_registry(root)  # C7 reads the plan tree's publication policy (#13494 item e)
    base = root / "curriculum/l2-uk-en"
    plan_dir = base / "lesson-plans" / LEVEL
    evidence_dir = base / "evidence" / LEVEL
    plan_dir.mkdir(parents=True)
    evidence_dir.mkdir(parents=True)

    pack_bytes = _dump(pack)
    pack_path = evidence_dir / f"{slug}.yaml"
    pack_path.write_bytes(pack_bytes)
    pack_digest = hashlib.sha256(pack_bytes).hexdigest()
    Path(f"{pack_path}.lock").write_text(f"{pack_digest}\n", encoding="ascii")

    words_bytes = _dump(words)
    words_path = evidence_dir / "_words.yaml"
    words_path.write_bytes(words_bytes)
    Path(f"{words_path}.lock").write_text(f"{hashlib.sha256(words_bytes).hexdigest()}\n", encoding="ascii")

    plan = copy.deepcopy(plan)
    plan["evidence_ref"]["sha256"] = pack_digest
    plan_path = plan_dir / f"{slug}.yaml"
    plan_path.write_bytes(_dump(plan))

    # The cross-plan fixture files (Brief B): the prior plan, the arc, the
    # grammar registry and the scope sidecar — all derived above.
    (plan_dir / f"{PRIOR_SLUG}.yaml").write_bytes(_dump(prior_plan()))
    doc_path = root / ARC_DOC_REL
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_bytes(fixture_arc_document(slug).encode())
    arc = fixture_arc(plan)
    arc["source"]["sha256"] = hashlib.sha256(doc_path.read_bytes()).hexdigest()
    (plan_dir / "_arc.yaml").write_bytes(_dump(arc))
    registry = derived_registry(plan)
    if registry:
        (plan_dir / "_grammar.yaml").write_bytes(_dump(registry))
    write_scope_sidecar(plan_path, slug, compute_scope(plan, LEVEL, slug))
    return World(plan_path=plan_path, pack_path=pack_path, words_path=words_path)


def build_legacy_base() -> tuple[dict, dict, dict]:
    return base_plan(), base_pack(), base_words()


def _declare_language_choice(words: dict, activities: list[dict]) -> None:
    words["words"][0]["forms"][0] = {"tags": "tag-a", "form": LETTER_A.lower(), "learner": True}
    words["words"][2]["forms"] = [{"tags": "tag-a", "form": LETTER_A.lower(), "learner": True}]
    for activity in activities:
        activity["item_kinds"] = [
            {
                "kind": "feature",
                "options_from": "syllable-counts",
                "target_record": "W-003",
                "form_tags": "tag-a",
            }
        ]


def build_base() -> tuple[dict, dict, dict]:
    """The shared fresh plan fixture, ready for provisional validation."""
    plan, pack, words = build_legacy_base()
    if plan["level"] != "a1":
        return plan, pack, words
    plan["overview_en"] = (
        "This module introduces the first fixture letters and core vocabulary "
        "so learners can read simple words before moving on."
    )
    first, recap = plan["lessons"]
    first_quiz, error_correction, dialogue_quiz = first["activities"]
    _declare_language_choice(words, [first_quiz])
    error_correction["item_kinds"] = []
    for activity in [dialogue_quiz, *recap["activities"]]:
        activity["item_kinds"] = [
            {"kind": "comprehension", "options_from": "text", "host": {"kind": "dialogue"}}
        ]
    return plan, pack, words


def build_non_literacy() -> tuple[dict, dict, dict]:
    plan, pack, words = build_legacy_base()
    del plan["lessons"][0]["inventory"]["phonetics"]
    for step in plan["lessons"][0]["steps"]:
        step["introduces"]["letters"] = []
    return plan, pack, words


def build_cyrillic_lemma() -> tuple[dict, dict, dict]:
    """A core lemma in Cyrillic that exactly matches the word-store record (rule 7)."""
    plan, pack, words = build_legacy_base()
    plan["lessons"][0]["inventory"]["vocabulary"]["core"][0]["lemma"] = LEMMA_MAMA
    words["words"][0]["lemma"] = LEMMA_MAMA
    # М is not among the lesson's letters, so the lesson's recording models the word (#9487 C10).
    # A word model binds its timed segment (#9487 C20).
    # The same recording keeps modelling the letters the lesson introduces (#9487 C27).
    pack["videos"][0]["models"] = {
        "letters": [LETTER_A, LETTER_O],
        "words": [words["words"][0]["id"]],
        "segment": "0:00–0:05",
    }
    plan["lessons"][1]["videos"] = [{"evidence": "V-001", "use": "Recap whole-word model."}]
    plan["lessons"][1]["steps"][0]["evidence"].append("V-001")
    return plan, pack, words


def _checkpoint_lesson(n: int = 1) -> dict:
    return {
        "n": n,
        "slug": f"lesson-{n}",
        "title": "Checkpoint",
        "kind": "checkpoint",
        "job": "Show the module's skills.",
        "rationale": "Learner-position checkpoint.",
        "word_target": 5,
        "inventory": {"grammar": [], "vocabulary": {"core": [], "incidental": [], "recycled": []}},
        "steps": [{"id": "s1", "kind": "practice", "evidence": ["T-001"], "practice": ["a1"], "task": {'id': 'checkpoint-closure', 'action': 'select_for_context', 'context_en': 'A new familiar situation.', 'instruction_en': 'Select and use a taught model that fits the situation.', 'response_mode': 'selection', 'success_criteria_en': ['Select a model suited to the context.'], 'learner_reads': []}}],
        "activities": [
            {"id": "a1", "type": "quiz", "placement": "inline", "focus": "Checkpoint quiz."},
            {"id": "a2", "type": "quiz", "placement": "workbook", "focus": "Checkpoint workbook quiz."},
        ],
    }


def build_checkpoint() -> tuple[dict, dict, dict]:
    plan, pack, words = build_legacy_base()
    plan["lessons"] = [_checkpoint_lesson()]
    return plan, pack, words


def _teach_close_lesson(n: int, slug: str) -> dict:
    return {
        "n": n,
        "slug": slug,
        "title": "Closing lesson",
        "kind": "teach",
        "closes_with_recap": True,
        "job": "The last new material.",
        "rationale": "Closes with a recap step.",
        "word_target": 5,
        "inventory": {"grammar": [], "vocabulary": {"core": [], "incidental": [], "recycled": ["W-001"]}},
        "steps": [
            {
                "id": "s1",
                "kind": "practice",
                "uses": {"grammar": ["G-a1-001"], "vocabulary": ["W-001"]},
                "evidence": ["T-002"],
                "practice": ["a1"],
            },
            {"id": "s2", "kind": "recap", "evidence": ["T-001"], "practice": [], "task": {'id': 'recap-closure', 'action': 'read_and_use', 'context_en': 'A familiar situation.', 'instruction_en': 'Use the taught model for the situation.', 'response_mode': 'spoken_or_written', 'success_criteria_en': ['Use an appropriate taught expression.'], 'learner_reads': []}},
        ],
        "activities": [
            {"id": "a1", "type": "quiz", "placement": "inline", "focus": "Final quiz."},
            {"id": "a2", "type": "quiz", "placement": "workbook", "focus": "Final workbook quiz."},
        ],
    }


def _plain_teach_lesson(n: int, slug: str, *, legacy: bool = False) -> dict:
    lesson = _teach_close_lesson(n, slug)
    del lesson["closes_with_recap"]
    lesson["steps"] = lesson["steps"][:1]
    if not legacy:
        step = lesson["steps"][0]
        step["kind"] = "teach"
        for activity in lesson["activities"]:
            activity["item_kinds"] = [
                {"kind": "feature", "options_from": "syllable-counts", "target_record": "W-001", "form_tags": "tag-a"}
            ]
    return lesson


def build_shape_b() -> tuple[dict, dict, dict]:
    plan, pack, words = build_legacy_base()
    plan["lessons"] = [plan["lessons"][0], _teach_close_lesson(2, "lesson-two")]
    return plan, pack, words


def build_shape_b_three_teach() -> tuple[dict, dict, dict]:
    plan, pack, words = build_legacy_base()
    plan["lessons"] = [
        plan["lessons"][0],
        _plain_teach_lesson(2, "lesson-two", legacy=True),
        _teach_close_lesson(3, "lesson-three"),
    ]
    return plan, pack, words


Mutate = Callable[[dict, dict, dict], None]
Post = Callable[[World, dict, dict, dict], Path | None]
Kwargs = Callable[[World], dict]


@dataclass(frozen=True)
class Case:
    name: str
    build: Callable[[], tuple[dict, dict, dict]] = build_legacy_base
    mutate: Mutate | None = None
    post: Post | None = None
    kwargs: Kwargs | None = None
    expected: frozenset[str] = frozenset()
    notes: frozenset[str] = frozenset()


def _mutate(fn: Mutate) -> Mutate:
    return fn


def _post_write_plan(new_plan_path: Path) -> Post:
    def post(world: World, plan: dict, pack: dict, words: dict) -> Path:
        new_plan_path.parent.mkdir(parents=True, exist_ok=True)
        new_plan_path.write_bytes(_dump(plan))
        return new_plan_path

    return post


def _define_true_false(plan: dict, activity_id: str) -> None:
    plan["lessons"][0]["activities"].append(
        {"id": activity_id, "type": "true-false", "placement": "inline", "focus": f"Check the text ({activity_id})."}
    )


def _practice_add(plan: dict, step_id: str, activity_id: str) -> None:
    for step in plan["lessons"][0]["steps"]:
        if step["id"] == step_id:
            step["practice"] = [*step.get("practice", []), activity_id]


def _consolidation_add(plan: dict, activity_id: str) -> None:
    plan["lessons"][0]["consolidation"] = [*plan["lessons"][0].get("consolidation", []), activity_id]


def _need_quote(plan: dict, step_id: str) -> None:
    for step in plan["lessons"][0]["steps"]:
        if step["id"] == step_id:
            step["needs"] = [*step.get("needs", []), "quote"]


VALID_CASES = [
    Case("valid_literacy_r9"),
    Case("valid_non_literacy", build=build_non_literacy),
    Case("valid_cyrillic_lemma", build=build_cyrillic_lemma),
    Case("valid_checkpoint", build=build_checkpoint),
    Case("valid_closing_shape_b", build=build_shape_b, notes=frozenset({codes.CLOSING_SHAPE_B_NEEDS_PLAN_REVIEW})),
    Case(
        "closing_shape_b_three_teach_lessons",
        build=build_shape_b_three_teach,
        notes=frozenset({codes.CLOSING_SHAPE_B_NEEDS_PLAN_REVIEW}),
    ),
    Case(
        "true_false_on_dialogue_step",
        mutate=_mutate(lambda p, pk, w: (_define_true_false(p, "a4"), _practice_add(p, "s3", "a4"))),
    ),
    Case(
        "true_false_on_quote_step",
        mutate=_mutate(
            lambda p, pk, w: (_need_quote(p, "s2"), _define_true_false(p, "a4"), _practice_add(p, "s2", "a4"))
        ),
    ),
    Case(
        "true_false_in_consolidation",
        mutate=_mutate(lambda p, pk, w: (_define_true_false(p, "a4"), _consolidation_add(p, "a4"))),
    ),
]

FAILING_CASES = [
    # rule 1 and the kind rules
    Case(
        "lessons_empty",
        mutate=_mutate(lambda p, pk, w: p.__setitem__("lessons", [])),
        expected=frozenset({codes.LESSONS_EMPTY}),
    ),
    Case(
        "lesson_n_not_contiguous",
        mutate=_mutate(lambda p, pk, w: p["lessons"][1].__setitem__("n", 3)),
        expected=frozenset({codes.LESSON_N_NOT_CONTIGUOUS}),
    ),
    Case(
        "closing_shape_invalid_teach_last",
        mutate=_mutate(lambda p, pk, w: p["lessons"][1].__setitem__("kind", "teach")),
        expected=frozenset({codes.CLOSING_SHAPE_INVALID, codes.RECAP_TASK_ORDER}),
    ),
    Case(
        "closes_with_recap_not_last",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0].__setitem__("closes_with_recap", True)),
        expected=frozenset({codes.CLOSES_WITH_RECAP_NOT_LAST, codes.A1_RECAP_MIGRATION_REQUIRED}),
    ),
    Case(
        "teach_step_in_practice_lesson",
        mutate=_mutate(
            lambda p, pk, w: (
                p["lessons"].insert(
                    1,
                    {
                        "n": 2,
                        "slug": "lesson-mid",
                        "title": "Middle lesson",
                        "kind": "practice",
                        "job": "Practice.",
                        "rationale": "Between.",
                        "word_target": 5,
                        "inventory": {"grammar": [], "vocabulary": {"core": [], "incidental": [], "recycled": []}},
                        "steps": [
                            {
                                "id": "s1",
                                "kind": "teach",
                                "teach": "A teach step in the wrong lesson.",
                                "evidence": ["T-001"],
                                "practice": ["a1"],
                            }
                        ],
                        "activities": [
                            {"id": "a1", "type": "quiz", "placement": "inline", "focus": "Quiz."},
                            {"id": "a2", "type": "quiz", "placement": "workbook", "focus": "Workbook quiz."},
                        ],
                    },
                )
                or p["lessons"][2].__setitem__("n", 3)
            )
        ),
        expected=frozenset({codes.TEACH_STEP_OUTSIDE_TEACH_LESSON}),
    ),
    Case(
        "non_teach_lesson_introduces",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][1]["inventory"]["vocabulary"].__setitem__(
                "core", [{"lemma": "lemma-one", "evidence": "W-001", "forms": ["tag-a"]}]
            )
        ),
        expected=frozenset({codes.NON_TEACH_LESSON_INTRODUCES}),
    ),
    Case(
        "checkpoint_lesson_with_recap_step",
        build=build_checkpoint,
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["steps"].append({"id": "s2", "kind": "recap", "evidence": ["T-002"]})
        ),
        expected=frozenset({codes.CHECKPOINT_STEP_KIND, codes.RECAP_TASK_ORDER}),
    ),
    Case(
        "introduces_on_non_teach_step",
        mutate=_mutate(
            lambda p, pk, w: (
                p["lessons"][0]["steps"][2]["introduces"].__setitem__("vocabulary", ["W-009"]),
                p["lessons"][0]["inventory"]["vocabulary"]["core"].append(
                    {"lemma": "lemma-nine", "evidence": "W-009", "forms": ["tag-a"]}
                ),
            )
        ),
        expected=frozenset({codes.INTRODUCES_ON_NON_TEACH_STEP}),
    ),
    # inventory equals declared introductions
    Case(
        "introduced_twice",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["steps"][1]["introduces"].__setitem__("letters", [LETTER_O, LETTER_A])
        ),
        expected=frozenset({codes.INTRODUCED_TWICE}),
    ),
    Case(
        "inventory_item_in_no_step",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["inventory"]["vocabulary"].__setitem__(
                "core", [{"lemma": "lemma-seven", "evidence": "W-007", "forms": ["tag-a", "tag-b"]}]
            )
        ),
        expected=frozenset({codes.INVENTORY_INTRODUCTION_MISMATCH}),
    ),
    # within-lesson order and recycled
    Case(
        "uses_before_introducing_step",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["steps"][0]["uses"].__setitem__("grammar", ["G-a1-001"])),
        expected=frozenset({codes.USES_BEFORE_INTRODUCTION}),
    ),
    Case(
        "uses_not_introduced_not_recycled",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["steps"][1]["uses"].__setitem__("vocabulary", ["W-003", "W-008"])
        ),
        expected=frozenset({codes.USES_NOT_RECYCLED, codes.USED_NOT_INTRODUCED_EARLIER}),
    ),
    Case(
        "recycled_used_by_no_step",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["steps"][1]["uses"].__setitem__("vocabulary", [])),
        expected=frozenset({codes.RECYCLED_NOT_USED}),
    ),
    Case(
        "recycled_introduced_by_same_lesson",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["inventory"]["vocabulary"].__setitem__("recycled", ["W-003", "W-001"])
        ),
        expected=frozenset({codes.RECYCLED_INTRODUCED_HERE}),
    ),
    Case(
        "uses_not_recycled_in_recap_lesson",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][1]["steps"][0].__setitem__(
                "uses", {"grammar": ["G-a1-001"], "vocabulary": ["W-001", "W-003"]}
            )
        ),
        expected=frozenset({codes.USES_NOT_RECYCLED}),
    ),
    Case(
        "recycled_not_used_in_recap_lesson",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][1]["inventory"]["vocabulary"].__setitem__("recycled", ["W-001", "W-003"])
        ),
        expected=frozenset({codes.RECYCLED_NOT_USED}),
    ),
    # rule 3: evidence resolves and the pack is the locked one
    Case(
        "unknown_pack_id",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["steps"][1].__setitem__("evidence", ["T-002", "T-099"])),
        expected=frozenset({codes.UNKNOWN_PACK_ID}),
    ),
    Case(
        "unknown_word_id",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["practice"].__setitem__("stress", ["W-001", "W-099"])),
        expected=frozenset({codes.UNKNOWN_WORD_ID}),
    ),
    Case(
        "unknown_word_id_in_step",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["steps"][1]["uses"].__setitem__("vocabulary", ["W-003", "W-099"])
        ),
        expected=frozenset({codes.UNKNOWN_WORD_ID, codes.USES_NOT_RECYCLED, codes.USED_NOT_INTRODUCED_EARLIER}),
    ),
    Case(
        "evidence_ref_path_identifies_checked_pack",
        mutate=_mutate(lambda p, pk, w: p["evidence_ref"].__setitem__("path", "evidence/a1/nonexistent.yaml")),
        expected=frozenset({codes.PACK_NOT_FOUND}),
    ),
    Case(
        "pack_override_must_match_declared_path",
        mutate=_mutate(lambda p, pk, w: p["evidence_ref"].__setitem__("path", "evidence/a1/nonexistent.yaml")),
        kwargs=lambda world: {"pack_path": world.pack_path},
        expected=frozenset({codes.PACK_PATH_MISMATCH}),
    ),
    Case(
        "pack_hash_differs_from_evidence_ref",
        post=lambda world, p, pk, w: _write_plan_with_wrong_hash(world, p),
        expected=frozenset({codes.PACK_HASH_MISMATCH}),
    ),
    Case(
        "pack_lock_differs_from_file",
        post=lambda world, p, pk, w: _rewrite_pack_stale_lock(world, p, pk),
        expected=frozenset({codes.PACK_LOCK_MISMATCH}),
    ),
    Case(
        "words_lock_differs_from_file",
        post=lambda world, p, pk, w: _rewrite_words_stale_lock(world, w),
        expected=frozenset({codes.WORDS_LOCK_MISMATCH}),
    ),
    Case(
        "words_list_inside_pack",
        mutate=_mutate(lambda p, pk, w: pk.__setitem__("words", [])),
        expected=frozenset({codes.PACK_WORDS_LIST_PRESENT}),
    ),
    Case(
        "duplicate_pack_ids",
        mutate=_mutate(lambda p, pk, w: pk["texts"].append({"id": "T-001"})),
        expected=frozenset({codes.DUPLICATE_PACK_ID}),
    ),
    Case(
        "duplicate_word_ids",
        mutate=_mutate(lambda p, pk, w: w["words"].append({"id": "W-001", "lemma": "lemma-one", "forms": []})),
        expected=frozenset({codes.DUPLICATE_WORD_ID}),
    ),
    Case(
        "pack_record_without_id",
        mutate=_mutate(lambda p, pk, w: pk["texts"].append({"source": "no id"})),
        expected=frozenset({codes.PACK_MALFORMED}),
    ),
    Case(
        "word_record_without_lemma",
        mutate=_mutate(lambda p, pk, w: w["words"].append({"id": "W-100", "forms": []})),
        expected=frozenset({codes.WORDS_MALFORMED}),
    ),
    # rule 6: steps and activities
    Case(
        "teach_step_without_practice",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["steps"][1].__setitem__("practice", [])),
        expected=frozenset({codes.TEACH_STEP_WITHOUT_PRACTICE}),
    ),
    Case(
        "activity_id_not_defined",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0].__setitem__("consolidation", ["a9"])),
        expected=frozenset({codes.UNKNOWN_ACTIVITY_ID}),
    ),
    Case(
        "duplicate_activity_id",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["activities"].append(
                {"id": "a1", "type": "quiz", "placement": "inline", "focus": "Duplicate."}
            )
        ),
        expected=frozenset({codes.DUPLICATE_ACTIVITY_ID}),
    ),
    Case(
        "duplicate_step_id",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["steps"].append(
                {"id": "s2", "kind": "practice", "evidence": ["T-001"], "practice": ["a1"]}
            )
        ),
        expected=frozenset({codes.DUPLICATE_STEP_ID}),
    ),
    Case(
        "unknown_activity_type",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["activities"][2].__setitem__("type", "jetons")),
        expected=frozenset({codes.UNKNOWN_ACTIVITY_TYPE}),
    ),
    Case(
        "activity_schema_file_missing",
        kwargs=lambda world: {"activity_schema_path": world.plan_path.parent / "no-such-schema.json"},
        expected=frozenset({codes.ACTIVITY_SCHEMA_UNAVAILABLE}),
    ),
    Case(
        "activity_schema_key_without_level_suffix",
        kwargs=lambda world: {"activity_schema_path": _write_bad_activity_schema(world)},
        expected=frozenset({codes.ACTIVITY_SCHEMA_MALFORMED}),
    ),
    # rule 7 and revision 8
    Case(
        "lemma_differs_from_store",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["inventory"]["vocabulary"]["core"][0].__setitem__("lemma", "lemma-wrong")
        ),
        expected=frozenset({codes.LEMMA_MISMATCH}),
    ),
    Case(
        "forms_tag_not_in_record",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["inventory"]["vocabulary"]["core"][0].__setitem__(
                "forms", ["tag-a", "tag-zzz"]
            )
        ),
        expected=frozenset({codes.UNKNOWN_FORM_TAG}),
    ),
    Case(
        "incidental_entry_with_forms",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["inventory"]["vocabulary"]["incidental"][0].__setitem__("forms", ["tag-a"])
        ),
        expected=frozenset({codes.INCIDENTAL_FORMS_PRESENT}),
    ),
    Case(
        "cyrillic_in_disallowed_field",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["inventory"]["grammar"][0].__setitem__("point", "мама")),
        expected=frozenset({codes.CYRILLIC_IN_DISALLOWED_FIELD}),
    ),
    Case(
        "combining_acute_in_job",
        mutate=_mutate(lambda p, pk, w: p["lessons"][1].__setitem__("job", "Review the module.́")),
        expected=frozenset({codes.STRESS_MARK_IN_PLAN}),
    ),
    Case(
        "combining_grave_in_title",
        mutate=_mutate(lambda p, pk, w: p.__setitem__("title", "Module one titlè")),
        expected=frozenset({codes.STRESS_MARK_IN_PLAN}),
    ),
    # revision 9 fields
    Case(
        "dialogue_without_step",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["dialogue"].pop("step")),
        expected=frozenset({codes.DIALOGUE_STEP_MISSING}),
    ),
    Case(
        "dialogue_step_not_in_steps",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["dialogue"].__setitem__("step", "s9")),
        expected=frozenset({codes.DIALOGUE_STEP_UNKNOWN}),
    ),
    Case(
        "speaker_without_evidence",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["dialogue"]["speakers"][0].pop("evidence")),
        expected=frozenset({codes.SPEAKER_EVIDENCE_MISSING}),
    ),
    Case(
        "needs_example_without_ex_record",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["steps"][0].__setitem__("evidence", ["T-001"])),
        expected=frozenset({codes.NEED_KIND_UNSATISFIED}),
    ),
    Case(
        "paradigm_form_tag_not_in_record",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["steps"][0]["paradigm"].__setitem__("forms", ["tag-zzz"])),
        expected=frozenset({codes.UNKNOWN_FORM_TAG}),
    ),
    Case(
        "duplicate_paradigm_id",
        mutate=_mutate(
            lambda p, pk, w: p["lessons"][0]["steps"][1].__setitem__(
                "paradigm", {"id": "P-01", "word": "W-001", "forms": ["tag-a"]}
            )
        ),
        expected=frozenset({codes.DUPLICATE_PARADIGM_ID}),
    ),
    Case(
        "error_correction_without_error_refs",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["activities"][1].pop("error_refs")),
        expected=frozenset({codes.ERROR_REFS_MISSING}),
    ),
    Case(
        "error_refs_on_quiz",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["activities"][0].__setitem__("error_refs", ["E-001"])),
        expected=frozenset({codes.ERROR_REFS_FORBIDDEN}),
    ),
    Case(
        "error_ref_id_not_e_shaped",
        mutate=_mutate(lambda p, pk, w: p["lessons"][0]["activities"][1].__setitem__("error_refs", ["X-001"])),
        expected=frozenset({codes.SCHEMA_VIOLATION}),
    ),
    Case(
        "true_false_not_post_text",
        mutate=_mutate(lambda p, pk, w: (_define_true_false(p, "a4"), _practice_add(p, "s1", "a4"))),
        expected=frozenset({codes.TRUE_FALSE_NOT_POST_TEXT}),
    ),
    Case(
        "true_false_over_text_count",
        mutate=_mutate(
            lambda p, pk, w: (
                _define_true_false(p, "a4"),
                _define_true_false(p, "a5"),
                _practice_add(p, "s3", "a4"),
                _consolidation_add(p, "a5"),
            )
        ),
        expected=frozenset({codes.TRUE_FALSE_OVER_TEXT_COUNT}),
    ),
    Case(
        "true_false_run",
        mutate=_mutate(
            lambda p, pk, w: (
                _need_quote(p, "s2"),
                _define_true_false(p, "a4"),
                _define_true_false(p, "a5"),
                _consolidation_add(p, "a4"),
                _consolidation_add(p, "a5"),
            )
        ),
        expected=frozenset({codes.TRUE_FALSE_RUN}),
    ),
    Case(
        "error_ref_not_an_error_record",
        mutate=_mutate(
            lambda p, pk, w: (
                pk["texts"].append({"id": "E-099"}),
                p["lessons"][0]["activities"][1].__setitem__("error_refs", ["E-099"]),
            )
        ),
        expected=frozenset({codes.ERROR_REF_NOT_ERROR_RECORD}),
    ),
    # loader and schema
    Case(
        "missing_plan_schema_is_v1",
        mutate=_mutate(lambda p, pk, w: p.pop("plan_schema")),
        expected=frozenset({codes.V1_PLAN}),
    ),
    Case(
        "content_outline_is_v1",
        mutate=_mutate(lambda p, pk, w: p.__setitem__("content_outline", [])),
        expected=frozenset({codes.V1_PLAN}),
    ),
    Case(
        "minutes_key_fails",
        mutate=_mutate(lambda p, pk, w: p.__setitem__("minutes", 60)),
        expected=frozenset({codes.REMOVED_V1_FIELD}),
    ),
    Case(
        "module_word_target_fails",
        mutate=_mutate(lambda p, pk, w: p.__setitem__("word_target", 100)),
        expected=frozenset({codes.REMOVED_V1_FIELD}),
    ),
    Case(
        "scope_key_fails",
        mutate=_mutate(lambda p, pk, w: p.__setitem__("scope", {})),
        expected=frozenset({codes.SCOPE_KEY_IN_PLAN}),
    ),
    Case(
        "schema_violation_missing_title",
        mutate=_mutate(lambda p, pk, w: p.pop("title")),
        expected=frozenset({codes.SCHEMA_VIOLATION}),
    ),
    Case(
        "plan_under_plans_dir",
        post=lambda world, p, pk, w: _post_write_plan(world.plan_path.parents[2] / "plans" / LEVEL / f"{SLUG}.yaml")(
            world, p, pk, w
        ),
        expected=frozenset({codes.PLAN_OUTSIDE_LESSON_PLANS}),
    ),
    Case(
        "plan_outside_curriculum_tree",
        post=lambda world, p, pk, w: _post_write_plan(world.plan_path.parents[5] / "elsewhere.yaml")(world, p, pk, w),
        expected=frozenset({codes.PLAN_OUTSIDE_LESSON_PLANS}),
    ),
    Case(
        "underscore_file_is_not_a_plan",
        post=lambda world, p, pk, w: _post_write_plan(world.plan_path.parent / "_x.yaml")(world, p, pk, w),
        expected=frozenset({codes.NOT_A_PLAN}),
    ),
    Case(
        "plan_file_missing",
        post=lambda world, p, pk, w: world.plan_path.unlink() and None,
        expected=frozenset({codes.PLAN_NOT_FOUND}),
    ),
    Case(
        "plan_file_invalid_yaml",
        post=lambda world, p, pk, w: world.plan_path.write_text("x: [unclosed", encoding="utf-8") and None,
        expected=frozenset({codes.PLAN_YAML_INVALID}),
    ),
    Case(
        "pack_file_missing",
        post=lambda world, p, pk, w: world.pack_path.unlink() and None,
        expected=frozenset({codes.PACK_NOT_FOUND}),
    ),
    Case(
        "pack_file_invalid_yaml",
        post=lambda world, p, pk, w: world.pack_path.write_text("x: [unclosed", encoding="utf-8") and None,
        expected=frozenset({codes.PACK_YAML_INVALID}),
    ),
    Case(
        "words_file_missing",
        post=lambda world, p, pk, w: world.words_path.unlink() and None,
        expected=frozenset({codes.WORDS_NOT_FOUND}),
    ),
    Case(
        "words_file_invalid_yaml",
        post=lambda world, p, pk, w: world.words_path.write_text("x: [unclosed", encoding="utf-8") and None,
        expected=frozenset({codes.WORDS_YAML_INVALID}),
    ),
]

ALL_CASES = VALID_CASES + FAILING_CASES


def _write_plan_with_wrong_hash(world: World, plan: dict) -> None:
    """Rebind evidence_ref.sha256 to a wrong value; the pack and its lock stay consistent."""
    plan = copy.deepcopy(plan)
    plan["evidence_ref"]["sha256"] = "0" * 64
    world.plan_path.write_bytes(_dump(plan))
    return None


def _rewrite_pack_stale_lock(world: World, plan: dict, pack: dict) -> None:
    """Rewrite the pack (new bytes), rebind evidence_ref, leave the lock stale."""
    pack = copy.deepcopy(pack)
    pack["standard"].append({"id": "S-002"})
    pack_bytes = _dump(pack)
    world.pack_path.write_bytes(pack_bytes)
    plan["evidence_ref"]["sha256"] = hashlib.sha256(pack_bytes).hexdigest()
    world.plan_path.write_bytes(_dump(plan))
    return None


def _rewrite_words_stale_lock(world: World, words: dict) -> None:
    words = copy.deepcopy(words)
    words["words"].append({"id": "W-100", "lemma": "lemma-hundred", "forms": []})
    world.words_path.write_bytes(_dump(words))
    return None


def _write_bad_activity_schema(world: World) -> Path:
    path = world.plan_path.parent / "bad-activities-schema.json"
    path.write_text(json.dumps({"definitions": {"quiz": {}}}), encoding="utf-8")
    return path


def run_case(root: Path, case: Case) -> Report:
    plan, pack, words = case.build()
    if case.mutate:
        case.mutate(plan, pack, words)
    world = write_world(root, plan, pack, words)
    plan_path = world.plan_path
    if case.post:
        result = case.post(world, plan, pack, words)
        if result is not None:
            plan_path = result
    kwargs = case.kwargs(world) if case.kwargs else {}
    return validate_plan(LEVEL, SLUG, plan_path=plan_path, **kwargs)


@pytest.mark.parametrize("case", ALL_CASES, ids=lambda case: case.name)
def test_case(tmp_path: Path, case: Case) -> None:
    report = run_case(tmp_path, case)
    assert {o.code for o in report.failures} == set(case.expected), report.render_text()
    # Schema/load failures return before activity policy checks; every valid fixture
    # here retains at least one undeclared quiz, so PR1 adds its missing-options note.
    policy_notes = {codes.OPTIONS_MISSING} if report.activity_report.get("lessons") else set()
    # Synthetic lemma-one/lemma-two are absent from the reference; empty/checkpoint
    # fixtures introduce no words, so C29 must not note their recycled vocabulary.
    no_introductions = {"valid_checkpoint", "lessons_empty", "checkpoint_lesson_with_recap_step"}
    if "registry/lexicon/source-inventory/ohoiko-oho-a1-reference.yaml" in report.inputs and case.name not in no_introductions:
        policy_notes.add(codes.A1_REFERENCE_WORD_MISSING)
    assert {o.code for o in report.notes} == set(case.notes) | policy_notes, report.render_text()
    assert {o.code for o in report.not_checked} == NOT_CHECKED
    assert report.ok == (not case.expected)


def test_valid_plan_reports_all_not_checked_and_full_gate(tmp_path: Path) -> None:
    report = run_case(tmp_path, VALID_CASES[0])
    text = report.render_text()
    assert "the §6 gate" in text
    assert "cross_plan_rules_pending" not in text
    for code in NOT_CHECKED:
        assert f"NOT_CHECKED {code}" in text
    payload = report.to_json()
    assert payload["status"] == "pass"
    assert "the §6 gate" in payload["validator"]
    assert {entry["code"] for entry in payload["not_checked"]} == NOT_CHECKED
    assert payload["waivers"] == []


def test_render_text_prints_activity_report_per_lesson_not_only_module(tmp_path: Path) -> None:
    # Regression for review finding 4: the printed report must show
    # plan_report per lesson, not only the module-level summary line.
    report = run_case(tmp_path, VALID_CASES[0])
    text = report.render_text()
    assert "activity_report (plan stage) module:" in text
    for lesson in report.activity_report["lessons"]:
        assert f"activity_report (plan stage) lesson {lesson['n']}:" in text
    lesson_1_line = next(
        line for line in text.splitlines() if line.startswith("activity_report (plan stage) lesson 1:")
    )
    assert "workbook=1" in lesson_1_line
    assert "inline=2" in lesson_1_line
    assert "has_workbook=True" in lesson_1_line


@pytest.fixture
def draft_invalid_step_id_report(tmp_path: Path) -> Report:
    plan, pack, words = build_legacy_base()
    recap = plan["lessons"][-1]
    recap["steps"][0]["id"] = "p1"
    recap["dialogue"]["step"] = "p1"
    world = write_world(tmp_path / "draft-invalid-step-id", plan, pack, words)
    return validate_plan(LEVEL, SLUG, plan_path=world.plan_path)


def test_plan_validation_rejects_step_ids_the_draft_schema_refuses(draft_invalid_step_id_report: Report) -> None:
    """Defect class: plan validation admits recap step IDs that the writer contract rejects."""
    report = draft_invalid_step_id_report
    assert [(failure.code, failure.lesson, failure.step) for failure in report.failures] == [
        ("draft_step_id_invalid", 2, "p1"),
    ], report.render_text()
    assert "schemas/lesson-draft-a1-v1.schema.json" in report.inputs


def test_code_registry_matches_produced_codes(tmp_path: Path, draft_invalid_step_id_report: Report) -> None:
    produced = draft_invalid_step_id_report.codes()
    for index, case in enumerate(ALL_CASES):
        produced |= run_case(tmp_path / f"case-{index}", case).codes()
    from tests.curriculum.test_plan_validate_cross import produced_cross_codes

    produced |= produced_cross_codes(tmp_path / "cross")
    from tests.curriculum.test_plan_validate_provisional import produced_provisional_codes

    produced |= produced_provisional_codes(tmp_path / "provisional")
    from tests.curriculum.validate.test_workbook_and_placement import produced_workbook_and_placement_codes

    produced |= produced_workbook_and_placement_codes(tmp_path / "workbook-and-placement")
    from tests.curriculum.test_plan_validate_mechanical import produced_mechanical_codes

    produced |= produced_mechanical_codes(tmp_path / "mechanical")
    from tests.curriculum.test_plan_validate_review_gates import produced_review_gate_codes

    produced |= produced_review_gate_codes(tmp_path / "review-gates")
    from tests.curriculum.test_plan_validate_structured_activities import produced_structured_codes

    produced |= produced_structured_codes(tmp_path / "structured")
    from tests.curriculum.test_plan_validate_a1_reference import produced_a1_reference_codes

    produced |= produced_a1_reference_codes()
    from tests.build.test_fresh_recap_contract import produced_recap_codes

    produced |= produced_recap_codes()
    from tests.curriculum.test_plan_retirement import produced_retirement_codes

    produced |= produced_retirement_codes(tmp_path / "retirement")
    from tests.curriculum.test_plan_validate_review_of_record import produced_review_of_record_codes

    produced |= produced_review_of_record_codes(tmp_path / "review-of-record")
    produced |= run_case(tmp_path / "overlap", _activity_overlap_case()).codes()
    produced |= _produced_about_codes(tmp_path / "about")
    produced |= _produced_a1_trial_codes(tmp_path / "a1-trial")
    assert produced == set(codes.DESCRIPTIONS)


def _produced_a1_trial_codes(root: Path) -> set[str]:
    """Produce ``a1_trial_config_invalid`` by declaring vocabulary ``tier`` on a non-trial lesson."""
    plan, pack, words = build_legacy_base()
    plan["lessons"][0]["inventory"]["vocabulary"]["core"][0]["tier"] = "use_with_model"
    world = write_world(root, plan, pack, words)
    return validate_plan(LEVEL, SLUG, plan_path=world.plan_path).codes()


def _about_plan(*, with_activity: bool = False, with_closing_recap: bool = True) -> tuple[dict, dict, dict]:
    """Build an all-about module fixture, optionally violating the zero-activity or closing-recap rules."""
    plan, pack, words = build_legacy_base()
    steps: list[dict] = [
        {
            "id": "s1",
            "kind": "teach",
            "teach": "Explain the Cyrillic alphabet overview.",
            "introduces": {"letters": [], "grammar": [], "vocabulary": []},
            "uses": {"grammar": [], "vocabulary": []},
            "evidence": ["T-001"],
        }
    ]
    lesson: dict = {
        "n": 1,
        "slug": "about-ukrainian",
        "title": "About Ukrainian",
        "kind": "about",
        "job": "Understand how the Ukrainian language works before reading.",
        "rationale": "Orientation prose with no exercises.",
        "inventory": {"grammar": [], "vocabulary": {"core": [], "incidental": [], "recycled": []}},
        "steps": steps,
    }
    if with_closing_recap:
        lesson["closes_with_recap"] = True
        steps.append(
            {
                "id": "s2",
                "kind": "recap",
                "uses": {"grammar": [], "vocabulary": []},
                "evidence": ["T-001"],
                "task": {
                    "id": "orientation-recap",
                    "action": "personalize",
                    "context_en": "Choose an oral and written study goal for Ukrainian.",
                    "instruction_en": "State one oral goal and one written goal in English.",
                    "response_mode": "spoken_or_written",
                    "success_criteria_en": ["Names one oral goal and one written goal in English."],
                    "learner_reads": [],
                },
            }
        )
    if with_activity:
        lesson["steps"][0]["practice"] = ["a1"]
        lesson["activities"] = [
            {"id": "a1", "type": "quiz", "placement": "inline", "focus": "Disallowed quiz."}
        ]
        lesson["consolidation"] = ["a1"]
        lesson["practice"] = {"vocabulary": "core", "stress": [], "patterns": ["a1"]}
    plan["lessons"] = [lesson]
    return plan, pack, words


def _produced_about_codes(root: Path) -> set[str]:
    world = write_world(root, *_about_plan(with_activity=True))
    produced = validate_plan(LEVEL, SLUG, plan_path=world.plan_path).codes()
    # display_unattested (gate M3) needs a known allowed set, which the mechanical world's base layer gives: an about
    # lesson quotes an invented form, and the stub stands for a VESUM without it.
    from tests.curriculum.test_plan_validate_mechanical import run as run_mechanical

    def quote_invented_form(plan: dict, pack: dict, words: dict) -> None:
        plan["lessons"][0]["kind"] = "about"
        plan["lessons"][0]["steps"][0]["teach"] += " Quote «бзюкло»."

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(quote_bytes, "vesum_lookup", lambda spellings: set())
        report, _world = run_mechanical(root / "display", quote_invented_form)
    return produced | report.codes()


def test_about_lesson_rejects_activities_defect_class(tmp_path: Path) -> None:
    """Defect class: about_lesson_has_activities — an about lesson accepts exercise-free teach steps with closing recap and rejects any activity declaration or omitted closing recap."""
    clean_world = write_world(tmp_path / "clean", *_about_plan(with_activity=False, with_closing_recap=True))
    clean_report = validate_plan(LEVEL, SLUG, plan_path=clean_world.plan_path)
    assert clean_report.ok, clean_report.render_text()

    dirty_world = write_world(tmp_path / "dirty", *_about_plan(with_activity=True, with_closing_recap=True))
    dirty_report = validate_plan(LEVEL, SLUG, plan_path=dirty_world.plan_path)
    assert not dirty_report.ok
    assert {o.code for o in dirty_report.failures} == {codes.ABOUT_LESSON_HAS_ACTIVITIES}, dirty_report.render_text()
    assert len(dirty_report.failures) == 4  # activities, consolidation, practice.patterns, step.practice

    # R3-UK-1: an all-about module at an explicit a1-orientation position (position 1) cannot omit the practical recap (R-30, R-03).
    unclosed_plan, unclosed_pack, unclosed_words = _about_plan(with_activity=False, with_closing_recap=False)
    unclosed_plan["sequence"] = 1
    unclosed_plan["arc_ref"]["position"] = 1
    unclosed_world = write_world(tmp_path / "unclosed", unclosed_plan, unclosed_pack, unclosed_words)
    (unclosed_world.plan_path.parent / f"{PRIOR_SLUG}.yaml").unlink()
    arc_path = unclosed_world.plan_path.parent / "_arc.yaml"
    arc_doc = yaml.safe_load(arc_path.read_bytes())
    arc_doc["positions"] = [{**arc_doc["positions"][1], "position": 1, "band_key": "a1-orientation"}]
    arc_path.write_bytes(_dump(arc_doc))
    unclosed_report = validate_plan(LEVEL, SLUG, plan_path=unclosed_world.plan_path)
    assert not unclosed_report.ok
    assert {o.code for o in unclosed_report.failures} == {
        codes.CLOSING_SHAPE_INVALID,
        codes.A1_RECAP_MIGRATION_REQUIRED,
    }, unclosed_report.render_text()


def test_cli_json_output(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    world = write_world(tmp_path, *build_base())
    assert validate_main([LEVEL, SLUG, "--plan", str(world.plan_path), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "pass"
    assert "the §6 gate" in payload["validator"]
    assert {entry["code"] for entry in payload["not_checked"]} == NOT_CHECKED


def test_cli_failing_plan_exits_nonzero(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    plan, pack, words = build_base()
    plan["minutes"] = 60
    world = write_world(tmp_path, plan, pack, words)
    assert validate_main([LEVEL, SLUG, "--plan", str(world.plan_path)]) == 1
    assert codes.REMOVED_V1_FIELD in capsys.readouterr().out


@pytest.mark.parametrize("case", ["permitted", "unregistered", "oversize", "text_field", "exercise", "missing", "selector"])
def test_plan_validator_recap_source_admission(tmp_path, case):
    from tests.curriculum.evidence.test_publication import record

    plan, pack, words = build_cyrillic_lemma()
    closure = plan["lessons"][-1]["steps"][-1]
    printed = record(quote=LETTER_A)
    pack["texts"][0] = printed
    closure["task"]["learner_reads"] = [{"ref": "T-001", "words": [LETTER_A]}]
    if case == "unregistered":
        printed["source"]["file"] = "unregistered"
        printed["quote"] = "x" * 860
    elif case == "oversize":
        printed["quote"] = "x" * 801
    elif case == "text_field":
        printed["text"] = LETTER_A
    elif case == "exercise":
        pack["exercises"] = [{"id": "X-001", "items_sample": [LETTER_A]}]
        closure["evidence"] = ["X-001"]
        closure["task"]["learner_reads"] = ["X-001"]
    elif case == "missing":
        closure["task"]["learner_reads"] = ["T-999"]
    elif case == "selector":
        closure["task"]["learner_reads"][0]["words"] = ["synthetic-absent-selection"]
    world = write_world(tmp_path, plan, pack, words)
    report = validate_plan(LEVEL, SLUG, plan_path=world.plan_path)
    if case == "permitted":
        assert report.ok, report.render_text()
    else:
        assert codes.RECAP_TASK_PRINT in report.codes(), report.render_text()


def test_load_words_reads_a_formula_record_as_its_printed_text(tmp_path):
    from scripts.curriculum.validate.loader import PlanError
    from scripts.curriculum.validate.pack import load_words

    formula = {
        "id": "W-287",
        "kind": "formula",
        "text": "Добрий день!",
        "parts": [{"word": "W-075", "form": "Добрий"}, {"word": "W-076", "form": "день"}],
        "gloss_en": "hello",
    }

    def store(*words):
        path = tmp_path / "_words.yaml"
        path.write_text(yaml.safe_dump({"words": list(words)}, allow_unicode=True), encoding="utf-8")
        return path

    record = load_words(store(formula)).records["W-287"]
    assert (record.lemma, record.form_tags, record.form_texts, record.gloss_en) == (
        "Добрий день!",
        frozenset(),
        (),
        "hello",
    )
    for broken in (
        {key: value for key, value in formula.items() if key != "text"},
        {key: value for key, value in formula.items() if key != "parts"},
        {**formula, "parts": []},
        {"id": "W-100", "forms": []},
    ):
        with pytest.raises(PlanError) as error:
            load_words(store(broken))
        assert error.value.code == codes.WORDS_MALFORMED


@pytest.mark.parametrize(
    ("payload", "step", "identity", "legacy"),
    [
        ({"inventory": {"vocabulary": {"core": [{"evidence": "W-901"}]}}}, None, "W-901", True),
        ({"inventory": {"vocabulary": {"incidental": [{"evidence": "W-902"}]}}}, None, "W-902", True),
        ({"inventory": {"vocabulary": {"recycled": ["W-903"]}}}, None, "W-903", True),
        ({"steps": [{"id": "s1", "introduces": {"vocabulary": ["W-904"]}}]}, "s1", "W-904", False),
        ({"steps": [{"id": "s2", "uses": {"vocabulary": ["W-905"]}}]}, "s2", "W-905", False),
        ({"steps": [{"id": "s3", "paradigm": {"word": "W-906"}}]}, "s3", "W-906", True),
        ({"steps": [{"id": "s4", "paradigm": {"id": "P-01"}}]}, "s4", "P-01", True),
        ({"practice": {"stress": ["W-907"]}}, None, "W-907", False),
        ({"dialogue": {"speakers": [{"evidence": "W-908"}]}}, None, "W-908", True),
        ({"dialogue": {"places": [{"evidence": "W-909"}]}}, None, "W-909", True),
        ({"dialogue": {"evidence": ["T-901"]}}, None, "T-901", True),
        ({"steps": [{"id": "s5", "explains": ["EX-901"]}]}, "s5", "EX-901", True),
        ({"steps": [{"id": "s6", "evidence": ["T-902"]}]}, "s6", "T-902", True),
        ({"steps": [{"id": "s7", "ref": "T-903"}]}, "s7", "T-903", True),
        ({"activities": [{"targets": ["W-910"]}]}, None, "W-910", True),
        ({"activities": [{"error_refs": ["E-901"]}]}, None, "E-901", True),
        ({"activities": [{"learner_reads": ["T-904"]}]}, None, "T-904", True),
        ({"activities": [{"learner_reads": [{"ref": "T-905", "words": []}]}]}, None, "T-905", True),
        ({"activities": [{"model": "X-901"}]}, None, "X-901", True),
        ({"inventory": {"grammar": [{"id": "G-a1-999"}]}}, None, "G-a1-999", True),
        ({"videos": [{"evidence": "V-901"}]}, None, "V-901", True),
    ],
    ids=[
        "core", "incidental", "recycled", "introduces", "uses", "paradigm-word", "paradigm-id",
        "stress", "dialogue-speaker", "dialogue-place", "dialogue-evidence", "step-explains",
        "step-evidence", "step-ref", "activity-targets", "activity-errors", "learner-read-id",
        "learner-read-selection", "activity-model", "inventory-grammar", "video",
    ],
)
def test_dual_extractor_agreement_citation_field_omission(payload, step, identity, legacy):
    from scripts.build.fresh.prompt import extract_plan_citations
    from scripts.curriculum.validate.validate import _word_ids_in_plan, lesson_citations

    lesson = {"n": 3, **payload}
    assert lesson_citations(lesson) == [(step, identity)]
    assert extract_plan_citations(lesson) == ({identity} if legacy else set())
    assert _word_ids_in_plan({"lessons": [lesson]}) == ([(3, step, identity)] if identity.startswith("W-") else [])


@pytest.mark.reads_content
def test_dual_extractor_agreement_on_all_nine_a1_plans():
    from scripts.build.fresh.prompt import extract_plan_citations
    from scripts.curriculum.validate.validate import _word_ids_in_plan

    directory = Path(__file__).parent / "fixtures/retired_plans"
    slugs = (
        "introduction-to-ukrainian", "sounds-letters-and-hello", "who-am-i", "my-family", "reading-ukrainian",
        "first-conversations", "checkpoint-first-contact", "things-have-gender", "special-signs",
    )
    # Exercise all nine distinct legacy layouts using only the pinned retirement fixtures.
    with ZipFile(directory / "retired-plans.zip") as archive:
        plans = {Path(key).name.split(".")[0]: archive.read(key) for key in archive.namelist() if key.count(".") == 2}
    assert set(plans) == set(slugs)
    for slug in slugs:
        plan = yaml.safe_load(plans[slug])
        expected = set()
        for lesson in plan["lessons"]:
            n = lesson["n"]
            vocabulary = lesson["inventory"]["vocabulary"]
            legacy_validator = {
                (n, None, record["evidence"]) for tier in ("core", "incidental") for record in vocabulary[tier]
            }
            legacy_validator.update((n, None, value) for value in vocabulary["recycled"])
            legacy_validator.update((n, None, value) for value in (lesson.get("practice") or {}).get("stress", []))
            dialogue = lesson.get("dialogue") or {}
            legacy_validator.update(
                (n, None, row["evidence"]) for key in ("speakers", "places")
                for row in dialogue.get(key) or [] if "evidence" in row
            )
            for step in lesson["steps"]:
                legacy_validator.update(
                    (n, step["id"], value) for key in ("introduces", "uses")
                    for value in (step.get(key) or {}).get("vocabulary", [])
                )
                if "paradigm" in step:
                    legacy_validator.add((n, step["id"], step["paradigm"]["word"]))
            expected.update(identity for _, _, identity in legacy_validator)
            expected.update(identity for identity in extract_plan_citations(lesson) if identity.startswith("W-"))
            assert legacy_validator <= set(_word_ids_in_plan(plan))
        assert {identity for _, _, identity in _word_ids_in_plan(plan)} == expected


def _activity_overlap_case() -> Case:
    return Case(
        "activity_in_step_and_consolidation",
        mutate=_mutate(lambda p, pk, w: _consolidation_add(p, "a1")),
        expected=frozenset({codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION}),
    )


def test_activity_in_step_and_consolidation_fails_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: an activity placed in both a step's practice and consolidation passes plan validation."""
    from scripts.curriculum.validate import validate as validate_mod

    plan, pack, words = build_base()
    _consolidation_add(plan, "a1")
    world = write_world(tmp_path / "unpinned", plan, pack, words)

    report = validate_plan(LEVEL, SLUG, plan_path=world.plan_path)
    assert not report.ok, report.render_text()
    assert {o.code for o in report.failures} == {codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION}, report.render_text()
    assert len(report.failures) == 1
    failure = report.failures[0]
    assert failure.lesson == 1
    assert failure.step == "s1"
    assert "lesson 1" in failure.message
    assert "s1" in failure.message
    assert "a1" in failure.message

    # Exact-digest legacy pin: non-provisional reports not_checked, while --provisional-pack and any byte edit fail closed.
    exact_digest = hashlib.sha256(world.plan_path.read_bytes()).hexdigest()
    monkeypatch.setitem(validate_mod._LEGACY_OVERLAP_PROMOTED_PINS, (LEVEL, SLUG), exact_digest)

    pinned_report = validate_plan(LEVEL, SLUG, plan_path=world.plan_path)
    assert pinned_report.ok, pinned_report.render_text()
    pinned_nc = [o for o in pinned_report.not_checked if o.code == codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION]
    assert len(pinned_nc) == 1
    assert pinned_nc[0].lesson == 1 and pinned_nc[0].step == "s1" and "a1" in pinned_nc[0].message

    provisional_report = validate_plan(LEVEL, SLUG, plan_path=world.plan_path, provisional_pack=True)
    assert not provisional_report.ok, provisional_report.render_text()
    assert codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION in {o.code for o in provisional_report.failures}

    edited_bytes = world.plan_path.read_bytes() + b"\n"
    edited_report = validate_plan(LEVEL, SLUG, plan_path=world.plan_path, plan_bytes=edited_bytes)
    assert not edited_report.ok, edited_report.render_text()
    assert codes.ACTIVITY_IN_STEP_AND_CONSOLIDATION in {o.code for o in edited_report.failures}
