"""Which model made each computer recording of the A1 course.

plans/a1-course/recordings.tsv has one row for each file. A row belongs to the exact file (``sha256``): a new recording
under an old name needs a new row, so nobody can publish one without naming its model.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from scripts.a1_course.course import COURSE
from scripts.a1_course.page import Fault, Page
from scripts.a1_course.sound import COMPUTER_SOURCES
from scripts.a1_course.sound import recordings as played

ROOT = Path(__file__).resolve().parents[2]
REGISTER = COURSE / "recordings.tsv"
COLUMNS = ("file", "sha256", "model", "voice", "date", "way", "instruction", "raw_sha256")
UNKNOWN = "unknown"  # nobody can prove it any more; never allowed for the model
LESSON = re.compile(r"lesson-\d\d")
Row = dict[str, str]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_register(path: Path) -> dict[str, Row]:
    """The rows by file. A register that does not exist has no rows, so every computer recording is refused."""
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t")
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError(f"{path.name}: the columns must be {', '.join(COLUMNS)}")
        rows: dict[str, Row] = {}
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name}, line {reader.line_num}: not {len(COLUMNS)} columns")
            if row["file"] in rows:
                raise ValueError(f"{path.name}, line {reader.line_num}: a second row for {row['file']}")
            rows[row["file"]] = row
        return rows


def write_register(path: Path, rows: Iterable[Row]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: row["file"]))


def register_faults(page: Page, about: dict[str, dict[str, str]], dist: Path, register: Path) -> list[Fault]:
    return checked_register(page, about, dist, register)[1]


def checked_register(
    page: Page, about: dict[str, dict[str, str]], dist: Path, register: Path
) -> tuple[dict[str, Row], list[Fault]]:
    """``about`` comes from ``sound.sources``. Checks the computer recordings that the page plays and every row of the
    lesson's own folder. Recordings by people need no row."""
    try:
        rows = read_register(register)
    except (OSError, ValueError) as error:
        return {}, [Fault(page.lesson, register.name, f"cannot read the register, so repair {register.name} ({error})")]
    files = [address.removeprefix("/") for address in played(page)]
    computer = {file for file in files if str(about.get(Path(file).stem, {}).get("source")) in COMPUTER_SOURCES}
    faults = [
        Fault(page.lesson, f"/{file}", f"is in a computer-made voice and has no row in {register.name}, so add its recording details")
        for file in sorted(computer - rows.keys())
    ]
    own = {file for file in rows if file.startswith(f"audio/a1/lesson-{page.lesson:02d}/")}
    for file in sorted(own | computer & rows.keys()):
        row = rows[file]
        if row["model"].strip().lower() in ("", UNKNOWN):
            faults.append(Fault(page.lesson, f"/{file}", f"its row in {register.name} names no model, so identify the model or replace the take"))
        if row["way"].strip() not in {"list", "phrase", "conversation"}:
            faults.append(Fault(page.lesson, f"/{file}", f"the register gives way “{row['way']}”, so use one unbroken take and enter its way"))
        if not (dist / file).is_file():
            faults.append(Fault(page.lesson, f"/{file}", f"has a row in {register.name}, but the file is gone, so restore it or remove the obsolete row"))
        elif rows[file]["sha256"] != _sha256(dist / file):
            faults.append(Fault(page.lesson, f"/{file}", f"is not the recording of its row in {register.name}, so restore the take or register the replacement"))
    return rows, faults


