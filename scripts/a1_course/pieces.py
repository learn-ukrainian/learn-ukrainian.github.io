"""In a lesson with ``linesFirst`` the button that plays a whole conversation stands after the last line of its recording,
and each line has a sound button of its own before it.

It looks at the buttons below tables and at ``talk`` exercises, whose button plays one recording or line after line. An
``order`` exercise shows its button only after the learner has put the lines in order. It says nothing about the English of
the lines. When every lesson has the switch, delete ``SWITCH`` and check them all.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

from scripts.a1_course.page import CYRILLIC, Component, Fault, Page
from scripts.a1_course.sound import _letters, _said

SWITCH = "[data-lines-first]"
WHOLE = "WholeConversation"
Key = tuple[str, bool]


def _key(text: str) -> Key:
    """The same words. A question and a statement are two lines."""
    return _said(text), "?" in text


def _buttons(page: Page, places: dict[int, int]) -> dict[Key, float]:
    """The first sound button of each line, in the text or in an exercise. A talk has those of its lines below its own."""
    found = [(float(places[id(button)]), button.get_text()) for button in page.soup.select("main button[data-say]")]
    for part in page.components:
        lines = part.props.get("exchanges") or [] if part.name == "DialogueBox" else []
        found += [(places[id(part.html)] + 0.5, str(line.get("text") or "")) for line in lines if line.get("audioUrl")]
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


def _sentences(text: str) -> list[str]:
    return [sentence for sentence in re.split(r"(?<=[.!?…])\s+", text) if _said(sentence)]


def _tokens(sentences: list[str]) -> list[Key]:
    return [(word, "?" in sentence) for sentence in sentences for word in _letters(sentence).split()]


def _lines(whole: Component, before: list[str]) -> Iterator[tuple[str, bool]]:
    """Each line of a whole conversation, and whether it stands before the button: in a table, or for a talk among the lines
    of the exercise. The recording is read once from left to right. A line is one or more whole sentences of it and is used
    up when it matches, so “Де сік?” does not stand for a later “Сік.”. What is left over is a missing line."""
    recording = whole.props if whole.name == WHOLE else whole.props.get("conversation") or {}
    lines = before if whole.name == WHOLE else _talk(whole)
    said = [str(recording["text"])] if recording.get("text") else _talk(whole)
    left = [sentence for text in said for sentence in _sentences(text)]
    rows = [(line, _tokens(_sentences(line))) for line in lines]
    rows.sort(key=lambda row: -len(row[1]))
    while left:
        for row in rows:
            size = next((n for n in range(1, len(left) + 1) if _tokens(left[:n]) == row[1]), 0)
            if size:
                rows.remove(row)
                yield row[0], True
                break
        else:
            size = 1
            yield left[0], False
        left = left[size:]


def _faults(page: Page) -> Iterator[tuple[str, str]]:
    places = {id(tag): at for at, tag in enumerate(page.soup.find_all(True))}
    buttons = _buttons(page, places)
    start = 0
    for whole in page.components:
        at = places[id(whole.html)]
        if whole.name == WHOLE:
            before, where = _rows_before(whole, places, start), "in a table before the button of its whole conversation"
            start = at
        elif whole.name == "DialogueBox" and (whole.props.get("conversation") or len(_talk(whole)) > 1):
            before, where = [], "among the lines of the exercise that plays it"
        else:
            continue
        for line, stands in _lines(whole, before):
            if not stands:
                yield whole.place, f"“{line}” is not {where}"
            # A line has one button for all of it, or one for each of its sentences.
            elif any(buttons.get(_key(line), at) >= at and buttons.get(_key(part), at) >= at for part in _sentences(line)):
                yield whole.place, f"“{line}” has no sound button of its own before the whole conversation"


def piece_faults(page: Page) -> list[Fault]:
    if not page.soup.select_one(SWITCH):
        return []
    return [Fault(page.lesson, place, reason) for place, reason in dict.fromkeys(_faults(page))]
