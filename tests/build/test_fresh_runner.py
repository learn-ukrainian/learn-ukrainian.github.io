"""E3b1 ordered runner and contract edge cases."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from scripts.build.fresh import assemble, module, runner, writer
from scripts.build.fresh.preflight import PreflightResult
from scripts.build.fresh.regeneration import (
    invalidate_lesson_resolution,
    load_ledger,
    record_failure,
    record_success,
    writer_inputs,
)
from scripts.curriculum.evidence import lock
from scripts.curriculum.learner_state.inventory_gate import GateFailure, GateReport
from scripts.curriculum.learner_state.planned import PlannedState
from scripts.curriculum.resolver import receipts
from scripts.curriculum.resolver.inputs import Allowlist
from tests.build.test_fresh_a1_trial import _seed_build_module_world
from tests.build.test_fresh_assemble import (
    make_draft,
    make_pack,
    make_plan,
    make_plan_lesson,
    make_text_record,
    make_word_record,
    make_words_store,
    seed_publication_registry,
    validate_fixture_draft,
    validate_fixture_pack,
    validate_fixture_plan,
    validate_fixture_words,
)
from tests.curriculum.resolver.evidence_helpers import receipt_sources  # noqa: F401

pytestmark = pytest.mark.reads_content
ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("saved", ["valid", "stale", "malformed", "symlink", "dangling", "replaced", "generated", "retry"])
def test_module_build_checks_saved_steps_when_writer_omits_structure(tmp_path, monkeypatch, saved):
    """A prewritten structure must reach the writer and survive a reply that omits writer_structure."""
    slug = "sounds-letters-and-hello"
    _, state, plan, _, _ = _seed_build_module_world(tmp_path)
    lesson = plan["lessons"][0]
    structure = {
        "steps": [dict(lesson["steps"][0], id="s3", evidence=["T-1", "T-2"], teach="Use the {{gloss:...}} marker.")],
        "activities": [{"id": "a1", "type": "order", "placement": "inline"}],
    }
    steps = state / "lesson-1.steps.yaml"
    original = b"# Prewritten steps\n" + lock.yaml_bytes(structure)
    if saved == "stale":
        stale = copy.deepcopy(structure)
        stale["steps"][0]["introduces"]["letters"] = []
        original = lock.yaml_bytes(stale)
    elif saved in {"malformed", "replaced"}:
        original = b"steps: [\n"
    if saved in {"symlink", "dangling"}:
        target = tmp_path / "steps-target.yaml"
        if saved == "symlink":
            target.write_bytes(original)
        steps.symlink_to(target)
    elif saved != "generated":
        steps.write_bytes(original)

    monkeypatch.setattr(module, "planned_state", lambda *a, **kw: PlannedState("a1", 1, 1, (), {}, {}, {}, {}, 0))
    monkeypatch.setattr(
        module,
        "lesson_immersion_payload",
        lambda *a, **kw: {"band_key": "a1-0", "advisory_uk_share": (15, 25), "permitted_languages": {"prose": ["en"]}},
    )
    monkeypatch.setattr(module, "preflight_lesson", lambda *a, **kw: PreflightResult(True, "ok", [], [], 0))

    class CheckedStructure(Exception):
        pass

    def stop_after_structure(*args, **kwargs):
        raise CheckedStructure

    monkeypatch.setattr(runner, "check_4_activities", stop_after_structure)
    ledger_path = state / "lesson-1.regeneration.yaml"
    seat_attempts = []

    def finish_after_structure(*args, **kwargs):
        # Exercise the real structure gate, then provide the successful ledger
        # snapshot that the later checks would record.
        try:
            report = runner.run_lesson(*args, **kwargs)
        except CheckedStructure:
            inputs = kwargs["expected_inputs"]
            snapshot = writer_inputs(inputs, inputs["style_card_sha256"], inputs["prompt_sha256"])
            snapshot["draft_sha256"] = hashlib.sha256((state / "lesson-1.draft.yaml").read_bytes()).hexdigest()
            record_success(ledger_path, slug, 1, snapshot)
            return {"passed": True, "manifest_sha256": "a" * 64}
        if saved == "retry" and report["checks"][2]["reason"] == "evidence_not_in_plan: ['T-999']":
            return report
        pytest.fail(f"Expected to reach Check 4: {report}")

    def dispatch(**kwargs):
        reply = make_draft(
            module=f"a1/{slug}",
            steps=[
                {
                    "id": "s3",
                    "blocks": [
                        {"kind": "quote", "ref": "T-1"},
                        {"kind": "quote", "ref": "T-2"},
                        {"kind": "activity", "ref": "a1"},
                    ],
                },
            ],
            activities=[
                {
                    "id": "a1",
                    "instruction": "Put these in order.",
                    "items": ["Second", "First"],
                    "correct_order": [1, 0],
                    "explanation": "First comes before Second.",
                },
            ],
            validate=False,
        )
        if saved in {"replaced", "generated"}:
            reply["writer_structure"] = structure
        if saved == "retry" and kwargs["attempt"] == 1:
            reply["steps"][0]["blocks"].append({"kind": "quote", "ref": "T-999"})

        def fake_seat(task_id, prompt_file, result_file):
            seat_attempts.append(kwargs["attempt"])
            prompt = prompt_file.read_text(encoding="utf-8")
            if saved in {"valid", "retry"}:
                assert "#### Step `s3`" in prompt
                assert "#### Step `s1`" not in prompt
                assert "- `a1`: type: `order`" in prompt
                assert "### Record `T-2`" in prompt
                assert "- teach: Use the {{gloss:W-...}} marker." in prompt
            if saved == "retry" and kwargs["attempt"] == 2:
                assert "evidence_not_in_plan: ['T-999']" in prompt
            echoed = dict(re.findall(r'^  (\w+): "([0-9a-f]{64})"$', prompt, re.MULTILINE))
            reply["inputs"] = {key: echoed[key] for key in reply["inputs"]}
            result_file.write_bytes(lock.yaml_bytes(reply))

        written = writer.dispatch_writer(**kwargs, fake_seat=fake_seat)
        if saved in {"valid", "retry"}:
            actual_prompt = state / f"lesson-1.attempt-{kwargs['attempt']}.prompt.md"
            assert written["prompt_sha256"] == hashlib.sha256(actual_prompt.read_bytes()).hexdigest()
            assert written["prompt_sha256"] != kwargs["prompt_sha256"]
        return written

    result = module.build_module(
        "a1",
        slug,
        repo_root=tmp_path,
        lesson_n=1,
        writer_seat="agy:fixture",
        writer_dispatch=dispatch,
        runner=finish_after_structure,
    )["lessons"][0]
    if saved in {"valid", "replaced", "generated", "retry"}:
        assert result["passed"], result["reason"]
        if saved in {"valid", "retry"}:
            assert steps.read_bytes() == original
        else:
            assert yaml.safe_load(steps.read_bytes()) == structure
        if saved == "retry":
            assert seat_attempts == [1, 2]
            assert result["regenerations"] == 1
        if saved == "generated":
            ledger_before = ledger_path.read_bytes()

            def unexpected_writer(**kwargs):
                pytest.fail("A current successful draft must not make another writer call")

            rerun = module.build_module(
                "a1",
                slug,
                repo_root=tmp_path,
                lesson_n=1,
                writer_seat="agy:fixture",
                writer_dispatch=unexpected_writer,
                runner=finish_after_structure,
            )
            assert rerun["complete"]
            assert ledger_path.read_bytes() == ledger_before
    else:
        code = "a1_trial_plan_locked_field" if saved == "stale" else "a1_trial_writer_structure_invalid"
        assert result["reason"].startswith(code), result
        assert result["stopping_check"] == 1
        assert not (state / "lesson-1.draft.yaml").exists()
        if saved in {"symlink", "dangling"}:
            assert steps.is_symlink()
        else:
            assert steps.read_bytes() == original


def _confirm_fixture_form(state: Path, item: dict) -> None:
    resolution = receipts.check_receipts(state / "lesson-1.resolutions.yaml")
    demand = item["requires"]
    options = item["options"]
    authored = yaml.safe_load((state / "lesson-1.draft.yaml").read_text(encoding="utf-8"))
    doc = {
        "requirements_schema": 2,
        "lesson": resolution["lesson"],
        "inputs": receipts.requirement_inputs(resolution["inputs"], authored),
        "items": [
            {
                "activity": "a1",
                "item": 0,
                "requires": demand,
                "payload_sha256": receipts.requirement_payload_sha256(
                    receipts.requirement_sentence(item), options, 0, demand
                ),
                "decision": "confirm",
                "reason": "fixture checks receipt plumbing",
                "requires_forced": True,
                "options": [
                    {"text": text, "judgement": "valid" if i == 0 else "invalid", "evidence": ["vesum:5682038-5682052"]}
                    for i, text in enumerate(options)
                ],
                "writer": {"seat": "codex@sol", "family": "openai"},
                "reviewer": {"seat": "claude@sonnet", "family": "anthropic", "lane": "language"},
            }
        ],
    }
    receipts.write_requirement_receipts(receipts.requirement_receipt_path(state, 1), doc)


def _fixture(*, text: str = "слово " * 11, two_senses: bool = False):
    w1 = make_word_record(1, "слово", gloss_en="word", sense_gloss="term")
    w1["forms"][0]["stressed"] = "сло\u0301во"
    records = [w1]
    if two_senses:
        w2 = make_word_record(2, "слово", gloss_en="other sense", sense_gloss="unchecked")
        w2["forms"][0]["stressed"] = "сло\u0301во"
        records.append(w2)
    words = make_words_store(words=records)
    pack = make_pack()
    step = {
        "id": "s1",
        "kind": "teach",
        "teach": "Teach",
        "introduces": {"letters": [], "grammar": [], "vocabulary": ["W-1"]},
        "uses": {"grammar": [], "vocabulary": []},
        "evidence": ["W-1"],
        "practice": [],
    }
    lesson = make_plan_lesson(1, [step], core_words=[w1], incidental_words=records[1:])
    plan = make_plan(lessons=[lesson])
    draft = make_draft(steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": text, "explains": ["W-1"]}]}])
    for validate, obj in (
        (validate_fixture_pack, pack),
        (validate_fixture_words, words),
        (validate_fixture_plan, plan),
        (validate_fixture_draft, draft),
    ):
        validate(obj)
    return draft, plan, pack, words


@pytest.mark.parametrize("surface", ["И", "А", "О", "У", "И, и", "Ии", "[и]"])
def test_literacy_inline_letters_bypass_word_lookup(surface):
    from scripts.curriculum.resolver.inputs import ExpandedDocument
    from scripts.curriculum.resolver.stream import resolve

    draft, plan, pack, words = _fixture(text="Meet {{uk:" + surface + "}} and {{uk:слово}}.")
    lesson = plan["lessons"][0]
    lesson["inventory"]["phonetics"] = {"letters": ["А", "О", "У", "И"], "sounds": []}
    # Word records for а/о/у must never win over the phonetics classification.
    letters_as_words = [
        make_word_record(i, ch, pos="intj", gloss_en="synthetic") for i, ch in enumerate(["а", "о", "у"], 2)
    ]
    allowlist = Allowlist.from_records(words["words"] + letters_as_words, letters={"А", "О", "У", "И"})
    expanded, provenance = assemble.assemble_expanded_document(draft, plan, pack, words, "a1", "sample-slug", 1)
    stream = resolve(ExpandedDocument.from_data(expanded), allowlist, _FixtureSources())
    letter_rows = [t for t in stream.tokens if t["role"] == "phonetics"]
    assert letter_rows
    assert all(t["class"] == "letter_or_syllable" and t["candidates"] == [] for t in letter_rows)
    assert all(t["selected"] is None for t in letter_rows)
    assert any(s["role"] == "phonetics" for s in provenance["spans"])
    assert any(t["token"] == "слово" and t["class"] == "resolved" for t in stream.tokens)
    assert runner.check_7_deterministic(stream, lesson)["status"] == "passed"


def test_literacy_unlisted_letter_has_typed_engine_failure():
    from scripts.curriculum.resolver.inputs import ExpandedDocument
    from scripts.curriculum.resolver.stream import resolve

    draft, plan, pack, words = _fixture(text="Meet {{uk:Н}} and {{uk:слово}}.")
    lesson = plan["lessons"][0]
    lesson["inventory"]["phonetics"] = {"letters": ["И"], "sounds": []}
    expanded, _ = assemble.assemble_expanded_document(draft, plan, pack, words, "a1", "sample-slug", 1)
    stream = resolve(
        ExpandedDocument.from_data(expanded), Allowlist.from_records(words["words"], letters={"И"}), _FixtureSources()
    )
    row = runner.check_7_deterministic(stream, lesson)
    assert (row["status"], row["code"], row["layer"], row["token"]) == ("failed", "letter_outside_state", "engine", "Н")


def test_taught_glyph_in_lesson_without_new_letters_is_a_letter_not_a_word():
    """Defect class: a standalone taught glyph in a lesson with no new letters is classified as a word.

    A glyph taught in an earlier lesson stays a letter, a word the lesson may use keeps its
    word reading, and a glyph never taught is still refused.
    """
    from scripts.curriculum.resolver.inputs import ExpandedDocument
    from scripts.curriculum.resolver.stream import resolve

    def check_7(glyph: str) -> tuple[list[dict], dict]:
        draft, plan, pack, words = _fixture(text="Meet {{uk:" + glyph + "}} and {{uk:слово}}.")
        lesson = plan["lessons"][0]
        assert not (lesson["inventory"].get("phonetics") or {}).get("letters")
        taught = set(words["words"][0]["lemma"]) | {"ь"}
        # A synthetic one-letter word record, as in the literacy test above.
        glyph_word = make_word_record(2, "о", pos="intj", gloss_en="synthetic")
        allowlist = Allowlist.from_records(words["words"] + [glyph_word], letters=taught)
        expanded, _ = assemble.assemble_expanded_document(
            draft, plan, pack, words, "a1", "sample-slug", 1, known_letters=allowlist.letters, allowlist=allowlist
        )
        stream = resolve(ExpandedDocument.from_data(expanded), allowlist, _FixtureSources())
        return [t for t in stream.tokens if t["token"] == glyph], runner.check_7_deterministic(stream, lesson)

    rows, check = check_7("ь")
    assert [t["role"] for t in rows] == ["phonetics"] and check["status"] == "passed"
    rows, check = check_7("о")
    assert [(t["role"], t["candidates"]) for t in rows] == [("quoted_term", ["W-2"])] and check["status"] == "passed"
    rows, check = check_7("Н")
    assert [t["role"] for t in rows] == ["quoted_term"]
    assert (check["status"], check["code"], check["token"]) == ("failed", "lemma_outside_state", "Н")


def test_internal_term_triggers_writer_regeneration_feedback(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture(text="Learn it by ear as one chunk. " + "слово " * 11)
    report, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    row = next(r for r in report["checks"] if r["status"] == "failed")
    assert (row["check"], row["layer"], row["token"]) == (5, "writer", "chunk")
    assert row["reason"] == "internal_learner_term: build/process term: chunk"
    ledger = load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)
    assert ledger["terminal_layer"] is None
    assert ledger["attempts"][0]["reason"] == row["reason"]


def test_runner_missing_vesum_orthography_fails_closed(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    # VESUM слово/слова: source location 5682038-5682052.
    words["words"][0]["forms"].append(
        {
            **words["words"][0]["forms"][0],
            "form": "слова",
            "stressed": "слова\u0301",
            "tags": "noun:inanim:n:v_rod",
        }
    )
    words["words"].extend(
        [
            make_word_record(2, "а", pos="conj", gloss_en="and"),
            make_word_record(3, "я", pos="pron", gloss_en="I"),
        ]
    )
    plan["lessons"][0]["steps"][0]["practice"] = ["a1"]
    plan["lessons"][0]["activities"] = [{"id": "a1", "type": "fill-in", "placement": "inline", "focus": "Spelling"}]
    draft["steps"][0]["blocks"].append({"kind": "activity", "ref": "a1"})
    draft["activities"] = [
        {
            "id": "a1",
            "instruction": "Choose",
            "items": [
                {
                    "sentence": "слов___",
                    "options": ["а", "я"],
                    "answer": "а",
                    "mode": "orthography",
                    "target_record": "W-1",
                    "kind": "orthography",
                    "option_why": ["This spelling fits.", "This spelling does not fit."],
                    "explanation": "Choose the spelling.",
                }
            ],
        }
    ]
    monkeypatch.setenv("VESUM_DB_PATH", str(tmp_path / "missing-vesum.db"))
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["code"], bad["layer"]) == (7, "a1_choice_source_unavailable", "pack")


def test_true_false_before_text_and_schema_valid_fixture():
    draft, plan, _pack, _words = _fixture()
    plan["lessons"][0]["activities"] = [{"id": "a1", "type": "true-false", "placement": "inline", "focus": "Read"}]
    plan["lessons"][0]["steps"][0]["practice"] = ["a1"]
    draft["steps"][0]["blocks"].insert(0, {"kind": "activity", "ref": "a1"})
    draft["activities"] = [
        {"id": "a1", "instruction": "Choose", "items": [{"statement": "слово", "is_true": True, "explanation": "Read"}]}
    ]
    row = runner.check_3_structure(draft, plan["lessons"][0])
    assert row["reason"] == "true_false_before_text" and row["layer"] == "writer"


def test_structure_uses_plan_consolidation_list():
    draft, plan, _pack, _words = _fixture()
    plan["lessons"][0]["consolidation"] = ["a1"]
    plan["lessons"][0]["activities"] = [{"id": "a1", "type": "true-false", "placement": "workbook", "focus": "Read"}]
    draft["activities"] = [
        {"id": "a1", "instruction": "Read", "items": [{"statement": "слово", "correct": True, "explanation": "Read"}]}
    ]
    draft["consolidation"]["activities"] = ["a1"]
    assert runner.check_3_structure(draft, plan["lessons"][0])["status"] == "passed"


def test_form_choice_store_options_valid_invented_duplicate_and_tags():
    draft, plan, pack, words = _fixture()
    record = words["words"][0]
    record["forms"].append(
        {**record["forms"][0], "form": "слова", "stressed": "слова\u0301", "tags": "noun:inanim:n:v_rod"}
    )
    plan["lessons"][0]["activities"] = [{"id": "a1", "type": "fill-in", "placement": "inline", "focus": "Forms"}]
    item = {
        "sentence": "____",
        "answer": "слово",
        "options": ["слово", "слова"],
        "explanation": "Choose",
        "mode": "form-choice",
        "record": "W-1",
        "answer_tags": record["forms"][0]["tags"],
        "kind": "form",
        "tests_feature": "Case",
        "requires": {"Case": "Nom", "Number": "Sing"},
        "option_why": ["This is the nominative form.", "This is the genitive form."],
    }
    draft["activities"] = [{"id": "a1", "instruction": "Choose", "items": [item]}]
    row, found = runner.check_4_activities(draft, plan["lessons"][0], words, pack)
    assert row["status"] == "passed" and [f["stressed"] for f in found[("a1", 0)]] == ["сло\u0301во", "слова\u0301"]
    for changed in (
        {"options": ["слово", "invented"]},
        {"options": ["слово", "слово"]},
        {"answer_tags": "noun:missing"},
    ):
        bad = copy.deepcopy(draft)
        bad["activities"][0]["items"][0].update(changed)
        row, _ = runner.check_4_activities(bad, plan["lessons"][0], words, pack)
        assert (row["check"], row["reason"], row["layer"]) == (4, "form_choice_options_invalid", "writer")


def test_counting_contract_urok_only_with_quoted_term_and_english():
    units = [
        {"tab": "urok", "role": "quoted_term", "text": "слово"},
        {"tab": "urok", "role": "vesum_exempt", "text": "English line"},
        {"tab": "urok", "role": "narration", "text": "слово"},
        {"tab": "slovnyk", "role": "record_print", "text": "слово слово"},
    ]
    row = runner.check_6_count({"units": units})
    assert row["status"] == "passed"
    assert row["details"]["urok_tokens"] == 4
    assert row["details"]["ukrainian_tokens"] == 2
    assert row["details"]["ukrainian_share"] == 0.5
    assert "word_target" not in row["details"]
    assert row["details"]["not_checked"] == ["lesson_structural_minimums_not_calibrated"]


def test_regeneration_repeated_check_uses_second_layer_and_invalidates_only_lesson(tmp_path):
    path = tmp_path / "lesson-1.regeneration.yaml"
    inputs = {key: "a" * 64 for key in ("plan_sha256", "pack_lock", "words_lock", "card_sha256", "prompt_sha256")}
    first = {"check": 4, "code": "4", "reason": "bad", "layer": "writer"}
    one = record_failure(path, "sample-slug", 1, first, inputs, at="2026-01-01T00:00:00Z")
    assert one["regenerations"] == 0 and one["terminal_layer"] is None
    two = record_failure(path, "sample-slug", 1, first, inputs, at="2026-01-02T00:00:00Z")
    assert two["regenerations"] == 1 and two["terminal_layer"] == "plan"
    assert load_ledger(path, "sample-slug", 1) == two
    for n in (1, 2):
        for suffix in ("questions.yaml", "resolutions.yaml"):
            target = tmp_path / f"lesson-{n}.{suffix}"
            lock.write(target, b"data")
    invalidate_lesson_resolution(tmp_path, 1)
    assert not (tmp_path / "lesson-1.resolutions.yaml").exists()
    assert (tmp_path / "lesson-2.resolutions.yaml").exists()


def test_two_regenerations_route_third_failure_to_driver(tmp_path):
    path = tmp_path / "lesson-1.regeneration.yaml"
    inputs = {key: "a" * 64 for key in ("plan_sha256", "pack_lock", "words_lock", "card_sha256", "prompt_sha256")}
    for number in (1, 2, 3):
        result = record_failure(
            path,
            "sample-slug",
            1,
            {"check": number, "code": str(number), "reason": "failure", "layer": "writer"},
            inputs,
            at=f"2026-01-0{number}T00:00:00Z",
        )
    assert result["regenerations"] == 2
    assert result["terminal_layer"] == "driver"


def test_clean_environment_build_cli_fails_closed_before_dispatch(tmp_path):
    # Supply an ordinary plan so this still tests the later driver admission.
    plans = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    plans.mkdir(parents=True)
    (plans / "sample-slug.yaml").write_text(yaml.safe_dump(_fixture()[1]))
    env = {"PATH": os.environ.get("PATH", ""), "LEARN_UKRAINIAN_REPO_ROOT": str(tmp_path)}
    completed = subprocess.run(
        [sys.executable, "-m", "scripts.build.fresh", "build", "a1", "sample-slug", "--lesson", "1"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 1
    assert '"layer": "driver"' in completed.stderr


@pytest.mark.parametrize(
    "nonce", ["n1", '{"text":"alpha\u2028beta"}'], ids=["plain", "json_event_unicode_line_separator_stays_one_event"]
)
def test_production_question_callable_awaits_task_and_reads_answers(tmp_path, monkeypatch, nonce):
    answer_file = tmp_path / "answers.yaml"
    answer_file.write_text("```yaml\nanswers:\n- id: Q-001\n  record: W-1\n```\n", encoding="utf-8")
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        if len(calls) == 1:
            task_id = cmd[cmd.index("--task-id") + 1]
            output = f"{task_id}\n{nonce}\n"
        else:
            output = json.dumps(
                {
                    "schema_version": 2,
                    "task_id": cmd[3],
                    "run_nonce": nonce,
                    "status": "done",
                    "agent": "agy",
                    "model": "fixture",
                    "result_file": str(answer_file),
                    "result_sha256": runner.hashlib.sha256(answer_file.read_bytes()).hexdigest(),
                    "prompt_sha256": runner.hashlib.sha256(
                        Path(calls[0][0][calls[0][0].index("--prompt-file") + 1]).read_bytes()
                    ).hexdigest(),
                }
            )
        return subprocess.CompletedProcess(cmd, 0, stdout=output, stderr="")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    batch = {"lesson": {"level": "a1", "slug": "sample-slug", "n": 1}, "questions": []}
    answers = runner.dispatch_questions(batch, "agy:fixture", repo_root=tmp_path)
    assert answers == {"answers": [{"id": "Q-001", "record": "W-1"}]}
    assert len(calls) == 2
    assert calls[0][0][0] == calls[1][0][0] == sys.executable
    assert "--model" in calls[0][0] and "fixture" in calls[0][0]
    assert "wait" in calls[1][0]
    assert calls[0][0][1].endswith("scripts/dispatch.py")
    assert calls[1][0][calls[1][0].index("--run-nonce") + 1] == nonce
    assert all(call[1]["timeout"] for call in calls)


class _FixtureSources:
    def __init__(self, *, evidence_sources=None):
        self.evidence_sources = evidence_sources

    def resolve_evidence_ids(self, evidence_ids):
        from scripts.curriculum.evidence.sources import Sources

        if self.evidence_sources is not None:
            return self.evidence_sources.resolve_evidence_ids(evidence_ids)
        with Sources() as sources:
            return sources.resolve_evidence_ids(evidence_ids)

    def bind_evidence_forms(self, resolved, citations):
        from scripts.curriculum.evidence.sources import Sources

        if self.evidence_sources is not None:
            return self.evidence_sources.bind_evidence_forms(resolved, citations)
        with Sources() as sources:
            return sources.bind_evidence_forms(resolved, citations)

    def _vesum_identity(self):
        return "f" * 64, {}

    def verify_words(self, words):
        return type("Result", (), {"raw": {word: [] for word in words}})()


def _complete_a1_choice_fixture(draft, plan, pack, words):
    """Give older integration fixtures the A1 metadata required by fresh drafts."""
    lesson = plan["lessons"][0]
    types = {activity["id"]: activity["type"] for activity in lesson.get("activities") or []}
    needs_host = False
    for activity in draft.get("activities") or []:
        typ = types.get(activity["id"])
        if typ == "match-up":
            activity.setdefault("left_role", "question")
            activity.setdefault("right_role", "answer")
            for pair in activity.get("pairs") or []:
                pair.setdefault("why", "These sides correspond.")
        for item in activity.get("items") or []:
            options = [True, False] if typ == "true-false" else item.get("words" if typ == "odd-one-out" else "options")
            option_texts = [option.get("text") if isinstance(option, dict) else option for option in options or []]
            if typ == "fill-in" and item.get("mode") == "form-choice":
                item.setdefault("kind", "form")
                item.setdefault("tests_feature", "Case")
                item.setdefault("requires", {"Case": "Nom", "Number": "Sing"})
            elif typ == "fill-in" and item.get("mode") == "orthography":
                item.setdefault("kind", "orthography")
                item.setdefault("target_record", "W-1")
            elif (
                len(option_texts) == 2
                and set(option_texts) == {"слово", "слова"}
                and words["words"][0]["lemma"] == "слово"
            ):
                record = words["words"][0]
                if not any(form["form"] == "слова" for form in record["forms"]):
                    record["forms"].append(
                        {
                            **record["forms"][0],
                            "form": "слова",
                            "stressed": "слова\u0301",
                            "tags": "noun:inanim:n:v_rod",
                        }
                    )
                key_text = item.get("answer") or item.get("correction") or item.get("letter")
                if key_text is None and type(item.get("correct")) is int:
                    key_text = option_texts[item["correct"]]
                if key_text is None:
                    key_text = next(
                        (
                            option["text"]
                            for option in options
                            if isinstance(option, dict) and option.get("correct") is True
                        ),
                        None,
                    )
                item.setdefault("kind", "form")
                item.setdefault("tests_feature", "Case")
                item.setdefault("requires", {"Case": "Gen" if key_text == "слова" else "Nom", "Number": "Sing"})
                item.setdefault("option_records", ["W-1", "W-1"])
            elif item.get("kind") == "letter":
                pass  # a letter choice binds to the resolver's letters, not to a comprehension host
            elif typ in {
                "quiz",
                "multiple-choice",
                "odd-one-out",
                "error-correction",
                "translate",
                "image-to-letter",
                "true-false",
            } and (typ != "error-correction" or item.get("options")):
                item.setdefault("kind", "comprehension")
                item.setdefault("host", {"kind": "quote", "ref": "T-1"})
                needs_host = True
            if isinstance(options, list) and options:
                item.setdefault("option_why", ["This choice is checked against the prompt."] * len(options))
    if needs_host:
        if not any(text.get("id") == "T-1" for text in pack.get("texts") or []):
            pack.setdefault("texts", []).append(make_text_record(1, "слово"))
        for step in draft.get("steps") or []:
            if any(block.get("kind") == "activity" for block in step.get("blocks") or []):
                blocks = step["blocks"]
                first_activity = next(i for i, block in enumerate(blocks) if block.get("kind") == "activity")
                if first_activity == 0:
                    continue
                if not any(block.get("kind") == "quote" and block.get("ref") == "T-1" for block in blocks):
                    blocks.insert(first_activity, {"kind": "quote", "ref": "T-1"})
                planned_step = next(candidate for candidate in lesson["steps"] if candidate["id"] == step["id"])
                if "T-1" not in planned_step.get("evidence", []):
                    planned_step.setdefault("evidence", []).append("T-1")


def _run_contract(
    tmp_path,
    monkeypatch,
    draft,
    plan,
    pack,
    words,
    *,
    seat="agy:fixture",
    expected_inputs=None,
    inventory_gate=None,
    render_check=None,
    manifest_writer=None,
    level=None,
    observed_writer=None,
    gloss_ids=frozenset(),
    letters=frozenset(),
    question_dispatch=None,
    n=1,
    publish_manifest=True,
):
    lvl = level or plan.get("level") or "a1"
    if lvl == "a1":
        _complete_a1_choice_fixture(draft, plan, pack, words)
    allowlist = Allowlist.from_records(words["words"], gloss_ids=gloss_ids, letters=letters, words_lock="f" * 64)
    monkeypatch.setattr(
        assemble, "planned_state", lambda *a, **kw: type("State", (), {"cumulative_core_count": 10, "waiver": None})()
    )
    monkeypatch.setattr(assemble.lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        assemble.lesson_lock,
        "compute_lesson_lock",
        lambda *a, **kw: {"lessons": [{"n": lesson["n"], "entry_sha256": "0" * 64} for lesson in plan["lessons"]]},
    )
    monkeypatch.setattr(assemble, "compute_lesson_immersion_band", lambda **kw: type("Band", (), {"band_key": lvl})())
    questions_seen = []

    def answer(batch, seat):
        questions_seen.extend(q["id"] for q in batch["questions"])
        return {
            "answers": [
                {"id": q["id"], "record": "W-2" if q["unit"]["block"] == "inc_W-2" else q["candidates"][0]["record"]}
                for q in batch["questions"]
            ]
        }

    seed_publication_registry(tmp_path)
    state = tmp_path / "state"
    state.mkdir(exist_ok=True)
    (state / f"lesson-{n}.writer.yaml").write_text("model: gpt-6.1-sol\n", encoding="utf-8")
    (state / f"lesson-{n}.draft.yaml").write_bytes(lock.yaml_bytes(draft))
    monkeypatch.setattr(runner, "write_manifest", manifest_writer or (lambda *a, **kw: ({"recap": False}, "a" * 64)))
    report = runner.run_lesson(
        lvl,
        "sample-slug",
        n,
        draft=draft,
        plan=plan,
        pack=pack,
        words=words,
        state_dir=state,
        repo_root=tmp_path,
        plans_dir=tmp_path,
        evidence_dir=tmp_path,
        question_seat=seat,
        question_dispatch=question_dispatch or answer,
        sources=_FixtureSources(),
        allowlist=allowlist,
        site_dir=tmp_path / "site",
        inventory_gate=inventory_gate or (lambda *a, **kw: GateReport(lvl, "sample-slug", 1, ())),
        observed_writer=observed_writer or (lambda *a, **kw: None),
        expected_inputs=expected_inputs,
        render_check=render_check
        or (
            lambda *a, **kw: assemble.CheckResult(
                check=11, passed=True, artifacts={"verify_shippable": {"shippable": True}}
            )
        ),
        publish_manifest=publish_manifest,
    )
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return report, state, questions_seen


def test_a_lesson_rebuilt_after_revise_gets_a_first_review_manifest(tmp_path, monkeypatch):
    """Defect class: a lesson rebuilt after REVISE gets a first-review manifest (#13465).

    The verdict of record is REVISE, so the rebuild must write its manifest with ``previous_attempt``
    naming that attempt: its review file and its ledger in the receipt store. Without it the renderer
    picks the first-review template and the reviewer never sees the earlier findings or the diff.
    """
    import hashlib

    from scripts.review.receipts import ledger as receipts_ledger
    from tests.build.test_fresh_e3b2 import _valid_review

    monkeypatch.setenv("LU_STATE_ROOT", str(tmp_path))  # the receipt store is <state root>/batch_state/...
    state = tmp_path / "state"
    state.mkdir()
    reviewed = "b" * 64
    verdict = {"verdict": "REVISE", "attempt_id": "attempt-1", "manifest_sha256": reviewed}
    (state / "lesson-1.verdict.yaml").write_bytes(lock.yaml_bytes(verdict))
    review = state / "lesson-1.review.attempt-1.yaml"
    review.write_bytes(lock.yaml_bytes(_valid_review("rev-1", "attempt-1", reviewed)))
    ledger = tmp_path / "batch_state" / "review-receipts" / "rev-1" / "attempt-1.jsonl"
    receipts_ledger.create_empty_ledger(ledger)
    written = []

    def capture(*args, **kwargs):
        written.append(kwargs)
        return {"recap": False}, "a" * 64

    draft, plan, pack, words = _fixture(two_senses=True)
    report, _state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, manifest_writer=capture)
    assert report["passed"] is True, report
    (kwargs,) = written
    assert kwargs.get("previous_attempt") == {
        "attempt_id": "attempt-1",
        "review": {
            "path": review.relative_to(tmp_path).as_posix(),
            "sha256": hashlib.sha256(review.read_bytes()).hexdigest(),
        },
        "ledger": {
            "path": "batch_state/review-receipts/rev-1/attempt-1.jsonl",
            "sha256": hashlib.sha256(ledger.read_bytes()).hexdigest(),
        },
    }


def test_contract_fixture_same_stress_sense_through_checks_1_to_9(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture(two_senses=True)
    report, state, seen = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"] is True, report
    assert [r["status"] for r in report["checks"][:9]] == ["passed"] * 9
    assert seen
    assert lock.check(state / "lesson-1.gates.yaml")
    assert lock.check(state / "lesson-1.resolutions.yaml")
    mdx = (tmp_path / "site" / "1.mdx").read_text(encoding="utf-8")
    assert "сло\u0301во" in mdx
    assert "other sense" in mdx


def _letter_choice_fixture(inventory_letters, option_letters):
    """One A1 lesson whose letter choice offers `option_letters`; the plan inventory lists `inventory_letters`."""
    word = make_word_record(1, "мама", gloss_en="mother")
    declaration = {"kind": "letter", "options_from": "letters", "target_record": "W-1", "option_records": option_letters}
    step = {"id": "s1", "kind": "teach", "teach": "Teach", "evidence": ["W-1"], "practice": ["a1"]}
    lesson = make_plan_lesson(
        1, [step], core_words=[word],
        activities=[{"id": "a1", "type": "quiz", "placement": "inline", "focus": "letters", "item_kinds": [declaration]}],
    )
    lesson["inventory"]["phonetics"] = {"letters": inventory_letters, "sounds": []}
    plan = make_plan(lessons=[lesson])
    draft = make_draft(
        steps=[{"id": "s1", "blocks": [{"kind": "prose", "text": "мама " * 11, "explains": ["W-1"]}, {"kind": "activity", "ref": "a1"}]}],
        activities=[{"id": "a1", "instruction": "Choose the first letter.", "items": [{
            "kind": "letter", "options_from": "letters", "question": "Which letter starts the word?",
            "option_why": ["This letter is offered.", "This letter starts the word."],
            "explanation": "Read the first letter.",
        }]}],
    )
    return draft, plan, make_pack(), make_words_store(words=[word])


def test_runner_binds_letter_choices_to_the_resolver_letters_at_expansion_and_rendering(tmp_path, monkeypatch):
    """Defect class: an untaught letter offered as a choice, or a taught letter refused, because run_lesson
    stops passing the resolver allowlist's cumulative taught letters to Check 5 expansion or Check 9 rendering."""
    draft, plan, pack, words = _letter_choice_fixture(["А"], ["А", "М"])
    # М was taught in an earlier lesson: only the resolver's letters, not this lesson's inventory, name it.
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, letters={"А", "М"})
    assert report["passed"] is True, report
    assert [r["status"] for r in report["checks"][:9]] == ["passed"] * 9
    quiz = next(line for line in (tmp_path / "site" / "1.mdx").read_text().splitlines() if line.startswith("<Quiz "))
    assert assemble.component_props_from_jsx(quiz)["questions"][0]["options"] == [
        {"text": "А", "correct": False}, {"text": "М", "correct": True},
    ]

    # О is in this lesson's inventory but the resolver has not certified it as taught: it must not be offered.
    draft, plan, pack, words = _letter_choice_fixture(["А", "О"], ["А", "О"])
    refused, _, _ = _run_contract(tmp_path / "untaught", monkeypatch, draft, plan, pack, words, letters={"А", "М"})
    assert refused["passed"] is False, refused
    assert refused["passed_through"] == 5
    assert refused["checks"][4]["code"] == "choice_letter_not_planned"


