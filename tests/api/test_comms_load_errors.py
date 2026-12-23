"""Load failures stay on the batch progress snapshot (#8521)."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

import pytest
from lu_machinery.api.monitor_context import fixture_context

from scripts.project_api import batch_progress

pytestmark = pytest.mark.reads_content


def test_corrupt_curriculum_yaml_surfaces_track_error(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    curriculum = tmp_path / "curriculum" / "l2-uk-en"
    curriculum.mkdir(parents=True, exist_ok=True)
    (curriculum / "curriculum.yaml").write_text("levels: [", encoding="utf-8")

    with caplog.at_level(logging.WARNING, logger="scripts.project_api.batch_progress"):
        body = batch_progress._scan_track_progress(fixture_context(tmp_path), "a1")

    assert body["total_expected"] == 0
    assert any("a1" in item and "curriculum.yaml" in item for item in body["errors"])
    assert [
        record.message
        for record in caplog.records
        if record.name == "scripts.project_api.batch_progress"
    ] == ["comms batch progress: failed to load curriculum.yaml (ParserError)"]


def test_ps_timeout_is_not_reported_as_zero_processes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def _timeout(*_args: object, **_kwargs: object) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(cmd=["ps", "aux"], timeout=5)

    monkeypatch.setattr("scripts.project_api.batch_progress.subprocess.run", _timeout)

    with caplog.at_level(logging.WARNING, logger="scripts.project_api.batch_progress"):
        body = batch_progress.fleet_batch_snapshot(fixture_context(tmp_path))

    assert body["running_processes"] is None
    assert body["tracks"] == {}
    assert any("ps:" in item and "TimeoutExpired" in item for item in body["errors"])
    assert any("ps" in record.message.lower() for record in caplog.records)
