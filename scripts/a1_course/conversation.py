"""What a learner hears in the conversations of an A1 lesson: one recording for each whole line, one voice and model
for each person through the lesson, and no jump in the pitch of that voice.

``lesson`` compares the named people of one conversation. This module looks at each line, at the whole lesson, at the
learner's own part and at the conversations without names inside exercises. Only the pitch needs the sound files.
"""

from __future__ import annotations

import csv
import math
import re
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from itertools import combinations
from pathlib import Path
from typing import Any

from bs4.element import Tag

from scripts.a1_course.course import COURSE
from scripts.a1_course.page import CYRILLIC, EXERCISE, HEADINGS, Fault, Page
from scripts.a1_course.sound import (
    COMPUTER_SOURCES,
    COURSE_PEOPLE,
    GOOGLE_VOICES,
    LEARNER,
    ONE_WORD_LINE,
    RATE,
    Turn,
    _label,
    _labels,
    _letters,
    _samples,
    _sentence,
    conversations,
)
from scripts.a1_course.sound import (
    _said as _ukrainian,
)

TICKET = "#14872"
TODAY = "2026-12-28"
# Each entry gives the day, reason, counts by rule and edition printed in the page footer.
# Remove the lesson's entry with the next edition.
KNOWN_FAULTS: dict[int, tuple[str, str, dict[str, int], str]] = {
    1: (TODAY, "Anna reads both sides and the guest speaks in separate takes on the reader's model",
        {"shared": 1, "take": 3, "repeat": 2, "model": 3}, "1.1"),
    2: (TODAY, "Olena has two voices, the lines use separate takes and two files have joins",
        {"voice": 7, "shared": 1, "take": 13, "repeat": 1, "join": 2}, "1.0"),
    3: (TODAY, "the photo scene lacks recordings, Nina has two voices and four files have internal silence",
        {"silent": 17, "glued": 2, "voice": 1, "shared": 1, "join": 4}, "1.0"),
    4: (TODAY, "the shop and street conversations and their lines use Flash Lite",
        {"model": 15}, "1.1"),
    5: (TODAY, "the editor and Mariia speak in separate takes on the reader's model",
        {"glued": 2, "take": 14, "model": 9}, "1.1"),
    6: (TODAY, "the questions and answers play word by word and Andrii has two voices",
        {"glued": 10, "part": 1, "silent": 1, "voice": 2, "row": 3}, "1.0"),
    7: (TODAY, "the street conversation and two exercises in the restored edition wait for whole takes",
        {"silent": 12}, "1.0"),
    8: (TODAY, "the family phrases play word by word and the voices jump in pitch on the reader's model",
        {"pitch": 2, "row": 7, "take": 8, "model": 9}, "1.0"),
    9: (TODAY, "the scene uses separate takes on the reader's model",
        {"silent": 1, "part": 1, "glued": 2, "pitch": 1, "row": 3, "take": 21, "repeat": 2, "model": 24}, "1.0"),  # Remove with #14972.
    10: (TODAY, "Nina speaks with Zephyr, the greetings use separate takes and Friend speaks on two forbidden models",
         {"glued": 3, "voice": 4, "take": 22, "repeat": 2, "model": 25, "mixed": 1}, "1.0"),
}  # fmt: skip


FORBIDDEN_MODELS = {"gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview"}


@dataclass(frozen=True)
class Person:
    voices: tuple[str, ...]
    model: str
    from_lesson: int
    reference: str


def read_people(path: Path) -> dict[str, Person]:
    """A blank voice or model leaves that choice open within each lesson."""
    people: dict[str, Person] = {}
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t")
        if rows.fieldnames != ["person", "voice", "model", "from_lesson", "reference"]:
            raise ValueError(f"{path.name}: expected person, voice, model, from_lesson and reference")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError(f"{path.name}, line {rows.line_num}: expected five columns")
            name, voice = row["person"].strip(), row["voice"].strip()
            label = f"{path.name}, line {rows.line_num}"
            if name not in COURSE_PEOPLE or name in people:
                raise ValueError(f"{label}: unknown or repeated person {name!r}")
            first = row["from_lesson"]
            if not first.isdecimal() or not 1 <= int(first) <= 114:
                raise ValueError(f"{label}: {name} needs a first lesson from 1 to 114")
            voices = tuple(f"computer-{part}" for part in voice.split(" or ")) if voice else ()
            if any(part not in GOOGLE_VOICES for part in voices):
                raise ValueError(f"{label}: unknown voice for {name}: {voice}")
            model = row["model"].strip()
            if model.lower() in FORBIDDEN_MODELS:
                raise ValueError(f"{label}: {model} is forbidden for {name}")
            people[name] = Person(voices, model, int(first), row["reference"])
    if not people:
        raise ValueError(f"{path.name}: no people listed")
    return people


