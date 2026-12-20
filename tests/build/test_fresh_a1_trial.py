"""Tests for the A1 trial switch (#13966, council decision #13905 comment 7750386518).

Covers every acceptance criterion:
- AC-01: settings file names L1 + family, refuses non-A1, requires expires_at, respects expired,
  hashes into lesson inputs/slice/manifest & detects staleness, refuses writer self-enrolment.
- AC-02: Changes 1-4 pass on trial lessons and fail on non-trial lessons; Change 3 refused without Change 4.
- AC-03: All five stops refuse trial lessons.
- AC-04: Writer-added activities unlisted in plan are covered by answer-leak check on all tabs.
- AC-05: Non-trial lessons produce byte-identical outputs to main.
"""

from __future__ import annotations

import copy
import hashlib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml

from scripts.build.fresh import assemble, listening, manifest, prompt, runner
from scripts.build.fresh.a1_trial import (
    CODE_BROKEN_SOURCE_LINK,
    CODE_CHANGE3_REQUIRES_CHANGE4,
    CODE_CONFIG_INVALID,
    CODE_DIALOGUE_LINE_UNRECORDED,
    CODE_DRAFT_FORBIDDEN,
    CODE_DUPLICATE_LESSON,
    CODE_EXPIRY_MISSING,
    CODE_FINAL_TASK_MODIFIED,
    CODE_LEVEL_FORBIDDEN,
    CODE_MISSING_GLOSS,
    CODE_PLAN_LOCKED_FIELD,
    CODE_TOO_MANY_UNSCORED,
    CODE_UNAIDED_READING_UNTAUGHT_LETTER,
    CODE_UNMODELLED_SCORED_WORD,
    CODE_USE_ALONE_NOT_PRACTISED,
    CODE_WORD_UNGLOSSED,
    CODE_WRITER_STRUCTURE_FORBIDDEN,
    CODE_WRITER_STRUCTURE_INVALID,
    SETTINGS_RELATIVE_PATH,
    WORD_TIER_USE_ALONE,
    WORD_TIER_USE_WITH_MODEL,
    A1TrialConfigError,
    A1TrialStructureError,
    active_trial_context,
    apply_writer_structure,
    check_scored_activity_share,
    load_a1_trial,
    load_writer_structure,
    parse_a1_trial_bytes,
    refuse_draft_trial_keys,
    word_tier,
)
from scripts.build.fresh.adapt import AdaptSelection, SelectedBlock
from scripts.curriculum.arc.a1 import _lesson as parse_lesson
from scripts.curriculum.evidence import lesson_lock, lock
from scripts.curriculum.learner_state import inventory_gate, planned
from scripts.curriculum.resolver import classify
from scripts.curriculum.resolver import codes as resolver_codes
from scripts.curriculum.resolver.inputs import Allowlist, Unit
from scripts.curriculum.validate import codes as validate_codes
from scripts.curriculum.validate import validate as plan_validate
from scripts.review.prompts import render as review_render
from tests.build.test_fresh_assemble import (
    make_draft,
    make_pack,
    make_plan,
    make_plan_lesson,
    make_text_record,
    make_word_record,
    make_words_store,
)
from tests.curriculum import test_plan_validate_cross as cross_fixture
from tests.curriculum.test_plan_validate import LEVEL, SLUG, write_world
from tests.curriculum.test_plan_validate_mechanical import (
    mechanical_pack,
    mechanical_plan,
    mechanical_words,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def _write_trial_yaml(root: Path, doc: dict) -> Path:
    path = root / SETTINGS_RELATIVE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return path


def _default_trial_doc(**overrides) -> dict:
    doc = {
        "schema": 1,
        "level": "a1",
        "approval_ref": "learn-ukrainian/learn-ukrainian.github.io#13905 (comment 7750386518)",
        "expires_at": "a1-lesson-8-review",
        "expired": False,
        "changes": {
            "print_with_support": True,
            "planned_word_tiers": True,
            "writer_step_freedom": True,
            "reviewer_judges_structure": True,
        },
        "lessons": [
            {"slug": "sounds-letters-and-hello", "lesson": 1, "role": "opener"},
            {"slug": "my-family", "lesson": 1, "role": "family_confirmation"},
        ],
    }
    doc.update(overrides)
    return doc


# ---------------------------------------------------------------------------
# AC-01: Settings file, validation, non-A1 refusal, expiry, input hashing,
#        and refusal of writer self-enrolment.
# ---------------------------------------------------------------------------


def test_committed_a1_trial_yaml_names_opener_and_family_with_expiry():
    """Defect class: committed settings file misses required trial lessons, non-A1 guard, or end condition."""
    settings = load_a1_trial(REPO_ROOT)
    assert settings is not None
    assert settings.level == "a1"
    assert settings.expires_at == "a1-lesson-8-review"
    assert settings.expired is False
    assert settings.print_with_support is True
    assert settings.planned_word_tiers is True
    assert settings.writer_step_freedom is True
    assert settings.reviewer_judges_structure is True
    assert settings.lesson_for("a1", "sounds-letters-and-hello", 1) is not None
    assert settings.lesson_for("a1", "my-family", 1) is not None
    # Lessons outside the named list and every level above A1 stay strictly off.
    assert settings.lesson_for("a1", "sounds-letters-and-hello", 2) is None
    assert settings.lesson_for("a2", "sounds-letters-and-hello", 1) is None
    assert settings.lesson_for("b1", "my-family", 1) is None


@pytest.mark.parametrize("bad_level", ["a2", "A1", "", None])
def test_a1_trial_config_refuses_any_level_other_than_a1(bad_level):
    """Defect class: trial switch activates for A2+, wrong case, empty string, or non-string level."""
    raw = yaml.safe_dump(_default_trial_doc(level=bad_level), sort_keys=False).encode("utf-8")
    with pytest.raises(A1TrialConfigError) as exc:
        parse_a1_trial_bytes(raw)
    assert exc.value.code == CODE_LEVEL_FORBIDDEN


def test_a1_trial_config_refuses_missing_expiry_and_honors_expired_flag():
    """Defect class: trial switch omits mandatory end condition or stays active after expiry."""
    raw_blank = yaml.safe_dump(_default_trial_doc(expires_at="  "), sort_keys=False).encode("utf-8")
    with pytest.raises(A1TrialConfigError) as exc:
        parse_a1_trial_bytes(raw_blank)
    assert exc.value.code == CODE_EXPIRY_MISSING

    expired = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(expired=True), sort_keys=False).encode("utf-8"))
    assert expired.lesson_for("a1", "sounds-letters-and-hello", 1) is None
    assert expired.lesson_for("a1", "my-family", 1) is None


def test_a1_trial_config_refuses_change3_without_change4():
    """Defect class: AC-02 coupling violation — Change 3 enabled without Change 4."""
    doc = _default_trial_doc(
        changes={
            "print_with_support": True,
            "planned_word_tiers": True,
            "writer_step_freedom": True,
            "reviewer_judges_structure": False,
        }
    )
    with pytest.raises(A1TrialConfigError) as exc:
        parse_a1_trial_bytes(yaml.safe_dump(doc, sort_keys=False).encode("utf-8"))
    assert exc.value.code == CODE_CHANGE3_REQUIRES_CHANGE4


def test_a1_trial_config_refuses_duplicate_lessons_and_symlinks(tmp_path):
    """Defect class: duplicate lesson entry or symlinked settings file bypasses config guard."""
    dup = _default_trial_doc(
        lessons=[
            {"slug": "my-family", "lesson": 1, "role": "first"},
            {"slug": "my-family", "lesson": 1, "role": "second"},
        ]
    )
    with pytest.raises(A1TrialConfigError) as exc:
        parse_a1_trial_bytes(yaml.safe_dump(dup, sort_keys=False).encode("utf-8"))
    assert exc.value.code == CODE_DUPLICATE_LESSON

    real = tmp_path / "real.yaml"
    real.write_text(yaml.safe_dump(_default_trial_doc(), sort_keys=False), encoding="utf-8")
    link = tmp_path / SETTINGS_RELATIVE_PATH
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(real)
    with pytest.raises(A1TrialConfigError) as exc2:
        load_a1_trial(tmp_path)
    assert exc2.value.code == CODE_CONFIG_INVALID


def test_writer_draft_cannot_enrol_lesson_into_trial(tmp_path):
    """Defect class: AC-01 writer self-enrolment via draft top-level or inputs keys."""
    draft = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "hello", "explains": ["W-1"]}]}])
    draft["a1_trial"] = True
    assert CODE_DRAFT_FORBIDDEN in (refuse_draft_trial_keys(draft) or "")

    draft2 = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "hello", "explains": ["W-1"]}]}])
    draft2["inputs"]["a1_trial_sha256"] = "a" * 64
    assert CODE_DRAFT_FORBIDDEN in (refuse_draft_trial_keys(draft2) or "")


def test_plan_validate_reports_a1_trial_config_invalid_on_malformed_settings(tmp_path):
    """Defect class: malformed a1_trial.yaml silently ignored by plan validator instead of failing closed."""
    plan = mechanical_plan()
    pack = mechanical_pack()
    words = mechanical_words()
    world = write_world(tmp_path, plan, pack, words)
    bad = _default_trial_doc(level="a2")
    _write_trial_yaml(tmp_path, bad)
    report = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world.plan_path)
    assert any(f.code == validate_codes.A1_TRIAL_CONFIG_INVALID for f in report.failures)


def test_a1_trial_hash_pinned_in_lesson_slice_and_stale_on_edit(tmp_path):
    """Defect class: AC-01 trial settings edit fails to stale recorded lesson slice/manifest."""
    slug = "sounds-letters-and-hello"
    plans_dir = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    ev_dir = tmp_path / "curriculum/l2-uk-en/evidence/a1"
    state_dir = ev_dir / "_state" / slug
    plans_dir.mkdir(parents=True)
    state_dir.mkdir(parents=True)

    w1 = make_word_record(1, "слово", gloss_en="word")
    words_doc = make_words_store(words=[w1])
    pack_doc = make_pack()
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    lesson = make_plan_lesson(1, [step], core_words=[w1])
    plan_doc = make_plan(module=slug, lessons=[lesson])
    (plans_dir / f"{slug}.yaml").write_text(yaml.safe_dump(plan_doc, sort_keys=False), encoding="utf-8")
    lock.write(ev_dir / f"{slug}.yaml", lock.yaml_bytes(pack_doc))
    lock.write(ev_dir / "_words.yaml", lock.yaml_bytes(words_doc))
    llock = lesson_lock.compute_lesson_lock(
        "a1", slug, plan_dict=plan_doc, pack_dict=pack_doc, words_dict=words_doc, repo_root=tmp_path
    )
    lock_path = state_dir / "lessons.lock.yaml"
    lock_path.write_bytes(lock.yaml_bytes(llock))

    # Non-trial (no a1_trial.yaml): slice has NO a1_trial key.
    non_trial_slice = manifest.project_lesson_slice(tmp_path, "a1", slug, 1, lock_path)
    assert "a1_trial" not in non_trial_slice

    # Install a1_trial.yaml: slice pins exact a1_trial sha256.
    cfg_path = _write_trial_yaml(tmp_path, _default_trial_doc())
    expected_sha = hashlib.sha256(cfg_path.read_bytes()).hexdigest()
    trial_slice = manifest.project_lesson_slice(tmp_path, "a1", slug, 1, lock_path)
    assert trial_slice["a1_trial"]["sha256"] == expected_sha
    assert trial_slice["a1_trial"]["path"] == SETTINGS_RELATIVE_PATH.as_posix()

    # Write slice file and build minimal schema-2 manifest doc to verify _slice_changes detects drift.
    slice_bytes = lock.yaml_bytes(trial_slice)
    slice_sha = hashlib.sha256(slice_bytes).hexdigest()
    slice_file = manifest.lesson_slice_path(state_dir, 1, slice_sha)
    slice_file.write_bytes(slice_bytes)
    doc = {
        "kind": "lesson",
        "manifest_schema": 2,
        "level": "a1",
        "slug": slug,
        "lesson": 1,
        "inputs": {"slice": {"path": slice_file.relative_to(tmp_path).as_posix(), "sha256": slice_sha}},
    }
    assert manifest._slice_changes(doc, tmp_path) == []

    # Mutate a1_trial.yaml (e.g., expire it): _slice_changes MUST report slice.a1_trial stale!
    _write_trial_yaml(tmp_path, _default_trial_doc(expired=True))
    changes = manifest._slice_changes(doc, tmp_path)
    assert [c["input"] for c in changes] == ["slice.a1_trial"]


