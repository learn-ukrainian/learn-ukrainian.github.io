#!/usr/bin/env python3
"""Fail on a new site of a bug-oriented lint rule; old sites are frozen and may only shrink.

The census, the comparison and the shrink check are the installed machinery ratchet
(``lu_machinery.lint.ruff_ratchet``). This file only picks the rules: each one names a
real defect it would have caught in this repository, and a rule without one stays out.

Usage:
    .venv/bin/python scripts/audit/bug_rule_ratchet.py                    # whole tree, as CI
    .venv/bin/python scripts/audit/bug_rule_ratchet.py scripts/a.py       # these files, as pre-commit
    .venv/bin/python scripts/audit/bug_rule_ratchet.py --write-baseline   # after fixing old sites

Exit codes:
    0 = every site is in the baseline, or the baseline was pruned
    1 = a new site, a fixed site still in the baseline, a grown baseline, or Ruff did not run
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from lu_machinery.lint import ruff_ratchet

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path("scripts/audit/bug_rule_baseline.json")
TREES = ("scripts", "tests", "agents_extensions")

# Rule -> what to do about a new site. Add a rule only with the defect it would have caught.
RULES = {
    # #8597: `except Exception: return []` made a failed process probe look like dead batch jobs.
    "BLE001": "catch the exceptions you expect, or log with logger.exception",
    # batch_gemini_runner writes `datetime.now().isoformat() + "Z"`: local time labelled as UTC.
    "DTZ005": "use datetime.now(UTC)",
    # #8609: a JSON list in an enum field raised TypeError, a 500 instead of the typed 400.
    "LU001": "check isinstance(value, str) before testing membership in a set or dict",
    # #3226: a hook guard read a failed `gh` call as "no failing checks" and let the command through.
    "PLW1510": "pass check=True, or check=False and read returncode",
}


def census(root: Path, targets: list[str]) -> list[ruff_ratchet.RuffFinding]:
    ruff_bin, error = ruff_ratchet.resolve_ruff_bin()
    if ruff_bin is None:
        raise RuntimeError(error)
    findings, fatal = ruff_ratchet.collect(root, ruff_bin, targets)
    if fatal:
        raise RuntimeError("\n".join(fatal))
    return [finding for finding in findings if finding.code in RULES]


def write_baseline(root: Path, baseline: Path, current: list[ruff_ratchet.RuffFinding]) -> list[str]:
    """Freeze the first census, or drop fixed sites from an existing baseline."""
    if baseline.exists():
        known = set(ruff_ratchet.load_entries(baseline))
        if new := [finding for finding in current if finding not in known]:
            return ruff_ratchet.compare(new, [])
    if refused := ruff_ratchet.shrink_violations(root, baseline, current):
        return refused
    payload = {
        "schema": ruff_ratchet.SCHEMA,
        "local_rules": sorted(ruff_ratchet.LOCAL_RULES),
        "entries": [asdict(finding) for finding in current],
    }
    # Sorted keys keep the rule code, not a function name, beside each hash: the secret scan
    # reads a hash next to a word such as "phrase" as an access token.
    baseline.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", help="check only these Python files (default: the whole tree)")
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT, help="checkout to read")
    parser.add_argument("--write-baseline", action="store_true", help="drop fixed sites from the baseline")
    args = parser.parse_args(argv)
    if args.write_baseline and args.files:
        parser.error("--write-baseline reads the whole tree")

    root = args.root.resolve()
    baseline = root / BASELINE
    # A staged baseline on its own names no Python file, so the whole tree is read.
    files = [name for name in args.files if name.endswith(".py")]
    targets = files or [tree for tree in TREES if (root / tree).is_dir()]
    try:
        current = census(root, targets)
        if args.write_baseline:
            problems = write_baseline(root, baseline, current)
        else:
            entries = ruff_ratchet.load_entries(baseline)
            scope = [entry for entry in entries if entry.path in files] if files else entries
            # The library's stale-row text names its own prune command; ours is printed below.
            problems = [text.split("; run ")[0] for text in ruff_ratchet.compare(current, scope)]
            problems += ruff_ratchet.shrink_violations(root, baseline, entries)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"bug-rule ratchet could not run: {exc}", file=sys.stderr)
        return 1
    if problems:
        print("\n".join(problems), file=sys.stderr)
        for code, advice in RULES.items():
            if any(f": new {code} in " in problem for problem in problems):
                print(f"{code}: {advice}", file=sys.stderr)
        print("Fixed an old site? Run: python scripts/audit/bug_rule_ratchet.py --write-baseline", file=sys.stderr)
        return 1
    print(f"OK: {len(current)} known sites, none new")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
