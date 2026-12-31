"""Check the lessons of the A1 course before anyone reads them.

It reads the built pages, so build the site first. Lessons are found by their folder in
site/src/data/a1/lessons and by their page, so a new lesson needs no entry anywhere.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import socket
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

from scripts.a1_course import newsounds
from scripts.a1_course.conversation import conversation_faults, known_edition
from scripts.a1_course.course import COURSE, course_faults, tables, teaching
from scripts.a1_course.exercises import exercise_faults
from scripts.a1_course.immersion import FIRST_IMMERSION_LESSON, immersion_line
from scripts.a1_course.lesson import lesson_faults
from scripts.a1_course.links import ask_links, link_faults
from scripts.a1_course.page import Fault, read_page
from scripts.a1_course.pairs import page_faults
from scripts.a1_course.pieces import piece_faults
from scripts.a1_course.recordings import checked_register, prove_pauses
from scripts.a1_course.sound import (
    _said,
    _sentence,
    join_faults,
    listen,
    printed_only,
    said_faults,
    sound_faults,
    sound_verdicts,
    sources,
    stress_notes,
    without_recording,
    word_reasons,
    words_with_meaning,
)
from scripts.a1_course.text import text_faults
from scripts.a1_course.ukrainian import ask_dictionaries, digest, doubts, ukrainian_faults
from scripts.a1_course.vowels import MODEL as SOUND_MODEL
from scripts.a1_course.vowels import STRESS_MODEL as SOUND_STRESS_MODEL
from scripts.a1_course.vowels import listening_page

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
PAGE = re.compile(r"(?:a1-)?lesson-(\d+)")
REDIRECT_META = re.compile(r'http-equiv\s*=\s*["\']?refresh', re.IGNORECASE)
RECEIPT = "lesson-{:02d}/receipt.json"
AUDIO = "audio/a1/lesson-{:02d}"

# Recordings proven wrong by ear and by sound check: refused by SHA-256 hash everywhere,
# regardless of filename or lesson number, except on an unchanged lesson still in WAITING.
BAD_RECORDING_HASHES: dict[str, str] = {
    "f70a1a6ccb7eddb1f609efd220ab2b24ac9374d904e4a66563d2a57dd8cf8156": "known bad recording (dym.mp3: the и of “дим” sounds like і)",
    "ecefb9910ff618abdab225b3ad66b3f2d9d182ed00946717aaa0f66202a8ff2e": "known bad recording (kyiv.mp3: says “кию”, not “Київ”)",
}
SOUND_CHECK_MODELS: tuple[str, ...] = (SOUND_MODEL, SOUND_STRESS_MODEL)
SOUND_RUN_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")


def _resolve_sound_check_host(host: str | None = None) -> str:
    """Return 'main-server' only when explicitly configured for the main server."""
    if isinstance(host, str) and host.strip():
        return host.strip().lower()
    role = os.environ.get("LEARN_UKRAINIAN_SERVER_ROLE", "").strip().lower()
    if role:
        return role
    configured_host = os.environ.get("LEARN_UKRAINIAN_MAIN_SERVER_HOST", "").strip().lower()
    if configured_host:
        return "main-server" if socket.gethostname().strip().lower() == configured_host else "non-main-host"
    return "unconfigured-host"


def sound_section_sha256(sound: Any) -> str | None:
    """Return a deterministic TruffleHog-safe digest of a receipt's ``sound`` section."""
    if not isinstance(sound, dict) or not sound:
        return None
    payload = json.dumps(sound, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest_bytes = hashlib.sha256(payload.encode("utf-8")).digest()
    return "sha256-b64:" + base64.urlsafe_b64encode(digest_bytes).decode("ascii").rstrip("=")

# Lessons that were public before anyone listened to which sounds their recordings say: ticket, ``fingerprint`` and the
# recordings known to be wrong. Their sounds are printed and do not count as passed, but they fail nothing while the
# lesson stays exactly as it is; a changed lesson gets the whole check, and its entry can go. This list only gets
# shorter: a new entry or a new fingerprint needs a decision of the owner of the course.
WAITING: dict[int, tuple[str, str, dict[str, str]]] = {
    1: (
        "#14110",
        "62ce97588ad1bb9a10221755be07e63859865abcf24115054a1412cb5c544732",
        {
            "dym.mp3": "the и of “дим” sounds like і",
            "dim.mp3 and dym.mp3": "“дім” and “дим” sound alike",
            "kyiv.mp3": "says “кию”, not “Київ”",
        },
    ),
}


def _is_redirect_stub(path: Path) -> bool:
    return bool(REDIRECT_META.search(path.read_text(encoding="utf-8", errors="ignore")[:1024]))


def find_lessons(dist: Path, data: Path) -> dict[int, list[Path]]:
    """Each lesson number with its built pages; an empty list when a lesson has data but no page."""
    folders = [re.fullmatch(r"lesson-(\d+)", path.name) for path in data.glob("lesson-*")]
    found: dict[int, list[Path]] = {int(match[1]): [] for match in folders if match}
    candidates = sorted({*dist.glob("**/a1-lesson-*/index.html"), *dist.glob("a1/lesson-*/index.html")})
    for path in candidates:
        if _is_redirect_stub(path):
            continue
        if match := PAGE.fullmatch(path.parent.name):
            found.setdefault(int(match[1]), []).append(path)
    return dict(sorted(found.items()))


def fingerprint(number: int, dist: Path, data: Path, receipts: Path) -> str:
    """Changes with the text, the exercises, the recordings or the receipt of a lesson."""
    places = {"data": data / f"lesson-{number:02d}", "audio": dist / AUDIO.format(number)}
    files = [(f"{kind}/{file.relative_to(top)}", file) for kind, top in places.items() for file in top.rglob("*")]
    files.append(("receipt", receipts / RECEIPT.format(number)))
    rows = [f"{name} {hashlib.sha256(file.read_bytes()).hexdigest()}" for name, file in files if file.is_file()]
    return hashlib.sha256("\n".join(sorted(rows)).encode()).hexdigest()


def _said_faults(number: int, faults: list[Fault], now: str) -> list[Fault]:
    """The faults of what the recordings say, less those of a lesson in ``WAITING``, which are only printed."""
    ticket, then, known = WAITING.get(number, ("", "", {}))
    if now != then:
        return faults
    for fault in [*(Fault(number, place, reason) for place, reason in known.items()), *faults]:
        print(f"not passed, waits for {ticket}: {fault}")
    return []


def _bad_recording_faults(
    number: int, dist: Path, sound: dict[str, object], now: str
) -> list[Fault]:
    """Refuse any recording whose SHA-256 matches BAD_RECORDING_HASHES (on disk or in receipt)."""
    _, then, _ = WAITING.get(number, ("", "", {}))
    if now == then:
        return []
    faults: list[Fault] = []
    seen: set[str] = set()
    audio_dir = dist / AUDIO.format(number)
    if audio_dir.is_dir():
        for audio_file in sorted(audio_dir.rglob("*")):
            if not audio_file.is_file():
                continue
            digest_hex = hashlib.sha256(audio_file.read_bytes()).hexdigest()
            reason = BAD_RECORDING_HASHES.get(digest_hex)
            if reason is not None:
                place = "/" + audio_file.relative_to(dist).as_posix()
                seen.add(place)
                faults.append(Fault(number, place, reason))
    for addr, fact in sorted(sound.items()):
        if addr in seen or not isinstance(fact, dict):
            continue
        raw_sha = fact.get("sha256")
        if isinstance(raw_sha, str) and raw_sha.lower() in BAD_RECORDING_HASHES:
            faults.append(Fault(number, addr, BAD_RECORDING_HASHES[raw_sha.lower()]))
    return faults


def _sound_check_run_faults(
    number: int, receipt: dict[str, Any], now: str, *, ignore_waiting: bool = False
) -> list[Fault]:
    """Refuse hand-typed sound receipts lacking matching --receipts main-server run provenance."""
    if not ignore_waiting:
        _, then, _ = WAITING.get(number, ("", "", {}))
        if now == then:
            return []
    sound = receipt.get("sound")
    if not isinstance(sound, dict) or not sound:
        return []
    expected_sha = sound_section_sha256(sound)
    run_meta = receipt.get("sound_check_run")
    if not isinstance(run_meta, dict):
        return [
            Fault(
                number,
                "receipt.json",
                "missing 'sound_check_run' provenance (run `scripts/a1_course/check.py --receipts` on the main server; hand-typed receipts do not pass)",
            )
        ]
    faults: list[Fault] = []
    run_id = run_meta.get("run_id")
    if not isinstance(run_id, str) or not SOUND_RUN_ID_RE.fullmatch(run_id.strip()):
        faults.append(Fault(number, "receipt.json", "sound_check_run 'run_id' must be an 8-128 char identifier"))
    runner = run_meta.get("runner")
    if not isinstance(runner, str) or not runner.strip():
        faults.append(Fault(number, "receipt.json", "sound_check_run 'runner' must name who ran --receipts"))
    if run_meta.get("host") != "main-server":
        faults.append(Fault(number, "receipt.json", "sound_check_run 'host' must be 'main-server'"))
    models = run_meta.get("models")
    if not isinstance(models, list) or not all(m in models for m in SOUND_CHECK_MODELS):
        faults.append(
            Fault(
                number,
                "receipt.json",
                f"sound_check_run 'models' must include {', '.join(SOUND_CHECK_MODELS)}",
            )
        )
    if expected_sha is not None and run_meta.get("sound_sha256") != expected_sha:
        faults.append(
            Fault(
                number,
                "receipt.json",
                "sound_check_run 'sound_sha256' does not match the current sound section; re-run --receipts",
            )
        )
    return faults


def _has_valid_sound_check_run(number: int, receipt: dict[str, Any]) -> bool:
    """Return True iff the existing receipt carries valid main-server provenance matching its sound section."""
    sound = receipt.get("sound")
    if not isinstance(sound, dict) or not sound:
        return False
    if _sound_check_run_faults(number, receipt, "", ignore_waiting=True):
        return False
    run_meta = receipt.get("sound_check_run")
    if not isinstance(run_meta, dict):
        return False
    recorded_at = run_meta.get("recorded_at")
    sound_ts = receipt.get("sound_recorded_at")
    if not isinstance(recorded_at, str) or not recorded_at.strip():
        return False
    return not (isinstance(sound_ts, str) and sound_ts.strip() and recorded_at.strip() != sound_ts.strip())


def aloud_faults(missing: list[dict], number: int, silent: list[tuple[str, str]]) -> list[Fault]:
    """Only an individual word with a reason may stay in print in an everyWordAloud lesson."""
    words = {_said(text) for text, reason in silent if reason and not _sentence(text)}
    faults = []
    for item in missing:
        text = str(item["text"])
        if not _sentence(text) and _said(text) in words:
            continue
        exercise = f", exercise {item['exercise']}" if item["exercise"] else ""
        place = f"{item['section']}{exercise}, {item['place']}"
        faults.append(Fault(number, place, f"“{text}” has no sound, so give it a recording of its own"))
    return faults


def _met_before(number: int, course: ModuleType, dist: Path, data: Path) -> set[str]:
    """The single words that earlier lessons with new letters gave with their meaning."""
    before = [row for row in course.table("lessons.tsv") if row["lesson"] < number]
    letters = {row["lesson"] for row in before if "letters" in teaching(row)}
    built = [data / f"lesson-{n:02d}/lesson.ts" for n, pages in find_lessons(dist, data).items() if n in letters and pages]
    return words_with_meaning([path for path in built if path.is_file()], SITE)


def check_lesson(
    number: int,
    pages: list[Path],
    course: ModuleType,
    dist: Path,
    data: Path,
    receipts: Path,
    write: bool = False,
    to_hear: list[tuple[str, Path, str]] | None = None,
    *,
    runner: str | None = None,
    run_id: str | None = None,
    host: str | None = None,
    raw_dir: Path | None = None,
    bulk_root: Path | None = None,
) -> list[Fault]:
    """The faults of one lesson. ``to_hear`` collects the recordings a person must listen to: word, file, reason."""
    row = next((row for row in course.table("lessons.tsv") if row["lesson"] == number), None)
    if row is None:
        return [Fault(number, "number", "the outline has no such lesson")]
    if len(pages) != 1:
        return [Fault(number, "page", f"the site has {len(pages)} pages for lesson-{number:02d}, not 1")]
    page, table, path = read_page(pages[0], number), course.table("words.tsv"), receipts / RECEIPT.format(number)
    if number >= FIRST_IMMERSION_LESSON:
        print(immersion_line(page, table, kind=row["kind"]))
    receipt = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    lesson_data = data / f"lesson-{number:02d}/lesson.ts"
    missing: list[dict] = []
    about = sources(page, lesson_data, SITE, missing)
    if page.native:
        about = newsounds.practice_sources(page, about, data, SITE, receipts)
    register, register_faults = checked_register(page, about, dist, receipts)
    recording_faults = newsounds.check(
        page, about, register, dist, path, receipt.get("sound", {}), bulk_root=bulk_root, data=data, site=SITE
    )
    if write and recording_faults:
        return [*register_faults, *recording_faults]
    voices = path.with_name("voices.tsv")
    silent = without_recording(voices)
    quiet = printed_only(silent)
    for text, reason in silent:
        note = "stays in print" if text in quiet.sentences else "has no recording"
        print(f"lesson {number}: note, “{text}” {note}: {reason}")
    stamp_faults: list[Fault] = []
    if write:
        if quiet.sentences:
            receipt["in_print"] = {text: reason for text, reason in silent if text in quiet.sentences}
        else:
            receipt.pop("in_print", None)
        known = receipt.get("ukrainian", {})
        if known.get("sha256") != digest(page) or "phrases" not in known:
            receipt["ukrainian"] = ask_dictionaries(page)
        prior_sound = receipt.get("sound", {})
        prior_valid = _has_valid_sound_check_run(number, receipt)
        # Only reuse cached sound measurements when the prior receipt already carries valid
        # main-server sound_check_run provenance; hand-typed sound facts must be re-measured and re-heard.
        known_sound = prior_sound if prior_valid else {}
        sound = listen(page, dist, known_sound, about)
        if pause_faults := prove_pauses(page, sound, register, raw_dir):
            # Missing raw material must not overwrite an existing verified receipt.
            return [*register_faults, *pause_faults]
        if not prior_valid and isinstance(prior_sound, dict):
            # Re-hearing discards untrusted model measurements, but a person's "listened"
            # settlement stays valid for any recording whose file hash, text and word did not change.
            for addr, fact in sound.items():
                prev = prior_sound.get(addr)
                if (
                    isinstance(fact, dict)
                    and isinstance(prev, dict)
                    and prev.get("listened") is True
                    and prev.get("sha256") == fact.get("sha256")
                    and prev.get("text") == fact.get("text")
                    and prev.get("word") == fact.get("word")
                ):
                    fact["listened"] = True
                    if "listener" in prev:
                        fact["listener"] = prev["listener"]
        if prior_valid and sound == prior_sound:
            # Reusing verified unchanged measurements must not rotate run_id or sound_recorded_at.
            receipt["sound"] = sound
        else:
            sound_changed = sound != prior_sound or "sound_recorded_at" not in receipt
            receipt["sound"] = sound
            if sound:
                heard_any = any(
                    isinstance(fact, dict) and "word" in fact and "stress" in fact
                    for fact in sound.values()
                )
                models_ran = [SOUND_MODEL, SOUND_STRESS_MODEL] if heard_any else []
                resolved_host = _resolve_sound_check_host(host)
                if resolved_host != "main-server":
                    if sound_changed:
                        receipt["sound_recorded_at"] = datetime.now(UTC).isoformat(timespec="seconds")
                    receipt.pop("sound_check_run", None)
                    stamp_faults.append(
                        Fault(
                            number,
                            "receipt.json",
                            f"refusing to stamp sound_check_run on {resolved_host!r}; run --receipts on the configured main server (LEARN_UKRAINIAN_SERVER_ROLE=main-server)",
                        )
                    )
                elif not models_ran:
                    if sound_changed:
                        receipt["sound_recorded_at"] = datetime.now(UTC).isoformat(timespec="seconds")
                    receipt.pop("sound_check_run", None)
                    stamp_faults.append(
                        Fault(
                            number,
                            "receipt.json",
                            "refusing to stamp sound_check_run because no recording was heard by the sound models",
                        )
                    )
                else:
                    receipt["sound_recorded_at"] = datetime.now(UTC).isoformat(timespec="seconds")
                    resolved_runner = (
                        runner.strip()
                        if isinstance(runner, str) and runner.strip()
                        else (
                            os.environ.get("LEARN_UKRAINIAN_DISPATCH_TASK_ID", "").strip()
                            or os.environ.get("USER", "").strip()
                            or "main-server-reviewer"
                        )
                    )
                    resolved_run_id = (
                        run_id.strip()
                        if isinstance(run_id, str) and run_id.strip()
                        else (os.environ.get("LEARN_UKRAINIAN_RUN_NONCE", "").strip() or uuid.uuid4().hex)
                    )
                    receipt["sound_check_run"] = {
                        "run_id": resolved_run_id,
                        "runner": resolved_runner,
                        "host": resolved_host,
                        "recorded_at": receipt["sound_recorded_at"],
                        "sound_sha256": sound_section_sha256(sound),
                        "models": models_ran,
                    }
            elif sound_changed:
                receipt["sound_recorded_at"] = datetime.now(UTC).isoformat(timespec="seconds")
        receipt["links"] = ask_links(page, receipt.get("links", {}))
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(receipt, ensure_ascii=False, indent=1)
        text = re.sub(r"\{[^{}]*\}", lambda row: re.sub(r"\s*\n\s*", " ", row[0]), text)  # one line for each word
        path.write_text(text + "\n", encoding="utf-8")
    verified = register if _has_valid_sound_check_run(number, receipt) else None
    if write:
        notes = stress_notes(receipt["sound"])
        unclear = sound_verdicts(page, receipt["sound"], about, verified, notes)[1]
        for place, reason in notes:
            print(f"lesson {number}: note, this doubt is settled: {place}: {reason}")
        for doubt in doubts(page, receipt["ukrainian"], table):
            print(f"lesson {number}: for a person: {doubt}")
        if to_hear is not None:
            to_hear += [
                (receipt["sound"][place].get("word", ""), dist / place[1:], reason) for place, reason in unclear
            ]
    lesson_fp = fingerprint(number, dist, data, receipts)
    joins = join_faults(page, dist, receipt.get("sound", {}), verified)
    return [
        *course_faults(page, row, table, course.LETTERS, quiet.missing_word),
        *text_faults(page, row["unit"]),
        *exercise_faults(page, row["unit"], page.meanings, quiet),
        *ukrainian_faults(page, receipt.get("ukrainian"), row, table, _met_before(number, course, dist, data)),
        *sound_faults(
            page, dist, receipt.get("sound", {}), about, table, silent,
            reasons=newsounds.practice_reasons(page, about, voices) if page.native else word_reasons(voices, about),
        ),
        *aloud_faults(missing, number, silent),
        *lesson_faults(page, about, allow_known=known_edition(page)),
        *register_faults,
        *recording_faults,
        *conversation_faults(page, about, dist, register, {"join": joins}),
        *page_faults(page, about, dist),  # apart, so that KNOWN_FAULTS cannot allow it
        *piece_faults(page),
        *_bad_recording_faults(number, dist, receipt.get("sound", {}), lesson_fp),
        *stamp_faults,
        *_sound_check_run_faults(number, receipt, lesson_fp),
        *_said_faults(number, said_faults(page, receipt.get("sound", {}), about, verified), lesson_fp),
        *link_faults(page, dist, receipt.get("links", {})),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.a1_course.check\n"
        "  .venv/bin/python -m scripts.a1_course.check 1 2 --dist site/dist\n"
        "  .venv/bin/python -m scripts.a1_course.check --immersion\n"
        "  .venv/bin/python -m scripts.a1_course.check 1 --receipts --raw-dir takes --page doubts.html\n"
        "Outputs: one immersion line per built lesson from lesson 10 and one line per fault on stdout.\n"
        "With --receipts it also asks the\n"
        "local dictionaries about new or changed Ukrainian, measures and listens to new recordings on this machine and\n"
        "opens every link; it writes lesson-NN/receipt.json in plans/a1-course/lessons.\n"
        "Exit codes: 0 no fault, 1 at least one fault, 2 wrong use or no built site.\n"
        "Related: plans/a1-course/README.md, issue #14360",
    )
    parser.add_argument(
        "lesson", nargs="*", type=int,
        help="lesson numbers (e.g. 1 2); by default check every lesson, keeping the rule of unchanged receipts",
    )
    parser.add_argument("--dist", type=Path, default=ROOT / "site/dist", help="the built site (default: site/dist)")
    parser.add_argument("--immersion", action="store_true", help="print only the immersion curve for built lessons")
    parser.add_argument("--data", type=Path, default=ROOT / "site/src/data/a1/lessons", help=argparse.SUPPRESS)
    parser.add_argument(
        "--receipts",
        action="store_true",
        help="renew missing and old receipts (needs the dictionaries, the network and time)",
    )
    parser.add_argument(
        "--raw-dir", type=Path, help="with --receipts: folder with recorded.jsonl and raw WAVs for pauses and fast ends (default: none)"
    )
    parser.add_argument(
        "--page", type=Path, help="with --receipts: write a page that plays each recording a person must listen to"
    )
    parser.add_argument("--runner", default=None, help="with --receipts: reviewer identity recorded in sound_check_run")
    parser.add_argument("--run-id", default=None, help="with --receipts: explicit run identifier recorded in sound_check_run")
    parser.add_argument("--receipt-dir", type=Path, default=COURSE / "lessons", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.immersion and (args.receipts or args.page or args.raw_dir):
        parser.error("--immersion cannot be combined with receipt or listening-page options")
    if args.raw_dir and not args.receipts:
        parser.error("--raw-dir requires --receipts")
    if not (args.dist / "index.html").is_file():
        print(f"check: no built site in {args.dist}; run `npm run build:shell` in site/ first", file=sys.stderr)
        return 2
    lessons = find_lessons(args.dist, args.data)
    if unknown := set(args.lesson) - lessons.keys():
        print(f"check: no lesson {', '.join(map(str, sorted(unknown)))} in {args.data}", file=sys.stderr)
        return 2
    chosen = {number: pages for number, pages in lessons.items() if not args.lesson or number in args.lesson}
    course = tables()
    if args.immersion:
        words = course.table("words.tsv")
        kinds = {row["lesson"]: row["kind"] for row in course.table("lessons.tsv")}
        for number, pages in chosen.items():
            if number not in kinds:
                print(f"check: lesson {number} is missing from lessons.tsv", file=sys.stderr)
                return 2
            if len(pages) > 1:
                print(f"check: multiple built pages for lesson {number}", file=sys.stderr)
                return 2
            if pages:
                print(immersion_line(read_page(pages[0], number), words, kind=kinds[number]))
        return 0
    to_hear: list[tuple[str, Path, str]] = []
    faults = [
        fault
        for number, pages in chosen.items()
        for fault in check_lesson(
            number,
            pages,
            course,
            args.dist,
            args.data,
            args.receipt_dir,
            args.receipts,
            to_hear,
            runner=args.runner,
            run_id=args.run_id,
            raw_dir=args.raw_dir,
            bulk_root=ROOT if not args.lesson and not args.receipts else None,
        )
    ]
    if args.page:
        args.page.write_text(listening_page(to_hear), encoding="utf-8")
    for fault in faults:
        print(fault)
    print(f"{len(faults)} fault(s) in {len(chosen)} lesson(s)")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
