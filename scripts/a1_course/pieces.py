"""In a lesson with ``linesFirst`` a learner meets each line of a conversation alone, with its sound and its meaning, before
the button that plays the whole, and no word of a conversation waits for a later explanation.

It looks at the buttons below tables and at ``talk`` exercises. An ``order`` exercise shows its button only after the
learner has put the lines in order. When every lesson has the switch, delete ``SWITCH`` and check them all.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bs4.element import Tag

from scripts.a1_course.page import CYRILLIC, Component, Fault, Page, letter_cards, plain, read_page
from scripts.a1_course.sound import _letters, _said
from scripts.a1_course.ukrainian import page_words

SWITCH = "[data-lines-first]"
WHOLE = "WholeConversation"
BLOCKS = ("p", "li", "figcaption", "tr")
ENGLISH = re.compile("[A-Za-z]")
DIRECTION = re.compile(r"\([^()]*\)")  # “(She points down the street.)” says what somebody does, not what the line means
# In a sentence of the text only this gives a meaning: “Bread, please.” in quotation marks, or “means …” and “is …”.
SAYS_MEANING = re.compile(r"“[^”]*[A-Za-z][^”]*”|^\W*(?:means|is)\b")
Key = tuple[str, bool]


@dataclass
class Met:
    """What a page gives the learner, each with its first place in the page: lines with a button, and meanings."""

    sounds: dict[Key, int] = field(default_factory=dict)
    meanings: dict[Key, int] = field(default_factory=dict)


def _key(text: str) -> Key:
    """The same words. A question and a statement are two lines."""
    return _said(text), "?" in text


def _pieces(block: Tag) -> Iterator[tuple[str, str]]:
    """Each Ukrainian piece of a paragraph, card or row with the text that follows it up to the next one."""
    now, after = None, ""
    for node in block.find_all(string=True):
        owner = node.find_parent("button") or node.find_parent(["b", "i"])
        if owner is None or not CYRILLIC.search(owner.get_text()):
            after += node
        elif owner is not now:
            if now:
                yield now.get_text(), after
            now, after = owner, ""
    if now:
        yield now.get_text(), after


def _met(page: Page) -> tuple[Met, dict[int, int]]:
    """What stands on the page outside the exercises, and the place of each tag."""
    places = {id(tag): at for at, tag in enumerate(page.soup.find_all(True))}
    met = Met()
    for button in page.soup.select("main button[data-say]"):
        if not button.find_parent("astro-island"):
            met.sounds.setdefault(_key(button.get_text()), places[id(button)])
    for block in page.soup.select(", ".join(f"main {name}" for name in BLOCKS)):
        if block.find_parent("astro-island"):
            continue
        in_text = block.name == "p" and "lead" not in (block.get("class") or ())
        for ukrainian, after in _pieces(block):
            english = after.strip() if in_text else DIRECTION.sub("", after)
            if (SAYS_MEANING if in_text else ENGLISH).search(english):
                met.meanings.setdefault(_key(ukrainian), places[id(block)])
    for part in page.components:
        for line in part.props.get("exchanges") or [] if part.name == "DialogueBox" else []:
            if ENGLISH.search(DIRECTION.sub("", line.get("translationEn") or "")):
                # The button of a talk stands above its lines, so they come after it.
                met.meanings.setdefault(_key(line.get("text") or ""), places[id(part.html)] + 1)
    for card in letter_cards(page):
        if card.get("note"):
            met.meanings.setdefault(_key(card.get("key_word") or ""), 0)
    return met, places


def _rows_before(whole: Component, places: dict[int, int], start: int) -> list[str]:
    """The lines in the tables of this part of the lesson between the last whole conversation and this one."""
    section = whole.html.find_parent("section") or whole.html.find_parent("main")
    end = places[id(whole.html)]
    rows = [row.find_all("td") for row in section.select("table tr") if start < places[id(row)] < end] if section else []
    return [" ".join(cells[1].get_text().split()) for cells in rows if len(cells) > 1 and CYRILLIC.search(cells[1].get_text())]


def _lines(whole: Component, before: list[str]) -> Iterator[tuple[str, bool]]:
    """Each line of a whole conversation, and whether it stands in a table before the button."""
    said = str((whole.props if whole.name == WHOLE else whole.props["conversation"]).get("text") or "")
    if whole.name != WHOLE:
        yield from ((str(line.get("text") or ""), True) for line in whole.props.get("exchanges") or [])
        return
    spoken = f" {_letters(said)} "
    here = [line for line in before if f" {_letters(line)} " in spoken]
    yield from ((line, True) for line in here)
    rows = [f" {_letters(line)} " for line in here]
    for sentence in re.split(r"(?<=[.!?…])\s+", said):
        if _said(sentence) and not any(f" {_letters(sentence)} " in row for row in rows):
            yield sentence, False


def _wholes(page: Page) -> list[Component]:
    return [part for part in page.components
            if part.name == WHOLE or (part.name == "DialogueBox" and part.props.get("conversation"))]  # fmt: skip


def _line_faults(page: Page, met: Met, places: dict[int, int], earlier: set[Key]) -> Iterator[tuple[str, str]]:
    start = 0
    for whole in _wholes(page):
        at = places[id(whole.html)]
        for line, stands in dict.fromkeys(_lines(whole, _rows_before(whole, places, start))):
            key = _key(line)
            if not stands:
                yield whole.place, f"“{line}” is not in a table before the button of its whole conversation"
                continue
            if met.sounds.get(key, at) >= at:
                yield whole.place, f"“{line}” has no sound button of its own before the whole conversation"
            if met.meanings.get(key, at) >= at and key not in earlier:
                yield whole.place, f"“{line}” has no English meaning before the whole conversation"
        if whole.name == WHOLE:
            start = at


def _words(text: str) -> list[str]:
    return _letters(text).split()


def _word_list(page: Page) -> list[str]:
    return [button.get_text() for button in page.soup.select("#words li button[data-say]")]


def _word_faults(
    page: Page, met: Met, places: dict[int, int], listed: list[str], facts: dict[str, Any], table: list[dict]
) -> Iterator[tuple[str, str]]:
    """The word lists of this lesson and of earlier ones explain a word, and so does a meaning before the conversation."""

    def forms(word: str) -> set[str]:
        return {plain(form) for form in (word, *facts.get(word, {}).get("lemmas", []))}

    taught: dict[str, int] = {}
    for entry in sorted(table, key=lambda entry: -entry["lesson"]):
        taught |= dict.fromkeys(_words(" ".join([entry["word"], entry["also"], entry["lemma"]])), entry["lesson"])
    known = {form for text in [*listed, *_word_list(page)] for word in _words(text) for form in forms(word)}
    alone = {form: at for (text, _), at in met.meanings.items() if " " not in text for form in forms(text)}
    small = {plain(word) for word in page_words(page) if word[0].islower()}
    for whole in _wholes(page):
        at = places[id(whole.html)]
        said = str((whole.props if whole.name == WHOLE else whole.props["conversation"]).get("text") or "")
        for word in dict.fromkeys(_words(said)):
            lesson = min((taught[form] for form in forms(word) if form in taught), default=None)
            fact = facts.get(word, {} if len(word) == 1 else None)  # the receipt has no words of one letter
            name = fact and word not in small and (fact.get("name") == "always" or (lesson is None and "name" in fact))
            # A word that is not in the receipt makes the receipt old, which is a fault of its own.
            if fact is None or name or forms(word) & known or (lesson and lesson <= page.lesson):
                continue
            place = min((alone[form] for form in forms(word) if form in alone), default=None)
            if place is None or place > at:
                when = "only after it" if place else f"only in lesson {lesson}" if lesson else "never"
                yield whole.place, f"the conversation says “{word}”, which the course explains {when}"


def _earlier(page: Page, dist: Path) -> tuple[set[Key], list[str]]:
    """What the public lessons before this one give: every meaning, and the texts of their word lists."""
    meanings: set[Key] = set()
    listed: list[str] = []
    for path in sorted(dist.glob("a1/lesson-*/index.html")):
        number = path.parent.name.removeprefix("lesson-")
        if number.isdecimal() and int(number) < page.lesson:
            before = read_page(path, int(number))
            meanings |= _met(before)[0].meanings.keys()
            listed += _word_list(before)
    return meanings, listed


def piece_faults(page: Page, dist: Path, facts: dict[str, Any], table: list[dict]) -> list[Fault]:
    """``facts`` are the words of the dictionary receipt, ``table`` the rows of words.tsv."""
    if not page.soup.select_one(SWITCH):
        return []
    met, places = _met(page)
    meanings, listed = _earlier(page, dist)
    found = [*_line_faults(page, met, places, meanings), *_word_faults(page, met, places, listed, facts, table)]
    return [Fault(page.lesson, place, reason) for place, reason in dict.fromkeys(found)]
