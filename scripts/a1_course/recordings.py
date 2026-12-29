"""Which model made each computer recording of the A1 course.

Each lesson's recordings.tsv has one row for each computer recording in its audio folder. A row belongs to the exact
file (``sha256``): a new recording under an old name needs a new row, so nobody can publish one without naming its model.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable
from functools import cache
from pathlib import Path
from typing import Any

from lu_machinery.common.scratch import ensure_scratch_root

from scripts.a1_course import measured, sound, takes, vowels
from scripts.a1_course.course import COURSE
from scripts.a1_course.page import Fault, Page
from scripts.a1_course.sound import COMPUTER_SOURCES, GEMINI, google_voices, voice_rows
from scripts.curriculum.evidence.lock import atomic_write

ROOT = Path(__file__).resolve().parents[2]
LESSONS = COURSE / "lessons"
REGISTER = "recordings.tsv"
COLUMNS = ("file", "sha256", "model", "voice", "date", "way", "instruction", "raw_sha256")
UNKNOWN = "unknown"  # nobody can prove it any more; never allowed for the model
LESSON = re.compile(r"lesson-[0-9]{2,}")
AUDIO_FILE = re.compile(rf"audio/a1/({LESSON.pattern})/[^/\t\r\n]+\.mp3")
TAKE_FILE = re.compile(rf"(({LESSON.pattern})-[\w-]+)-[0-9]+\.wav")
# TruffleHog's Phrase detector counts characters between its keyword and a hexadecimal token.
PHRASE_CHECKSUM = re.compile(r"phrase.{0,40}[0-9a-f]{64}", re.IGNORECASE | re.DOTALL)
# A lone sample this quiet (of 32768) for one frame splits the digital silence of a raw take, and nobody can hear it.
REST_PEAK = 16
Row = dict[str, str]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def base_ref() -> str:
    event = os.environ.get("GITHUB_EVENT_NAME")
    return "HEAD^1" if event in {"pull_request", "merge_group", "push"} else "refs/remotes/origin/main"


def _published_hashes(public: Path, files: set[str]) -> dict[str, str]:
    """A human recording may have no old register row. Compare the bytes before crediting a new take."""
    root = public.resolve().parent.parent
    if not files or public.resolve() != root / "site/public" or not (root / ".git").exists():
        return {}
    base = base_ref()
    try:
        names = subprocess.check_output(
            ["git", "ls-tree", "-r", "-z", "--name-only", base, "--", "site/public/audio/a1"],
            cwd=root, timeout=30, stderr=subprocess.DEVNULL,
        ).decode().split("\0")
        known = {name.removeprefix("site/public/") for name in names}
        return {
            file: hashlib.sha256(subprocess.check_output(
                ["git", "show", f"{base}:site/public/{file}"], cwd=root, timeout=30, stderr=subprocess.DEVNULL,
            )).hexdigest()
            for file in files & known
        }
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError("cannot compare the published files with the base; check the Git checkout") from error


def _check_scan(path: Path, text: str) -> None:
    if match := PHRASE_CHECKSUM.search(text):
        line = text.count("\n", 0, match.start()) + 1
        raise ValueError(
            f"{path.parent.name}/{path.name}, line {line}: ‘phrase’ is too close to a hexadecimal checksum for the "
            "secret scan. Use recordings add for a phrase's raw checksum or reword the instruction if it says ‘phrase’."
        )


def read_register(path: Path) -> dict[str, Row]:
    """The rows by file. A register that does not exist has no rows, so every computer recording is refused."""
    try:
        text = path.read_text(encoding="utf-8", newline="")
    except FileNotFoundError:
        return {}
    _check_scan(path, text)
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter="\t")
    label = f"{path.parent.name}/{path.name}"
    if tuple(reader.fieldnames or ()) != COLUMNS:
        raise ValueError(f"{label}: the columns must be {', '.join(COLUMNS)}")
    rows: dict[str, Row] = {}
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"{label}, line {reader.line_num}: not {len(COLUMNS)} columns")
        name = row["file"]
        if not (audio := AUDIO_FILE.fullmatch(name)) or audio[1] != path.parent.name:
            raise ValueError(f"{label}, line {reader.line_num}: move {name} to the register of its audio folder")
        if name in rows:
            raise ValueError(f"{label}, line {reader.line_num}: a second row for {name}")
        rows[name] = row
    return rows


def register_bytes(rows: Iterable[Row]) -> bytes:
    file = io.StringIO(newline="")
    writer = csv.DictWriter(file, COLUMNS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda row: row["file"]))
    return file.getvalue().encode("utf-8")


def _audio_fields(value: Any, *, sounds: bool = False) -> Iterable[tuple[str, str]]:
    """Include malformed addresses in actual playback fields, regardless of the file extension."""
    if isinstance(value, list):
        for item in value:
            yield from _audio_fields(item, sounds=sounds)
    elif isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, str) and item:
                audio = key in {"sound", "audioUrl"} or (value.get("kind") == "audio" and key in {"src", "url"})
                if audio or sounds or item.startswith("/audio/") or (key == "url" and "text" in value):
                    yield item, str(value.get("text") or value.get("key_word") or key)
            elif isinstance(item, (list, dict)):
                yield from _audio_fields(item, sounds=key in {"sounds", "whole"} and isinstance(item, dict))


def played(page: Page) -> dict[str, str]:
    """Include native audio controls, such as a first-line card, alongside the lesson's buttons and islands."""
    files = sound.recordings(page)
    for part in page.components:
        for address, words in _audio_fields(part.props):
            files.setdefault(address, words)
    for audio in page.soup.select("main audio, [data-first-line] audio"):
        card = audio.find_parent(attrs={"data-first-line": True})
        line = card.find("blockquote") if card else None
        text = line.get_text(" ", strip=True) if line else str(audio.get("aria-label", ""))
        for tag in [audio, *audio.select("source")]:
            if src := tag.get("src"):
                files.setdefault(str(src), text)
    return files