def test_runner_canary_does_not_write_into_canonical_lesson_state(tmp_path, monkeypatch):
    from scripts.build import linear_pipeline, verify_shippable

    canonical = tmp_path / "curriculum/l2-uk-en/evidence/a1/_state/sample-slug"
    canonical.mkdir(parents=True)
    ledger = canonical / "lesson-2.regeneration.yaml"
    ledger.write_bytes(b"existing canonical ledger\n")

    draft, plan, pack, words = _fixture(two_senses=True)
    second = copy.deepcopy(plan["lessons"][0])
    second.update(n=2, slug="second-lesson", title="Second lesson")
    plan["lessons"].append(second)
    draft["lesson"]["n"] = 2
    (tmp_path / "sample-slug.yaml").write_bytes(lock.yaml_bytes(plan))

    def publish(*args, **kwargs):
        ledger.write_bytes(b"overwritten by publication\n")
        raise AssertionError("canary invoked the publication check")

    def full_astro_build(log):
        raise AssertionError("canary invoked the canonical site build")

    compiled = []

    def compile_page(text):
        compiled.append(text)
        return {"passed": True}

    monkeypatch.setattr(verify_shippable, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(verify_shippable, "_astro_build", full_astro_build)
    monkeypatch.setattr(linear_pipeline, "run_mdx_render_gate", compile_page)
    report, state, _ = _run_contract(
        tmp_path, monkeypatch, draft, plan, pack, words, n=2,
        publish_manifest=False, manifest_writer=publish, render_check=assemble.check_11_render,
    )
    assert report["passed"] and report["passed_through"] == 11
    render = report["checks"][-1]
    assert render["status"] == "passed"
    assert render["details"]["render_scope"] == "page_compilation_and_island_checks"
    actual = render["details"]["verify_shippable"]
    assert actual["steps"][0]["required_lesson_ids"] == [2]
    assert actual["render_fully_validated"] is False
    assert report["manifest_sha256"] is None
    assert lock.check(state / "lesson-2.gates.yaml")
    assert list((tmp_path / "site").glob("*.mdx")) == [tmp_path / "site" / "2.mdx"]
    assert compiled == [(tmp_path / "site" / "2.mdx").read_text(encoding="utf-8")]
    assert ledger.read_bytes() == b"existing canonical ledger\n"


def test_check_11_failure_is_engine_layer_and_ledger_check_11(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    report, state, _ = _run_contract(
        tmp_path,
        monkeypatch,
        draft,
        plan,
        pack,
        words,
        render_check=lambda *a, **kw: assemble.CheckResult(
            check=11,
            passed=False,
            reason="render failed",
            layer="render",
            artifacts={"verify_shippable": {"shippable": False}},
        ),
    )
    failed = next(row for row in report["checks"] if row["status"] == "failed")
    assert (failed["check"], failed["layer"], failed["reason"]) == (11, "engine", "render failed")
    assert failed["details"]["verify_shippable"]["shippable"] is False
    assert load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)["attempts"][0]["failed_check"] == 11
    assert not (state / "lesson-1.manifest.yaml").exists()


def test_check11_harness_failure_preserves_layer_without_regeneration(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    report, state, _ = _run_contract(
        tmp_path,
        monkeypatch,
        draft,
        plan,
        pack,
        words,
        render_check=lambda *a, **kw: assemble.CheckResult(
            check=11,
            passed=False,
            reason="interpreter unavailable",
            layer="harness",
            artifacts={"verify_shippable": {"shippable": False}},
        ),
    )
    failed = next(row for row in report["checks"] if row["status"] == "failed")
    assert (failed["check"], failed["layer"]) == (11, "harness")
    ledger = load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)
    assert ledger["attempts"] == [] and ledger["regenerations"] == 0
    assert (state / "lesson-1.writer-harness.yaml").is_file()


def test_check_12_failure_has_error_file_and_no_current_manifest(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()

    def mismatch(*a, **kw):
        raise ValueError("style card sidecar mismatch: docs/style-cards/a1.sha256")

    report, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, manifest_writer=mismatch)
    assert report["passed"] is False and report["passed_through"] == 12
    assert yaml.safe_load((state / "lesson-1.gates.yaml").read_text(encoding="utf-8"))["passed"] is True
    error = yaml.safe_load((state / "lesson-1.manifest-error.yaml").read_text(encoding="utf-8"))
    assert error["check"] == 12 and error["layer"] == "engine" and "a1.sha256" in error["path"]
    assert not (state / "lesson-1.manifest.yaml").exists()


@pytest.mark.parametrize("stage", [7, 12])
@pytest.mark.parametrize("external", [False, True])
def test_failure_state_withholds_absolute_paths(tmp_path, monkeypatch, stage, external):
    from scripts.review.digest.error import DigestError

    draft, plan, pack, words = _fixture()
    path = Path("/home/private-user/project/receipts.yaml") if external else tmp_path / "state/receipts.yaml"

    def fail(*a, **kw):
        raise DigestError("receipt_span_alignment_failed", f"receipts {path}: token mismatch")

    kwargs = {"manifest_writer": fail} if stage == 12 else {"inventory_gate": fail}
    report, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, **kwargs)
    assert report["passed"] is False and report["passed_through"] == stage
    files = [state / "lesson-1.regeneration.yaml", state / "lesson-1.gates.yaml"]
    if stage == 12:
        files.append(state / "lesson-1.manifest-error.yaml")
    serialized = "\n".join(p.read_text() for p in files) + str(report)
    assert str(tmp_path) not in serialized and "/home/" not in serialized
    assert "receipt_span_alignment_failed" in serialized
    assert ("<external-path>" if external else "./state/receipts.yaml") in serialized


