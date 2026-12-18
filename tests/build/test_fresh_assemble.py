from __future__ import annotations

import html
import json
import re
from contextlib import nullcontext
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import jsonschema
import pytest
import yaml

from scripts.build.fresh.assemble import (
    ACTIVITY_NOT_FOUND,
    DRAFT_STATUS_NOT_OK,
    PRIOR_PLANS_MISSING,
    AssemblerError,
    _render_urok_markdown,
    apply_stress,
    apply_stress_to_activities,
    assemble_expanded_document,
    assemble_lesson,
    build_resursy_entries,
    build_resursy_tab,
    build_slovnyk_tab,
    check_5_assembly,
    check_9_stress_and_render,
    get_expanded_validator,
)
from scripts.build.fresh.draft_schema import draft_validator
from scripts.curriculum.evidence import lesson_lock
from scripts.curriculum.learner_state.immersion import compute_lesson_immersion_band

pytestmark = pytest.mark.reads_content

REPO_ROOT = Path(__file__).resolve().parents[2]


EXPANDED_SCHEMA_PATH = REPO_ROOT / "schemas" / "lesson-expanded-v1.schema.json"
PACK_SCHEMA_PATH = REPO_ROOT / "schemas" / "evidence-pack-v1.schema.json"
WORDS_SCHEMA_PATH = REPO_ROOT / "schemas" / "evidence-words-v1.schema.json"
PLAN_SCHEMA_PATH = REPO_ROOT / "schemas" / "module-plan-v2.schema.json"

_PACK_VALIDATOR = jsonschema.Draft202012Validator(json.loads(PACK_SCHEMA_PATH.read_text(encoding="utf-8")))
_WORDS_VALIDATOR = jsonschema.Draft202012Validator(json.loads(WORDS_SCHEMA_PATH.read_text(encoding="utf-8")))
_PLAN_VALIDATOR = jsonschema.Draft202012Validator(json.loads(PLAN_SCHEMA_PATH.read_text(encoding="utf-8")))
_EXPANDED_VALIDATOR = jsonschema.Draft202012Validator(json.loads(EXPANDED_SCHEMA_PATH.read_text(encoding="utf-8")))


def validate_fixture_pack(pack: dict[str, Any]) -> None:
    _PACK_VALIDATOR.validate(pack)


def validate_fixture_words(words_store: dict[str, Any]) -> None:
    _WORDS_VALIDATOR.validate(words_store)


def validate_fixture_plan(plan: dict[str, Any]) -> None:
    _PLAN_VALIDATOR.validate(plan)


def validate_fixture_draft(draft: dict[str, Any], level: str = "a1") -> None:
    validator = draft_validator(level)
    validator.validate(draft)


@pytest.mark.parametrize(
    ("text", "stressed", "expected"),
    [
        ("Привіт", "приві́т", "Приві́т"),
        ("ПРИВІТ", "приві́т", "ПРИВІ́Т"),
        ("привіт", "приві́т", "приві́т"),
        ("Добрий день", "до́брий день", "До́брий день"),
        ("ДоБрИй ДеНь", "до́брий день", "До́БрИй ДеНь"),
        ("Ab’cd", "ab'ćd", "Ab’ćd"),
        ("Ab‑cd", "ab-ćd", "Ab‑ćd"),
    ],
)
def test_apply_stress_preserves_each_writer_character(text, stressed, expected):
    prefix = "Say " if text[0].islower() else ""
    expanded = {"lesson": {}, "units": [{"text": prefix + text + "!"}]}
    stream = {"tokens": [{"unit_index": 0, "offset": len(prefix), "token": text, "selected": {"stressed": stressed}}]}
    result = apply_stress(expanded, stream)
    assert result["units"][0]["text"] == prefix + expected + "!"
    assert expanded["units"][0]["text"] == prefix + text + "!"


def test_apply_stress_multiword_chunk_with_separate_receipt_tokens():
    expanded = {"units": [{"text": "Добрий день!"}]}
    stream = {"tokens": [
        {"unit_index": 0, "offset": 0, "token": "Добрий", "selected": {"stressed": "до́брий"}},
        {"unit_index": 0, "offset": 7, "token": "день", "selected": {"stressed": "день"}},
    ]}
    assert apply_stress(expanded, stream)["units"][0]["text"] == "До́брий день!"


def test_apply_stress_refuses_a_different_surface():
    expanded = {"units": [{"text": "Привіт"}]}
    stream = {"tokens": [{"unit_index": 0, "offset": 0, "token": "Привіт", "selected": {"stressed": "віта́ю"}}]}
    with pytest.raises(AssemblerError, match="stress_surface_mismatch"):
        apply_stress(expanded, stream)


# --- Canonical Schema-Valid Fixture Builders ---


def seed_publication_registry(root: Path, registry: dict[str, Any] | None = None) -> None:
    """Give a synthetic build root its own source registry and owned-rights overlay.

    Publication checks read both from the build root (#13494 item e), so a synthetic root
    carries copies of this checkout's files (``registry`` replaces the source registry).
    """
    from scripts.curriculum.evidence import publication

    for name, source in (
        (publication.REGISTRY_FILE, publication.REGISTRY_PATH),
        (publication.OWNED_RIGHTS_FILE, publication.OWNED_RIGHTS_PATH),
    ):
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_bytes(source.read_bytes())
    if registry is not None:
        (root / publication.REGISTRY_FILE).write_text(
            yaml.safe_dump({"sources": registry}, allow_unicode=True), encoding="utf-8"
        )


def make_pack(
    *,
    texts: list[dict[str, Any]] | None = None,
    examples: list[dict[str, Any]] | None = None,
    videos: list[dict[str, Any]] | None = None,
    module: str = "a1/sample-slug",
) -> dict[str, Any]:
    pack = {
        "evidence_schema": 1,
        "module": module,
        "built_with": {
            "mcp_commit": "0" * 40,
            "sources_db": "0" * 64,
            "vesum": "0" * 64,
            "trie": "0" * 64,
            "ulif_forms": "0" * 64,
            "standard_sha256": "0" * 64,
        },
        "texts": texts or [],
        "exercises": [],
        "examples": examples or [],
        "errors": [],
        "notes": [],
        "videos": videos or [],
        "standard": [],
        "unsupported": [],
    }
    validate_fixture_pack(pack)
    return pack


def make_text_record(
    number: int,
    quote: str,
    *,
    author: str = "Shevchenko",
    work: str = "Kobzar",
    year: int = 1840,
    page: int = 10,
) -> dict[str, Any]:
    return {
        "id": f"T-{number}",
        "source": {
            "kind": "textbook",
            "file": "1-klas-bukvar-zaharijchuk-2025-1",
            "grade": 1,
            "author": author,
            "section_id": 1,
            "page": page,
            "chunk_id": number,
        },
        "quote": quote,
        "sha256": "0" * 64,
        "supports": "concept",
    }


def make_example_record(
    number: int,
    text: str,
    translation_en: str,
    *,
    words: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "id": f"EX-{number}",
        "source": {
            "kind": "textbook",
            "file": "tb.txt",
            "grade": 1,
            "author": "Author",
            "section_id": 1,
            "page": 1,
            "chunk_id": number,
        },
        "text": text,
        "translation_en": translation_en,
        "sha256": "0" * 64,
        "sentence_ref": {"words": words or ["W-1"]},
    }


def make_video_record(
    number: int,
    url: str,
    channel: str,
    use: str = "Watch the video",
) -> dict[str, Any]:
    return {
        "id": f"V-{number}",
        "url": url,
        "channel": channel,
        "use": use,
        "checked": None,
    }


def make_words_store(
    *,
    words: list[dict[str, Any]] | None = None,
    level: str = "a1",
) -> dict[str, Any]:
    ws = {
        "evidence_schema": 1,
        "level": level,
        "built_with": {
            "mcp_commit": "0" * 40,
            "sources_db": "0" * 64,
            "vesum": "0" * 64,
            "trie": "0" * 64,
            "ulif_forms": "0" * 64,
            "russian_patterns": "0" * 64,
            "built_at": "2026-01-01T00:00:00Z",
        },
        "words": words or [],
    }
    validate_fixture_words(ws)
    return ws


def make_word_record(
    number: int,
    lemma: str,
    pos: str = "noun",
    *,
    forms: list[dict[str, Any]] | None = None,
    gloss_en: str | None = None,
    sense_gloss: str | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "id": f"W-{number}",
        "lemma": lemma,
        "pos": pos,
        "entry": {"source": "vesum", "entry_id": 900000 + number},
        "ulif": "pending",
        "forms": forms
        or [
            {
                "form": lemma,
                "tags": f"{pos}:inanim:m:v_naz",
                "stress_source": "ulif",
                "markers": [],
                "learner": True,
                "stressed": lemma,
            }
        ],
    }
    if gloss_en is not None:
        rec["gloss_en"] = gloss_en
        rec["gloss_source"] = {"table": "dmklinger_uk_en", "id": number}
    if sense_gloss is not None:
        rec["sense_gloss"] = sense_gloss
    return rec


def make_plan_lesson(
    n: int,
    steps: list[dict[str, Any]],
    *,
    core_words: list[dict[str, Any]] | None = None,
    incidental_words: list[dict[str, Any]] | None = None,
    videos: list[dict[str, Any]] | None = None,
    activities: list[dict[str, Any]] | None = None,
    job: str = "Greet people",
    rationale: str = "Introductory lesson",
) -> dict[str, Any]:
    core = []
    for w in core_words or []:
        tags = [f["tags"] for f in w.get("forms", [])]
        core.append({"lemma": w["lemma"], "evidence": w["id"], "forms": tags})
    incidental = []
    for w in incidental_words or []:
        incidental.append({"lemma": w["lemma"], "evidence": w["id"]})

    return {
        "n": n,
        "slug": f"lesson-{n}",
        "title": f"Lesson {n}",
        "kind": "teach",
        "job": job,
        "rationale": rationale,
        "word_target": 10,
        "inventory": {
            "vocabulary": {
                "core": core,
                "incidental": incidental,
                "recycled": [],
            }
        },
        "steps": steps,
        "activities": activities or [],
        "videos": videos or [],
    }


def make_plan(
    *,
    lessons: list[dict[str, Any]] | None = None,
    module: str = "sample-slug",
    level: str = "a1",
    arc_position: int = 1,
) -> dict[str, Any]:
    plan = {
        "plan_schema": 2,
        "module": module,
        "level": level,
        "sequence": 1,
        "slug": module,
        "version": 1,
        "title": "Sample Title",
        "arc_ref": {"level": level, "position": arc_position},
        "evidence_ref": {"path": f"curriculum/l2-uk-en/evidence/{level}/{module}.yaml", "sha256": "0" * 64},
        "lessons": lessons or [],
    }
    validate_fixture_plan(plan)
    return plan


def make_draft(
    *,
    steps: list[dict[str, Any]] | None = None,
    activities: list[dict[str, Any]] | None = None,
    consolidation: dict[str, Any] | None = None,
    dialogue: dict[str, Any] | None = None,
    module: str = "a1/sample-slug",
    n: int = 1,
    lesson_lock_entry_sha256: str = "0" * 64,
    status: str = "ok",
    gaps: list[dict[str, Any]] | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    draft: dict[str, Any] = {
        "draft_schema": 1,
        "lesson": {"module": module, "n": n},
        "inputs": {
            "plan_sha256": "0" * 64,
            "pack_lock": "0" * 64,
            "words_lock": "0" * 64,
            "lesson_lock_entry_sha256": lesson_lock_entry_sha256,
            "learner_state_sha256": "0" * 64,
            "style_card_sha256": "0" * 64,
        },
        "status": status,
        "steps": steps or [],
        "consolidation": consolidation or {"activities": []},
        "activities": activities or [],
        "gaps": gaps or [],
    }
    if dialogue is not None:
        draft["dialogue"] = dialogue
    if validate:
        validate_fixture_draft(draft)
    return draft


# --- Tests ---


def test_new_feedback_strings_are_resolver_units_and_reach_page_props() -> None:
    """Every new learner string stays visible to resolver, stress and page checks."""
    from scripts.build.fresh.assemble import component_props_from_jsx, page_field_text
    from scripts.yaml_activities import ActivityParser

    activities = [
        {
            "id": "quiz1",
            "instruction": "Choose",
            "items": [
                {
                    "question": "Which?",
                    "options": ["A", "B"],
                    "correct": 0,
                    "option_why": ["A works", "B misses"],
                    "explanation": "Because A",
                }
            ],
        },
        {
            "id": "group1",
            "instruction": "Sort",
            "grouping_feature": "Case",
            "groups": [
                {"name": "First", "value": "Nom", "items": [{"text": "A", "record": "W-1", "why": "First reason"}]},
                {"name": "Second", "value": "Acc", "items": [{"text": "B", "record": "W-2", "why": "Second reason"}]},
            ],
        },
        {
            "id": "match1",
            "instruction": "Match",
            "left_role": "question",
            "right_role": "answer",
            "pairs": [
                {"left": "A?", "right": "A!", "why": "Pair one"},
                {"left": "B?", "right": "B!", "why": "Pair two"},
            ],
        },
        {
            "id": "order1",
            "instruction": "Order",
            "items": ["A", "B"],
            "correct_order": [0, 1],
            "explanation": "Order reason",
        },
    ]
    types = {"quiz1": "quiz", "group1": "group-sort", "match1": "match-up", "order1": "order"}
    plan = {
        "arc_ref": {"level": "a1", "position": 1},
        "lessons": [{"n": 1, "steps": [], "activities": [{"id": aid, "type": kind} for aid, kind in types.items()]}],
    }
    draft = {"status": "ok", "steps": [], "activities": activities}
    expanded, provenance = assemble_expanded_document(draft, plan, {}, {}, "a1", "sample", 1)
    expected = {
        ("quiz1", 0, "option_why_0"): "A works",
        ("quiz1", 0, "option_why_1"): "B misses",
        ("group1", None, "entry_why_0_0"): "First reason",
        ("group1", None, "entry_why_1_0"): "Second reason",
        ("match1", None, "pair_why_0"): "Pair one",
        ("match1", None, "pair_why_1"): "Pair two",
        ("order1", None, "explanation"): "Order reason",
    }
    found = {(u["activity"], u["item"], u["block"]): u["text"] for u in expanded["units"]}
    assert expected.items() <= found.items()
    assert {key: value for key, value in found.items() if key in expected} == expected
    for span in provenance["spans"]:
        if (span["activity"], span["item"], span["block"]) in expected:
            assert span["source"] == "writer_prose"
            assert span["role"] == "instruction"

    stressed, pieces = apply_stress_to_activities(activities, expanded, lambda text: text, activity_types=types)
    assert len(pieces) == len(expanded["units"])
    parser = ActivityParser()
    for act in stressed:
        act_type = types[act["id"]]
        props = component_props_from_jsx(parser._activity_to_mdx(parser._parse_activity({**act, "type": act_type})))
        for (aid, item, block), value in expected.items():
            if aid == act["id"]:
                assert page_field_text(act_type, props, item, block) == value


def test_stress_pass_prints_record_bound_matchup_sides_with_their_record_stress(tmp_path, monkeypatch) -> None:
    """Defect class: the assembler stress pass skips record-bound MatchUp sides.

    A side bound by `left_record` must reach the page with its record's verified stress, as a
    record unit the reviewer can cite; the unbound gloss side stays as the writer typed it.

    Defect class: a record print keeps the word store's U+0027 inside a Ukrainian word. The gloss
    placeholder, the paradigm cell, the bound side, the `option_records` option, the GroupSort entry
    and a choice's appended prompt form print U+2019; the expanded text that word lookup reads and
    the writer's own prompt span keep the stored spelling.
    """
    from types import SimpleNamespace

    from scripts.build.fresh.assemble import component_props_from_jsx

    forms = [{"form": "добрий", "tags": "adj:m:v_naz", "stress_source": "ulif", "markers": [], "learner": True,
              "stressed": "до́брий"}]
    words = make_words_store(words=[
        make_word_record(1, "добрий", pos="adj", forms=forms, gloss_en="good"), make_word_record(2, "день"),
        make_word_record(3, "м'яч", gloss_en="ball"),
    ])
    plan = make_plan(lessons=[make_plan_lesson(
        1, [{"id": "s1", "kind": "teach", "practice": ["a1", "a2", "a3", "a4"],
             "paradigm": {"id": "P-1", "word": "W-3", "forms": ["noun:inanim:m:v_naz"]}}],
        core_words=words["words"],
        activities=[
            {"id": "a1", "type": "match-up", "placement": "inline", "focus": "Match"},
            {"id": "a2", "type": "quiz", "placement": "inline", "focus": "Choose"},
            {"id": "a3", "type": "group-sort", "placement": "inline", "focus": "Sort"},
            {"id": "a4", "type": "quiz", "placement": "inline", "focus": "Count", "item_kinds": [
                {"kind": "feature", "options_from": "syllable-counts", "target_record": "W-3"},
            ]},
        ],
    )])
    draft = make_draft(steps=[{"id": "s1", "blocks": [
        {"kind": "prose", "text": "Read {{gloss:W-3}}.", "explains": ["W-3"]},
        {"kind": "paradigm", "ref": "P-1"},
        *({"kind": "activity", "ref": ref} for ref in ("a1", "a2", "a3", "a4")),
    ]}], activities=[{
        "id": "a1", "instruction": "Match each word to its meaning.", "left_role": "form", "right_role": "gloss",
        "pairs": [
            {"left": "добрий", "left_record": "W-1", "right": "good", "why": "Same record."},
            {"left": "день", "left_record": "W-2", "right": "day", "why": "Same record."},
            {"left": "м'яч", "left_record": "W-3", "right": "ball", "why": "Same record."},
        ],
    }, {
        "id": "a2", "instruction": "Choose the toy.", "items": [{
            "question": "Which is a toy?", "options": ["м'яч", "день"], "option_records": ["W-3", "W-2"],
            "correct": 0, "explanation": "A ball is a toy.",
        }],
    }, {
        "id": "a3", "instruction": "Sort the words.", "grouping_feature": "Number", "groups": [
            {"name": "Toy", "items": [{"text": "м'яч", "record": "W-3", "why": "A toy."}]},
            {"name": "Time", "items": [{"text": "день", "record": "W-2", "why": "A time."}]},
        ],
    }, {
        "id": "a4", "instruction": "Count the beats.", "items": [{
            "kind": "feature", "options_from": "syllable-counts", "question": "Say {{uk:м'яч}}, then count:",
            "option_why": ["One vowel.", "There is one vowel."], "explanation": "Count the vowels.",
        }],
    }])
    monkeypatch.setattr("scripts.build.fresh.assemble.planned_state", lambda *args, **kwargs: SimpleNamespace(
        cumulative_core_count=0, waiver=None,
    ))
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(lesson_lock, "compute_lesson_lock", lambda *args, **kwargs: {
        "lessons": [{"n": 1, "entry_sha256": "0" * 64}],
    })
    expanded, provenance = assemble_expanded_document(draft, plan, make_pack(), words, "a1", "sample-slug", 1)
    sides = [(s["block"], s["source"], s["ref"], s["record_kind"]) for s in provenance["spans"]
             if s["activity"] == "a1" and s["block"].startswith("pair_l_")]
    assert sides == [(f"pair_l_{i}", "record", f"W-{i + 1}", "word") for i in range(3)]
    assert [unit["text"] for unit in expanded["units"] if unit["block"] == "pair_l_2"] == ["м'яч"]

    result = check_9_stress_and_render(
        expanded, draft, plan, make_pack(), words, {"tokens": []}, "a1", "sample-slug", 1,
        repo_root=tmp_path, provenance_doc=provenance,
    )
    assert result.passed, result.to_dict()
    [jsx] = re.findall(r"<MatchUp[^\n]*", result.artifacts["mdx"])
    pairs = component_props_from_jsx(jsx)["pairs"]
    assert [(pair["left"], pair["right"]) for pair in pairs] == [("до́брий", "good"), ("день", "day"), ("м’яч", "ball")]
    page = html.unescape(result.artifacts["mdx"])
    assert "Read м’яч (ball)." in page, "a gloss placeholder prints U+0027 inside a Ukrainian word"
    assert "| м’яч |" in page
    quiz, counted = (component_props_from_jsx(line)["questions"][0]
                     for line in re.findall(r"<Quiz[^\n]*", result.artifacts["mdx"]))
    assert [option["text"] for option in quiz["options"]] == ["м’яч", "день"]
    [sort] = re.findall(r"<GroupSort[^\n]*", result.artifacts["mdx"])
    assert "м’яч" in html.unescape(sort)
    assert counted["question"] == "Say м'яч, then count: м’яч"  # only the appended record form changes
    assert page.count("м'яч") == page.count("Say м'яч, then count:")


def test_adapted_untaught_letter_in_a_bound_matchup_side_is_the_writers_to_redo(tmp_path, monkeypatch) -> None:
    """Defect class: review blame assigns a writer pairing error to the word store.

    In an adapted A1 build the writer picks which record form a bound MatchUp side prints, so a side
    that prints a not-yet-taught letter fails check 9 on the writer layer, not the word store's.
    """
    from types import SimpleNamespace

    from scripts.build.fresh.adapt import INPUT_HASH, UNTAUGHT_LETTER

    words = make_words_store(words=[make_word_record(1, "добрий", pos="adj"), make_word_record(2, "день")])
    plan = make_plan(lessons=[make_plan_lesson(
        1, [{"id": "s1", "kind": "teach", "practice": ["a1"]}],
        activities=[{"id": "a1", "type": "match-up", "placement": "inline", "focus": "Match"}],
    )])
    draft = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "activity", "ref": "a1"}]}], activities=[{
        "id": "a1", "instruction": "Match each word to its meaning.", "left_role": "form", "right_role": "gloss",
        "pairs": [
            {"left": "день", "left_record": "W-2", "right": "day", "why": "Same record."},
            {"left": "добрий", "left_record": "W-1", "right": "good", "why": "Same record."},
        ],
    }])
    draft["inputs"][INPUT_HASH] = "0" * 64
    # The learner knows every letter of both sides except «й».
    monkeypatch.setattr("scripts.build.fresh.assemble.planned_state", lambda *args, **kwargs: SimpleNamespace(
        cumulative_core_count=0, waiver=None, letters=list("добриень"),
    ))
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(lesson_lock, "compute_lesson_lock", lambda *args, **kwargs: {
        "lessons": [{"n": 1, "entry_sha256": "0" * 64}],
    })
    expanded, provenance = assemble_expanded_document(draft, plan, make_pack(), words, "a1", "sample-slug", 1)
    result = check_9_stress_and_render(
        expanded, draft, plan, make_pack(), words, {"tokens": []}, "a1", "sample-slug", 1,
        repo_root=tmp_path, provenance_doc=provenance,
    )
    assert (result.passed, result.code, result.layer, result.activity, result.token) == (
        False, UNTAUGHT_LETTER, "writer", "a1", "добрий",
    ), result.to_dict()


