"""What a learner hears in a whole A1 lesson: no sentence joined from recordings of several people, and one voice for each
person of a conversation. The recordings themselves are checked in ``sound``.

A public lesson that is older than these rules stands in ``KNOWN_GAPS`` until somebody repairs it.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from itertools import combinations
from pathlib import Path

from scripts.a1_course.page import Fault, Page
from scripts.a1_course.sound import GEMINI, conversations

TICKET = "#14882"
# Gaps of the lessons that were public before these rules, by rule. More gaps than here fail the lesson, and a repaired
# lesson leaves the list. The list only gets shorter: a new lesson has no gaps.
KNOWN_GAPS: dict[int, dict[str, int]] = {
    3: {"joined": 5, "voice": 2},
    4: {"joined": 4, "voice": 7},
    5: {"voice": 2},
    6: {"voice": 3},
}

# Who the people of the course are, and who speaks in our recordings. A person or a voice without an entry is not judged.
MEN = {"Andrii", "Dad", "Ivan", "Pavlo", "Dmytro", "Marko", "Denys", "Boy", "Man"}
WOMEN = {"Olena", "Mariia", "Nina", "Mum", "Vira", "Oksana", "Anna", "Girl", "Woman"}
READS = re.compile(r" (?:reads|says|asks|answers|writes)$")  # “Nina reads” in the place of a name is Nina
MEN_VOICES = {"computer-Puck", "computer-dad"}
WOMEN_VOICES = {"computer-Leda", "computer-Zephyr", "computer-olena", "computer-nina", "anna", "halia", "svitlana",
                "andriana", "female-mezzo-senior-warm"}  # fmt: skip
GOOGLE_VOICES = ("computer-Leda", "computer-Puck", "computer-Zephyr")


def _joined(about: dict[str, dict[str, str]]) -> Iterator[tuple[str, str]]:
    for name, item in about.items():
        if item.get("joined"):
            yield name, "is joined from parts; one person must say the whole in one recording"


def _voices(page: Page, about: dict[str, dict[str, str]]) -> Iterator[tuple[str, str]]:
    for place, talk in conversations(page):
        voices: dict[str, dict[str, None]] = {}
        for turn in talk:
            if turn.speaker == "You":  # the learner's own line has no voice of its own
                continue
            known = (about.get(Path(address).stem, {}).get("voice", "") for address in turn.addresses)
            voices.setdefault(READS.sub("", turn.speaker), {}).update((voice, None) for voice in known if voice)
        for person, own in voices.items():
            if len(own) > 1:
                yield place, f"{person} speaks with {len(own)} voices: {', '.join(own)}"
            wrong = WOMEN_VOICES if person in MEN else MEN_VOICES if person in WOMEN else set()
            if unfit := wrong & own.keys():
                yield place, f"the voice {min(unfit)} does not fit {person}"
        for one, other in combinations(voices, 2):
            if both := voices[one].keys() & voices[other].keys():
                yield place, f"{one} and {other} speak with the same voice: {min(both)}"
    for name, item in about.items():
        if item.get("source") == GEMINI and item.get("voice") not in GOOGLE_VOICES:
            yield name, f"“{item.get('voice')}” is no voice of the course ({', '.join(GOOGLE_VOICES)})"


def lesson_faults(page: Page, about: dict[str, dict[str, str]]) -> list[Fault]:
    """``about`` comes from ``sound.sources``. The known gaps of an old lesson are printed and fail nothing."""
    found = {"joined": [*_joined(about)], "voice": [*_voices(page, about)]}
    known, faults = KNOWN_GAPS.get(page.lesson, {}), []
    for rule, gaps in found.items():
        rows = [Fault(page.lesson, place, reason) for place, reason in gaps]
        if len(rows) > known.get(rule, 0):
            faults += rows
        else:
            for row in rows:
                print(f"known gap, waits for {TICKET}: {row}")
    if known and not any(found.values()):
        faults.append(Fault(page.lesson, "KNOWN_GAPS", "the lesson has no gaps any more; take it off this list in scripts/a1_course/lesson.py"))
    return faults
