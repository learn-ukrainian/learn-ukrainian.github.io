"""Compile, certify, decide, build and preview the A1 word cards of design v9 (word-card.v3)."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import ExitStack
from pathlib import Path

from scripts.curriculum.evidence.lock import atomic_write

from .build import build_course, parse_lesson_spec
from .decisions import DECISIONS_DIR, decide, validate_attestation
from .paradigm import is_clean
from .preview import render_page
from .site_export import SITE_CARDS_FILE, export_site_cards
from .sources import Refusal, SourceReaders
from .words import ROOT, WORDS_FILE, write_word_list

REGISTRY = "registry/atlas/a1-v9"
RECORDS = f"{REGISTRY}/records.jsonl"
RECEIPT = f"{REGISTRY}/receipt.json"


def _load_lessons_map(root: Path) -> dict[str, int | None]:
    path = root / WORDS_FILE
    if not path.exists():
        return {}
    doc = json.loads(path.read_text())
    return {row["card_id"]: row.get("lesson") for row in doc.get("rows") or [] if row.get("card_id")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.atlas.a1_v9",
        description=(
            "Build, decide, certify and preview A1 v9 word cards (word-card.v3).\n"
            "Use it for the v9 cards only; the v4 slice pipeline stays scripts/atlas/a1_word_cards.py."
        ),
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 words\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 words --check\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 build --out $TMPDIR/a1-v9-build\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 build --out $TMPDIR/a1-v9-l1-8 --lessons 1-8\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 decide --picks picks.json --review review.json "
            "--picked-by-model MODEL --approved-by-model MODEL --picks-sha256 SHA256 "
            f"--out {DECISIONS_DIR}/batch.json\n"
            f"  .venv/bin/python -m scripts.atlas.a1_v9 site-export --out {SITE_CARDS_FILE}\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 site-export --out $TMPDIR/a1/cards.json "
            "--idioms data/datasets/word-cards/builds/ulif-idioms/ulif_idioms.json\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 certify\n"
            "  .venv/bin/python -m scripts.atlas.a1_v9 preview --out $TMPDIR/word-cards-v9.html\n\n"
            "Outputs: words writes registry/atlas/a1-v9/words.json; build writes cards.jsonl, waiting.jsonl, "
            "summary.json and index.html; decide writes one a1-v9-decisions.v1 file; certify compares (or with "
            "--write rewrites) the 38 pilot records; preview writes one HTML file from the committed records. "
            "Stores are opened read-only.\n"
            "Exit codes: 0 success; 2 typed refusal (stderr `refused: <reason>`); argparse usage errors exit 2.\n"
            "Related: docs/atlas/word-cards/certification-spec-v9.md, docs/atlas/word-cards/design-v9.md, #11943."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    w_cmd = sub.add_parser(
        "words",
        help="build or check the merged published A1 word list (registry/atlas/a1-v9/words.json) from Git files",
    )
    w_cmd.add_argument("--check", action="store_true", help="verify words.json matches Git inputs without writing")
    w_cmd.add_argument(
        "--out", type=Path, default=None, help="output JSON path (default: registry/atlas/a1-v9/words.json)"
    )

    b_cmd = sub.add_parser(
        "build",
        help="compile every A1 word independently and write cards.jsonl, waiting.jsonl, summary.json and index.html",
    )
    b_cmd.add_argument("--out", required=True, type=Path, help="output directory for build artifacts")
    b_cmd.add_argument("--lessons", default=None, help="limit to published Atlas lessons, e.g. 1-8 or 1-3,12")
    b_cmd.add_argument("--word", action="append", default=[], help="limit to a word or card ID (repeatable)")
    b_cmd.add_argument("--words", type=Path, default=None, help="override words.json path")
    b_cmd.add_argument(
        "--decisions-dir",
        type=Path,
        default=None,
        help=f"override decisions directory (default: {DECISIONS_DIR})",
    )

    d_cmd = sub.add_parser(
        "decide",
        help="merge approved sense and example picks + review into a verified a1-v9-decisions.v1 file",
    )
    d_cmd.add_argument("--picks", required=True, type=Path, help="picks JSON path")
    d_cmd.add_argument("--review", required=True, type=Path, help="review JSON path")
    d_cmd.add_argument("--out", required=True, type=Path, help="output decision JSON path")
    d_cmd.add_argument("--words", type=Path, default=None, help="override words.json path")
    d_cmd.add_argument(
        "--decisions-dir",
        type=Path,
        default=None,
        help=f"override decisions directory for existing bindings (default: {DECISIONS_DIR})",
    )
    d_cmd.add_argument("--picked-by-model", required=True, help="attested picker model name (required)")
    d_cmd.add_argument("--picked-by-task", default=None, help="attested picker task id")
    d_cmd.add_argument("--approved-by-model", required=True, help="attested reviewer model name (required)")
    d_cmd.add_argument("--approved-by-task", default=None, help="attested reviewer task id")
    d_cmd.add_argument(
        "--picks-sha256",
        required=True,
        help="expected SHA-256 of the picks file the reviewer was given (required)",
    )

    cert = sub.add_parser(
        "certify",
        help="compile twice from the stores, check the v9 invariants and compare with the committed records",
    )
    cert.add_argument(
        "--write",
        action="store_true",
        help="write records.jsonl and receipt.json instead of comparing (default: compare only)",
    )
    prev = sub.add_parser("preview", help="render the Ukrainian browse HTML from the committed records only")
    prev.add_argument("--out", required=True, type=Path, help="output HTML path, e.g. $TMPDIR/word-cards-v9.html")
    ex = sub.add_parser(
        "examples",
        help="list admissible A1 textbook sentences for committed cards (input to the recorded example pick)",
    )
    ex.add_argument("--card", action="append", default=[], help="card ID to list (repeatable; default: every card)")
    ex.add_argument("--limit", type=int, default=12, help="candidates per card, shortest first (default: 12)")

    se = sub.add_parser(
        "site-export",
        help=f"rebuild decided A1 cards and write or check {SITE_CARDS_FILE} for /lexicon/a1/<slug>/",
    )
    se.add_argument("--out", type=Path, default=None, help=f"output JSON path (default: {SITE_CARDS_FILE})")
    se.add_argument("--check", action="store_true", help="verify committed site-cards.json matches live rebuild")
    se.add_argument(
        "--idioms",
        type=Path,
        default=None,
        help="ulif_idioms.json of scripts.atlas.ulif_idioms.build: cards name their idioms, and a1-v9-word-idioms.json "
        "is written beside the cards (default: cards without idioms; required when that file already exists)",
    )
    se.add_argument("--word", action="append", default=[], help="limit to a word or card ID (repeatable)")
    se.add_argument("--words", type=Path, default=None, help="override words.json path")
    se.add_argument(
        "--decisions-dir",
        type=Path,
        default=None,
        help=f"override decisions directory (default: {DECISIONS_DIR})",
    )

    args = parser.parse_args(argv)
    try:
        if args.command == "words":
            doc = write_word_list(ROOT, out=args.out, check=args.check)
            print(json.dumps(doc["counts"], ensure_ascii=False))
            return 0
        if args.command == "build":
            lesson_set = parse_lesson_spec(args.lessons) if args.lessons else None
            with ExitStack() as stack:
                readers = SourceReaders(ROOT, stack)
                summary = build_course(
                    ROOT,
                    readers,
                    args.out,
                    lessons=lesson_set,
                    words=args.word,
                    words_path=args.words,
                    decisions_dir=args.decisions_dir,
                )
            print(
                json.dumps(
                    {
                        "total": summary["total"],
                        "compiled": summary["compiled"],
                        "finished": summary["finished"],
                        "waiting": summary["waiting"],
                        "out": str(args.out),
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        if args.command == "decide":
            picked_override = {
                k: v
                for k, v in (
                    ("model", args.picked_by_model),
                    ("task", args.picked_by_task),
                )
                if v
            }
            approved_override = {
                k: v
                for k, v in (
                    ("model", args.approved_by_model),
                    ("task", args.approved_by_task),
                )
                if v
            }
            validate_attestation(picked_override or None, approved_override or None, args.picks_sha256)
            w_path = args.words or (ROOT / WORDS_FILE)
            words_doc = json.loads(w_path.read_text())
            with ExitStack() as stack:
                readers = SourceReaders(ROOT, stack)
                doc, skipped = decide(
                    args.picks,
                    args.review,
                    args.out,
                    readers,
                    words_doc,
                    picked_by_override=picked_override or None,
                    approved_by_override=approved_override or None,
                    picks_sha256=args.picks_sha256,
                    decisions_dir=args.decisions_dir,
                    root=ROOT,
                )
            for item in skipped:
                cid = f"card_id={item['card_id']} " if item.get("card_id") else ""
                loc = f" {item['at']}" if item.get("at") else ""
                print(
                    f"skipped {cid}entry={item.get('entry')} word={item.get('word')!r}{loc}: {item['reason']}",
                    file=sys.stderr,
                )
            print(
                json.dumps(
                    {
                        "cards": len(doc["cards"]),
                        "bindings": len(doc.get("bindings") or {}),
                        "skipped": len(skipped),
                        "out": str(args.out),
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        if args.command == "site-export":
            with ExitStack() as stack:
                readers = SourceReaders(ROOT, stack)
                doc = export_site_cards(
                    ROOT,
                    readers,
                    out_path=args.out,
                    words=args.word,
                    words_path=args.words,
                    decisions_dir=args.decisions_dir,
                    idioms_build=args.idioms,
                    check=args.check,
                )
            print(
                json.dumps(
                    {
                        "cards": len(doc["cards"]),
                        "slugs": [card["slug"] for card in doc["cards"]],
                        "with_idioms": sum("idioms" in card for card in doc["cards"]),
                        "checked": bool(args.check),
                        "out": str(args.out or (ROOT / SITE_CARDS_FILE)),
                    },
                    ensure_ascii=False,
                )
            )
            return 0
        if args.command == "certify":
            from .certify import certify
            from .compiler import compile_pilot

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
            from .examples import candidates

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
        lessons_map = _load_lessons_map(ROOT)
        atomic_write(args.out, render_page(records, receipt, lessons=lessons_map).encode("utf-8"))
        print(args.out)
        return 0
    except Refusal as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
