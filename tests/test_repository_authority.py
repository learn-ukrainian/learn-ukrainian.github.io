"""The checkout and service identity that ``/api/orient`` reports."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from lu_machinery.api.repository_authority import build_repository_authority, cwd_role


def _git_env() -> dict[str, str]:
    return {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env=_git_env(), timeout=30,
    )
    return result.stdout.strip()


def _repo(path: Path, *, remote: str) -> Path:
    path.mkdir(parents=True)
    subprocess.run(
        ["git", "init", "-q", "-b", "main", str(path)],
        check=True,
        capture_output=True,
        text=True,
        env=_git_env(), timeout=30,
    )
    _git(path, "config", "user.email", "test@example.com")
    _git(path, "config", "user.name", "Test")
    _git(path, "remote", "add", "origin", remote)
    (path / "tracked.txt").write_text(path.name, encoding="utf-8")
    _git(path, "add", "tracked.txt")
    _git(path, "commit", "-q", "-m", "init")
    return path


def test_repository_authority_distinguishes_primary_checkout_from_development_code(tmp_path: Path) -> None:
    data = _repo(
        tmp_path / "data",
        remote="https://secret-token@github.com/learn-ukrainian/learn-ukrainian.github.io.git",
    )
    code = _repo(
        tmp_path / "code",
        remote="https://github.com/learn-ukrainian/learn-ukrainian.github.io.git",
    )

    authority = build_repository_authority(project_root=code, live_repo_root=data)

    assert authority["repository"] == "learn-ukrainian/learn-ukrainian.github.io"
    assert "secret-token" not in json.dumps(authority)
    assert authority["primary_checkout"] == {
        "role": "live_primary",
        "head_sha": _git(data, "rev-parse", "HEAD"),
        "dirty_count": 0,
    }
    assert authority["cwd_role"] == "primary"
    assert "data_checkout" not in authority
    assert authority["service_code"]["mode"] == "development"
    assert authority["service_code"]["commit_sha"] == _git(code, "rev-parse", "HEAD")


def test_repository_authority_reads_immutable_release_manifest(tmp_path: Path) -> None:
    data = _repo(
        tmp_path / "data",
        remote="git@github.com:learn-ukrainian/learn-ukrainian.github.io.git",
    )
    release_sha = "e" * 40
    release = tmp_path / ".runtime/api/releases" / release_sha
    release.mkdir(parents=True)
    (release / ".release-manifest.json").write_text(
        json.dumps({"sha": release_sha, "file_count": 1, "tree_sha256": "f" * 64}),
        encoding="utf-8",
    )

    authority = build_repository_authority(project_root=release, live_repo_root=data)

    assert authority["service_code"] == {
        "mode": "release",
        "commit_sha": release_sha,
        "tree_sha256": "f" * 64,
    }


def test_repository_authority_classifies_checkout_roles_by_structure(tmp_path: Path) -> None:
    primary = _repo(
        tmp_path / "repo",
        remote="https://github.com/learn-ukrainian/learn-ukrainian.github.io.git",
    )
    dispatch = primary / ".worktrees" / "dispatch" / "codex" / "task"
    linked = tmp_path / "linked"
    other = primary / ".worktrees" / "legacy"
    _git(primary, "worktree", "add", "-q", "-b", "codex/task", str(dispatch))
    _git(primary, "worktree", "add", "-q", "-b", "linked", str(linked))
    _git(primary, "worktree", "add", "-q", "-b", "legacy", str(other))

    cases = (
        (primary, "live_primary", "primary"),
        (dispatch, "dispatch_worktree", "worktree"),
        (linked, "linked_worktree", "worktree"),
        # The guardrail calls every registered non-dispatch worktree
        # ``other_worktree``; the public authority vocabulary stays
        # ``linked_worktree`` for compatibility.
        (other, "linked_worktree", "worktree"),
    )
    for checkout, expected_role, expected_cwd_role in cases:
        authority = build_repository_authority(project_root=checkout, live_repo_root=checkout)
        assert authority["primary_checkout"]["role"] == expected_role
        assert authority["cwd_role"] == expected_cwd_role
    assert cwd_role(tmp_path / "other") == "other"
