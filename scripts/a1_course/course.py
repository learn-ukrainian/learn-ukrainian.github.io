"""Does a lesson stand where the accepted outline puts it, and does it print only letters the learner has met?"""

from __future__ import annotations

import importlib.util
import re
from functools import cache
from pathlib import Path
from types import ModuleType

from scripts.a1_course.page import Fault, Page, plain

COURSE = Path(__file__).resolve().parents[2] / "plans/a1-course"
ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
WORD = re.compile("[А-Яа-яЄєІіЇїҐґ\u0301’']+")


def tables() -> ModuleType:
    """The word table's own reader, so the outline and the letter groups have one source."""
    spec = importlib.util.spec_from_file_location("a1_course_words", COURSE / "check_words.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    vars(module)["table"] = cache(module.table)  # one reading for all lessons
    return module


def _same(text: str) -> str:
    return text.replace("’", "'").strip()


def _cards(page: Page) -> list[dict]:
    return [card for part in page.components if part.name == "LetterGrid" for card in part.props["letters"]]


def _by_ear(words: list[dict]) -> re.Pattern[str]:
    """What the learner has heard before all its letters are taught. The English column has the forms the lesson uses:
    “to thank; Дякую! = Thank you!”."""
    heard = {_same(plain(text)) for word in words if word["first_met"] == "ear"
             for text in (word["word"], word["also"], *WORD.findall(word["english"])) if text}  # fmt: skip
    longest_first = sorted(map(re.escape, heard), key=len, reverse=True)
    return re.compile(rf"(?<!\w)(?:{'|'.join(longest_first)})(?!\w)" if heard else "(?!)")


def course_faults(page: Page, row: dict, words: list[dict], letter_groups: list[str]) -> list[Fault]:
    """``row`` is the lesson in lessons.tsv, ``words`` the rows of words.tsv."""
    faults = []
    if _same(page.title) != _same(row["title"]):
        faults.append(Fault(page.lesson, "title", f"is “{page.title}”, but the outline says “{row['title']}”"))
    numbers = [
        int(n) for line in page.lines if not line.in_exercise for n in re.findall(r"\bLesson (\d+)\b", line.text)
    ]
    if numbers[:1] != [page.lesson]:
        faults.append(
            Fault(page.lesson, "number", f"the page must say “Lesson {page.lesson}” first, not {numbers[:1]}")
        )

    videos = [card.get("video") for card in _cards(page)]
    for card in _cards(page):
        place = f"letter card {card['upper']}"
        if card["upper"].lower() != card["lower"] or card["lower"] not in ALPHABET:
            faults.append(Fault(page.lesson, place, f"{card['upper']} and {card['lower']} are not one letter"))
        if card["lower"] not in plain(card.get("key_word", "")):
            faults.append(Fault(page.lesson, place, f"its word “{card.get('key_word')}” does not have the letter"))
        if missing := [name for name in ("sound", "note", "video", "handwriting") if not card.get(name)]:
            faults.append(Fault(page.lesson, place, f"has no {', '.join(missing)}"))
        if card.get("video") and videos.count(card["video"]) > 1:
            faults.append(Fault(page.lesson, place, "has the video of another letter"))

    if page.lesson <= len(letter_groups):
        met = {*"".join(letter_groups[: page.lesson]), *(card["lower"] for card in _cards(page)), "’", "'"}
        by_ear = _by_ear([word for word in words if word["lesson"] <= page.lesson])
        for line in page.lines:
            for word in WORD.findall(by_ear.sub(" ", _same(plain(line.text)))):
                if new := sorted(set(word) - met):
                    faults.append(
                        Fault(page.lesson, line.place, f"“{word}” has letters not taught yet: {' '.join(new)}")
                    )
    return list(dict.fromkeys(faults))