# ---------------------------------------------------------------------------
# AC-02 Change 1: Print from first lesson (classify.py, assemble.py, adapt.py,
#                 review_gates.py) — pass for trial, fail for non-trial.
# ---------------------------------------------------------------------------


def test_change1_classify_allows_untaught_letters_only_for_trial():
    """Defect class: classify.py refuses guided 33-letter pass on trial lesson OR leaks relaxation to non-trial."""
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    allowlist_trial = Allowlist.from_records(
        [], letters=frozenset({"а", "м"}), label="plan a1/sounds-letters-and-hello lesson 1"
    )
    allowlist_other = Allowlist.from_records(
        [], letters=frozenset({"а", "м"}), label="plan a1/sounds-letters-and-hello lesson 2"
    )
    unit = Unit(index=0, tab="urok", step="s1", activity=None, item=None, block=0, role="phonetics", text="Ї")

    # Non-trial context: untaught letter fails LETTER_OUTSIDE_STATE.
    res_off = classify.classify_unit(unit, allowlist_trial)
    assert [c.final for c in res_off] == [resolver_codes.LETTER_OUTSIDE_STATE]

    # Active trial context: trial lesson passes; lesson 2 (outside trial) still fails LETTER_OUTSIDE_STATE!
    with active_trial_context(settings):
        res_trial = classify.classify_unit(unit, allowlist_trial)
        res_other = classify.classify_unit(unit, allowlist_other)
    assert [c.final for c in res_trial] == [resolver_codes.LETTER_OR_SYLLABLE]
    assert [c.final for c in res_other] == [resolver_codes.LETTER_OUTSIDE_STATE]
    # Seeing a letter does NOT add it to taught letters.
    assert "ї" not in allowlist_trial.letters


def test_change1_adapt_prompt_section_switches_only_for_trial():
    """Defect class: adapt prompt keeps untaught-letter ban for trial or mutates non-trial prompt."""
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)
    sel = AdaptSelection(
        path=Path("curriculum/l2-uk-en/evidence/a1/_state/sounds-letters-and-hello/lesson-1.adapt.json"),
        sha256="a" * 64,
        blocks={"b1": SelectedBlock("b1", "x.md", 1, 2, {"step": "s1"}, "Привіт")},
        fixes={"f1": "fix"},
        letters=frozenset({"а"}),
    )
    non_trial_text = sel.prompt_section()
    trial_text = sel.prompt_section(trial=trial)
    assert "Print only letters already taught or introduced at that step." in non_trial_text
    assert "A1 trial print rule (Change 1)" in trial_text
    assert "Every printed dialogue line must carry its own matching recording." in trial_text


def test_change1_plan_validate_relaxes_decodability_but_keeps_c21_learner_reads(tmp_path, monkeypatch):
    """Defect class: Change 1 fails to relax C4/C10/C19 on trial OR accidentally weakens C21 learner_reads."""
    from scripts.curriculum import pedagogy_config

    monkeypatch.setattr(pedagogy_config, "_immersion_track_key", lambda track: str(track).lower().split("-")[0])
    plan = mechanical_plan()
    pack = mechanical_pack()
    words = mechanical_words()
    # Add an incidental word with untaught letter 'ж' and cite it in lesson 1 (trial target).
    w_extra = {
        "id": "W-299",
        "lemma": "жаба",
        "pos": "noun",
        "gloss_en": "frog",
        "forms": [{"form": "жаба", "tags": "noun:inanim:f:v_naz", "stressed": "жа\u0301ба", "stress_source": "ulif", "learner": True}],
    }
    words["words"].append(w_extra)
    plan["lessons"][0]["inventory"]["vocabulary"]["incidental"].append({"evidence": "W-299", "lemma": "жаба"})

    world = write_world(tmp_path, plan, pack, words)
    # Non-trial: C4 fails INCIDENTAL_NOT_DECODABLE.
    rep_non_trial = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world.plan_path)
    assert any(f.code == validate_codes.INCIDENTAL_NOT_DECODABLE for f in rep_non_trial.failures)

    # Trial enabled for SLUG lesson 1: C4 passes, and a1_trial.yaml hash is recorded in report.inputs!
    doc = _default_trial_doc(lessons=[{"slug": SLUG, "lesson": 1, "role": "opener"}])
    cfg_path = _write_trial_yaml(tmp_path, doc)
    rep_trial = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world.plan_path)
    assert not any(f.code == validate_codes.INCIDENTAL_NOT_DECODABLE for f in rep_trial.failures)
    assert rep_trial.inputs[SETTINGS_RELATIVE_PATH.as_posix()] == hashlib.sha256(cfg_path.read_bytes()).hexdigest()

    # Stop 5b: C21 learner_reads MUST STILL FAIL when it asks learner to read untaught letters!
    pack["examples"].append(
        {
            "id": "EX-99",
            "text": "жаба",
            "translation_en": "frog",
            "source": {"kind": "textbook", "author": "test", "file": "test", "grade": "1", "page": 1},
            "sha256": "0" * 64,
        }
    )
    plan["lessons"][0]["activities"][0]["learner_reads"] = ["EX-99"]
    root2 = tmp_path / "c21"
    world2 = write_world(root2, plan, pack, words)
    _write_trial_yaml(root2, doc)
    rep_c21 = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world2.plan_path)
    assert any(f.code == validate_codes.MODELED_PRINT_NOT_DECODABLE for f in rep_c21.failures)


# ---------------------------------------------------------------------------
# AC-02 Change 2: Planned words (planned.py, inventory_gate.py, runner.py)
# ---------------------------------------------------------------------------


def test_change2_planned_state_counts_only_use_alone_words_as_known(tmp_path):
    """Defect class: use_with_model / recognise / incidental words leak into later lessons' planned core_ids."""
    plans_dir = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    ev_dir = tmp_path / "curriculum/l2-uk-en/evidence/a1"
    plans_dir.mkdir(parents=True)
    ev_dir.mkdir(parents=True)

    w_base = make_word_record(90, "і", pos="conj", gloss_en="and")
    w_use = make_word_record(1, "мама", gloss_en="mom")
    w_model = make_word_record(2, "тато", gloss_en="dad")
    w_inc = make_word_record(3, "дім", gloss_en="house")
    words_doc = make_words_store(words=[w_base, w_use, w_model, w_inc])
    lock.write(ev_dir / "_words.yaml", lock.yaml_bytes(words_doc))

    step1 = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1", "W-2"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    l1 = make_plan_lesson(1, [step1], core_words=[w_use, w_model], incidental_words=[w_inc])
    l2 = make_plan_lesson(2, [copy.deepcopy(step1)], core_words=[])
    l2["steps"][0]["introduces"]["vocabulary"] = []
    plan_doc = make_plan(module="family-test", lessons=[l1, l2])
    # Mark W-2 as use_with_model so only W-1 is use_alone.
    plan_doc["lessons"][0]["inventory"]["vocabulary"]["core"][1]["tier"] = "use_with_model"
    (plans_dir / "family-test.yaml").write_text(yaml.safe_dump(plan_doc, sort_keys=False), encoding="utf-8")

    base_req = tmp_path / "base.yaml"
    base_req.write_text("words:\n  - lemma: і\n    pos: conj\n", encoding="utf-8")
    state = planned.planned_state(
        "a1", 1, 2, plans_dir=plans_dir, evidence_dir=ev_dir, base_request_path=base_req
    )
    assert "W-1" in state.core_ids
    assert "W-2" not in state.core_ids
    assert "W-3" not in state.core_ids


