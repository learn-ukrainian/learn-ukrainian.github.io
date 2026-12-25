"""Tests for GET /api/site/deployments, the recent GitHub Pages deployments (GH #1309)."""

from __future__ import annotations

import lu_machinery.api.main as api_main
import pytest
from fastapi.testclient import TestClient

import scripts.project_api.site_router as site_router

pytestmark = [pytest.mark.reads_content, pytest.mark.usefixtures("github_command_boundary")]

client = TestClient(api_main.app, raise_server_exceptions=False)


# ---------------------------------------------------------------------
# /api/site/deployments
# ---------------------------------------------------------------------


def test_deployments_surfaces_gh_error_gracefully(monkeypatch, caplog):
    """gh not authed / not installed → error field, not 500."""

    class FakeProc:
        returncode = 1
        stdout = ""
        stderr = "gh: command not found"

    monkeypatch.setattr(site_router, "_run", lambda *_a, **_kw: FakeProc())

    resp = client.get("/api/site/deployments")
    assert resp.status_code == 200
    body = resp.json()
    assert body["runs"] == []
    assert body["error"] == "Could not load recent deployments."
    assert any("gh: command not found" in message for message in caplog.messages)


def test_deployments_returns_parsed_runs(monkeypatch):
    captured: list[list[str]] = []

    class FakeProc:
        returncode = 0
        stdout = '[{"databaseId":1,"conclusion":"success","headSha":"abc","displayTitle":"deploy"}]'
        stderr = ""

    def fake_run(cmd, *_a, **_kw):
        captured.append(list(cmd))
        return FakeProc()

    monkeypatch.setattr(site_router, "_run", fake_run)

    body = client.get("/api/site/deployments?limit=1").json()
    assert body["runs"][0]["conclusion"] == "success"
    assert "--workflow" in captured[0]
    wf_idx = captured[0].index("--workflow")
    assert captured[0][wf_idx + 1] == "deploy-pages.yml"


def test_deployments_surfaces_typed_github_http_error_and_status(monkeypatch):
    """Defect class: site_router hid github_http_error status (e.g. 404/502) behind an opaque error string (#13892)."""

    class FakeHttpErrorProc:
        returncode = 1
        stdout = ""
        stderr = '{"error": "github_http_error", "reset_at": 1797468461, "status": 404}'

    monkeypatch.setattr(site_router, "_run", lambda *_a, **_kw: FakeHttpErrorProc())

    resp = client.get("/api/site/deployments")
    assert resp.status_code == 200
    body = resp.json()
    assert body["runs"] == []
    assert body["error"] == "Could not load recent deployments."
    assert body["reason"] == "github_http_error"
    assert body["status"] == 404


# ---------------------------------------------------------------------
# Post-review regression tests (GH #1309 final review pass)
# ---------------------------------------------------------------------


def test_site_run_swallows_timeout_expired(monkeypatch):
    """site_router._run must catch subprocess.TimeoutExpired.

    Regression for the #1309 final-review BLOCKER: both reviewers
    flagged that a hung `git ls-remote` or `gh run list` would leak
    ``TimeoutExpired`` into FastAPI and return HTTP 500, violating
    the file's "every field degrades to an error string" contract.
    """
    import subprocess

    def raises_timeout(*_a, **_kw):
        raise subprocess.TimeoutExpired(cmd=["gh"], timeout=3.0)

    monkeypatch.setattr(site_router.subprocess, "run", raises_timeout)

    proc = site_router._run(["gh", "run", "list"], timeout_s=3.0)
    assert proc.returncode == 124
    assert "TimeoutExpired" in proc.stderr


def test_site_run_swallows_missing_binary(monkeypatch):
    """site_router._run must catch FileNotFoundError when gh / git isn't on PATH.

    Regression for #1309 final review: a fresh machine without the
    gh CLI installed would 500 on /api/site/deployments.
    """

    def raises_not_found(*_a, **_kw):
        raise FileNotFoundError("gh not in PATH")

    monkeypatch.setattr(site_router.subprocess, "run", raises_not_found)

    proc = site_router._run(["gh", "run", "list"], timeout_s=3.0)
    assert proc.returncode == 127
    assert "FileNotFoundError" in proc.stderr
