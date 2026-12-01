"""Replay deterministic activity gates on seeds excluded from reviewer recall."""

import pytest
import yaml

from scripts.build.fresh.runner import check_4_activities
from scripts.curriculum.evidence import lesson_lock
from tests.review.seeds.fixtures.plant import LEVEL, SLUG, STATE, build_lesson

pytestmark = [pytest.mark.reads_content, pytest.mark.site_toolchain]


@pytest.mark.parametrize(
    ("defect", "activity", "reason"),
    [("second_defensible_answer", "a1", "answer_key_ambiguous"), ("broken_indices", "a2", "order_index_coverage")],
    ids=["second_defensible_answer", "broken_indices"],
)
def test_engine_rejects_recorded_mechanical_seed(tmp_path, monkeypatch, defect, activity, reason):
    """Catch a deterministic rejection regressing and returning the seed to LLM recall."""
    from scripts.review.seeds import plant

    source, seeded = build_lesson(tmp_path, monkeypatch, with_order=activity == "a2")
    outcome = plant.plant_seed(source, LEVEL, SLUG, 1, defect, activity, 0, source_kind="fixture")
    replay = yaml.safe_load(outcome.replay_path.read_bytes())
    assert (replay["defect"], replay["activity"], replay["check"], replay["reason"]) == (defect, activity, 4, reason)
    paths = lesson_lock.resolve_paths(LEVEL, SLUG, repo_root=source)
    plan, pack, words = (yaml.safe_load(paths[name].read_bytes()) for name in ("plan", "pack", "words"))
    draft = yaml.safe_load((seeded / STATE / "lesson-1.draft.yaml").read_bytes())
    row, _ = check_4_activities(draft, plan["lessons"][0], words, pack, level=LEVEL)
    assert (row["check"], row["status"], row["activity"], row["reason"]) == (4, "failed", activity, reason)