def test_every_visible_activity_text_has_a_citable_unit(tmp_path, monkeypatch) -> None:
    """A reviewer cannot cite learner-visible activity text at its true location."""
    from types import SimpleNamespace

    from scripts.build.fresh.assemble import component_props_from_jsx
    from scripts.curriculum.resolver.classify import classify_unit
    from scripts.curriculum.resolver.inputs import Allowlist, ExpandedDocument
    from scripts.review.validate.validate import _Check, _check_locations, _units, tab_bodies

    plan = make_plan(lessons=[make_plan_lesson(
        1, [{"id": "s1", "kind": "teach", "practice": ["a1", "a2"]}],
        activities=[
            {"id": "a1", "type": "observe", "placement": "inline", "focus": "Watch"},
            {"id": "a2", "type": "letter-grid", "placement": "inline", "focus": "Compare"},
            {"id": "a3", "type": "quiz", "placement": "workbook", "focus": "Choose"},
        ],
    )])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "activity", "ref": ref} for ref in ("a1", "a2")]}],
        activities=[
            {"id": "a1", "instruction": "Compare both rows.", "examples": ["Row one", "А"],
             "prompt": "What changed?"},
            {"id": "a2", "instruction": "Copy both shapes.", "letters": [{"upper": "А", "lower": "а"}]},
            {"id": "a3", "instruction": "Choose the first row.",
             "items": [{"question": "Which row comes first?", "options": ["Row one", "Row two"], "correct": 0,
                        "explanation": "The rows are numbered."}]},
        ],
    )
    pack, words = make_pack(), make_words_store()
    monkeypatch.setattr("scripts.build.fresh.assemble.planned_state", lambda *args, **kwargs: SimpleNamespace(
        cumulative_core_count=0, waiver=None,
    ))
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(lesson_lock, "compute_lesson_lock", lambda *args, **kwargs: {
        "lessons": [{"n": 1, "entry_sha256": "0" * 64}],
    })
    expanded, provenance = assemble_expanded_document(draft, plan, pack, words, "a1", "sample-slug", 1)
    [example] = [
        unit for unit in ExpandedDocument.from_data(expanded).units
        if unit.activity == "a1" and unit.text == "А"
    ]
    [classified] = classify_unit(example, Allowlist.from_records([]))
    assert classified.needs_lookup
    result = check_9_stress_and_render(
        expanded, draft, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
        repo_root=tmp_path, provenance_doc=provenance,
    )
    assert result.passed, result.to_dict()
    bodies = tab_bodies(result.artifacts["mdx"])
    units = _units(expanded)

    def props_at(tab, component):
        [jsx] = [line for line in bodies[tab][0].splitlines() if line.startswith(f"<{component} ")]
        return component_props_from_jsx(jsx)

    def check(tab, activity, quote, **fields):
        validation = _Check()
        _check_locations(
            validation, {"locations": [{"tab": tab, "activity": activity, "quote": quote, **fields}]},
            units, kind="lesson", rendered={},
        )
        return [rejection.code for rejection in validation.rejections]

    observe = props_at("urok", "Observe")
    assert [observe["instruction"], observe["prompt"], *observe["examples"]] == [
        "Compare both rows.", "What changed?", "Row one", "А",
    ]
    for text in [observe["instruction"], observe["prompt"], *observe["examples"]]:
        assert check("urok", "a1", text) == []
    grid = props_at("urok", "LetterGrid")
    assert grid["letters"] == [{"upper": "А", "lower": "а"}]
    for text in [grid["instruction"], *grid["letters"][0].values()]:
        assert check("urok", "a2", text) == []
    quiz = props_at("vpravy", "Quiz")
    assert check("vpravy", "a3", quiz["instruction"]) == []
    [item] = quiz["questions"]
    for text in [item["question"], item["explanation"], *(option["text"] for option in item["options"])]:
        assert check("vpravy", "a3", text, item=0) == []
        assert check("vpravy", "a3", text) == ["quote_not_in_unit"]
    assert check("vpravy", "a1", observe["prompt"]) == ["location_not_in_lesson"]
    assert check("urok", "a1", observe["prompt"], item=0) == ["location_not_in_lesson"]
    assert check("vpravy", "a3", "Choose the last row.") == ["quote_not_in_unit"]


def test_combining_accent_fails_expanded_schema_and_check_5():
    """A combining accent in the expanded document is a bug that fails schema validation and check 5."""
    doc_with_accent = {
        "expanded_schema": 1,
        "lesson": {"level": "a1", "slug": "test-slug", "n": 1},
        "units": [
            {
                "tab": "urok",
                "step": "s1",
                "activity": None,
                "item": None,
                "block": 0,
                "role": "narration",
                "text": "Украї\u0301на",  # combining acute
            }
        ],
    }

    errors = list(_EXPANDED_VALIDATOR.iter_errors(doc_with_accent))
    assert len(errors) > 0

    w1 = make_word_record(1, "слово")
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Intro",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(
        module="test-slug",
        lessons=[make_plan_lesson(1, [step], core_words=[w1])],
    )
    draft_step = {
        "id": "s1",
        "blocks": [{"kind": "prose", "text": "Украї\u0301на with accent", "explains": ["W-1"]}],
    }
    draft = {
        "draft_schema": 1,
        "lesson": {"module": "a1/test-slug", "n": 1},
        "inputs": {
            "plan_sha256": "0" * 64,
            "pack_lock": "0" * 64,
            "words_lock": "0" * 64,
            "lesson_lock_entry_sha256": "0" * 64,
            "learner_state_sha256": "0" * 64,
            "style_card_sha256": "0" * 64,
        },
        "status": "ok",
        "steps": [draft_step],
        "consolidation": {"activities": []},
        "activities": [],
        "gaps": [],
    }
    pack = make_pack(module="a1/test-slug")
    words_store = make_words_store(words=[w1])

    res = check_5_assembly(draft, plan, pack, words_store, "a1", "test-slug", 1)
    assert res.passed is False
    assert "combining accent" in (res.reason or "") or "schema validation" in (res.reason or "")


def test_step_ids_on_units_in_expanded_document():
    """Every unit carries step (the plan step id, or null for tabs/blocks without steps)."""
    w1 = make_word_record(1, "слово", gloss_en="word")
    w2 = make_word_record(2, "мова", gloss_en="language")
    words_store = make_words_store(words=[w1, w2])

    t1 = make_text_record(1, "Цитата")
    ex1 = make_example_record(1, "Приклад", "Example", words=["W-1"])
    v1 = make_video_record(1, "https://youtube.com/watch?v=123", "LearnUA", use="Alphabet song")
    pack = make_pack(texts=[t1], examples=[ex1], videos=[v1])

    plan_steps = [
        {
            "id": "s1",
            "kind": "teach",
            "teach": "Intro",
            "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
            "uses": {"grammar": [], "vocabulary": []},
            "evidence": ["T-1", "EX-1", "V-1"],
            "practice": ["a1"],
        },
        {
            "id": "s2",
            "kind": "teach",
            "teach": "Exchange",
            "introduces": {"letters": [], "grammar": [], "vocabulary": []},
            "uses": {"grammar": [], "vocabulary": ["W-1"]},
            "evidence": [],
            "practice": [],
        },
    ]
    plan_videos = [{"evidence": "V-1", "use": "Watch the alphabet song"}]
    plan_activities = [{"id": "a1", "type": "quiz", "placement": "inline", "focus": "Quiz"}]
    lesson = make_plan_lesson(
        1,
        plan_steps,
        core_words=[w1],
        incidental_words=[w2],
        videos=plan_videos,
        activities=plan_activities,
    )
    plan = make_plan(lessons=[lesson])

    draft_steps = [
        {
            "id": "s1",
            "lead_in": "Welcome",
            "blocks": [
                {"kind": "prose", "text": "First explanation", "explains": ["W-1"]},
                {"kind": "example", "ref": "EX-1"},
                {"kind": "quote", "ref": "T-1"},
                {"kind": "video", "ref": "V-1"},
            ],
        },
        {
            "id": "s2",
            "blocks": [
                {"kind": "prose", "text": "Second explanation", "explains": ["W-1"]},
                {"kind": "dialogue"},
            ],
        },
    ]
    draft_dialogue = {
        "lines": [{"speaker": "SpeakerA", "text": "Привіт"}],
        "translation_en": ["Hello"],
    }
    draft_activities = [
        {
            "id": "a1",
            "instruction": "Answer question",
            "items": [
                {
                    "question": "Question 1",
                    "options": ["Opt 1", "Opt 2"],
                    "correct": 0,
                    "explanation": "Opt 1 explanation",
                }
            ],
        }
    ]
    draft = make_draft(
        steps=draft_steps,
        activities=draft_activities,
        dialogue=draft_dialogue,
    )

    exp_doc, _prov_doc = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)

    assert exp_doc["expanded_schema"] == 1
    units = exp_doc["units"]
    assert len(units) > 0

    # Step propagation: s1 units carry step="s1"
    s1_units = [u for u in units if u.get("step") == "s1"]
    assert len(s1_units) >= 4  # lead_in, prose, example, quote, video

    # Step propagation: s2 units carry step="s2"
    s2_units = [u for u in units if u.get("step") == "s2"]
    assert len(s2_units) >= 2  # prose, dialogue line

    # Slovnyk and Resursy units have step = None
    slovnyk_units = [u for u in units if u.get("tab") == "slovnyk"]
    assert len(slovnyk_units) >= 2
    for u in slovnyk_units:
        assert u.get("step") is None

    text_resources = [u for u in units if u.get("tab") == "resursy" and u.get("block") == "res_T-1"]
    assert [u["text"] for u in text_resources] == ["Захарійчук, «Українська мова. Буквар», 1 клас, ч. 1, 2025, с. 8"]

    # Activity unit associated with step s1
    act_units = [u for u in units if u.get("activity") == "a1"]
    assert len(act_units) >= 1
    for u in act_units:
        assert u.get("step") == "s1"

    errors = list(get_expanded_validator().iter_errors(exp_doc))
    assert len(errors) == 0


def test_build_slovnyk_and_resursy_tabs(monkeypatch):
    """Verify build_slovnyk_tab and build_resursy_tab structure and content."""
    monkeypatch.setattr("scripts.build.fresh.assemble.atlas_href_for", lambda lemma, **_sense: f"/lexicon/{lemma}/")
    w1_forms = [
        {
            "form": "добрий",
            "tags": "adj:m:v_naz",
            "stress_source": "ulif",
            "markers": [],
            "learner": True,
            "stressed": "до́брий",
        },
        {
            "form": "доброго",
            "tags": "adj:m:v_rod",
            "stress_source": "ulif",
            "markers": [],
            "learner": True,
            "stressed": "до́брого",
        },
    ]
    w1 = make_word_record(1, "добрий", pos="adj", forms=w1_forms, gloss_en="good")

    w2_forms = [
        {
            "form": "день",
            "tags": "noun:inanim:m:v_naz",
            "stress_source": "ulif",
            "markers": [],
            "learner": True,
            "stressed": "де́нь",
        }
    ]
    w2 = make_word_record(2, "день", pos="noun", forms=w2_forms, gloss_en="day", sense_gloss="unchecked")
    words_store = make_words_store(words=[w1, w2])

    t1 = make_text_record(1, "Цитата підручника", author="Shevchenko", work="Kobzar", year=1840, page=10)
    t_uncited = make_text_record(2, "Нецитована цитата")
    v1 = make_video_record(1, "https://youtube.com/watch?v=123", "LearnUA", use="Default use")
    v_uncited = make_video_record(2, "https://youtube.com/watch?v=999", "OtherUA")
    pack = make_pack(texts=[t1, t_uncited], videos=[v1, v_uncited])

    steps = [
        {
            "id": "s1",
            "kind": "teach",
            "teach": "Teach greetings",
            "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
            "uses": {"grammar": [], "vocabulary": []},
            "evidence": ["T-1"],
            "practice": [],
        }
    ]
    videos = [{"evidence": "V-1", "use": "Watch the alphabet song"}]
    lesson_plan = make_plan_lesson(1, steps, core_words=[w1], incidental_words=[w2], videos=videos)

    slovnyk = build_slovnyk_tab(lesson_plan, words_store)
    assert len(slovnyk) == 2
    assert slovnyk[0]["lemma"] == "до́брий"
    assert slovnyk[0]["translation"] == "good"
    assert slovnyk[0]["pos"] == "adj"
    assert "atlas_href" in slovnyk[0]
    assert slovnyk[0]["forms"] == ["до́брий", "до́брого"]

    assert slovnyk[1]["lemma"] == "де́нь"
    assert slovnyk[1]["translation"] == "day"
    assert slovnyk[1]["pos"] == "noun"

    resursy = build_resursy_tab(lesson_plan, pack)
    assert "books" in resursy
    assert len(resursy["books"]) == 1
    assert "source" not in resursy["books"][0]
    assert resursy["books"][0]["title"] == "Захарійчук, «Українська мова. Буквар», 1 клас, ч. 1, 2025, с. 8"

    assert "youtube" in resursy
    assert len(resursy["youtube"]) == 1
    assert resursy["youtube"][0]["channel"] == "LearnUA"
    assert resursy["youtube"][0]["description"] == ""
    assert "Watch the alphabet song" not in str(resursy)
    assert "Default use" not in str(resursy)


