"""Compile, certify and preview the A1 v5 word-card pilot.

Examples:
  .venv/bin/python -m scripts.atlas.a1_v5 build
  .venv/bin/python -m scripts.atlas.a1_v5 certify
  .venv/bin/python -m scripts.atlas.a1_v5 preview --site-output /tmp/a1-v5-preview

build      compile the frozen pilot from the read-only Sources and VESUM stores and write
           registry/atlas/a1-v5/records.jsonl and ledger.jsonl.
certify    replay the compile twice, require byte-identical output equal to the committed
           records, re-derive the checkable facts and write registry/atlas/a1-v5/receipt.json
           (--check compares instead of writing).
preview    render the internal A1 preview from the committed records into a host-only directory.

Exit codes: 0 success; 1 refused input or evidence; 2 usage error.
Related: #13651, docs/atlas/word-cards/certification-spec-v5.md
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from contextlib import ExitStack
from pathlib import Path

from scripts.atlas.a1_v5 import compiler as c


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m scripts.atlas.a1_v5", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="Compile the pilot records and ledger")
    certify_parser = sub.add_parser("certify", help="Replay and certify the committed records")
    certify_parser.add_argument("--check", action="store_true",
                                help="Compare with the committed receipt instead of writing it (default: off)")
    preview_parser = sub.add_parser("preview", help="Render the internal A1 preview from the records")
    preview_parser.add_argument("--site-output", type=Path, required=True,
                                help="Host-only output directory outside every checkout, e.g. /tmp/a1-v5")
    args = parser.parse_args(argv)
    root = c.ROOT
    try:
        if args.command == "preview":
            from scripts.atlas import word_card_assembly as assembly
            from scripts.atlas.a1_v5.preview import render_site

            records = [c.json.loads(line) for line in (root / c.RECORDS).read_text(encoding="utf-8").splitlines()]
            pages = render_site(records)
            targets = [args.site_output / name for name in pages]
            assembly.require_host_only([args.site_output, *targets])
            args.site_output.mkdir(parents=True, exist_ok=True)
            for name, html in pages.items():
                (args.site_output / name).write_text(html, encoding="utf-8")
            print(c.json.dumps({"pages": len(pages), "records": len(records),
                                "digests": {name: c.text_sha256(html) for name, html in sorted(pages.items())}},
                               sort_keys=True))
            return 0
        from scripts.atlas.a1_v5.sources import SourceReaders

        with ExitStack() as stack:
            readers = SourceReaders(root, stack)
            if args.command == "build":
                records, ledger = c.compile_pilot(root, readers)
                (root / c.RECORDS).write_bytes(c.jsonl(records))
                (root / c.LEDGER).write_bytes(c.jsonl(ledger))
                print(c.json.dumps({"records": len(records), "ledger": len(ledger),
                                    "records_sha256": c.file_sha256(root / c.RECORDS)}, sort_keys=True))
                return 0
            from scripts.atlas.a1_v5.certify import certify

            receipt = certify(root, readers)
            data = c.json.dumps(receipt, ensure_ascii=False, sort_keys=True, indent=1).encode() + b"\n"
            if args.check:
                c.require((root / c.RECEIPT).read_bytes() == data, "stale_receipt")
            else:
                (root / c.RECEIPT).write_bytes(data)
            print(c.json.dumps({"receipt_sha256": c.text_sha256(data.decode()),
                                "records_sha256": receipt["records_sha256"]}, sort_keys=True))
            return 0
    except (c.Refusal, OSError, KeyError, ValueError, sqlite3.Error) as error:
        reason = str(error) if isinstance(error, c.Refusal) else f"{type(error).__name__}: {error}"
        print("A1 v5 refused: " + reason, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
