"""The commit checks a cloud session installs (scripts/cloud, docs/runbooks/cloud-agents.md).

Each test installs the real hooks into a disposable clone and commits or pushes through Git. The pre-commit
configuration of the clone accepts everything, so what refuses here is the cloud part itself. Defect classes: a secret in a
commit message or branch name reaches the public remote; a commit made with ``--no-verify`` hides one; a setup
that stopped half-way leaves commits unchecked; the installer replaces or hides the stricter hooks of our own hosts.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.githooks import BINDING_ASSERTED

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOKS = ("pre-commit", "commit-msg", "pre-push")
TRAILER = "\n\nX-Agent: claude/cloud-test\n"
# Built here, so this file holds no token itself.
TOKEN = "ghp_" + "q7Z" * 12
# The push gate calls this one hook by its name; here it accepts everything.
CONFIG = """repos:
  - repo: local
    hooks:
      - {id: check-no-internal-ids, name: stub, entry: "true", language: system, stages: [pre-commit]}
"""


def _run(argv: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, check=False, text=True, timeout=100)


class Clone:
    """A disposable clone with a public remote, as a cloud session has it."""

    def __init__(self, base: Path) -> None:
        self.path = base / "clone"
        self.remote = base / "remote.git"
        home = base / "home"
        home.mkdir()
        hidden = {"LU_HOST_CONTEXT", "LEARN_UKRAINIAN_DISPATCH_TASK_ID", *BINDING_ASSERTED}
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k not in hidden}
        # Neither the Git wrapper of a dispatched worker nor its identity belongs to a cloud session.
        self.env.update(HOME=str(home), PATH="/usr/bin:/bin", GIT_CONFIG_NOSYSTEM="1")
        for part in (".githooks", "scripts/cloud", "scripts/audit", "scripts/pre_commit"):
            shutil.copytree(REPO_ROOT / part, self.path / part, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("uv.lock", "scripts/__init__.py"):
            shutil.copy2(REPO_ROOT / name, self.path / name)
        (self.path / ".pre-commit-config.yaml").write_text(CONFIG, encoding="utf-8")
        (self.path / ".gitignore").write_text(".venv\n__pycache__\n", encoding="utf-8")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "cloud@example.invalid")
        self.git("config", "user.name", "Cloud")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "base" + TRAILER)
        self.git("clone", "-q", "--bare", ".", str(self.remote))
        self.git("remote", "add", "origin", str(self.remote))
        self.git("fetch", "-q", "origin")

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        result = _run(["git", *args], self.path, self.env)
        assert not check or result.returncode == 0, result.stderr
        return result

    def install(self) -> subprocess.CompletedProcess[str]:
        return _run(["bash", "scripts/cloud/install_hooks.sh"], self.path, self.env)

    def provide_python(self) -> None:
        """What ``setup.sh`` does last: ``.venv`` with the project's interpreter."""
        python = self.path / ".venv" / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
        python.chmod(0o755)

    def head(self) -> str:
        return self.git("rev-parse", "HEAD").stdout.strip()

    def remote_branches(self) -> str:
        return self.git("ls-remote", "--heads", str(self.remote)).stdout


@pytest.fixture
def clone(tmp_path: Path) -> Clone:
    clone = Clone(tmp_path)
    installed = clone.install()
    assert installed.returncode == 0, installed.stderr
    clone.provide_python()
    return clone


def test_a_clean_commit_passes_and_a_token_in_the_message_refuses(clone: Clone) -> None:
    clone.git("commit", "-q", "--allow-empty", "-m", "docs: clean" + TRAILER)
    before = clone.head()

    refused = clone.git("commit", "-q", "--allow-empty", "-m", f"docs: {TOKEN}" + TRAILER, check=False)

    assert refused.returncode != 0
    assert clone.head() == before
    assert "Credential token" in refused.stderr
    assert TOKEN not in refused.stderr