def test_whole_sentence_rendered_with_inline_markup():
    """Blocker 2: Reassemble all spans in order; 'Say {{uk:x}} when you greet a friend.' renders in full."""
    w1 = make_word_record(1, "привіт", gloss_en="hello")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Greetings",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1])])

    # Draft has a sentence with inline {{uk:...}} markup, plus a table and bilingual row
    draft_step = {
        "id": "s1",
        "blocks": [
            {
                "kind": "prose",
                "text": "Say {{uk:привіт}} when you greet a friend.",
                "explains": ["W-1"],
            },
            {
                "kind": "table",
                "rows": [["Header", "Column"], ["{{uk:привіт}}", "Greeting"]],
                "explains": ["W-1"],
            },
            {
                "kind": "bilingual",
                "uk": ["{{uk:привіт}}"],
                "en": ["hello"],
            },
        ],
    }
    draft = make_draft(steps=[draft_step])

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)

    # Unit 0 is prose span 0: 'Say '
    # Unit 1 is prose span 1: 'привіт'
    # Unit 2 is prose span 2: ' when you greet a friend.'
    prose_units = [u for u in exp_doc["units"] if u.get("tab") == "urok" and u.get("block") == 0]
    assert len(prose_units) == 3
    assert prose_units[0]["text"] == "Say "
    assert prose_units[1]["text"] == "привіт"
    assert prose_units[2]["text"] == " when you greet a friend."

    # Synthetic stream resolving Unit 1 to stressed 'приві́т'
    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [
                {
                    "unit_index": 1,
                    "offset": 0,
                    "token": "привіт",
                    "class": "resolved",
                    "selected": {"stressed": "приві́т", "record": "W-1"},
                }
            ],
            "failures": [],
        },
    )()

    stressed_doc = apply_stress(exp_doc, mock_stream)
    urok_md, unit_map = _render_urok_markdown(draft, stressed_doc, pack, words_store)
    rendered_by_unit = unit_map.texts()

    # Assert whole sentence is rendered, NOT truncated to ' when you greet a friend.'
    assert "Say приві́т when you greet a friend." in urok_md
    # The renderer reports its unit->output mapping: one rendered piece per consumed unit
    assert [rendered_by_unit[i] for i in range(3)] == ["Say ", "приві́т", " when you greet a friend."]

    # Assert table rendered with {{uk:...}} stripped
    assert "| Header | Column |" in urok_md
    assert "| привіт | Greeting |" in urok_md

    # Assert bilingual row rendered with {{uk:...}} stripped and no typed English chrome
    assert "| привіт | hello |" in urok_md
    assert "| --- | --- |" in urok_md


def test_activities_stress_applied_from_stream():
    """Blocker 2: Activities (Вправи) receive stress applied from resolver stream."""
    w1 = make_word_record(1, "слово", gloss_en="word")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": ["a1"],
    }
    plan_activities = [{"id": "a1", "type": "quiz", "placement": "inline", "focus": "Quiz"}]
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1], activities=plan_activities)])

    act_quiz = {
        "id": "a1",
        "instruction": "Say {{uk:слово}} please",
        "items": [
            {
                "question": "What is {{uk:слово}}?",
                "options": ["слово", "інше"],
                "correct": 0,
                "explanation": "Because {{gloss:W-1}} means word",
            }
        ],
    }
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "intro", "explains": ["W-1"]}]}],
        activities=[act_quiz],
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)

    # Find unit indices for activity instruction and question
    mock_tokens = []
    for idx, u in enumerate(exp_doc["units"]):
        if u.get("tab") == "vpravy" and u.get("text") == "слово":
            mock_tokens.append(
                {
                    "unit_index": idx,
                    "offset": 0,
                    "token": "слово",
                    "class": "resolved",
                    "selected": {"stressed": "сло́во", "record": "W-1"},
                }
            )

    mock_stream = type("MockStream", (), {"tokens": mock_tokens, "failures": []})()
    stressed_doc = apply_stress(exp_doc, mock_stream)

    def fake_replace_gloss(match: re.Match) -> str:
        return "word"

    stressed_acts, act_pieces = apply_stress_to_activities(draft["activities"], stressed_doc, fake_replace_gloss)
    assert "Say сло́во please" in stressed_acts[0]["instruction"]
    assert "What is сло́во?" in stressed_acts[0]["items"][0]["question"]
    assert "word" in stressed_acts[0]["items"][0]["explanation"]
    # Every vpravy unit of the quiz was consumed by the renderer, glosses replaced per unit
    vpravy_units = [i for i, u in enumerate(exp_doc["units"]) if u["tab"] == "vpravy"]
    assert sorted(act_pieces) == vpravy_units
    assert "word" in act_pieces[max(vpravy_units)]


def test_phrase_table_stress_reaches_only_the_resolved_phrase_at_its_own_page_location():
    """Defect class: the activity parser forwards bare text or applies a resolution to the wrong field."""
    from scripts.build.fresh.assemble import component_props_from_jsx, page_field_text
    from scripts.yaml_activities import ActivityParser

    activity = {"id": "a1", "instruction": "Read.", "groups": [
        {"label": "мама", "phrases": ["Мама!", {"phrase": "тато", "context": "мама", "emoji": "👋"}]},
        {"label": "Second", "phrases": [{"phrase": "Мама!"}]},
    ]}
    plan = make_plan(lessons=[make_plan_lesson(
        1, [{"id": "s1", "kind": "teach", "practice": ["a1"]}],
        activities=[{"id": "a1", "type": "phrase-table", "placement": "inline", "focus": "Read"}],
    )])
    expanded, provenance = assemble_expanded_document(
        make_draft(steps=[{"id": "s1", "blocks": [{"kind": "activity", "ref": "a1"}]}], activities=[activity]),
        plan, make_pack(), {}, "a1", "sample", 1,
    )
    tokens = []
    for index, unit in enumerate(expanded["units"]):
        if unit["activity"] == "a1" and unit["block"] != "instruction":
            assert provenance["spans"][index]["source"] == "writer_prose"
            surface = unit["text"].rstrip("!")
            stress = {"Мама": "ма́ма", "тато": "та́то"}[surface]
            tokens.append({"unit_index": index, "offset": 0, "token": surface, "selected": {"stressed": stress}})
    assert len(tokens) == 3
    stressed = apply_stress(expanded, {"tokens": tokens})
    payloads, pieces = apply_stress_to_activities(
        [activity], stressed, lambda _: "", activity_types={"a1": "phrase-table"},
    )
    parser = ActivityParser()
    parsed = parser._parse_activity({**payloads[0], "type": "phrase-table"})
    props = component_props_from_jsx(parser._activity_to_mdx(parsed))
    assert props["groups"][0]["label"] == "мама"
    assert props["groups"][0]["phrases"] == [
        {"phrase": "Ма́ма!"}, {"phrase": "та́то", "context": "мама", "emoji": "👋"},
    ]
    assert activity["groups"][0]["phrases"][0] == "Мама!"
    for index, piece in pieces.items():
        assert page_field_text("phrase-table", props, None, expanded["units"][index]["block"]) == piece
    assert page_field_text("phrase-table", props, None, "phrase_1_0") == "Ма́ма!"
    assert page_field_text("phrase-table", props, None, "phrase_1_1") is None


def test_immersion_band_key_matches_function(monkeypatch):
    """Major 3: compute_lesson_immersion_band called with real signature, no bare except."""
    w1 = make_word_record(1, "слово", gloss_en="word")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(arc_position=3, lessons=[make_plan_lesson(1, [step], core_words=[w1])])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "добрий день", "explains": ["W-1"]}]}],
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    mock_stream = type("MockStream", (), {"tokens": [], "failures": []})()

    # Monkeypatch planned_state to return known count 25
    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 25})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )

    expected_band = compute_lesson_immersion_band("a1", 3, 1, 25, lesson_kind="teach")

    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
    )
    assert res.passed is True
    assert res.artifacts["meta_data"]["immersion"] == expected_band.band_key

    # Assert failure fails assembly with a code (no bare except fallback)
    def boom(*args, **kwargs):
        raise RuntimeError("simulated immersion crash")

    monkeypatch.setattr("scripts.build.fresh.assemble.compute_lesson_immersion_band", boom)
    res_fail = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
    )
    assert res_fail.passed is False
    assert "immersion band computation failed" in (res_fail.reason or "")


def test_assemble_refuses_site_write_on_open_or_failed_stream(tmp_path, monkeypatch):
    """Major 4: assemble_lesson refuses to write into site/ on open tokens or failures."""
    w1 = make_word_record(1, "слово", gloss_en="word")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1])])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "слово", "explains": ["W-1"]}]}],
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )

    state_dir = tmp_path / "state"
    site_dir = tmp_path / "site"

    # 1. Stream with open token (stress_open) -> site write refused
    stream_with_open = type(
        "MockStream",
        (),
        {
            "tokens": [
                {
                    "unit_index": 0,
                    "offset": 0,
                    "token": "слово",
                    "class": "stress_open",
                    "selected": None,
                }
            ],
            "failures": [],
            "to_bytes": lambda self: b"mock",
        },
    )()

    monkeypatch.setattr("scripts.build.fresh.assemble.atlas_href_for", lambda lemma, **_sense: f"/lexicon/{lemma}/")
    monkeypatch.setattr("scripts.build.fresh.assemble.resolve", lambda *args, **kwargs: stream_with_open)
    # This unit test already supplies a synthetic resolver stream; isolate its
    # loader/source boundary rather than pretending in-memory inputs are locked.
    from scripts.curriculum.resolver.inputs import Allowlist

    monkeypatch.setattr("scripts.build.fresh.assemble.load_allowlist", lambda *a, **k: Allowlist.from_records([w1]))
    monkeypatch.setattr("scripts.build.fresh.assemble.Sources", lambda: nullcontext(object()))

    rep = assemble_lesson(
        "a1",
        "sample-slug",
        1,
        draft_dict=draft,
        plan_dict=plan,
        pack_dict=pack,
        words_dict=words_store,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert rep["ok"] is False
    assert "blocking token" in rep.get("message", "")
    assert "слово" in rep.get("blocking_tokens", [])
    # State file written
    assert (state_dir / "lesson-1.stressed.yaml").is_file()
    # Site file NOT written
    assert not (site_dir / "1.mdx").exists()

    # 2. Clean stream -> site write succeeds
    stream_clean = type(
        "MockStream",
        (),
        {
            "tokens": [
                {
                    "unit_index": 0,
                    "offset": 0,
                    "token": "слово",
                    "class": "resolved",
                    "selected": {"stressed": "сло́во", "record": "W-1"},
                }
            ],
            "failures": [],
            "to_bytes": lambda self: b"mock",
        },
    )()

    monkeypatch.setattr("scripts.build.fresh.assemble.resolve", lambda *args, **kwargs: stream_clean)
    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 10})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )
    monkeypatch.setattr(
        "scripts.build.fresh.assemble.check_11_render",
        lambda *args, **kwargs: type(
            "Check", (), {"passed": True, "to_dict": lambda s: {"check": 11, "passed": True}}
        )(),
    )

    rep_clean = assemble_lesson(
        "a1",
        "sample-slug",
        1,
        draft_dict=draft,
        plan_dict=plan,
        pack_dict=pack,
        words_dict=words_store,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert rep_clean["ok"] is True
    # Site file written
    assert (site_dir / "1.mdx").is_file()


def test_formula_headword_printed_unstressed_on_slovnyk_card(tmp_path, monkeypatch):
    """Defect class: a formula's Slovnyk card and inline gloss print its bare text, dropping the stress the
    resolver gave its own Slovnyk unit (`У ме́не є...`: ULIF `до ме́не`, Oho! A1 p. 41 `у ме́не`)."""
    from scripts.curriculum.evidence import formulas

    def form(text: str, tags: str, stressed: str) -> dict[str, Any]:
        return {"form": text, "tags": tags, "stress_source": "ulif", "markers": [], "learner": True, "stressed": stressed}

    u = make_word_record(1, "у", "prep", forms=[form("у", "prep", "у")])
    ya = make_word_record(2, "я", forms=[form("мене", "noun:anim:s:v_rod:pron:pers:1", "мене́")])
    ye = make_word_record(3, "є", "verb", forms=[form("є", "verb:imperf:pres:s:1", "є")])
    frame = {
        "id": "W-4",
        "kind": "formula",
        "text": "У мене є...",
        "parts": [{"word": "W-1", "form": "У"}, {"word": "W-2", "form": "мене"}, {"word": "W-3", "form": "є"}],
        "entry": {"source": "formula"},
        "gloss_en": "I have...",
        "gloss_source": "textbook",
        "gloss_basis": {"binding": "_sense_bindings.yaml#W-4", "method": "formula_row.v1"},
        "gloss_ref": {
            "evidence_id": "textbook:synthetic-formula-row",
            "receipt_sha256": "1" * 64,
            "row_sha256": "2" * 64,
            "span": "I have...",
        },
    }
    frame["definition_sha256"] = formulas.definition_digest(frame)
    words_store = make_words_store(words=[u, ya, ye, frame])
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-4"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    lesson = make_plan_lesson(1, [step])
    lesson["inventory"]["vocabulary"]["core"] = [{"lemma": "У мене є...", "evidence": "W-4", "forms": []}]
    plan = make_plan(lessons=[lesson])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "Say {{gloss:W-4}}", "explains": ["W-4"]}]}],
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )
    exp_doc, _ = assemble_expanded_document(draft, plan, pack := make_pack(), words_store, "a1", "sample-slug", 1)
    card = next(i for i, unit in enumerate(exp_doc["units"]) if unit.get("block") == "core_W-4")
    selected = {"record": "W-4", "stressed": "ме́не"}
    tokens = [{"unit_index": card, "offset": 2, "token": "мене", "class": "resolved", "selected": selected}]
    stream = type("MockStream", (), {"tokens": tokens, "failures": []})()

    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 5, "waiver": None})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )
    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        stream,
        "a1",
        "sample-slug",
        1,
        output_dir=tmp_path / "state",
        site_dir=tmp_path / "site",
    )
    assert res.passed is True, res.reason
    assert [item["lemma"] for item in res.artifacts["vocab_items"]] == ["У ме́не є..."]
    assert "Say У ме́не є... (I have...)" in res.artifacts["mdx"]


def test_slovnyk_selected_sense_and_forms_and_pending_stress(monkeypatch):
    """Major 5: Selected sense, taught forms, lemma stress from lemma form, pending prints no stress."""
    monkeypatch.setattr("scripts.build.fresh.assemble.atlas_href_for", lambda lemma, **_sense: f"/lexicon/{lemma}/")
    # Word 1 has pending stress on lemma form
    w1_forms = [
        {
            "form": "день",
            "tags": "noun:inanim:m:v_naz",
            "stress_source": "pending",
            "markers": [],
            "learner": True,
        }
    ]
    w1 = make_word_record(1, "день", forms=w1_forms, gloss_en="day", sense_gloss="selected day")

    # Word 2 has learner form first with different stress, but lemma form has correct stress
    w2_forms = [
        {
            "form": "слово",
            "tags": "noun:inanim:n:v_naz",
            "stress_source": "ulif",
            "markers": [],
            "learner": False,
            "stressed": "сло́во",
        },
        {
            "form": "слова",
            "tags": "noun:inanim:n:v_rod",
            "stress_source": "ulif",
            "markers": [],
            "learner": True,
            "stressed": "слова́",
        },
    ]
    w2 = make_word_record(2, "слово", forms=w2_forms, gloss_en="word")
    words_store = make_words_store(words=[w1, w2])

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1", "W-2"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    lesson = make_plan_lesson(1, [step], core_words=[w1, w2])

    # Resolver stream selected record W-1 with specific sense
    stream = type(
        "MockStream",
        (),
        {
            "tokens": [
                {
                    "token": "день",
                    "class": "resolved",
                    "selected": {"record": "W-1", "stressed": None},
                }
            ]
        },
    )()

    slovnyk = build_slovnyk_tab(lesson, words_store, stream)
    assert len(slovnyk) == 2

    # W-1: stress_source: pending prints no stress (unstressed lemma 'день')
    assert slovnyk[0]["lemma"] == "день"
    assert slovnyk[0]["translation"] == "day"

    # W-2: lemma stress comes from lemma form ('сло́во'), not learner form ('слова́')
    assert slovnyk[1]["lemma"] == "сло́во"
    assert slovnyk[1]["translation"] == "word"


