"""Tests for per-tool timing telemetry endpoints."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import lu_machinery.api.telemetry_router as telemetry_router
from fastapi.testclient import TestClient
from lu_machinery.api.main import app
from lu_machinery.api.monitor_context import fixture_context

# The tool-timing write accepts only a direct loopback caller.
loopback_client = TestClient(
    app, base_url="http://127.0.0.1", client=("127.0.0.1", 50000), raise_server_exceptions=False
)


def _bind_fixture_ctx(tmp_path: Path, monkeypatch):
    ctx = fixture_context(tmp_path)
    monkeypatch.setattr(app.state, "ctx", ctx)
    return ctx


def _use_temp_db(tmp_path: Path, monkeypatch) -> Path:
    ctx = _bind_fixture_ctx(tmp_path, monkeypatch)
    return telemetry_router._tool_timings_path(ctx)


def test_ingest_valid_payload(tmp_path, monkeypatch):
    db_path = _use_temp_db(tmp_path, monkeypatch)

    # The write prunes rows older than the widest read window, so the timing is current.
    response = loopback_client.post(
        "/api/telemetry/tool-timings",
        json={
            "ts": datetime.now(UTC).isoformat(),
            "tool_name": "Bash",
            "duration_ms": 142,
            "tool_use_id": "toolu_test",
            "session_id": "sess-1",
            "failed": False,
        },
    )

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    with closing(sqlite3.connect(str(db_path))) as conn:
        row = conn.execute("SELECT tool_name, duration_ms, failed FROM tool_timings").fetchone()
    assert row == ("Bash", 142, 0)
