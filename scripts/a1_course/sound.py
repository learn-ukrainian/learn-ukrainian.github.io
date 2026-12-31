"""Sound of an A1 lesson: every Ukrainian word has a recording with a source, and the recording is whole and as loud
as its neighbours. A model listens once to each recording: one that says something else stops the lesson, and what is
doubtful goes to a person. The rules for that are in ``vowels``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
import subprocess
import sys
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from bs4.element import Tag

from scripts.a1_course import vowels
from scripts.a1_course.exercises import PrintedOnly, completed, picture_text
from scripts.a1_course.page import ACUTE, CYRILLIC, EXERCISE, HEADINGS, Fault, Page, plain, read_page, spoken_line
from scripts.a1_course.ukrainian import APOSTROPHE, WHOLE_WORD, page_words, words

RATE = 16_000
GAP_RATE = 24_000
FRAME_MS = 5
JOIN_MS = 20
MAX_PAUSE_MS = 700
VOWEL_LABEL = "Play the vowel "  # the button of a bare vowel; the page shows the letter alone
CUT_SLACK_MS = 50  # the cutter's point may lie this far beside the digital silence of the raw take
LONGEST_WAIT = 0.35  # seconds before the word starts
LOUDER = 5.0  # dB from the middle of the lesson
CUT = -25.0  # dB: a whole recording begins and ends much quieter than its loudest moment
SOUND_FILE = re.compile(r"\.(?:mp3|m4a|og[ag]|opus|wav)$")
TWO = " | "
ANNA = "https://www.ukrainianlessons.com/"  # Anna Ohoiko's recordings, credited by her name
LICENCE = re.compile(r"creativecommons\.org/(?:licenses/[a-z-]+/\d|publicdomain/(?:zero|mark)/\d)")
COMMONS = "https://commons.wikimedia.org/wiki/File:"  # credited by a link to the file beside a link to its licence
# Dialogues of the free course PodorozhiUA, credited like a file on Commons. Their licence (CC BY-NC-ND) allows only the
# whole, unchanged file, so nobody may make one louder or cut the silence before it.
PODOROZHI = "https://podorozhiua.com/"
# SHA-256 of their files as the publisher gives them. Nobody can hear from a copy that a line is missing.
PODOROZHI_WHOLE = {
    "dc9be1fce9da66ea6dd3624173109dee5388c33dc1b01dee28d6c9fbebc2b575",  # wp-content/uploads/2018/08/1.3-4-audio.mp3
}
# Our own computer voice, for whole lines that no person has recorded freely. The page must say that a computer speaks.
COMPUTER = "https://huggingface.co/datasets/Morkon/holos-voices-uk-cc0"
GEMINI = "https://ai.google.dev/gemini-api/docs/speech-generation"
COMPUTER_SOURCES = (COMPUTER, GEMINI)
# Olha. A voice made for the course has no name to print, so its credit says MADE instead.
MADE_VOICES = {"voice_h5mqoljvmpq9"}
MADE = "made for this course"
GOOGLE_VOICES = tuple(
    f"computer-{name}"
    for name in ("Achernar", "Achird", "Aoede", "Autonoe", "Gacrux", "Laomedeia", "Leda", "Puck", "Sulafat", "Umbriel", "Zephyr", *MADE_VOICES)
)
NO_RECORDING = "no recording"  # the speaker, in a lesson's voices.tsv, of a word that nobody has recorded well
MOST_SILENT = 5  # such words in one lesson
ONE_WORD_LINE = re.compile(rf"[\u0400-\u04ff{ACUTE}][»”\"’']*[.!?]")  # “Добра́ніч!” is a whole line, “ка́ва” is a word
# What plays a line of a conversation, or an answer that may be one. Exercises about letters and single words, and tiles
# that play when they are tapped, are not among them: people read their words.
ANSWERS = {"DialogueBox", "Quiz", "FillIn", "TrueFalseQuestion", "UnjumbleQuestion", "TypeWords", "Order"}
# “в” in “в Києві”, “в «Школі»” and “в (новій) школі”, not in “в, у”, “а б в” or the label “в — літера”. A space
# may follow the opening mark, because the page is read with one before each play button.
BEFORE_A_WORD = re.compile(
    r"""(?<![\w'])([а-щьюяєіїґ])\s[\s«„“”‟"‘‚'‹(\[*]*(?=[а-щьюяєіїґ][а-щьюяєіїґ'-])"""
)


def _letters(text: str) -> str:
    return " ".join(re.findall(r"[\w']+", APOSTROPHE.sub("'", plain(text))))


def _said(text: str) -> str:
    """The Ukrainian of a label in one normal form, one-letter words too: “Play Я!” is “я”."""
    return " ".join(word for word in _letters(text).split() if CYRILLIC.search(word))


def _played(value: Any) -> Iterator[tuple[str, str]]:
    """Each recording in the data of a component: its address and the text it is given for. ``whole`` of a MatchUpAloud
    names only the right side of a pair, not what the recording says, so its recordings have no text here."""
    for key, item in value.items() if isinstance(value, dict) else enumerate(value):
        if key == "whole" and isinstance(item, dict):
            yield from ((address, "") for address in item.values())
        elif isinstance(item, str) and SOUND_FILE.search(item):
            said = value.get("text") or value.get("key_word") if isinstance(value, dict) else None
            yield item, said or str(key)  # a list of sounds is written as {text: address}
        elif isinstance(item, dict | list):
            yield from _played(item)


def _label(button: Tag) -> str:
    label = " ".join(button.get_text().split())
    name = str(button.get("aria-label") or "")
    return next((text for text in (label, name) if words(text)), label if _said(label) else name)


def _buttons(page: Page) -> Iterator[tuple[Tag, str, str]]:
    """Keep the text of the recording separate from a gloss or a word reviewed in context."""
    buttons = page.soup.select("main button[data-say]")
    if not page.native:
        for button in buttons:
            yield button, str(button["data-say"]), _label(button)
        return
    uses = []
    lines = dict(page.transcripts)
    for button in buttons:
        address = str(button["data-say"])
        label = _label(button)
        if button.css.match(".review-word") and (samples := button.select(":scope > [lang=uk]")):
            label = " ".join(sample.get_text(strip=True) for sample in samples)
        pair = label.split()
        if (len(pair) == 2 and len(pair[0]) == 1 and pair[0].isupper() and pair[0].lower() == pair[1]
                and button.css.match(".pairs button, .alphabet button, h2 .sound.word")):
            label = pair[1]
        if button.css.match(".face, .listen") and _sentence(label):
            lines.setdefault(address, label)
        uses.append((button, address, label))
    for button, address, label in uses:
        line = lines.get(address, "")
        # A word-list entry can replay the sentence containing it. Match whole words, not substrings.
        if line and _said(label):
            if (
                (button.css.match(".review-word") and f" {_said(label)} " in f" {_said(line)} ")
                or (button.css.match(".word") and "-" in label and _said(label.replace("-", "")) == _said(line))
            ):
                label = line
            elif button.css.match(".phrase > .word") and _sentence(line) and button.parent:
                # Adjacent word buttons can share a phrase take. Check the full text in display order.
                group = button.parent.find_all("button", attrs={"data-say": address}, recursive=False)
                if _said(" ".join(_label(b) for b in group)) == _said(line):
                    label = line
        yield button, address, label


def _labels(page: Page) -> Iterator[tuple[str, str]]:
    """Every use of a recording, before labels differing only in punctuation or stress are combined."""
    for _, address, label in _buttons(page):
        yield address, label
    for part in page.components:
        yield from _played(part.props)


# The people of the course.
MEN = {"Andrii", "Anton", "Dad", "Ivan", "Pavlo", "Dmytro", "Marko", "Denys", "Man", "Nazar"}
WOMEN = {"Olena", "Mariia", "Nina", "Nina Melnyk", "Mum", "Vira", "Oksana", "Anna", "Girl", "Woman", "Editor", "Olha"}
COURSE_PEOPLE = MEN | WOMEN | {"Boy"}
SPEAKER_NAMES = {
    "Андрій": "Andrii", "Антон": "Anton", "Денис": "Denys", "Дмитро": "Dmytro", "Іван": "Ivan",
    "Марко": "Marko", "Марія": "Mariia", "Назар": "Nazar", "Ніна": "Nina", "Ніна Коваленко": "Nina",
    "Nina Kovalenko": "Nina", "Ніна Мельник": "Nina Melnyk", "Олена": "Olena", "Ольга": "Olha",
    "Павло": "Pavlo", "Віра": "Vira", "Мама": "Mum", "Тато": "Dad", "Хлопчик": "Boy",
    "Чоловік": "Man", "Редактор": "Editor",
}  # fmt: skip
LEARNER = "You"
READS = re.compile(r" (?:reads|says|asks|answers|writes)$")


@dataclass(frozen=True)
class Turn:
    """What one person says in a conversation, and the recordings that play it."""

    speaker: str
    text: str
    addresses: tuple[str, ...]
    cell: Tag | None = None
    own: bool = False  # the learner's own line in a role-play, which may be silent


def _whole_below(page: Page, table: Tag, turns: list[Turn]) -> str | None:
    """The recording whose button is the next one below this table in the same part of the lesson, if it says all of these
    lines. Tables of one recording share the button below the last of them."""
    below, part = {id(tag) for tag in table.find_all_next("astro-island")}, table.find_parent("section")
    whole = next((c for c in page.components
                  if c.name == "WholeConversation" and id(c.html) in below and c.html.find_parent("section") is part), None)  # fmt: skip
    said = f" {_letters(str(whole.props.get('text') or ''))} " if whole else ""
    return str(whole.props["url"]) if whole and all(f" {_letters(turn.text)} " in said for turn in turns) else None


def conversations(
    page: Page, *, by_playback: bool = False, whole_files: dict[str, list[Turn]] | None = None
) -> Iterator[tuple[str, list[Turn]]]:
    """Each conversation and its place: a DialogueBox, or rows of speaker, Ukrainian and English in the tables of an
    exercise or of a whole part of the lesson, whose smaller headings only divide the scene. A row may lack the English
    when its speaker is known or has it elsewhere on the page. “Nina reads” in the place of a name is Nina. A table with
    a head compares words. The take check uses ``by_playback`` to keep each table with its own whole recording, above it
    or with ``linesFirst`` below it, separate and skip a speaking exercise that explicitly opts out.
    With ``whole_files`` collect the lines of each whole recording as well, including its use in an exercise."""

    def name(speaker: str) -> str:
        label = READS.sub("", " ".join(speaker.split()).removesuffix(":").rstrip()).replace(ACUTE, "")
        return SPEAKER_NAMES.get(label, label)

    def speaker_cell(cell: Tag) -> bool:
        label = name(cell.get_text())
        return bool(re.search("[A-Za-z]", label)) and not CYRILLIC.search(label)

    if page.native:
        for dialogue in page.soup.select("main .dialogue"):
            turns = []
            who = ""
            for row in dialogue.select(":scope > .turn"):
                if speaker := row.select_one(".who"):
                    who = name((speaker.select_one("[lang=uk]") or speaker).get_text().split("·")[0])
                # The portrait plays the complete line. A disabled portrait is silent even if drills play.
                face = row.select_one(".sound.face")
                buttons = [face] if face else row.select(".line button[data-say]")
                urls = tuple(dict.fromkeys(str(b["data-say"]) for b in buttons if b.get("data-say")))
                text = " ".join(spoken_line(line) for line in row.select(".line"))
                turns.append(Turn(who, text, urls, row))
            if turns:
                whole_button = dialogue.select_one(":scope > .conversation[data-say]")
                if whole_files is not None and whole_button:
                    whole_files.setdefault(str(whole_button["data-say"]), []).extend(turns)
                heading = dialogue.find_previous(HEADINGS)
                yield " ".join(heading.get_text().split()) if heading else "top of the page", turns

    for part in page.components:
        if part.name == "DialogueBox" and not (by_playback and part.props.get("conversation") is False):
            role_play = part.props.get("conversation") is False
            turns = []
            for line in part.props.get("exchanges") or []:
                who = name(line.get("speaker") or "")
                sounds = (line.get("audioUrl") or "",)
                turns.append(Turn(who, line.get("text") or "", sounds, own=role_play and who == LEARNER))
            whole = part.props.get("conversation")
            if whole_files is not None and isinstance(whole, dict) and whole.get("url"):
                whole_files.setdefault(whole["url"], []).extend(turns)
            yield part.place, turns
    tables = [
        (table, [cells for row in table.find_all("tr") if len(cells := row.find_all("td")) in (2, 3)])
        for table in page.soup.select("main table")
        if not table.find("th")
    ]
    tables = [
        (table, [c for c in rows if speaker_cell(c[0]) and CYRILLIC.search(c[1].get_text())]) for table, rows in tables
    ]
    speakers = COURSE_PEOPLE | {
        name(c[0].get_text()) for _, rows in tables for c in rows if len(c) == 3 and c[2].get_text().strip()
    }
    scenes: dict[str, list[Turn]] = {}
    takes: dict[str, tuple[str, list[Turn]]] = {}  # by the recording below the tables
    lines_first = page.soup.select_one("[data-lines-first]") is not None
    for table, rows in tables:
        turns = [
            Turn(who, c[1].get_text(), tuple(str(b["data-say"]) for b in c[1].select("button[data-say]")), c[1])
            for c in rows
            if (who := name(c[0].get_text())) in speakers
        ]
        heading = table.find_previous(HEADINGS)
        if by_playback and turns and lines_first and (whole := _whole_below(page, table, turns)):
            place = " ".join(heading.get_text().split()) if heading else "top of the page"
            takes.setdefault(whole, (place, []))[1].extend(turns)
            continue
        if by_playback and turns and not lines_first:
            preceding = table.find_previous_sibling()
            if preceding and preceding.css.match("div.row") and (button := preceding.select_one("button[data-whole][data-say]")):
                if whole_files is not None:
                    whole_files.setdefault(str(button["data-say"]), []).extend(turns)
                yield " ".join(heading.get_text().split()) if heading else "top of the page", turns
                continue
        if heading and not EXERCISE.match(" ".join(heading.get_text().split())):
            heading = table.find_previous("h2") or heading
        place = " ".join(heading.get_text().split()) if heading else "top of the page"
        scenes.setdefault(place, []).extend(turns)
    if whole_files is not None:
        for address, (_, lines) in takes.items():
            whole_files.setdefault(address, []).extend(lines)
    yield from takes.values()
    yield from ((place, turns) for place, turns in scenes.items() if turns)


def _lone_words(page: Page) -> set[str]:
    """Recordings that play a single word somewhere on the page. A sentence of one word is none, and neither is a whole
    turn of a conversation, in its own place or as an answer that quotes it. A word card beside it still is one."""
    turns = [(vowels.letters(turn.text), turn.cell) for _, talk in conversations(page) for turn in talk]
    said, by_cell = {text for text, _ in turns}, {id(cell): {text} for text, cell in turns if cell}
    # Each use with the turns that it may repeat: a button in a table only the turn of its own cell.
    uses = [
        (address, label, by_cell.get(id(button.find_parent(class_="turn") if page.native else button.find_parent("td")), set()))
        for button, address, label in _buttons(page)
    ]
    uses += [(*use, said if part.name in ANSWERS else set()) for part in page.components for use in _played(part.props)]
    return {
        address
        for address, text, may_repeat in uses
        if _said(text) and not _sentence(text) and not ONE_WORD_LINE.search(text)
        and vowels.letters(text) not in may_repeat
    }  # fmt: skip


def recordings(page: Page) -> dict[str, str]:
    """Address of each recording on the page, with the Ukrainian text it is given for; two texts are joined by TWO."""
    found: dict[str, dict[str, str]] = {}
    for address, text in _labels(page):
        texts, key = found.setdefault(address, {}), _said(text)
        if key not in texts or (ACUTE in text and ACUTE not in texts[key]):  # the first one that shows the stress
            texts[key] = text
    chosen = {}
    for address, texts in found.items():  # a word before the letter it shows, a letter before “Play”
        said = [text for text in texts.values() if words(text)] or [text for key, text in texts.items() if key]
        chosen[address] = TWO.join(said or [*texts.values()][:1])
    return chosen


def _played_elsewhere(page: Page, dist: Path, addresses: set[str]) -> set[str]:
    """Those of the addresses that the built page of another lesson plays. Naming a file is not playing it."""
    found: set[str] = set()
    for path in sorted(dist.glob("a1/lesson-*/index.html")) if addresses else ():
        number = path.parent.name.removeprefix("lesson-")
        if not number.isdecimal() or int(number) == page.lesson:
            continue
        text = path.read_text(encoding="utf-8")
        if any(address in text for address in addresses - found):  # parsing every page would be slow
            found |= addresses & recordings(read_page(path, int(number))).keys()
    return found


def compared(page: Page, word: dict[str, str]) -> list[tuple[str, str]]:
    """Compare every near pair in one exercise, even in questions with different options."""
    found: dict[tuple[str, str], None] = {}
    for exercise in page.exercises:
        played = exercise.recordings | {address for part in exercise.parts for address, _ in _played(part.props)}
        for pair in combinations(sorted(played & word.keys()), 2):
            if vowels.told_apart(*(word[address] for address in pair)) is not None:
                found[pair] = None
    return [*found]


def _samples(path: Path, *rates: int) -> list[Any]:
    """Decode once, keeping the sound check's 16 kHz samples and the audit's 24 kHz float samples."""
    import av
    import numpy

    readers = [av.AudioResampler(format="s16" if rate == RATE else "flt", layout="mono", rate=rate) for rate in rates]
    blocks: list[list[Any]] = [[] for _ in rates]
    try:
        with av.open(str(path)) as file:
            for frame in [*file.decode(audio=0), None]:
                # PyAV can consume a frame when it pushes it into a filter graph.
                for index, (reader, parts) in enumerate(zip(readers, blocks, strict=True)):
                    sample = frame
                    if frame is not None and index < len(readers) - 1:
                        sample = av.AudioFrame.from_ndarray(frame.to_ndarray(), format=frame.format.name, layout=frame.layout.name)
                        sample.sample_rate = frame.sample_rate
                    parts.extend(chunk.to_ndarray().ravel() for chunk in reader.resample(sample))
    except (av.FFmpegError, IndexError):
        return [numpy.zeros(0) for _ in rates]
    return [numpy.concatenate(parts) if parts else numpy.zeros(0) for parts in blocks]


def gaps(samples: Any) -> list[tuple[int, int]]:
    """Start and length in ms of each run of silent 5 ms frames strictly inside the speech."""
    import numpy

    size = GAP_RATE * FRAME_MS // 1000
    if len(samples) < size:
        return []
    frames = samples[: len(samples) // size * size].reshape(-1, size)
    level = numpy.sqrt(numpy.mean(frames**2, axis=1))
    active = numpy.flatnonzero(level > numpy.max(numpy.abs(samples)) * 0.0126)
    if len(active) < 2:
        return []
    quiet = level[active[0] : active[-1]] < 3e-6
    cuts = numpy.flatnonzero(numpy.diff(numpy.r_[False, quiet, False]))
    return [(FRAME_MS * int(active[0] + start), FRAME_MS * int(end - start)) for start, end in cuts.reshape(-1, 2)]


def _gap_ms(samples: Any) -> int:
    return max((length for _, length in gaps(samples)), default=0)


@lru_cache(maxsize=512)
def _old_gap(path: Path, digest: str) -> int:
    """Receipts from before the gap check need a measurement, even on a read-only run."""
    return _gap_ms(_samples(path, GAP_RATE)[0])


def conversation_raw(address: str, digest: str, row: dict[str, str], *, line: bool = False) -> str | None:
    """Only a whole take can prove a pause, only a line cut from it can prove a quiet tail."""
    raw = row.get("raw_sha256", "")
    if (
        Path(address).stem.startswith("conversation-") != line
        and row.get("way") == "conversation"
        and row.get("sha256") == digest
        and re.fullmatch("[0-9a-f]{64}", raw)
    ):
        return raw
    return None


def at_cut(start: int, end: int, cut: int) -> bool:
    """Whether a raw pause belongs to this cut between two lines."""
    return start - CUT_SLACK_MS <= cut <= end + CUT_SLACK_MS


def _proven_pauses(path: Path, proof: Any, raw: str) -> bool:
    """Every MP3 run must fit a raw pause at a cut, allowing one frame at either edge."""
    if not isinstance(proof, dict) or proof.get("raw_sha256") != raw:
        return False
    trim, pauses = proof.get("trim_ms"), proof.get("pauses")
    if type(trim) is not int or trim < 0 or not isinstance(pauses, list):
        return False
    spans = []
    for pause in pauses:
        if not isinstance(pause, dict):
            return False
        first, duration, cut = (pause.get(key) for key in ("start_ms", "length_ms", "cut_ms"))
        if type(first) is not int or type(duration) is not int or type(cut) is not int:
            return False
        if first < 0 or not JOIN_MS <= duration <= MAX_PAUSE_MS or not at_cut(first, first + duration, cut):
            return False
        spans.append((first, first + duration))
    runs = [(start + trim, length) for start, length in gaps(_samples(path, GAP_RATE)[0]) if length >= JOIN_MS]
    return bool(runs) and all(
        any(first - FRAME_MS <= start and start + length <= end + FRAME_MS for first, end in spans)
        for start, length in runs
    )


def join_faults(
    page: Page, dist: Path, facts: dict[str, Any], register: dict[str, dict[str, str]] | None = None
) -> list[Fault]:
    """A signed fact belongs only to its own bytes. Missing files and stale receipts fail in sound_faults."""
    faults = []
    for address in recordings(page):
        path = dist / address[1:]
        if not path.is_file():
            continue
        fact = facts.get(address, {})
        digest = _sha256(path)
        gap = fact.get("gap_ms")
        if fact.get("sha256") != digest or type(gap) is not int or gap < 0:
            gap = _old_gap(path, digest)
        if gap >= JOIN_MS:
            row = (register or {}).get(address.removeprefix("/"), {})
            raw = conversation_raw(address, digest, row)
            proof = fact.get("raw_pauses")
            if raw and fact.get("sha256") == digest and gap <= MAX_PAUSE_MS and _proven_pauses(path, proof, raw):
                continue
            faults.append(Fault(page.lesson, address, f"has {gap} ms of digital silence inside, so replace it with one unbroken take"))
    return faults


def measure(path: Path) -> dict[str, float]:
    """Length, initial silence, speech loudness, level at the edges, duration of the final fade and of the quiet room
    after it."""
    import numpy

    raw, audit = _samples(path, RATE, GAP_RATE)
    samples = raw.astype(numpy.float32) / 32768
    if len(samples) < RATE / 100:
        return {"seconds": 0.0, "wait": 0.0, "loudness": -180.0, "edge": -180.0, "fall_ms": 0, "rest_ms": 0}
    frames = samples[: len(samples) // 160 * 160].reshape(-1, 160)  # 10 ms each
    level = 20 * numpy.log10(numpy.sqrt((frames**2).mean(axis=1)) + 1e-9)
    peak = level.max()
    speech = numpy.flatnonzero(level > peak - 30)
    # Padding after a cut can make the last frame quiet. Time the fall itself, up to silence or EOF.
    last = numpy.flatnonzero(level > peak - 20)[-1]
    quiet = numpy.flatnonzero(level[last:] < peak - 45)
    fall = int(quiet[0] if len(quiet) else len(level) - last)
    return {
        "gap_ms": _gap_ms(audit),
        "seconds": round(len(samples) / RATE, 2),
        "wait": round(float(speech[0]) / 100, 2),
        "loudness": round(float(10 * numpy.log10((10 ** (level[speech] / 10)).mean())), 1),
        "edge": round(float(max(level[0], level[-1]) - peak), 1),
        "fall_ms": 10 * fall,
        # After the very last sound, also a weak one after a pause. Silence that somebody added is digital zero, and a
        # room never is.
        "rest_ms": 10 * int((level[numpy.flatnonzero(level >= peak - 45)[-1] + 1 :] > peak - 120).sum()),
    }


def _silent_or_empty(fact: dict[str, Any]) -> bool:
    return bool(fact["loudness"] < -60 or fact["seconds"] < 0.15)


def median_loudness(facts: Iterable[dict[str, Any]]) -> float:
    """Silent or empty recordings fail on their own and cannot set the level for the others."""
    levels = [fact["loudness"] for fact in facts if "seconds" in fact and not _silent_or_empty(fact)]
    return statistics.median(levels) if levels else 0.0


# Recordings whose raw take begins with the first sound, so no quiet stands before it: SHA-256 and the measured edge. The
# course README proves that nothing is missing.
WHOLE_STARTS = {
    "fbb9065b4d05db546fca6d7914796a26ed6b3ce8a8d1c6a7f6c2671df5714012": -22.4,
    "5e894c0f1bb373515fef011fb9ba94d4889a29632ddc71962cc7b197cdbc9cb0": -23.4,
}


def recording_faults(fact: dict[str, Any], middle: float, unchanged: bool = False) -> list[str]:
    """Hard failures for a lesson or a list of replacement recordings. A file that nobody may change (``unchanged``)
    keeps its loudness and its first pause."""
    faults = []
    if _silent_or_empty(fact):
        faults.append("is silent or empty")
    elif abs(fact["loudness"] - middle) > LOUDER and not unchanged:
        faults.append(f"is {fact['loudness'] - middle:+.0f} dB beside the other recordings")
    if fact["wait"] > LONGEST_WAIT and not unchanged:
        faults.append(f"starts with {fact['wait']} seconds of silence")
    if fact["edge"] > CUT and WHOLE_STARTS.get(fact.get("sha256", "")) != fact["edge"]:
        faults.append("is cut: it begins or ends in the middle of the sound")
    return faults


def _ask_lessons(ask: str, site: Path) -> Any:
    """What a small program that imports lesson data prints as JSON."""
    bundle = [
        str(site / "node_modules/.bin/esbuild"),
        "--bundle",
        "--format=esm",
        "--log-level=error",
        # Only Vite knows `import.meta.glob`, which the art register uses; here every drawing gets a stand-in address.
        '--banner:js=import.meta.glob = () => new Proxy({}, { get: () => "drawing" });',
        *(f"--loader:.{kind}=empty" for kind in ("webp", "png", "jpg", "svg")),
    ]
    code = subprocess.run(bundle, input=ask, capture_output=True, check=True, timeout=60, text=True).stdout
    node = ["node", "--input-type=module", "-"]
    answer = subprocess.run(node, input=code, capture_output=True, check=True, timeout=60, text=True).stdout
    return json.loads(answer)


def words_with_meaning(lessons: list[Path], site: Path) -> set[str]:
    """Each single word that these lessons show with its English: on a letter card, a word card or in a word list. The built
    page prints a position such as “at the end” where the English stands, so only the lesson's data tells them apart."""
    if not lessons:
        return set()
    imports = "\n".join(f"import * as l{n} from {json.dumps(str(path.resolve()))};" for n, path in enumerate(lessons))
    ask = f"""{imports}
        const all = [{", ".join(f"l{n}" for n in range(len(lessons)))}];
        const blocks = all.flatMap((data) => data.lesson?.parts ?? []).flatMap((part) => part.blocks);
        const given = blocks.flatMap((block) => [
          ...(block.words ?? []).filter((word) => word.place == null),
          ...(block.list ?? []),
          ...(block.vowels ?? []).flatMap((vowel) => vowel.words),
          ...(block.alphabet ?? []).map((card) => ({{text: card.key_word, en: card.note}})),
        ]);
        console.log(JSON.stringify(given.filter((word) => word.en).map((word) => word.text)));"""
    given = [text for text in _ask_lessons(ask, site) if len(WHOLE_WORD.findall(text)) == 1]  # “Я з Ки́єва” is no word
    return {plain(word) for text in given for word in words(text)}


def sources(page: Page, lesson_data: Path, site: Path, missing: list[dict] | None = None) -> dict[str, dict[str, str]]:
    """What the lesson's data says of each recording, by file name: its ``source``, who speaks (``voice``) and what
    (``uk``), and whether it is ``joined`` from parts. It is the export ``recordings``, read at every run, in CI too, so
    a changed source needs no receipt. When checking a lesson, collect the same silent texts as aloud.py in this
    pass, including for a page on which no button plays."""
    if not lesson_data.is_file() or (missing is None and not recordings(page)):
        return {}
    walker = json.dumps(str((site / "src/trail-post/lesson/texts.ts").resolve()))
    ask = f"""import {{ silentTexts }} from {walker};
        import * as lesson from {json.dumps(str(lesson_data.resolve()))};
        const all = Object.entries(lesson.recordings ?? {{}}).map(([name, item]) => [name, Object(item)]);
        const known = all.filter(([, item]) => typeof item.source === "string" || Object.hasOwn(item, "parts"));
        const sources = known.map(([name, item]) => [name, {{source: item.source ?? "",
          voice: item.voice ?? "", uk: item.uk ?? "", ...(Object.hasOwn(item, "parts") && {{joined: "yes"}})}}]);
        const silent = lesson.lesson?.everyWordAloud === true ? silentTexts(lesson.lesson) : [];
        console.log(JSON.stringify([sources, silent]));"""
    sources, silent = _ask_lessons(ask, site)
    if missing is not None:
        missing.extend(silent)
    return dict(sources)


def _word(address: str, text: str, about: dict[str, dict[str, str]]) -> str:
    """What a recording should say. The page hides the word where the learner must find it; the lesson's data has it."""
    return text if vowels.sayable(text) else about.get(Path(address).stem, {}).get("uk", "")


def _spoken(word: str) -> str:
    """What a receipt and the lesson must agree on. “Ува́га!” is “ува́га”: a capital and one closing full stop or
    exclamation mark do not count. “Play the vowel А” is “а”. A question is another text."""
    return re.sub(r"(?<![.!?…])[.!]$", "", word.removeprefix(VOWEL_LABEL)).lower()


def _heard(fact: dict[str, Any], word: str) -> bool:
    """Whether the receipt has the sounds and the stress of this recording for this word, or rightly has none."""
    if not vowels.sayable(word):
        return "word" not in fact
    return "stress" in fact and _spoken(fact.get("word", "")) == _spoken(word)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def listen(page: Page, dist: Path, known: dict[str, Any], about: dict[str, dict[str, str]]) -> dict[str, Any]:
    """Facts about each recording. ``known`` is the receipt so far; a recording already heard (at the same
    address or under another address with the same file digest, text and word) is not heard again.
    ``about`` comes from ``sources``."""
    found = {address: text for address, text in recordings(page).items() if (dist / address[1:]).is_file()}
    digests = {address: _sha256(dist / address[1:]) for address in found}
    word = {address: _word(address, text, about) for address, text in found.items()}
    by_digest = {
        (fact["sha256"], fact["text"], _spoken(fact.get("word", ""))): fact
        for fact in known.values()
        if isinstance(fact, dict) and isinstance(fact.get("sha256"), str) and isinstance(fact.get("text"), str)
    }
    same_at_address = {
        address
        for address, text in found.items()
        if known.get(address, {}).get("sha256") == digests[address] and known[address].get("text") == text
    }
    reused: dict[str, dict[str, Any]] = {}
    for address, text in found.items():
        if address in same_at_address and _heard(known[address], word[address]):
            reused[address] = known[address]
        elif (
            (prior := by_digest.get((digests[address], text, _spoken(word[address])))) is not None
            and _heard(prior, word[address])
        ):
            reused[address] = prior
    new = [address for address in found if address not in reused]
    measured = {address: measure(dist / address[1:]) for address in new}
    spoken = [address for address in new if vowels.sayable(word[address]) and measured[address]["seconds"]]
    listened = vowels.hear_all((dist / address[1:], word[address]) for address in spoken) if spoken else []
    heard = dict(zip(spoken, listened, strict=True))
    facts = {}
    for address, text in sorted(found.items()):
        if address in new:
            # A person who listened to a word on the page need not do so again; for a new hidden word they must.
            settled = address in same_at_address and "word" not in known[address] and vowels.sayable(text)
            kept = {k: known[address][k] for k in ("listened", "listener") if settled and k in known[address]}
            facts[address] = {"text": text, "sha256": digests[address], **measured[address], **kept}
            if address in heard:
                facts[address] |= {"word": word[address], **heard[address]}
        else:
            facts[address] = dict(reused[address])
        gap = facts[address].get("gap_ms")
        if type(gap) is not int or gap < 0:
            facts[address]["gap_ms"] = _old_gap(dist / address[1:], facts[address]["sha256"])
    return facts


def named_listener(value: object) -> bool:
    if not isinstance(value, str):
        return False
    words = re.findall(r"[^\W\d_]+", value.casefold())
    placeholders = {"todo", "none", "na", "script", "checked", "tbd", "unknown", "name", "listener",
                    "person", "nobody", "yes", "true"}
    letters = "".join(words)
    return len(letters) > 1 and letters not in placeholders and not placeholders.issuperset(words)


def stress_notes(facts: dict[str, Any]) -> list[tuple[str, str]]:
    """Known mistakes of the models, said once so that nobody loses them: (address, reason)."""
    notes = [
        (address, reason)
        for address, fact in facts.items()
        for printed, heard, reason in (vowels.stress_doubts(fact["word"], fact) if "word" in fact else [])
        if vowels.misheard_stress(fact, printed, heard)
    ] + [
        (address, f"the и of “{fact['word']}” comes near і because й follows it")
        for address, fact in facts.items()
        if "word" in fact and vowels.known_near_y(vowels.letters(fact["word"]), fact)
    ]
    for address, fact in facts.items():
        if "word" in fact and vowels.misheard_sound(word := vowels.letters(fact["word"]), fact):
            heard = vowels.sounds_like(fact)
            what = f"“{heard}”" if heard else "nothing"
            notes.append((address, f"the letter model hears {what}, not “{word}”"))
    return notes


def sound_verdicts(
    page: Page, facts: dict[str, Any], about: dict[str, dict[str, str]],
    register: dict[str, dict[str, str]] | None = None, notes: list[tuple[str, str]] | None = None,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Recordings that say something else, and recordings a person must listen to: (address, reason). The person sets
    "listened": true and names the "listener" in the receipt; that settles a doubt, not a recording that is wrong."""
    said = {
        address: (about.get(Path(address).stem, {}).get("voice"), fact["word"], fact)
        for address, fact in facts.items()
        if "word" in fact
    }
    middle = vowels.centres(said.values())
    results: list[tuple[tuple[str, ...], tuple[list[str], list[str]]]]
    computer = {a for a in said if about.get(Path(a).stem, {}).get("source") in COMPUTER_SOURCES}
    results = []
    for a, (voice, word, fact) in said.items():
        row = (register or {}).get(a.removeprefix("/"), {})
        raw = conversation_raw(a, fact.get("sha256", ""), row, line=True)
        settled: list[str] = []
        verdict = vowels.judge(word, fact, middle.get(voice), a in computer, speaker=voice, raw=raw, notes=settled)
        results.append(((a,), verdict))
        if notes is not None and not verdict[0]:
            notes.extend((a, reason) for reason in settled)
    pairs = compared(page, {address: word for address, (_, word, _) in said.items()})
    results += [((a, b), vowels.judge_pair(said[a], said[b])) for a, b in pairs]
    results += [((a,), ([], ["nothing says which words it has"])) for a in facts if a not in said]
    wrong = [(addresses[0], reason) for addresses, (stops, _) in results for reason in stops]
    doubtful = [
        (address, reason)
        for addresses, (_, doubts) in results
        if not all(facts[a].get("listened") is True and named_listener(facts[a].get("listener")) for a in addresses)
        for address in addresses
        for reason in doubts
    ]
    return wrong, doubtful


def said_faults(
    page: Page, facts: dict[str, Any], about: dict[str, dict[str, str]], register: dict[str, dict[str, str]] | None = None
) -> list[Fault]:
    """Recordings that say something else, that a person must listen to, or that nobody has heard: a receipt from
    before this check holds no sounds, and does not count as passed. ``about`` comes from ``sources``."""
    now = {address: facts[address] for address in recordings(page) if address in facts}
    word = {address: _word(address, fact["text"], about) for address, fact in now.items()}
    old = [a for a, fact in now.items() if not _heard(fact, word[a]) and (fact["seconds"] or "word" in fact)]
    wrong, doubtful = sound_verdicts(page, {a: fact for a, fact in now.items() if a not in old}, about, register)
    found = [*wrong, *((a, f'a person must listen, then set "listened" and name the "listener" in the receipt: {why}') for a, why in doubtful)]
    if old:
        some = f"{len(old)} of {len(now)}, such as {old[0]}"
        found.append(("recordings", f"nobody has heard which sounds they say ({some}); run the check with --receipts"))
    return [Fault(page.lesson, place, reason) for place, reason in found]


def google_voices(voice: str) -> list[str]:
    """The known Google voices of a recording, in the order they first speak."""
    names = voice.split(" and ")
    if len(names) <= 2 and len(set(names)) == len(names) and all(name in GOOGLE_VOICES for name in names):
        return names
    return []


def _credited(page: Page, source: str, voice: str) -> bool:
    """A paragraph may credit several recordings at once, but the licence of a picture elsewhere does not count."""
    if source.startswith(ANNA):
        return "Anna Ohoiko" in page.soup.get_text()
    credits = [
        link.find_parent(["p", "li", "td", "dd", "figcaption", "div", "section", "footer"])
        for link in page.soup.select("main a[href]")
        if unquote(str(link["href"])) == unquote(source)
    ]
    if source != GEMINI:
        return any(
            credit
            and credit.find("a", href=LICENCE)
            and (source != COMPUTER or "computer-made voice" in " ".join(credit.get_text().split()))
            for credit in credits
        )
    if not (voices := google_voices(voice)):
        return False
    names = {name.removeprefix("computer-") for name in voices}
    for credit in credits:
        if credit:
            paragraph = " ".join(credit.get_text().split())
            named = (names - MADE_VOICES).issubset(re.findall(r"\w+", paragraph))
            computer = "computer-made voice" in paragraph or (
                page.native and re.search(r"\bcomputer voices?\b", paragraph, re.I)
            )
            if computer and named and (not names & MADE_VOICES or MADE in paragraph):
                return True
    return False


def _sentence(text: str) -> bool:
    """Two or more Ukrainian words, including short words and the labels on a pair of signs."""
    return len(WHOLE_WORD.findall(APOSTROPHE.sub("'", plain(text)))) >= 2


def voice_rows(voices: Path) -> list[dict[str, str]]:
    if not voices.is_file():
        return []
    with voices.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE))


def word_reasons(voices: Path, about: dict[str, dict[str, str]]) -> set[str]:
    """A reason for a computer word belongs to one file, form and voice, never to the other uses of the word."""
    allowed = set()
    rows = voice_rows(voices)
    counts = Counter(row.get("file") for row in rows)
    for row in rows:
        name = (row.get("file") or "").strip()
        item = about.get(name, {})
        reason = (row.get("reason") or row.get("original") or "").strip().lower()
        if (
            counts[name] == 1
            and item.get("source") in COMPUTER_SOURCES
            and row.get("speaker") == item.get("voice")
            and row.get("text") == item.get("uk")
            and bool(_said(item["uk"]))
            and not _sentence(item["uk"])
            and reason in {"none exists", "wrong stress", "unclear vowel"}
        ):
            allowed.add(name)
    return allowed


def without_recording(voices: Path) -> list[tuple[str, str]]:
    """Words and whole lines with no good recording. Only older word rows may name a file."""
    return [
        ((row.get("text") or "").strip(), (row.get("original") or "").strip())
        for row in voice_rows(voices)
        if (row.get("speaker") or "").strip() == NO_RECORDING
        and (not (row.get("file") or "").strip() or not _sentence(row.get("text") or ""))
    ]


def _spelled(word: str) -> str:
    return plain(APOSTROPHE.sub("'", word))


def printed_only(silent: list[tuple[str, str]]) -> PrintedOnly:
    """Keep punctuation, stress and case for sentences. Never excuse the words of a sentence separately."""
    sentences = frozenset(text for text, reason in silent if reason and _sentence(text))
    excused = {_spelled(word) for word, reason in silent if reason and word not in sentences}

    def missing_word(text: str) -> bool:
        return not excused.isdisjoint({*map(plain, words(text)), *_letters(text).split()})

    return PrintedOnly(missing_word, sentences)


def _silent_faults(
    page: Page, silent: list[tuple[str, str]], about: dict[str, dict[str, str]]
) -> list[tuple[str, str]]:
    """Check word rows and exact sentence rows against the page, including answers revealed after a choice."""
    if not silent:
        return []
    found = []
    sentences = {text for text, _ in silent if _sentence(text)}
    count = sum(text not in sentences for text, _ in silent)
    if count > MOST_SILENT:
        found.append(("voices.tsv", f"{count} words have no recording; a lesson may have {MOST_SILENT}"))
    rows = Counter(text if text in sentences else _spelled(text) for text, _ in silent)
    found += [("voices.tsv", f"“{form}” stands in {n} rows; each form has one") for form, n in rows.items() if n > 1]
    if sentences:
        shown = {line.text for line in page.lines}
        shown.update(picture_text(line.text) for line in page.lines if line.key == "alt")
        shown.update(text for text, _ in completed(page))
        for text in sorted(sentences - shown):
            found.append(("voices.tsv", f"“{text}” is not one word and no such line is on the page"))
    for word, reason in silent:
        if word not in sentences and not re.fullmatch(r"[\w'-]+", _spelled(word)):
            found.append(("voices.tsv", f"“{word}” is not one word; each word without a recording has its own row"))
        if not reason:
            found.append(("voices.tsv", f"“{word}” has no recording, and the column “original” gives no reason"))
    for address, text in dict.fromkeys(_labels(page)):
        hidden = about.get(Path(address).stem, {}).get("uk", "")
        # A whole line may hold a word that nobody says well alone; only a recording of the word itself contradicts its row.
        played = " ".join(part for part in (text, _word(address, text, about)) if not _sentence(part))
        heard = {*map(plain, words(played)), *_letters(played).split()}
        for line, _ in silent:
            conflict = line in (text, hidden) if line in sentences else _spelled(line) in heard
            if conflict:
                found.append((address, f"plays “{line}”, but voices.tsv says that it has no recording"))
    return found


def sound_faults(
    page: Page,
    dist: Path,
    facts: dict[str, Any],
    about: dict[str, dict[str, str]],
    table: list[dict],
    silent: list[tuple[str, str]] | None = None,
    *,
    reasons: set[str] | None = None,
) -> list[Fault]:
    """``about`` comes from ``sources``, ``table`` is words.tsv, ``silent`` comes from ``without_recording``."""
    found = _silent_faults(page, silent or [], about)
    excused = {_spelled(word) for word, _ in silent or [] if not _sentence(word)}
    on_page = recordings(page)
    heard = {letters for text in on_page.values() for letters in _letters(text).split()}
    shown = {letters for line in page.lines for letters in _letters(line.text).split()}
    joined = {form for line in page.lines for form in BEFORE_A_WORD.findall(APOSTROPHE.sub("'", plain(line.text)))}
    for entry in table:  # “я” on a letter card is a letter; where the table makes it a word, it must be heard as one
        forms = {entry["word"], *_letters(entry["also"]).split()}
        if entry["lesson"] == page.lesson and len(entry["word"]) == 1:
            # A recording or a row in voices.tsv speaks for its own form only: “у” says nothing about the “в” that the
            # page prints. Beside a form that is heard, “в” is a word only where the next word follows it.
            printed = forms & (joined if forms & heard else shown)
            missing_forms = sorted(printed - heard - excused) or ([] if printed or forms & heard else [entry["word"]])
            found += [("word table", f"“{form}” is new in this lesson, and no recording says it") for form in missing_forms]
    same: dict[str, str] = {}
    said = {plain(word) for text in on_page.values() for word in words(text)}
    if page.native:
        # A divided spelling is covered only by its own button playing that complete word.
        for button in page.soup.select("main button.word[data-say]"):
            label = _label(button)
            if "-" in label and _said(label.replace("-", "")) == _said(on_page[str(button["data-say"])]):
                said.update(map(plain, words(label)))
    missing = {plain(word): place for word, place in reversed(page_words(page).items()) if plain(word) not in said}
    found += [(place, f"“{word}” has no recording") for word, place in missing.items() if word not in excused]
    middle = median_loudness(facts.values())
    lone = _lone_words(page)
    for address in on_page:
        path, fact = dist / address[1:], facts.get(address)
        recording = about.get(Path(address).stem, {})
        source = recording.get("source", "")
        unchanged = source.startswith(PODOROZHI)
        if TWO in on_page[address]:
            found.append((address, f"one recording for different words: “{on_page[address]}”"))
        if not path.is_file():
            found.append((address, "the file is not on the site"))
        elif not fact or fact["sha256"] != _sha256(path) or fact["text"] != on_page[address]:
            found.append((address, "nobody has checked this recording; run the check with --receipts"))
        else:
            if unchanged and fact["sha256"] not in PODOROZHI_WHOLE:
                found.append((address, "is not the publisher's whole, unchanged file"))
            found.extend((address, reason) for reason in recording_faults(fact, middle, unchanged))
            other = same.setdefault(fact["sha256"], address)
            if _said(on_page[other]) != _said(on_page[address]):
                found.append((address, f"is the same recording as {other}, but stands for another word"))
        hidden = "" if _said(on_page[address]) else recording.get("uk", "")  # the page does not show what it says
        whole = _said(on_page[address]) or _sentence(hidden) or ONE_WORD_LINE.search(hidden)
        if source in COMPUTER_SOURCES and (address in lone or not whole):
            if Path(address).stem not in (reasons or set()):
                found.append((address, "is a single word in a computer-made voice, so use a human take or give the reason in voices.tsv"))
            # The measurement is used to distinguish и and і. Every word still needs its own sound receipt.
            elif not fact or not _heard(fact, recording["uk"]) or (
                not fact.get("vowels") and any(letter in vowels.letters(recording["uk"]) for letter in "иі")
                and not vowels.known_unmeasured(vowels.letters(recording["uk"]), fact)
            ):
                found.append((address, "has no measured vowels for this computer word, so renew its sound receipt with --receipts"))
        if not source.startswith((ANNA, COMMONS, PODOROZHI)) and source not in COMPUTER_SOURCES:
            found.append((address, f"has no source we may use: “{source}”"))
        elif not _credited(page, source, recording.get("voice", "")):
            found.append((address, "its source or licence is not named on the page"))
    unused = {f"/{path.relative_to(dist)}" for path in (dist / f"audio/a1/lesson-{page.lesson:02d}").glob("*")} - {
        *on_page
    }
    unused -= _played_elsewhere(page, dist, unused)
    found += [(address, "is on the site, but no lesson plays it") for address in sorted(unused)]
    return [Fault(page.lesson, place, reason) for place, reason in found]


# ---------- Model listening: digest cache, pre-screen, batching and fail-fast ----------

LISTEN_MAX_FILES = 7  # leaves 1 of 8 model input slots for lines.md
LISTEN_MAX_CLIPS_PER_FILE = 12
LISTEN_MAX_FILE_SECONDS = 90.0
NO_SOUND_REPLY_RE = re.compile(
    r"(?:returned\s+(?:a\s+|only\s+(?:a\s+)?)?(?:timestamped\s+)?(?:plain-text\s+)?(?:text\s+)?transcripts?\s+instead\s+of\s+(?:actual\s+)?(?:sound|audio)"
    r"|received\s+(?:a\s+|only\s+(?:a\s+)?)?(?:timestamped\s+)?(?:plain-text\s+)?(?:text\s+transcripts?|text|transcripts?)\s+(?:rather\s+than|instead\s+of)\s+(?:actual\s+)?(?:sound|audio)"
    r"|only\s+(?:see|saw|got|have|received)\s+(?:a\s+)?(?:text\s+)?transcripts?"
    r"|(?:can'?t|cannot|unable\s+to)\s+(?:hear|listen\s+to)\s+(?!any\s+(?:fault|issue|problem|error|mistake|defect)\b)\S+"
    r"|no\s+(?:audio|sound)\s+(?:was\s+)?(?:received|delivered|returned|available|provided)"
    r'|"(?:error|reason)"\s*:\s*"no_sound"'
    r'|"(?:heard)"\s*:\s*null\b)',
    re.IGNORECASE,
)


def listen_digest_key(sha256: str, word: str) -> tuple[str, str]:
    """Canonical listening key: file SHA-256 plus exact NFC-normalised expected text (stress and punctuation kept)."""
    normalized = " ".join(unicodedata.normalize("NFC", word).split())
    return sha256.strip().lower(), normalized


def edits(one: str, two: str) -> int:
    """How many letters must be changed, added or taken away to make ``two`` out of ``one``."""
    row = list(range(len(two) + 1))
    for i, x in enumerate(one, 1):
        before, row[0] = row[0], i
        for j, y in enumerate(two, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (x != y))
    return row[-1]


def missing_words(expected: list[str], heard: str) -> list[str]:
    """Words without which the text fits better to what was heard. Two words that run together, or one swallowed
    letter, are no missing word: ``vowels.judge`` weighs the letters."""
    whole = edits("".join(expected), heard)
    return [
        word
        for i, word in enumerate(expected)
        if len(word) >= 2 and edits("".join(expected[:i] + expected[i + 1 :]), heard) < whole
    ]


def prescreen_faults(
    fact: dict[str, Any],
    middle: float,
    *,
    word: str = "",
    voice: str | None = None,
    computer: bool = False,
    unchanged: bool = False,
    max_pause_ms: int = JOIN_MS,
) -> list[str]:
    """Programmatic checks run before any model listens: loudness, pauses, cut ends and missing/wrong words.

    ``vowels.fast_end`` stays a listener doubt (as in ``vowels.judge``), not a hard pre-screen stop, so words
    ending in stops like ``хліб`` are never rejected spuriously.
    """
    is_unchanged = unchanged or str(fact.get("sha256") or "") in PODOROZHI_WHOLE
    faults = recording_faults(fact, middle, unchanged=is_unchanged)
    if (
        isinstance(fact.get("gap_ms"), int)
        and fact["gap_ms"] >= max_pause_ms
        and not fact.get("raw_pauses")
    ):
        faults.append(f"has {fact['gap_ms']} ms of silence inside")
    if word and vowels.sayable(word) and isinstance(fact.get("said"), str):
        centre = vowels.VOICES.get(voice) if voice else None
        stops, _ = vowels.judge(word, fact, centre, computer, speaker=voice)
        faults.extend(stops)
        expected_words = vowels.letters(word).split()
        heard_words = vowels.letters(fact["said"]).split()
        heard_joined = "".join(heard_words)
        already_settled = fact.get("listened") is True and named_listener(fact.get("listener"))
        # Here a row counts whatever its numbers are: they weigh letters, not whole words.
        proven = vowels.MISHEARD_SOUND.get(str(fact.get("sha256"))) == (" ".join(expected_words), " ".join(heard_words))
        if (
            len(expected_words) >= 2
            and len(heard_words) < len(expected_words)
            and missing_words(expected_words, heard_joined)
            and not vowels.misheard_sound(vowels.letters(word), fact)
            and not already_settled
            and not proven
            and not stops
        ):
            faults.append(
                f"is missing word(s): expected {len(expected_words)} ({' '.join(expected_words)}), "
                f"heard {len(heard_words)} ({' '.join(heard_words)})"
            )
    return faults


@dataclass(frozen=True)
class ListeningItem:
    """One recording candidate for model listening."""

    name: str
    sha256: str
    word: str
    fact: dict[str, Any]
    voice: str | None = None
    computer: bool = False
    unchanged: bool = False
    path: Path | None = None


@dataclass(frozen=True)
class ListeningBatch:
    """One model request holding up to ``LISTEN_MAX_FILES`` packed audio files."""

    files: tuple[tuple[ListeningItem, ...], ...]

    @property
    def items(self) -> tuple[ListeningItem, ...]:
        return tuple(item for packed in self.files for item in packed)


@dataclass(frozen=True)
class ListeningPlan:
    """Result of filtering and packing recordings before calling any model listener."""

    skipped: tuple[ListeningItem, ...]
    rejected: tuple[tuple[ListeningItem, tuple[str, ...]], ...]
    missing_audio: tuple[ListeningItem, ...]
    batches: tuple[ListeningBatch, ...]


def plan_listening(
    items: Iterable[ListeningItem],
    *,
    heard_digests: frozenset[tuple[str, str]] | set[tuple[str, str]] = frozenset(),
    middle: float | None = None,
    max_files: int = LISTEN_MAX_FILES,
    max_clips_per_file: int = LISTEN_MAX_CLIPS_PER_FILE,
    max_file_seconds: float = LISTEN_MAX_FILE_SECONDS,
) -> ListeningPlan:
    """Plan model listening: skip already-heard digests, reject programmatic faults, pack short sounds."""
    ordered = list(items)
    ref_middle = median_loudness(item.fact for item in ordered) if middle is None else middle
    skipped: list[ListeningItem] = []
    rejected: list[tuple[ListeningItem, tuple[str, ...]]] = []
    missing_audio: list[ListeningItem] = []
    to_send: list[ListeningItem] = []
    seen: set[tuple[str, str]] = set()
    for item in ordered:
        key = listen_digest_key(item.sha256, item.word)
        if key in heard_digests or key in seen:
            skipped.append(item)
            continue
        if item.path is not None and (not item.path.is_file() or item.path.stat().st_size == 0):
            missing_audio.append(item)
            continue
        faults = prescreen_faults(
            item.fact,
            ref_middle,
            word=item.word,
            voice=item.voice,
            computer=item.computer,
            unchanged=item.unchanged,
        )
        if faults:
            rejected.append((item, tuple(faults)))
            continue
        seen.add(key)
        to_send.append(item)

    packed_files: list[tuple[ListeningItem, ...]] = []
    current_file: list[ListeningItem] = []
    current_seconds = 0.0
    for item in to_send:
        dur = float(item.fact.get("seconds") or 0.0)
        if current_file and (
            len(current_file) >= max_clips_per_file or current_seconds + dur > max_file_seconds
        ):
            packed_files.append(tuple(current_file))
            current_file = []
            current_seconds = 0.0
        current_file.append(item)
        current_seconds += dur
    if current_file:
        packed_files.append(tuple(current_file))

    batches = tuple(
        ListeningBatch(files=tuple(packed_files[i : i + max_files]))
        for i in range(0, len(packed_files), max_files)
    )
    return ListeningPlan(
        skipped=tuple(skipped),
        rejected=tuple(rejected),
        missing_audio=tuple(missing_audio),
        batches=batches,
    )


def listener_got_no_sound(reply: str) -> bool:
    """Return True when a listener reply shows it received no audio (e.g. only a text transcript)."""
    stripped = reply.strip()
    if not stripped:
        return True
    if NO_SOUND_REPLY_RE.search(stripped):
        return True
    for raw_line in stripped.split("\n"):
        line = raw_line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                parsed = json.loads(line)
            except ValueError:
                continue
            if isinstance(parsed, dict) and (
                (parsed.get("heard") is None and any(k in parsed for k in ("error", "name", "words")))
                or str(parsed.get("error") or "").lower().startswith("no_sound")
            ):
                return True
    return False


KNOWN_VERDICT_FIELDS = ("words", "stress", "persons", "melody", "clean", "whole")
CLEAN_VERDICT_VALUES = frozenset({"yes", "pass", "ok", "clean"})


def _non_empty_fault(value: Any) -> bool:
    if value is None or value is False:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set, dict)):
        return any(_non_empty_fault(v) for v in (value.values() if isinstance(value, dict) else value))
    return bool(value)


def _row_fault_reasons(row: dict[str, Any], expected_word: str) -> list[str]:
    """Return every fault reason in a listener verdict row; empty list means no fault detected."""
    reasons: list[str] = []
    heard = row.get("heard")
    if isinstance(heard, str) and heard.strip():
        expected_letters = vowels.letters(expected_word)
        heard_letters = vowels.letters(heard)
        if vowels.sayable(expected_word) and heard_letters != expected_letters:
            reasons.append(f"heard {heard!r} does not match expected {expected_word!r}")
        elif expected_letters and not heard_letters:
            reasons.append(f"heard {heard!r} contains no Ukrainian letters for {expected_word!r}")
    for key in ("fault", "faults", "error"):
        if _non_empty_fault(row.get(key)):
            reasons.append(f"{key}={row.get(key)!r}")
    ans = row.get("answer")
    if ans is not None and ans != "" and (
        not isinstance(ans, str) or ans.strip().lower() in ("neither", "no", "fail", "wrong")
    ):
        reasons.append(f"answer={ans!r}")
    verdict = row.get("verdict")
    if verdict is not None and verdict != "" and (
        not isinstance(verdict, str) or verdict.strip().lower() not in CLEAN_VERDICT_VALUES
    ):
        reasons.append(f"verdict={verdict!r}")
    if "right" in row and row.get("right") is not None and row.get("right") != "yes":
        reasons.append(f"right={row.get('right')!r} (must be 'yes')")
    for key in KNOWN_VERDICT_FIELDS:
        if key in row and row.get(key) is not None and row.get(key) != "yes":
            reasons.append(f"{key}={row.get(key)!r} (must be 'yes')")
    return reasons


def parse_listening_reply(
    batch: ListeningBatch, reply: str
) -> tuple[list[ListeningItem], list[tuple[str, dict[str, Any]]], list[str]]:
    """Classify every clip in ``batch`` from a structured JSON-lines reply: ``(clean, faults, unheard)``.

    Fails closed: a clip is marked clean-heard only when the reply contains a single JSON object for
    its exact ``name`` with non-empty matching ``heard`` text, explicit ``right == "yes"``, every
    other known verdict field absent or ``"yes"``, and no fault/error field set.
    """
    rows_by_name: dict[str, list[dict[str, Any]]] = {}
    for raw_line in reply.split("\n"):
        line = raw_line.strip()
        if not (line.startswith("{") and line.endswith("}")):
            continue
        try:
            parsed = json.loads(line)
        except ValueError:
            continue
        if isinstance(parsed, dict) and isinstance(parsed.get("name"), str) and parsed["name"].strip():
            rows_by_name.setdefault(parsed["name"].strip(), []).append(parsed)

    clean: list[ListeningItem] = []
    faults: list[tuple[str, dict[str, Any]]] = []
    unheard: list[str] = []
    for item in batch.items:
        rows = rows_by_name.get(item.name, [])
        if not rows:
            unheard.append(item.name)
            continue
        if len(rows) > 1:
            faults.append(
                (
                    item.name,
                    {
                        "name": item.name,
                        "expected": item.word,
                        "duplicate_rows": rows,
                        "reasons": [f"duplicate verdict rows ({len(rows)}) for clip {item.name!r}"],
                    },
                )
            )
            continue
        row = rows[0]
        reasons = _row_fault_reasons(row, item.word)
        if reasons:
            faults.append((item.name, {**row, "expected": item.word, "reasons": reasons}))
        elif (
            not isinstance(row.get("heard"), str)
            or not row["heard"].strip()
            or row.get("right") != "yes"
        ):
            unheard.append(item.name)
        else:
            clean.append(item)
    return clean, faults, unheard


@dataclass(frozen=True)
class ListeningRunResult:
    """Outcome of running a ``ListeningPlan`` with fail-fast on missing sound and fail-closed verdict parsing."""

    runs: int
    aborted: bool
    reason: str
    replies: tuple[str, ...]
    newly_heard: frozenset[tuple[str, str]]
    skipped_batches: int
    faults: tuple[tuple[str, dict[str, Any]], ...] = ()
    unheard: tuple[str, ...] = ()


def run_listening_plan(
    plan: ListeningPlan,
    invoke: Callable[[ListeningBatch], str],
    *,
    heard_digests: set[tuple[str, str]] | None = None,
) -> ListeningRunResult:
    """Execute listening batches, failing immediately on missing audio, no-sound replies, or unverified output."""
    if plan.missing_audio:
        return ListeningRunResult(
            runs=0,
            aborted=True,
            reason="missing_audio",
            replies=(),
            newly_heard=frozenset(),
            skipped_batches=len(plan.batches),
        )
    replies: list[str] = []
    newly_heard: set[tuple[str, str]] = set()
    all_faults: list[tuple[str, dict[str, Any]]] = []
    all_unheard: list[str] = []
    for idx, batch in enumerate(plan.batches):
        reply = invoke(batch)
        if listener_got_no_sound(reply):
            return ListeningRunResult(
                runs=idx + 1,
                aborted=True,
                reason="listener_got_no_sound",
                replies=tuple(replies),
                newly_heard=frozenset(newly_heard),
                skipped_batches=len(plan.batches) - (idx + 1),
                faults=tuple(all_faults),
                unheard=tuple(all_unheard),
            )
        clean, batch_faults, batch_unheard = parse_listening_reply(batch, reply)
        if batch.items and not clean and not batch_faults:
            return ListeningRunResult(
                runs=idx + 1,
                aborted=True,
                reason="unverified_reply",
                replies=tuple(replies),
                newly_heard=frozenset(newly_heard),
                skipped_batches=len(plan.batches) - (idx + 1),
                faults=tuple(all_faults),
                unheard=tuple([*all_unheard, *batch_unheard]),
            )
        replies.append(reply)
        all_faults.extend(batch_faults)
        all_unheard.extend(batch_unheard)
        for item in clean:
            key = listen_digest_key(item.sha256, item.word)
            newly_heard.add(key)
            if heard_digests is not None:
                heard_digests.add(key)
    return ListeningRunResult(
        runs=len(plan.batches),
        aborted=False,
        reason="ok",
        replies=tuple(replies),
        newly_heard=frozenset(newly_heard),
        skipped_batches=0,
        faults=tuple(all_faults),
        unheard=tuple(all_unheard),
    )


def load_heard_digests(path: Path | None) -> set[tuple[str, str]]:
    """Load a JSON list of ``[sha256, word]`` pairs already verified by a listener."""
    if path is None or not path.is_file():
        return set()
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError(f"{path}: expected a JSON list of [sha256, word] pairs")
    return {
        listen_digest_key(str(pair[0]), str(pair[1]))
        for pair in raw
        if isinstance(pair, list) and len(pair) == 2
    }


def save_heard_digests(path: Path, digests: Iterable[tuple[str, str]]) -> None:
    """Persist sorted ``[sha256, word]`` pairs to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [[sha, word] for sha, word in sorted(set(digests))]
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def items_from_receipt(receipt_path: Path, *, audio_root: Path | None = None) -> list[ListeningItem]:
    """Build ``ListeningItem`` entries from an A1 lesson ``receipt.json``."""
    data = json.loads(receipt_path.read_text(encoding="utf-8"))
    snd = data.get("sound") if isinstance(data, dict) else None
    if not isinstance(snd, dict):
        raise ValueError(f"{receipt_path}: missing 'sound' object")
    items: list[ListeningItem] = []
    for addr, fact in sorted(snd.items()):
        if not isinstance(fact, dict) or not isinstance(fact.get("sha256"), str):
            continue
        word = str(fact.get("word") or fact.get("text") or "")
        path = (audio_root / addr.lstrip("/")) if audio_root is not None else None
        items.append(ListeningItem(name=Path(addr).stem, sha256=fact["sha256"], word=word, fact=fact, path=path))
    return items


def main(argv: list[str] | None = None) -> int:
    """Plan packed listening batches from a lesson receipt or validate a listener reply."""
    parser = argparse.ArgumentParser(
        prog="python -m scripts.a1_course.sound",
        description="Plan pre-screened, digest-cached listening batches and verify listener replies.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan", help="Pre-screen recordings in a receipt and pack new digests into batches.")
    p_plan.add_argument("receipt", type=Path, help="Path to plans/a1-course/lessons/lesson-NN/receipt.json")
    p_plan.add_argument("--heard", type=Path, default=None, help="JSON file of already-heard [sha256, word] pairs")
    p_plan.add_argument("--audio-root", type=Path, default=None, help="Site public/dist directory to verify audio files exist")
    p_plan.add_argument("--max-files", type=int, default=LISTEN_MAX_FILES, help="Max audio files per listener request")
    p_plan.add_argument("--out", type=Path, default=None, help="Optional JSON path to save the listening plan")

    p_check = sub.add_parser("check-reply", help="Validate a listener reply against a saved plan and update heard digests.")
    p_check.add_argument("plan_file", type=Path, help="Plan JSON written by `sound plan --out`")
    p_check.add_argument("reply_file", type=Path, help="Listener reply file (JSON lines)")
    p_check.add_argument("--heard", type=Path, default=None, help="JSON file of heard [sha256, word] pairs to update")
    p_check.add_argument(
        "--batch",
        type=int,
        default=None,
        help="1-based batch number from the plan to validate (default: all batches)",
    )

    args = parser.parse_args(argv)
    if args.command == "plan":
        heard = load_heard_digests(args.heard)
        items = items_from_receipt(args.receipt, audio_root=args.audio_root)
        plan = plan_listening(items, heard_digests=heard, max_files=args.max_files)
        payload = {
            "skipped": [it.name for it in plan.skipped],
            "rejected": [{"name": it.name, "reasons": list(reasons)} for it, reasons in plan.rejected],
            "missing_audio": [it.name for it in plan.missing_audio],
            "batches": [
                {
                    "files": [
                        [{"name": it.name, "sha256": it.sha256, "word": it.word} for it in packed]
                        for packed in batch.files
                    ]
                }
                for batch in plan.batches
            ],
        }
        rendered = json.dumps(payload, ensure_ascii=False, indent=2)
        if args.out is not None:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(rendered + "\n", encoding="utf-8")
        print(rendered)
        return 2 if plan.missing_audio else 0

    raw_plan = json.loads(args.plan_file.read_text(encoding="utf-8"))
    all_batches = tuple(
        ListeningBatch(
            files=tuple(
                tuple(
                    ListeningItem(name=entry["name"], sha256=entry["sha256"], word=entry["word"], fact={})
                    for entry in packed
                )
                for packed in batch["files"]
            )
        )
        for batch in raw_plan.get("batches", [])
    )
    batches: tuple[ListeningBatch, ...]
    if args.batch is not None:
        if args.batch < 1 or args.batch > len(all_batches):
            print(f"sound: --batch must be between 1 and {len(all_batches)}, got {args.batch}", file=sys.stderr)
            return 2
        batches = (all_batches[args.batch - 1],)
    else:
        batches = all_batches
    loaded_plan = ListeningPlan(skipped=(), rejected=(), missing_audio=(), batches=batches)
    reply_text = args.reply_file.read_text(encoding="utf-8")
    heard = load_heard_digests(args.heard)
    result = run_listening_plan(loaded_plan, lambda _batch: reply_text, heard_digests=heard)
    if args.heard is not None and result.newly_heard:
        save_heard_digests(args.heard, heard)
    print(
        json.dumps(
            {
                "runs": result.runs,
                "aborted": result.aborted,
                "reason": result.reason,
                "newly_heard": [[sha, word] for sha, word in sorted(result.newly_heard)],
                "faults": [{"name": name, "row": row} for name, row in result.faults],
                "unheard": list(result.unheard),
                "skipped_batches": result.skipped_batches,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 1 if (result.aborted or result.faults or result.unheard) else 0


if __name__ == "__main__":
    sys.exit(main())