def test_slovnyk_and_paradigm_select_plain_third_person_pronoun_forms(monkeypatch):
    """Defect class (#13994): slovnyk and paradigm readers print post-preposition нього/неї instead of plain його/її."""
    from scripts.build.fresh.assemble import assemble_expanded_document

    monkeypatch.setattr("scripts.build.fresh.assemble.atlas_href_for", lambda lemma, **_sense: f"/lexicon/{lemma}/")
    vin = make_word_record(
        3,
        "він",
        gloss_en="he",
        forms=[
            {
                "form": "він",
                "tags": "noun:unanim:m:v_naz:pron:pers:3",
                "stress_source": "none",
                "stressed": "він",
                "markers": [],
                "learner": True,
            },
            {
                "form": "його",
                "tags": "noun:unanim:m:v_zna:pron:pers:3",
                "stress_source": "trie",
                "stressed": "його́",
                "markers": [],
                "learner": True,
            },
            {
                "form": "нього",
                "tags": "noun:unanim:m:v_zna:pron:pers:3",
                "stress_source": "pending",
                "markers": [],
                "learner": True,
            },
            {
                "form": "ньому",
                "tags": "noun:unanim:n:v_mis:pron:pers:3",
                "stress_source": "trie",
                "stressed": "ньо́му",
                "markers": [],
                "learner": True,
            },
        ],
    )
    # Deliberately place 'неї' after 'її' so last-wins would print 'неї' without the fix.
    vona = make_word_record(
        4,
        "вона",
        gloss_en="she",
        forms=[
            {
                "form": "вона",
                "tags": "noun:unanim:f:v_naz:pron:pers:3",
                "stress_source": "trie",
                "stressed": "вона́",
                "markers": [],
                "learner": True,
            },
            {
                "form": "її",
                "tags": "noun:unanim:f:v_zna:pron:pers:3",
                "stress_source": "trie",
                "stressed": "її́",
                "markers": [],
                "learner": True,
            },
            {
                "form": "неї",
                "tags": "noun:unanim:f:v_zna:pron:pers:3",
                "stress_source": "trie",
                "stressed": "не́ї",
                "markers": [],
                "learner": True,
            },
        ],
    )
    words_store = make_words_store(words=[vin, vona])
    lesson = {
        "n": 1,
        "steps": [
            {
                "id": "s1",
                "paradigm": {
                    "id": "P-1",
                    "word": "W-3",
                    "forms": ["noun:unanim:m:v_zna:pron:pers:3", "noun:unanim:n:v_mis:pron:pers:3"],
                },
            },
            {
                "id": "s2",
                "paradigm": {"id": "P-2", "word": "W-4", "forms": ["noun:unanim:f:v_zna:pron:pers:3"]},
            },
        ],
        "inventory": {
            "vocabulary": {
                "core": [
                    {"evidence": "W-3", "lemma": "він", "forms": ["noun:unanim:m:v_zna:pron:pers:3"]},
                    {"evidence": "W-4", "lemma": "вона", "forms": ["noun:unanim:f:v_zna:pron:pers:3"]},
                ]
            }
        },
    }

    slovnyk = build_slovnyk_tab(lesson, words_store)
    assert slovnyk[0]["forms"] == ["його́"]
    assert slovnyk[1]["forms"] == ["її́"]

    plan = {"arc_ref": {"position": 1}, "lessons": [lesson]}
    draft = {
        "status": "ok",
        "steps": [
            {"id": "s1", "blocks": [{"kind": "paradigm", "ref": "P-1"}]},
            {"id": "s2", "blocks": [{"kind": "paradigm", "ref": "P-2"}]},
        ],
    }
    expanded, _provenance = assemble_expanded_document(draft, plan, {}, words_store, "a1", "my-family", 1)
    paradigm_texts = [u["text"] for u in expanded["units"] if str(u.get("block", "")).startswith("paradigm_")]
    assert paradigm_texts == ["його", "ньому", "її"]


def test_check_9_lock_mismatch_and_missing_lock_fails(monkeypatch):
    """Major 6: check 9 compares against on-disk lock and draft entry; missing fails."""
    w1 = make_word_record(1, "слово", gloss_en="word")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1])])
    mock_stream = type("MockStream", (), {"tokens": [], "failures": []})()

    # Draft with missing lesson_lock_entry_sha256
    draft_missing = {
        "draft_schema": 1,
        "lesson": {"module": "a1/sample-slug", "n": 1},
        "inputs": {
            "plan_sha256": "0" * 64,
            "pack_lock": "0" * 64,
            "words_lock": "0" * 64,
            "learner_state_sha256": "0" * 64,
            "style_card_sha256": "0" * 64,
        },
        "status": "ok",
        "steps": [{"id": "s1", "blocks": [{"kind": "prose", "text": "слово", "explains": ["W-1"]}]}],
        "consolidation": {"activities": []},
        "activities": [],
        "gaps": [],
    }
    exp_doc, _ = assemble_expanded_document(draft_missing, plan, pack, words_store, "a1", "sample-slug", 1)

    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "1" * 64}]},
    )

    res = check_9_stress_and_render(
        exp_doc,
        draft_missing,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
    )
    assert res.passed is False
    assert "missing lesson_lock_entry_sha256" in (res.reason or "")

    # Draft with mismatched lock entry
    draft_mismatch = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "слово", "explains": ["W-1"]}]}],
        lesson_lock_entry_sha256="2" * 64,
    )
    res_mismatch = check_9_stress_and_render(
        exp_doc,
        draft_mismatch,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
    )
    assert res_mismatch.passed is False
    assert "draft lesson_lock_entry_sha256" in (res_mismatch.reason or "")

    # On-disk lock check fails
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (False, "diff error"))
    res_disk_fail = check_9_stress_and_render(
        exp_doc,
        draft_mismatch,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
    )
    assert res_disk_fail.passed is False
    assert "lessons.lock.yaml check failed" in (res_disk_fail.reason or "")


def test_missing_record_fails_closed_with_named_code():
    """Blocker 1: Missing record fails closed with named code, never empty unit."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1])])

    # 1. Missing example
    draft_missing_ex = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "example", "ref": "EX-99"}]}])
    with pytest.raises(AssemblerError) as exc:
        assemble_expanded_document(draft_missing_ex, plan, pack, words_store, "a1", "sample-slug", 1)
    assert exc.value.code == "example_not_found"

    # 2. Missing text quote
    draft_missing_text = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "quote", "ref": "T-99"}]}])
    with pytest.raises(AssemblerError) as exc:
        assemble_expanded_document(draft_missing_text, plan, pack, words_store, "a1", "sample-slug", 1)
    assert exc.value.code == "text_not_found"

    # 3. Missing video
    draft_missing_video = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "video", "ref": "V-99"}]}])
    with pytest.raises(AssemblerError) as exc:
        assemble_expanded_document(draft_missing_video, plan, pack, words_store, "a1", "sample-slug", 1)
    assert exc.value.code == "video_not_found"


def test_accented_record_stripped_in_expanded_doc():
    """Minor 13: An accented word record in vocabulary is stripped in the expanded doc."""
    # Lemma carrying combining acute accent
    w_accent = {
        "id": "W-1",
        "lemma": "сло́во",  # accented lemma
        "pos": "noun",
        "entry": {"source": "vesum", "entry_id": 101},
        "ulif": "pending",
        "forms": [
            {
                "form": "слово",
                "tags": "noun:inanim:n:v_naz",
                "stress_source": "ulif",
                "markers": [],
                "learner": True,
                "stressed": "сло́во",
            }
        ],
    }
    words_store = {
        "evidence_schema": 1,
        "level": "a1",
        "built_with": {
            "mcp_commit": "0" * 40,
            "sources_db": "0" * 64,
            "vesum": "0" * 64,
            "trie": "0" * 64,
            "ulif_forms": "0" * 64,
            "russian_patterns": "0" * 64,
            "built_at": "2026-01-01T00:00:00Z",
        },
        "words": [w_accent],
    }
    pack = make_pack()
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w_accent])])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "intro", "explains": ["W-1"]}]}],
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    # The slovnyk unit for W-1 must have the accent stripped
    slovnyk_unit = next(u for u in exp_doc["units"] if u.get("tab") == "slovnyk")
    assert "\u0301" not in slovnyk_unit["text"]
    assert slovnyk_unit["text"] == "слово"


def test_adapt_audio_label_prints_gloss_for_word_outside_scope():
    """Defect class: a generated clip label prints a word outside the lesson's word scope."""
    word = make_word_record(1, "мама", gloss_en="mom")
    words = make_words_store(words=[word, make_word_record(2, "м'яч", gloss_en="ball")])
    video = make_video_record(1, "/audio/a1/greeting.mp3", "Audio publisher")
    video.update(
        models={"letters": [], "words": ["W-1"], "segment": None},
        audio_source={"author": "Speaker", "url": "https://example.test/credits"},
    )
    pack = make_pack(videos=[video])
    lesson = {"videos": [{"evidence": "V-1"}]}

    def label(word_ids):
        [(_, _, resource)] = build_resursy_entries(
            lesson, pack, adapt_letters={"м", "а", "я", "ч"}, adapt_word_ids=word_ids, words_store=words,
        )
        return resource["title"]

    assert label(set()) == "Mom"
    assert label({"W-1"}) == "мама (mom)"
    video["models"]["words"] = ["W-2"]
    assert label({"W-2"}) == "м’яч (ball)"


def test_adapt_print_gate_checks_final_page_and_allows_audio_only_model(tmp_path, monkeypatch):
    """Defect class: lesson print leaks untaught letters, or a spoken-only audio model triggers the print gate."""
    from copy import deepcopy
    from types import SimpleNamespace

    from scripts.build.fresh import assemble
    from scripts.build.fresh.listening import adapt_ear_only_words

    word = make_word_record(1, "мама", gloss_en="mom")
    words = make_words_store(words=[word])
    video = make_video_record(1, "https://example.test/greeting.mp3", "Audio publisher")
    video.update(
        checked={
            "content_type": "audio/mpeg", "date": "2026-01-01",
            "final_url": video["url"], "http_status": 200,
        },
        models={"letters": [], "words": ["W-1"], "segment": None},
        audio_source={"author": "Speaker", "url": "https://example.test/credits"},
    )
    pack = make_pack(videos=[video])
    lesson = make_plan_lesson(
        1, [{"id": "s1", "kind": "teach"}, {"id": "s2", "kind": "teach", "introduces": {
            "letters": ["А"], "grammar": [], "vocabulary": [],
        }}],
        core_words=[word], videos=[{"evidence": "V-1", "use": "By ear"}],
    )
    lesson["inventory"]["phonetics"] = {"letters": ["А"], "sounds": []}
    plan = make_plan(lessons=[lesson])
    draft = make_draft(steps=[
        {"id": "s1", "blocks": [{"kind": "video", "ref": "V-1", "target_record": "W-1"}]},
        {"id": "s2", "blocks": [{"kind": "tip", "text": "Copy А."}]},
    ])
    draft["inputs"]["adapt_sha256"] = "a" * 64
    monkeypatch.setattr(
        assemble, "planned_state", lambda *a, **kw: SimpleNamespace(letters={}, cumulative_core_count=0, waiver=None)
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **kw: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]}
    )
    seed_publication_registry(tmp_path)
    omitted = adapt_ear_only_words(draft, lesson, pack, words, frozenset({"а"}))
    assert omitted == frozenset({"W-1"})

    def render(draft, plan, pack, ear_only_words=omitted, *, adapt_letters=frozenset({"а"})):
        expanded, provenance = assemble_expanded_document(
            draft, plan, pack, words, "a1", "sample-slug", 1, repo_root=tmp_path, ear_only_words=ear_only_words,
            adapt_letters=adapt_letters, adapt_word_ids={"W-1"},
        )
        return check_9_stress_and_render(
            expanded, draft, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
            repo_root=tmp_path, provenance_doc=provenance, ear_only_words=ear_only_words, adapt_word_ids={"W-1"},
        )

    result = render(draft, plan, pack)
    assert result.passed, result.to_dict()
    mdx = result.artifacts["mdx"]
    assert 'import ClipPlayer from' in mdx
    assert '<ClipPlayer client:only="react" audioUrl={"https://example.test/greeting.mp3"} sourceEpisode=' in mdx
    assert '<TabItem label="Урок — Lesson">' in mdx
    assert "мама" not in mdx
    assert "Audio: Speaker, Audio publisher" in mdx
    vocabulary = mdx.split('<TabItem label="Словник — Vocabulary">', 1)[1].split("</TabItem>", 1)[0]
    assert 'src={"https://example.test/greeting.mp3"}' in vocabulary
    # The clip is labelled from the word it models (its gloss, since мама is not yet printable).
    assert 'aria-label={"Mom"}' in vocabulary
    resources = mdx.split('<TabItem label="Ресурси — Resources">', 1)[1].split("</TabItem>", 1)[0]
    assert '<a href={"https://example.test/greeting.mp3"}>Mom</a>' in resources

    local_pack = deepcopy(pack)
    local_pack["videos"][0].update(url="/audio/a1/greeting.mp3", checked=None)
    local_omitted = adapt_ear_only_words(draft, lesson, local_pack, words, frozenset({"а"}))
    assert local_omitted == frozenset({"W-1"})
    local_result = render(draft, plan, local_pack, local_omitted)
    assert local_result.passed, local_result.to_dict()
    local_mdx = local_result.artifacts["mdx"]
    assert '<ClipPlayer client:only="react" audioUrl={"/audio/a1/greeting.mp3"} sourceEpisode=' in local_mdx
    assert "мама" not in local_mdx
    assert "Audio: Speaker, Audio publisher" in local_mdx
    local_pack["videos"][0]["url"] = "/audio/../greeting.mp3"
    assert adapt_ear_only_words(draft, lesson, local_pack, words, frozenset({"а"})) == frozenset()

    early = deepcopy(draft)
    early["steps"][0]["blocks"].append({"kind": "tip", "text": "Copy А."})
    result = render(early, plan, pack)
    assert (result.passed, result.code, result.layer, result.step, result.token) == (
        False, "adapt_untaught_print_letter", "writer", "s1", "А",
    )
    title = deepcopy(plan)
    title["lessons"][0]["title"] = "Copy А"
    result = render(draft, title, pack)
    assert (result.passed, result.code, result.layer, result.token) == (False, "adapt_untaught_print_letter", "plan", "А")
    credit = deepcopy(pack)
    credit["videos"][0]["audio_source"]["author"] = "Мама"
    result = render(draft, plan, credit)
    assert (result.passed, result.code, result.layer, result.token) == (
        False, "adapt_untaught_print_letter", "pack", "Мама",
    )
    result = render(draft, plan, pack, frozenset())
    assert (result.passed, result.code, result.layer) == (False, "adapt_untaught_print_letter", "word_store")

    group_plan = deepcopy(plan)
    group_plan["lessons"][0]["activities"] = [
        {"id": "a1", "type": "group-sort", "placement": "workbook", "focus": "Sort examples"},
    ]
    grouped = deepcopy(draft)
    grouped["consolidation"]["activities"] = ["a1"]
    grouped["activities"] = [{
        "id": "a1", "instruction": "Sort the cards",
        "groups": [{"name": "Мама", "items": ["First"]}, {"name": "Other", "items": ["Second"]}],
    }]
    group_result = render(grouped, group_plan, pack)

    observe_plan = deepcopy(plan)
    observe_plan["lessons"][0]["steps"][0]["practice"] = ["a1"]
    observe_plan["lessons"][0]["activities"] = [
        {"id": "a1", "type": "observe", "placement": "inline", "focus": "Observe examples"},
    ]
    observed = deepcopy(draft)
    observed["steps"][0]["blocks"].append({"kind": "activity", "ref": "a1"})
    observed["activities"] = [{
        "id": "a1", "instruction": "Observe", "examples": ["А", "Second"], "prompt": "What changed?",
    }]
    observe_result = render(observed, observe_plan, pack)

    dialogue = deepcopy(draft)
    dialogue["steps"][0]["blocks"].append({"kind": "dialogue"})
    dialogue["dialogue"] = {"lines": [{"speaker": "One", "text": "Listen."}]}
    dialogue_result = render(dialogue, plan, pack)
    dialogue["dialogue"]["lines"][0]["speaker"] = "А"
    speaker_result = render(dialogue, plan, pack)

    assert {
        "group": (group_result.passed, group_result.code, group_result.token),
        "observe": (observe_result.passed, observe_result.code, observe_result.step, observe_result.activity),
        "dialogue": (dialogue_result.passed, dialogue_result.code),
        "speaker": (speaker_result.passed, speaker_result.code, speaker_result.step, speaker_result.token),
    } == {
        "group": (False, "adapt_untaught_print_letter", "Мама"),
        "observe": (False, "adapt_untaught_print_letter", "s1", "a1"),
        "dialogue": (True, None),
        "speaker": (False, "adapt_untaught_print_letter", "s1", "А"),
    }
    assert 'title="Dialogue"' in dialogue_result.artifacts["mdx"]

    book = make_text_record(1, "мама")
    file = book["source"]["file"]
    linked_book = make_text_record(2, "мама")
    linked_book["source"]["file"] = "linked-book"
    seed_publication_registry(tmp_path, {
        file: {
            "file": file, "kind": "textbook", "author": "Згорани-Єнакієве", "title": "Єнакієве",
            "grade": 1, "part": 2, "year": 2025, "title_provenance": {"chunk_id": 1}, "printed_page_offset": 0,
        },
        "linked-book": {
            "file": "linked-book", "kind": "textbook",
            "resource_credit": {"author": "А", "title": "Короп’є 2Б", "url": "https://example.test/book"},
        },
    })
    citation_pack = make_pack(texts=[book, linked_book], videos=[video])
    citation_plan = deepcopy(plan)
    citation_lesson = citation_plan["lessons"][0]
    citation_lesson["steps"][0]["evidence"] = ["T-1", "T-2"]
    original = assemble.build_resursy_entries(citation_lesson, citation_pack, repo_root=tmp_path)
    assert [entry["title"] for _, kind, entry in original if kind == "books"] == [
        "Згорани-Єнакієве, «Єнакієве», 1 клас, ч. 2, 2025, с. 10", "А, «Короп’є 2Б»",
    ]
    result = render(draft, citation_plan, citation_pack, adapt_letters=frozenset({"а"}))
    assert result.passed, result.to_dict()
    mdx = result.artifacts["mdx"]
    expected_title = "Zghorany-Yenakiieve, «Yenakiieve», grade 1, part 2, 2025, p. 10"
    assert f"**{expected_title}**" in mdx
    assert "[A, «Koropie 2B»](https://example.test/book)" in mdx
    resource_units = [
        unit["text"] for unit in result.artifacts["stressed_doc"]["units"] if unit["tab"] == "resursy"
    ]
    assert resource_units[:2] == [expected_title, "A, «Koropie 2B»"]
    assert assemble.build_resursy_entries(citation_lesson, citation_pack, repo_root=tmp_path) == original


