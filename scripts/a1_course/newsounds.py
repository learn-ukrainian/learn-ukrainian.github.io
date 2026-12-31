"""Which recordings a learner can play in a new or revised A1 lesson."""

from __future__ import annotations

import csv
import io
import re
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from scripts.a1_course import recordings, sound
from scripts.a1_course.page import Fault, Page

FIRST_DAY = date(2026, 12, 28)
REPLACE = "replace with Anna Ohoiko, a credited Commons recording or a new single take"
# The licences of Commons for recordings, with an optional country and the short page (deed) in a language.
LICENCE_PATH = re.compile(
    r"/(?:licenses/(?:by|by-sa)/[1-4]\.\d(?:/[a-z]{2,3})?|publicdomain/(?:zero|mark)/1\.0)(?:/(?:deed(?:\.[a-z-]+)?)?)?", re.I
)
# A 32-byte digest has 43 unpadded base64url characters, with two zero bits in the last one.
RAW = re.compile(r"[0-9a-f]{64}|sha256-b64:[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]")


def _borrowed_rows(text: str, keys: set[str]) -> list[dict[str, str]]:
    """Compare only the rows for borrowed sounds, even if another row in their register changed."""
    reader = csv.DictReader(io.StringIO(text), delimiter="\t")
    return [row for row in reader if row.get("file") in keys]


def _unchanged(root: Path, path: Path, files: dict[str, str], facts: dict[str, Any]) -> bool:
    """Only the very same receipt on the base, for the same lesson and sounds, can keep the earlier rule."""
    base = recordings.base_ref()
    if not path.is_file() or files.keys() != facts.keys():
        return False
    for address, words in files.items():
        fact = facts[address]
        if not isinstance(fact, dict) or fact.get("text") != words or not fact.get("sha256"):
            return False
    try:
        relative = path.relative_to(root)
        paths = [
            str(relative), str(relative.with_name(recordings.REGISTER)), str(relative.with_name("voices.tsv")),
            f"site/src/data/a1/lessons/{path.parent.name}",
            f"site/public/audio/a1/{path.parent.name}",
            *(f"site/public{address}" for address in files),
        ]
        borrowed: dict[str, set[str]] = {}
        for address in files:
            file = Path(address)
            if file.parent.name != path.parent.name:
                owner = relative.parent.parent / file.parent.name
                borrowed.setdefault(str(owner / recordings.REGISTER), set()).add(address.removeprefix("/"))
                borrowed.setdefault(str(owner / "voices.tsv"), set()).add(file.stem)
        def git(*args: str) -> bytes:
            return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.DEVNULL, timeout=30)

        previous = git("show", f"{base}:{relative}")
        if previous != path.read_bytes():
            return False
        inputs = [*paths, *borrowed]
        changed = git("diff", "-z", "--name-only", "--no-renames", base, "--", *inputs)
        extra = git("ls-files", "-z", "--others", "--exclude-standard", "--", *inputs)
        for name in (changed + extra).decode().split("\0"):
            if not name:
                continue
            if name not in borrowed:
                return False
            old = git("show", f"{base}:{name}").decode()
            current = (root / name).read_text(encoding="utf-8")
            if _borrowed_rows(old, borrowed[name]) != _borrowed_rows(current, borrowed[name]):
                return False
        return True
    except (OSError, ValueError, csv.Error, subprocess.SubprocessError):
        return False


def _voice(name: str) -> str:
    """A take names Leda, while the cast credits computer-Leda."""
    return " and ".join(part.removeprefix("computer-") for part in name.split(" and "))


def _recipe(row: recordings.Row, cast: str, declared: str, words: str, count: int) -> str:
    try:
        day = date.fromisoformat(row["date"])
    except ValueError:
        return "missing or unreadable recording date"
    if day.isoformat() != row["date"]:
        return "use a recording date in YYYY-MM-DD"
    if day < FIRST_DAY:
        return "recorded before 28 December 2026"
    if not row["model"].strip() or row["model"].strip().lower() == recordings.UNKNOWN:
        return "no model named"
    if row["way"] == "list":
        if len(sound._said(words).split()) != 1 or count > 7:
            return "a word list must have at most seven single words per raw take"
    elif row["way"] not in {"conversation", "phrase"}:
        return "use one unbroken phrase or a whole conversation or a line cut from it"
    if not row["instruction"].strip():
        return "no recording instruction"
    if not RAW.fullmatch(row["raw_sha256"]):
        return "needs the SHA-256 of exactly one raw take"
    voice = _voice(row["voice"])
    if not voice.strip() or any(_voice(name) != voice for name in (cast, declared) if name):
        return f"the take's voice “{row['voice']}” must match lesson.ts and voices.tsv"
    return ""