COURSE_VOICES = read_people(COURSE / "persons.tsv")

# Pitch in semitones, set on the conversations of lessons 1 to 10 on 27 December 2026; plans/a1-course/README.md has the
# numbers. A question or an exclamation lies about RISE above a statement of the same voice.
RISE = 2.0
JUMP = 6.0
LOWEST, HIGHEST = 65, 400  # Hz
VOICED = 0.7  # how alike two periods of the sound must be
ENOUGH = 15  # voiced moments of 10 ms; the middle of fewer says little

# The learner's lines that belong to a person of the story, by recording. The page prints “You” beside them and says
# before the conversation whose part the learner takes. In lesson 1 “You” also answers a stranger, as no one in particular.
PARTS = {
    "/audio/a1/lesson-01/strangers-you-introduce.mp3": "Olena",
    "/audio/a1/lesson-01/strangers-you-pleased.mp3": "Olena",
}

About = dict[str, dict[str, str]]
Found = Iterator[tuple[str, str, str]]  # rule, place, reason
REPAIRS = {
    "silent": "record the whole line",
    "glued": "replace the pieces with one take",
    "part": "use a recording of the complete printed line",
    "voice": "use one voice for this person throughout",
    "model": "use one allowed model for this person throughout",
    "shared": "give each speaker a distinct voice",
    "pitch": "record the lines again at a consistent pitch",
}


def _is_line(text: str) -> bool:
    return bool(_sentence(text) or ONE_WORD_LINE.search(text))


def _ordered_lines(props: dict[str, Any], *, whole: bool = False) -> list[Turn]:
    """Lines to put in order. Without a question or explicit playback they are captions or a story."""
    lines = props.get("items") or []
    if not whole and (not all(map(_is_line, lines)) or not any("?" in line for line in lines)):
        return []
    return [Turn("", line, ((props.get("sounds") or {}).get(line, ""),)) for line in lines]


def _printed_exchanges(props: dict[str, Any], about: About) -> Iterator[list[Turn]]:
    """“Кафе́ відчи́нено? — Так, відчи́нено.” inside a question or a sentence with a gap. One recording of the whole
    exchange is enough for it: one reader may say a question and its answer."""
    for item in [*(props.get("questions") or []), *(props.get("items") or [])]:
        text = (item.get("question") or item.get("sentence") or "") if isinstance(item, dict) else ""
        for part in re.findall(r"\*\*([^*]+)\*\*", text) or [text]:
            lines = re.split(r"(?<=[.?!…])\s+—\s+", part)
            if len(lines) < 2 or not all(map(CYRILLIC.search, lines)):
                continue
            right = [option["text"] for option in item.get("options") or [] if isinstance(option, dict) and option.get("correct")]
            answer = item.get("answer") or (right[0] if right else "")
            lines = [line.replace("___", answer) for line in lines]
            sounds = [sound for sound in [*(item.get("sounds") or []), item.get("sound")] if sound]
            says = {_letters(_said(sound["url"], about) or sound.get("text", "")): sound["url"] for sound in sounds}
            if _letters(" ".join(lines)) not in says:
                yield [Turn("", line, (says.get(_letters(line), ""),)) for line in lines]


def _nameless_table(page: Page) -> Iterator[tuple[str, list[Turn]]]:
    """Rows of a line and its English in an exercise, before the learner knows who speaks: a question and an answer."""
    for table in page.soup.select("main table"):
        heading = table.find_previous(HEADINGS)
        place = " ".join(heading.get_text().split()) if heading else ""
        rows = [cells for row in table.find_all("tr") if len(cells := row.find_all("td")) == 2]
        lines = [cells[0] for cells in rows]
        texts = [cell.get_text() for cell in lines]
        if table.find("th") or not EXERCISE.match(place) or not all(map(_is_line, texts)):
            continue
        same_words = len({_letters(text) for text in texts}) == 1  # one sentence with different final marks
        if not same_words and len({"?" in text for text in texts}) == 2:
            yield place, [Turn("", c.get_text(), tuple(str(b["data-say"]) for b in c.select("button[data-say]")), c) for c in lines]


