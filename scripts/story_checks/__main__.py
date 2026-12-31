"""Check the Ukrainian of the lives and history lessons against the dictionaries.

Run it with --receipts after every change of a text, before you ask for a review. CI runs it without --receipts.
It does not judge facts, meaning or style, and it leaves out quotations and names.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from scripts.lexicon.source_heteronyms import LookupUnavailable, Sources
from scripts.review.page_versions import is_text_repaired
from scripts.story_checks.check import ACCEPT, Fault, ask_dictionaries, doubts, page_faults
from scripts.story_checks.page import ROOT, page_names, read_page

RECEIPTS = "site/src/data/language-checks"


def _receipt(path: Path) -> dict[str, Any] | None:
    try:
        receipt: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return receipt
    except FileNotFoundError, ValueError:  # ValueError: the last run was stopped while it wrote
        return None


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.story_checks",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.story_checks\n"
        "  .venv/bin/python -m scripts.story_checks bio/ivan-franko --receipts\n"
        "Outputs: one line for each fault on stdout (file, line, place, fault, what to do). With --receipts it asks the\n"
        f"Sources server on this machine about new or changed text, writes {RECEIPTS}/<page>.json and also\n"
        "lists words that a person should look at.\n"
        "Exit codes: 0 no fault, 1 at least one fault, 2 wrong use or no Sources server.\n"
        "Related: docs/runbooks/language-checks.md, issue #14219",
    )
    parser.add_argument(
        "page", nargs="*", help="bio/<slug> or hist/<slug>, hidden or public; without one, every public page is checked"
    )
    parser.add_argument(
        "--receipts", action="store_true", help="renew missing and old receipts (default: only compare)"
    )
    args = parser.parse_args(argv)
    names = page_names(root)
    if unknown := set(args.page) - set(names):
        print(f"story_checks: no page {', '.join(sorted(unknown))}", file=sys.stderr)
        return 2
    pages = [read_page(name, root) for name in args.page or names]
    if not args.page:
        pages = [page for page in pages if page.published]
    accepted = json.loads((root / RECEIPTS / "accepted.json").read_text(encoding="utf-8"))
    ask = Sources().call
    faults: list[Fault] = []
    for page in pages:
        path = root / RECEIPTS / f"{page.name}.json"
        receipt = _receipt(path)
        try:
            if receipt and receipt["sha256"] != page.digest() and is_text_repaired(root, page.name):
                # A text repair leaves the first receipt as it is. The answers for the new text stand beside it.
                path = root / RECEIPTS / "text-repairs" / f"{page.name}.json"
                receipt = _receipt(path)
        except ValueError as error:
            faults.append(Fault(page, "text repair receipt", str(error)))
            continue
        if args.receipts and (not receipt or receipt["sha256"] != page.digest()):
            try:
                receipt = ask_dictionaries(page, ask)
                for doubt in doubts(page, receipt, accepted, ask):
                    print(f"look at: {doubt}")
            except (LookupUnavailable, ValueError, KeyError, TypeError) as error:  # also an answer of another shape
                print(f"story_checks: {page.name}: {error!r}", file=sys.stderr)
                return 2
            path.parent.mkdir(parents=True, exist_ok=True)
            text = json.dumps(receipt, ensure_ascii=False, indent=1)
            text = re.sub(r"[\[{][^][{}]+[]}]", lambda row: " ".join(row[0].split()), text)  # one line for each word
            path.write_text(text + "\n", encoding="utf-8")
        faults += page_faults(page, receipt, accepted)
    for fault in faults:
        print(fault)
    if faults:
        print(ACCEPT)
    print(f"{len(faults)} fault(s) on {len(pages)} page(s)")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
