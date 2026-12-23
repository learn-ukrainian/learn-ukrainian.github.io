"""#7269 step 10: sources routes read MonitorContext, not module globals.

Listed in scripts/ci/fastlane_always_tests.txt (repo_invariant).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from lu_machinery.api.monitor_context import fixture_context

from scripts.project_api.sources_router import router
from scripts.wiki.sources_db import _get_conn, using_connection

pytestmark = pytest.mark.repo_invariant


def _client_for(root: Path) -> TestClient:
    root.mkdir(parents=True, exist_ok=True)  # the release refuses a product root that does not exist
    app = FastAPI()
    app.state.ctx = fixture_context(root)
    app.include_router(router, prefix="/api/sources")
    return TestClient(app)


def test_using_connection_overrides_module_global(tmp_path: Path) -> None:
    first = sqlite3.connect(":memory:")
    second = sqlite3.connect(":memory:")
    first.execute("CREATE TABLE textbooks (id INTEGER PRIMARY KEY)")
    first.execute("INSERT INTO textbooks DEFAULT VALUES")
    try:
        with using_connection(first):
            assert _get_conn() is first
            assert _get_conn().execute("SELECT COUNT(*) FROM textbooks").fetchone()[0] == 1
        with using_connection(second):
            assert _get_conn() is second
    finally:
        first.close()
        second.close()


def test_search_text_returns_empty_when_corpus_missing(tmp_path: Path) -> None:
    client = _client_for(tmp_path / "empty")
    assert client.get("/api/sources/search_text", params={"q": "мова"}).json() == []
    assert client.get("/api/sources/search_images", params={"q": "мова"}).status_code == 404
    assert client.get("/api/rag/search_text", params={"q": "мова"}).status_code == 404