def _said(address: str, about: About) -> str:
    return about.get(Path(address).stem, {}).get("uk", "")


def _with_parts(talks: list[tuple[str, list[Turn]]]) -> list[tuple[str, list[Turn]]]:
    """The same conversations with the person of ``PARTS`` in the place of “You”."""

    def person(turn: Turn) -> str:
        parts = {PARTS.get(address, LEARNER) for address in turn.addresses}
        return parts.pop() if turn.speaker == LEARNER and len(parts) == 1 else turn.speaker

    return [(place, [replace(turn, speaker=person(turn)) for turn in talk]) for place, talk in talks]


def _voices(turn: Turn, about: About) -> list[str]:
    voices = (about.get(Path(address).stem, {}).get("voice", "") for address in turn.addresses)
    return list(dict.fromkeys(voice for voice in voices if voice))


def _quoted(text: str) -> str:
    return f"“{re.sub(r' (?=[.,;:!?…])', '', ' '.join(text.split()))}”"


def _line_fault(turn: Turn, about: About) -> tuple[str, str] | None:
    """Why this line has no single recording that holds it all: the rule and the reason."""
    line, addresses = _quoted(turn.text), [address for address in turn.addresses if address]
    if not addresses:
        return "silent", f"{line} has no recording"
    names = ", ".join(Path(address).stem for address in addresses)
    if len(addresses) > 1:
        return "glued", f"{line} is glued from {len(addresses)} recordings: {names}"
    if names not in about:  # ``sound`` reports a recording that the lesson's data does not name
        return None
    if about[names].get("joined"):
        return "glued", f"{line} is glued from parts in one file: {names}"
    if _letters(said := _said(addresses[0], about)) != _letters(turn.text):
        return "part", f"{line} is not what its recording {names} says: {_quoted(said)}"
    return None


def _named_files(talks: list[tuple[str, list[Turn]]]) -> Iterator[tuple[str, Turn, str]]:
    """Count a file once per printed person. When You repeats a partner's file, it is still the partner speaking."""
    seen: set[tuple[str, str]] = set()
    partners = {
        address for _, talk in talks for turn in talk if turn.speaker not in ("", LEARNER) for address in turn.addresses
    }
    for place, talk in talks:
        for turn in talk:
            person = turn.speaker
            if not person:
                continue
            for address in turn.addresses:
                if person == LEARNER and address in partners:
                    continue
                if address and (person, address) not in seen:
                    seen.add((person, address))
                    yield place, turn, address


def _voice_faults(number: int, talks: list[tuple[str, list[Turn]]], about: About, register: About) -> Found:
    """Compare all voices within a lesson. Only a computer line needs a model or a matching cast assignment."""
    voices: dict[str, str] = {}
    models: dict[str, tuple[str, str]] = {}
    for place, turn, address in _named_files(talks):
        person = turn.speaker
        item = about.get(Path(address).stem, {})
        source, voice = item.get("source"), item.get("voice", "")
        human = bool(source and source not in COMPUTER_SOURCES)
        row = register.get(address.removeprefix("/"))
        if not human and row is None and (source in COMPUTER_SOURCES or voice.startswith("computer-")):
            yield "register", place, f"{person} speaks in {address}, which has no row in recordings.tsv"
            continue
        model = row.get("model", "").strip() if row and not human else ""
        assignment = COURSE_VOICES.get(person)
        if number >= 10 and person in COURSE_PEOPLE and assignment is None:
            yield "cast", place, f"{person} speaks in {address} but has no row in persons.tsv"
        if assignment and number < assignment.from_lesson:
            assignment = None
        if voice:
            expected = voices.setdefault(person, voice)
            if not human and assignment and assignment.voices and voice not in assignment.voices:
                expected = " or ".join(assignment.voices)
            if voice != expected:
                file = f"{address}, {model}" if model else address
                yield "voice", place, f"{person} says {_quoted(turn.text)} with {voice}, not {expected} ({file})"
        if not model:
            continue  # checked_register reports an unnamed model
        if model.lower() in FORBIDDEN_MODELS:
            yield "model", place, f"{person} speaks in {address} on {model}, forbidden for a person"
        first, previous = models.setdefault(person, (address, model))
        if model != previous:
            yield "mixed", place, f"{person} speaks in {first} on {previous} and in {address} on {model}"
        if assignment and assignment.model and model != assignment.model:
            yield "assigned", place, f"{person} speaks in {address} on {model}, but persons.tsv gives {assignment.model}"