def test_change2_check7_relaxes_recycled_and_forms_but_enforces_use_alone_and_model_order():
    """Defect class: Change 2 fails on missing recycled/form OR allows unpractised/missing use-alone or unmodelled scored target."""
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)

    w1 = make_word_record(1, "слово", gloss_en="word")
    w2 = make_word_record(2, "книга", gloss_en="book")
    w_rec = make_word_record(3, "вода", gloss_en="water")
    words_doc = make_words_store(words=[w1, w2, w_rec])
    lesson = {
        "n": 1,
        "kind": "teach",
        "steps": [
            {"id": "s1", "kind": "teach", "practice": ["a1"]},
            {"id": "s2", "kind": "teach", "practice": []},
        ],
        "activities": [{"id": "a1", "type": "quiz", "placement": "inline", "targets": ["W-1"]}],
        "inventory": {
            "vocabulary": {
                "core": [{"evidence": "W-1", "lemma": "слово", "forms": ["noun:inanim:n:v_rod"]}],
                "incidental": [{"evidence": "W-2", "lemma": "книга"}],
                "recycled": ["W-3"],
            }
        },
    }
    draft = {
        "steps": [
            {"id": "s1", "blocks": [{"kind": "prose", "text": "слово"}, {"kind": "activity", "ref": "a1"}]},
            {"id": "s2", "blocks": [{"kind": "prose", "text": "книга"}]},
        ],
        "activities": [{"id": "a1", "items": [{"target_record": "W-1"}]}],
    }
    allowlist = Allowlist.from_records([w1, w2, w_rec])
    stream = SimpleNamespace(
        failures=[],
        lesson={"level": "a1"},
        tokens=[
            {"unit": {"tab": "urok", "step": "s1", "block": 0, "activity": None}, "candidates": ["W-1"], "readings": [{"forms": ["noun:inanim:n:v_naz"]}]},
            {"unit": {"tab": "urok", "step": "s1", "block": "opt_0", "activity": "a1"}, "candidates": ["W-1"], "readings": [{"forms": ["noun:inanim:n:v_naz"]}]},
        ],
        open_tokens=lambda: [],
    )
    # Non-trial fails because recycled W-3 is absent (and v_rod form is absent).
    non_trial_res = runner.check_7_deterministic(stream, lesson, draft, words=words_doc, allowlist=allowlist)
    assert non_trial_res["status"] == "failed"
    assert non_trial_res["reason"] == "recycled_record_absent"

    # Trial passes: recycled W-3 absent and listed form v_rod absent are allowed; W-1 appears, is modelled before a1, and is practised!
    trial_res = runner.check_7_deterministic(stream, lesson, draft, words=words_doc, allowlist=allowlist, trial=trial)
    assert trial_res["status"] == "passed", trial_res

    # Stop 5a: use-alone word W-1 absent -> MUST FAIL even in trial mode.
    empty_stream = SimpleNamespace(failures=[], lesson={"level": "a1"}, tokens=[], open_tokens=lambda: [])
    missing_core = runner.check_7_deterministic(empty_stream, lesson, draft, words=words_doc, allowlist=allowlist, trial=trial)
    assert missing_core["status"] == "failed"
    assert missing_core["reason"] == "core_record_absent"

    # Change 2: use-alone word appears in prose only, NOT practised in any activity -> MUST FAIL.
    unpractised_draft = copy.deepcopy(draft)
    unpractised_draft["activities"] = [{"id": "a1", "items": [{"target_record": "W-2"}]}]
    unpractised_lesson = copy.deepcopy(lesson)
    unpractised_lesson["activities"][0]["targets"] = []
    unpractised_stream = SimpleNamespace(
        failures=[],
        lesson={"level": "a1"},
        tokens=[
            {"unit": {"tab": "urok", "step": "s1", "block": 0, "activity": None}, "candidates": ["W-1"], "readings": []},
            {"unit": {"tab": "urok", "step": "s1", "block": 0, "activity": None}, "candidates": ["W-2"], "readings": []},
        ],
        open_tokens=lambda: [],
    )
    unpractised = runner.check_7_deterministic(
        unpractised_stream, unpractised_lesson, unpractised_draft, words=words_doc, allowlist=allowlist, trial=trial
    )
    assert unpractised["status"] == "failed"
    assert unpractised["code"] == CODE_USE_ALONE_NOT_PRACTISED

    # Change 2: scored activity a1 tests W-2 BEFORE W-2 is taught/modelled (W-2 only appears in s2) -> MUST FAIL.
    bad_order_draft = copy.deepcopy(draft)
    bad_order_draft["activities"] = [{"id": "a1", "items": [{"target_record": "W-1"}, {"target_record": "W-2"}]}]
    bad_order_stream = SimpleNamespace(
        failures=[],
        lesson={"level": "a1"},
        tokens=[
            {"unit": {"tab": "urok", "step": "s1", "block": 0, "activity": None}, "candidates": ["W-1"], "readings": []},
            {"unit": {"tab": "urok", "step": "s1", "block": "opt_0", "activity": "a1"}, "candidates": ["W-1"], "readings": []},
            {"unit": {"tab": "urok", "step": "s2", "block": 0, "activity": None}, "candidates": ["W-2"], "readings": []},
        ],
        open_tokens=lambda: [],
    )
    bad_order = runner.check_7_deterministic(
        bad_order_stream, lesson, bad_order_draft, words=words_doc, allowlist=allowlist, trial=trial
    )
    assert bad_order["status"] == "failed"
    assert bad_order["code"] == CODE_UNMODELLED_SCORED_WORD

    # Stop 4: word appearing without gloss_en -> MUST FAIL.
    no_gloss_words = copy.deepcopy(words_doc)
    no_gloss_words["words"][0]["gloss_en"] = ""
    no_gloss = runner.check_7_deterministic(
        stream, lesson, draft, words=no_gloss_words, allowlist=Allowlist.from_records(no_gloss_words["words"]), trial=trial
    )
    assert no_gloss["status"] == "failed"
    assert no_gloss["code"] == CODE_MISSING_GLOSS


# ---------------------------------------------------------------------------
# AC-02 Change 3: Writer step freedom (keep Check 3, writer supplies step list)
# ---------------------------------------------------------------------------


def test_change3_writer_structure_passes_check3_and_locks_plan_fields():
    """Defect class: Change 3 breaks Check 3, allows non-trial override, or permits mutating locked job/final task/sources."""
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)
    pack = make_pack(texts=[make_text_record(1, "Текст")])
    plan_lesson = {
        "n": 1,
        "kind": "teach",
        "title": "Lesson 1",
        "job": "Greet someone in Ukrainian.",
        "steps": [
            {"id": "s1", "kind": "teach", "evidence": ["T-1"], "practice": ["a1"]},
            {"id": "s2", "kind": "practice", "evidence": [], "practice": [], "task": {"context_en": "Say hello."}},
        ],
        "activities": [{"id": "a1", "type": "quiz", "placement": "inline", "learner_reads": ["T-1"]}],
        "consolidation": [],
    }
    writer_struct = {
        "steps": [
            {"id": "s1", "kind": "teach", "evidence": ["T-1"], "practice": ["a1", "a_new"], "task": {"context_en": "Say hello."}},
        ],
        "activities": [
            {"id": "a1", "type": "quiz", "placement": "inline"},
            {"id": "a_new", "type": "match-up", "placement": "inline"},
        ],
        "consolidation": [],
    }

    # Non-trial MUST refuse writer_structure.
    with pytest.raises(A1TrialStructureError) as exc_off:
        apply_writer_structure(plan_lesson, writer_struct, level="a1", pack=pack, trial=None)
    assert exc_off.value.code == CODE_WRITER_STRUCTURE_FORBIDDEN

    # Trial applies cleanly: merged steps, added a_new, locked job/task/learner_reads preserved!
    effective = apply_writer_structure(plan_lesson, writer_struct, level="a1", pack=pack, trial=trial)
    assert [s["id"] for s in effective["steps"]] == ["s1"]
    assert [a["id"] for a in effective["activities"]] == ["a1", "a_new"]
    assert effective["job"] == "Greet someone in Ukrainian."
    assert effective["activities"][0]["learner_reads"] == ["T-1"]

    # Check 3 (unchanged!) passes when draft matches writer_structure and fails when draft mismatches it.
    good_draft = {
        "steps": [
            {
                "id": "s1",
                "blocks": [
                    {"kind": "prose", "text": "Hi", "explains": ["T-1"]},
                    {"kind": "activity", "ref": "a1"},
                    {"kind": "activity", "ref": "a_new"},
                ],
            }
        ],
        "activities": [{"id": "a1", "items": []}, {"id": "a_new", "pairs": []}],
        "consolidation": {"activities": []},
    }
    assert runner.check_3_structure(good_draft, effective)["status"] == "passed"
    bad_draft = copy.deepcopy(good_draft)
    bad_draft["activities"] = [{"id": "a1", "items": []}]
    assert runner.check_3_structure(bad_draft, effective)["status"] == "failed"

    # Locked plan field (job) cannot be overridden by writer_structure.
    with pytest.raises(A1TrialStructureError) as exc_job:
        apply_writer_structure(plan_lesson, {**writer_struct, "job": "Different outcome"}, level="a1", pack=pack, trial=trial)
    assert exc_job.value.code == CODE_PLAN_LOCKED_FIELD

    # Final closing task cannot be dropped or altered.
    no_task = copy.deepcopy(writer_struct)
    no_task["steps"][0].pop("task")
    with pytest.raises(A1TrialStructureError) as exc_task:
        apply_writer_structure(plan_lesson, no_task, level="a1", pack=pack, trial=trial)
    assert exc_task.value.code == CODE_FINAL_TASK_MODIFIED

    # Stop 4: broken source link in writer_structure MUST FAIL.
    bad_ref = copy.deepcopy(writer_struct)
    bad_ref["steps"][0]["evidence"] = ["EX-999"]
    with pytest.raises(A1TrialStructureError) as exc_ref:
        apply_writer_structure(plan_lesson, bad_ref, level="a1", pack=pack, trial=trial)
    assert exc_ref.value.code == CODE_BROKEN_SOURCE_LINK

    # Change 3: a writer-made-up example can never be shown as a quotation (schema & pack ref check refuse it).
    from scripts.build.fresh.draft_schema import validate_draft

    made_up_quote = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "quote", "ref": "T-1"}]}])
    made_up_quote["steps"][0]["blocks"][0]["text"] = "Made-up text"
    assert validate_draft(made_up_quote, "a1", activity_types={})
    unknown_quote_ref = copy.deepcopy(good_draft)
    unknown_quote_ref["steps"][0]["blocks"].insert(0, {"kind": "quote", "ref": "T-999"})
    assert runner.check_3_structure(unknown_quote_ref, effective)["status"] == "failed"


# ---------------------------------------------------------------------------
# AC-02 Change 4: Reviewer prompt switches line 44/45 ONLY for trial lessons
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("template_name", ["lesson-review.md.j2", "lesson-rereview.md.j2"])
def test_change4_review_prompts_allow_order_load_rejection_only_for_trial(template_name):
    """Defect class: Change 4 fails to lift step-order ban for trial OR alters non-trial review prompt bytes."""
    env = review_render.ImmutableSandboxedEnvironment(
        loader=review_render.DictLoader({name: (review_render.PROMPTS_DIR / name).read_text(encoding="utf-8") for name in (template_name,)}),
        undefined=review_render.StrictUndefined,
    )
    # Render just the first 50 lines via full template with minimal context keys using slice helper.
    src = (review_render.PROMPTS_DIR / template_name).read_text(encoding="utf-8")
    snippet = "\n".join(src.splitlines()[:50])
    mini_env = review_render.ImmutableSandboxedEnvironment(
        loader=review_render.DictLoader({"t": snippet}),
        undefined=review_render.StrictUndefined,
    )
    base_ctx = {
        "manifest": {"level": "a1", "slug": "sounds-letters-and-hello", "lesson": 1, "lesson_kind": "teach", "recap": False},
        "manifest_sha256": "0" * 64,
        "previous_attempt_id": "att-1",
    }
    non_trial_out = mini_env.get_template("t").render(**base_ctx, a1_trial_review=False)
    default_out = mini_env.get_template("t").render(**base_ctx)
    trial_out = mini_env.get_template("t").render(**base_ctx, a1_trial_review=True)

    assert non_trial_out == default_out
    assert "May not demand a different step order or inventory of the lesson" in non_trial_out
    assert "A1 trial rule (Change 4)" not in non_trial_out

    assert "A1 trial rule (Change 4): You may reject step order, load, or choice of material." in trial_out
    assert "Preference alone does not block." in trial_out
    assert "May not demand a different step order or inventory of the lesson" not in trial_out


# ---------------------------------------------------------------------------
# AC-03 & AC-04: All five stops + writer-added activity answer leak across tabs
# ---------------------------------------------------------------------------


