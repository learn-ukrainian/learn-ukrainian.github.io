"""What a learner hears in a whole A1 lesson: no sentence joined from recordings of several people, and one voice for each
person of a conversation. The recordings themselves are checked in ``sound``.

A repaired lesson still in ``KNOWN_GAPS`` passes with a note to remove its entry.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import combinations
from pathlib import Path

from scripts.a1_course.page import Fault, Page
from scripts.a1_course.sound import GEMINI, GOOGLE_VOICES, MADE_VOICES, MEN, WOMEN, conversations, google_voices

TICKET = "#14882"
# Older lessons may have the gaps listed here, and a lesson with no gaps left passes with a note to remove its entry.
KNOWN_GAPS: dict[int, dict[str, int]] = {
    3: {"joined": 5, "voice": 2},
    6: {"voice": 3},
}

# Who speaks in our recordings. A person or a voice without an entry is not judged.
MEN_VOICES = {"computer-Achird", "computer-Puck", "computer-Umbriel", "computer-dad"}
WOMEN_VOICES = {"computer-Achernar", "computer-Aoede", "computer-Autonoe", "computer-Gacrux", "computer-Laomedeia",
                "computer-Leda", "computer-Sulafat", "computer-Zephyr", "computer-olena", "computer-nina", "anna", "halia", "svitlana", "andriana", "female-mezzo-senior-warm",
                *(f"computer-{name}" for name in MADE_VOICES)}  # fmt: skip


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
            voices.setdefault(turn.speaker, {}).update((voice, None) for voice in known if voice)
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
        if item.get("source") == GEMINI and not google_voices(voice := item.get("voice", "")):
            yield (
                name,
                f"“{voice}” is no voice of the course ({', '.join(GOOGLE_VOICES)}). "
                "For two voices use computer-Leda and computer-Puck, first speaker first.",
            )


def lesson_faults(page: Page, about: dict[str, dict[str, str]], *, allow_known: bool = True) -> list[Fault]:
    """With ``about`` from ``sound.sources``, print notes for allowed gaps and repaired entries and return excess gaps."""
    found = {"joined": [*_joined(about)], "voice": [*_voices(page, about)]}
    known, faults = (KNOWN_GAPS.get(page.lesson, {}) if allow_known else {}), []
    for rule, gaps in found.items():
        rows = [Fault(page.lesson, place, reason) for place, reason in gaps]
        if len(rows) > known.get(rule, 0):
            faults += rows
        else:
            for row in rows:
                print(f"known gap, waits for {TICKET}: {row}")
            if any(found.values()) and len(rows) < known.get(rule, 0):
                print(f"lesson {page.lesson}: lower KNOWN_GAPS for {rule} to {len(rows)}, {TICKET}")
    if known and not any(found.values()):
        print(f"lesson {page.lesson} has no gaps any more: take it off KNOWN_GAPS, {TICKET}")
    return faults