def test_a_push_refuses_a_message_that_skipped_the_commit_check(clone: Clone) -> None:
    clone.git("commit", "-q", "--allow-empty", "--no-verify", "-m", f"docs: {TOKEN}" + TRAILER)
    clone.git("commit", "-q", "--allow-empty", "-m", "docs: a clean commit on top" + TRAILER)

    refused = clone.git("push", "-q", "origin", "HEAD:refs/heads/claude/hidden", check=False)

    assert refused.returncode != 0
    assert "Credential token" in refused.stderr
    assert "claude/hidden" not in clone.remote_branches()


@pytest.mark.parametrize("tracked", ["claude/dropped", "main"])
def test_a_stale_tracking_ref_does_not_hide_a_message(clone: Clone, tracked: str) -> None:
    """Defect class: the clone still tracks a commit the remote has dropped, and the scan takes it for public."""
    clone.git("commit", "-q", "--allow-empty", "--no-verify", "-m", f"docs: {TOKEN}" + TRAILER)
    clone.git("update-ref", f"refs/remotes/origin/{tracked}", "HEAD")

    refused = clone.git("push", "-q", "origin", "HEAD:refs/heads/claude/again", check=False)

    assert refused.returncode != 0
    assert "Credential token" in refused.stderr
    assert "claude/again" not in clone.remote_branches()


def test_a_fetch_at_the_same_time_does_not_hide_a_message(clone: Clone, tmp_path: Path) -> None:
    """Defect class: the scan reads what it compares with from ``FETCH_HEAD``, which any other fetch overwrites."""
    clone.git("commit", "-q", "--allow-empty", "--no-verify", "-m", f"docs: {TOKEN}" + TRAILER)
    tools = tmp_path / "tools"
    tools.mkdir()
    # Another fetch ends right after each fetch of the scan and leaves the unpublished commit in FETCH_HEAD.
    (tools / "git").write_text(
        '#!/bin/sh\n/usr/bin/git "$@" || exit\n[ "$1" != fetch ] || /usr/bin/git rev-parse HEAD > .git/FETCH_HEAD\n',
        encoding="utf-8",
    )
    (tools / "git").chmod(0o755)
    update = f"refs/heads/x {clone.head()} refs/heads/claude/x {'0' * 40}"
    scan = 'echo "$1" | .venv/bin/python scripts/cloud/scan_messages.py --push "$2"'

    refused = _run(
        ["bash", "-c", scan, "scan", update, str(clone.remote)],
        clone.path,
        clone.env | {"PATH": f"{tools}:{clone.env['PATH']}"},
    )

    assert (clone.path / ".git" / "FETCH_HEAD").read_text(encoding="utf-8").strip() == clone.head()
    assert refused.returncode == 1
    assert "Credential token" in refused.stderr


def test_a_tag_is_refused(clone: Clone) -> None:
    """Defect class: the text of an annotated tag is published without a scan."""
    clone.git("tag", "-a", "note", "-m", f"docs: {TOKEN}")

    refused = clone.git("push", "-q", "origin", "refs/tags/note", check=False)

    assert refused.returncode != 0
    assert "branches only" in refused.stderr


def test_a_push_refuses_a_token_in_the_branch_name(clone: Clone) -> None:
    refused = clone.git("push", "-q", "origin", f"HEAD:refs/heads/claude/{TOKEN}", check=False)

    assert refused.returncode != 0
    assert "branch name" in refused.stderr
    assert TOKEN not in clone.remote_branches()


def test_a_push_with_nothing_new_succeeds(clone: Clone) -> None:
    """Defect class: Git runs the hook with empty input then, and a check that reads a line refuses the push."""
    clone.git("push", "-q", "origin", "HEAD:refs/heads/claude/clean")

    clone.git("push", "-q", "origin", "HEAD:refs/heads/claude/clean")


def test_a_setup_that_stopped_before_python_leaves_commits_refused(tmp_path: Path) -> None:
    clone = Clone(tmp_path)
    assert clone.install().returncode == 0  # setup.sh then failed: no .venv
    before = clone.head()

    refused = clone.git("commit", "-q", "--allow-empty", "-m", "docs: unchecked" + TRAILER, check=False)

    assert refused.returncode != 0
    assert clone.head() == before


