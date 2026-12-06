"""Compile, certify and preview the A1 word cards of design v9 (word-card.v3)."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import ExitStack
from pathlib import Path

from .certify import certify
from .compiler import RECEIPT, RECORDS, ROOT, compile_pilot
from .examples import candidates
from .paradigm import is_clean
from .preview import render_page
from .sources import Refusal, SourceReaders


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.atlas.a1_v9",
        description=(
            "Compile the frozen A1 v9 pilot into word-card.v3 records, certify them by byte-identical replay, "
            "and render the owner preview.\n"
            "Use it for the v9 cards only; the v4 slice pipeline stays scripts/atlas/a1_word_cards.py."
        ),
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 certify\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 certify --write\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 preview --out /tmp/word-cards-v9.html\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 examples --card wc_43c2p3mmv5jh\n\n"
            "Outputs: certify --write rewrites registry/atlas/a1-v9/records.jsonl and receipt.json; certify alone "
            "writes nothing and compares; preview writes one HTML file; examples prints JSON candidates for the editorial "
            "pick (admission itself happens in certify). Stores are opened read-only.\n"
            "Exit codes: 0 success; 2 typed refusal (stderr `refused: <reason>`, e.g. committed_records_drift); "
            "argparse usage errors exit 2 too.\n"
            "Related: docs/atlas/word-cards/certification-spec-v9.md, docs/atlas/word-cards/design-v9.md, #13651."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    cert = sub.add_parser(
        "certify",
        help="compile twice from the stores, check the v9 invariants and compare with the committed records",
    )
    cert.add_argument(
        "--write",
        action="store_true",
        help="write records.jsonl and receipt.json instead of comparing (default: compare only)",
    )
    prev = sub.add_parser("preview", help="render the owner preview HTML from the committed records only")
    prev.add_argument("--out", required=True, type=Path, help="output HTML path, e.g. /tmp/word-cards-v9.html")
    ex = sub.add_parser(
        "examples",
        help="list admissible A1 textbook sentences for committed cards (input to the recorded example pick)",
    )
    ex.add_argument("--card", action="append", default=[], help="card ID to list (repeatable; default: every card)")
    ex.add_argument("--limit", type=int, default=12, help="candidates per card, shortest first (default: 12)")
    args = parser.parse_args(argv)
    try:
        if args.command == "certify":
            with ExitStack() as stack:
                readers = SourceReaders(ROOT, stack)
                receipt = certify(ROOT, readers, compile_pilot, write=args.write)
            print(
                json.dumps(
                    {
                        "count": receipt["count"],
                        "status": receipt["status"],
                        "records_sha256": receipt["records_sha256"],
                        "examples": receipt["examples"],
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        records = [json.loads(line) for line in (ROOT / RECORDS).read_text().split("\n") if line]
        if args.command == "examples":
            wanted = set(args.card)
            with ExitStack() as stack:
                readers = SourceReaders(ROOT, stack)
                for record in records:
                    if wanted and record["card_id"] not in wanted:
                        continue
                    entries = record["identity"]["vesum_entry_ids"]
                    # A withheld homonym card binds no VESUM entry: it has no forms to search for.
                    forms = {f["form"].lower() for e in entries for f in readers.entry_forms(e) if is_clean(f["tags"])}
                    found = candidates(readers, forms, limit=args.limit) if forms else []
                    print(
                        json.dumps(
                            {"card_id": record["card_id"], "headword": record["headword"], "candidates": found},
                            ensure_ascii=False,
                        )
                    )
            return 0
        receipt = json.loads((ROOT / RECEIPT).read_text())
        args.out.write_text(render_page(records, receipt))
        print(args.out)
        return 0
    except Refusal as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