def checked_register(
    page: Page, about: dict[str, dict[str, str]], dist: Path, lessons: Path
) -> tuple[dict[str, Row], list[Fault]]:
    """``about`` comes from ``sound.sources``. Checks the computer recordings that the page plays and every row of the
    lesson's own folder. Recordings by people need no row."""
    files = [address.removeprefix("/") for address in played(page)]
    computer = {file for file in files if str(about.get(Path(file).stem, {}).get("source")) in COMPUTER_SOURCES}
    own = f"lesson-{page.lesson:02d}"
    folders = {own} | {match[1] for file in files if (match := AUDIO_FILE.fullmatch(file))}
    rows: dict[str, Row] = {}
    faults: list[Fault] = []
    unreadable = set()
    for folder in sorted(folders):
        try:
            rows.update(read_register(lessons / folder / REGISTER))
        except (OSError, ValueError) as error:
            unreadable.add(folder)
            faults.append(
                Fault(page.lesson, f"{folder}/{REGISTER}", f"cannot read the register, so repair it ({error})")
            )
    for file in sorted(computer - rows.keys()):
        if Path(file).parent.name not in unreadable:
            faults.append(
                Fault(
                    page.lesson,
                    f"/{file}",
                    f"is in a computer-made voice and has no row in {REGISTER}, so add its recording details",
                )
            )
    to_check = {file for file in rows if Path(file).parent.name == own} | (rows.keys() & set(files))
    voices: dict[str, list[Row]] = {}
    for file in sorted(to_check):
        row = rows[file]
        reasons = []
        if row["model"].strip().lower() in ("", UNKNOWN):
            reasons.append(f"its row in {REGISTER} names no model, so identify the model or replace the take")
        if row["way"].strip() not in {"list", "phrase", "conversation"}:
            reasons.append(f"the register gives way “{row['way']}”, so use one unbroken take and enter its way")
        audio = dist / file
        if not audio.is_file():
            reasons.append(f"has a row in {REGISTER}, but the file is gone, so restore it or remove the obsolete row")
        elif row["sha256"] != _sha256(audio):
            reasons.append(
                f"is not the recording of its row in {REGISTER}, so restore the take or register the replacement"
            )
        faults.extend(Fault(page.lesson, f"/{file}", reason) for reason in reasons)
        item = about.get(Path(file).stem, {})
        if item.get("source") == GEMINI:
            faults.extend(_voice_faults(page.lesson, file, item.get("voice", ""), row["voice"], lessons, voices))
    return rows, faults


def _voice_faults(
    lesson: int, file: str, declared: str, registered: str, lessons: Path, voices: dict[str, list[Row]]
) -> Iterable[Fault]:
    """For a whole conversation, preserve the spoken order everywhere the voices are credited."""
    audio = Path(file)
    if not (audio.stem.startswith("conversation-") or " and " in declared or " and " in registered):
        return
    if not google_voices(registered) or registered != declared:
        yield Fault(
            lesson,
            f"/{file}",
            f"voices ‘{registered}’ in {REGISTER} and ‘{declared}’ in lesson.ts must match; "
            "for two voices use computer-Leda and computer-Puck, first speaker first",
        )
    folder = audio.parent.name
    if folder not in voices:
        path = lessons / folder / "voices.tsv"
        try:
            voices[folder] = voice_rows(path)
        except (OSError, ValueError) as error:
            voices[folder] = []
            yield Fault(lesson, f"{folder}/{path.name}", f"cannot read the voices ({error})")
    for row in voices[folder]:
        if row.get("file") == audio.stem and (speaker := row.get("speaker", "")) != registered:
            yield Fault(
                lesson,
                f"/{file}",
                f"voice ‘{speaker}’ in voices.tsv does not match ‘{registered}’ in {REGISTER}; use the voices in speaking order",
            )