def test_stop1_unrecorded_dialogue_line_refused_in_check5(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Defect class: Stop 1 — trial lesson allows printed dialogue line without its own matching recording (#13965)."""
    from types import SimpleNamespace

    from tests.build.test_fresh_assemble import make_video_record, seed_publication_registry

    seed_publication_registry(tmp_path)
    monkeypatch.setattr(
        assemble, "planned_state", lambda *a, **kw: SimpleNamespace(letters={}, cumulative_core_count=0, waiver=None)
    )
    monkeypatch.setattr(assemble, "body_english_support_allowed", lambda *a, **kw: True)

    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)
    w1 = make_word_record(1, "привіт", gloss_en="hi")
    words = make_words_store(words=[w1])
    clip = make_video_record(1, "/audio/a1/hi.mp3", "Publisher")
    clip["audio_source"] = {"author": "Speaker", "url": "https://example.test/credits"}
    audio_dir = tmp_path / "site" / "public" / "audio" / "a1"
    audio_dir.mkdir(parents=True)
    (audio_dir / "hi.mp3").write_bytes(b"ID3ok")
    pack = make_pack(videos=[clip])
    step = {"id": "s1", "kind": "teach", "teach": "T", "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]}, "uses": {"grammar": [], "vocabulary": []}, "evidence": ["W-1"], "practice": []}
    lesson = make_plan_lesson(1, [step], core_words=[w1])
    lesson["dialogue"] = {
        "step": "s1",
        "situation": "Greeting",
        "setting": "Cafe",
        "register": "informal",
        "target_grammar": "Greeting phrase",
        "evidence": [],
        "speakers": [{"name": "Оксана", "role": "friend", "gender": "f", "evidence": "W-1"}],
    }
    plan = make_plan(module="sounds-letters-and-hello", lessons=[lesson])
    plan["arc_position"] = 1
    draft_missing = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "dialogue"}]}],
        dialogue={"lines": [{"speaker": "Оксана", "text": "Привіт!"}], "translation_en": ["Hi!"]},
    )

    # Delegates to #13965's dialogue_lines_without_audio and refuses trial draft missing audio_ref.
    assert assemble.dialogue_lines_without_audio(draft_missing) == [(1, "Оксана", "Привіт!")]
    res_fail = assemble.check_5_assembly(
        draft_missing, plan, pack, words, "a1", "sounds-letters-and-hello", 1, repo_root=tmp_path, trial=trial
    )
    assert res_fail.passed is False
    assert res_fail.code == CODE_DIALOGUE_LINE_UNRECORDED

    # Non-trial lesson keeps today's rule (audio_ref optional) and passes Check 5.
    res_nontrial = assemble.check_5_assembly(
        draft_missing, plan, pack, words, "a1", "sounds-letters-and-hello", 1, repo_root=tmp_path, trial=None
    )
    assert res_nontrial.passed is True

    # Trial lesson WITH valid audio_ref on every printed dialogue line passes Check 5.
    draft_recorded = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "dialogue"}]}],
        dialogue={"lines": [{"speaker": "Оксана", "text": "Привіт!", "audio_ref": "V-1"}], "translation_en": ["Hi!"]},
    )
    assert assemble.dialogue_lines_without_audio(draft_recorded) == []
    res_pass = assemble.check_5_assembly(
        draft_recorded, plan, pack, words, "a1", "sounds-letters-and-hello", 1, repo_root=tmp_path, trial=trial
    )
    assert res_pass.passed is True


def test_stop2_and_ac04_answer_leak_covers_writer_added_activity_and_all_tabs():
    """Defect class: Stop 2 / AC-04 — writer-added activity unlisted in plan or answer printed on another tab escapes leak check."""
    dictation_jsx = (
        "<Observe client:load "
        'examples={JSON.parse(\'["молоко"]\')} '
        'practice={JSON.parse(\'[{"guided":false,"audio":{"url":"https://example.com/a.mp3"}}]\')} '
        "/>"
    )
    # Answer 'молоко' printed on Tab 1 (Урок) while dictation is on Tab 2 (Вправи), and activity 'a_added' is NOT in lesson['activities'].
    mdx = (
        "---\ntitle: Lesson 1\ndescription: Test\njob: Test\n---\n"
        "<Tabs>\n"
        '<TabItem label="Урок — Lesson">\n\n'
        "Here is молоко in plain view.\n\n"
        "</TabItem>\n"
        '<TabItem label="Вправи — Activities">\n\n'
        f"{dictation_jsx}\n\n"
        "</TabItem>\n"
        "</Tabs>\n"
    )
    lesson_without_added = {"activities": []}

    # Non-trial defaults (all_tabs=False, include_unlisted=False): misses unlisted activity.
    assert listening.printed_listening_target(mdx, lesson_without_added, {"a_added": [dictation_jsx]}) is None

    # Trial mode (all_tabs=True, include_unlisted=True): catches writer-added activity leaking across tabs!
    leak = listening.printed_listening_target(
        mdx,
        lesson_without_added,
        {"a_added": [dictation_jsx]},
        all_tabs=True,
        include_unlisted=True,
    )
    assert leak is not None
    assert leak.activity == "a_added"
    assert leak.target == "молоко"
    assert leak.code == listening.LISTENING_TARGET_PRINTED

    # Dialogue audio exposing a scored recording on another tab is ALSO caught alongside trial flags (#13965).
    dialogue_leak_mdx = (
        "---\ntitle: Lesson 1\ndescription: Test\njob: Test\n---\n"
        "<Tabs>\n"
        '<TabItem label="Урок — Lesson">\n\n'
        '<DialogueBox client:load exchanges={JSON.parse(\'[{"speaker":"Оксана","text":"Привіт!","audioUrl":"/audio/a1/scored.mp3"}]\')} />\n\n'
        "</TabItem>\n"
        "</Tabs>\n"
    )
    d_leak = listening.printed_listening_target(
        dialogue_leak_mdx,
        lesson_without_added,
        {},
        scored_urls={"/audio/a1/scored.mp3"},
        all_tabs=True,
        include_unlisted=True,
    )
    assert d_leak is not None
    assert d_leak.code == listening.DIALOGUE_AUDIO_LEAK


def test_stop2_unaided_reading_refuses_playable_audio_or_translation_before_first_try():
    """Defect class: Stop 2 — unaided reading task exposes recording or English translation before first try."""
    quiz_with_audio = (
        "<Quiz client:load "
        'questions={JSON.parse(\'[{"question":"Read","host":{"kind":"audio","url":"https://example.com/a.mp3"},'
        '"options":[{"text":"мама","correct":true}]}]\')} />'
    )
    quiz_with_translation = (
        "<Quiz client:load "
        'questions={JSON.parse(\'[{"question":"Read","translation_en":"mom",'
        '"options":[{"text":"мама","correct":true}]}]\')} />'
    )
    for jsx in (quiz_with_audio, quiz_with_translation):
        mdx = f'---\ntitle: L1\ndescription: D\njob: J\n---\n<Tabs><TabItem label="Урок">\n{jsx}\n</TabItem></Tabs>\n'
        lesson = {"activities": [{"id": "a1", "type": "quiz", "learner_reads": ["EX-1"]}]}
        leak = listening.printed_listening_target(mdx, lesson, {"a1": [jsx]}, all_tabs=True, include_unlisted=True)
        assert leak is not None
        assert leak.code == listening.READING_ANSWER_EXPOSED


@pytest.mark.parametrize("tab,content", [
    ("Словник — Vocabulary", "**за́мок**"),
    ("Словник — Vocabulary", "**castle**"),
    ("Ресурси — Resources", "[№ 1](/audio/fixture.mp3)"),
    ("Урок — Lesson", '<audio controls src={"/audio/fixture.mp3"} />'),
    ("Вправи — Activities", '<Quiz questions={JSON.parse(\'{"host":{"url":"/audio/fixture.mp3"}}\')} />'),
])
def test_stop2_refuses_rendered_closing_answers_in_other_page_content(tab, content):
    reading = listening.ClosingReading(
        words=frozenset({"замок"}), glosses=frozenset({"castle"}), urls=frozenset({"/audio/fixture.mp3"}),
    )
    mdx = f'---\ntitle: L1\n---\n<Tabs>\n<TabItem label="{tab}">\n\n{content}\n\n</TabItem>\n</Tabs>\n'
    leak = listening.printed_closing_reading_answer(mdx, reading)
    assert leak is not None
    assert leak.code == listening.READING_ANSWER_EXPOSED
    assert tab in leak.location


def test_closing_read_keeps_core_glosses_and_reserves_a_held_out_formula_recording():
    lesson = {"inventory": {"vocabulary": {"core": [{"evidence": "W-1"}, {"evidence": "W-3"}],
                                           "incidental": ["W-2", "W-4"]}}}
    pack = {"videos": [{"url": "/audio/fixture.mp3", "models": {"words": ["W-4"]}}]}
    words = {"words": [
        {"id": "W-1", "lemma": "село", "gloss_en": "shared fixture gloss"},
        {"id": "W-2", "lemma": "замок", "gloss_en": "shared fixture gloss"},
        {"id": "W-3", "kind": "formula", "text": "Добрий день!"},
        {"id": "W-4", "kind": "formula", "text": "До побачення!"},
    ]}
    reading = listening.closing_reading(lesson, pack, words, ["село / Добрий день! / До побачення! / замок"])
    assert reading.words == {"до", "побачення", "замок"}
    assert reading.word_ids == {"W-2", "W-4"}
    assert reading.glosses == set()
    assert reading.urls == {"/audio/fixture.mp3"}


def test_stop3_refuses_half_or_more_unscored_activities():
    """Defect class: Stop 3 — trial lesson passes with >=50% unscored activities."""
    # 1 scored + 1 unscored (50% unscored) -> REFUSED.
    ok_half, reason_half = check_scored_activity_share(
        {"kind": "teach", "activities": [{"id": "a1", "type": "observe"}, {"id": "a2", "type": "quiz"}]}
    )
    assert not ok_half
    assert CODE_TOO_MANY_UNSCORED in (reason_half or "")

    # 1 scored + 2 unscored (67% unscored) -> REFUSED.
    ok_more, _ = check_scored_activity_share(
        {
            "kind": "teach",
            "activities": [{"id": "a1", "type": "observe"}, {"id": "a2", "type": "letter-grid"}, {"id": "a3", "type": "quiz"}],
        }
    )
    assert not ok_more

    # 2 scored + 1 unscored (33% unscored) -> PASSES.
    ok_pass, reason_pass = check_scored_activity_share(
        {
            "kind": "teach",
            "activities": [{"id": "a1", "type": "observe"}, {"id": "a2", "type": "quiz"}, {"id": "a3", "type": "match-up"}],
        }
    )
    assert ok_pass is True
    assert reason_pass is None

    # about lessons have 0 activities by contract -> PASSES.
    assert check_scored_activity_share({"kind": "about", "activities": []}) == (True, None)


def test_stop3_refuses_non_about_lesson_without_activities():
    ok, reason = check_scored_activity_share({"kind": "teach", "activities": []})
    assert not ok
    assert reason is not None and "0 activities" in reason


def test_arc_history_excludes_words_in_multiline_comments():
    bank = "**Recognise with support** — мама"
    assert parse_lesson(bank, "fixture")["history"]["words"]
    assert parse_lesson(f"<!-- Note for the author:\n{bank}\n-->", "fixture")["history"]["words"] == []


