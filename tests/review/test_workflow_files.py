"""Contracts shared by the publishing check and Monitor for lives and history lessons."""

from __future__ import annotations

import json
from datetime import date
from itertools import pairwise
from pathlib import Path

import pytest
from lu_machinery.api import page_life

from scripts.review import teacher_read as tr

pytestmark = pytest.mark.parametrize("route", ["bio", "hist"])


def test_source_pack_is_one_unpublished_page_and_uses_the_public_route(
    tmp_path: Path, route: str
) -> None:
    """A loose discovery pattern can turn the pack folder itself into a second page."""
    page = f"{route}/story"
    workflow = tr.workflow_path_for_page(page)
    target = tr.workflow_path_for_page(page, tmp_path)
    target.parent.mkdir(parents=True)
    target.write_bytes(workflow.read_bytes())
    drafts = "history" if route == "hist" else "bio"
    pack = tmp_path / f"plans/{drafts}-drafts/story-sources/sources.md"
    pack.parent.mkdir(parents=True)
    pack.write_text("One claim")
    # Some collectors also kept their scene list beside the pack.
    pack.with_name("scenes.md").write_text("First scene")
    flows, errors, reason = page_life.load_workflows(tmp_path)
    assert not errors and reason is None
    (flow,) = flows
    assert page_life.discover_pages(tmp_path, flow) == ["story"]
    assert tr.public_pages(tmp_path) == []
    assert tmp_path / flow["steps"][0]["proof"]["path"].format(slug="story") == pack
    assert flow["url_template"].format(slug="story") == f"/{page}/"
    source = tr.story_source_path(page, tmp_path)
    assert tmp_path / flow["pages"]["page_file"].format(slug="story") == source
    source.parent.mkdir(parents=True)
    source.write_text(json.dumps({"published": True, "title": "Story"}))
    assert tr.public_pages(tmp_path) == [page]
    assert page_life.discover_pages(tmp_path, flow) == ["story"]


def test_repaired_text_cannot_keep_stale_checks_or_bypass_review(route: str) -> None:
    """Lost prerequisites or redo links can leave a source correction with an old approval."""
    page = f"{route}/story"
    workflow = json.loads(tr.workflow_path_for_page(page).read_text())
    steps = workflow["steps"]
    by_id = {step["id"]: step for step in steps}
    order = list(by_id)
    assert order[order.index("language_check"):] == [
        "language_check", "source_check", "teacher_read", "teacher_repairs", "teacher_reread",
        "final_read", "publish", "live_check",
    ]
    assert by_id["source_check"]["proof"]["path"].format(slug="story") == f"site/src/data/source-checks/{page}.json"
    assert by_id["language_check"]["proof"]["path"].format(slug="story") == f"site/src/data/language-checks/{page}.json"
    assert by_id["source_check"]["proof"]["min_checkers"] == 2
    assert {"language_check", "source_check", "teacher_reread", "final_read", "publish", "live_check"} <= set(
        by_id["teacher_repairs"]["redo"]["invalidates"]
    )
    assert "language_check" in by_id["source_check"]["redo"]["invalidates"]
    for index, (earlier, later) in enumerate(pairwise(steps)):
        assert set(order[index + 1:]) <= set(earlier["redo"]["invalidates"])
        times = {step["id"]: "2026-12-26T10:00:00Z" for step in steps}
        times[earlier["id"]] = "2026-12-26T11:00:00Z"
        faults = tr.validate_step_order(workflow, times, page=page)
        assert any(
            f"step '{later['id']}'" in fault and f"before earlier needed step '{earlier['id']}'" in fault
            for fault in faults
        )
    assert by_id["live_check"]["required_for_publish"] is False
    assert all(step["required_for_publish"] for step in steps if step["id"] != "live_check")


def test_workflow_does_not_backdate_proofs_or_block_unchanged_public_text(
    tmp_path: Path, route: str
) -> None:
    """A new workflow must preserve the baseline exemption only for identical learner text."""
    page = f"{route}/story"
    workflow = tr.workflow_path_for_page(page, tmp_path)
    workflow.parent.mkdir(parents=True)
    workflow.write_bytes(tr.workflow_path_for_page(page).read_bytes())
    source = tr.story_source_path(page, tmp_path)
    source.parent.mkdir(parents=True)
    published = "2026-12-25T04:00:00Z"
    data = {"published": True, "title": "Story", "whats_new": {"published": published}}
    source.write_text(json.dumps(data))
    baseline = tr.waiting_path(tmp_path)
    baseline.parent.mkdir(parents=True)
    baseline.write_text(json.dumps({page: tr.extract_page_content(page, root=tmp_path).fingerprint}))
    for step in json.loads(workflow.read_text())["steps"]:
        assert date.fromisoformat(step["required_since"]) > date.fromisoformat(published[:10])
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None) == ([], 1)
    source.write_text(json.dumps({**data, "title": "Changed story"}))
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=None)
    assert any("learner text changed" in fault for fault in faults)
