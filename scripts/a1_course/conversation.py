"""What a learner hears in the conversations of an A1 lesson: one recording for each whole line, one voice for each person
through the lesson, and no jump in the pitch of that voice.

``lesson`` compares the named people of one conversation. This module looks at each line, at the whole lesson, at the
learner's own part and at the conversations without names inside exercises. Only the pitch needs the sound files.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path
from typing import Any

from scripts.a1_course.exercises import LEARNER
from scripts.a1_course.page import CYRILLIC, EXERCISE, HEADINGS, Fault, Page
from scripts.a1_course.sound import MEN, ONE_WORD_LINE, RATE, Turn, _letters, _sentence, conversations

TICKET = "#14872"
TODAY = "2026-12-27"
# Lessons that were public before this check: the day of the entry, the reason, and how many faults of each rule they may
# have. The next edition repairs them; a repaired lesson passes with a note to take it off. No other lesson may stand here.
KNOWN_FAULTS: dict[int, tuple[str, str, dict[str, int]]] = {
    2: (TODAY, "recorded before the course chose its voices", {"voice": 16, "shared": 1}),
    3: (TODAY, "most lines of the photo scene were never recorded", {"silent": 17, "glued": 2, "voice": 5, "shared": 1}),
    4: (TODAY, "the greeting waits for a take; Andrii begins low and ends high", {"silent": 1, "pitch": 2}),
    5: ("2026-12-28", "the editor still speaks with Zephyr; two lines have a recording for each sentence",
        {"glued": 2, "voice": 4}),
    6: (TODAY, "the lines are put together from single words", {"glued": 10, "part": 1, "silent": 1, "voice": 8}),
    7: (TODAY, "the printed question before the answer has no recording", {"silent": 1}),
    8: (TODAY, "one line of each person was read much higher", {"pitch": 2}),
    9: ("2026-12-28", "Nina still speaks with Zephyr; two lines wait for a take, two are in parts, one of the boy is much higher",
        {"silent": 1, "part": 1, "glued": 2, "pitch": 1, "voice": 9}),
    10: ("2026-12-28", "Nina still speaks with Zephyr; three greetings have a recording for each sentence",
         {"glued": 3, "voice": 4}),
}  # fmt: skip

# The voice that a person keeps in every lesson. Another person keeps the first voice they have in a lesson.
COURSE_VOICES = {
    **dict.fromkeys(MEN, "computer-Puck"),
    **dict.fromkeys(("Olena", "Mariia", "Mum"), "computer-Leda"),
    "Nina": "computer-Gacrux",
    "Editor": "computer-Gacrux",
    "Vira": "computer-Sulafat",
}
# Pitch in semitones, set on the conversations of lessons 1 to 10 on 27 December 2026; plans/a1-course/README.md has the
# numbers. A question or an exclamation lies about RISE above a statement of the same voice.
RISE = 2.0
JUMP = 6.0
LOWEST, HIGHEST = 65, 400  # Hz
VOICED = 0.7  # how alike two periods of the sound must be
ENOUGH = 15  # voiced moments of 10 ms; the middle of fewer says little

About = dict[str, dict[str, str]]
Found = Iterator[tuple[str, str, str]]  # rule, place, reason


def _is_line(text: str) -> bool:
    return bool(_sentence(text) or ONE_WORD_LINE.search(text))


def _ordered_lines(props: dict[str, Any]) -> list[Turn]:
    """The lines that an exercise asks to put in order. Without a question among them they are captions or a story."""
    lines = props.get("items") or []
    if not all(map(_is_line, lines)) or not any("?" in line for line in lines):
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
        if len({"?" in text for text in texts}) == 2:
            yield place, [Turn("", c.get_text(), tuple(str(b["data-say"]) for b in c.select("button[data-say]")), c) for c in lines]


def _said(address: str, about: About) -> str:
    return about.get(Path(address).stem, {}).get("uk", "")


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


def _voice_faults(talks: list[tuple[str, list[Turn]]], about: About) -> Found:
    """A line of a person in another voice than the voice of the course, or than their first one in the lesson."""
    own = dict(COURSE_VOICES)
    for place, talk in talks:
        for turn in talk:
            if turn.speaker in ("", LEARNER) or not (voices := _voices(turn, about)):
                continue
            voice = own.setdefault(turn.speaker, voices[0])
            if others := [other for other in voices if other != voice]:
                yield "voice", place, f"{turn.speaker} says {_quoted(turn.text)} with {', '.join(others)}, not {voice}"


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
    import av
    import numpy

    try:
        with av.open(str(path)) as file:
            to_mono = av.AudioResampler(format="s16", layout="mono", rate=RATE)
            frames = [part for frame in [*file.decode(audio=0), None] for part in to_mono.resample(frame)]
    except (av.FFmpegError, IndexError):  # not a sound file; ``sound`` reports it
        return None
    size, step, shortest, longest = RATE // 25, RATE // 100, RATE // HIGHEST, RATE // LOWEST
    samples = numpy.concatenate([numpy.zeros(0), *(frame.to_ndarray().ravel() / 32768 for frame in frames)])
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
        for turn in talk:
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


def all_faults(page: Page, about: About, dist: Path) -> list[tuple[str, str, str]]:
    """Every fault with its rule, also those of the lessons in ``KNOWN_FAULTS``."""
    talks = iter(conversations(page))
    dialogues = []
    # conversations yields the DialogueBox components first, in page order, then the tables.
    for part in page.components:
        if part.name == "DialogueBox":
            place, turns = next(talks)
            if part.props.get("conversation") is False:
                turns = [turn for turn in turns if turn.speaker != LEARNER or any(turn.addresses)]
            dialogues.append((place, turns))
    named = [*dialogues, *talks]
    ordered = [(p.place, lines) for p in page.components if p.name == "Order" and (lines := _ordered_lines(p.props))]
    printed = [(p.place, lines) for p in page.components for lines in _printed_exchanges(p.props, about)]
    everywhere = [*named, *ordered, *printed, *_nameless_table(page)]
    return [
        *((why[0], place, why[1]) for place, talk in everywhere for turn in talk if (why := _line_fault(turn, about))),
        *_voice_faults(named, about),
        *_shared_faults(named, about),
        *(fault for place, lines in ordered for fault in _one_voice(place, lines, about)),
        *_pitch_faults(named, about, dist),
    ]


def conversation_faults(page: Page, about: About, dist: Path) -> list[Fault]:
    """With ``about`` from ``sound.sources``. A rule with more faults than ``KNOWN_FAULTS`` allows returns them all."""
    day, reason, known = KNOWN_FAULTS.get(page.lesson, ("", "", {}))
    found: dict[str, list[Fault]] = {rule: [] for rule in known}
    for rule, place, why in all_faults(page, about, dist):
        found.setdefault(rule, []).append(Fault(page.lesson, place, why))
    faults = []
    for rule, rows in found.items():
        if len(rows) > known.get(rule, 0):
            faults += rows
            continue
        for row in rows:
            print(f"known fault, {day}, {reason}, {TICKET}: {row}")
        if len(rows) < known[rule]:
            print(f"lesson {page.lesson}: “{rule}” has {len(rows)} faults, not {known[rule]}: lower KNOWN_FAULTS, {TICKET}")
    if known and not any(found.values()):
        print(f"lesson {page.lesson} has no such faults any more: take it off KNOWN_FAULTS, {TICKET}")
    return faults