def test_a_hooks_path_of_the_image_does_not_hide_the_checks(tmp_path: Path) -> None:
    """Defect class: a global ``core.hooksPath`` makes Git ignore the installed checks silently."""
    clone = Clone(tmp_path)
    clone.git("config", "--global", "core.hooksPath", str(tmp_path / "image-hooks"))
    assert clone.install().returncode == 0
    clone.provide_python()

    refused = clone.git("commit", "-q", "--allow-empty", "-m", f"docs: {TOKEN}" + TRAILER, check=False)

    assert refused.returncode != 0
    assert "Credential token" in refused.stderr


def test_an_interrupted_repeat_leaves_the_working_checks(clone: Clone, tmp_path: Path) -> None:
    """Defect class: a repeat empties a live hook before its replacement is ready, and Git runs the empty one."""
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "cat").write_text("#!/bin/sh\nkill -9 $PPID\n", encoding="utf-8")  # the installer dies as it writes
    (tools / "cat").chmod(0o755)
    hooks = clone.path / ".git" / "hooks"
    before = {name: (hooks / name).read_bytes() for name in HOOKS}
    env = clone.env | {"PATH": f"{tools}:{clone.env['PATH']}"}
    # The binding is the first file written; without it in the way the repeat reaches the hooks.
    for part in ("binding", "hooks"):
        script = (clone.path / "scripts/cloud/install_hooks.sh").read_text(encoding="utf-8")
        if part == "hooks":
            script = script.replace('put 600 "$home/host.v1.json"', "true")
        (clone.path / "scripts/cloud/repeat.sh").write_text(script, encoding="utf-8")

        assert _run(["bash", "scripts/cloud/repeat.sh"], clone.path, env).returncode != 0

        assert {name: (hooks / name).read_bytes() for name in HOOKS} == before
        assert all(os.access(hooks / name, os.X_OK) for name in HOOKS)
        refused = clone.git("commit", "-q", "--allow-empty", "-m", f"docs: {TOKEN}" + TRAILER, check=False)
        assert "Credential token" in refused.stderr


def test_the_installer_refuses_a_linked_worktree(tmp_path: Path) -> None:
    """Defect class: a worktree of a shared clone changes the hooks and settings of all the others."""
    clone = Clone(tmp_path)
    linked = tmp_path / "linked"
    clone.git("worktree", "add", "-q", "--detach", str(linked))

    refused = _run(["bash", "scripts/cloud/install_hooks.sh"], linked, clone.env)

    assert refused.returncode == 1
    assert "linked worktree" in refused.stderr
    assert not any((clone.path / ".git" / "hooks" / name).exists() for name in HOOKS)


def test_the_installer_does_not_switch_off_hooks_at_another_path(tmp_path: Path) -> None:
    """Defect class: the clone's ``core.hooksPath`` holds live hooks and the installer points Git away from them."""
    clone = Clone(tmp_path)
    live = tmp_path / "live-hooks"
    live.mkdir()
    (live / "post-merge").write_text("#!/bin/sh\n", encoding="utf-8")
    clone.git("config", "core.hooksPath", str(live))

    refused = clone.install()

    assert refused.returncode == 1
    assert "active hook" in refused.stderr
    assert clone.git("config", "core.hooksPath").stdout.strip() == str(live)
    assert not (Path(clone.env["HOME"]) / ".lu-cloud").exists()


@pytest.mark.parametrize("kind", ["file", "dangling link"])
def test_the_installer_leaves_the_hooks_of_our_own_hosts_alone(tmp_path: Path, kind: str) -> None:
    clone = Clone(tmp_path)
    foreign = clone.path / ".git" / "hooks" / "pre-push"
    if kind == "file":
        foreign.write_text("#!/bin/sh\n# generated by scripts/install_git_hooks.sh\n", encoding="utf-8")
    else:
        foreign.symlink_to(tmp_path / "absent")

    refused = clone.install()

    assert refused.returncode == 1
    assert "REFUSED" in refused.stderr
    assert foreign.is_symlink() if kind != "file" else "install_git_hooks.sh" in foreign.read_text(encoding="utf-8")
    assert not (foreign.parent / "pre-commit").exists()
    assert not (Path(clone.env["HOME"]) / ".lu-cloud").exists()
