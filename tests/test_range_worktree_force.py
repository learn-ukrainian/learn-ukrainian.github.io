"""Tests for P0 follow-up endpoints from #1313 feedback batch.

Covers:
    /api/state/range/{track}            Codex-4 — compact range table
    /api/worktrees                       Codex-5 — worktree registry
"""

from __future__ import annotations

from pathlib import Path

import lu_machinery.api.main as api_main
import lu_machinery.api.worktrees_router as worktrees_router
import pytest
from fastapi.testclient import TestClient

import scripts.project_api.state_router as state_router

pytestmark = pytest.mark.reads_content

client = TestClient(api_main.app, raise_server_exceptions=False)


# ---------------------------------------------------------------------
# /api/state/range/{track}
# ---------------------------------------------------------------------


def test_range_status_slices_and_flattens(monkeypatch):
    """Range endpoint returns compact per-module rows with phase + score."""
    fake_levels = [{"id": "a1", "path": "l2-uk-en/a1"}]
    monkeypatch.setattr(state_router, "LEVELS", fake_levels)

    def fake_pipeline(track_id, level_cfg, **_kw):
        return {
            "track": track_id,
            "modules": [
                {
                    "num": 1, "slug": "one",
                    "phases": {
                        "write": {"status": "complete", "executor": {"agent": "gemini"}},
                        "review": {"status": "in_progress", "executor": {"agent": "claude"}},
                    },
                    "audit": "pass", "review": {"score": 9.4},
                    "words": 1300, "word_target": 1200, "blocker": None,
                    "pipeline_version": "v6", "needs_rebuild": False,
                },
                {
                    "num": 2, "slug": "two",
                    "phases": {
                        "write": {"status": "complete", "executor": {"agent": "gemini"}},
                    },
                    "audit": "fail", "review": {"score": None},
                    "words": 800, "word_target": 1200,
                    # No upstream ``blocker`` key — derived from audit status.
                    "pipeline_version": "v6", "needs_rebuild": False,
                },
                {
                    "num": 3, "slug": "three",
                    "phases": {},
                    "audit": None, "review": {},
                    "blocker": None, "pipeline_version": "unbuilt", "needs_rebuild": True,
                },
            ],
        }

    monkeypatch.setattr(state_router, "compute_pipeline_track", fake_pipeline)

    resp = client.get("/api/state/range/a1?start=1&end=2")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 2
    rows = body["modules"]
    # Module 1: current phase = in_progress review
    assert rows[0]["slug"] == "one"
    assert rows[0]["phase"] == "review"
    assert rows[0]["worker"] == "claude"
    assert rows[0]["review_score"] == 9.4
    # Module 2: current phase = last complete (write), audit fail, blocker set
    assert rows[1]["slug"] == "two"
    assert rows[1]["phase"] == "write"
    # Blocker is DERIVED from audit=fail now (see derivation block).
    assert rows[1]["blocker"] == "audit_fail"


def test_range_status_emits_blocker_from_failed_phase_and_audit(monkeypatch):
    """Codex BLOCKER on #1312 pre-merge: the doc promised `blocker`
    would identify blocked modules, but the old code only read a
    never-set key. Derive it from failed phases + audit status +
    blocking_issues so the compact dashboard actually answers the
    question.
    """
    fake_levels = [{"id": "a1", "path": "l2-uk-en/a1"}]
    monkeypatch.setattr(state_router, "LEVELS", fake_levels)
    modules = [
        # 1: write phase failed — blocker = failed:write
        {"num": 1, "slug": "a",
         "phases": {"write": {"status": "failed"}},
         "audit": None, "review": {}},
        # 2: audit returned "fail" — blocker = audit_fail
        {"num": 2, "slug": "b",
         "phases": {"write": {"status": "complete"}},
         "audit": "fail", "review": {"score": 6.0}},
        # 3: blocking_issues carries a specific gate — blocker = gate:lesson
        {"num": 3, "slug": "c",
         "phases": {"write": {"status": "complete"}},
         "audit": None, "review": {},
         "blocking_issues": [{"gate": "lesson", "message": "short"}]},
        # 4: nothing wrong — blocker = null
        {"num": 4, "slug": "d",
         "phases": {"write": {"status": "complete"}},
         "audit": "pass", "review": {"score": 9.3}},
    ]
    monkeypatch.setattr(
        state_router, "compute_pipeline_track",
        lambda *_a, **_kw: {"modules": modules},
    )

    rows = client.get("/api/state/range/a1").json()["modules"]
    by_num = {r["num"]: r for r in rows}
    assert by_num[1]["blocker"] == "failed:write"
    assert by_num[2]["blocker"] == "audit_fail"
    assert by_num[3]["blocker"] == "gate:lesson"
    assert by_num[4]["blocker"] is None