def test_stress_surface_mismatch_is_an_engine_failure(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()

    def mismatch(*args):
        raise assemble.AssemblerError("stress_surface_mismatch", "different surface", "engine")

    monkeypatch.setattr(assemble, "apply_stress", mismatch)
    report, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed_through"] == 9 and not report["passed"]
    failed = next(row for row in report["checks"] if row["status"] == "failed")
    assert failed["layer"] == "engine" and "stress_surface_mismatch" in failed["reason"]
    assert load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)["terminal_layer"] == "engine"


def test_contract_fixture_marked_form_stops_at_check_7(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    words["words"][0]["forms"][0]["markers"] = ["arch"]
    words["words"][0]["forms"][0]["learner"] = False
    validate_fixture_words(words)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert bad["check"] == 7 and bad["layer"] == "writer" and bad["token"] == "слово"


def test_contract_fixture_hyphenated_compound_through_check_9(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture(text="слово-слово " * 11)
    rec = words["words"][0]
    rec["lemma"] = "слово-слово"
    rec["forms"][0]["form"] = "слово-слово"
    rec["forms"][0]["stressed"] = "сло\u0301во-сло\u0301во"
    plan["lessons"][0]["inventory"]["vocabulary"]["core"][0]["lemma"] = "слово-слово"
    validate_fixture_words(words)
    validate_fixture_plan(plan)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"] is True, report
    assert "сло\u0301во-сло\u0301во" in (tmp_path / "site" / "1.mdx").read_text(encoding="utf-8")


def test_contract_fixture_intentional_error_item_through_check_9(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    pack["errors"] = [
        {
            "id": "E-001",
            "source": {"table": "ua_gec_errors", "id": 1},
            "incorrect": "слове",
            "correct": "слово",
            "error_type": "form",
            "pattern": "fixture",
        }
    ]
    plan["lessons"][0]["steps"][0]["practice"] = ["a1"]
    plan["lessons"][0]["activities"] = [
        {"id": "a1", "type": "error-correction", "placement": "inline", "focus": "Correct", "error_refs": ["E-001"]}
    ]
    draft["steps"][0]["blocks"].append({"kind": "activity", "ref": "a1"})
    draft["activities"] = [
        {
            "id": "a1",
            "instruction": "Correct",
            "items": [
                {
                    "sentence": "слове",
                    "error": "слове",
                    "correction": "слово",
                    "explanation": "Correct",
                    "error_ref": "E-001",
                }
            ],
        }
    ]
    validate_fixture_pack(pack)
    validate_fixture_plan(plan)
    validate_fixture_draft(draft)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"] is True, report
    assert "слове" in (tmp_path / "site" / "1.mdx").read_text(encoding="utf-8")


def test_contract_fixture_regeneration_invalidates_receipts(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    draft["steps"][0]["id"] = "s2"
    validate_fixture_draft(draft)
    first, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    receipt = state / "lesson-1.resolutions.yaml"
    lock.write(receipt, b"old")
    plan["title"] = "Changed plan input"
    validate_fixture_plan(plan)
    second, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    ledger = load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)
    assert first["checks"][2]["status"] == second["checks"][2]["status"] == "failed"
    assert ledger["regenerations"] == 0 and ledger["terminal_layer"] is None
    assert not receipt.exists()
    lock.write(receipt, b"old")
    third, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    ledger = load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)
    assert third["checks"][2]["status"] == "failed"
    assert ledger["regenerations"] == 1 and ledger["terminal_layer"] == "plan"
    assert not receipt.exists()


def test_runner_true_false_before_text_reports_check_3(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    plan["lessons"][0]["steps"][0]["practice"] = ["a1"]
    plan["lessons"][0]["activities"] = [{"id": "a1", "type": "true-false", "placement": "inline", "focus": "Read"}]
    draft["steps"][0]["blocks"].insert(0, {"kind": "activity", "ref": "a1"})
    draft["activities"] = [
        {"id": "a1", "instruction": "Read", "items": [{"statement": "слово", "correct": True, "explanation": "Read"}]}
    ]
    validate_fixture_plan(plan)
    validate_fixture_draft(draft)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["reason"], bad["layer"]) == (3, "true_false_before_text", "writer")


def test_runner_check_1_echo_hash_failure(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    report, _, _ = _run_contract(
        tmp_path, monkeypatch, draft, plan, pack, words, expected_inputs={"plan_sha256": "f" * 64}
    )
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["layer"]) == (1, "writer")


def test_runner_check_2_declared_gap(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    draft["status"] = "evidence_gap"
    draft["gaps"] = [{"step": "s1", "need": "example", "detail": "Missing evidence"}]
    draft["steps"][0]["blocks"] = []
    validate_fixture_draft(draft)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["layer"]) == (2, "pack")


def test_runner_check_5_missing_record(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    draft["steps"][0]["blocks"].append({"kind": "example", "ref": "EX-1"})
    plan["lessons"][0]["steps"][0]["evidence"].append("EX-1")
    validate_fixture_draft(draft)
    validate_fixture_plan(plan)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["layer"]) == (5, "pack")


def test_reused_draft_checks_excerpt_caps_against_the_build_repo_root(tmp_path, monkeypatch):
    """#10106 r3-F2 defect class: a reused draft is checked against the import checkout's course tree.

    run_lesson must measure owned-excerpt course caps in the --repo-root tree it builds, not the tree the
    engine was imported from; here only the build root's site data puts the source over its course cap.
    """
    import hashlib

    from scripts.curriculum.evidence import publication

    file = "ulp-1-00-lesson-notes"
    draft, plan, pack, words = _fixture()
    record = {
        "id": "T-1",
        "source": {"kind": "textbook", "file": file, "chunk_id": f"{file}_l0001_w001"},
        "quote": "Synthetic gloss",
        "sha256": "0" * 64,
        "supports": "concept",
    }
    pack["texts"] = [record]
    plan["lessons"][0]["steps"][0]["needs"] = ["quote"]
    plan["lessons"][0]["steps"][0]["evidence"].append("T-1")
    draft["steps"][0]["blocks"].append({"kind": "quote", "ref": "T-1"})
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
    import_root, build_root = tmp_path / "import", tmp_path / "build"
    # The admission lives only in the build root's registry: this checkout's registry would refuse the quote.
    seed_publication_registry(build_root, registry)
    for root, rows in (
        (import_root, []),
        (build_root, [{"sentence": "s" * 1990, "provenance": {"locator": f"{file}_l0002_w001"}}]),
    ):
        data = root / "site/src/data"
        data.mkdir(parents=True)
        (data / "lexicon-daily-pool.json").write_text("[]", encoding="utf-8")
        (data / "lexicon-sentence-inventory.json").write_text(json.dumps({"rows": rows}), encoding="utf-8")
    monkeypatch.setattr(publication, "REPO_ROOT", import_root)
    report, _, _ = _run_contract(build_root, monkeypatch, draft, plan, pack, words)
    bad = next((row for row in report["checks"] if row["status"] == "failed"), None)
    assert bad is not None, "the build root's site data puts the source over its course cap"
    assert (bad["check"], bad["layer"]) == (5, "pack")
    assert bad["reason"].startswith("excerpt_course_budget:")


def test_runner_check_7_source_unavailable_has_gate_report(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()

    def unavailable(*args, **kwargs):
        raise OSError("fixture source missing")

    monkeypatch.setattr(runner, "resolve", unavailable)
    report, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["layer"]) == (7, "pack")
    assert lock.check(state / "lesson-1.gates.yaml")


def test_runner_check_8_requires_explicit_seat(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture(two_senses=True)
    report, state, seen = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, seat=None)
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["reason"], bad["layer"]) == (8, "question_seat_required", "driver")
    assert seen == []
    assert lock.check(state / "lesson-1.questions.yaml")


def test_inventory_failure_is_reported_as_check_7_after_answers(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture(two_senses=True)

    def gate(level, slug, n, stream, **kwargs):
        assert all(token["selected"] is not None for token in stream.open_tokens())
        assert any(token["unit"].get("step") == "s1" for token in stream.tokens)
        return GateReport(
            level,
            slug,
            n,
            (
                GateFailure(
                    "core_not_introduced", level, slug, n, "urok", "слово", "слово", "W-1", "fixture gate failure"
                ),
            ),
        )

    report, _, seen = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, inventory_gate=gate)
    assert seen
    bad = next(row for row in report["checks"] if row["status"] == "failed")
    assert (bad["check"], bad["code"], bad["layer"]) == (7, "core_not_introduced", "writer")
    assert report["checks"][7]["status"] == "passed"


def test_form_choice_prints_store_spelling_and_state_is_byte_stable(tmp_path, monkeypatch):
    draft, plan, pack, words = _fixture()
    form = {**words["words"][0]["forms"][0], "form": "слова", "stressed": "слова\u0301", "tags": "noun:inanim:n:v_rod"}
    words["words"][0]["forms"].append(form)
    plan["lessons"][0]["inventory"]["vocabulary"]["core"][0]["forms"].append(form["tags"])
    plan["lessons"][0]["steps"][0]["practice"] = ["a1"]
    plan["lessons"][0]["activities"] = [{"id": "a1", "type": "fill-in", "placement": "inline", "focus": "Forms"}]
    draft["steps"][0]["blocks"].append({"kind": "activity", "ref": "a1"})
    draft["activities"] = [
        {
            "id": "a1",
            "instruction": "Choose",
            "items": [
                {
                    "sentence": "____",
                    "answer": "слово",
                    "options": ["слово", "слова"],
                    "explanation": "Choose",
                    "mode": "form-choice",
                    "record": "W-1",
                    "answer_tags": words["words"][0]["forms"][0]["tags"],
                }
            ],
        }
    ]
    validate_fixture_words(words)
    validate_fixture_plan(plan)
    validate_fixture_draft(draft)
    first, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert first["checks"][6]["code"] == "requires_receipt_missing"
    ledger = load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)
    assert ledger["attempts"] == []
    assert ledger["regenerations"] == 0
    assert ledger["terminal_layer"] is None
    assert "awaiting_requires" in ledger
    questions = state / "lesson-1.requires-questions.yaml"
    assert lock.check(questions)
    assert len(yaml.safe_load(questions.read_text())["questions"]) == 1
    assert (state / "lesson-1.requires-confirm.prompt.md").is_file()
    _confirm_fixture_form(state, draft["activities"][0]["items"][0])
    first, state, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert first["passed"] is True, first
    assert "awaiting_requires" not in load_ledger(state / "lesson-1.regeneration.yaml", "sample-slug", 1)
    assert first["checks"][6]["details"]["requirement_receipts"] == [
        {"activity": "a1", "item": 0, "requirement": "confirmed"}
    ]
    mdx = (tmp_path / "site" / "1.mdx").read_text(encoding="utf-8")
    assert "сло\u0301во" in mdx and "слова\u0301" in mdx
    before = {
        name: (state / name).read_bytes()
        for name in (
            "lesson-1.expanded.yaml",
            "lesson-1.questions.yaml",
            "lesson-1.resolutions.yaml",
            "lesson-1.stressed.yaml",
            "lesson-1.gates.yaml",
        )
    }
    second, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert second == first
    assert {name: (state / name).read_bytes() for name in before} == before


