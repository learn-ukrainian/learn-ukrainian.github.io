"""The bug-rule ratchet must fail on a new site of every rule it claims to enforce."""

from __future__ import annotations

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