def test_trial_plan_history_feeds_checks_and_manifest_with_active_plan_precedence(tmp_path):
    """Defect class: earlier-position readers disagree on coverage, tiers or plan precedence."""
    earlier = cross_fixture.arc_position(1, "earlier", ["м"])
    earlier["history"] = {
        "words": [
            {"form": f"lemma-{n:03}", "tier": tier, "source": cross_fixture.ARC_DOC_REL, "line": 1}
            for n, tier in enumerate(("use_alone", "use_with_model", "recognise"), 1)
        ],
    }
    active = cross_fixture.arc_position(2, "active")
    active["history"] = {
        "words": [{"form": "lemma-004", "tier": "use_alone", "source": cross_fixture.ARC_DOC_REL, "line": 1}],
    }
    active_plan = cross_fixture.target_plan("active", 2, core=["W-005", "W-007", "W-008"])
    active_core = active_plan["lessons"][0]["inventory"]["vocabulary"]["core"]
    active_core[1]["tier"] = "use_with_model"
    active_core[2]["tier"] = "recognise"
    slug = "my-family"
    plan = cross_fixture.target_plan(slug, 3)
    activity = plan["lessons"][0]["activities"][0]
    activity["targets"] = ["W-001", "W-005"]
    plan["lessons"][0]["inventory"]["vocabulary"]["recycled"] = ["W-001"]
    plan["lessons"][0]["activities"] = [activity]
    paths = cross_fixture.write_level(
        tmp_path,
        plans=[
            cross_fixture.target_plan("earlier", 1, core=["W-006"]),
            active_plan,
            plan,
        ],
        arc=[earlier, active, cross_fixture.arc_position(3, slug)],
    )
    retired = paths["earlier"].parent / "_retired.yaml"
    retired.write_text(yaml.safe_dump({
        "retirement_schema": 1,
        "plans": [{"slug": "earlier", "sha256": hashlib.sha256(paths["earlier"].read_bytes()).hexdigest(), "old_position": 1}],
        "routes": [],
    }))
    settings = _default_trial_doc()
    settings["lessons"].append({"slug": "active", "lesson": 1, "role": "earlier_trial"})
    config = _write_trial_yaml(tmp_path, settings)
    report = plan_validate.validate_plan(LEVEL, slug, plan_path=paths[slug])
    assert report.ok, report.render_text()
    c6 = next(note for note in report.notes if note.code == validate_codes.EARLIER_CORE_NOT_RECYCLED)
    assert "1 of 2" in c6.message and "W-005" in c6.message
    assert all(f"W-00{n}" not in c6.message for n in (2, 3, 4, 6, 7, 8))
    inputs = plan_validate.provisional_input_paths(paths[slug], LEVEL, 3)
    for path in (config, retired, paths["active"], retired.with_name("_arc.yaml")):
        relative = path.relative_to(tmp_path).as_posix()
        assert relative in inputs and relative in report.inputs
    assert paths["earlier"].relative_to(tmp_path).as_posix() not in inputs

    unavailable = {"W-002", "W-003", "W-004", "W-006", "W-007", "W-008"}
    activity["targets"].extend(sorted(unavailable))
    plan["lessons"][0]["inventory"]["vocabulary"]["recycled"].extend(["W-007", "W-008"])
    plan["evidence_ref"] = yaml.safe_load(paths[slug].read_bytes())["evidence_ref"]
    rejected = plan_validate.validate_plan(LEVEL, slug, plan_path=paths[slug], plan_bytes=yaml.safe_dump(plan).encode())
    untaught = [failure.message for failure in rejected.failures if failure.code == validate_codes.A1_ACTIVITY_TARGET_UNTAUGHT]
    assert len(untaught) == len(unavailable)
    assert all(any(word in message for message in untaught) for word in unavailable)
    recycled = [
        failure.message for failure in rejected.failures if failure.code == validate_codes.USED_NOT_INTRODUCED_EARLIER
    ]
    assert len(recycled) == 2 and all(any(word in message for message in recycled) for word in ("W-007", "W-008"))

    _write_trial_yaml(tmp_path, _default_trial_doc(expired=True))
    outside = plan_validate.validate_plan(LEVEL, slug, plan_path=paths[slug])
    assert {validate_codes.A1_ACTIVITY_TARGET_UNTAUGHT, validate_codes.WORKBOOK_ACTIVITY_MISSING} <= {
        failure.code for failure in outside.failures
    }
    with pytest.raises(ValueError, match="prior plans missing at positions 1"):
        plan_validate.provisional_input_paths(paths[slug], LEVEL, 3)


def test_stop5b_unaided_reading_untaught_letters_refused_in_trial_assemble():
    """Defect class: Stop 5b — trial Change 1 relaxation lets untaught letters slip into an unaided reading task."""
    lesson = {
        "steps": [{"id": "s1", "kind": "teach", "practice": ["a1"]}],
        "activities": [{"id": "a1", "type": "quiz", "placement": "inline", "learner_reads": ["EX-1"]}],
    }
    draft = {"activities": [{"id": "a1", "items": [{"kind": "vocabulary"}]}]}
    pack = {"examples": [{"id": "EX-1", "text": "жаба"}]}
    res = assemble._trial_unaided_reading_check(
        draft, lesson, pack, {"a1": []}, cumulative={"а", "м"}, by_step={"s1": {"а", "м"}}
    )
    assert res is not None
    assert res.passed is False
    assert res.code == CODE_UNAIDED_READING_UNTAUGHT_LETTER


def test_stop4_and_change2_inventory_gate_refuses_unglossed_non_use_alone_word(tmp_path):
    """Defect class: Stop 4 / Change 2 — non-use-alone word appears in prose without gloss or gloss_en."""
    plans_dir = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    ev_dir = tmp_path / "curriculum/l2-uk-en/evidence/a1"
    plans_dir.mkdir(parents=True)
    ev_dir.mkdir(parents=True)

    w_base = make_word_record(90, "і", pos="conj", gloss_en="and")
    w1 = make_word_record(1, "мама", gloss_en="mom")
    w2 = make_word_record(2, "тато", gloss_en="dad")
    words_doc = make_words_store(words=[w_base, w1, w2])
    lock.write(ev_dir / "_words.yaml", lock.yaml_bytes(words_doc))
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    lesson = make_plan_lesson(1, [step], core_words=[w1], incidental_words=[w2])
    plan_doc = make_plan(module="sounds-letters-and-hello", lessons=[lesson])
    (plans_dir / "sounds-letters-and-hello.yaml").write_text(yaml.safe_dump(plan_doc, sort_keys=False), encoding="utf-8")

    exp_doc = SimpleNamespace(sha256="1" * 64, units=())
    base_req = tmp_path / "base.yaml"
    base_req.write_text("words:\n  - lemma: і\n    pos: conj\n", encoding="utf-8")
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)

    stream = SimpleNamespace(
        inputs={"expanded_sha256": "1" * 64},
        tokens=[
            {
                "unit": {"tab": "urok", "step": "s1", "block": 0, "activity": None, "role": "prose"},
                "token": "мама",
                "sentence": "мама",
                "class": "resolved",
                "surface": "sentence_token",
                "selected": {"record": "W-1", "forms": ["noun:anim:f:v_naz"], "stressed": "ма\u0301ма"},
            },
            {
                "unit": {"tab": "urok", "step": "s1", "block": 0, "activity": None, "role": "prose"},
                "token": "тато",
                "sentence": "тато",
                "class": "resolved",
                "surface": "sentence_token",
                "selected": {"record": "W-2", "forms": ["noun:anim:m:v_naz"], "stressed": "та\u0301то"},
            },
        ],
    )
    rep_unglossed = inventory_gate.check_lesson(
        "a1",
        "sounds-letters-and-hello",
        1,
        stream,
        plans_dir=plans_dir,
        evidence_dir=ev_dir,
        expanded=exp_doc,
        base_request_path=base_req,
        trial=trial,
    )
    assert any(f.code == CODE_WORD_UNGLOSSED for f in rep_unglossed.failures), rep_unglossed.failures

    # Adding an inline gloss_ref for W-2 in s1 makes it pass!
    stream_glossed = copy.deepcopy(stream)
    stream_glossed.tokens.append(
        {
            "unit": {"tab": "urok", "step": "s1", "block": 0, "activity": None, "role": "gloss_ref"},
            "token": "W-2",
            "sentence": "W-2",
            "class": "resolved",
            "surface": resolver_codes.GLOSS_REF,
            "selected": {"record": "W-2", "forms": [], "stressed": None},
        }
    )
    rep_glossed = inventory_gate.check_lesson(
        "a1",
        "sounds-letters-and-hello",
        1,
        stream_glossed,
        plans_dir=plans_dir,
        evidence_dir=ev_dir,
        expanded=exp_doc,
        base_request_path=base_req,
        trial=trial,
    )
    assert rep_glossed.ok, rep_glossed.failures


# ---------------------------------------------------------------------------
# AC-05: Non-trial prompt is byte-identical; trial prompt passes Check 0
# ---------------------------------------------------------------------------


def test_ac05_writer_prompt_non_trial_unchanged_and_trial_passes_check0(tmp_path):
    """Defect class: trial template block alters non-trial prompt bytes or fails check_rendered_prompt."""
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)

    w1 = make_word_record(1, "слово", gloss_en="word")
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": [],
        "practice": [],
    }
    lesson = make_plan_lesson(1, [step], core_words=[w1])
    lesson["slug"] = "sounds-letters-and-hello"
    card_path = tmp_path / "a1.md"
    card_path.write_text("Style card body.\n", encoding="utf-8")
    l_state = planned.PlannedState(
        level="a1",
        position=1,
        lesson_n=1,
        base_ids=[],
        core_ids={},
        grammar_ids={},
        letters={},
        name_ids={},
        cumulative_core_count=0,
    )
    imm = {
        "band_key": "a1-0",
        "advisory_uk_share": (15, 25),
        "permitted_languages": {"prose": ["en"], "dialogue_line": ["uk"]},
    }
    cited = {"W-1": w1}

    p_none = prompt.render_lesson_prompt(
        lesson, cited, l_state, imm, level="a1", slug="sounds-letters-and-hello", lesson_n=1, style_card_path=card_path
    )
    p_trial = prompt.render_lesson_prompt(
        lesson,
        cited,
        l_state,
        imm,
        level="a1",
        slug="sounds-letters-and-hello",
        lesson_n=1,
        style_card_path=card_path,
        trial=trial,
    )
    assert "A1 Trial Rules" not in p_none
    assert f"A1 Trial Rules (Settings SHA-256: `{trial.sha256}`)" in p_trial

    # Both non-trial and trial prompts MUST pass Check 0 cleanly (no unauthorized lesson numbers like 'lesson 8'!).
    c0_none = prompt.check_rendered_prompt(p_none, lesson, card_path, learner_state=l_state)
    c0_trial = prompt.check_rendered_prompt(p_trial, lesson, card_path, learner_state=l_state)
    assert c0_none.passed, c0_none.errors
    assert c0_trial.passed, c0_trial.errors


def test_stop4_unknown_word_and_pending_stress_still_fail_in_trial():
    """Defect class: Stop 4 — trial mode weakens unknown-word (LEMMA_OUTSIDE_STATE) or unverified-stress (PENDING_STRESS) stops."""
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)
    lesson = {"n": 1, "kind": "teach", "steps": [{"id": "s1", "kind": "teach", "practice": []}], "activities": [], "inventory": {"vocabulary": {"core": [], "incidental": [], "recycled": []}}}

    stream_unknown = SimpleNamespace(
        failures=[{"code": resolver_codes.LEMMA_OUTSIDE_STATE, "message": "unknown lemma", "token": "хтозна", "unit": {"step": "s1"}}],
        tokens=[],
        open_tokens=lambda: [],
    )
    res_unknown = runner.check_7_deterministic(stream_unknown, lesson, trial=trial)
    assert res_unknown["status"] == "failed"
    assert res_unknown["code"] == resolver_codes.LEMMA_OUTSIDE_STATE

    stream_pending = SimpleNamespace(
        failures=[{"code": resolver_codes.PENDING_STRESS, "message": "pending stress", "token": "слово", "unit": {"step": "s1"}}],
        tokens=[],
        open_tokens=lambda: [],
    )
    res_pending = runner.check_7_deterministic(stream_pending, lesson, trial=trial)
    assert res_pending["status"] == "failed"
    assert res_pending["code"] == resolver_codes.PENDING_STRESS