@pytest.mark.usefixtures("no_free_disk_floor")
def test_runner_keeps_owned_source_snapshot_through_choice_gate(tmp_path, monkeypatch):
    from scripts.curriculum.evidence.sources import SourceResult, Sources

    draft, plan, pack, words = _fixture()
    # Exercise the owned-session path rather than the injected source double.
    monkeypatch.setattr(sys.modules[__name__], "_FixtureSources", lambda: None)
    monkeypatch.setattr(
        Sources, "verify_words", lambda self, words: SourceResult({word: [] for word in words}, "f" * 64)
    )
    resolve = runner.resolve
    choices = runner.check_7_a1_choices
    captured = []

    def scoped_resolve(expanded, allowlist, sources, **kwargs):
        sources._db()
        captured.append(sources)
        return resolve(expanded, allowlist, sources, **kwargs)

    def scoped_choices(*args, **kwargs):
        assert kwargs["sources"] is captured[0]
        assert captured[0]._conn is not None
        return choices(*args, **kwargs)

    monkeypatch.setattr(runner, "resolve", scoped_resolve)
    monkeypatch.setattr(runner, "check_7_a1_choices", scoped_choices)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"] is True, report
    assert len(captured) == 1 and captured[0]._conn is None


@pytest.mark.usefixtures("no_free_disk_floor")
def test_runner_releases_owned_snapshot_on_resolver_failure(tmp_path, monkeypatch):
    from scripts.curriculum.evidence.sources import Sources

    draft, plan, pack, words = _fixture()
    monkeypatch.setattr(sys.modules[__name__], "_FixtureSources", lambda: None)
    captured = []

    def unavailable(expanded, allowlist, sources, **kwargs):
        sources._db()
        captured.append(sources)
        raise OSError("fixture source failure")

    monkeypatch.setattr(runner, "resolve", unavailable)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"] is False and report["passed_through"] == 7
    assert len(captured) == 1 and isinstance(captured[0], Sources) and captured[0]._conn is None


