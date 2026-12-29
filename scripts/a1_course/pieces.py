"""In a lesson with ``linesFirst`` the button that plays a whole conversation stands after the last line of its recording,
and each line has a sound button of its own before it.

It looks at the buttons below tables and at ``talk`` exercises, whose button plays one recording or line after line. A talk
with ``conversation: false`` has no such button. An ``order`` exercise shows its button only after the learner has put the
lines in order. It says nothing about the English of the lines. When every lesson has the switch, delete ``SWITCH`` and
check them all.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from functools import cache
from typing import Any

from scripts.a1_course.page import CYRILLIC, Component, Fault, Page
from scripts.a1_course.sound import _letters

SWITCH = "[data-lines-first]"
WHOLE = "WholeConversation"
Sentences = tuple[tuple[str, bool], ...]  # the words of each sentence, and whether it asks


def _split(text: str) -> list[str]:
    return [part for part in re.split(r"(?<=[.!?…])\s+", text) if CYRILLIC.search(part)]


def _key(text: str) -> Sentences:
    """The same line has the same words in the same sentences, and the same ones ask."""
    return tuple((_letters(sentence), "?" in sentence) for sentence in _split(text))


def _shown(props: dict[str, Any]) -> list[str]:
    """The lines that an exercise shows and plays: those of a talk, and the tiles for matching, ordering and sorting."""
    lines = [line.get("text") or "" for line in props.get("exchanges") or [] if line.get("audioUrl")]
    sounds = props.get("sounds")
    if not isinstance(sounds, dict):
        return lines
    tiles = [pair["left"] for pair in props.get("pairs") or []] + (props.get("items") or [])
    tiles += [word["text"] for group in (props.get("groups") or {}).values() for word in group]
    return lines + [tile for tile in tiles if isinstance(tile, str) and sounds.get(tile)]


def _buttons(page: Page, places: dict[int, int]) -> dict[Sentences, float]:
    """The first place of each line with a sound button. The lines of a talk stand below its own button."""
    found = [(float(places[id(button)]), button.get_text()) for button in page.soup.select("main button[data-say]")]
    found += [(places[id(part.html)] + 0.5, line) for part in page.components for line in _shown(part.props)]
    return {_key(text): at for at, text in sorted(found, reverse=True)}


def _rows_before(whole: Component, places: dict[int, int], start: int) -> list[str]:
    """The lines in the tables of this part of the lesson between the last whole conversation and this one."""
    section = whole.html.find_parent("section") or whole.html.find_parent("main")
    end = places[id(whole.html)]
    rows = [row.find_all("td") for row in section.select("table tr") if start < places[id(row)] < end] if section else []
    return [" ".join(cells[1].get_text().split()) for cells in rows if len(cells) > 1 and CYRILLIC.search(cells[1].get_text())]


def _talk(part: Component) -> list[str]:
    """The lines that the button of a ``talk`` plays: all of its one recording, else each line with a recording."""
    lines = part.props.get("exchanges") or []
    return [str(line.get("text") or "") for line in lines if part.props.get("conversation") or line.get("audioUrl")]


def _lines(whole: Component, before: list[str]) -> list[tuple[str, bool]]:
    """Each line of a whole conversation, and whether it stands before the button: in a table, or for a talk among the lines
    of the exercise. The recording is read once from left to right. A line is one or more whole sentences of it and is used
    once, so “Де сік?” does not stand for a later “Сік.”. What no choice of lines covers is a missing line."""
    recording = whole.props if whole.name == WHOLE else whole.props.get("conversation") or {}
    lines = before if whole.name == WHOLE else _talk(whole)
    said = [part for text in ([str(recording["text"])] if recording.get("text") else _talk(whole)) for part in _split(text)]
    spoken = _key("\n".join(said))
    texts = {_key(line): line for line in lines}
    keys = list(texts)
    count = Counter(map(_key, lines))

    @cache
    def read(at: int, left: tuple[int, ...]) -> tuple[int, tuple[tuple[str, bool], ...]]:
        """How many sentences from here on have a line, and the lines."""
        if at == len(spoken):
            return 0, ()
        covered, rest = read(at + 1, left)
        best = covered, ((said[at], False), *rest)
        for n, key in enumerate(keys):
            if key and left[n] and spoken[at : at + len(key)] == key:
                covered, rest = read(at + len(key), (*left[:n], left[n] - 1, *left[n + 1 :]))
                best = max(best, (covered + len(key), ((texts[key], True), *rest)), key=lambda found: found[0])
        return best

    return list(read(0, tuple(count[key] for key in keys))[1])


def _faults(page: Page) -> Iterator[tuple[str, str]]:
    places = {id(tag): at for at, tag in enumerate(page.soup.find_all(True))}
    buttons = _buttons(page, places)
    start = 0
    for whole in page.components:
        at = places[id(whole.html)]
        if whole.name == WHOLE:
            before, where = _rows_before(whole, places, start), "in a table before the button of its whole conversation"
            start = at
        elif whole.name == "DialogueBox" and whole.props.get("conversation") is not False and (
            whole.props.get("conversation") or len(_talk(whole)) > 1
        ):
            before, where = [], "among the lines of the exercise that plays it"
        else:
            continue
        for line, stands in _lines(whole, before):
            if not stands:
                yield whole.place, f"“{line}” is not {where}"
            # A line has one button for all of it, or one for each of its sentences.
            elif any(buttons.get(_key(line), at) >= at and buttons.get(_key(part), at) >= at for part in _split(line)):
                yield whole.place, f"“{line}” has no sound button of its own before the whole conversation"


def piece_faults(page: Page) -> list[Fault]:
    if not page.soup.select_one(SWITCH):
        return []
    return [Fault(page.lesson, place, reason) for place, reason in dict.fromkeys(_faults(page))]