def take_rows(take: dict[str, Any], public: Path) -> tuple[list[Row], list[str]]:
    """The rows for the lines of one take of a conversation, and the lines that no published file has. ``take`` is one
    line of recorded.jsonl: file, model, at, sha256, way, voices, scene and lines."""
    lesson = LESSON.match(take["file"])
    if not lesson:
        raise ValueError(f"{take['file']}: the name does not begin with the lesson, like lesson-04-shop-1.wav")
    if take["way"] != "one take":
        raise ValueError(f"{take['file']}: the way is “{take['way']}”, not “one take”")
    if not take["model"].strip() or take["model"].strip() == UNKNOWN:
        raise ValueError(f"{take['file']}: names no model")
    rows: list[Row] = []
    absent: list[str] = []
    for line in take["lines"]:
        file = f"audio/a1/{lesson[0]}/{line['file']}.mp3"
        if not (public / file).is_file():
            absent.append(file)
            continue
        rows.append(
            {
                "file": file,
                "sha256": _sha256(public / file),
                "model": take["model"].strip(),
                "voice": take["voices"][line["speaker"]],
                "date": take["at"][:10],
                "way": "conversation",
                "instruction": " ".join(f"{take['scene']} {line['style']}".split()),
                "raw_sha256": take["sha256"],
            }
        )
    return rows, absent


def add(recorded: Path, chosen: list[str], public: Path, register: Path) -> int:
    """Write the rows of the takes in ``recorded``; nothing is written when one of them is refused."""
    with recorded.open(encoding="utf-8") as file:
        takes = [json.loads(line) for line in file if line.strip()]
    if missing := set(chosen) - {take["file"] for take in takes}:
        raise ValueError(f"{recorded.name} has no take {', '.join(sorted(missing))}")
    rows = read_register(register)
    new: dict[str, Row] = {}
    for take in takes:
        if chosen and take["file"] not in chosen:
            continue
        found, absent = take_rows(take, public)
        for name in absent:
            print(f"{take['file']}: {name} is not published, no row")
        for row in found:
            name, old = row["file"], rows.get(row["file"])
            if name in new:
                raise ValueError(f"two takes have {name}; name the one that is published with --take")
            if old and old["sha256"] == row["sha256"] and old["raw_sha256"] != row["raw_sha256"]:
                raise ValueError(f"{name} is still the recording of its old row; publish the new one first")
            new[name] = row
    write_register(register, (rows | new).values())
    print(f"{len(new)} row(s) written to {register.name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="The register of the computer recordings of the A1 course: which model made each file.\n"
        "Use it after new recordings are in site/public, or to find the recordings of one model. It records nothing.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.a1_course.recordings add takes/recorded.jsonl --take lesson-04-shop-1.wav\n"
        "  .venv/bin/python -m scripts.a1_course.recordings list\n"
        "  .venv/bin/python -m scripts.a1_course.recordings list --model HolosTTS\n"
        "Outputs: add writes plans/a1-course/recordings.tsv; list prints and writes nothing.\n"
        "Exit codes: 0 done, 1 refused and nothing written, 2 wrong use.\n"
        "Related: plans/a1-course/README.md (Computer voices), scripts/a1_course/check.py, issue #14872",
    )
    parser.add_argument("--register", type=Path, default=REGISTER, help=argparse.SUPPRESS)
    parser.add_argument("--public", type=Path, default=ROOT / "site/public", help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    adding = commands.add_parser("add", help="add or renew the rows of conversations recorded in one take")
    adding.add_argument("recorded", type=Path, help="the recorded.jsonl beside the takes, one JSON object a line")
    adding.add_argument(
        "--take",
        action="append",
        default=[],
        metavar="FILE",
        help="only this take, by its file name in recorded.jsonl; may be repeated (default: every take)",
    )
    listing = commands.add_parser("list", help="the number of recordings of each model, or the files of one")
    listing.add_argument("--model", help="print the files of this model, such as HolosTTS (default: numbers only)")
    args = parser.parse_args(argv)
    try:
        if args.command == "add":
            return add(args.recorded, args.take, args.public, args.register)
        rows = read_register(args.register).values()
    except (OSError, ValueError, KeyError) as error:
        reason = f"no field {error}" if isinstance(error, KeyError) else error
        print(f"recordings: {reason}", file=sys.stderr)
        return 1
    if args.model is None:
        for model, count in Counter(row["model"] for row in rows).most_common():
            print(f"{count}\t{model}")
    else:
        for row in rows:
            if row["model"] == args.model:
                print(row["file"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