@pytest.mark.usefixtures("no_free_disk_floor")
@pytest.mark.parametrize("dispatch_fails", [False, True])
def test_runner_releases_snapshot_before_dispatch_and_reopens_at_gate(tmp_path, monkeypatch, dispatch_fails):
    import sqlite3

    from scripts.curriculum.evidence.sources import SourceResult, Sources

    draft, plan, pack, words = _fixture(two_senses=True)
    monkeypatch.setattr(sys.modules[__name__], "_FixtureSources", lambda: None)
    monkeypatch.setattr(
        Sources, "verify_words", lambda self, words: SourceResult({word: [] for word in words}, "f" * 64)
    )
    captured = []
    original_resolve = runner.resolve
    original_choices = runner.check_7_a1_choices

    def resolve(expanded, allowlist, sources, **kwargs):
        old = sources._db()
        captured.append((sources, old))
        return original_resolve(expanded, allowlist, sources, **kwargs)

    def dispatch(batch, seat):
        sources, old = captured[0]
        assert sources._conn is None
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            old.execute("SELECT 1")
        if dispatch_fails:
            raise RuntimeError("fixture provider failure")
        with sqlite3.connect(sources.sources_db) as writer:
            writer.execute("INSERT INTO grinchenko (id, definition) VALUES (99, 'post-dispatch row')")
        return {"answers": [{"id": q["id"], "record": q["candidates"][0]["record"]} for q in batch["questions"]]}

    def choices(*args, **kwargs):
        sources, old = captured[0]
        assert kwargs["sources"] is sources and sources._conn is None
        assert sources._db() is not old
        assert (
            sources._db().execute("SELECT definition FROM grinchenko WHERE id=99").fetchone()[0] == "post-dispatch row"
        )
        return original_choices(*args, **kwargs)

    monkeypatch.setattr(runner, "resolve", resolve)
    monkeypatch.setattr(runner, "check_7_a1_choices", choices)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, question_dispatch=dispatch)
    assert report["passed"] is not dispatch_fails, report
    assert captured[0][0]._conn is None


