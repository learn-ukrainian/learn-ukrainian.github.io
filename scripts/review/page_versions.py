"""Public page editions. Keep the index outside the sources read by the teacher."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from scripts.review.teacher_read import A1_LESSONS_DIR_REL, ROOT, public_pages, story_source_path

INDEX = Path("site/page-versions")
PAGE = re.compile(r"(?:(?:bio|hist)/[a-z0-9]+(?:-[a-z0-9]+)*|a1/lesson-[0-9]{2,})")


def pages(root: Path) -> list[str]:
    return [p for p in public_pages(root) if p != "a1/index"]


def inputs(root: Path, page: str) -> list[Path]:
    """The page's own files, including both picture sizes and the actual recordings."""
    if not PAGE.fullmatch(page):
        raise ValueError(f"invalid page name {page!r}")
    if page.startswith("a1/"):
        slug = page.split("/")[1]
        directories = [root / A1_LESSONS_DIR_REL / slug, root / "site/public/audio" / page]
    else:
        directories = [story_source_path(page, root).parent]
    files = []
    for directory in directories:
        if directory.is_symlink() or not directory.resolve().is_relative_to(root.resolve()):
            raise ValueError("linked page directory")
        for path in directory.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"linked page input {path.name}")
            if path.is_file():
                files.append(path.relative_to(root))
    return sorted(files)


def fingerprint(root: Path, page: str) -> str:
    """Bind the page key and sorted file names to the SHA-256 of each file."""
    hashes = {}
    for path in inputs(root, page):
        with (root / path).open("rb") as stream:
            hashes[path.as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    if not hashes:
        raise ValueError("no page inputs")
    return hashlib.sha256(json.dumps([page, hashes], separators=(",", ":")).encode()).hexdigest()


def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def selected(raw: bytes, page: str) -> dict[str, str]:
    record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(record, dict) or set(record) != {"schema", "page", "selected", "kept"}:
        raise ValueError("invalid version record fields")
    if record["schema"] != "page-versions.v1" or record["page"] != page:
        raise ValueError("wrong schema or page")
    if record["kept"] != []:
        raise ValueError("unverified kept edition")
    row = record["selected"]
    if (
        not isinstance(row, dict)
        or set(row) != {"version", "date", "change", "sha256"}
        or not all(isinstance(value, str) for value in row.values())
    ):
        raise ValueError("invalid selected edition fields")
    if row["version"] != "0.9":
        raise ValueError("a release needs all publication proofs")
    date = dt.date.fromisoformat(row["date"])
    if date.isoformat() != row["date"] or date > dt.datetime.now(dt.UTC).date():
        raise ValueError("expected an ISO date no later than today")
    if (
        not row["change"].isprintable()
        or not re.fullmatch(r"[^.!?<>\r\n]{1,199}[.!?]", row["change"])
        or row["change"] != row["change"].strip()
    ):
        raise ValueError("describe the change in one plain sentence")
    if not re.fullmatch(r"[a-f0-9]{64}", row["sha256"]):
        raise ValueError("invalid sha256")
    return row


def check(root: Path, base_ref: str | None = None) -> tuple[list[str], int]:
    """Collect per-page errors so a missing index cannot hide another page."""
    public = pages(root)
    if not public:
        return ["no public pages found; check the site source checkout"], 0
    previous = set()
    if base_ref:
        tree = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", "--end-of-options", base_ref, "--", str(INDEX)],
            cwd=root,
            timeout=30,
            text=True,
        )
        previous = set(tree.splitlines())
    faults = []
    for page in public:
        path = INDEX / page / "index.json"
        try:
            if not PAGE.fullmatch(page):
                raise ValueError("invalid page name")
            file = root / path
            if file.resolve() != root.resolve() / path:
                raise ValueError("linked version record")
            if not file.is_file():
                raise ValueError(f"missing version record {path}")
            edition = selected(file.read_bytes(), page)
            if edition["sha256"] != fingerprint(root, page):
                raise ValueError("stale version record: page inputs changed")
            if path.as_posix() in previous:
                raw = subprocess.check_output(["git", "show", f"{base_ref}:{path}"], cwd=root, timeout=30)
                old = selected(raw, page)
                if old["sha256"] != edition["sha256"] and (
                    old["date"] > edition["date"]
                    or old["change"] == edition["change"]
                    or (
                        old["date"] == edition["date"] and edition["date"] != dt.datetime.now(dt.UTC).date().isoformat()
                    )
                ):
                    raise ValueError("update the date and change sentence for this correction")
        except (ValueError, OSError) as exc:
            faults.append(f"{page}: {exc}")
    return faults, len(public)


def draft(root: Path, page: str, change: str) -> str:
    """Prepare an initial record or a correction, never a release."""
    if page not in pages(root):
        raise ValueError(f"{page}: not a public life or lesson")
    path = root / INDEX / page / "index.json"
    if path.exists():
        selected(path.read_bytes(), page)
    edition = {
        "version": "0.9",
        "date": dt.datetime.now(dt.UTC).date().isoformat(),
        "change": change,
        "sha256": fingerprint(root, page),
    }
    record = {"schema": "page-versions.v1", "page": page, "selected": edition, "kept": []}
    text = json.dumps(record, ensure_ascii=False, indent=2)
    selected(text.encode(), page)
    return text


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check the version of every public life, history lesson and new A1 lesson.\n"
        "Run before publishing from a complete checkout. This does not grant release status.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Example:
  .venv/bin/python -m scripts.review.page_versions --base-ref origin/main
  .venv/bin/python -m scripts.review.page_versions --draft a1/lesson-01 "We corrected the map."
Outputs: counts and per-page errors, or one draft JSON record on stdout. No writes.
Exit codes: 0 all valid, 1 invalid records, 2 unreadable source or base.
Related: scripts.review.teacher_read, #14750""",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--draft",
        nargs=2,
        metavar=("PAGE", "SENTENCE"),
        help="Print a 0.9 record for a public page and change sentence (e.g. a1/lesson-01, default: check all).",
    )
    mode.add_argument(
        "--base-ref", help="Compare corrections against this Git revision (e.g. origin/main, default: no comparison)."
    )
    args = parser.parse_args()
    try:
        if args.draft:
            print(draft(ROOT, *args.draft))
            return 0
        faults, count = check(ROOT, args.base_ref)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"page versions: cannot read sources or base ({exc})", file=sys.stderr)
        return 2
    for fault in faults:
        print(fault, file=sys.stderr)
    print(f"page versions: {count} public, {len(faults)} errors")
    return int(bool(faults))


if __name__ == "__main__":
    raise SystemExit(main())