def _whole_podorozhi(source: str, mp3: Path, fact: dict[str, Any]) -> bool:
    """A person's dialogue that nobody may change: only the publisher's own file counts, never a copy of it."""
    digest = recordings._sha256(mp3) if mp3.is_file() else fact.get("sha256")
    return source.startswith(sound.PODOROZHI) and digest in sound.PODOROZHI_WHOLE


def _file_page(address: str) -> str:
    """The name in the address of one Commons file page, or nothing if it is any other address."""
    name = unquote(address.removeprefix(sound.COMMONS))
    whole = address.startswith(sound.COMMONS) and not re.search(r"[?#\s]", address)
    return name if whole and name.isprintable() and not re.search(r"[/\\]|\.\.", name) else ""


def _licence(address: str) -> bool:
    """The address is a Creative Commons licence or public domain page and nothing else."""
    if not re.fullmatch(r"[!-~]+", address) or "?" in address or "#" in address:
        return False
    try:
        parts = urlsplit(address)
    except ValueError:
        return False
    return parts.scheme == "https" and parts.netloc == "creativecommons.org" and bool(LICENCE_PATH.fullmatch(parts.path))


def _credited_commons(source: str, voice: str, row: dict[str, str]) -> bool:
    """A person's recording on Wikimedia Commons: voices.tsv names its file page, its speaker and its licence."""
    speaker = (row.get("speaker") or "").strip()
    return (
        bool(_file_page(source))
        and _file_page((row.get("original") or "").strip()) == _file_page(source)
        and bool(speaker)
        and not speaker.startswith("computer-")
        and speaker == voice
        and _licence((row.get("licence") or "").strip())
    )


def _cast_sources(folder: Path) -> dict[str, recordings.Row]:
    """New takes have a cast entry before they have a lesson.ts export. Require one unambiguous source."""
    try:
        rows = sound.voice_rows(folder / "voices.tsv")
        register = recordings.read_register(folder / recordings.REGISTER)
    except (OSError, ValueError, csv.Error):
        return {}  # checked_register and check report the unreadable file
    counts = Counter((row.get("file") or "").strip() for row in rows)
    found = {}
    for row in rows:
        name, voice, text, source = ((row.get(k) or "").strip() for k in ("file", "speaker", "text", "original"))
        if not name or counts[name] != 1 or not voice or not text:
            continue
        take = register.get(f"audio/a1/{folder.name}/{name}.mp3", {})
        reason = (row.get("reason") or source).strip().lower()
        if (reason in {"none exists", "wrong stress", "unclear vowel"} and sound.google_voices(voice)
                and take.get("model", "").startswith("gemini-") and _voice(take.get("voice", "")) == _voice(voice)):
            source = sound.GEMINI
        if ((source == sound.GEMINI and sound.google_voices(voice))
                or (source.startswith(sound.ANNA) and voice == "Anna Ohoiko")
                or _credited_commons(source, voice, row)):
            found[name] = {"source": source, "voice": voice, "uk": text}
    return found


def practice_sources(
    page: Page, local: dict[str, recordings.Row], data: Path, site: Path, lessons: Path
) -> dict[str, recordings.Row]:
    """Resolve the files in the rendered practice, not identically named files in the older lesson."""
    files = recordings.played(page)
    page.transcripts.clear()
    stems = Counter(Path(addr).stem for addr in files)
    own = f"lesson-{page.lesson:02d}"
    owners: dict[str, dict[str, recordings.Row]] = {}
    found = {}
    for address in sorted(files):
        match = recordings.AUDIO_FILE.fullmatch(address.removeprefix("/"))
        name = Path(address).stem
        if not match or stems[name] != 1:
            continue  # unknown or ambiguous credit fails the source check
        folder = match[1]
        if folder not in owners:
            path = data / folder / "lesson.ts"
            declared = local if folder == own else sound.sources(page, path, site) if path.is_file() else {}
            owners[folder] = {**_cast_sources(lessons / folder), **declared}
        if item := owners[folder].get(name):
            found[name] = item
            if item.get("uk"):
                page.transcripts[address] = item["uk"]
    return found


def practice_reasons(page: Page, about: dict[str, recordings.Row], voices: Path) -> set[str]:
    """Only the cast belonging to this file can explain why a human take was unavailable."""
    by_owner: dict[str, dict[str, recordings.Row]] = {}
    for address in recordings.played(page):
        match = recordings.AUDIO_FILE.fullmatch(address.removeprefix("/"))
        name = Path(address).stem
        if match and name in about:
            by_owner.setdefault(match[1], {})[name] = about[name]
    allowed = set()
    for folder, items in by_owner.items():
        try:
            allowed.update(sound.word_reasons(voices.parent.parent / folder / "voices.tsv", items))
        except (OSError, ValueError, csv.Error):
            continue  # check reports unreadable casts, and no reason is accepted
    return allowed