@pytest.mark.parametrize("kind", ["prose", "table"])
def test_standard_citation_is_required_and_plan_bound(kind):
    draft, plan, _, _ = _fixture()
    lesson = plan["lessons"][0]
    lesson["steps"][0]["evidence"].append("S-001")
    block = draft["steps"][0]["blocks"][0]
    block["explains"].append("S-001")
    if kind == "table":
        block.update(kind="table", rows=[[block.pop("text")]])
    assert runner.check_3_structure(draft, lesson)["status"] == "passed"
    block["explains"].remove("S-001")
    assert runner.check_3_structure(draft, lesson)["status"] == "failed"
    block["explains"].append("S-999")
    assert runner.check_3_structure(draft, lesson)["status"] == "failed"


def test_check_11_two_lesson_build_scopes_each_number_and_keeps_module_gate_strict(tmp_path, monkeypatch):
    from scripts.build import linear_pipeline, verify_shippable

    draft, plan, pack, words = _fixture()
    # A gap ensures the runner forwards the actual n, rather than a position.
    second = copy.deepcopy(plan["lessons"][0])
    second.update(n=3, slug="second-lesson", title="Second lesson")
    plan["lessons"].append(second)
    (tmp_path / "sample-slug.yaml").write_bytes(lock.yaml_bytes(plan))
    monkeypatch.setattr(verify_shippable, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(verify_shippable, "_astro_build", lambda p: True)
    monkeypatch.setattr(linear_pipeline, "run_mdx_render_gate", lambda t: {"passed": True})
    scopes = []

    def check(*args, **kwargs):
        scopes.append(kwargs["through_lesson"])
        return assemble.check_11_render(*args, **kwargs)

    first, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, render_check=check)
    assert first["passed"] is True, first
    assert next(row for row in first["checks"] if row["check"] == 11)["status"] == "passed"
    assert (tmp_path / "site/1.mdx").is_file()
    assert not (tmp_path / "site/3.mdx").exists()
    full = assemble.check_11_render(
        "a1", "sample-slug", module_dir=tmp_path / "site", plan_path=tmp_path / "sample-slug.yaml"
    )
    assert full.passed is False
    assert full.artifacts["verify_shippable"]["steps"][0]["missing_lesson_ids"] == [3]
    draft = copy.deepcopy(draft)
    draft["lesson"]["n"] = 3
    second_report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words, n=3, render_check=check)
    assert second_report["passed"] is True, second_report
    assert scopes == [1, 3]
    assert (
        assemble.check_11_render(
            "a1", "sample-slug", module_dir=tmp_path / "site", plan_path=tmp_path / "sample-slug.yaml"
        ).passed
        is True
    )