def _playback_faults(
    page: Page, talks: list[tuple[str, list[Turn]]], whole_files: dict[str, list[Turn]], about: About, register: About
) -> Found:
    """Whole recordings must match their cuts. Outside the named turns only Leda can be the reader."""
    named = {address for _, talk in talks for turn in talk if turn.speaker for address in turn.addresses}

    def model_of(address: str) -> str:
        return register.get(address.removeprefix("/"), {}).get("model", "").strip()

    for address, lines in whole_files.items():
        model = model_of(address)
        if not model:
            source = about.get(Path(address).stem, {}).get("source")
            if address.removeprefix("/") not in register and isinstance(source, str) and source in COMPUTER_SOURCES:
                yield "register", address, "the whole conversation has no row in recordings.tsv"
            continue
        if model.lower() in FORBIDDEN_MODELS:
            people = ", ".join(dict.fromkeys(turn.speaker for turn in lines if turn.speaker))
            who = f" with {people}" if people else ""
            yield "model", address, f"the whole conversation{who} uses {model}, forbidden for a person"
        cuts = ((turn.speaker, cut, model_of(cut)) for turn in lines for cut in turn.addresses)
        for speaker, cut, other in cuts:
            if other and model != other:
                yield "mixed", address, f"{speaker} speaks in {address} on {model} and in {cut} on {other}"
                break
    for address in dict.fromkeys(address for address, _ in _labels(page)):
        if address in named or address in whole_files:
            continue
        item = about.get(Path(address).stem, {})
        source, voice = item.get("source"), item.get("voice", "")
        model = model_of(address)
        if not isinstance(source, str) or source not in COMPUTER_SOURCES:
            continue
        if voice != "computer-Leda" and model.lower() in FORBIDDEN_MODELS:
            yield "model", address, f"{voice} speaks in {address} on {model}, forbidden for a person"


def _shared_faults(talks: list[tuple[str, list[Turn]]], about: About) -> Found:
    """Two people with one voice, where ``lesson`` cannot see it: the learner's part, and lines without names. A line
    that the learner repeats after a person plays the recording of that person."""
    for place, talk in talks:
        partners = [turn for turn in talk if turn.speaker != LEARNER]
        heard = {address for turn in partners for address in turn.addresses}
        mine = {v for t in talk if t.speaker == LEARNER and not heard & {*t.addresses} for v in _voices(t, about)}
        for person in dict.fromkeys(turn.speaker for turn in partners):
            theirs = {voice for turn in partners if turn.speaker == person for voice in _voices(turn, about)}
            if both := mine & theirs:
                yield "shared", place, f"{LEARNER} and {person} speak with the same voice: {min(both)}"


def _one_voice(place: str, lines: list[Turn], about: About) -> Found:
    voices = [voice for turn in lines for voice in _voices(turn, about)]
    if len(voices) > 1 and len({*voices}) == 1:
        yield "shared", place, f"a question and its answer have the same voice: {voices[0]}"


def pitch(path: Path) -> float | None:
    """The median pitch of a recording in Hz, by autocorrelation; None when too little of it has a voice."""
    import numpy

    size, step, shortest, longest = RATE // 25, RATE // 100, RATE // HIGHEST, RATE // LOWEST
    samples = _samples(path, RATE)[0] / 32768
    if len(samples) < size:
        return None
    windows = numpy.lib.stride_tricks.sliding_window_view(samples, size)[::step]
    windows = windows - windows.mean(axis=1, keepdims=True)
    shape = numpy.hanning(size)

    def alike(rows: Any) -> Any:
        rows = numpy.fft.irfft(numpy.abs(numpy.fft.rfft(rows, 2048, axis=-1)) ** 2, axis=-1)[..., :size]
        return rows / (rows[..., :1] + 1e-9)

    # Divided by the same measure of the window itself, a long period weighs as much as a short one.
    match = (alike(windows * shape) / alike(shape).clip(1e-3))[:, shortest - 1 : longest + 2]
    before, here, after = match[:, :-2], match[:, 1:-1], match[:, 2:]
    best = here.max(axis=1, keepdims=True)
    # The first peak that is nearly the best one: a later one may be two periods, an octave too low.
    peaks = (here >= before) & (here > after) & (here > 0.85 * best)
    level = numpy.sqrt((windows**2).mean(axis=1))
    voiced = numpy.flatnonzero((best[:, 0] >= VOICED) & peaks.any(axis=1) & (level > 0.06 * level.max()))
    if len(voiced) < ENOUGH:
        return None
    first = peaks[voiced].argmax(axis=1)
    left, top, right = (rows[voiced, first] for rows in (before, here, after))
    between = 0.5 * (left - right) / (left - 2 * top + right)  # the true peak lies between two samples
    return float(numpy.median(RATE / (shortest + first + between)))