def test_output_page_path_and_navigation(tmp_path, monkeypatch):
    """Minor 11 & 12: Atomic write used, output page is <n>.mdx, navigation uses lesson order."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    steps = [
        {
            "id": "s1",
            "kind": "teach",
            "teach": "Teach",
            "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
            "uses": {"grammar": [], "vocabulary": []},
            "evidence": [],
            "practice": [],
        }
    ]
    # Plan has 2 lessons so navigation prev/next can be tested
    l1 = make_plan_lesson(1, steps, core_words=[w1])
    l2 = make_plan_lesson(2, steps, core_words=[w1])
    plan = make_plan(lessons=[l1, l2])

    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "слово", "explains": ["W-1"]}]}],
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )
    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [{"unit_index": 0, "token": "слово", "class": "resolved", "selected": {"stressed": "сло́во"}}],
            "failures": [],
        },
    )()

    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 10})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )

    state_dir = tmp_path / "state"
    site_dir = tmp_path / "site"

    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert res.passed is True
    # Output file is 1.mdx, NOT lesson-1.mdx
    assert (site_dir / "1.mdx").is_file()
    assert not (site_dir / "lesson-1.mdx").exists()

    meta = res.artifacts["meta_data"]
    # Navigation uses lesson order
    assert meta["prev"] == "/a1/sample-slug/"
    assert meta["next"] == "/a1/sample-slug/2/"


def test_activities_render_real_components_in_mdx(tmp_path, monkeypatch):
    """Blocker 1: Activities render as real components (<FillIn, <TrueFalse) in MDX."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": ["a1"],
    }
    plan_activities = [
        {"id": "a1", "type": "fill-in", "placement": "inline", "focus": "Fill-in focus"},
        {"id": "a2", "type": "true-false", "placement": "workbook", "focus": "True-false focus"},
        {"id": "a3", "type": "order", "placement": "workbook", "focus": "Order focus"},
    ]
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1], activities=plan_activities)])

    act_fill = {
        "id": "a1",
        "instruction": "Заповніть пропуск.",
        "items": [
            {
                "sentence": "Це ____.",
                "answer": "слово",
                "options": ["слово", "мова"],
                "explanation": "Це правильне слово.",
            }
        ],
    }
    act_tf = {
        "id": "a2",
        "instruction": "Правда чи ні?",
        "items": [
            {
                "statement": "Слово це одиниця мови.",
                "correct": True,
                "explanation": "Так, це одиниця мови.",
            }
        ],
    }
    draft = make_draft(
        steps=[
            {
                "id": "s1",
                "blocks": [
                    {"kind": "prose", "text": "слово", "explains": ["W-1"]},
                    {"kind": "activity", "ref": "a1"},
                ],
            }
        ],
        activities=[
            act_fill,
            act_tf,
            {
                "id": "a3",
                "instruction": "Order the letters.",
                "items": ["A", "B"],
                "correct_order": [1, 0],
                "explanation": "Follow the sequence.",
            },
        ],
        consolidation={"activities": ["a2", "a3"]},
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [{"unit_index": 0, "token": "слово", "class": "resolved", "selected": {"stressed": "сло́во"}}],
            "failures": [],
        },
    )()

    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 10, "waiver": None})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )

    state_dir = tmp_path / "state"
    site_dir = tmp_path / "site"

    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert res.passed is True
    mdx = res.artifacts["mdx"]
    assert "<FillIn client:only='react'" in mdx
    assert "<TrueFalse client:only='react'" in mdx
    assert "<Order client:only='react'" in mdx
    assert "Follow the sequence." in mdx
    assert "Це правильне слово." in mdx
    assert "Так, це одиниця мови." in mdx


def test_draft_activity_not_in_plan_fails_assembly():
    """Blocker 1: A draft activity not in plan fails assembly with named code."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1], activities=[])])

    orphan_act = {
        "id": "a99",
        "instruction": "Orphan instruction",
        "items": [],
    }
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "слово", "explains": ["W-1"]}]}],
        activities=[orphan_act],
        validate=False,
    )

    with pytest.raises(AssemblerError) as exc:
        assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    assert exc.value.code == ACTIVITY_NOT_FOUND

    c5 = check_5_assembly(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    assert c5.passed is False
    assert ACTIVITY_NOT_FOUND in (c5.reason or "")


def test_non_ok_draft_fails_closed_without_site_write(tmp_path):
    """Blocker 2: Refuse any draft whose status is not ok (e.g. evidence_gap)."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1])])

    gap_draft = make_draft(
        steps=[{"id": "s1", "blocks": []}],
        status="evidence_gap",
        gaps=[{"step": "s1", "need": "example", "detail": "Missing example"}],
        validate=True,
    )

    state_dir = tmp_path / "state"
    site_dir = tmp_path / "site"

    rep = assemble_lesson(
        "a1",
        "sample-slug",
        1,
        draft_dict=gap_draft,
        plan_dict=plan,
        pack_dict=pack,
        words_dict=words_store,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert rep["ok"] is False
    assert DRAFT_STATUS_NOT_OK in rep["failure"]["reason"]
    assert not site_dir.exists() or not list(site_dir.iterdir())


def test_taught_forms_reach_component_data(tmp_path, monkeypatch):
    """Major 1: Taught forms reach vocab_items and VocabCard component data."""
    w1 = {
        "id": "W-1",
        "lemma": "брат",
        "pos": "noun",
        "entry": {"source": "vesum", "entry_id": 10},
        "ulif": "pending",
        "forms": [
            {
                "form": "брата",
                "tags": "noun:anim:m:v_rod",
                "stress_source": "ulif",
                "markers": [],
                "learner": True,
                "stressed": "бра́та",
            },
            {
                "form": "братові",
                "tags": "noun:anim:m:v_dav",
                "stress_source": "ulif",
                "markers": [],
                "learner": True,
                "stressed": "бра́тові",
            },
        ],
    }
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    lesson = make_plan_lesson(
        1,
        [step],
        core_words=[w1],
    )
    plan = make_plan(lessons=[lesson])

    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "слово", "explains": ["W-1"]}]}],
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [{"unit_index": 0, "token": "слово", "class": "resolved", "selected": {"stressed": "сло́во"}}],
            "failures": [],
        },
    )()

    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 5, "waiver": None})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )

    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        output_dir=tmp_path / "state",
        site_dir=tmp_path / "site",
    )
    assert res.passed is True
    vocab = res.artifacts["vocab_items"]
    assert len(vocab) == 1
    assert vocab[0]["forms"] == ["бра́та", "бра́тові"]
    mdx = res.artifacts["mdx"]
    assert '"forms":["бра́та","бра́тові"]' in mdx or '"forms": ["бра́та", "бра́тові"]' in mdx


def test_missing_prior_plans_fails_assembly(monkeypatch, tmp_path):
    """Major 2: planned_state called without waiver; missing prior plans fail assembly."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }

    # 1. Lesson 1 of position 1 has no prior plans and passes
    plan_pos1 = make_plan(arc_position=1, lessons=[make_plan_lesson(1, [step], core_words=[w1])])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "слово", "explains": ["W-1"]}]}],
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )
    exp_doc, _ = assemble_expanded_document(draft, plan_pos1, pack, words_store, "a1", "sample-slug", 1)
    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [{"unit_index": 0, "token": "слово", "class": "resolved", "selected": {"stressed": "сло́во"}}],
            "failures": [],
        },
    )()

    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )
    monkeypatch.setattr("scripts.curriculum.learner_state.planned.resolve_base_ids", lambda *a, **kw: [])

    p_dir = tmp_path / "plans"
    p_dir.mkdir(parents=True, exist_ok=True)
    plan_path = p_dir / "01-sample-slug.yaml"
    plan_path.write_text(yaml.safe_dump(plan_pos1), encoding="utf-8")

    res_pos1 = check_9_stress_and_render(
        exp_doc,
        draft,
        plan_pos1,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        plans_dir=p_dir,
    )
    assert res_pos1.passed is True

    # 2. Position 2 with missing position 1 plan fails with PRIOR_PLANS_MISSING
    p_dir2 = tmp_path / "plans2"
    p_dir2.mkdir(parents=True, exist_ok=True)
    plan_pos2 = make_plan(arc_position=2, lessons=[make_plan_lesson(1, [step], core_words=[w1])])
    (p_dir2 / "02-sample-slug.yaml").write_text(yaml.safe_dump(plan_pos2), encoding="utf-8")

    res_pos2 = check_9_stress_and_render(
        exp_doc,
        draft,
        plan_pos2,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        plans_dir=p_dir2,
    )
    assert res_pos2.passed is False
    assert PRIOR_PLANS_MISSING in (res_pos2.reason or "")


def test_frontmatter_job_quotes_and_colons_roundtrip():
    """Minor 1: job with quotes and colons round-trips cleanly through YAML parser."""
    from scripts.generate_mdx.core import generate_mdx

    job_text = 'Learn Ukrainian: the "gold" standard for A1'
    meta = {
        "title": "Title",
        "subtitle": "Subtitle",
        "job": job_text,
        "immersion": "low_scaffold",
        "evidence": {"plan_sha256": "0" * 64},
        "prev": "/a1/prev/",
        "next": "/a1/next/",
        "lesson": 1,
        "module_slug": "slug",
    }

    mdx = generate_mdx(
        md_content="## Heading\n\nContent",
        module_num=1,
        meta_data=meta,
        fresh=True,
    )

    parts = mdx.split("---")
    assert len(parts) >= 3
    fm_raw = parts[1]
    parsed = yaml.safe_load(fm_raw)
    assert parsed["job"] == job_text
    assert "&quot;" not in fm_raw


def test_cli_blocked_report_prints_tokens_and_failures(tmp_path, capsys, monkeypatch):
    """Minor 2: CLI prints blocking tokens and failures, not 'Check None: None'."""
    from scripts.build.fresh import cli

    blocked_rep = {
        "ok": False,
        "blocking_tokens": ["слово", "мова"],
        "stream_failures": ["unresolved token at unit 2"],
        "message": "stream has 2 blocking token(s) and 1 failure(s); refusing site write",
    }
    monkeypatch.setattr("scripts.build.fresh.assemble.assemble_lesson", lambda *args, **kwargs: blocked_rep)

    path = tmp_path / "curriculum/l2-uk-en/lesson-plans/a1/sample-slug.yaml"
    path.parent.mkdir(parents=True)
    path.write_text("plan_schema: 2\nslug: sample-slug\nlessons: []\n")
    rc = cli.main(["assemble", "a1", "sample-slug", "--lesson", "1", "--repo-root", str(tmp_path)])
    assert rc == 1

    captured = capsys.readouterr()
    err = captured.err
    assert "Check None: None" not in err
    assert "Blocking token: слово" in err
    assert "Blocking token: мова" in err
    assert "Stream failure: unresolved token at unit 2" in err


def test_fill_in_modes_appear_in_assembler_fill_in_props(tmp_path, monkeypatch):
    """Blocker: Both fill-in modes appear in generated <FillIn> props from the assembler.

    The form-choice options print their word record's verified learner-form stress, like a bound
    choice option, and the key still names its option on the page.
    """
    from scripts.build.fresh.assemble import component_props_from_jsx

    w1 = make_word_record(1, "слово")
    # Stressed forms: ULIF ulif_forms entry гарний#1 (Sources verify_stresses).
    w2 = make_word_record(2, "гарний", pos="adj", forms=[
        {"form": "гарне", "tags": "adj:n:v_naz", "stress_source": "ulif", "markers": [], "learner": True,
         "stressed": "га́рне"},
        {"form": "гарна", "tags": "adj:f:v_naz", "stress_source": "ulif", "markers": [], "learner": True,
         "stressed": "га́рна"},
    ])
    w3 = make_word_record(3, "м'яч", forms=[
        {"form": form, "tags": tags, "stress_source": "pending", "markers": [], "learner": True}
        for form, tags in (("м'яч", "noun:inanim:m:v_naz"), ("м'ячі", "noun:inanim:p:v_naz"))
    ])
    words_store = make_words_store(words=[w1, w2, w3])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": ["a1"],
    }
    plan_activities = [
        {"id": "a1", "type": "fill-in", "placement": "inline", "focus": "Fill-in focus"},
    ]
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1], activities=plan_activities)])

    act_fill = {
        "id": "a1",
        "instruction": "Заповніть пропуски.",
        "items": [
            {
                "sentence": "Це ____ слово.",
                "answer": "гарне",
                "options": ["гарне", "гарна"],
                "explanation": "Виберіть форму.",
                "mode": "form-choice",
                "record": "W-2",
                "answer_tags": "adj:n:v_naz",
            },
            {
                "sentence": "Це м____ясо.",
                "answer": "'",
                "options": ["'", ""],
                "explanation": "Правопис апострофа.",
                "mode": "orthography",
            },
            {
                "sentence": "Це ____.",
                "answer": "м'яч",
                "options": ["м'яч", "м'ячі"],
                "explanation": "Виберіть форму.",
                "mode": "form-choice",
                "record": "W-3",
                "answer_tags": "noun:inanim:m:v_naz",
            },
        ],
    }
    draft = make_draft(
        steps=[
            {
                "id": "s1",
                "blocks": [
                    {"kind": "prose", "text": "слово", "explains": ["W-1"]},
                    {"kind": "activity", "ref": "a1"},
                ],
            }
        ],
        activities=[act_fill],
        consolidation={"activities": []},
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)
    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [{"unit_index": 0, "token": "слово", "class": "resolved", "selected": {"stressed": "сло́во"}}],
            "failures": [],
        },
    )()

    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 10, "waiver": None})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )

    state_dir = tmp_path / "state"
    site_dir = tmp_path / "site"

    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert res.passed is True
    mdx = res.artifacts["mdx"]
    assert "<FillIn client:only='react'" in mdx
    assert '"mode": "form-choice"' in mdx
    assert '"mode": "orthography"' in mdx
    [jsx] = re.findall(r"<FillIn [^\n]*", mdx)
    form_choice = component_props_from_jsx(jsx)["items"][0]
    assert (form_choice["options"], form_choice["answer"]) == (["га́рне", "га́рна"], "га́рне")
    apostrophe = component_props_from_jsx(jsx)["items"][2]
    assert (apostrophe["options"], apostrophe["answer"]) == (["м’яч", "м’ячі"], "м’яч")


def test_true_false_statement_resolved_and_stressed_in_true_false_output(tmp_path, monkeypatch):
    """Major: True/false statement is in expanded units and gets stressed in <TrueFalse> output."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan_activities = [
        {"id": "a1", "type": "true-false", "placement": "workbook", "focus": "True-false focus"},
    ]
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1], activities=plan_activities)])

    act_tf = {
        "id": "a1",
        "instruction": "Правда чи ні?",
        "items": [
            {
                "statement": "Це слово правда.",
                "correct": True,
                "explanation": "Так, це правда.",
            }
        ],
    }
    draft = make_draft(
        steps=[
            {
                "id": "s1",
                "blocks": [
                    {"kind": "prose", "text": "слово", "explains": ["W-1"]},
                ],
            }
        ],
        activities=[act_tf],
        consolidation={"activities": ["a1"]},
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)

    stmt_units = [
        (idx, u)
        for idx, u in enumerate(exp_doc["units"])
        if u.get("tab") == "vpravy" and u.get("activity") == "a1" and u.get("item") == 0 and u.get("block") == "prompt"
    ]
    assert len(stmt_units) == 1
    stmt_idx, stmt_unit = stmt_units[0]
    assert stmt_unit["role"] == "item_prompt"
    assert stmt_unit["text"] == "Це слово правда."

    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [
                {
                    "unit_index": 0,
                    "offset": 0,
                    "token": "слово",
                    "class": "resolved",
                    "selected": {"stressed": "сло́во"},
                },
                {
                    "unit_index": stmt_idx,
                    "offset": 3,
                    "token": "слово",
                    "class": "resolved",
                    "selected": {"stressed": "сло́во"},
                },
            ],
            "failures": [],
        },
    )()

    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 10, "waiver": None})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )

    state_dir = tmp_path / "state"
    site_dir = tmp_path / "site"

    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert res.passed is True
    mdx = res.artifacts["mdx"]
    assert "<TrueFalse client:only='react'" in mdx
    assert "Це сло́во правда." in mdx