def test_ear_taught_word_credited_via_cited_clip_while_decodable_word_requires_print(tmp_path, monkeypatch):
    """Defect class (2): a word taught by ear through a cited clip not credited as taught."""
    from types import SimpleNamespace

    from tests.build.test_fresh_assemble import make_video_record

    # Mirrors P2 L1/L2/L3: only А, І, Я, М are taught; привіт (W-74), день (W-76), Бувай! (W-294)
    # contain untaught letters and are taught by ear, while мама (W-1) is decodable and requires print.
    w_mama = make_word_record(1, "мама", pos="noun", gloss_en="mom")
    w_pryvit = make_word_record(74, "привіт", pos="noun", gloss_en="hello")
    w_den = make_word_record(76, "день", pos="noun", gloss_en="day")
    w_buvai = {
        "id": "W-294",
        "kind": "formula",
        "text": "Бувай!",
        "gloss_en": "bye",
        "parts": [{"form": "Бувай", "word": "W-265"}],
    }
    w_buvai_part = make_word_record(265, "Бувай", pos="verb", gloss_en="be")
    words = {"words": [w_mama, w_pryvit, w_den, w_buvai, w_buvai_part]}
    pack = {
        "texts": [],
        "examples": [],
        "errors": [],
        "videos": [
            {
                **make_video_record(105, "/audio/a1/p2/pryvit.mp3", "ULP"),
                "models": {"letters": [], "words": ["W-74"], "segment": "0–0.7"},
            },
            {
                **make_video_record(106, "/audio/a1/p2/den.mp3", "ULP"),
                "models": {"letters": [], "words": ["W-76"], "segment": "0–0.9"},
            },
            {
                **make_video_record(112, "/audio/a1/p2/buvai.mp3", "ULP"),
                "models": {"letters": [], "words": ["W-294"], "segment": "0–0.9"},
            },
            {
                **make_video_record(120, "/audio/a1/p2/mama.mp3", "ULP"),
                "models": {"letters": [], "words": ["W-1"], "segment": "0–0.5"},
            },
        ],
    }
    draft, plan, _, _ = _fixture(text="Meet {{uk:мама}}.")
    draft.pop("dialogue", None)
    lesson = plan["lessons"][0]
    lesson.pop("dialogue", None)
    lesson["inventory"]["phonetics"] = {"letters": ["А", "І", "Я", "М"], "sounds": []}
    lesson["inventory"]["vocabulary"] = {
        "core": [
            {"lemma": "мама", "evidence": "W-1", "forms": ["noun:inanim:m:v_naz"]},
            {"lemma": "привіт", "evidence": "W-74", "forms": ["noun:inanim:m:v_naz"]},
            {"lemma": "Бувай!", "evidence": "W-294", "forms": []},
        ],
        "incidental": [],
        "recycled": ["W-76"],
    }
    lesson["videos"] = [
        {"evidence": "V-105", "use": "Greeting clip."},
        {"evidence": "V-106", "use": "Day clip."},
        {"evidence": "V-112", "use": "Farewell clip."},
        {"evidence": "V-120", "use": "Decodable word clip."},
    ]
    lesson["steps"][0]["evidence"] = ["V-105", "V-106", "V-112", "V-120"]
    lesson["steps"][0]["practice"] = ["a1"]
    lesson["activities"] = [
        {
            "id": "a1",
            "type": "quiz",
            "placement": "inline",
            "focus": "Listen and choose.",
            "item_kinds": [
                {
                    "kind": "listening",
                    "options_from": "glosses",
                    "host": {"kind": "video", "ref": "V-106"},
                    "target_record": "W-76",
                    "option_records": ["W-76", "W-74"],
                }
            ],
        }
    ]
    draft["steps"][0]["blocks"] = [
        {"kind": "tip", "text": "Meet {{uk:мама}}."},
        {"kind": "video", "ref": "V-105", "target_record": "W-74"},
        {"kind": "video", "ref": "V-112", "target_record": "W-294"},
        {"kind": "video", "ref": "V-106"},
        {"kind": "video", "ref": "V-120", "target_record": "W-1"},
        {"kind": "activity", "ref": "a1"},
    ]
    draft["activities"] = [
        {
            "id": "a1",
            "instruction": "Listen and choose.",
            "items": [
                {
                    "kind": "listening",
                    "options_from": "glosses",
                    "question": "What did you hear?",
                    "explanation": "Match the recording.",
                    "option_why": ["Matches.", "Does not match."],
                }
            ],
        }
    ]

    # End-to-end run_lesson reproduces the unfixed check-7 core_record_absent failure on W-74,
    # and exercises the real inventory_gate.check_lesson on the same ear-taught fixture.
    from scripts.curriculum.learner_state import inventory_gate as inventory_gate_mod
    from scripts.curriculum.learner_state.planned import PlannedState

    allowlist = Allowlist.from_records(words["words"], letters={"А", "І", "Я", "М"}, words_lock="f" * 64)
    (tmp_path / "sample-slug.yaml").write_bytes(lock.yaml_bytes(plan))
    (tmp_path / "_words.yaml").write_bytes(lock.yaml_bytes(words))
    empty_state = PlannedState("a1", 1, 1, ("W-265",), {}, {}, {}, {}, 0)
    monkeypatch.setattr(assemble, "planned_state", lambda *a, **kw: empty_state)
    monkeypatch.setattr(inventory_gate_mod, "planned_state", lambda *a, **kw: empty_state)
    monkeypatch.setattr(assemble.lesson_lock, "check_lesson_lock", lambda *a, **kw: (True, ""))
    monkeypatch.setattr(
        assemble.lesson_lock,
        "compute_lesson_lock",
        lambda *a, **kw: {"lessons": [{"n": 1, "entry_sha256": "0" * 64}]},
    )
    monkeypatch.setattr(assemble, "compute_lesson_immersion_band", lambda **kw: type("Band", (), {"band_key": "a1"})())
    monkeypatch.setattr(runner, "write_manifest", lambda *a, **kw: ({"recap": False}, "a" * 64))
    seed_publication_registry(tmp_path)
    state = tmp_path / "state"
    state.mkdir(exist_ok=True)
    (state / "lesson-1.writer.yaml").write_text("model: gemini-4-neon-high\n", encoding="utf-8")
    (state / "lesson-1.draft.yaml").write_bytes(lock.yaml_bytes(draft))
    report = runner.run_lesson(
        "a1",
        "sample-slug",
        1,
        draft=draft,
        plan=plan,
        pack=pack,
        words=words,
        state_dir=state,
        repo_root=tmp_path,
        plans_dir=tmp_path,
        evidence_dir=tmp_path,
        sources=_FixtureSources(),
        allowlist=allowlist,
        site_dir=tmp_path / "site",
        observed_writer=lambda *a, **kw: None,
        render_check=lambda *a, **kw: assemble.CheckResult(
            check=11, passed=True, artifacts={"verify_shippable": {"shippable": True}}
        ),
    )
    assert report["passed"] is True, [c for c in report["checks"] if c["status"] == "failed"]

    # Negative boundaries on check_7_deterministic and inventory_gate.check_lesson:
    mama_token = {
        "unit": {"tab": "urok", "step": "s1", "activity": None, "item": None, "block": 0},
        "candidates": ["W-1"],
        "readings": [{"forms": ["noun:inanim:m:v_naz"]}],
        "selected": {"record": "W-1", "forms": ["noun:inanim:m:v_naz"], "stressed": "мама"},
        "class": "resolved",
        "surface": "sentence_token",
    }
    stream = SimpleNamespace(
        lesson={"level": "a1", "slug": "sample-slug", "n": 1},
        inputs={"expanded_sha256": "0" * 64},
        tokens=[mama_token],
        failures=[],
        open_tokens=lambda: [],
    )
    expanded_stub = SimpleNamespace(units=(), sha256="0" * 64)
    # inventory_gate passes with the same ear-taught draft+pack, and fails RECYCLED_NOT_USED without V-106.
    ig_ok = inventory_gate_mod.check_lesson(
        "a1", "sample-slug", 1, stream, plans_dir=tmp_path, evidence_dir=tmp_path, expanded=expanded_stub, draft=draft, pack=pack
    )
    assert ig_ok.ok, ig_ok.render_text()
    no_recycled_clip = copy.deepcopy(draft)
    no_recycled_clip["steps"][0]["blocks"] = [b for b in no_recycled_clip["steps"][0]["blocks"] if b.get("ref") != "V-106"]
    no_recycled_clip["activities"] = []
    ig_missing_recycled = inventory_gate_mod.check_lesson(
        "a1", "sample-slug", 1, stream, plans_dir=tmp_path, evidence_dir=tmp_path, expanded=expanded_stub, draft=no_recycled_clip, pack=pack
    )
    assert any(f.code == "recycled_not_used" and f.record == "W-76" for f in ig_missing_recycled.failures)
    # Removing the video block for W-74 must fail core_record_absent.
    no_clip = copy.deepcopy(draft)
    no_clip["steps"][0]["blocks"] = [b for b in no_clip["steps"][0]["blocks"] if b.get("ref") != "V-105"]
    missing = runner.check_7_deterministic(stream, lesson, no_clip, pack=pack, words=words, allowlist=allowlist)
    assert (missing["status"], missing["reason"], missing["token"]) == ("failed", "core_record_absent", "W-74")

    # A clip bound to an observe practice row teaches by ear like a bound listening item: the plan's row host,
    # or the after-Check comparison clip that says a hostless row's example (#8397, L1.6 W-074).
    observe_lesson = copy.deepcopy(lesson)
    observe_lesson["activities"].append(
        {"id": "a2", "type": "observe", "placement": "inline", "focus": "Echo the greeting.",
         "practice": [{"host": {"kind": "video", "ref": "V-105"}}]}
    )
    observe_draft = copy.deepcopy(no_clip)
    observe_draft["activities"].append(
        {"id": "a2", "instruction": "Play and echo.", "examples": ["Say it once more."], "prompt": "Same?"}
    )
    hosted = runner.check_7_deterministic(stream, observe_lesson, observe_draft, pack=pack, words=words, allowlist=allowlist)
    assert hosted["status"] == "passed", hosted
    compare_lesson = copy.deepcopy(observe_lesson)
    compare_lesson["activities"][-1]["practice"] = [{"guided": True}]
    unbound = runner.check_7_deterministic(stream, compare_lesson, observe_draft, pack=pack, words=words, allowlist=allowlist)
    assert (unbound["status"], unbound["reason"], unbound["token"]) == ("failed", "core_record_absent", "W-74")
    compare_draft = copy.deepcopy(observe_draft)
    compare_draft["activities"][-1]["examples"] = ["Привіт"]
    compared = runner.check_7_deterministic(stream, compare_lesson, compare_draft, pack=pack, words=words, allowlist=allowlist)
    assert compared["status"] == "passed", compared
    # The credit comes from the bound clip: a cited clip that is not local audio binds nothing and credits nothing.
    video_pack = copy.deepcopy(pack)
    video_pack["videos"][0]["url"] = "https://example.test/watch"
    no_audio = runner.check_7_deterministic(
        stream, compare_lesson, compare_draft, pack=video_pack, words=words, allowlist=allowlist
    )
    assert (no_audio["status"], no_audio["reason"], no_audio["token"]) == ("failed", "core_record_absent", "W-74")

    # Unciting V-105 from lesson videos must fail core_record_absent.
    uncited_lesson = copy.deepcopy(lesson)
    uncited_lesson["videos"] = [v for v in uncited_lesson["videos"] if v["evidence"] != "V-105"]
    uncited = runner.check_7_deterministic(stream, uncited_lesson, draft, pack=pack, words=words, allowlist=allowlist)
    assert (uncited["status"], uncited["reason"], uncited["token"]) == ("failed", "core_record_absent", "W-74")

    # Printed-form coverage stays required for W-1 (мама) because its letters are already taught, even with V-120.
    unprinted_mama = SimpleNamespace(
        lesson={"level": "a1", "slug": "sample-slug", "n": 1},
        inputs={"expanded_sha256": "0" * 64},
        tokens=[],
        failures=[],
        open_tokens=lambda: [],
    )
    need_print = runner.check_7_deterministic(unprinted_mama, lesson, draft, pack=pack, words=words, allowlist=allowlist)
    assert (need_print["status"], need_print["reason"], need_print["token"]) == ("failed", "core_record_absent", "W-1")
    ig_need_print = inventory_gate_mod.check_lesson(
        "a1", "sample-slug", 1, unprinted_mama, plans_dir=tmp_path, evidence_dir=tmp_path, expanded=expanded_stub, draft=draft, pack=pack
    )
    assert any(f.code == "core_not_introduced" and f.record == "W-1" for f in ig_need_print.failures)