def jump(low: tuple[str, float], high: tuple[str, float]) -> float:
    """Semitones between two lines, each a text and its pitch, less the rise of a question or an exclamation."""
    raised = re.search("[?!]", high[0]) and not re.search("[?!]", low[0])
    return 12 * math.log2(high[1] / low[1]) - (RISE if raised else 0)


def _pitch_faults(talks: list[tuple[str, list[Turn]]], about: About, dist: Path) -> Found:
    """One person in one conversation whose lines lie so far apart that they sound like two people."""
    lines: dict[tuple[str, str], dict[str, str]] = {}
    for place, talk in talks:
        partners = {address for turn in talk if turn.speaker != LEARNER for address in turn.addresses}
        for turn in talk:
            if turn.speaker == LEARNER and partners.intersection(turn.addresses):
                continue
            if turn.speaker and not _line_fault(turn, about):
                lines.setdefault((place, turn.speaker), {}).setdefault(turn.addresses[0], turn.text)
    lines = {who: said for who, said in lines.items() if len(said) > 1}
    addresses = [*dict.fromkeys(address for said in lines.values() for address in said)]
    files = {address: path for address in addresses if (path := dist / address[1:]).is_file()}
    with ThreadPoolExecutor(8) as pool:
        heard = dict(zip(files, pool.map(pitch, files.values()), strict=True))
    for (place, person), said in lines.items():
        known = sorted(((text, hz) for address, text in said.items() if (hz := heard.get(address))), key=lambda x: x[1])
        if len(known) < 2:
            continue
        low, high = max(combinations(known, 2), key=lambda pair: jump(*pair))
        if (size := jump(low, high)) > JUMP:
            told = " and ".join(f"{_quoted(text)} at {hz:.0f} Hz" for text, hz in (low, high))
            yield "pitch", place, f"the voice of “{person}” jumps by {size:.1f} semitones: {told}"


def _phrase_rows(page: Page, talks: list[tuple[str, list[Turn]]]) -> Found:
    """Adjacent word buttons in prose or a table form a phrase. A vocabulary strip is a list of independent words."""
    cells = {id(turn.cell) for _, talk in talks for turn in talk if turn.cell is not None}
    for block in page.soup.select("main p:not(.row), main td, main figcaption"):
        if id(block) in cells or block.find_parent("astro-island"):
            continue
        run: list[str] = []
        for node in [*block.children, "."]:
            if isinstance(node, Tag) and node.name == "button" and node.get("data-say"):
                label = _label(node)
                if _ukrainian(label) and not _sentence(label):
                    run.append(label)
                    if not ONE_WORD_LINE.search(label):
                        continue
            elif re.fullmatch(r"[\s–—-]*", str(node)):
                continue
            if len(run) > 1:
                yield "row", _quoted(" ".join(run)), "plays as separate words, so give the whole phrase one recording"
            run.clear()


def _take_faults(talks: list[tuple[str, list[Turn]]], about: About, register: About) -> Found:
    """The way identifies a conversation and the raw checksum distinguishes one take from another."""
    for place, talk in talks:
        if len(talk) < 2:
            continue
        takes: set[str] = set()
        for turn in talk:
            for address in turn.addresses:
                source = about.get(Path(address).stem, {}).get("source")
                if not isinstance(source, str) or source not in COMPUTER_SOURCES:
                    continue
                row = register.get(address.removeprefix("/"), {})
                raw = row.get("raw_sha256", "")
                if row.get("way") != "conversation" or not re.fullmatch(r"[0-9a-f]{64}", raw):
                    yield "take", place, f"{_quoted(turn.text)} ({address}) needs a line from one take of the whole conversation"
                else:
                    takes.add(raw)
        if len(takes) > 1:
            yield "take", place, "the computer lines come from different takes, so use one take of the whole conversation"