def _raw_digest(raw: str) -> str:
    if re.fullmatch(r"[0-9a-f]{64}", raw):
        encoded = base64.urlsafe_b64encode(bytes.fromhex(raw)).decode("ascii").rstrip("=")
        return "sha256-b64:" + encoded
    return raw


def _raw_pauses(samples: Any, cuts: list[int]) -> list[dict[str, int]]:
    """Join raw zero runs across samples of at most two 16-bit PCM units, or across one frame of at most sixteen, then
    limit the whole pause. The cut lies in it or at most ``CUT_SLACK_MS`` beside it."""
    import numpy

    per_ms = sound.GAP_RATE // 1000
    spans: list[tuple[int, int]] = []
    for start, length in sound.gaps(samples):
        if length < sound.JOIN_MS:
            continue
        first = start
        if spans:
            end = spans[-1][1]
            limit = REST_PEAK if start - end <= sound.FRAME_MS else 2
            if numpy.all(numpy.abs(samples[end * per_ms : start * per_ms]) <= limit / 32768):
                first, _ = spans.pop()
        spans.append((first, start + length))
    return [
        {"start_ms": start, "length_ms": end - start, "cut_ms": cut}
        for start, end in spans
        for cut in cuts
        if end - start <= sound.MAX_PAUSE_MS and sound.at_cut(start, end, cut)
    ]


