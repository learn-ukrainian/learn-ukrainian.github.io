#!/usr/bin/env python3
"""Build a verified VESUM shadow database or report source changes since its pin.

Use the local compressed expansion from the VESUM rebuild guide. This command
never activates the result or executes code from the upstream comparison tree.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def upstream_changes(repo: Path, pinned: str) -> dict[str, str | int]:
    """Compare multisets of .lst entries. Keep file context, duplicates and inline markers."""
    if not re.fullmatch("[0-9a-f]{40}", pinned):
        raise ValueError("Expected the locked full dict_uk commit ID")

    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(repo), *args], encoding="utf-8", timeout=30)

    def entries(commit: str) -> Counter[tuple[str, str]]:
        result: Counter[tuple[str, str]] = Counter()
        for name in git("ls-tree", "-z", "--name-only", f"{commit}:data/dict").split("\0"):
            if not name.endswith(".lst"):
                continue
            parts: list[str] = []
            for line in git("show", f"{commit}:data/dict/{name}").splitlines():
                content = " ".join(line.split())
                if not content or content.startswith("#"):
                    continue
                parts.append(content)
                if not content.partition("#")[0].rstrip().endswith("\\"):
                    result[name, " ".join(parts)] += 1
                    parts.clear()
            if parts:
                raise ValueError(f"Unfinished dictionary entry in {name}")
        if not result:
            raise ValueError("Empty upstream dictionary")
        return result

    master = git("rev-parse", "--verify", "refs/heads/master^{commit}").strip()
    before = entries(pinned)
    after = before if master == pinned else entries(master)
    return {"pinned": pinned, "master": master, "added": (after - before).total(), "removed": (before - after).total()}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python scripts/rag/build_vesum_shadow.py --asset dict_corp_vis.txt.bz2 \\
    --output shadow.db --fixture-manifest fixtures.json
  .venv/bin/python scripts/rag/build_vesum_shadow.py --check-upstream dict_uk.git

Outputs: shadow SQLite file, fixture JSON and summary, or a read-only source comparison.
Exit codes: 0 on success, nonzero on invalid arguments, missing data or failed verification.
Related: docs/projects/vesum/source-build.md (#15219).""",
    )
    parser.add_argument("--output", type=Path, help="New shadow SQLite path, e.g. shadow.db (required for builds)")
    parser.add_argument(
        "--fixture-manifest", type=Path, help="Fixture JSON path, e.g. fixtures.json (required for builds)"
    )
    parser.add_argument(
        "--lock",
        default=PROJECT_ROOT / "scripts/config/vesum_source.lock.json",
        type=Path,
        help="Source lock JSON (default: scripts/config/vesum_source.lock.json)",
    )
    parser.add_argument("--asset", type=Path, help="Local dict_corp_vis.txt.bz2 (required for source builds)")
    parser.add_argument("--cache-dir", type=Path, help="Legacy release download directory (default: data/vesum)")
    parser.add_argument(
        "--check-upstream",
        type=Path,
        metavar="REPO",
        help="Compare the pin to master in a fresh dict_uk clone instead of building (default: build)",
    )
    args = parser.parse_args()
    if args.check_upstream is not None:
        if any((args.output, args.fixture_manifest, args.asset, args.cache_dir)):
            parser.error("--check-upstream cannot be combined with build options")
        pin = json.loads(args.lock.read_text(encoding="utf-8"))["release_asset"]["upstream_commit"]
        delta = upstream_changes(args.check_upstream, pin)
        print(
            f"VESUM [`{pin}` → `{delta['master']}`](https://github.com/brown-uk/dict_uk/compare/"
            f"{pin}...{delta['master']}) · source entries +{delta['added']} / −{delta['removed']} "
            "(edits count on both sides, before affix expansion)."
        )
        return
    if not args.output or not args.fixture_manifest:
        parser.error("builds require --output and --fixture-manifest")

    from scripts.rag.vesum_reingest import build_from_lock

    summary = build_from_lock(
        args.lock,
        args.output,
        args.fixture_manifest,
        asset_path=args.asset,
        cache_dir=args.cache_dir,
    )
    print(json.dumps(summary.as_lock_expected(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