def _repeat_faults(page: Page, talks: list[tuple[str, list[Turn]]], about: About) -> Found:
    """A button quoting a complete turn must play one of the files used for that turn, including in an exercise. A
    person may also say a phrase that only computer voices say in the conversations."""

    def source(address: str) -> str:
        return about.get(Path(address).stem, {}).get("source", "")

    lines: dict[tuple[str, bool], set[str]] = {}
    for _, talk in talks:
        if len(talk) < 2:
            continue
        for turn in talk:
            if len(turn.addresses) == 1 and turn.addresses[0]:
                lines.setdefault((_ukrainian(turn.text), "?" in turn.text), set()).add(turn.addresses[0])
    for address, label in dict.fromkeys(_labels(page)):
        if not (_sentence(label) or ONE_WORD_LINE.search(label)):
            continue
        files = lines.get((_ukrainian(label), "?" in label))
        if not files or address in files:
            continue
        person = source(address) and source(address) not in COMPUTER_SOURCES
        if not person or any(source(file) not in COMPUTER_SOURCES for file in files):
            yield "repeat", address, f"{_quoted(label)} repeats a conversation line, so play {', '.join(sorted(files))}"


def all_faults(page: Page, about: About, dist: Path, register: About | None = None) -> list[tuple[str, str, str]]:
    """Every fault with its rule, also those of the lessons in ``KNOWN_FAULTS``."""
    talks = [*conversations(page)]
    people = _with_parts(talks)  # whose voice it is; the learner still needs another voice than the partner
    ordered = [(p.place, lines) for p in page.components if p.name == "Order" and (lines := _ordered_lines(p.props))]
    ordered_takes = [
        (p.place, _ordered_lines(p.props, whole=bool(p.props.get("conversation"))))
        for p in page.components
        if p.name == "Order"
    ]
    printed = [(p.place, lines) for p in page.components for lines in _printed_exchanges(p.props, about)]
    nameless = [*_nameless_table(page)]
    everywhere = [*talks, *ordered, *printed, *nameless]
    whole_files: dict[str, list[Turn]] = {}
    playback = list(conversations(page, by_playback=True, whole_files=whole_files))
    for part in page.components:
        if part.name == "WholeConversation" and (address := part.props.get("url")):
            whole_files.setdefault(address, [])
        if part.name == "Order" and isinstance(whole := part.props.get("conversation"), dict) and whole.get("url"):
            whole_files.setdefault(whole["url"], []).extend(_ordered_lines(part.props, whole=True))
    return [
        *(
            (why[0], place, why[1])
            for place, talk in everywhere
            for turn in talk
            if not (turn.own and not any(turn.addresses)) and (why := _line_fault(turn, about))
        ),
        *_voice_faults(page.lesson, people, about, register or {}),
        *_playback_faults(page, talks, whole_files, about, register or {}),
        *_shared_faults(talks, about),
        *(fault for place, lines in ordered for fault in _one_voice(place, lines, about)),
        *_pitch_faults(people, about, dist),
        *_phrase_rows(page, everywhere),
        *_take_faults([*playback, *ordered_takes, *printed, *nameless], about, register or {}),
        *_repeat_faults(page, everywhere, about),
    ]


def known_edition(page: Page) -> bool:
    """A missing or different footer cannot carry the allowance over to another edition."""
    footer = page.soup.select_one("[data-page-version] span")
    if page.lesson not in KNOWN_FAULTS or footer is None:
        return False
    version = footer.get_text().partition("·")[0].strip()
    return version == f"Version {KNOWN_FAULTS[page.lesson][3]}"


def conversation_faults(
    page: Page, about: About, dist: Path, register: About | None = None, extra: dict[str, list[Fault]] | None = None
) -> list[Fault]:
    """With ``about`` from ``sound.sources``. A rule with more faults than ``KNOWN_FAULTS`` allows returns them all."""
    day, reason, known, _ = KNOWN_FAULTS[page.lesson] if known_edition(page) else ("", "", {}, "")
    found: dict[str, list[Fault]] = {rule: [] for rule in known}
    found.update(extra or {})
    for rule, place, why in all_faults(page, about, dist, register):
        if rule in REPAIRS:
            why = f"{why}, so {REPAIRS[rule]}"
        found.setdefault(rule, []).append(Fault(page.lesson, place, why))
    faults = []
    for rule, rows in found.items():
        if len(rows) > known.get(rule, 0):
            faults += rows
            continue
        for row in rows:
            print(f"known fault, {day}, {reason}, {TICKET}: {row}")
        if len(rows) < known.get(rule, 0):
            print(f"lesson {page.lesson}: “{rule}” has {len(rows)} faults, not {known[rule]}: lower KNOWN_FAULTS, {TICKET}")
    if known and not any(found.values()):
        print(f"lesson {page.lesson} has no such faults any more: take it off KNOWN_FAULTS, {TICKET}")
    return faults
