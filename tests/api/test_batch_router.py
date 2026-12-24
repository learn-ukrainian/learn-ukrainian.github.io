"""The batch heartbeat websocket."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from lu_machinery.api.monitor_context import fixture_context

from scripts.project_api.batch_router import router as batch_router


@pytest.fixture()
def batch_client(tmp_path: Path) -> TestClient:
    app = FastAPI()
    app.state.ctx = fixture_context(tmp_path)
    app.include_router(batch_router)
    return TestClient(app)


def test_batch_websocket_heartbeat(batch_client: TestClient) -> None:
    with batch_client.websocket_connect("/ws/batch") as ws:
        data = ws.receive_json()
        assert data == {"type": "heartbeat"}
