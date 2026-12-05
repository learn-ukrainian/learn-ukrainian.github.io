"""Mechanical seed outcomes and the reviewer prompt's input boundary."""

import copy
import hashlib
import json

import pytest
import yaml
from lu_machinery.review.seeds import manifest as scoring

from scripts.build.fresh import manifest
from scripts.curriculum.evidence import lock
from scripts.review.prompts.render import render_prompt
from tests.review.seeds.fixtures.plant import LEVEL, PAGE, SLUG, STATE, build_lesson
from tests.review.test_prompts import TEST_REVIEW_ID, _setup_plan_fixture, _write_rereview

pytestmark = [pytest.mark.reads_content, pytest.mark.site_toolchain]


@pytest.mark.parametrize(
    ("defect", "activity", "kind"),
    [
        ("wrong_key", "a1", "deterministic_green"),
        ("second_defensible_answer", "a1", "gate_test"),
        ("out_of_order_items", "a2", "deterministic_green"),
        ("broken_indices", "a2", "gate_test"),
    ],
    ids=["wrong_key", "second_defensible_answer", "out_of_order_items", "broken_indices"],
)
def test_mechanical_seed_has_one_valid_disposition(tmp_path, monkeypatch, defect, activity, kind):
    """Catch a seed with more than one defect, inconsistent pins, or the wrong recall disposition."""
    from scripts.review.seeds import plant

    source, seeded = build_lesson(tmp_path, monkeypatch, with_order=activity == "a2")
    baseline_page = (source / PAGE).read_bytes()
    draft_path = STATE / "lesson-1.draft.yaml"
    baseline_draft = (source / draft_path).read_bytes()
    expected = copy.deepcopy(yaml.safe_load(baseline_draft))
    target = next(item for item in expected["activities"] if item["id"] == activity)
    match defect:
        case "wrong_key":
            target["items"][0].update(correct=1, answer="Two words")
        case "second_defensible_answer":
            target["items"][0]["options"][1] = "One word"
            target["items"][0]["option_why"][1] = target["items"][0]["option_why"][0]
        case "out_of_order_items":
            target["items"].reverse()
        case "broken_indices":
            target["correct_order"][0] = 2

    outcome = plant.plant_seed(source, LEVEL, SLUG, 1, defect, activity, 0, source_kind="fixture")
    assert outcome.kind == kind
    assert (source / PAGE).read_bytes() == baseline_page
    assert (source / draft_path).read_bytes() == baseline_draft
    assert yaml.safe_load((seeded / draft_path).read_bytes()) == expected
    current = seeded / STATE / "lesson-1.manifest.yaml"
    if kind == "deterministic_green":
        assert outcome.manifest_path == current
        assert outcome.manifest_sha256 == hashlib.sha256(current.read_bytes()).hexdigest()
        assert not manifest.changed_inputs(yaml.safe_load(current.read_bytes()), seeded)
        assert lock.check(seeded / STATE / "lessons.lock.yaml")
        assert (seeded / PAGE).read_bytes() != baseline_page
        assert outcome.scoring_path.is_file()
        gate = yaml.safe_load((seeded / STATE / "lesson-1.gates.yaml").read_bytes())
        assert [(r["check"], r["status"]) for r in gate["checks"]] == [
            (number, "not_checked" if number == 10 else "passed") for number in range(1, 12)
        ]
        print(f"{defect}: checks 1-9 and 11 passed, check 10 grammar_checker_undecided, all manifest pins match")
    else:
        assert not current.exists()
        assert not list((scoring.measurement_dir() / "seeds").glob("*.yaml"))
        assert outcome.replay_path.parent == seeded / "tests/curriculum/gates/seeds"
        replay = yaml.safe_load(outcome.replay_path.read_bytes())
        print(f"{defect}: gate test, check {replay['check']} {replay['reason']}")


def test_scoring_manifest_is_private_and_absent_from_reviewer_prompts(tmp_path, monkeypatch, capsys):
    """Catch scoring-manifest disclosure through the prompt inputs or filesystem permissions."""
    from scripts.review.seeds import plant

    source, seeded = build_lesson(tmp_path, monkeypatch)
    assert plant.main(
        [LEVEL, SLUG, "1", "wrong_key", "a1", "0", "--source-root", str(source), "--source-kind", "fixture"]
    ) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["kind"] == "deterministic_green"
    seed = scoring.load_seed(result["seed_id"])
    path = scoring.measurement_dir() / "seeds" / f"{seed.seed_id}.yaml"
    assert not path.is_relative_to(seeded)
    assert path.stat().st_mode & 0o777 == 0o600
    plan_root = tmp_path / "plan-review"
    plan_manifest, _, _ = _setup_plan_fixture(plan_root, monkeypatch)
    rereview_root = tmp_path / "lesson-rereview"
    rereview_manifest, _ = _write_rereview(rereview_root, monkeypatch)
    for template, root, entry in (
        ("lesson-review", seeded, seeded / result["manifest"]),
        ("lesson-rereview", rereview_root, rereview_manifest),
        ("plan-review", plan_root, plan_manifest),
    ):
        prompt, _, reads = render_prompt(
            # A re-review reuses the previous attempt's review id, which the re-review fixture records.
            entry, template, repo_root=root, review_id=TEST_REVIEW_ID, attempt_id="fixture-attempt"
        )
        if template == "lesson-review":
            assert "What does the quote contain?" in prompt
        assert path not in reads
        for secret in (seed.seed_id, seed.semantic_defect, seed.detection_criterion, "scoring_manifest:"):
            assert secret not in prompt
        print(f"{template}: 0 scoring-manifest matches")
