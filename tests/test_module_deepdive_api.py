"""Tests for P1 follow-up endpoints (#1313 / Codex 1, 2, 3, 8).

Covers:
    /api/state/module/{track}/slug/{slug}            slug-keyed compact view
"""

from __future__ import annotations

import lu_machinery.api.main as api_main
import pytest
from fastapi.testclient import TestClient

import scripts.project_api.state_router as state_router

pytestmark = pytest.mark.reads_content

client = TestClient(api_main.app, raise_server_exceptions=False)


# ---------------------------------------------------------------------
# /api/state/module/{track}/slug/{slug}
# ---------------------------------------------------------------------


def test_module_by_slug_compact_default(monkeypatch):
    fake_levels = [{"id": "a1", "path": "l2-uk-en/a1"}]
    monkeypatch.setattr(state_router, "LEVELS", fake_levels)
    monkeypatch.setattr(
        state_router,
        "get_plan_slugs",
        lambda _t, *args, **kwargs: [(3, "target-slug")],
    )

    def fake_detail(track, num, cfg, *args, **kwargs):
        return {
            "track": track,
            "num": num,
            "slug": "target-slug",
            "pipeline_version": "v6",
            "needs_rebuild": False,
            "phases": {
                "write": {"status": "complete", "executor": {"agent": "gemini"}},
                "review": {"status": "in_progress", "executor": {"agent": "claude"}, "retries": 2},
            },
            "audit": {"status": "pass", "word_count": 1300, "word_target": 1200, "blocking_issues": []},
            "review": {"score": 9.4, "verdict": "PASS"},
            "final_review": {"exists": True, "verdict": "PASS"},
            "shippable": True,
        }

    monkeypatch.setattr(state_router, "compute_module_detail", fake_detail)

    resp = client.get("/api/state/module/a1/slug/target-slug")
    assert resp.status_code == 200
    body = resp.json()
    assert body["num"] == 3
    assert body["slug"] == "target-slug"
    assert body["phase"] == "review"  # current in-progress
    assert body["last_successful"] == "write"
    assert body["retry_count"] == 2
    assert body["worker"] == "claude"
    assert body["review"]["score"] == 9.4
    assert "shippable" not in body
    # Compact projection must NOT leak the full phases payload.
    assert "phases" not in body


def test_module_by_slug_404_on_unknown_slug(monkeypatch):
    fake_levels = [{"id": "a1", "path": "l2-uk-en/a1"}]
    monkeypatch.setattr(state_router, "LEVELS", fake_levels)
    monkeypatch.setattr(state_router, "get_plan_slugs", lambda _t, *args, **kwargs: [(1, "one")])

    resp = client.get("/api/state/module/a1/slug/nope")
    assert resp.status_code == 404
    assert "not found" in resp.json()["error"]