def test_change4_review_context_enforces_change3_change4_coupling(tmp_path):
    """Defect class: review prompt renderer accepts a tampered slice with Change 3 enabled and Change 4 disabled."""
    slice_doc = {
        "lesson_slice": 1,
        "level": "a1",
        "slug": "sounds-letters-and-hello",
        "lesson": 1,
        "plan": {"path": "p.yaml", "module": {}, "index": 0, "has_next": False, "entry": {"n": 1}},
        "pack": {"path": "pk.yaml", "lock": "pk.yaml.lock", "records": {}},
        "words": {"path": "w.yaml", "lock": "w.yaml.lock", "records": {}},
        "lessons_lock": {"path": "l.yaml", "entry": {}},
        "a1_trial": {
            "path": SETTINGS_RELATIVE_PATH.as_posix(),
            "sha256": "a" * 64,
            "changes": {
                "print_with_support": True,
                "planned_word_tiers": True,
                "writer_step_freedom": True,
                "reviewer_judges_structure": False,
            },
        },
    }
    slice_path = tmp_path / "slice.yaml"
    slice_bytes = lock.yaml_bytes(slice_doc)
    slice_path.write_bytes(slice_bytes)
    manifest_doc = {
        "manifest_schema": 2,
        "kind": "lesson",
        "level": "a1",
        "slug": "sounds-letters-and-hello",
        "lesson": 1,
        "inputs": {"slice": {"path": "slice.yaml", "sha256": hashlib.sha256(slice_bytes).hexdigest()}},
    }
    reader = review_render.ManifestReader(manifest_doc, tmp_path)
    with pytest.raises(review_render.RenderError, match="a1_trial_change3_requires_change4"):
        review_render._lesson_context(reader, manifest_doc)


def test_ac05_non_trial_lesson_validate_plan_unchanged_with_a1_trial_installed(tmp_path, monkeypatch):
    """Defect class: AC-05 — installing a1_trial.yaml alters validation outcome or inputs of a non-trial A1 lesson."""
    from scripts.curriculum import pedagogy_config

    monkeypatch.setattr(pedagogy_config, "_immersion_track_key", lambda track: str(track).lower().split("-")[0])
    plan = mechanical_plan()
    pack = mechanical_pack()
    words = mechanical_words()
    world = write_world(tmp_path, plan, pack, words)

    before = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world.plan_path).to_json()
    # Install committed-shape a1_trial.yaml naming sounds-letters-and-hello & my-family (NOT SLUG!).
    _write_trial_yaml(tmp_path, _default_trial_doc())
    after = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world.plan_path).to_json()

    assert after == before
    assert SETTINGS_RELATIVE_PATH.as_posix() not in after["inputs"]


# ---------------------------------------------------------------------------
# Round 2 regression tests (F1-F6, F8 + non-trial byte-identity & tier refusal)
# ---------------------------------------------------------------------------


def _seed_build_module_world(
    tmp_path: Path, *, slug: str = "sounds-letters-and-hello", install_trial: bool = True
) -> tuple[Path, Path, dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Build a minimal isolated module tree for build_module / writer / slice end-to-end tests."""
    plans_dir = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    ev_dir = tmp_path / "curriculum/l2-uk-en/evidence/a1"
    state_dir = ev_dir / "_state" / slug
    site_dir = tmp_path / "site/src/content/docs/a1" / slug
    cards_dir = tmp_path / "docs/style-cards"
    for d in (plans_dir, ev_dir, state_dir, site_dir, cards_dir):
        d.mkdir(parents=True, exist_ok=True)
    (cards_dir / "a1.md").write_text("# A1 Style Card\nKeep explanations concise.\n", encoding="utf-8")
    (plans_dir / "_grammar.yaml").write_text("[]\n", encoding="utf-8")

    w1 = make_word_record(1, "мама", gloss_en="mom")
    words_doc = make_words_store(words=[w1])
    t1 = make_text_record(1, "Мама")
    t2 = make_text_record(2, "Тато")
    pack_doc = make_pack(texts=[t1, t2])
    lesson1: dict[str, Any] = {
        "n": 1,
        "slug": f"{slug}-l1",
        "kind": "teach",
        "title": "Lesson 1",
        "job": "Meet Ukrainian letters and say мама.",
        "rationale": "First lesson.",
        "inventory": {
            "phonetics": {"letters": ["А", "М"]},
            "grammar": [],
            "vocabulary": {
                "core": [{"lemma": "мама", "evidence": "W-1", "forms": ["nom.sg"]}],
                "incidental": [],
                "recycled": [],
            },
        },
        "steps": [
            {
                "id": "s1",
                "kind": "teach",
                "teach": "Introduce А, М and мама.",
                "introduces": {"letters": ["А", "М"], "grammar": [], "vocabulary": ["W-1"]},
                "uses": {"grammar": [], "vocabulary": []},
                "evidence": ["T-1"],
                "practice": ["a1"],
            }
        ],
        "activities": [
            {
                "id": "a1",
                "type": "quiz",
                "placement": "inline",
                "focus": "Recognize мама.",
                "learner_reads": ["T-1"],
            }
        ],
        "consolidation": [],
    }
    lesson2 = copy.deepcopy(lesson1)
    lesson2["n"] = 2
    lesson2["slug"] = f"{slug}-l2"
    lesson2["title"] = "Lesson 2"
    lesson2["inventory"]["phonetics"]["letters"] = []
    lesson2["inventory"]["vocabulary"]["core"] = []
    lesson2["steps"][0]["introduces"] = {"letters": [], "grammar": [], "vocabulary": []}
    lesson2["steps"][0]["evidence"] = ["T-1"]

    plan_doc = {
        "plan_schema": 2,
        "module": f"a1/{slug}",
        "title": "Trial Module",
        "arc_ref": {"position": 1},
        "lessons": [lesson1, lesson2],
    }
    plan_path = plans_dir / f"{slug}.yaml"
    pack_path = ev_dir / f"{slug}.yaml"
    words_path = ev_dir / "_words.yaml"
    lock.write(plan_path, lock.yaml_bytes(plan_doc))
    lock.write(pack_path, lock.yaml_bytes(pack_doc))
    lock.write(words_path, lock.yaml_bytes(words_doc))
    lesson_lock.write_lesson_lock("a1", slug, repo_root=tmp_path)
    if install_trial:
        _write_trial_yaml(tmp_path, _default_trial_doc())
    return plan_path, state_dir, plan_doc, pack_doc, words_doc


def test_f1_build_module_and_cli_render_prompt_pass_trial_and_keep_nontrial_byte_identical(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    """Defect class: F1 — production build_module/cli render-prompt omit trial hash/rules or alter non-trial prompts."""
    from scripts.build.fresh import cli, module, preflight
    from scripts.build.fresh.adapt import AdaptSelection
    from scripts.curriculum import pedagogy_config

    monkeypatch.setattr(pedagogy_config, "_immersion_track_key", lambda track: str(track).lower().split("-")[0])
    monkeypatch.setattr(
        module,
        "planned_state",
        lambda *a, **kw: planned.PlannedState(
            level="a1",
            position=1,
            lesson_n=1,
            base_ids=(),
            core_ids={},
            grammar_ids={},
            letters={},
            name_ids={},
            cumulative_core_count=0,
        ),
    )
    imm_payload = {
        "band_key": "a1-0",
        "advisory_uk_share": (15, 25),
        "permitted_languages": {"prose": ["en"], "dialogue_line": ["uk"]},
    }
    monkeypatch.setattr(module, "lesson_immersion_payload", lambda *a, **kw: copy.deepcopy(imm_payload))
    monkeypatch.setattr(cli, "lesson_immersion_payload", lambda *a, **kw: copy.deepcopy(imm_payload))
    monkeypatch.setattr(
        module,
        "preflight_lesson",
        lambda *a, **kw: preflight.PreflightResult(
            passed=True, status="ok", gaps=[], homographs=[], homograph_count=0
        ),
    )
    fake_selection = AdaptSelection(
        path=tmp_path / "adapt.json",
        sha256="b" * 64,
        blocks={},
        fixes={},
        letters=frozenset({"а", "м"}),
    )

    # 1. Non-trial lesson 2 prompt MUST be byte-identical with and without a1_trial.yaml installed.
    tree_without = tmp_path / "without"
    _, state_without, _, _, _ = _seed_build_module_world(tree_without, install_trial=False)
    monkeypatch.setattr(module, "load_selection", lambda *a, **kw: fake_selection)

    def _stop_writer(**kw):
        raise module.WriterCallError("stop-after-prompt")

    module.build_module(
        "a1",
        "sounds-letters-and-hello",
        repo_root=tree_without,
        lesson_n=2,
        writer_seat="claude:claude-opus-5-5",
        writer_dispatch=_stop_writer,
        adapt=True,
    )
    prompt_without = (state_without / "lesson-2.prompt.md").read_bytes()

    tree_with = tmp_path / "with"
    _, state_with, _, _, _ = _seed_build_module_world(tree_with, install_trial=True)
    module.build_module(
        "a1",
        "sounds-letters-and-hello",
        repo_root=tree_with,
        lesson_n=2,
        writer_seat="claude:claude-opus-5-5",
        writer_dispatch=_stop_writer,
        adapt=True,
    )
    prompt_with = (state_with / "lesson-2.prompt.md").read_bytes()
    assert prompt_with == prompt_without
    assert b"A1 Trial Rules" not in prompt_with
    assert b"Print only letters already taught or introduced at that step" in prompt_with

    # 2. Trial lesson 1 prompt via build_module MUST include settings hash + Change 1-3 rules + Change 1 adapt text.
    trial_settings = load_a1_trial(tree_with)
    assert trial_settings is not None
    module.build_module(
        "a1",
        "sounds-letters-and-hello",
        repo_root=tree_with,
        lesson_n=1,
        writer_seat="claude:claude-opus-5-5",
        writer_dispatch=_stop_writer,
        adapt=True,
    )
    trial_prompt = (state_with / "lesson-1.prompt.md").read_text(encoding="utf-8")
    assert trial_settings.sha256 in trial_prompt
    assert "A1 Trial Rules" in trial_prompt
    assert "A1 trial print rule (Change 1)" in trial_prompt
    assert "writer_structure" in trial_prompt
    assert "Keep the spoken script out of every printed field" not in trial_prompt

    # 3. cli.py render-prompt also passes trial for lesson 1 and omits it for lesson 2.
    monkeypatch.setattr(cli, "REPO_ROOT", tree_with)
    monkeypatch.setattr(
        cli,
        "planned_state",
        lambda *a, **kw: planned.PlannedState(
            level="a1",
            position=1,
            lesson_n=1,
            base_ids=(),
            core_ids={},
            grammar_ids={},
            letters={},
            name_ids={},
            cumulative_core_count=0,
        ),
    )
    capsys.readouterr()
    assert cli.main(["--repo-root", str(tree_with), "render-prompt", "a1", "sounds-letters-and-hello", "--lesson", "1"]) == 0
    out_trial = capsys.readouterr().out
    assert cli.main(["--repo-root", str(tree_with), "render-prompt", "a1", "sounds-letters-and-hello", "--lesson", "2"]) == 0
    out_nontrial = capsys.readouterr().out
    assert trial_settings.sha256 in out_trial
    assert "A1 Trial Rules" not in out_nontrial


def test_f2_writer_extracts_writer_structure_and_validates_added_activity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Defect class: F2 — Change 3 unreachable in production because writer cannot deliver steps or add activities."""
    from scripts.build.fresh import cli, module, preflight, writer
    from scripts.curriculum import pedagogy_config

    monkeypatch.setattr(pedagogy_config, "_immersion_track_key", lambda track: str(track).lower().split("-")[0])
    monkeypatch.setattr(
        module,
        "planned_state",
        lambda *a, **kw: planned.PlannedState(
            level="a1",
            position=1,
            lesson_n=1,
            base_ids=(),
            core_ids={},
            grammar_ids={},
            letters={},
            name_ids={},
            cumulative_core_count=0,
        ),
    )
    imm_payload = {
        "band_key": "a1-0",
        "advisory_uk_share": (15, 25),
        "permitted_languages": {"prose": ["en"], "dialogue_line": ["uk"]},
    }
    monkeypatch.setattr(module, "lesson_immersion_payload", lambda *a, **kw: copy.deepcopy(imm_payload))
    monkeypatch.setattr(cli, "lesson_immersion_payload", lambda *a, **kw: copy.deepcopy(imm_payload))
    monkeypatch.setattr(
        module,
        "preflight_lesson",
        lambda *a, **kw: preflight.PreflightResult(
            passed=True, status="ok", gaps=[], homographs=[], homograph_count=0
        ),
    )

    tree = tmp_path / "repo"
    _, _state_dir, plan_doc, pack_doc, _ = _seed_build_module_world(tree, install_trial=True)
    trial_settings = load_a1_trial(tree)
    assert trial_settings is not None
    trial = trial_settings.lesson_for("a1", "sounds-letters-and-hello", 1)
    assert trial is not None

    reply_payload = make_draft(
        module="a1/sounds-letters-and-hello",
        n=1,
        steps=[
            {
                "id": "s1",
                "blocks": [
                    {"kind": "quote", "ref": "T-1"},
                    {"kind": "quote", "ref": "T-2"},
                    {"kind": "activity", "ref": "a1"},
                    {"kind": "activity", "ref": "a2"},
                ],
            }
        ],
        activities=[
            {
                "id": "a1",
                "instruction": "Pick the word.",
                "items": [
                    {
                        "kind": "vocabulary",
                        "target_record": "W-1",
                        "option_records": ["W-1", "W-2", "W-3"],
                        "question": "Find mom",
                        "options": ["мама", "тато", "дім"],
                        "correct": 0,
                        "explanation": "мама means mom.",
                        "option_why": ["mom", "dad", "home"],
                    }
                ]
                * 4,
            },
            {
                "id": "a2",
                "instruction": "Match words.",
                "left_role": "form",
                "right_role": "gloss",
                "pairs": [
                    {"left": "мама", "left_record": "W-1", "right": "mom", "why": "mother"},
                    {"left": "тато", "left_record": "W-2", "right": "dad", "why": "father"},
                    {"left": "дім", "left_record": "W-3", "right": "home", "why": "house"},
                    {"left": "кіт", "left_record": "W-4", "right": "cat", "why": "animal"},
                ],
            },
        ],
        consolidation={"activities": []},
        validate=False,
    )
    reply_payload["writer_structure"] = {
        "steps": [
            {
                "id": "s1",
                "kind": "teach",
                "introduces": {"letters": ["А", "М"], "grammar": [], "vocabulary": ["W-1"]},
                "evidence": ["T-1", "T-2"],
                "practice": ["a1", "a2"],
            }
        ],
        "activities": [
            {"id": "a1", "type": "quiz", "placement": "inline"},
            {"id": "a2", "type": "match-up", "placement": "inline"},
        ],
        "consolidation": [],
    }

    # 1. Non-trial writer returning writer_structure MUST be refused by schema validation.
    raw_yaml = yaml.safe_dump(reply_payload, sort_keys=False, allow_unicode=True)
    with pytest.raises(writer.DraftValidationError):
        writer.parse_and_validate_reply(raw_yaml, level="a1", plan_activity_types={"a1": "quiz"})

    # 2. Through build_module + real dispatch_writer (with fake_seat): extracts writer_structure,
    #    saves lesson-1.steps.yaml atomically, validates added activity a_new, and passes Check 3!
    captured: dict[str, Any] = {}

    def _fake_seat(task_id: str, prompt_path: Path, result_path: Path) -> None:
        payload = copy.deepcopy(reply_payload)
        result_path.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), encoding="utf-8")

    def _fake_runner(level, slug, n, **kw):
        captured["draft"] = kw["draft"]
        captured["steps_path"] = kw["state_dir"] / f"lesson-{n}.steps.yaml"
        ws = load_writer_structure(kw["state_dir"], n)
        assert ws is not None
        effective = apply_writer_structure(plan_doc["lessons"][0], ws, level="a1", pack=pack_doc, trial=trial)
        c3 = runner.check_3_structure(kw["draft"], effective)
        captured["c3"] = c3
        return {"passed": True, "manifest_sha256": "a" * 64}

    res = module.build_module(
        "a1",
        "sounds-letters-and-hello",
        repo_root=tree,
        lesson_n=1,
        writer_seat="claude:claude-opus-5-5",
        writer_dispatch=lambda **kw: writer.dispatch_writer(**kw, fake_seat=_fake_seat),
        runner=_fake_runner,
    )
    assert res["lessons"][0]["passed"] is True
    assert captured["steps_path"].is_file()
    assert "writer_structure" not in captured["draft"]
    assert captured["c3"]["status"] == "passed"


