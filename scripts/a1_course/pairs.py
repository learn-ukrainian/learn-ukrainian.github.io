"""Do two people of one conversation sound like two people? A learner should hear with closed eyes who speaks.

``check`` asks this for each conversation on a page in which two computer voices of the same sex speak. The command judges
a new take before anybody hears it, and its limits are stricter. Both measure the pitch and the colour of each line.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import combinations, pairwise
from pathlib import Path
from statistics import fmean, median
from typing import Any

from lu_machinery.common.scratch import ensure_scratch_root

from scripts.a1_course import sound, takes
from scripts.a1_course.conversation import JUMP, jump, pitch
from scripts.a1_course.page import Fault, Page

# The three directions in ``takes.colour`` in which voices differ most, measured by how much one voice varies from line to
# line. These axes were fitted on 29 December 2026 from 1,627 lines by nine women, excluding the test scenes.
# The fitting calculation is outside this repository.
AXES = (
    (-0.11, 0.15, -0.06, 0.06, -0.08, 0.38, 0.03, 0.37, -0.29, -0.36, -0.42, -0.19, -0.30, 0.50, 0.33, -0.71, 0.09, 0.51, -0.45, -0.38),
    (0.01, 0.01, -0.03, 0.18, -0.20, 0.47, -0.01, -0.14, -0.04, 0.33, -0.54, 0.14, 0.81, 0.09, -0.08, -0.34, -0.51, 0.20, 0.01, 0.48),
    (-0.09, 0.16, -0.14, 0.26, 0.28, -0.10, 0.58, -0.11, 0.08, 0.33, 0.07, -0.28, -0.14, -0.28, 0.34, -0.25, 0.40, 0.14, 0.31, -0.14),
)  # fmt: skip
# The limits follow the owner's ear; the README has his scenes and their numbers.
CLOSE, CLOSE_IN_A_TAKE = 1.0, 1.5  # semitones between the middle pitches of two people
ALIKE, ALIKE_IN_A_TAKE = 0.0, 0.3  # distance of the voices; one voice compared with itself gives 0 on average
ENOUGH = 2  # lines of each person; with fewer the distance of the voices is mostly chance, so only the pitch decides

# Scenes of public editions from before this check, by the number of their files. The check prints them and refuses
# nothing. Each goes with the next edition of its lesson; a new recording has another number. This list only gets shorter.
OLD_SCENES = {"074c17e7dd349544": 5, "a3eef5fe0720bcc9": 9}
# Only the owner's ear allows a scene that fails: the number that the fault prints for its files, and a reason such as
# "The owner heard it on 2026-12-29 and knew both women". KNOWN_FAULTS has no say here, and neither has any other reason.
HEARD: dict[str, str] = {}
BY_THE_OWNER = re.compile(r"The owner heard .*\b\d{4}-\d{2}-\d{2}\b")


@dataclass(frozen=True)
class Line:
    person: str
    voice: str
    text: str
    hertz: float | None
    colour: Sequence[float] | None


@dataclass(frozen=True)
class Pair:
    low: str
    high: str
    apart: float | None  # semitones between the middle pitches
    near: tuple[float, ...]  # and between neighbouring lines; below 0 the lower person is the higher one
    voices: float | None  # the distance of the voices
    lines: int  # of the person who says fewer
    same: bool  # one computer voice for both

    def __str__(self) -> str:
        if self.same:
            return f"“{self.low}” and “{self.high}” have the same computer voice"
        pitches = "no measured pitch" if self.apart is None else f"middle pitches {self.apart:.1f} semitones apart"
        near = f", the closest neighbouring lines {min(self.near, key=abs):.1f}" if self.near else ""
        voices = "not measured" if self.voices is None else f"{self.voices:.1f} apart (0 is one voice)"
        weak = " but one line says little about a voice" if self.lines < ENOUGH else ""
        return f"“{self.low}” and “{self.high}”: {pitches}{near}, voices {voices}{weak}"

    def like_one(self, semitones: float = CLOSE, distance: float = ALIKE) -> bool:
        close = self.apart is not None and self.apart < semitones
        return self.same or close or (self.voices is not None and self.voices <= distance and self.lines >= ENOUGH)


def _sex(person: str, voice: str) -> str:
    for women, men, name in ((takes.WOMEN, takes.MEN, voice), (sound.WOMEN, sound.MEN, person)):
        if name in women | men:
            return "woman" if name in women else "man"
    return ""


def _distance(one: list[Line], other: list[Line]) -> float | None:
    """How far apart two voices lie, squared, less what chance gives for so few lines."""
    places = [[[math.sumprod(axis, line.colour) for axis in AXES] for line in own if line.colour] for own in (one, other)]
    if not all(places):
        return None
    middles = [[fmean(part) for part in zip(*own, strict=True)] for own in places]
    return math.dist(*middles) ** 2 - len(AXES) * sum(1 / len(own) for own in places)


def compare(lines: list[Line]) -> Iterator[Pair]:
    """Each two people of one conversation, unless they are a man and a woman."""
    people: dict[str, list[Line]] = {}
    for line in lines:
        people.setdefault(line.person, []).append(line)
    for one, other in combinations(people.values(), 2):
        if {_sex(own[0].person, own[0].voice) for own in (one, other)} == {"man", "woman"}:
            continue
        middle = {own[0].person: median(known) for own in (one, other) if (known := [line.hertz for line in own if line.hertz])}
        low, high = sorted((one[0].person, other[0].person), key=lambda person: middle.get(person, 0))
        near = tuple(
            12 * math.log2(b.hertz / a.hertz) * (1 if a.person == low else -1)
            for a, b in pairwise(lines)
            if {a.person, b.person} == {low, high} and a.hertz and b.hertz
        )
        apart = 12 * math.log2(middle[high] / middle[low]) if len(middle) == 2 else None
        same = bool({line.voice for line in one} & {line.voice for line in other} - {""})
        yield Pair(low, high, apart, near, _distance(one, other), min(len(one), len(other)), same)


def take_faults(lines: list[Line]) -> tuple[list[str], list[str]]:
    """What speaks against a new take, and hints for the listener. What has no measured pitch fails too."""
    faults: list[str] = []
    hints: list[str] = []
    for pair in compare(lines):
        (faults if pair.apart is None or pair.like_one(CLOSE_IN_A_TAKE, ALIKE_IN_A_TAKE) else hints).append(str(pair))
        if pair.near and min(pair.near) < 0:
            hints.append(f"“{pair.low}”, the lower voice, speaks higher than “{pair.high}” in neighbouring lines, by {-min(pair.near):.1f} semitones")
    for person in dict.fromkeys(line.person for line in lines):
        said = sorted(((line.text, line.hertz) for line in lines if line.person == person and line.hertz), key=lambda x: x[1])
        if (size := max((jump(*two) for two in combinations(said, 2)), default=0)) > JUMP:
            faults.append(f"the voice of “{person}” jumps by {size:.1f} semitones, more than {JUMP:.0f}")
    return faults, hints


def _colour(samples: Any) -> Any:
    return takes.colour(samples).tolist() if samples.any() else None


def page_faults(page: Page, about: dict[str, dict[str, str]], dist: Path) -> list[Fault]:
    """Report a pair that sounds like one person or cannot be measured."""
    talks = [*sound.conversations(page, by_playback=True)]
    played = {address for _, talk in talks for turn in talk for address in turn.addresses if address}
    talks += [scene for scene in sound.conversations(page) if not played & {a for turn in scene[1] for a in turn.addresses}]
    faults = []
    for place, talk in talks:
        partners = {address for turn in talk if turn.speaker != sound.LEARNER for address in turn.addresses}
        lines, files = [], []
        for turn in talk:
            file = dist / turn.addresses[0][1:] if len(turn.addresses) == 1 and turn.addresses[0] else None
            item = about.get(file.stem, {}) if file else {}
            source = item.get("source")
            computer = isinstance(source, str) and source in sound.COMPUTER_SOURCES
            repeats = turn.speaker == sound.LEARNER and partners.intersection(turn.addresses)
            if turn.speaker and file and file.is_file() and computer and not repeats:
                files.append(file)
                lines.append(Line(turn.speaker, item.get("voice", "").removeprefix("computer-"), turn.text, None, None))
        if not any(compare(lines)):
            continue
        lines = [
            Line(line.person, line.voice, line.text, pitch(file), _colour(sound._samples(file, sound.RATE)[0] / 32768))
            for line, file in zip(lines, files, strict=True)
        ]
        number = hashlib.sha256(b"".join(hashlib.sha256(file.read_bytes()).digest() for file in files)).hexdigest()[:16]
        for pair in compare(lines):
            if pair.like_one():
                why = f"two people sound like one, {pair}, so record the conversation again (scene {number})"
            elif pair.apart is None:
                if pair.voices is None:
                    why = f"could not measure whether the two voices differ, {pair} (scene {number})"
                else:
                    print(f"lesson {page.lesson}: note, {place}: pitch not measured, {pair} (scene {number})")
                    continue
            else:
                continue
            heard = HEARD.get(number, "")
            if BY_THE_OWNER.match(heard) or number in OLD_SCENES:
                print(f"lesson {page.lesson}: {heard or 'known fault until the next edition'}: {place}: {pair}")
                continue
            faults.append(Fault(page.lesson, place, why))
    return faults


def read_take(path: Path, jobs: list[dict[str, Any]], out: Path) -> list[Line]:
    """The lines of a raw take, cut where ``takes`` cut it."""
    name, _, number = path.stem.rpartition("-")
    job = next((job for job in jobs if job["name"] == name), None)
    with (out / "takes.jsonl").open(encoding="utf-8") as stream:
        rows = [json.loads(row) for row in stream if row.strip()]
    row = next((row for row in rows if row["name"] == name and "take" in row and str(row["take"]) == number), None)
    if job is None or row is None or row["result"] == "refused" or len(row["cuts"]) != len(job["lines"]) - 1:
        raise ValueError("the cutter has no lines of this take, or refused it")
    if not path.is_file():
        raise ValueError("the recording is missing")
    samples = sound._samples(path, sound.RATE)[0] / 32768
    if not samples.any():
        raise ValueError("no sound: the recording is empty, silent or unreadable")
    edges = [round(cut * sound.RATE) for cut in (0, *row["cuts"], len(samples) / sound.RATE)]
    lines = []
    with tempfile.TemporaryDirectory(prefix="pairs-", dir=ensure_scratch_root()) as work:
        for line, (start, end) in zip(job["lines"], pairwise(edges), strict=True):
            part, voice = samples[start:end], job["voices"][line["speaker"]].removeprefix("computer-")
            lines.append(Line(line["speaker"], voice, line["text"], takes._pitch(part, Path(work) / "line.wav"), _colour(part)))
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.a1_course.pairs",
        description="Judge by pitch and voice whether the people of a new take sound like different people.\n"
        "Use it after scripts.a1_course.takes and before anybody listens. It does not judge words, tune or charm.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example:\n  .venv/bin/python -m scripts.a1_course.pairs JOBS.json OUT raw/lesson-05-magazine-2.wav\n"
        "Outputs: a line for each take and what speaks against it. No file changes.\n"
        "Exit codes: 0 every take is good, 1 a take fails, 2 wrong use.\n"
        "Related: scripts/a1_course/takes.py, plans/a1-course/README.md, issue #15075",
    )
    parser.add_argument("jobs", type=Path, help="the JOBS.json that the cutter read")
    parser.add_argument("out", type=Path, help="the folder that the cutter wrote, with takes.jsonl")
    parser.add_argument("takes", type=Path, nargs="+", help="raw takes named NAME-1.wav, NAME-2.wav …")
    args = parser.parse_args(argv)
    jobs, bad = takes.read_jobs(args.jobs), 0
    for path in args.takes:
        try:
            faults, hints = take_faults(read_take(path, jobs, args.out))
        except (OSError, ValueError) as error:
            faults, hints = [str(error)], []
        bad += bool(faults)
        print(f"{path.name}: {'fails' if faults else 'good'}")
        for text in [*faults, *(f"hint: {hint}" for hint in hints)]:
            print(f"  {text}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
