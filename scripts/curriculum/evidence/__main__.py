"""CLI entry point for scripts.curriculum.evidence: word stores, evidence packs, locks and excerpt reports."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    __package__ = "scripts.curriculum.evidence"

from . import codes, lesson_lock, pack, sense_cli, verify, words


def main(argv: list[str] | None = None) -> int:
    args_list = sys.argv[1:] if argv is None else argv

    parser = argparse.ArgumentParser(
        prog="python -m scripts.curriculum.evidence",
        description=(
            "Curriculum evidence CLI: build and verify source-grounded word stores and module evidence packs.\n"
            "Use to create per-level dictionary evidence and module packs, or verify integrity against locks."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Commands:\n"
            "  sense-select  Select exact reference meanings and check private evidence\n"
            "  sense-bind    Choose a source span approved by a recorded reviewer\n"
            "  build-words   Build or update a level word store from a request YAML\n"
            "  words-verify  Verify integrity of a level word store against sources and ledger\n"
            "  build-pack    Build a module evidence pack from a request YAML\n"
            "  pack-verify   Verify integrity of a module evidence pack against sources and lock\n"
            "  lessons-lock  Generate, check, or diff the per-lesson evidence lock\n"
            "  excerpt-report  Report owned-excerpt course usage per source against its cap\n\n"
            "Examples:\n"
            "  .venv/bin/python -m scripts.curriculum.evidence build-words a1 --request req.yaml\n"
            "  .venv/bin/python -m scripts.curriculum.evidence words-verify a1\n"
            "  .venv/bin/python -m scripts.curriculum.evidence build-pack a1 alphabet --request req.yaml\n"
            "  .venv/bin/python -m scripts.curriculum.evidence pack-verify a1 alphabet\n"
            "  .venv/bin/python -m scripts.curriculum.evidence lessons-lock a1 alphabet --write\n"
            "  .venv/bin/python -m scripts.curriculum.evidence lessons-lock a1 alphabet\n"
            "  .venv/bin/python -m scripts.curriculum.evidence lessons-lock a1 --all --diff origin/main\n"
            "  .venv/bin/python -m scripts.curriculum.evidence excerpt-report --json\n\n"
            "Outcome Codes:\n"
            f"{codes.help_text()}\n"
        ),
    )
    parser.add_argument(
        "command",
        choices=[
            "sense-select",
            "sense-bind",
            "build-words",
            "build_words",
            "words-verify",
            "words_verify",
            "build-pack",
            "build_pack",
            "pack-verify",
            "pack_verify",
            "lessons-lock",
            "lessons_lock",
            "excerpt-report",
            "excerpt_report",
        ],
        help="Command to run",
    )
    parser.add_argument("args", nargs=argparse.REMAINDER, help="Arguments for the command")

    if not args_list or args_list[0] in {"-h", "--help"}:
        parser.print_help()
        return 0

    cmd = args_list[0]
    rest = args_list[1:]

    if cmd == "sense-select":
        return sense_cli.main(rest)
    elif cmd == "sense-bind":
        return sense_cli.main(rest, command="bind")
    elif cmd in {"build-words", "build_words"}:
        return words.main(rest)
    elif cmd in {"words-verify", "words_verify"}:
        return verify.main(rest)
    elif cmd in {"build-pack", "build_pack"}:
        return pack.main(rest)
    elif cmd in {"pack-verify", "pack_verify"}:
        return verify.main_pack(rest)
    elif cmd in {"lessons-lock", "lessons_lock"}:
        return lesson_lock.main(rest)
    elif cmd in {"excerpt-report", "excerpt_report"}:
        return verify.main_excerpt_report(rest)
    else:
        parser.print_help()
        return 2


if __name__ == "__main__":
    sys.exit(main())
