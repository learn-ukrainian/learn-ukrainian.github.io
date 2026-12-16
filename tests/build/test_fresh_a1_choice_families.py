"""Schema-backed check-7 routing witnesses, including non-object containers.

These are structural stimuli, not held-out Ukrainian or learner evidence.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from jsonschema import Draft7Validator

from scripts.build.fresh import runner
from tests.curriculum.resolver.evidence_helpers import receipt_sources  # noqa: F401

SCHEMA = json.loads((Path(__file__).resolve().parents[2] / "schemas/activities-a1.schema.json").read_text())
EXPLANATION = "Follow the displayed model."
CHOICE = {
    "kind": "comprehension",
    "host": {"kind": "dialogue"},
    "options": ["first", "second"],
    "option_why": ["Matches the model.", "Differs from the model."],
    "explanation": EXPLANATION,
}
# Minimal equivalents of the report's family stimuli; every entry is validated
# against the actual A1 array schema before it reaches check 7.
FAMILIES = {
    "anagram": {"items": [{"letters": ["a", "b"], "answer": "ab", "explanation": EXPLANATION}]},
    "classify": {"categories": [{"label": "one", "items": ["a"]}, {"label": "two", "items": ["b"]}]},
    "count-syllables": {"items": [{"word": "model", "correct": 2, "explanation": EXPLANATION}]},
    "divide-words": {"items": [{"word": "model", "answer": "mo-del", "explanation": EXPLANATION}]},
    "error-correction": {
        "items": [{**CHOICE, "sentence": "second", "error": "second", "correction": "first", "error_ref": "E-001"}]
    },
    "fill-in": {"items": [{**CHOICE, "sentence": "___", "answer": "first"}]},
    "group-sort": {"groups": [{"label": "one", "items": ["a"]}, {"label": "two", "items": ["b"]}]},
    "image-to-letter": {"items": [{**CHOICE, "image": "model.png", "letter": "first"}]},
    "letter-grid": {"letters": [{"upper": "A", "lower": "a"}]},
    "match-up": {
        "left_role": "question",
        "right_role": "answer",
        "pairs": [
            {"left": "one?", "right": "one", "why": EXPLANATION},
            {"left": "two?", "right": "two", "why": EXPLANATION},
        ],
    },
    "observe": {"examples": ["first", "second"], "prompt": "Notice the pattern."},
    "odd-one-out": {
        "items": [
            {
                k: v
                for k, v in {
                    **CHOICE,
                    "words": ["first", "second", "third"],
                    "correct": 0,
                    "option_why": ["Matches the model.", "Differs from the model.", "Differs from the model."],
                }.items()
                if k != "options"
            }
        ]
    },
    "order": {"items": ["first", "second"], "correct_order": [1, 0], "explanation": EXPLANATION},
    "phrase-table": {"groups": [{"label": "one", "phrases": ["first"]}]},
    "pick-syllables": {
        "syllables": ["first", "second"],
        "correctIndices": [0, 1],
        "category": "model",
        "explanation": EXPLANATION,
    },
    "quiz": {"items": [{**CHOICE, "question": "Choose the model.", "correct": 0}]},
    "translate": {
        "items": [
            {
                **CHOICE,
                "source": "model",
                "options": [{"text": "first", "correct": True}, {"text": "second", "correct": False}],
            }
        ]
    },
    "true-false": {
        "items": [{k: v for k, v in {**CHOICE, "statement": "model", "correct": True}.items() if k != "options"}]
    },
    "unjumble": {"items": [{"words": ["first", "second"], "answer": "second first", "explanation": EXPLANATION}]},
    "watch-and-repeat": {"items": [{"video": "https://example.org/model", "explanation": EXPLANATION}]},
}
CHOICE_FAMILIES = ("error-correction", "fill-in", "image-to-letter", "odd-one-out", "quiz", "translate", "true-false")


def _activity(typ: str) -> dict:
    return copy.deepcopy({"id": "a1", "type": typ, "instruction": "Follow the model.", **FAMILIES[typ]})


def _check(tmp_path: Path, activity: dict, *, planned: bool = False, host: bool = True) -> dict:
    Draft7Validator(SCHEMA).validate([activity])
    typ = activity["type"]
    draft_activity = {key: value for key, value in activity.items() if not (planned and key == "type")}
    return runner.check_7_a1_choices(
        {
            "activities": [draft_activity],
            **({"dialogue": {"lines": [{"speaker": "Олена", "text": "Привіт!"}]}} if host else {}),
            "steps": [
                {
                    "blocks": [
                        *([{"kind": "dialogue"}, {"kind": "quote", "ref": "T-1"}] if host else []),
                        {"kind": "activity", "ref": "a1"},
                    ]
                }
            ],
        },
        {"activities": [{"id": "a1", "type": typ}], "dialogue": {"step": "s1"}},
        {"words": []},
        SimpleNamespace(tokens=[]),
        state_dir=tmp_path,
        lesson_n=1,
        vesum_lookup=lambda forms: {form: [] for form in forms},
    )


@pytest.mark.parametrize("typ", FAMILIES)
@pytest.mark.parametrize("planned", [False, True], ids=["inline-type", "planned-type"])
def test_schema_family_witness_passes_check_7(tmp_path: Path, typ: str, planned: bool) -> None:
    assert _check(tmp_path, _activity(typ), planned=planned)["status"] == "passed"


@pytest.mark.parametrize("typ", CHOICE_FAMILIES)
@pytest.mark.parametrize("planned", [False, True], ids=["inline-type", "planned-type"])
def test_choice_family_is_checked_instead_of_skipped(tmp_path: Path, typ: str, planned: bool) -> None:
    activity = _activity(typ)
    # Put an unmarked item first: it must not hide the later marked choice.
    unmarked = copy.deepcopy(activity["items"][0])
    unmarked.pop("kind")
    activity["items"].insert(0, unmarked)
    row = _check(tmp_path, activity, planned=planned, host=False)
    assert (row["status"], row["code"], row["token"]) == ("failed", "comprehension_host_ineligible", "1")


@pytest.mark.parametrize("typ", ["fill-in", "error-correction", "translate"])
def test_production_item_without_options_has_no_choice_semantics(tmp_path: Path, typ: str) -> None:
    activity = _activity(typ)
    item = activity["items"][0]
    item.pop("options")
    item.pop("kind")
    assert _check(tmp_path, activity)["status"] == "passed"


def test_group_sort_string_items_with_form_feature_fail_without_record(tmp_path: Path) -> None:
    activity = _activity("group-sort")
    activity["grouping_feature"] = "Case"
    for group, value in zip(activity["groups"], ["Nom", "Gen"], strict=True):
        group["value"] = value
    assert _check(tmp_path, activity)["code"] == "group_entry_record_missing"


@pytest.mark.parametrize("key", ["words", "jumbled", "prompt", "scrambled"])
@pytest.mark.parametrize("value", ["first second", ["first", "second"]])
def test_unjumble_string_and_array_aliases_pass_check_7(tmp_path: Path, key: str, value) -> None:
    activity = _activity("unjumble")
    item = activity["items"][0]
    item.pop("words")
    item[key] = value
    assert _check(tmp_path, activity)["status"] == "passed"


def test_schema_allowed_classify_remains_forbidden_by_fresh_check_4(tmp_path: Path) -> None:
    activity = _activity("classify")
    assert _check(tmp_path, activity)["status"] == "passed"
    row, _ = runner.check_4_activities(
        {"activities": [activity]}, {"activities": [{"id": "a1", "type": "classify"}]}, {}, {}, level="a1"
    )
    assert row["code"] == "classify_forbidden"


def test_unknown_family_fails_closed(tmp_path: Path) -> None:
    row = runner.check_7_a1_choices(
        {"activities": [{"id": "a1", "items": []}]},
        {"activities": [{"id": "a1", "type": "unknown"}]},
        {},
        SimpleNamespace(tokens=[]),
        state_dir=tmp_path,
        lesson_n=1,
    )
    assert row["code"] == "choice_activity_type_invalid"


def test_multiple_choice_alias_keeps_existing_quiz_checks(tmp_path: Path) -> None:
    activity = _activity("quiz")
    row = runner.check_7_a1_choices(
        {"activities": [{key: value for key, value in activity.items() if key != "type"}]},
        {"activities": [{"id": "a1", "type": "multiple-choice"}]},
        {},
        SimpleNamespace(tokens=[]),
        state_dir=tmp_path,
        lesson_n=1,
    )
    assert row["code"] == "comprehension_host_ineligible"


def _record_choice_world(tmp_path: Path) -> tuple[dict, dict, dict]:
    """Synthetic store forms and media. These fixtures assert bindings, not language facts."""
    import hashlib
    import wave

    from scripts.build.fresh.record_choices import VOWELS
    from scripts.curriculum.evidence.publication import OWNED_RIGHTS_FILE, REGISTRY_FILE

    letters = [letter.upper() for letter in sorted(VOWELS)[:3]]
    first, second = (letter.lower() for letter in letters[:2])
    form = first + second
    words = {
        "words": [
            {
                "id": "W-001", "lemma": form, "gloss_en": "first meaning",
                "forms": [{"form": form, "tags": "fixture", "learner": True, "stressed": form + "\u0301", "stress_source": "ulif"}],
            },
            {
                "id": "W-002", "lemma": second, "gloss_en": "second meaning",
                "forms": [{"form": second, "tags": "fixture", "learner": True}],
            },
        ],
    }
    directory = tmp_path / "site" / "public"
    directory.mkdir(parents=True, exist_ok=True)
    for path, content in (
        (OWNED_RIGHTS_FILE, "schema: 1\nsources: {fixture: {rights: owned_cite_only}}\n"),
        (REGISTRY_FILE, "sources: {}\n"),
    ):
        policy = tmp_path / path
        policy.parent.mkdir(parents=True, exist_ok=True)
        policy.write_text(content, encoding="utf-8")
    pack = {"videos": [], "images": [], "texts": [{"id": "T-201"}]}
    for index in (1, 2):
        word_id = f"W-{index:03d}"
        with wave.open(str(directory / f"choice-{index}.wav"), "wb") as clip:
            clip.setparams((1, 1, 8000, 0, "NONE", "not compressed"))
            clip.writeframes(bytes([127 + index]) * 800)
        pack["videos"].append({"id": f"V-{index}", "url": f"/choice-{index}.wav", "models": {"words": [word_id]}})
        picture = directory / f"choice-{index}.svg"
        picture.write_text(f'<svg xmlns="http://www.w3.org/2000/svg"><title>Card {index}</title></svg>', encoding="utf-8")
        pack["images"].append({
            "id": f"I-{index}", "file": f"site/public/{picture.name}", "sha256": hashlib.sha256(picture.read_bytes()).hexdigest(),
            "alt_en": f"Card {index}", "depicts": [word_id], "author": "Fixture", "owner": "Fixture",
            "license": "CC0-1.0", "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        })
    lesson = {
        "inventory": {
            "phonetics": {"letters": letters},
            "vocabulary": {"core": [{"evidence": "W-001"}, {"evidence": "W-002"}]},
        },
        "videos": [{"evidence": row["id"]} for row in pack["videos"]],
        "steps": [{
            "id": "s1", "kind": "teach", "evidence": ["I-1", "I-2", "T-201"], "practice": ["a1"],
        }],
    }
    return lesson, pack, words


def _exercise_record_choice(tmp_path, typ, declaration, expected, key, mutate, reason):
    from scripts.build.fresh.assemble import (
        apply_stress,
        apply_stress_to_activities,
        check_5_assembly,
        component_props_from_jsx,
    )
    from scripts.build.fresh.draft_schema import validate_draft
    from scripts.build.fresh.record_choices import materialize_activities
    from scripts.yaml_activities import ActivityParser
    from tests.build.test_fresh_draft_schema import load_fixture

    lesson, pack, words = _record_choice_world(tmp_path)
    lesson["activities"] = [{"id": "a1", "type": typ, "item_kinds": [declaration]}]
    item = {
        "kind": declaration["kind"], "options_from": declaration["options_from"], "question": "Choose the match.",
        "explanation": "Compare the model with the choices.", "option_why": ["Compare this choice."] * len(expected),
    }
    draft, _ = load_fixture("a1")
    draft.pop("dialogue", None)
    draft["activities"] = [{"id": "a1", "instruction": "Compare these choices.", "items": [item]}]
    draft["consolidation"]["activities"] = []
    draft["steps"] = [{
        "id": "s1", "blocks": [
            {"kind": "tip", "text": "The line marks the exit."},
            {"kind": "video", "ref": "V-1"}, {"kind": "activity", "ref": "a1"},
        ],
    }]
    assert validate_draft(draft, "a1", activity_types={"a1": typ}) == []

    def check():
        return runner.check_7_a1_choices(
            draft, lesson, words, SimpleNamespace(tokens=[]), state_dir=tmp_path, lesson_n=1, sources=object(), pack=pack,
        )

    passed = check()
    assert passed["status"] == "passed"
    assembled = check_5_assembly(
        draft, {"arc_ref": {"position": 2}, "lessons": [{**lesson, "n": 2}]},
        pack, words, "a1", "fixture-module", 2, repo_root=tmp_path,
    )
    assert assembled.passed, assembled.reason
    spans = [
        span for span in assembled.artifacts["provenance"]["spans"]
        if span["option_origin"] == "record_derived"
    ]
    assert [(span["text"], span["is_key"]) for span in spans] == [
        (option, i == key) for i, option in enumerate(expected)
    ]
    rows, resolved = materialize_activities(draft, lesson, pack, words, repo_root=tmp_path)
    choice = resolved["a1", 0]
    assert ([option.text for option in choice.options], choice.key) == (expected, key)
    if declaration["options_from"] in ("beats", "syllable-numbers"):
        expanded = assembled.artifacts["expanded_doc"]
        form = words["words"][0]["forms"][0]
        index, cue = next(
            (i, unit) for i, unit in enumerate(expanded["units"])
            if unit["role"] == "item_prompt" and unit["text"].endswith(form["form"])
        )
        selected = {"stressed": form["stressed"]}
        stressed = apply_stress(expanded, {"tokens": [{
            "unit_index": index, "offset": cue["text"].rindex(form["form"]),
            "token": form["form"], "selected": selected,
        }]})
        assert stressed["units"][index]["text"].endswith(form["stressed"])
        rows, pieces = apply_stress_to_activities(rows, stressed, str, activity_types={"a1": typ})
        assert pieces[index] == f"Choose the match. {form['form']}"
        assert stressed["units"][index]["text"] == pieces[index]
    parser = ActivityParser()
    props = component_props_from_jsx(parser.to_mdx([parser._parse_activity({**rows[0], "type": typ})]))
    if typ == "quiz":
        assert props["questions"][0]["options"] == [{"text": text, "correct": i == key} for i, text in enumerate(expected)]
        if any(option.media for option in choice.options):
            assert props["questions"][0]["option_media"] == [option.media for option in choice.options]
        if declaration["options_from"] in ("beats", "syllable-numbers"):
            assert props["questions"][0]["question"] == f"Choose the match. {form['form']}"
    elif typ == "image-to-letter":
        assert props["items"][0]["answer"] == expected[key]
        assert props["items"][0]["cue_image"]["src"] == "/choice-1.svg"
    else:
        assert (props["items"][0]["words"], props["items"][0]["correct"]) == (expected, key)

    mutate(draft, lesson, pack, words)
    rejected = check()
    assert (rejected["check"], rejected["status"], rejected["code"]) == (7, "failed", reason)
    print(f"{typ}/{declaration['options_from']}: check_7 {passed['status']}; changed input {rejected['status']} {reason}")


def test_listening_choices_refuse_uncited_clips_typed_glosses_and_unbound_pictures(tmp_path):
    host = {"kind": "video", "ref": "V-1"}
    base = {"kind": "listening", "target_record": "W-001"}
    _exercise_record_choice(
        tmp_path, "quiz", {**base, "options_from": "clips", "option_records": ["V-2", "V-1"]}, ["Clip 1", "Clip 2"], 1,
        lambda draft, lesson, pack, words: lesson["videos"].pop(), "choice_video_not_cited",
    )
    _exercise_record_choice(
        tmp_path, "quiz", {**base, "options_from": "clips", "option_records": ["V-1", "V-2"]}, ["Clip 1", "Clip 2"], 0,
        lambda draft, lesson, pack, words: pack["videos"][0]["models"].update(words="W-001"), "listening_model_invalid",
    )
    _exercise_record_choice(
        tmp_path, "quiz", {**base, "options_from": "glosses", "host": host, "option_records": ["W-002", "W-001"]},
        ["second meaning", "first meaning"], 1,
        lambda draft, lesson, pack, words: draft["activities"][0]["items"][0].update(options=["Typed", "Other"]),
        "choice_writer_values_supplied",
    )
    _exercise_record_choice(
        tmp_path, "quiz", {**base, "options_from": "images", "host": host, "option_records": ["I-2", "I-1"]},
        ["Card 2", "Card 1"], 1,
        lambda draft, lesson, pack, words: pack["images"][0].update(depicts=["W-002"]), "choice_key_not_unique",
    )
    _exercise_record_choice(
        tmp_path, "quiz", {**base, "options_from": "clips", "option_records": ["V-1", "V-2"]}, ["Clip 1", "Clip 2"], 0,
        lambda draft, lesson, pack, words: lesson["activities"][0]["item_kinds"][0].update(target_record=chr(0x44C)),
        "listening_target_invalid",
    )


def test_letter_choices_refuse_an_outside_inventory_option_and_writer_key(tmp_path):
    lesson, _, _ = _record_choice_world(tmp_path)
    letters = lesson["inventory"]["phonetics"]["letters"]
    base = {"kind": "letter", "options_from": "letters", "target_record": "W-001", "option_records": letters}
    _exercise_record_choice(
        tmp_path, "image-to-letter", {**base, "cue_record": "I-1"}, letters, 0,
        lambda draft, lesson, pack, words: lesson["inventory"]["phonetics"]["letters"].pop(), "choice_letter_not_planned",
    )
    _exercise_record_choice(
        tmp_path, "odd-one-out", base, letters, 0,
        lambda draft, lesson, pack, words: draft["activities"][0]["items"][0].update(correct=1),
        "choice_writer_values_supplied",
    )


def test_feature_choices_refuse_missing_stress_and_unbound_diagram_options(tmp_path):
    base = {"kind": "feature", "target_record": "W-001"}
    for source in ("beats", "syllable-numbers"):
        _exercise_record_choice(
            tmp_path, "quiz", {**base, "options_from": source}, ["1", "2"], 1,
            lambda draft, lesson, pack, words: words["words"][0]["forms"][0].pop("stressed"),
            "choice_stress_unavailable",
        )
    _exercise_record_choice(
        tmp_path, "quiz", {**base, "options_from": "syllable-counts"}, ["1", "2", "3"], 1,
        lambda draft, lesson, pack, words: lesson["activities"][0]["item_kinds"][0].update(option_records=["1", "2"]),
        "choice_computed_options_supplied",
    )
    _exercise_record_choice(
        tmp_path, "quiz", {**base, "options_from": "diagrams", "option_records": ["I-2", "I-1"], "cue_record": "T-201"},
        ["Card 2", "Card 1"], 1,
        lambda draft, lesson, pack, words: lesson["steps"][0]["evidence"].remove("T-201"),
        "choice_diagram_source_not_cited",
    )


def test_teach_content_choices_are_withdrawn(tmp_path):
    from scripts.build.fresh.record_choices import ChoiceError, ChoiceRecords

    lesson, pack, words = _record_choice_world(tmp_path)
    declaration = {"kind": "teach-content", "options_from": "teach-options", "target_record": "c1"}
    lesson["activities"] = [{"id": "a1", "type": "quiz", "item_kinds": [declaration]}]
    with pytest.raises(ChoiceError, match=r"^teach_content_withdrawn$"):
        ChoiceRecords(lesson, pack, words, repo_root=tmp_path).resolve("quiz", declaration)
    draft = {
        "activities": [{
            "id": "a1",
            "instruction": "Choose.",
            "items": [{
                "kind": "teach-content",
                "options_from": "teach-options",
                "question": "What does the note say?",
                "explanation": "Withdrawn.",
                "option_why": ["One.", "Two."],
            }],
        }],
        "steps": [{"id": "s1", "blocks": [{"kind": "activity", "ref": "a1"}]}],
    }
    row = runner.check_7_a1_choices(
        draft, lesson, words, SimpleNamespace(tokens=[]), state_dir=tmp_path, lesson_n=1, sources=object(), pack=pack,
    )
    assert (row["check"], row["status"], row["code"]) == (7, "failed", "teach_content_withdrawn")


def test_listening_letters_with_video_host_admitted_across_plan_schema_and_resolver(tmp_path):
    """Defect class (3): listening items with options_from letters admitted by plan-validate but refused by the draft schema or resolver."""
    from scripts.build.fresh.assemble import check_5_assembly, component_props_from_jsx
    from scripts.build.fresh.draft_schema import validate_draft
    from scripts.build.fresh.record_choices import ChoiceError, ChoiceRecords, materialize_activities
    from scripts.curriculum.resolver.inputs import Allowlist
    from scripts.curriculum.validate.a1_choices import check_choice_plans
    from scripts.curriculum.validate.pack import Pack, WordStore
    from scripts.curriculum.validate.report import Report
    from scripts.yaml_activities import ActivityParser
    from tests.build.test_fresh_draft_schema import load_fixture

    # Mirrors P2 L2 a4 / P3 L2 a3: video-hosted listening/letters with a prior-lesson letter (І)
    # alongside current-lesson letters (Е, И, О, Т).
    lesson, pack, words = _record_choice_world(tmp_path)
    lesson["inventory"]["phonetics"]["letters"] = ["Е", "И", "О", "Т"]
    lesson["steps"][0]["introduces"] = {"letters": ["Е", "И", "О", "Т"], "vocabulary": [], "grammar": []}
    pack["videos"][0]["models"] = {"letters": ["Е"], "words": []}
    declaration = {
        "kind": "listening",
        "options_from": "letters",
        "host": {"kind": "video", "ref": "V-1"},
        "target_record": "Е",
        "option_records": ["Е", "И", "О", "Т", "І"],
    }
    lesson["activities"] = [
        {"id": "a1", "type": "quiz", "options": ["Е", "И", "О", "Т", "І"], "item_kinds": [declaration]}
    ]
    item = {
        "kind": "listening",
        "options_from": "letters",
        "question": "Listen to the vowel sound and choose its letter.",
        "explanation": "Match the heard sound to its letter.",
        "option_why": ["Matches the recording.", *["Different vowel or consonant."] * 4],
    }
    draft, _ = load_fixture("a1")
    draft.pop("dialogue", None)
    draft["activities"] = [{"id": "a1", "instruction": "Listen and choose.", "items": [item]}]
    draft["consolidation"]["activities"] = []
    draft["steps"] = [
        {
            "id": "s1",
            "blocks": [
                {"kind": "tip", "text": "Listen before choosing."},
                {"kind": "video", "ref": "V-1"},
                {"kind": "activity", "ref": "a1"},
            ],
        }
    ]

    # 1. Draft schema + fresh constraints admit quiz listening/letters, while rejecting odd-one-out listening/letters.
    assert validate_draft(draft, "a1", activity_types={"a1": "quiz"}) == []
    assert any(
        e.check == "activity_fresh_constraints" and "choice_source_not_admitted" in e.reason
        for e in validate_draft(draft, "a1", activity_types={"a1": "odd-one-out"})
    )

    # 2. Plan-validate admits the exact same declaration (with prior letter І taught in lesson 1).
    prior_lesson = {
        "n": 1,
        "inventory": {"phonetics": {"letters": ["І"], "sounds": []}, "vocabulary": {"core": []}, "grammar": []},
        "steps": [{"id": "p1", "kind": "teach", "introduces": {"letters": ["І"], "vocabulary": [], "grammar": []}}],
        "activities": [],
        "videos": [],
    }
    plan = {"level": "a1", "arc_ref": {"position": 1}, "lessons": [prior_lesson, {**lesson, "n": 2}]}
    report = Report(level="a1", slug="fixture-module")
    pack_obj = Pack(
        path=tmp_path / "pack.yaml",
        ids=frozenset({"V-1", "V-2", "I-1", "I-2", "T-201"}),
        choice_media={"videos": pack["videos"], "images": pack["images"]},
    )
    store_obj = WordStore(path=tmp_path / "words.yaml", choice_records=words["words"])
    check_choice_plans(report, plan, pack_obj, store_obj, provisional=True, strict=False, repo_root=tmp_path)
    assert report.failures == [], [f"{o.code}: {o.message}" for o in report.failures]

    # 3. Resolver + check 7 + assembly + MDX render all admit it consistently.
    allowlist = Allowlist.from_records(words["words"], letters={"І", "Е", "И", "О", "Т"})
    resolved_choice = ChoiceRecords(
        lesson, pack, words, repo_root=tmp_path, known_letters=allowlist.letters
    ).resolve("quiz", declaration)
    assert [opt.text for opt in resolved_choice.options] == ["Е", "И", "О", "Т", "І"]
    assert resolved_choice.key == 0
    assert resolved_choice.host == {"kind": "video", "ref": "V-1"}

    row = runner.check_7_a1_choices(
        draft,
        lesson,
        words,
        SimpleNamespace(tokens=[]),
        state_dir=tmp_path,
        lesson_n=2,
        sources=object(),
        pack=pack,
        allowlist=allowlist,
    )
    assert row["status"] == "passed", row

    assembled = check_5_assembly(
        draft, plan, pack, words, "a1", "fixture-module", 2, repo_root=tmp_path, known_letters=allowlist.letters,
    )
    assert assembled.passed, assembled.reason
    rows, _ = materialize_activities(draft, lesson, pack, words, repo_root=tmp_path, known_letters=allowlist.letters)
    parser = ActivityParser()
    props = component_props_from_jsx(parser.to_mdx([parser._parse_activity({**rows[0], "type": "quiz"})]))
    assert props["questions"][0]["options"] == [
        {"text": letter, "correct": i == 0} for i, letter in enumerate(["Е", "И", "О", "Т", "І"])
    ]

    # 4. Negative boundaries: missing host on listening/letters, host on letter/letters, contained sound distractor.
    no_host = {k: v for k, v in declaration.items() if k != "host"}
    with pytest.raises(ChoiceError, match=r"^listening_host_ineligible$"):
        ChoiceRecords(lesson, pack, words, known_letters=allowlist.letters).resolve("quiz", no_host)
    letter_with_host = {**declaration, "kind": "letter", "target_record": "V-1"}
    with pytest.raises(ChoiceError, match=r"^choice_host_not_admitted$"):
        ChoiceRecords(lesson, pack, words, known_letters=allowlist.letters).resolve("quiz", letter_with_host)
    pack_ya = copy.deepcopy(pack)
    pack_ya["videos"][0]["models"] = {"letters": ["Я"], "words": []}
    contained_decl = {**declaration, "target_record": "Я", "option_records": ["Я", "А", "Е"]}
    with pytest.raises(ChoiceError, match=r"^listening_key_not_unique$"):
        ChoiceRecords(lesson, pack_ya, words, known_letters={"я", "а", "е"}).resolve("quiz", contained_decl)


def test_vocabulary_words_admitted_across_plan_schema_and_resolver(tmp_path):
    """Defect class (1): vocabulary/words choice items admitted by plan-validate but refused by the draft schema or resolver."""
    from scripts.build.fresh.assemble import (
        apply_choice_stress,
        apply_stress,
        apply_stress_to_activities,
        check_5_assembly,
        component_props_from_jsx,
    )
    from scripts.build.fresh.draft_schema import validate_draft
    from scripts.build.fresh.record_choices import ChoiceError, ChoiceRecords, materialize_activities
    from scripts.curriculum.validate.a1_choices import check_choice_plans
    from scripts.curriculum.validate.pack import Pack, WordStore
    from scripts.curriculum.validate.report import Report
    from scripts.yaml_activities import ActivityParser
    from tests.build.test_fresh_draft_schema import load_fixture

    lesson, pack, words = _record_choice_world(tmp_path)
    third_word = {
        "id": "W-003",
        "lemma": "ні",
        "gloss_en": "no",
        "forms": [{"form": "ні", "tags": "part", "learner": True, "stressed": "ні", "stress_source": "none"}],
    }
    formula_word = {
        "id": "W-004",
        "kind": "formula",
        "text": "Будь ласка!",
        "parts": [{"form": "Будь", "word": "W-001"}, {"form": "ласка", "word": "W-002"}],
        "gloss_en": "please",
    }
    words["words"].extend([third_word, formula_word])
    lesson["inventory"]["vocabulary"]["core"].extend([{"evidence": "W-003"}, {"evidence": "W-004"}])
    lesson["steps"][0]["introduces"] = {
        "letters": lesson["inventory"]["phonetics"]["letters"],
        "vocabulary": ["W-001", "W-002", "W-003", "W-004"],
        "grammar": [],
    }
    first_form = words["words"][0]["lemma"]
    second_form = words["words"][1]["lemma"]
    declaration = {
        "kind": "vocabulary",
        "options_from": "words",
        "target_record": "W-003",
        "option_records": ["W-003", "W-001", "W-002"],
    }
    lesson["activities"] = [
        {"id": "a1", "type": "quiz", "options": ["ні", first_form, second_form], "item_kinds": [declaration]}
    ]
    item = {
        "kind": "vocabulary",
        "options_from": "words",
        "question": "Which printed reply declines the offer?",
        "explanation": "Choose the negative reply.",
        "option_why": ["Declines the offer.", "First distractor.", "Second distractor."],
    }
    draft, _ = load_fixture("a1")
    draft.pop("dialogue", None)
    draft["activities"] = [{"id": "a1", "instruction": "Read and choose.", "items": [item]}]
    draft["consolidation"]["activities"] = []
    draft["steps"] = [
        {
            "id": "s1",
            "blocks": [
                {"kind": "tip", "text": "Read the choices."},
                {"kind": "activity", "ref": "a1"},
            ],
        }
    ]

    # 1. Draft schema + fresh constraints admit quiz and odd-one-out vocabulary/words, while rejecting image-to-letter.
    assert validate_draft(draft, "a1", activity_types={"a1": "quiz"}) == []
    assert validate_draft(draft, "a1", activity_types={"a1": "odd-one-out"}) == []
    assert any(
        e.check == "activity_fresh_constraints" and "choice_source_not_admitted" in e.reason
        for e in validate_draft(draft, "a1", activity_types={"a1": "image-to-letter"})
    )

    # 2. Plan-validate admits the exact same declaration.
    plan = {"level": "a1", "arc_ref": {"position": 1}, "lessons": [{**lesson, "n": 1}]}
    report = Report(level="a1", slug="fixture-module")
    pack_obj = Pack(
        path=tmp_path / "pack.yaml",
        ids=frozenset({"V-1", "V-2", "I-1", "I-2", "T-201"}),
        choice_media={"videos": pack["videos"], "images": pack["images"]},
    )
    store_obj = WordStore(path=tmp_path / "words.yaml", choice_records=words["words"])
    check_choice_plans(report, plan, pack_obj, store_obj, provisional=True, strict=False, repo_root=tmp_path)
    assert report.failures == [], [f"{o.code}: {o.message}" for o in report.failures]

    # 3. Resolver + check 7 + assembly + MDX render all derive options and key consistently.
    expected_texts = ["ні", first_form, second_form]
    resolved_choice = ChoiceRecords(lesson, pack, words, repo_root=tmp_path).resolve("quiz", declaration)
    assert [opt.text for opt in resolved_choice.options] == expected_texts
    assert [opt.ref for opt in resolved_choice.options] == ["W-003", "W-001", "W-002"]
    assert resolved_choice.key == 0

    row = runner.check_7_a1_choices(
        draft,
        lesson,
        words,
        SimpleNamespace(tokens=[]),
        state_dir=tmp_path,
        lesson_n=1,
        sources=object(),
        pack=pack,
    )
    assert row["status"] == "passed", row

    assembled = check_5_assembly(draft, plan, pack, words, "a1", "fixture-module", 1, repo_root=tmp_path)
    assert assembled.passed, assembled.reason
    rows, choices = materialize_activities(draft, lesson, pack, words, repo_root=tmp_path)
    stressed = apply_stress(assembled.artifacts["expanded_doc"], {"tokens": []})
    apply_choice_stress(stressed, choices)
    rows, _ = apply_stress_to_activities(rows, stressed, str, activity_types={"a1": "quiz"})
    parser = ActivityParser()
    props = component_props_from_jsx(parser.to_mdx([parser._parse_activity({**rows[0], "type": "quiz"})]))
    assert props["questions"][0]["options"] == [
        {"text": "ні", "correct": True},
        {"text": first_form + "\u0301", "correct": False},
        {"text": second_form, "correct": False},
    ]

    # Formula record option resolves to its printed text too.
    formula_decl = {
        "kind": "vocabulary",
        "options_from": "words",
        "target_record": "W-004",
        "option_records": ["W-003", "W-004"],
    }
    formula_choice = ChoiceRecords(lesson, pack, words, repo_root=tmp_path).resolve("quiz", formula_decl)
    assert ([opt.text for opt in formula_choice.options], formula_choice.key) == (["ні", "Будь ласка!"], 1)

    # 4. Negative boundaries: host not admitted, target missing from option_records, uncited option record.
    with pytest.raises(ChoiceError, match=r"^choice_host_not_admitted$"):
        ChoiceRecords(lesson, pack, words).resolve("quiz", {**declaration, "host": {"kind": "video", "ref": "V-1"}})
    with pytest.raises(ChoiceError, match=r"^choice_key_not_unique$"):
        ChoiceRecords(lesson, pack, words).resolve("quiz", {**declaration, "option_records": ["W-001", "W-002"]})
    with pytest.raises(ChoiceError, match=r"^choice_word_not_cited$"):
        ChoiceRecords(lesson, pack, words).resolve("quiz", {**declaration, "option_records": ["W-003", "W-999"]})


def test_picture_choice_uses_declared_order_and_never_invents_a_drawing_licence(tmp_path):
    from scripts.build.fresh.record_choices import ChoiceRecords
    from tests.curriculum.evidence.test_pack import picture_pair

    lesson, pack, words = _record_choice_world(tmp_path)
    pack["images"] = picture_pair(tmp_path)
    pack["images"][1]["depicts"] = ["W-002"]
    choice = ChoiceRecords(lesson, pack, words, repo_root=tmp_path).resolve("quiz", {
        "kind": "listening", "options_from": "images", "target_record": "W-001",
        "host": {"kind": "video", "ref": "V-1"}, "option_records": ["I-2", "I-1"],
    })
    drawn, sourced = [option.media for option in choice.options]
    assert choice.key == 1
    assert drawn["src"] == drawn["credit_url"] == "/card-2.png"
    assert drawn["credit"] == "Drawn by Learn Ukrainian with Pillow · Flat colour"
    assert sourced["src"] == "/card-1.png" and sourced["credit_url"] == pack["images"][0]["license_url"]


def test_provisional_image_choice_reports_missing_adaptation_instead_of_crashing(tmp_path):
    from scripts.build.fresh.record_choices import ChoiceError, ChoiceRecords
    from tests.curriculum.evidence.test_pack import picture_pair

    lesson, pack, words = _record_choice_world(tmp_path)
    pack["images"] = picture_pair(tmp_path, 1)
    pack["images"][0]["adapted"] = True
    with pytest.raises(ChoiceError, match="choice_image_unavailable"):
        ChoiceRecords(lesson, pack, words).image("I-1")