def _cut_proof(folder: Path, address: str, digest: str, raw: str, hear: takes.Hear) -> dict[str, Any] | None:
    """Replay the cutter on the registered bytes. A cut report alone does not identify those bytes."""
    with (folder / "recorded.jsonl").open(encoding="utf-8") as file:
        jobs = (json.loads(line) for line in file if line.strip())
        job = next((job for job in jobs if job.get("sha256") == raw), None)
    if not job or not (match := TAKE_FILE.fullmatch(job["file"])):
        raise ValueError("recorded.jsonl has no named take with the registered checksum")
    name = job.get("name", match[1])
    whole_take = Path(address).stem.startswith("conversation-")
    folder_name = f"/audio/a1/{match[2]}/"
    if (
        job["way"] != "one take"
        or len(job["lines"]) < 2
        or not all(takes.letters(line["text"]) for line in job["lines"])
        or (whole_take and address != f"{folder_name}conversation-{name}.mp3")
    ):
        raise ValueError("recorded.jsonl does not name this whole conversation")
    if not whole_take:
        lines = [i for i, line in enumerate(job["lines"]) if address == f"{folder_name}{line['file']}.mp3"]
        if len(lines) != 1:
            return None
    data = (folder / job["file"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != raw:
        raise ValueError(f"{job['file']} does not match the raw checksum in recordings.tsv")
    with tempfile.TemporaryDirectory(dir=ensure_scratch_root()) as made:
        work = Path(made)
        path = work / job["file"]
        take = takes.Take(job, int(path.stem.rsplit("-", 1)[1]), path)
        take.path.write_bytes(data)
        takes.listen(take, hear)
        if take.answers:
            takes.find_lines(take, work)
        if take.faults or not take.cuts:
            raise ValueError(f"the cutter could not verify the lines of {job['file']}")
        whole, parts = takes.pieces(take)
        if not whole_take:
            i = lines[0]
            takes.encode(parts[i], work / "line.mp3")
            if _sha256(work / "line.mp3") != digest:
                return None
            # The line ends inside the pause, not necessarily at its midpoint (takes.cuts).
            cut = take.bounds[i][1] + takes.TAIL
            if i < len(take.pauses):
                start, end = take.pauses[i]
                cut = min(start + takes.TAIL, end - takes.MARGIN)
            level = takes.levels(take.sound, takes.HEARING)
            return measured.quiet_span(level < level.max() + takes.SILENT, round(1000 * cut), raw)
        takes.encode(whole, work / "whole.mp3")
        if _sha256(work / "whole.mp3") != digest:
            raise ValueError(f"the whole recording does not come from {job['file']}")
        trim = max(0, round(1000 * (take.bounds[0][0] - takes.LEAD)))
        cuts = [round(1000 * point) for point in take.cuts]
        pauses = _raw_pauses(take.samples, cuts)
        return {"raw_sha256": raw, "trim_ms": trim, "pauses": pauses}


def prove_pauses(page: Page, facts: dict[str, Any], register: dict[str, Row], raw_dir: Path | None) -> list[Fault]:
    """A receipt run must check the raw file again, even for an unchanged MP3."""
    model = cache(takes.model)
    faults = []
    for address, fact in facts.items():
        fact.pop("raw_pauses", None)
        fact.pop("raw_end", None)
        row = register.get(address.removeprefix("/"), {})
        line = sound.conversation_raw(address, fact["sha256"], row, line=True)
        if line:
            if not raw_dir or "word" not in fact or not vowels.fast_end(fact["word"], fact, computer=True):
                continue
            try:
                proof = _cut_proof(raw_dir, address, fact["sha256"], line, lambda samples: model()(samples))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                # This proof is optional. Without it the fast fade still goes to a listener.
                continue
            if measured.end_note(proof, line):
                fact["raw_end"] = proof
            continue
        raw = sound.conversation_raw(address, fact["sha256"], row)
        if not raw or not sound.JOIN_MS <= fact.get("gap_ms", 0) <= sound.MAX_PAUSE_MS:
            continue
        try:
            if raw_dir is None:
                raise ValueError("give --raw-dir with recorded.jsonl and the raw WAV")
            fact["raw_pauses"] = _cut_proof(raw_dir, address, fact["sha256"], raw, lambda samples: model()(samples))
        except OSError as error:
            name = Path(error.filename).name if error.filename else "the raw take or letter model"
            faults.append(Fault(page.lesson, address, f"cannot read {name} to verify the pause"))
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            faults.append(Fault(page.lesson, address, f"cannot verify the raw take: {error}"))
    return faults


def _targets(line: dict[str, Any], lesson: str) -> list[str]:
    stem = line["file"]
    if not re.fullmatch(r"[\w-]+", stem):
        raise ValueError(f"invalid recording name {stem}")
    targets = line.get("targets", [f"{lesson}/{stem}.mp3"])
    if not isinstance(targets, list) or not targets or not all(
        isinstance(target, str) and re.fullmatch(rf"{LESSON.pattern}/[\w-]+\.mp3", target) for target in targets
    ):
        raise ValueError(f"{stem}: each target must be a file like lesson-04/hello.mp3")
    return [f"audio/a1/{target}" for target in targets]


def take_rows(take: dict[str, Any], public: Path, *, only: str | None = None) -> tuple[list[Row], list[str]]:
    """The published files of a take and the files that are still absent."""
    if not (match := TAKE_FILE.fullmatch(take["file"])):
        raise ValueError(f"{take['file']}: name the take like lesson-04-shop-1.wav")
    inferred_name, lesson = match.groups()
    name = take.get("name", inferred_name)
    lines, voices = take["lines"], take["voices"]
    targeted = any("targets" in line for line in lines)
    kind = take.get("kind", "phrase" if len(lines) == 1 or targeted or take["way"] == "phrase" else "conversation")
    valid_ways = ("one take", "phrase") if kind == "phrase" else ("one take",)
    if kind not in ("phrase", "conversation") or take["way"] not in valid_ways:
        raise ValueError(f"{take['file']}: use a phrase or a conversation recorded in one take")
    model = take["model"].strip()
    if model.lower() in ("", UNKNOWN):
        raise ValueError(f"{take['file']}: names no model")
    if not lines:
        raise ValueError(f"{take['file']}: the take needs its spoken lines")
    if kind == "phrase" and (len(lines) > 7 or len({voices[line["speaker"]] for line in lines}) != 1):
        raise ValueError(f"{take['file']}: use up to seven phrases in one voice")
    if kind == "conversation" and targeted:
        raise ValueError(f"{take['file']}: targets are for phrases, not conversations")
    raw = take["sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", raw):
        raise ValueError(f"{take['file']}: give the hexadecimal SHA-256 of the raw take")
    # A short phrase instruction leaves the rest of the row next to the raw checksum. Use the same digest in the
    # tagged base64url form used for other A1 checksums.
    if kind == "phrase":
        raw = _raw_digest(raw)
    scene = take.get("scene", "")
    destinations = [
        (file, voices[line["speaker"]], f"{scene} {line.get('style', '')}")
        for line in lines
        for file in _targets(line, lesson)
    ]
    if kind == "conversation" and len(lines) > 1:
        speakers = dict.fromkeys(line["speaker"] for line in lines)
        whole_voices = " and ".join(f"computer-{voices[speaker].removeprefix('computer-')}" for speaker in speakers)
        [file] = _targets({"file": f"conversation-{name}"}, lesson)
        destinations.append((file, whole_voices, scene))
    rows: list[Row] = []
    absent: list[str] = []
    for file, voice, instruction in destinations:
        if only is not None and Path(file).parent.name != only:
            continue
        audio = public / file
        if not audio.is_file():
            absent.append(file)
            continue
        rows.append(
            {
                "file": file,
                "sha256": _sha256(audio),
                "model": model,
                "voice": voice,
                "date": take["at"][:10],
                "way": kind,
                "instruction": " ".join(instruction.split()),
                "raw_sha256": raw,
            }
        )
    return rows, absent


def add(recorded: Path, chosen: list[str], public: Path, lessons: Path, *, only: str | None = None) -> int:
    """Validate the takes and all affected lesson registers before replacing any register."""
    with recorded.open(encoding="utf-8") as file:
        takes = [json.loads(line) for line in file if line.strip()]
    if missing := set(chosen) - {take["file"] for take in takes}:
        raise ValueError(f"{recorded.name} has no take {', '.join(sorted(missing))}")
    new: dict[Path, dict[str, Row]] = {}
    for take in takes:
        if chosen and take["file"] not in chosen:
            continue
        found, absent = take_rows(take, public, only=only)
        for name in absent:
            print(f"{take['file']}: {name} is not published, no row")
        for row in found:
            name = row["file"]
            register = lessons / Path(name).parent.name / REGISTER
            additions = new.setdefault(register, {})
            if name in additions:
                raise ValueError(f"two takes have {name}; name the one that is published with --take")
            additions[name] = row
    writes = {}
    previous = _published_hashes(public, {file for group in new.values() for file in group})
    for register, additions in sorted(new.items()):
        rows = read_register(register)
        receipt = register.with_name("receipt.json")
        heard = json.loads(receipt.read_text(encoding="utf-8")).get("sound", {}) if receipt.is_file() else {}
        for name, row in additions.items():
            old = rows.get(name)
            if not old and row["sha256"] in (previous.get(name), heard.get(f"/{name}", {}).get("sha256")):
                raise ValueError(f"{name} is still the earlier recording; publish the new one first")
            if (
                old
                and old["sha256"] == row["sha256"]
                and (old["date"] != row["date"] or _raw_digest(old["raw_sha256"]) != _raw_digest(row["raw_sha256"]))
            ):
                raise ValueError(f"{name} is still the recording of its old row; publish the new one first")
        data = register_bytes((rows | additions).values())
        _check_scan(register, data.decode("utf-8"))
        writes[register] = data
    for register, data in writes.items():
        atomic_write(register, data)
    print(f"{sum(map(len, new.values()))} row(s) written to {len(writes)} lesson register(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Registers of the computer recordings of the A1 course: which model made each file.\n"
        "Use it after new recordings are in site/public, or to find the recordings of one model. It records nothing.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.a1_course.recordings add takes/recorded.jsonl --take lesson-04-shop-1.wav\n"
        "  .venv/bin/python -m scripts.a1_course.recordings list\n"
        "  .venv/bin/python -m scripts.a1_course.recordings list --model HolosTTS\n"
        "Outputs: add writes plans/a1-course/lessons/lesson-NN/recordings.tsv; list prints and writes nothing.\n"
        "Exit codes: 0 done, 1 invalid take or register or I/O error, 2 wrong use.\n"
        "Related: plans/a1-course/README.md (Computer voices), scripts/a1_course/check.py, issue #14872",
    )
    parser.add_argument(
        "--lessons", type=Path, default=LESSONS, help="lesson register directory (default: plans/a1-course/lessons)"
    )
    parser.add_argument("--public", type=Path, default=ROOT / "site/public", help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    adding = commands.add_parser("add", help="add or renew rows for one conversation or up to seven phrases per take")
    adding.add_argument("recorded", type=Path, help="the recorded.jsonl beside the takes, one JSON object a line")
    adding.add_argument(
        "--lesson", type=int, choices=range(1, 115), metavar="NN",
        help="register only targets in lesson-NN, e.g. 04 (default: all targets)",
    )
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
            only = f"lesson-{args.lesson:02d}" if args.lesson is not None else None
            return add(args.recorded, args.take, args.public, args.lessons, only=only)
        rows = [
            row
            for path in sorted(args.lessons.iterdir())
            if LESSON.fullmatch(path.name)
            for row in read_register(path / REGISTER).values()
        ]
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