def test_f3_writer_structure_cannot_widen_introduces_or_weaken_learner_reads():
    """Defect class: F3 (security) — writer step list widens taught letters or clears/drops learner_reads to bypass Stops 2 & 5."""
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)
    pack = make_pack(texts=[make_text_record(1, "Мама")])
    plan_lesson = {
        "n": 1,
        "kind": "teach",
        "title": "L1",
        "job": "Read мама.",
        "inventory": {"phonetics": {"letters": ["А", "М"]}, "grammar": [], "vocabulary": {"core": [], "incidental": [], "recycled": []}},
        "steps": [
            {"id": "s1", "kind": "teach", "introduces": {"letters": ["А", "М"], "grammar": [], "vocabulary": []}, "evidence": ["T-1"], "practice": ["a1"]},
        ],
        "activities": [{"id": "a1", "type": "quiz", "placement": "inline", "learner_reads": ["T-1"]}],
        "consolidation": [],
    }

    # Route 1a: widening introduces.letters with untaught letters Ж, Б MUST fail closed.
    widened_letters = {
        "steps": [{"id": "s1", "kind": "teach", "introduces": {"letters": ["А", "М", "Ж", "Б"]}, "evidence": ["T-1"], "practice": ["a1"]}],
        "activities": [{"id": "a1", "type": "quiz", "placement": "inline"}],
        "consolidation": [],
    }
    with pytest.raises(A1TrialStructureError) as exc_wide:
        apply_writer_structure(plan_lesson, widened_letters, level="a1", pack=pack, trial=trial)
    assert exc_wide.value.code == CODE_PLAN_LOCKED_FIELD

    # Route 1b: moving letter introductions onto a non-teach step MUST fail closed.
    non_teach_letters = {
        "steps": [{"id": "s1", "kind": "practice", "introduces": {"letters": ["А", "М"]}, "evidence": ["T-1"], "practice": ["a1"]}],
        "activities": [{"id": "a1", "type": "quiz", "placement": "inline"}],
        "consolidation": [],
    }
    with pytest.raises(A1TrialStructureError) as exc_kind:
        apply_writer_structure(plan_lesson, non_teach_letters, level="a1", pack=pack, trial=trial)
    assert exc_kind.value.code == CODE_PLAN_LOCKED_FIELD

    # Route 2a: clearing learner_reads to [] or None on a kept activity MUST fail closed.
    for cleared in ([], None):
        cleared_reads = {
            "steps": [{"id": "s1", "kind": "teach", "introduces": {"letters": ["А", "М"]}, "evidence": ["T-1"], "practice": ["a1"]}],
            "activities": [{"id": "a1", "type": "quiz", "placement": "inline", "learner_reads": cleared}],
            "consolidation": [],
        }
        with pytest.raises(A1TrialStructureError) as exc_clr:
            apply_writer_structure(plan_lesson, cleared_reads, level="a1", pack=pack, trial=trial)
        assert exc_clr.value.code == CODE_PLAN_LOCKED_FIELD

    # Route 2b: dropping a learner_reads activity altogether MUST fail closed.
    dropped_reads = {
        "steps": [{"id": "s1", "kind": "teach", "introduces": {"letters": ["А", "М"]}, "evidence": ["T-1"], "practice": ["a_other"]}],
        "activities": [{"id": "a_other", "type": "quiz", "placement": "inline"}],
        "consolidation": [],
    }
    with pytest.raises(A1TrialStructureError) as exc_drop:
        apply_writer_structure(plan_lesson, dropped_reads, level="a1", pack=pack, trial=trial)
    assert exc_drop.value.code == CODE_PLAN_LOCKED_FIELD


def test_f4_scored_word_order_catches_bilingual_table_paradigm_and_recap_after_task():
    """Defect class: F4 — words modelled after a scored task in bilingual/table/paradigm/recap/unknown blocks falsely pass."""
    lesson = {
        "n": 1,
        "kind": "teach",
        "inventory": {
            "vocabulary": {
                "core": [{"lemma": "мама", "evidence": "W-9", "forms": ["nom.sg"]}],
                "incidental": [],
                "recycled": [],
            }
        },
        "steps": [{"id": "s1", "kind": "teach", "practice": ["a1"]}],
        "activities": [{"id": "a1", "type": "quiz", "placement": "inline"}],
    }
    draft = {
        "steps": [
            {
                "id": "s1",
                "blocks": [
                    {"kind": "prose", "text": "Intro"},
                    {"kind": "activity", "ref": "a1"},
                    {"kind": "prose", "text": "Middle"},
                    {"kind": "bilingual", "lines": [["Мама", "Mom"]]},
                ],
            }
        ],
        "activities": [{"id": "a1", "items": []}],
    }
    allow = Allowlist.from_records([make_word_record(9, "мама", gloss_en="mom")])

    # Word first shown AFTER the quiz at block 1 in bilingual_3_0, table_3_0_0, paradigm_3_0, recap_print_0, or unknown key -> MUST FAIL.
    for late_key in ("bilingual_3_0", "table_3_0_0", "paradigm_3_0", "recap_print_0", "future_unknown_block"):
        stream_late = SimpleNamespace(
            failures=[],
            tokens=[
                {"class": "word_resolved", "token": "мама", "selected": {"record": "W-9"}, "unit": {"tab": "urok", "step": "s1", "block": late_key}},
                {"class": "word_resolved", "role": "item_answer", "token": "мама", "selected": {"record": "W-9"}, "unit": {"tab": "urok", "step": "s1", "activity": "a1"}},
            ],
            open_tokens=lambda: [],
        )
        res = runner._trial_check_scored_word_order(stream_late, lesson, draft, pack=None, allowlist=allow)
        assert res is not None, f"expected late_key={late_key!r} to fail"
        assert res["code"] == CODE_UNMODELLED_SCORED_WORD

    # Word first shown BEFORE the quiz at block 0 in bilingual_0_0 -> MUST PASS.
    stream_early = SimpleNamespace(
        failures=[],
        tokens=[
            {"class": "word_resolved", "token": "мама", "selected": {"record": "W-9"}, "unit": {"tab": "urok", "step": "s1", "block": "bilingual_0_0"}},
            {"class": "word_resolved", "role": "item_answer", "token": "мама", "selected": {"record": "W-9"}, "unit": {"tab": "urok", "step": "s1", "activity": "a1"}},
        ],
        open_tokens=lambda: [],
    )
    assert runner._trial_check_scored_word_order(stream_early, lesson, draft, pack=None, allowlist=allow) is None


