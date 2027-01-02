"""Does a lesson stand where the accepted outline puts it, and does it print only letters the learner has met?"""

from __future__ import annotations

import importlib.util
import re
from collections.abc import Callable
from functools import cache
from pathlib import Path
from types import ModuleType

from scripts.a1_course.immersion import COURSE as COURSE
from scripts.a1_course.immersion import uses_legacy_immersion
from scripts.a1_course.page import CYRILLIC, Fault, Page, letter_cards, plain
from scripts.a1_course.text import unit_faults

ALPHABET = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
WORD = re.compile("[А-Яа-яЄєІіЇїҐґ\u0301’']+")


def tables() -> ModuleType:
    """The word table's own reader, so the outline and the letter groups have one source."""
    spec = importlib.util.spec_from_file_location("a1_course_words", COURSE / "check_words.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    vars(module)["table"] = cache(module.table)  # one reading for all lessons
    for row in module.table("lessons.tsv"):
        teaching(row)
    return module


def _same(text: str) -> str:
    return text.replace("’", "'").strip()


def _by_ear(words: list[dict]) -> re.Pattern[str]:
    """What the learner has heard before all its letters are taught. The English column has the forms the lesson uses:
    “to thank; Дякую! = Thank you!”."""
    heard = {_same(plain(text)) for word in words if word["first_met"] == "ear"
             for text in (word["word"], word["also"], *WORD.findall(word["english"])) if text}  # fmt: skip
    longest_first = sorted(map(re.escape, heard), key=len, reverse=True)
    return re.compile(rf"(?<!\w)(?:{'|'.join(longest_first)})(?!\w)" if heard else "(?!)")


def course_faults(
    page: Page, row: dict, words: list[dict], letter_groups: list[str], quiet: Callable[[str], bool] = lambda _: False
) -> list[Fault]:
    """``row`` is the lesson in lessons.tsv, ``words`` the rows of words.tsv. ``quiet`` tells which text has a word
    without a recording (``sound.printed_only``): a letter card with such a word has no sound."""
    topics = teaching(row)
    faults = unit_faults(page, row["unit"])
    localized_title = not uses_legacy_immersion(page.lesson, root=page.root, edition=page.edition) and CYRILLIC.search(page.title)
    if not localized_title and _same(page.title) != _same(row["title"]):
        faults.append(Fault(page.lesson, "title", f"is “{page.title}”, but the outline says “{row['title']}”"))
    numbers = [
        int(n) for line in page.lines if not line.in_exercise for n in re.findall(r"\bLesson (\d+)\b", line.text)
    ]
    if numbers[:1] != [page.lesson]:
        faults.append(
            Fault(page.lesson, "number", f"the page must say “Lesson {page.lesson}” first, not {numbers[:1]}")
        )

    if not topics.keys() & {"letters", "handwriting"}:
        return faults

    videos = [card.get("video") for card in letter_cards(page)]
    for card in letter_cards(page):
        place = f"letter card {card['upper']}"
        if card["upper"].lower() != card["lower"] or card["lower"] not in ALPHABET:
            faults.append(Fault(page.lesson, place, f"{card['upper']} and {card['lower']} are not one letter"))
        if card["lower"] not in plain(card.get("key_word", "")):
            faults.append(Fault(page.lesson, place, f"its word “{card.get('key_word')}” does not have the letter"))
        needed = ("note", "video", "handwriting", *(() if quiet(card.get("key_word") or "") else ("sound",)))
        if missing := [name for name in ("sound", "note", "video", "handwriting") if name in needed and not card.get(name)]:
            faults.append(Fault(page.lesson, place, f"has no {', '.join(missing)}"))
        if card.get("video") and videos.count(card["video"]) > 1:
            faults.append(Fault(page.lesson, place, "has the video of another letter"))

    if page.lesson <= len(letter_groups):
        met = {*"".join(letter_groups[: page.lesson]), *(card["lower"] for card in letter_cards(page)), "’", "'"}
        by_ear = _by_ear([word for word in words if word["lesson"] <= page.lesson])
        for line in page.lines:
            for word in WORD.findall(by_ear.sub(" ", _same(plain(line.text)))):
                if new := sorted(set(word) - met):
                    faults.append(
                        Fault(page.lesson, line.place, f"“{word}” has letters not taught yet: {' '.join(new)}")
                    )
    return list(dict.fromkeys(faults))


def teaching(row: dict) -> dict[str, str]:
    """Parse the same column for the built-page check and the teacher's plan packet."""
    kinds = {
        "letters",
        "handwriting",
        "grammar",
        "conversation",
        "closed set",
        "known phrases",
        "review",
        "reading",
        "listening",
        "writing",
        "vocabulary",
    }
    topics: dict[str, str] = {}
    for item in (row.get("teaches") or "").split("; "):
        name, sep, detail = item.partition(": ")
        needs_detail = name in {"grammar", "closed set", "known phrases"}
        if name in topics or name not in kinds or bool(sep) != needs_detail or (sep and not detail.strip()):
            raise ValueError(f"lessons.tsv lesson {row['lesson']}: invalid teaching point {item!r}")
        topics[name] = detail
    if (
        ("review" in topics) != (row["kind"] == "review")
        or ("closed set" in topics) != bool(row["closed_set"])
        or row["kind"] not in {"lesson", "review"}
        or ("review" in topics and topics.keys() & {"grammar", "letters", "handwriting", "closed set"})
    ):
        raise ValueError(f"lessons.tsv lesson {row['lesson']}: teaches disagrees with kind or closed_set")
    return topics


def teacher_questions(
    row: dict, lessons: list[dict], *, root: Path | None = None, edition: str | None = None
) -> str:
    """Give the reader the sequence of grammar points and the questions that apply to this lesson."""
    topics = teaching(row)
    # The learner reads the first words of the alphabet before their lesson in the word table, with a picture or a gloss.
    glossed = " A word shown with its meaning is not a fault here." if "letters" in topics else ""
    language_question = ""
    if uses_legacy_immersion(int(row["lesson"]), root=root, edition=edition):
        language_question = " Does the language of explanations and directions suit the unit?"
    questions = [
        f"## What this lesson teaches — {row['teaches']}",
        "Answer each of these questions in your reading.",
        "Which word on the page is not in the lists of words taught up to this lesson? Names and other forms of a "
        f"listed word are not new.{glossed} In which exercise could a second answer also be right? "
        "Both are always a MUST.",
        "Can a beginner solve each task with the forms taught so far? Which form arrives too early?"
        + language_question,
    ]
    if point := topics.get("grammar"):
        questions.append(
            f"Where does the situation show {point} before its explanation? Is it the only new point? "
            "Where does the learner use it in a sentence of their own?"
        )
    if "conversation" in topics:
        questions.append(
            "Would people in this situation speak this way? Does each speaker keep the right form "
            "of address? What does the learner say in reply?"
        )
    if "closed set" in topics:
        questions.append(f"Does the learner practise each member of {row['closed_set']} by ear and in writing?")
    if topics.keys() & {"letters", "handwriting"}:
        questions.append("Can the learner recognise each new letter in italics and write it after seeing how?")
    if "review" in topics:
        questions.append(
            "Which words and grammar from each lesson in the unit return? Is anything new? "
            "What does the learner do at the end to fulfil the unit goal?"
        )
    questions.append(
        "Grammar already taught\n"
        + "\n".join(
            f"- {r['lesson']}. {point}"
            for r in lessons
            if int(r["lesson"]) < int(row["lesson"])
            and r["unit"] != row["unit"]
            and (point := teaching(r).get("grammar"))
        )
    )
    questions.append(
        "Unit sequence\n"
        + "\n".join(
            # A phrase that one lesson knows must not change the plan, and so the readings, of its neighbours.
            f"- {r['lesson']}. {r['title']} — {'; '.join(x for x in r['teaches'].split('; ') if not x.startswith('known phrases: '))}"
            for r in lessons
            if r["unit"] == row["unit"]
        )
    )
    return "\n\n".join(questions)