def test_true_false_boolean_answer_and_correct_produce_no_answer_units_and_render_correctly(tmp_path, monkeypatch):
    """Major: a true/false item with answer: true and one with correct: false produce no answer unit and render correctly."""
    w1 = make_word_record(1, "слово")
    words_store = make_words_store(words=[w1])
    pack = make_pack()

    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    plan_activities = [
        {"id": "a1", "type": "true-false", "placement": "workbook", "focus": "True-false focus"},
    ]
    plan = make_plan(lessons=[make_plan_lesson(1, [step], core_words=[w1], activities=plan_activities)])

    act_tf = {
        "id": "a1",
        "instruction": "Правда чи ні?",
        "items": [
            {
                "statement": "Це слово правда.",
                "answer": True,
                "explanation": "Так, це правда.",
            },
            {
                "statement": "Це слово неправда.",
                "correct": False,
                "explanation": "Ні, це неправда.",
            },
        ],
    }
    draft = make_draft(
        steps=[
            {
                "id": "s1",
                "blocks": [
                    {"kind": "prose", "text": "слово", "explains": ["W-1"]},
                ],
            }
        ],
        activities=[act_tf],
        consolidation={"activities": ["a1"]},
        lesson_lock_entry_sha256="abc" * 21 + "a",
    )

    exp_doc, _ = assemble_expanded_document(draft, plan, pack, words_store, "a1", "sample-slug", 1)

    # Neither boolean answer: true nor boolean correct: false must produce an answer text unit
    answer_units = [
        u
        for u in exp_doc["units"]
        if u.get("tab") == "vpravy"
        and u.get("activity") == "a1"
        and (u.get("role") == "item_answer" or u.get("block") == "answer")
    ]
    assert len(answer_units) == 0

    stmt_units = [
        (idx, u)
        for idx, u in enumerate(exp_doc["units"])
        if u.get("tab") == "vpravy" and u.get("activity") == "a1" and u.get("block") == "prompt"
    ]
    assert len(stmt_units) == 2
    stmt_0_idx, stmt_0 = stmt_units[0]
    stmt_1_idx, stmt_1 = stmt_units[1]
    assert stmt_0["role"] == "item_prompt"
    assert stmt_0["text"] == "Це слово правда."
    assert stmt_1["role"] == "item_prompt"
    assert stmt_1["text"] == "Це слово неправда."

    mock_stream = type(
        "MockStream",
        (),
        {
            "tokens": [
                {
                    "unit_index": 0,
                    "offset": 0,
                    "token": "слово",
                    "class": "resolved",
                    "selected": {"stressed": "сло́во"},
                },
                {
                    "unit_index": stmt_0_idx,
                    "offset": 3,
                    "token": "слово",
                    "class": "resolved",
                    "selected": {"stressed": "сло́во"},
                },
                {
                    "unit_index": stmt_1_idx,
                    "offset": 3,
                    "token": "слово",
                    "class": "resolved",
                    "selected": {"stressed": "сло́во"},
                },
            ],
            "failures": [],
        },
    )()

    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state",
        lambda *args, **kwargs: type("State", (), {"cumulative_core_count": 10, "waiver": None})(),
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(
        lesson_lock,
        "compute_lesson_lock",
        lambda *args, **kwargs: {"lessons": [{"n": 1, "entry_sha256": "abc" * 21 + "a"}]},
    )

    state_dir = tmp_path / "state"
    site_dir = tmp_path / "site"

    res = check_9_stress_and_render(
        exp_doc,
        draft,
        plan,
        pack,
        words_store,
        mock_stream,
        "a1",
        "sample-slug",
        1,
        output_dir=state_dir,
        site_dir=site_dir,
    )
    assert res.passed is True
    mdx = res.artifacts["mdx"]
    assert "<TrueFalse client:only='react'" in mdx
    assert "Це сло́во правда." in mdx
    assert "Це сло́во неправда." in mdx

    m = re.search(r"<TrueFalse [^>]*items=\{JSON\.parse\(`([^`]+)`\)\}", mdx)
    assert m is not None
    tf_items = json.loads(m.group(1))
    assert len(tf_items) == 2
    assert tf_items[0]["statement"] == "Це сло́во правда."
    assert tf_items[0]["isTrue"] is True
    assert tf_items[0]["explanation"] == "Так, це правда."
    assert tf_items[1]["statement"] == "Це сло́во неправда."
    assert tf_items[1]["isTrue"] is False
    assert tf_items[1]["explanation"] == "Ні, це неправда."


@pytest.mark.parametrize(
    "file,expected",
    [
        ("1-klas-bukvar-zaharijchuk-2025-1", "Захарійчук, «Українська мова. Буквар», 1 клас, ч. 1, 2025, с. 10"),
        ("ulp-1-00-lesson-notes", "Anna Ohoiko, «Ukrainian Lessons Podcast, Season 1 lesson notes»"),
        ("anna-ohoiko-500-verbs", "Anna Ohoiko — 500+ Ukrainian Verbs: Conjugation and Examples of Use"),
        ("9-klas-tekhnolohiyi-bilenko-2026", None),
        ("uni-unregistered", None),
        ("standard", None),
    ],
)
def test_grounding_only_resource_reaches_render_and_build_report(tmp_path, monkeypatch, file, expected):
    from scripts.build.fresh.assemble import CheckResult

    seed_publication_registry(tmp_path)
    text = make_text_record(1, "PRIVATE TEXT MUST NEVER PRINT", page=12)
    text["source"]["file"] = file
    text["supports"] = "PRIVATE SUPPORTS MUST NEVER PRINT"
    pack = make_pack(texts=[text])
    record_id = "T-1"
    if file == "standard":
        record_id = "S-1"
        pack = make_pack()
        pack["standard"] = [
            {"id": record_id, "lines": "1-3", "text": "PRIVATE STANDARD MUST NEVER PRINT", "file_sha256": "0" * 64}
        ]
    words = make_words_store()
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Explain",
        "evidence": [record_id],
        "introduces": {"letters": [], "grammar": [], "vocabulary": []},
        "uses": {"grammar": [], "vocabulary": []},
        "practice": [],
    }
    plan = make_plan(lessons=[make_plan_lesson(1, [step])])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "Explanation", "explains": [record_id]}]}],
        lesson_lock_entry_sha256="a" * 64,
    )
    monkeypatch.setattr(
        "scripts.build.fresh.assemble.resolve", lambda *a, **k: type("Stream", (), {"tokens": [], "failures": []})()
    )
    from scripts.curriculum.resolver.inputs import Allowlist

    monkeypatch.setattr("scripts.build.fresh.assemble.load_allowlist", lambda *a, **k: Allowlist.from_records([]))
    monkeypatch.setattr("scripts.build.fresh.assemble.Sources", lambda: nullcontext(object()))
    monkeypatch.setattr(
        "scripts.build.fresh.assemble.planned_state", lambda *a, **k: type("State", (), {"cumulative_core_count": 10})()
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **k: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **k: {"lessons": [{"n": 1, "entry_sha256": "a" * 64}]}
    )
    monkeypatch.setattr(
        "scripts.build.fresh.assemble.check_11_render", lambda *a, **k: CheckResult(check=11, passed=True)
    )
    report = assemble_lesson(
        "a1",
        "sample-slug",
        1,
        repo_root=tmp_path,
        draft_dict=draft,
        plan_dict=plan,
        pack_dict=pack,
        words_dict=words,
        output_dir=tmp_path / "state",
        site_dir=tmp_path / "site",
    )
    assert report["ok"], report
    mdx = (tmp_path / "site" / "1.mdx").read_text()
    assert "PRIVATE TEXT" not in mdx
    expanded = yaml.safe_load((tmp_path / "state" / "lesson-1.expanded.yaml").read_text())
    resources = [unit for unit in expanded["units"] if unit["tab"] == "resursy"]
    if expected:
        assert expected in mdx
        assert resources[0]["text"] == expected
        assert report["warnings"] == []
        if file.startswith(("ulp-", "anna-")):
            credit_links = re.findall(rf"\[{re.escape(expected)}\]\(([^)]+)\)", mdx)
            assert len(credit_links) == 1
            credit_url = urlsplit(credit_links[0])
            assert credit_url.scheme == "https"
            assert credit_url.hostname == "www.ukrainianlessons.com"
            assert "PRIVATE SUPPORTS" not in mdx
    else:
        assert resources == []
        assert file not in mdx
        assert "PRIVATE STANDARD" not in mdx
        assert report["warnings"] == [
            {"code": "resource_citation_omitted", "record": record_id, "reason": "citable_metadata_missing"}
        ]


@pytest.mark.parametrize("pos", ["propn", "name", "noun"])
def test_glossless_proper_name_keeps_vocab_card_but_has_no_flashcard(pos):
    from scripts.generate_mdx.resources import vocab_items_to_components

    mdx = vocab_items_to_components([
        {"lemma": "Ніна", "translation": "", "pos": pos, "atlas_href": None},
        {"lemma": "sample", "translation": "example", "pos": "noun", "atlas_href": None},
        {"lemma": "other", "translation": "another", "pos": "noun", "atlas_href": None},
    ])
    assert '"word":"Ніна"' in mdx
    assert '"front":"Ніна"' not in mdx
    assert '"front":"sample","back":"example"' in mdx


def test_proper_name_with_gloss_remains_in_flashcard_deck():
    from scripts.generate_mdx.resources import vocab_items_to_components

    mdx = vocab_items_to_components([
        {"lemma": "Name", "translation": "a name", "pos": "propn", "atlas_href": None},
        {"lemma": "other", "translation": "another", "pos": "noun", "atlas_href": None},
    ])
    assert '"front":"Name","back":"a name"' in mdx


@pytest.mark.parametrize("boundary", ["load_allowlist", "Sources", "resolve"])
@pytest.mark.parametrize("kind,code,layer", [
    ("unknown_word_id", "unknown_word_id", "pack"),
    ("lock_mismatch", "lock_mismatch", "pack"),
    ("invalid_input", "invalid_input", "engine"),
    ("oserror", "resolver_input_unavailable", "pack"),
    ("valueerror", "resolver_input_unavailable", "pack"),
    ("unexpected", "resolver_error", "engine"),
])
def test_resolver_setup_failures_are_structured_and_close_sources(tmp_path, monkeypatch, boundary, kind, code, layer):
    from scripts.build.fresh import assemble
    from scripts.curriculum.resolver.inputs import ResolverError
    from tests.build.test_fresh_recap_contract import quoted_task_world

    world = quoted_task_world(tmp_path)
    events = []

    class FixtureSources:
        def __enter__(self):
            events.append("opened")
            return self

        def __exit__(self, *_exc):
            events.append("closed")

    error = (OSError("controlled failure") if kind == "oserror" else
             ValueError("controlled failure") if kind == "valueerror" else
             RuntimeError("controlled failure") if kind == "unexpected" else
             ResolverError(kind, "controlled failure"))

    def fail(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(assemble, "Sources", FixtureSources)
    monkeypatch.setattr(assemble, boundary, fail)
    site = tmp_path / "site/src/content/docs/a1/sample-slug"
    report = assemble.assemble_lesson("a1", "sample-slug", 1, repo_root=tmp_path)
    assert report == {
        "ok": False,
        "failure": {"check": 9, "passed": False, "code": code, "layer": layer,
                    "reason": f"{code}: controlled failure"},
    }
    assert events == (["opened", "closed"] if boundary == "resolve" else [])
    assert not (site / "1.mdx").exists()


@pytest.mark.parametrize("defect,code", [
    ("missing_plan", "plan_not_found"), ("invalid_plan", "v1_plan"),
    ("invalid_yaml", "plan_yaml_invalid"), ("removed_field", "removed_v1_field"),
    ("missing_words_lock", "lock_mismatch"), ("mismatched_words_lock", "lock_mismatch"),
], ids=["missing_plan", "invalid_plan", "invalid_yaml", "removed_field", "missing_words_lock", "mismatched_words_lock"])
def test_real_allowlist_input_failures_never_write_site(tmp_path, monkeypatch, defect, code):
    from scripts.build.fresh import assemble
    from scripts.curriculum.evidence import lock
    from tests.build.test_fresh_recap_contract import quoted_task_world

    world = quoted_task_world(tmp_path)
    plan_path = world["plans_dir"] / "sample-slug.yaml"
    words_path = world["evidence_dir"] / "_words.yaml"
    if defect == "missing_plan":
        plan_path.unlink()  # Controlled test fixture, never a repository file.
    elif defect == "invalid_plan":
        plan_path.write_text("plan_schema: invalid\n")
        lock.write(plan_path)
    elif defect == "invalid_yaml":
        plan_path.write_text("invalid: [\n")
        lock.write(plan_path)
    elif defect == "removed_field":
        disk_plan = {**world["plan"], "word_target": 10}
        plan_path.write_text(yaml.safe_dump(disk_plan))
        lock.write(plan_path)
    elif defect == "missing_words_lock":
        Path(f"{words_path}.lock").unlink()
    else:
        Path(f"{words_path}.lock").write_text("0" * 64 + "\n")
    # In-memory assembly inputs remain valid, but cannot replace locked disk state.
    from tests.build.test_fresh_retirement import snapshot

    before = snapshot(tmp_path)
    monkeypatch.setattr(assemble, "Sources", lambda: pytest.fail("Sources opened after invalid allowlist"))
    report = assemble.assemble_lesson(
        "a1", "sample-slug", 1, repo_root=tmp_path,
        draft_dict=world["draft"], plan_dict=world["plan"], pack_dict=world["pack"], words_dict=world["words"],
    )
    failure = report["failure"]
    assert report["ok"] is False
    assert failure["check"] == 9 and failure["passed"] is False
    assert failure["reason"].startswith(f"{failure['code']}: ")
    assert failure["layer"] == ("pack" if failure["code"] in {"lock_mismatch", "resolver_input_unavailable"} else "engine")
    assert failure["code"] == code
    assert not (tmp_path / "site/src/content/docs/a1/sample-slug/1.mdx").exists()
    assert snapshot(tmp_path) == before


def test_recap_keeps_paradigm_table_and_bilingual_dialogue_units_on_page():
    from scripts.build.fresh.assemble import assemble_expanded_document
    from tests.build.test_fresh_recap_contract import task

    # English labels are controlled layout data, not Ukrainian source claims.
    word = make_word_record(1, "model")
    teaching = {
        "id": "s1", "kind": "teach", "teach": "A model.", "evidence": ["T-1"],
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []}, "practice": [],
        "paradigm": {"id": "P-1", "word": "W-1", "forms": [word["forms"][0]["tags"]]},
    }
    closing = {"id": "s2", "kind": "recap", "task": task(), "evidence": ["T-1"],
               "uses": {"grammar": [], "vocabulary": ["W-1"]}, "practice": []}
    # Low-level expansion/render contract; plan pedagogical validation is separate.
    plan = {"arc_ref": {"position": 1}, "lessons": [{
        "n": 1, "steps": [teaching, closing], "inventory": {"vocabulary": {"core": []}},
    }]}
    draft = {"status": "ok", "steps": [
        {"id": "s1", "lead_in": "Meet the model.", "blocks": [
            {"kind": "paradigm", "ref": "P-1"},
            {"kind": "table", "rows": [["Form", "Use"], ["model", "context"]]},
            {"kind": "dialogue"},
        ]},
        {"id": "s2", "blocks": []},
    ], "dialogue": {"lines": [{"speaker": "One", "text": "First model."},
                                {"speaker": "Two", "text": "Second model."}],
                    "translation_en": ["First support.", "Second support."]}}
    pack, words = make_pack(texts=[make_text_record(1, "model")]), make_words_store(words=[word])
    expanded, provenance = assemble_expanded_document(draft, plan, pack, words, "a1", "unit", 1)
    page, mapping = _render_urok_markdown(draft, expanded, pack, words)
    assert "| model |" in page and "| model | context |" in page
    assert "First model." in page and "Second model." in page
    assert "First support." in page and "Second support." in page
    assert task()["instruction_en"] in page
    assert mapping.verify(page) == {i: u["text"] for i, u in enumerate(expanded["units"]) if u["tab"] == "urok"}
    assert any(s["ref"] == "W-1" and s["role"] == "record_print" for s in provenance["spans"])


@pytest.mark.parametrize("defect,code", [("status", "draft_status_not_ok"), ("lesson", "lesson_not_found"),
                                        ("paradigm", "paradigm_not_found"), ("word", "word_not_found"),
                                        ("form", "form_not_found")])
def test_expansion_refuses_unavailable_paradigm_inputs(defect, code):
    from scripts.build.fresh.assemble import assemble_expanded_document

    word = make_word_record(1, "model", forms=[{"form": "model", "tags": "noun"}])
    plan = {"arc_ref": {"position": 1}, "lessons": [{"n": 1, "steps": [
        {"id": "s1", "paradigm": {"id": "P-1", "word": "W-1", "forms": ["noun"]}},
    ]}]}
    draft = {"status": "ok", "steps": [{"id": "s1", "blocks": [{"kind": "paradigm", "ref": "P-1"}]}]}
    words = {"words": [word]}
    if defect == "status":
        draft["status"] = "evidence_gap"
    elif defect == "lesson":
        plan["lessons"] = []
    elif defect == "paradigm":
        plan["lessons"][0]["steps"] = []
    elif defect == "word":
        words["words"] = []
    else:
        word["forms"] = []
    with pytest.raises(AssemblerError) as caught:
        assemble_expanded_document(draft, plan, {}, words, "a1", "unit", 1)
    assert caught.value.code == code