def test_f5_plan_validate_accepts_tier_on_trial_and_refuses_outside_trial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Defect class: F5 — plan schema rejects Change-2 tier field OR non-trial lesson accepts tier."""
    from scripts.curriculum import pedagogy_config

    monkeypatch.setattr(pedagogy_config, "_immersion_track_key", lambda track: str(track).lower().split("-")[0])

    # Drop use_mode alias: only 'tier' is read.
    assert word_tier({"lemma": "мама", "evidence": "W-1", "use_mode": "use_with_model"}, group="core") == WORD_TIER_USE_ALONE
    assert word_tier({"lemma": "мама", "evidence": "W-1", "tier": "use_with_model"}, group="core") == WORD_TIER_USE_WITH_MODEL

    plan = mechanical_plan()
    plan["lessons"][0]["inventory"]["vocabulary"]["core"][0]["tier"] = "use_with_model"
    pack = mechanical_pack()
    words = mechanical_words()

    # 1. Non-trial lesson with tier -> MUST FAIL plan validation (even though schema allows the optional key).
    non_trial_root = tmp_path / "nontrial"
    world_off = write_world(non_trial_root, plan, pack, words)
    _write_trial_yaml(non_trial_root, _default_trial_doc())  # names sounds-letters-and-hello, NOT SLUG
    rep_off = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world_off.plan_path)
    assert any(f.code == validate_codes.A1_TRIAL_CONFIG_INVALID and "tier" in f.message for f in rep_off.failures)

    # 2. Active A1 trial lesson with tier -> MUST PASS schema + tier check (no schema_violation or trial tier refusal).
    trial_root = tmp_path / "trial"
    world_on = write_world(trial_root, plan, pack, words)
    _write_trial_yaml(
        trial_root,
        _default_trial_doc(lessons=[{"slug": SLUG, "lesson": 1, "role": "opener"}]),
    )
    rep_on = plan_validate.validate_plan(LEVEL, SLUG, plan_path=world_on.plan_path)
    assert not any(f.code in {validate_codes.SCHEMA_VIOLATION, validate_codes.A1_TRIAL_CONFIG_INVALID} for f in rep_on.failures)


def test_f6_slice_and_review_prompts_include_writer_structure_and_added_records(tmp_path: Path):
    """Defect class: F6 — reviewer sees only plan steps/records and misses writer_structure or records cited by added steps."""
    tree = tmp_path / "repo"
    _, state_dir, _, _, _ = _seed_build_module_world(tree, install_trial=True)
    ws_data = {
        "steps": [
            {
                "id": "s1",
                "kind": "teach",
                "introduces": {"letters": ["А", "М"], "grammar": [], "vocabulary": ["W-1"]},
                "evidence": ["T-1", "T-2"],
                "practice": ["a1", "a_new"],
            }
        ],
        "activities": [
            {"id": "a1", "type": "quiz", "placement": "inline"},
            {"id": "a_new", "type": "match-up", "placement": "inline"},
        ],
        "consolidation": [],
    }
    lock.atomic_write(state_dir / "lesson-1.steps.yaml", lock.yaml_bytes(ws_data))

    slice_doc = manifest.project_lesson_slice(tree, "a1", "sounds-letters-and-hello", 1, state_dir / "lessons.lock.yaml")
    # T-2 was cited ONLY by writer_structure, NOT by the plan -> MUST appear in projected pack records.
    assert "T-2" in slice_doc["pack"]["records"]
    assert slice_doc["writer_structure"]["structure"] == ws_data

    # Both review and re-review templates render writer_structure_yaml when present, and emit byte-identical
    # output under the production trim_blocks/lstrip_blocks Jinja environment when absent (F10 / AC-05).
    for template_name in ("lesson-review.md.j2", "lesson-rereview.md.j2"):
        src = (review_render.PROMPTS_DIR / template_name).read_text(encoding="utf-8")
        idx = src.index("### Lesson Plan Entry")
        snippet = "\n".join(src[idx:].splitlines()[:12])
        env = review_render.ImmutableSandboxedEnvironment(
            loader=review_render.DictLoader({"t": snippet}),
            undefined=review_render.StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )
        env.filters["fence"] = review_render.data_fence
        base = {"lesson_plan_yaml": "n: 1\n", "learner_state_yaml": "{}\n", "immersion_yaml": "{}\n"}
        without_ws = env.get_template("t").render(**base)
        with_ws = env.get_template("t").render(**base, writer_structure_yaml=review_render.dump_yaml(ws_data))
        expected_plan_gap = f"### Lesson Plan Entry\n{review_render.data_fence('n: 1\n', 'yaml')}\n\n### Learner State Before This Lesson (Planned, Complete)"
        assert expected_plan_gap in without_ws
        assert "Writer's Step And Activity List" not in without_ws
        assert f"{review_render.data_fence('n: 1\n', 'yaml')}\n\n### Writer's Step And Activity List (A1 Trial Change 3" in with_ws
        assert "\n\n### Learner State Before This Lesson (Planned, Complete)" in with_ws
        assert "T-2" in with_ws


def test_f8_malformed_yaml_and_symlink_loop_raise_typed_errors(tmp_path: Path):
    """Defect class: F8 / python-314-fail-closed — malformed YAML, invalid UTF-8, unhashable keys, scalar fields, or symlink loops raise raw exceptions."""
    # 1. Invalid UTF-8 bytes in settings and in writer steps file -> typed errors.
    with pytest.raises(A1TrialConfigError) as exc_utf8:
        parse_a1_trial_bytes(b"\xff\xfe\x00invalid")
    assert exc_utf8.value.code == CODE_CONFIG_INVALID

    (tmp_path / "lesson-1.steps.yaml").write_bytes(b"\xff\xfe\x00invalid")
    with pytest.raises(A1TrialStructureError) as exc_ws_utf8:
        load_writer_structure(tmp_path, 1)
    assert exc_ws_utf8.value.code == CODE_WRITER_STRUCTURE_INVALID

    # 2. Unhashable YAML key in settings and steps file -> typed errors (never TypeError).
    unhashable = b"{[1, 2]: value}\n"
    with pytest.raises(A1TrialConfigError) as exc_uh:
        parse_a1_trial_bytes(unhashable)
    assert exc_uh.value.code == CODE_CONFIG_INVALID

    (tmp_path / "lesson-1.steps.yaml").write_bytes(unhashable)
    with pytest.raises(A1TrialStructureError) as exc_ws_uh:
        load_writer_structure(tmp_path, 1)
    assert exc_ws_uh.value.code == CODE_WRITER_STRUCTURE_INVALID

    # 3. Mixed-type extra keys in settings -> typed error (never TypeError from sorted()).
    mixed_keys = _default_trial_doc()
    mixed_keys[1] = "int-key"
    mixed_keys["extra_str"] = "str-key"
    with pytest.raises(A1TrialConfigError) as exc_mix:
        parse_a1_trial_bytes(yaml.safe_dump(mixed_keys, sort_keys=False).encode("utf-8"))
    assert exc_mix.value.code == CODE_CONFIG_INVALID

    # 4. Scalar evidence / introduces / error_refs in apply_writer_structure -> typed error (never TypeError).
    settings = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc(), sort_keys=False).encode("utf-8"))
    trial = settings.lesson_for("a1", "sounds-letters-and-hello", 1)
    pack = make_pack(texts=[make_text_record(1, "Мама")])
    plan_lesson = {"n": 1, "kind": "teach", "steps": [{"id": "s1", "kind": "teach"}], "activities": [], "consolidation": []}
    for bad_ws in (
        {"steps": [{"id": "s1", "kind": "teach", "evidence": 5}]},
        {"steps": [{"id": "s1", "kind": "teach", "introduces": 5}]},
        {"steps": [{"id": "s1", "kind": "teach"}], "activities": [{"id": "a1", "type": "quiz", "placement": "inline", "error_refs": 5}]},
        {"steps": [{"id": "s1", "kind": "teach"}], "activities": [{"id": "a1", "type": "quiz", "placement": ["inline"]}]},
    ):
        with pytest.raises(A1TrialStructureError) as exc_scalar:
            apply_writer_structure(plan_lesson, bad_ws, level="a1", pack=pack, trial=trial)
        assert exc_scalar.value.code == CODE_WRITER_STRUCTURE_INVALID

    # 5. Parent-directory symlink loop -> typed A1TrialConfigError (CPython 3.12 & 3.14).
    loop_a = tmp_path / "loop_a"
    loop_b = tmp_path / "loop_b"
    loop_a.symlink_to(loop_b)
    loop_b.symlink_to(loop_a)
    with pytest.raises(A1TrialConfigError) as exc_loop:
        load_a1_trial(tmp_path, path=loop_a / "a1_trial.yaml")
    assert exc_loop.value.code == CODE_CONFIG_INVALID


def test_step_freedom_cannot_replace_or_drop_an_assessment_picture():
    trial = parse_a1_trial_bytes(yaml.safe_dump(_default_trial_doc()).encode()).lesson_for("a1", "my-family", 1)
    task = {"context_en": "Name the two people."}
    step = {"id": "s1", "kind": "recap", "task": task, "evidence": ["I-1", "I-2"]}
    plan = {"steps": [step], "activities": [], "consolidation": []}
    pack = {"images": [{"id": f"I-{n}"} for n in range(1, 4)]}
    for refs in (["I-1"], ["I-1", "I-3"], ["I-2", "I-1"]):
        structure = {"steps": [dict(step, evidence=refs)], "activities": [], "consolidation": []}
        if set(refs) == set(step["evidence"]):
            assert apply_writer_structure(plan, structure, level="a1", pack=pack, trial=trial)["steps"][0]["evidence"] == refs
        else:
            with pytest.raises(A1TrialStructureError, match="picture cues"):
                apply_writer_structure(plan, structure, level="a1", pack=pack, trial=trial)
