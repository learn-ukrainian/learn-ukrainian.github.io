"""Contract tests for the lesson repository's stale-branch cleanup workflow."""

import os
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(__file__).resolve().parents[2] / ".github/workflows/stale-branch-cleanup.yml"


@pytest.fixture
def workflow():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def test_workflow_rejects_write_permissions_and_manual_inputs(workflow):
    triggers = workflow.get("on", workflow.get(True))
    assert set(triggers) == {"schedule", "workflow_dispatch"}
    assert triggers["schedule"] == [{"cron": "43 4 * * *"}]
    assert triggers["workflow_dispatch"] is None
    assert workflow["permissions"] == {}
    assert workflow["concurrency"]["cancel-in-progress"] is False

    assert set(workflow["jobs"]) == {"cleanup"}
    job = workflow["jobs"]["cleanup"]
    assert job["if"] == "github.ref == format('refs/heads/{0}', github.event.repository.default_branch)"
    assert job["timeout-minutes"] == 15
    assert job["permissions"] == {"contents": "read", "pull-requests": "read"}
    checkout = job["steps"][0]["with"]
    assert checkout["ref"] == "${{ github.sha }}"
    assert checkout["persist-credentials"] is False


def test_workflow_always_uses_dry_run_and_requires_a_closed_pr(workflow, tmp_path):
    install, cleanup = (step for step in workflow["jobs"]["cleanup"]["steps"] if "run" in step)
    assert "--no-index --no-deps --require-hashes" in install["run"]
    assert '-r "${MACHINERY_REQUIREMENT}"' in install["run"]
    assert cleanup["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert cleanup["env"]["REPO"] == "${{ github.repository }}"
    setup, _, entrypoint = cleanup["run"].strip().rpartition("\n")
    assert entrypoint == (
        'python -m lu_machinery.hygiene.remote_branch_cleanup --repo "$REPO" --require-closed-pr --dry-run'
    )
    assert setup.splitlines() == [
        'git remote set-url origin "https://github.com/$REPO.git"',
        'git remote set-url --push origin "https://github.com/$REPO.git"',
    ]

    repo = "learn-ukrainian/learn-ukrainian.github.io"
    origin = f"https://github.com/{repo}"
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True, timeout=30)
    for args in [("add", "origin", origin), ("set-url", "--push", "origin", origin)]:
        subprocess.run(["git", "remote", *args], cwd=tmp_path, check=True, timeout=30)

    subprocess.run(
        ["bash", "-eu", "-c", setup],
        cwd=tmp_path,
        env={**os.environ, "REPO": repo},
        check=True,
        timeout=30,
    )
    for flags in [(), ("--push",)]:
        url = subprocess.check_output(
            ["git", "remote", "get-url", "--all", *flags, "origin"], cwd=tmp_path, text=True, timeout=30
        )
        assert url.splitlines() == [f"{origin}.git"]