@pytest.mark.parametrize("kind,item", [
    ("translate", {"prompt": "Choose a model.", "answer": "model", "options": ["model", "other"]}),
    ("translate", {"prompt": "Choose a model.", "options": [{"text": "model", "correct": True},
                                                            {"text": "other", "correct": False}]}),
    ("select", {"prompt": "Choose a model.", "options": [{"text": "model", "correct": True},
                                                         {"text": "other", "correct": False}]}),
    ("fill-in", {"prompt": "___", "answer": "model", "options": ["model", "other"]}),
    ("image-to-letter", {"letter": "model", "options": ["model", "other"]}),
])
def test_expansion_preserves_existing_activity_key_roles(kind, item):
    from scripts.build.fresh.assemble import assemble_expanded_document

    plan = {"arc_ref": {"position": 1}, "lessons": [{"n": 1, "steps": [{"id": "s1", "practice": ["a1"]}],
                                                    "activities": [{"id": "a1", "type": kind}]}]}
    draft = {"status": "ok", "steps": [], "activities": [{"id": "a1", "items": [item]}]}
    expanded, provenance = assemble_expanded_document(draft, plan, {}, {}, "a2", "unit", 1)
    options = [s for s in provenance["spans"] if s["role"] == "item_option"]
    assert [s["text"] for s in options] == ["model", "other"]
    assert [s["is_key"] for s in options] == [True, False]
    assert all(s["option_origin"] == "writer_typed" and s["step"] == "s1" for s in options)
    assert all(u["text"] for u in expanded["units"])


def test_assembly_rechecks_owned_excerpt_course_caps_for_reused_drafts(tmp_path, monkeypatch):
    """#10106: a reused draft skips preflight, so check 5 refuses it once site data pushes the source over cap."""
    import hashlib

    from scripts.build.fresh.assemble import _excerpt_course_failure, check_5_assembly
    from scripts.curriculum.evidence import publication

    file = "ulp-1-00-lesson-notes"
    record = {
        "id": "T-001",
        "source": {"kind": "textbook", "file": file, "chunk_id": f"{file}_l0001_w001"},
        "quote": "Synthetic gloss",
    }
    registry = publication.load_registry()
    registry[file]["publish"]["admitted_excerpts"] = [
        {
            "chunk_id": record["source"]["chunk_id"],
            "sha256": hashlib.sha256(record["quote"].encode("utf-8")).hexdigest(),
            "kind": "gloss",
            "unit": 1,
            "unit_chars": 3000,
        }
    ]
    # The admission lives only in the build root's registry, never in this checkout's (#13494 item e).
    seed_publication_registry(tmp_path, registry)
    plan = {"lessons": [{"n": 1, "steps": [{"id": "s1", "needs": ["quote"], "evidence": ["T-001"]}]}]}
    data = tmp_path / "site/src/data"
    data.mkdir(parents=True)
    (data / "lexicon-daily-pool.json").write_text("[]")
    later = [{"sentence": "s" * 1990, "provenance": {"locator": f"{file}_l0002_w001"}}]
    for rows, code in (([], None), (later, "excerpt_course_budget")):
        (data / "lexicon-sentence-inventory.json").write_text(json.dumps({"rows": rows}))
        failure = _excerpt_course_failure(plan, {"texts": [record]}, "a1", "syn", 1, tmp_path)
        assert (failure or {}).get("code") == code
    # run_lesson reuses a current draft through check_5_assembly directly, never assemble_lesson.
    draft = {"status": "ok", "steps": []}
    result = check_5_assembly(draft, plan, {"texts": [record]}, {}, "a1", "syn", 1, repo_root=tmp_path)
    assert not result.passed and result.reason.startswith("excerpt_course_budget:") and result.layer == "pack"


def test_practice_items_play_bound_clip_and_hide_model(tmp_path, monkeypatch):
    """Defect class: a practice model printed beside its clip before the learner checks, or a practice clip
    that is not a cited, credited, locally served pack audio record (synthetic, uncited or unattributed audio);
    a planned one-row practice that no draft can satisfy, or a plan/draft row-count mismatch reported as a
    terminal pack failure instead of a writer retry naming the activity and both counts; an after-Check
    comparison clip that plays before Check, binds to a hosted row, binds a clip that does not say the row's
    model, or turns a cited clip that is not local audio into a pack failure.
    """
    from copy import deepcopy
    from types import SimpleNamespace

    from scripts.build.fresh import assemble
    from scripts.build.fresh.draft_schema import activity_definitions
    from scripts.build.fresh.record_choices import ChoiceError, PracticeCountMismatch, materialize_activities

    word = make_word_record(1, "мама")
    words = make_words_store(words=[word])
    clip = make_video_record(1, "/audio/a1/letter-a.mp3", "Audio publisher")
    clip.update(
        models={"letters": ["А"], "words": [], "segment": None},
        audio_source={"author": "Speaker", "url": "https://example.test/credits"},
    )
    (tmp_path / "site/public/audio/a1").mkdir(parents=True)
    (tmp_path / "site/public/audio/a1/letter-a.mp3").write_bytes(b"ID3")
    pack = make_pack(videos=[clip])
    lesson = make_plan_lesson(
        1,
        [{"id": "s1", "kind": "teach", "introduces": {"letters": ["А"], "grammar": [], "vocabulary": []},
          "practice": ["a1"]}],
        core_words=[word], videos=[{"evidence": "V-1", "use": "By ear"}],
        activities=[{
            "id": "a1", "type": "observe", "placement": "inline", "focus": "Write each sound",
            "practice": [{"host": {"kind": "video", "ref": "V-1"}}, {}],
        }],
    )
    lesson["inventory"]["phonetics"] = {"letters": ["А"], "sounds": []}
    plan = make_plan(lessons=[lesson])
    draft = make_draft(steps=[{"id": "s1", "blocks": [
        {"kind": "video", "ref": "V-1", "target_record": "W-1"}, {"kind": "activity", "ref": "a1"},
    ]}])
    draft["activities"] = [{"id": "a1", "instruction": "Play the clip, then write.", "examples": ["А а", "А"],
                            "prompt": "Did your letters match?"}]
    draft["inputs"]["adapt_sha256"] = "a" * 64
    monkeypatch.setattr(
        assemble, "planned_state", lambda *a, **kw: SimpleNamespace(letters={}, cumulative_core_count=0, waiver=None)
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **kw: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]}
    )
    seed_publication_registry(tmp_path)

    def render(draft, plan, pack):
        expanded, provenance = assemble_expanded_document(
            draft, plan, pack, words, "a1", "sample-slug", 1, repo_root=tmp_path,
            ear_only_words=frozenset({"W-1"}), adapt_letters=frozenset({"а"}),
        )
        return check_9_stress_and_render(
            expanded, draft, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
            repo_root=tmp_path, provenance_doc=provenance, ear_only_words=frozenset({"W-1"}),
        )

    result = render(draft, plan, pack)
    assert result.passed, result.to_dict()
    observe = next(line for line in result.artifacts["mdx"].splitlines() if line.startswith("<Observe "))
    practice = json.loads(re.search(r"practice=\{JSON\.parse\(`(.*?)`\)\}", observe).group(1))
    heard = {"audio": {"src": "/audio/a1/letter-a.mp3",
                       "credit": {"text": "Audio: Speaker, Audio publisher", "url": "https://example.test/credits"}}}
    # The hostless second row says "А", which the cited clip models: it plays that clip only after Check (#8397).
    assert practice == [heard, {**heard, "afterCheck": True}]

    guided = deepcopy(plan)
    guided["lessons"][0]["activities"][0]["practice"][0]["guided"] = True
    guided_result = render(draft, guided, pack)
    assert guided_result.passed, guided_result.to_dict()
    guided_observe = next(line for line in guided_result.artifacts["mdx"].splitlines() if line.startswith("<Observe "))
    guided_practice = json.loads(re.search(r"practice=\{JSON\.parse\(`(.*?)`\)\}", guided_observe).group(1))
    assert guided_practice == [{**heard, "guided": True}, {**heard, "afterCheck": True}]

    plain = deepcopy(plan)
    del plain["lessons"][0]["activities"][0]["practice"]
    plain_result = render(draft, plain, pack)
    assert plain_result.passed, plain_result.to_dict()
    assert "practice=" not in plain_result.artifacts["mdx"]

    unattributed = deepcopy(pack)
    del unattributed["videos"][0]["audio_source"]
    with pytest.raises(ValueError, match="audio_attribution_missing: V-1"):
        render(draft, plan, unattributed)

    def refusal(mutate) -> str:
        plan_copy, pack_copy, draft_copy = deepcopy(plan), deepcopy(pack), deepcopy(draft)
        mutate(plan_copy["lessons"][0], pack_copy, draft_copy)
        with pytest.raises(ChoiceError) as error:
            materialize_activities(draft_copy, plan_copy["lessons"][0], pack_copy, words, repo_root=tmp_path)
        return str(error.value)

    assert refusal(lambda lesson, pack, draft: lesson["videos"].clear()) == "choice_video_not_cited"
    assert refusal(lambda lesson, pack, draft: pack["videos"][0].update(url="https://example.test/watch")) == (
        "practice_clip_requires_audio"
    )
    assert refusal(lambda lesson, pack, draft: pack["videos"][0].update(url="/audio/a1/missing.mp3")) == (
        "choice_clip_file_unavailable"
    )
    assert refusal(lambda lesson, pack, draft: lesson["activities"][0].update(type="quiz")) == "practice_not_admitted"

    # A plan/draft row-count disagreement is the writer's to fix (a retry), never a terminal pack failure,
    # and it names the activity and both counts.
    extra = deepcopy(draft)
    extra["activities"][0]["examples"].append("а")
    with pytest.raises(PracticeCountMismatch) as mismatch:
        materialize_activities(extra, plan["lessons"][0], pack, words, repo_root=tmp_path)
    assert (str(mismatch.value), mismatch.value.layer) == ("practice_count_mismatch", "writer")
    assert (mismatch.value.activity, mismatch.value.planned, mismatch.value.drafted) == ("a1", 2, 3)
    with pytest.raises(AssemblerError) as assembled:
        render(extra, plan, pack)
    assert (assembled.value.code, assembled.value.layer) == ("practice_count_mismatch", "writer")
    assert assembled.value.__cause__ is not None
    assert (assembled.value.__cause__.activity, assembled.value.__cause__.planned, assembled.value.__cause__.drafted) == (
        "a1", 2, 3
    )
    # The Check 5 gate row keeps the stable code and the activity, not the check number.
    gate_draft = deepcopy(extra)
    del gate_draft["inputs"]["adapt_sha256"]
    gate = check_5_assembly(
        gate_draft, plan, pack, words, "a1", "sample-slug", 1, repo_root=tmp_path,
        ear_only_words=frozenset({"W-1"}), adapt_letters=frozenset({"а"}),
    )
    assert (gate.passed, gate.check, gate.code, gate.layer, gate.activity) == (
        False, 5, "practice_count_mismatch", "writer", "a1"
    )

    # One planned guided row binds exactly one example: the draft schema, the assembler and the page agree.
    one_row = deepcopy(guided)
    del one_row["lessons"][0]["activities"][0]["practice"][1]
    single = deepcopy(draft)
    single["activities"][0]["examples"] = ["А а"]
    jsonschema.validate({"type": "observe", **single["activities"][0]}, activity_definitions("a1")["observe"])
    single_result = render(single, one_row, pack)
    assert single_result.passed, single_result.to_dict()
    single_observe = next(line for line in single_result.artifacts["mdx"].splitlines() if line.startswith("<Observe "))
    assert json.loads(re.search(r"practice=\{JSON\.parse\(`(.*?)`\)\}", single_observe).group(1)) == [
        {**practice[0], "guided": True}
    ]

    # A hostless row gets no clip when no cited clip says its example, and a cited clip that is not locally
    # served audio (even checked remote audio) is never bound after Check, so it cannot turn a writable row
    # into a pack failure.
    unheard = deepcopy(draft)
    unheard["activities"][0]["examples"] = ["А а", "А а"]
    unheard_result = render(unheard, plan, pack)
    assert unheard_result.passed, unheard_result.to_dict()
    unheard_observe = next(line for line in unheard_result.artifacts["mdx"].splitlines() if line.startswith("<Observe "))
    assert json.loads(re.search(r"practice=\{JSON\.parse\(`(.*?)`\)\}", unheard_observe).group(1)) == [heard, {}]
    hostless = deepcopy(plan["lessons"][0])
    hostless["activities"][0]["practice"] = [{}, {}]
    video_pack = deepcopy(pack)
    video_pack["videos"][0].update(url="https://example.test/letter-a.mp3", checked={"content_type": "audio/mpeg"})
    unbound, _ = materialize_activities(draft, hostless, video_pack, words, repo_root=tmp_path)
    assert unbound[0]["practice"] == [{}, {}]


def test_assemble_lesson_binds_previously_taught_letters_and_refuses_untaught_letters(tmp_path, monkeypatch):
    """Defect class: expansion or rendering loses the resolver's certified letter inventory."""
    from types import SimpleNamespace

    from scripts.build.fresh import assemble
    from scripts.curriculum.resolver.inputs import Allowlist

    seed_publication_registry(tmp_path)
    word = make_word_record(1, "мама", gloss_en="mother")
    declaration = {
        "kind": "letter", "options_from": "letters", "target_record": "W-1", "option_records": ["А", "М"],
    }
    lesson = make_plan_lesson(
        1, [{"id": "s1", "kind": "teach", "practice": ["a1"]}], core_words=[word],
        activities=[{"id": "a1", "type": "quiz", "placement": "inline", "item_kinds": [declaration]}],
    )
    lesson["inventory"]["phonetics"] = {"letters": ["А"], "sounds": []}
    plan = {"arc_ref": {"position": 2}, "lessons": [lesson]}
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "activity", "ref": "a1"}]}],
        activities=[{"id": "a1", "instruction": "Choose the first letter.", "items": [{
            "kind": "letter", "options_from": "letters", "question": "Which letter starts the word?",
            "option_why": ["It comes later.", "It starts the word."], "explanation": "Read the first letter.",
        }]}],
    )
    allowlist = Allowlist.from_records([word], letters={"А", "М"})
    monkeypatch.setattr(assemble, "load_allowlist", lambda *a, **k: allowlist)
    monkeypatch.setattr(assemble, "Sources", lambda: nullcontext(object()))
    monkeypatch.setattr(assemble, "resolve", lambda *a, **k: SimpleNamespace(tokens=[], failures=[]))
    monkeypatch.setattr(assemble, "planned_state", lambda *a, **k: SimpleNamespace(cumulative_core_count=0))
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **k: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **k: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]},
    )
    monkeypatch.setattr(assemble, "check_11_render", lambda *a, **k: assemble.CheckResult(check=11, passed=True))

    def build(site_dir):
        return assemble_lesson(
            "a1", "sample-slug", 1, repo_root=tmp_path, draft_dict=draft, plan_dict=plan,
            pack_dict=make_pack(), words_dict=make_words_store(words=[word]),
            output_dir=tmp_path / "state", site_dir=site_dir,
        )

    site = tmp_path / "accepted"
    report = build(site)
    assert report["ok"], report
    quiz = next(line for line in (site / "1.mdx").read_text().splitlines() if line.startswith("<Quiz "))
    assert assemble.component_props_from_jsx(quiz)["questions"][0]["options"] == [
        {"text": "А", "correct": False}, {"text": "М", "correct": True},
    ]

    declaration["option_records"][0] = "О"
    site = tmp_path / "refused"
    failure = build(site)["failure"]
    assert (failure["check"], failure["code"]) == (5, "choice_letter_not_planned")
    assert not (site / "1.mdx").exists()


def test_numeric_options_share_declared_drill_range():
    """Defect class: a numeric beat or stress option count derived from the key word's syllable count, which
    gives the answer away, or one drill offering different numeric ranges.
    """
    from copy import deepcopy

    from scripts.build.fresh.record_choices import ChoiceError, materialize_activities

    def word(number: int, lemma: str, stressed: str) -> dict[str, Any]:
        return make_word_record(number, lemma, forms=[{
            "form": lemma, "tags": "noun:inanim:f:v_naz", "stress_source": "ulif", "markers": [],
            "learner": True, "stressed": stressed,
        }])

    mama, moloko = word(1, "мама", "ма́ма"), word(2, "молоко", "молоко́")
    words = make_words_store(words=[mama, moloko])
    declarations = [
        {"kind": "feature", "options_from": "syllable-numbers", "target_record": "W-1"},
        {"kind": "feature", "options_from": "syllable-numbers", "target_record": "W-2"},
        {"kind": "feature", "options_from": "syllable-counts", "target_record": "W-1"},
    ]
    lesson = make_plan_lesson(
        1, [{"id": "s1", "kind": "teach"}], core_words=[mama, moloko],
        activities=[{"id": "a1", "type": "quiz", "placement": "workbook", "focus": "Beats",
                     "item_kinds": declarations}],
    )

    def options(lesson: dict[str, Any], sizes: list[int]) -> list[tuple[list[str], int]]:
        items = [
            {"kind": d["kind"], "options_from": d["options_from"], "question": "Which beat?",
             "explanation": "Listen again.", "option_why": ["Listen again."] * size}
            for d, size in zip(lesson["activities"][0]["item_kinds"], sizes, strict=True)
        ]
        activities, _ = materialize_activities({"activities": [{"id": "a1", "items": items}]}, lesson, make_pack(), words)
        return [(item["options"], item["correct"]) for item in activities[0]["items"]]

    # Without the plan field the key-derived counts stay byte-compatible: 2, 3 and 2+1 options.
    assert options(lesson, [2, 3, 3]) == [(["1", "2"], 0), (["1", "2", "3"], 2), (["1", "2", "3"], 1)]

    ranged = deepcopy(lesson)
    for declaration in ranged["activities"][0]["item_kinds"]:
        declaration["option_range"] = 4
    assert options(ranged, [4, 4, 4]) == [(["1", "2", "3", "4"], 0), (["1", "2", "3", "4"], 2),
                                          (["1", "2", "3", "4"], 1)]

    unequal = deepcopy(ranged)
    unequal["activities"][0]["item_kinds"][2]["option_range"] = 3
    with pytest.raises(ChoiceError, match="choice_option_range_not_shared"):
        options(unequal, [4, 4, 3])
    partial = deepcopy(ranged)
    del partial["activities"][0]["item_kinds"][2]["option_range"]
    with pytest.raises(ChoiceError, match="choice_option_range_not_shared"):
        options(partial, [4, 4, 3])
    short = deepcopy(ranged)
    for declaration in short["activities"][0]["item_kinds"]:
        declaration["option_range"] = 2
    with pytest.raises(ChoiceError, match="choice_option_range_excludes_key"):
        options(short, [2, 2, 2])


