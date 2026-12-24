"""The gitleaks commit hook finds secrets with the repository's own .gitleaks.toml.

Defect class: a gitleaks config file replaces the built-in rules, so one that neither extends them nor brings its
own has no rule, and the hook reports "Passed" for every secret. That was so from 2026-03-27 to 2026-12-24.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

CONFIG = Path(__file__).resolve().parents[2] / ".gitleaks.toml"
# Built here, so this file holds no token itself. Mixed enough for the scanner's entropy limits.
TOKEN = "ghp_" + "aB3dE6gH9jK2" + "mN5pQ8sT1vW4" + "xY7zC0fL6rU3"
HASH_LINE = 'api_key = "' + "9f3b7c1e5a8d" + "2046bfe1739c" + 'a58d60e4"\n'


def _gitleaks() -> str | None:
    """The scanner on PATH, else the one pre-commit built for the hook."""
    store = Path(os.environ.get("PRE_COMMIT_HOME") or Path.home() / ".cache" / "pre-commit")
    built = sorted(store.glob("repo*/golangenv-*/bin/gitleaks"))
    return shutil.which("gitleaks") or (str(built[0]) if built else None)


GITLEAKS = _gitleaks()


def _scan(repo: Path, name: str, text: str) -> subprocess.CompletedProcess[str]:
    """What the hook runs, on one staged file."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT")}
    env["PATH"] = "/usr/bin:/bin"

    def run(*argv: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(argv, cwd=repo, env=env, capture_output=True, check=False, text=True, timeout=60)

    repo.mkdir()
    assert run("git", "init", "-q").returncode == 0
    shutil.copy2(CONFIG, repo / CONFIG.name)
    path = repo / name
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8")
    assert run("git", "add", name).returncode == 0
    assert GITLEAKS is not None
    return run(GITLEAKS, "git", "--pre-commit", "--redact", "--staged", "--verbose")


def test_the_config_gives_the_scanner_rules() -> None:
    """Runs everywhere, also where the scanner is not installed."""
    config = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    detecting = [rule for rule in config.get("rules", []) if rule.get("regex") or rule.get("path")]

    assert config.get("extend", {}).get("useDefault") is True or detecting


@pytest.mark.skipif(GITLEAKS is None, reason="gitleaks is not installed")
def test_a_staged_token_is_refused(tmp_path: Path) -> None:
    result = _scan(tmp_path / "repo", "docs/note.md", f"token = {TOKEN}\n")

    assert result.returncode == 1, result.stderr
    assert "github-pat" in result.stdout
    assert TOKEN not in result.stdout + result.stderr


@pytest.mark.skipif(GITLEAKS is None, reason="gitleaks is not installed")
def test_only_hash_registers_escape_the_vendorless_key_rule(tmp_path: Path) -> None:
    """Defect class: the exemption is missing, reaches other folders, or silences other rules as well."""
    assert _scan(tmp_path / "register", "registry/hashes.toml", HASH_LINE).returncode == 0
    assert _scan(tmp_path / "script", "scripts/settings.py", HASH_LINE).returncode == 1
    assert _scan(tmp_path / "token", "registry/hashes.toml", f"token = {TOKEN}\n").returncode == 1