# ---------------------------------------------------------------------
# /api/worktrees
# ---------------------------------------------------------------------


def test_worktrees_parses_porcelain_output(monkeypatch, tmp_path):
    """list_worktrees returns structured records with per-wt status."""
    # Build a fake porcelain block representing one primary + one sibling.
    primary = tmp_path / "main"
    sibling = tmp_path / "sibling"
    primary.mkdir()
    sibling.mkdir()

    porcelain = (
        f"worktree {primary}\n"
        "HEAD abc1234567890\n"
        "branch refs/heads/main\n"
        "\n"
        f"worktree {sibling}\n"
        "HEAD def9876543210\n"
        "branch refs/heads/feature-branch\n"
    )

    # Release-mode split (#4931): the router targets the live checkout.
    monkeypatch.setattr(
        api_main.app.state,
        "ctx",
        api_main.app.state.ctx.with_roots(live_repo_root=primary),
    )

    calls: list[list[str]] = []

    def fake_run(args, cwd, timeout_s=2.0):
        calls.append(args)
        if args[:1] == ["worktree"]:
            return 0, porcelain
        if args[:1] == ["status"]:
            # First worktree: clean. Second: modified one file + untracked.
            if Path(cwd) == sibling:
                return 0, " M scripts/foo.py\n?? scratch.txt\n"
            return 0, ""
        if args[:2] == ["log", "-1"]:
            if Path(cwd) == sibling:
                return 0, "def9876 2026-04-17T12:00:00+00:00 wip: feature work\n"
            return 0, "abc1234 2026-04-17T10:00:00+00:00 feat: initial\n"
        return 127, ""

    monkeypatch.setattr(worktrees_router, "_run", fake_run)

    resp = client.get("/api/worktrees")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 2

    by_branch = {wt["branch"]: wt for wt in body["worktrees"]}
    main_wt = by_branch["main"]
    feature_wt = by_branch["feature-branch"]

    assert main_wt["is_primary"] is True
    assert main_wt["dirty"] is False
    assert main_wt["last_commit"]["sha"] == "abc1234"

    assert feature_wt["is_primary"] is False
    assert feature_wt["dirty"] is True
    assert "M" in feature_wt["change_types"]
    assert "??" in feature_wt["change_types"]
    assert feature_wt["last_commit"]["subject"] == "wip: feature work"


def test_worktrees_swallows_timeout(monkeypatch, tmp_path):
    """A timeout on git worktree list becomes an error string, not a 500."""
    import subprocess

    probed: list[Path] = []

    def raises_timeout(*_a, **kw):
        probed.append(kw["cwd"])
        raise subprocess.TimeoutExpired(cmd=["git"], timeout=2.0)

    # Its own checkout root gives this test its own cached snapshot.
    monkeypatch.setattr(api_main.app.state, "ctx", api_main.app.state.ctx.with_roots(live_repo_root=tmp_path))
    monkeypatch.setattr(worktrees_router.subprocess, "Popen", raises_timeout)

    resp = client.get("/api/worktrees")
    # Real git fails in this non-repository with the same body: prove the fault ran.
    assert probed.count(tmp_path) == 1
    assert resp.status_code == 200
    body = resp.json()
    assert body["worktrees"] == []
    assert body["error"] == "git worktree list failed"


def test_worktrees_missing_git_binary_degrades(monkeypatch, tmp_path):
    probed: list[Path] = []

    def raises_not_found(*_a, **kw):
        probed.append(kw["cwd"])
        raise FileNotFoundError("git not found")

    monkeypatch.setattr(api_main.app.state, "ctx", api_main.app.state.ctx.with_roots(live_repo_root=tmp_path))
    monkeypatch.setattr(worktrees_router.subprocess, "Popen", raises_not_found)

    resp = client.get("/api/worktrees")
    assert probed.count(tmp_path) == 1
    assert resp.status_code == 200
    body = resp.json()
    assert body["worktrees"] == []
    assert body["error"] == "git worktree list failed"