@pytest.mark.parametrize("trial_case", ["nontrial", "paired", "shared", "too_few", "too_many", "absent"])
def test_dialogue_line_audio_keeps_bounds_and_credit_on_the_matching_line(
    tmp_path: Path, monkeypatch, trial_case
):
    """Defect class: dialogue lines lose audio metadata, provenance or paired English support,
    or their trial Resources links appear under Videos or without a learner label and linked credit.
    """
    from copy import deepcopy
    from types import SimpleNamespace

    from scripts.build.fresh import assemble
    from scripts.build.fresh.a1_trial import A1TrialLesson

    word = make_word_record(1, "привіт", gloss_en="hi")
    words = make_words_store(words=[word])
    clip1 = make_video_record(1, "/audio/a1/l1-line1.mp3", "Ukrainian Lessons Podcast")
    clip1["title"] = "Привіт (Hi)"
    clip1["audio_source"] = {"author": "Anna Ohoiko", "url": "https://www.ukrainianlessons.com/episode1/"}
    clip1["models"] = {"letters": [], "words": ["W-1"], "segment": "0.12–0.27"}
    clip2 = make_video_record(2, "/audio/a1/l1-line2.mp3", "Ukrainian Lessons Podcast")
    clip2["audio_source"] = {"author": "Anna Ohoiko", "url": "https://www.ukrainianlessons.com/episode1/"}
    clip3 = make_video_record(3, "https://www.buzzsprout.com/episode.mp3#t=21.5,23", "Second Publisher")
    clip3["title"] = "A greeting from another speaker"
    clip3["checked"] = {
        "http_status": 200,
        "final_url": clip3["url"],
        "content_type": "audio/mpeg",
        "date": "2026-12-15",
    }
    clip3["audio_source"] = {"author": "Guest Speaker", "url": "https://cdn.example.test/credits"}

    audio_dir = tmp_path / "site" / "public" / "audio" / "a1"
    audio_dir.mkdir(parents=True)
    (audio_dir / "l1-line1.mp3").write_bytes(b"ID3line1")
    (audio_dir / "l1-line2.mp3").write_bytes(b"ID3line2")
    video = make_video_record(4, "https://www.youtube.com/watch?v=abcdefghijk", "Video publisher")
    video["title"] = "A conversation on video"
    pack = make_pack(videos=[clip1, clip2, clip3, video])

    lesson = make_plan_lesson(
        1,
        [{"id": "s1", "kind": "teach"}],
        core_words=[word],
        videos=[{"evidence": clip["id"], "use": "For review"} for clip in (clip1, clip2, clip3, video)],
    )
    plan = make_plan(lessons=[lesson])
    seed_publication_registry(tmp_path)
    monkeypatch.setattr(
        assemble, "planned_state", lambda *a, **kw: SimpleNamespace(letters={}, cumulative_core_count=0, waiver=None)
    )
    monkeypatch.setattr(lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        lesson_lock, "compute_lesson_lock", lambda *a, **kw: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]}
    )

    draft_silent = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "dialogue"}]}],
        dialogue={
            "lines": [
                {"speaker": "Оксана", "text": "Привіт!"},
                {"speaker": "Тарас", "text": "Привіт!"},
            ],
            "translation_en": ["Hi!", "Hi!"],
        },
    )
    exp_silent, prov_silent = assemble_expanded_document(
        draft_silent, plan, pack, words, "a1", "sample-slug", 1, repo_root=tmp_path
    )
    res_silent = check_9_stress_and_render(
        exp_silent, draft_silent, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
        repo_root=tmp_path, provenance_doc=prov_silent,
    )
    assert res_silent.passed, res_silent.to_dict()
    assert "audioUrl" not in res_silent.artifacts["mdx"]
    assert "Audio: Anna Ohoiko" not in res_silent.artifacts["mdx"]

    draft_audio = deepcopy(draft_silent)
    draft_audio["dialogue"]["lines"][0]["audio_ref"] = "V-1"
    draft_audio["dialogue"]["lines"][1]["audio_ref"] = "V-2"
    draft_audio["dialogue"]["lines"].append({"speaker": "Олена", "text": "Привіт!", "audio_ref": "V-3"})
    translations = ["Hi!", "Hello there!", "Hello again!"]
    draft_audio["dialogue"]["translation_en"] = translations.copy()
    trial = None
    if trial_case != "nontrial":
        trial = A1TrialLesson(
            "sample-slug", 1, "opener", "trial.yaml", "0" * 64, "fixture", "after the trial",
            print_with_support=trial_case in {"paired", "shared"}, planned_word_tiers=False,
            writer_step_freedom=False, reviewer_judges_structure=False,
        )
    if trial_case == "shared":
        # Every turn says the same words, so the same English would otherwise print under each of them.
        translations = ["Hi!"] * 3
        draft_audio["dialogue"]["translation_en"] = translations.copy()
    elif trial_case == "too_few":
        draft_audio["dialogue"]["translation_en"].pop()
    elif trial_case == "too_many":
        draft_audio["dialogue"]["translation_en"].append("Extra line")
    elif trial_case == "absent":
        del draft_audio["dialogue"]["translation_en"]
    exp_audio, prov_audio = assemble_expanded_document(
        draft_audio, plan, pack, words, "a1", "sample-slug", 1, repo_root=tmp_path, trial=trial
    )
    site_dir = tmp_path / "generated"
    res_audio = check_9_stress_and_render(
        exp_audio, draft_audio, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
        repo_root=tmp_path, provenance_doc=prov_audio, trial=trial, site_dir=site_dir,
    )
    if trial_case in {"too_few", "too_many"}:
        assert not res_audio.passed
        assert res_audio.code == "translation_en_length"
        assert f"{len(draft_audio['dialogue']['translation_en'])} English lines for 3 dialogue turns" in res_audio.reason
        assert not site_dir.exists()
        return
    assert res_audio.passed, res_audio.to_dict()
    mdx = (site_dir / "1.mdx").read_text(encoding="utf-8")
    # Trial learners must reach the gloss deck before the reference cards.
    vocabulary = mdx.split('<TabItem label="Словник — Vocabulary">', 1)[1].split("</TabItem>", 1)[0]
    assert '"front":"привіт","back":"hi"' in vocabulary
    if trial is not None:
        assert vocabulary.index("<FlashcardDeck") < vocabulary.index("<VocabCard")
        assert 'title="Word reference"' in vocabulary
    else:
        assert vocabulary.index("<VocabCard") < vocabulary.index("<FlashcardDeck")
    dlg_jsx = re.search(r"<DialogueBox[\s\S]*?/>", mdx)
    assert dlg_jsx is not None
    props = assemble.component_props_from_jsx(dlg_jsx.group(0))
    exchanges = props["exchanges"]
    assert [(ex["speaker"], ex["text"]) for ex in exchanges] == [
        (line["speaker"], line["text"]) for line in draft_audio["dialogue"]["lines"]
    ]
    if trial_case == "paired":
        assert [ex["translationEn"] for ex in exchanges] == translations
        # A checked audio URL must render under Audio with a beginner label and linked publisher credit.
        resources = mdx.split('<TabItem label="Ресурси — Resources">', 1)[1].split("</TabItem>", 1)[0]
        videos, audio = resources.split("🎧 Audio", 1)
        assert "📺 Videos" in videos and video["title"] in videos
        assert clip1["url"] not in videos and clip3["url"] not in videos
        assert '<a href={"/audio/a1/l1-line1.mp3"}>Hi</a>' in audio
        assert '<a href={"https://www.ukrainianlessons.com/episode1/"}>Audio: Anna Ohoiko, Ukrainian Lessons Podcast</a>' in audio
        assert f'<a href={{"{clip3["url"]}"}}>{clip3["title"]}</a>' in audio
        assert clip2["url"] not in resources and "№ " not in resources
        assert [(unit["block"], unit["text"]) for unit in exp_audio["units"] if unit["tab"] == "resursy"] == [
            ("res_V-1", "Hi"), ("res_V-3", clip3["title"]), ("res_V-4", video["title"]),
        ]
    else:
        assert all("translationEn" not in ex for ex in exchanges)
    assert props.get("en") == {"nontrial": "\n".join(translations), "shared": "Hi!"}.get(trial_case)
    assert [ex["audioUrl"] for ex in exchanges] == [
        "/audio/a1/l1-line1.mp3",
        "/audio/a1/l1-line2.mp3",
        clip3["url"],
    ]
    assert [(ex.get("audioStart"), ex.get("audioEnd")) for ex in exchanges] == [
        (0.12, 0.27), (None, None), (21.5, 23),
    ]
    assert [ex["audioEpisode"] for ex in exchanges] == [
        "Audio: Anna Ohoiko, Ukrainian Lessons Podcast",
        "Audio: Anna Ohoiko, Ukrainian Lessons Podcast",
        "Audio: Guest Speaker, Second Publisher",
    ]
    assert [ex["audioSourceUrl"] for ex in exchanges] == [
        clip1["audio_source"]["url"], clip2["audio_source"]["url"], clip3["audio_source"]["url"],
    ]

    if trial_case == "shared":
        # Different words keep English under every turn, even when the English is the same, and still refuse without it.
        draft_audio["dialogue"]["lines"][1]["text"] = "Слава!"
        for english, code in ((translations, None), (["Hi!", "", "Hi!"], "a1_trial_dialogue_translation_missing")):
            draft_audio["dialogue"]["translation_en"] = english
            exp, prov = assemble_expanded_document(
                draft_audio, plan, pack, words, "a1", "sample-slug", 1, repo_root=tmp_path, trial=trial
            )
            result = check_9_stress_and_render(
                exp, draft_audio, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
                repo_root=tmp_path, provenance_doc=prov, trial=trial,
            )
            assert result.code == code, result.to_dict()
            if code is None:
                assert result.artifacts["mdx"].count('"translationEn":"Hi!"') == 3
        return

    # Check 9 also fails closed and names the line if a recording becomes unavailable after Check 5.
    (audio_dir / "l1-line2.mp3").unlink()
    res_missing = check_9_stress_and_render(
        exp_audio, draft_audio, plan, pack, words, {"tokens": []}, "a1", "sample-slug", 1,
        repo_root=tmp_path, provenance_doc=prov_audio,
    )
    assert not res_missing.passed
    assert res_missing.code == "dialogue_audio_file_missing"
    assert "dialogue line 2" in res_missing.reason


@pytest.mark.parametrize(
    ("case", "expected_code", "expected_layer"),
    [
        ("raw_url", "dialogue_audio_invalid", "writer"),
        ("missing_record", "video_not_found", "pack"),
        ("not_playable", "dialogue_audio_unplayable", "pack"),
        ("invalid_audio_url", "dialogue_audio_unplayable", "pack"),
        ("invalid_range", "dialogue_audio_unplayable", "pack"),
        ("conflicting_ranges", "dialogue_audio_unplayable", "pack"),
        ("missing_file", "dialogue_audio_file_missing", "pack"),
        ("empty_file", "dialogue_audio_file_missing", "pack"),
        ("missing_credit", "audio_attribution_missing", "pack"),
        ("invalid_credit", "audio_attribution_invalid", "pack"),
    ],
)
def test_dialogue_line_audio_refuses_bad_record_and_names_line(
    tmp_path: Path, case: str, expected_code: str, expected_layer: str
):
    """Defect class: missing, unplayable, file-absent, or uncredited dialogue audio slips past assembly
    without stopping the build and naming the offending line (AC-03).
    """
    word = make_word_record(1, "привіт", gloss_en="hi")
    words = make_words_store(words=[word])
    ok_clip = make_video_record(1, "/audio/a1/ok.mp3", "Publisher")
    ok_clip["audio_source"] = {"author": "Speaker", "url": "https://example.test/credits"}
    audio_dir = tmp_path / "site" / "public" / "audio" / "a1"
    audio_dir.mkdir(parents=True)
    (audio_dir / "ok.mp3").write_bytes(b"ID3ok")
    (audio_dir / "empty.mp3").write_bytes(b"")

    videos = [ok_clip]
    line2_ref: Any = "V-2"
    if case == "raw_url":
        line2_ref = "https://example.test/raw.mp3"
    elif case == "missing_record":
        line2_ref = "V-99"
    elif case == "not_playable":
        bad = make_video_record(2, "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "Publisher")
        bad["audio_source"] = {"author": "Speaker", "url": "https://example.test/credits"}
        videos.append(bad)
    elif case in {"invalid_audio_url", "invalid_range", "conflicting_ranges"}:
        url = (
            "https://user@www.buzzsprout.com/episode.mp3"
            if case == "invalid_audio_url"
            else "https://www.buzzsprout.com/episode.mp3#t=10,12"
        )
        bad = make_video_record(2, url, "Publisher")
        bad["checked"] = {
            "http_status": 200, "final_url": bad["url"], "content_type": "audio/mpeg", "date": "2026-12-15",
        }
        bad["models"] = {"letters": [], "words": ["W-1"], "segment": "4–4" if case == "invalid_range" else "10–13"}
        bad["audio_source"] = {"author": "Speaker", "url": "https://example.test/credits"}
        videos.append(bad)
    elif case == "missing_file":
        bad = make_video_record(2, "/audio/a1/absent.mp3", "Publisher")
        bad["audio_source"] = {"author": "Speaker", "url": "https://example.test/credits"}
        videos.append(bad)
    elif case == "empty_file":
        bad = make_video_record(2, "/audio/a1/empty.mp3", "Publisher")
        bad["audio_source"] = {"author": "Speaker", "url": "https://example.test/credits"}
        videos.append(bad)
    elif case == "missing_credit":
        bad = make_video_record(2, "/audio/a1/ok.mp3", "Publisher")
        videos.append(bad)
    elif case == "invalid_credit":
        bad = make_video_record(2, "/audio/a1/ok.mp3", "Publisher")
        bad["audio_source"] = {"author": "Speaker", "url": "https://user@example.test/credits"}
        videos.append(bad)

    pack = make_pack(videos=videos)
    plan = make_plan(lessons=[make_plan_lesson(1, [{"id": "s1", "kind": "teach"}], core_words=[word])])
    seed_publication_registry(tmp_path)
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "dialogue"}]}],
        dialogue={
            "lines": [
                {"speaker": "Оксана", "text": "Привіт!", "audio_ref": "V-1"},
                {"speaker": "Тарас", "text": "Привіт!", "audio_ref": line2_ref},
            ]
        },
        validate=False,
    )

    c5 = check_5_assembly(draft, plan, pack, words, "a1", "sample-slug", 1, repo_root=tmp_path)
    assert not c5.passed
    assert c5.code == expected_code
    assert c5.layer == expected_layer
    assert "dialogue line 2" in c5.reason


def test_dialogue_lines_without_audio_reports_missing_printed_lines():
    """Defect class: trial-gate helper misses an unrecorded printed dialogue line or falsely reports
    lines when no dialogue block is placed (AC-04).
    """
    from scripts.build.fresh.assemble import dialogue_lines_without_audio

    draft = {
        "steps": [{"id": "s1", "blocks": [{"kind": "dialogue"}]}],
        "dialogue": {
            "lines": [
                {"speaker": "Оксана", "text": "Привіт!", "audio_ref": "V-1"},
                {"speaker": "Тарас", "text": "Добрий день!"},
                {"speaker": "Олена", "text": "Бувай!", "audio_ref": ""},
            ]
        },
    }
    assert dialogue_lines_without_audio(draft) == [
        (2, "Тарас", "Добрий день!"),
        (3, "Олена", "Бувай!"),
    ]

    # Once every line carries audio_ref, none are reported.
    draft["dialogue"]["lines"][1]["audio_ref"] = "V-2"
    draft["dialogue"]["lines"][2]["audio_ref"] = "V-3"
    assert dialogue_lines_without_audio(draft) == []

    # When no step places a dialogue block, nothing is printed.
    unplaced = {
        "steps": [{"id": "s1", "blocks": [{"kind": "tip", "text": "No dialogue here."}]}],
        "dialogue": {"lines": [{"speaker": "Тарас", "text": "Добрий день!"}]},
    }
    assert dialogue_lines_without_audio(unplaced) == []


def test_picture_captions_use_locked_fields_and_do_not_leak_the_blind_check(tmp_path):
    from tests.curriculum.evidence.test_pack import picture_pair

    images = picture_pair(tmp_path)
    images[0].update(adapted=True, adaptation="Cropped", owner='Archive "B"')
    draft = {"steps": [{"id": "s1", "blocks": [{"kind": "image", "refs": ["I-1", "I-2"]}]}]}
    mdx, _ = _render_urok_markdown(draft, {}, {"images": images}, {}, repo_root=tmp_path)
    sourced, drawn = mdx.split("</figure>")[:2]
    assert 'alt={"Solid orange square"}' in sourced and '<strong>{"Card 1"}</strong>' in sourced
    assert "Cropped" in sourced and images[0]["source_url"] in sourced and images[0]["license_url"] in sourced
    assert "Drawn by Learn Ukrainian with Pillow" in drawn
    assert "https:" not in drawn and "Independent fixture reviewer" not in drawn and "W-001" not in drawn
    with pytest.raises(AssemblerError, match="missing picture"):
        _render_urok_markdown(draft, {}, {"images": images[1:]}, {}, repo_root=tmp_path)
