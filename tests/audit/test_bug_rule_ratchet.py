"""The bug-rule ratchet must fail on a new site of every rule it claims to enforce."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.audit import bug_rule_ratchet as ratchet

PLANTED = {
    "BLE001": "def probe():\n    try:\n        return open_it()\n    except Exception:\n        return []\n",
    "DTZ005": "from datetime import datetime\n\nstamp = datetime.now().isoformat() + 'Z'\n",
    "LU001": "KNOWN = frozenset({'a'})\n\n\ndef check(row):\n    mode = row.get('mode')\n    return mode in KNOWN\n",
    "PLW1510": "import subprocess\n\nout = subprocess.run(['gh'], capture_output=True, timeout=5)\n",
}


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    (tmp_path / "scripts" / "audit").mkdir(parents=True)
    (tmp_path / "scripts" / "old.py").write_text(PLANTED["BLE001"], encoding="utf-8")
    assert ratchet.main(["--root", str(tmp_path), "--write-baseline"]) == 0
    return tmp_path


@pytest.mark.parametrize("code", sorted(ratchet.RULES))
def test_new_site_of_each_rule_fails_whole_tree_and_staged_file(tree: Path, code: str, capsys) -> None:
    """Defect class: a rule listed here but dropped by the installed release's selection."""
    assert ratchet.main(["--root", str(tree)]) == 0
    (tree / "scripts" / "new.py").write_text(PLANTED[code], encoding="utf-8")
    capsys.readouterr()
    assert ratchet.main(["--root", str(tree)]) == 1
    assert f"scripts/new.py: new {code} in " in capsys.readouterr().err
    assert ratchet.main(["--root", str(tree), "scripts/new.py"]) == 1
    assert ratchet.main(["--root", str(tree), "scripts/old.py"]) == 0


def test_baseline_only_shrinks(tree: Path) -> None:
    """Defect class: --write-baseline absorbing a new site, or a fixed site keeping its free slot."""
    baseline = tree / ratchet.BASELINE
    new = tree / "scripts" / "new.py"
    new.write_text(PLANTED["DTZ005"], encoding="utf-8")
    before = baseline.read_bytes()
    assert ratchet.main(["--root", str(tree), "--write-baseline"]) == 1
    assert baseline.read_bytes() == before

    new.unlink()
    (tree / "scripts" / "old.py").write_text("", encoding="utf-8")
    assert ratchet.main(["--root", str(tree)]) == 1
    assert ratchet.main(["--root", str(tree), "--write-baseline"]) == 0
    assert ratchet.ruff_ratchet.load_entries(baseline) == []


def run_checks(root: Path, *, local: bool) -> subprocess.CompletedProcess[str]:
    """Real Bash, ESLint and suppression data. Keep unrelated Python jobs out of this fixture."""
    scratch = root / "temp"
    scratch.mkdir()
    env = {"PATH": os.environ["PATH"], "TMPDIR": str(scratch)}
    if not local:
        env["RUNNER_TEMP"] = str(scratch)
    return subprocess.run(
        ["bash", "scripts/ci/checks.sh"], cwd=root, env=env, capture_output=True, text=True, timeout=30, check=False
    )


@pytest.fixture
def checks_tree(tmp_path: Path) -> Path:
    root = ratchet.PROJECT_ROOT
    for folder in ("site", "packages", "scripts", "pocketbase", "tests"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "clean.js").write_text("export {};\n", encoding="utf-8")
    (tmp_path / "node_modules").symlink_to(root / "node_modules", target_is_directory=True)
    (tmp_path / ".venv/bin").mkdir(parents=True)
    (tmp_path / ".venv/bin/python").symlink_to(shutil.which("true"))
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/lesson-schema.yaml").touch()
    ci = tmp_path / "scripts/ci"
    ci.mkdir()
    shutil.copyfile(root / "scripts/ci/checks.sh", ci / "checks.sh")
    (ci / "eslint-bug-rules.mjs").write_text(
        'export default [{rules: {"no-unused-vars": "error"}}];\n', encoding="utf-8"
    )
    (ci / "eslint-suppressions.json").write_text(
        '{"site/old file.js":{"no-unused-vars":{"count":1}}}', encoding="utf-8"
    )
    (tmp_path / "site/old file.js").write_text("const unused = 1;\n", encoding="utf-8")

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args],
            cwd=tmp_path,
            env={"PATH": os.environ["PATH"]},
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout.strip()

    git("init", "--quiet")
    git("add", "scripts/ci/eslint-suppressions.json")
    git("update-ref", "refs/remotes/origin/main", git("write-tree"))
    return tmp_path


def test_local_checks_finish_without_runner_temp_or_leftover_logs(checks_tree: Path) -> None:
    result = run_checks(checks_tree, local=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not list((checks_tree / "temp").iterdir())


@pytest.mark.parametrize("local", [False, True])
def test_deleted_file_cannot_keep_eslint_suppressions(checks_tree: Path, local: bool) -> None:
    (checks_tree / "site/old file.js").unlink()
    result = run_checks(checks_tree, local=local)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "site/old file.js" in result.stdout
    if local:
        assert not list((checks_tree / "temp").iterdir())
    else:
        assert (checks_tree / "temp/checks-beside").is_dir()
