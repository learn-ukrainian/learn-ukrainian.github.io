"""ci.yml survives one hung repository download per job, and only that (#14744)."""

from __future__ import annotations

import os
import socket
import subprocess
from pathlib import Path

import pytest
import yaml

_CI = yaml.safe_load((Path(__file__).parents[1] / ".github/workflows/ci.yml").read_text(encoding="utf-8"))


def _is_checkout(step: dict) -> bool:
    return str(step.get("uses", "")).startswith("actions/checkout@")


_JOBS = {name: job["steps"] for name, job in _CI["jobs"].items() if any(map(_is_checkout, job.get("steps", [])))}


@pytest.mark.parametrize("job", _JOBS)
def test_checkout_has_a_limit_and_one_identical_second_try(job: str) -> None:
    """Defect class: a hung checkout uses up the job, or its retry hides a failure or takes another commit."""
    steps = _JOBS[job]
    checkouts = [index for index, step in enumerate(steps) if _is_checkout(step)]
    assert len(checkouts) == 2
    first, second = (steps[index] for index in checkouts)
    # Directly after the first try: no test or other step can have run in between.
    assert checkouts[1] == checkouts[0] + 1
    assert second["if"] == f"steps.{first['id']}.outcome == 'failure'"
    # Same action, commit and history depth: shard 1 gets its full history from either try.
    assert (second["uses"], second["with"]) == (first["uses"], first["with"])
    assert first["continue-on-error"] is True
    assert "continue-on-error" not in second
    # The first try has time for git's own abort, the action's pause of up to 20 s and one more fetch.
    assert 2 * int(_CI["env"]["GIT_HTTP_LOW_SPEED_TIME"]) + 20 < first["timeout-minutes"] * 60
    assert second["timeout-minutes"] == first["timeout-minutes"]


def test_git_gives_up_on_a_server_that_stops_sending(tmp_path: Path) -> None:
    """Defect class: git waits forever on a dead connection, so actions/checkout never fetches again."""
    settings = {name: value for name, value in _CI["env"].items() if name.startswith("GIT_HTTP_")}
    # The same settings with a shorter wait. Shallow shards allow only the file protocol.
    env = os.environ | settings | {"GIT_HTTP_LOW_SPEED_TIME": "1", "GIT_ALLOW_PROTOCOL": "http", "no_proxy": "*"}
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, timeout=30)
    # The kernel accepts the connection from the backlog; nobody ever answers it.
    with socket.create_server(("127.0.0.1", 0)) as server:
        url = f"http://127.0.0.1:{server.getsockname()[1]}/repository"
        fetch = subprocess.run(
            ["git", "-C", str(tmp_path), "fetch", url, "HEAD"],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    assert fetch.returncode != 0
    assert "too slow" in fetch.stderr