def _sequences(page: Page) -> list[Fault]:
    """DialogueBox plays its exchanges in order when it has no whole recording, also in a role-play. Only a talk with
    ``conversation: false`` shows no button for all of it."""
    faults = []
    for part in page.components:
        whole = part.props.get("conversation")
        if part.name != "DialogueBox" or whole or whole is False:
            continue
        lines = [line["audioUrl"] for line in part.props.get("exchanges") or [] if line.get("audioUrl")]
        if len(lines) > 1:
            faults.append(Fault(page.lesson, part.place, f"one button plays {', '.join(lines)} in sequence; use one take"))
    return faults


def check(
    page: Page,
    about: dict[str, recordings.Row],
    register: dict[str, recordings.Row],
    dist: Path,
    path: Path,
    facts: dict[str, Any],
    *,
    bulk_root: Path | None = None,
    data: Path | None = None,
    site: Path | None = None,
) -> list[Fault]:
    """Read the actual page, never a list supplied by the receipt. Without MP3s use its hashes, not its dates."""
    files = recordings.played(page)
    if bulk_root is not None and _unchanged(bulk_root, path, files, facts):
        return []
    faults = _sequences(page)
    owners: dict[str, dict[str, recordings.Row]] = {path.parent.name: about}
    stems = Counter(Path(address).stem for address in files)
    casts: dict[str, dict[str, dict[str, str]]] = {}
    unreadable: set[str] = set()
    counts = Counter(recordings._raw_digest(row["raw_sha256"]) for row in register.values() if row["way"] == "list")
    for address, label in sorted(files.items()):
        file = address.removeprefix("/")
        audio = Path(file)
        valid = recordings.AUDIO_FILE.fullmatch(file)
        folder = audio.parent.name if valid else ""
        # A lesson can supply a borrowed file's credit under its key only when that key names one address.
        if valid and stems[audio.stem] == 1 and audio.stem in about:
            item = about[audio.stem]
        elif valid:
            owner = data / folder / "lesson.ts" if data is not None else None
            if folder not in owners:
                owners[folder] = sound.sources(page, owner, site) if owner and site and owner.is_file() else {}
            item = owners[folder].get(audio.stem, {})
        else:
            item = {}
        source = item.get("source", "")
        if not isinstance(source, str):
            source = ""
        row = register.get(file)
        if folder not in casts:
            voices = path.parent.parent / folder / "voices.tsv"
            try:
                casts[folder] = {r["file"]: r for r in sound.voice_rows(voices) if r.get("file")}
            except (OSError, ValueError, csv.Error):
                casts[folder] = {}
                unreadable.add(folder)
        cast_row = casts[folder].get(audio.stem, {})
        cast = cast_row.get("speaker") or ""
        fact = facts.get(address, {})
        if not isinstance(fact, dict):
            fact = {}
        words = item.get("uk") or label or "unknown"
        if not valid:
            reason = "use the recording's full /audio/a1/lesson-NN/FILE.mp3 address"
        elif folder in unreadable:
            reason = "cannot read the cast in voices.tsv"
        elif item.get("joined"):
            reason = "joined from parts"
        elif not row and (source.startswith(sound.ANNA) or _whole_podorozhi(source, dist / file, fact)):
            continue
        elif not row and source.startswith(sound.COMMONS):
            if _credited_commons(source, item.get("voice", ""), cast_row):
                continue
            reason = "voices.tsv must name the Commons file page (original), the speaker as in lesson.ts and the licence address"
        elif not row:
            reason = "no recording row in the file's recordings.tsv"
        elif source not in sound.COMPUTER_SOURCES:
            reason = "the register names a computer take but lesson.ts gives no matching computer source"
        else:
            count = counts[recordings._raw_digest(row["raw_sha256"])]
            reason = _recipe(row, cast, item.get("voice", ""), words, count)
            if not reason:
                mp3 = dist / file
                digest = recordings._sha256(mp3) if mp3.is_file() else fact.get("sha256")
                if not digest or digest != row["sha256"]:
                    reason = "the recording does not match the SHA-256 in recordings.tsv"
        if not reason:
            if fact.get("raw_pauses"):
                print(f"lesson {page.lesson}: {address}: pause at a cut in one raw take")
            continue
        speaker = cast or item.get("voice") or (row or {}).get("voice") or "unknown"
        day = (row or {}).get("date") or "unknown"
        detail = f"“{words}”, {speaker}, {source or 'unknown'}, {day}"
        faults.append(Fault(page.lesson, address, f"{detail} — {reason}; {REPLACE}"))
    return faults