def _picture_lesson(tmp_path):
    from tests.curriculum.evidence.test_pack import picture_pair

    draft, plan, pack, words = _fixture()
    images = picture_pair(tmp_path)
    for image in images:
        image["depicts"] = ["W-1"]
    pack["images"] = images
    step = plan["lessons"][0]["steps"][0]
    step["needs"] = ["image"]
    step["evidence"].extend(["I-1", "I-2"])
    draft["steps"][0]["blocks"].append({"kind": "image", "refs": ["I-2", "I-1"], "target_record": "W-1"})
    return draft, plan, pack, words


def test_picture_placement_and_each_depicted_target_are_bound_to_the_step(tmp_path):
    draft, plan, pack, words = _picture_lesson(tmp_path)
    lesson = plan["lessons"][0]
    block = draft["steps"][0]["blocks"][-1]
    assert runner.check_3_structure(draft, lesson)["status"] == "passed"
    pack["images"][0]["depicts"] = ["W-2"]
    error, _ = runner.check_4_activities(draft, lesson, words, pack, level="a1")
    assert error["reason"] == "image_target_not_depicted" and error["token"] == "I-1"
    block.pop("target_record")
    for refs in (["I-1"], ["I-1", "I-3"], ["I-1", "I-1", "I-2"]):
        block["refs"] = refs
        assert runner.check_3_structure(draft, lesson)["reason"] == "image_evidence_mismatch"


def test_saved_draft_rechecks_changed_picture_before_assembly_and_recovers(tmp_path, monkeypatch):
    draft, plan, pack, words = _picture_lesson(tmp_path)
    path = tmp_path / pack["images"][0]["file"]
    original = path.read_bytes()
    path.write_bytes(b"changed")
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["checks"][3]["code"] == "image_file_unverified"
    assert not (tmp_path / "site/1.mdx").exists()
    path.write_bytes(original)
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"], report
    page = (tmp_path / "site/1.mdx").read_text()
    assert page.index("/card-2.png") < page.index("/card-1.png")
    assert "Drawn by Learn Ukrainian with Pillow" in page and "Fixture artist, Fixture archive (CC-BY-4.0)" in page
    assert "fixture-check-2" not in page


def _picture_assessment(root):
    from tests.build.test_fresh_recap_contract import task
    from tests.curriculum.evidence.test_pack import picture_pair

    draft, plan, pack, words = _fixture()
    pack["images"] = picture_pair(root, 8)
    for image in pack["images"]:
        image["depicts"] = ["W-1"]
    refs = [image["id"] for image in pack["images"]]
    plan["lessons"][0]["steps"].append({
        "id": "s2", "kind": "recap", "needs": ["image"], "evidence": refs,
        "uses": {"grammar": [], "vocabulary": ["W-1"]}, "practice": [],
        "task": dict(task(), response_mode="spoken", instruction_en="Describe the eight pictures aloud."),
    })
    draft["steps"].append({"id": "s2", "blocks": [{"kind": "image", "refs": refs[::-1]}]})
    return draft, plan, pack, words


def test_eight_picture_assessment_keeps_order_without_printing_or_playing_the_answer(tmp_path, monkeypatch):
    draft, plan, pack, words = _picture_assessment(tmp_path)
    lesson = plan["lessons"][0]
    for lead_in in (words["words"][0]["lemma"], "{{gloss:W-1}}"):
        draft["steps"][1]["lead_in"] = lead_in
        assert runner.check_3_structure(draft, lesson)["reason"] == "image_task_answer_support"
    draft["steps"][1]["lead_in"] = "Look at each card."
    assert runner.check_3_structure(draft, lesson)["status"] == "passed"
    draft["steps"][1].pop("lead_in")
    for leak in ({"kind": "prose", "text": words["words"][0]["lemma"]}, {"kind": "video", "ref": "V-1"}):
        draft["steps"][1]["blocks"].append(leak)
        assert runner.check_3_structure(draft, lesson)["reason"] == "image_task_answer_support"
        draft["steps"][1]["blocks"].pop()
    pack["images"][0]["owner"] = words["words"][0]["lemma"]
    with pytest.raises(ValueError, match="credit discloses"):
        runner.pack_module.check_planned_images(pack["images"], plan, tmp_path, tmp_path, words=words)
    pack["images"][0]["owner"] = "Fixture archive"
    report, _, _ = _run_contract(tmp_path, monkeypatch, draft, plan, pack, words)
    assert report["passed"], report
    page = (tmp_path / "site/1.mdx").read_text()
    cues = page[page.index("<figure>"):page.index("Describe the eight pictures aloud.")]
    assert cues.count("<figure>") == 8
    assert words["words"][0]["lemma"] not in cues.replace("\u0301", "")
    assert [int(part.split(".png")[0]) for part in cues.split("/card-")[1:]] == list(range(8, 0, -1))


def test_practice_consumes_only_planned_images_and_rejects_a_typed_asset(tmp_path):
    draft, plan, pack, words = _picture_lesson(tmp_path)
    lesson = plan["lessons"][0]
    lesson["activities"] = [{"id": "a1", "type": "image-to-letter", "item_kinds": [{"cue_record": "I-1"}]}]
    lesson["steps"][0]["practice"] = ["a1"]
    blocks = draft["steps"][0]["blocks"]
    blocks[-1]["refs"] = ["I-2"]
    blocks.append({"kind": "activity", "ref": "a1"})
    draft["activities"] = [{"id": "a1", "items": [{"image": "/images/unlocked.png", "options_from": "letters"}]}]
    assert runner.check_3_structure(draft, lesson)["status"] == "passed"
    error, _ = runner.check_4_activities(draft, lesson, words, pack, level="a1")
    assert error["reason"] == "image_path_not_allowed"
    lesson["activities"][0]["item_kinds"][0]["cue_record"] = "I-3"
    assert runner.check_3_structure(draft, lesson)["reason"] == "image_evidence_mismatch"
