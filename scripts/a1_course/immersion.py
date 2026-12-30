"""Vocabulary-based immersion guidance and advisory word counts for the A1 course."""

from __future__ import annotations

import csv
import re
import unicodedata
from copy import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts.a1_course.page import BLOCKS, Page, plain

COURSE = Path(__file__).resolve().parents[2] / "plans/a1-course"
FIRST_IMMERSION_LESSON = 10
# Published packets and checks keep the previous policy until those lessons are revised.
LAST_LEGACY_IMMERSION_LESSON = 10


@dataclass(frozen=True)
class ImmersionStep:
    first_lesson: int
    last_lesson: int
    words_met: int
    minimum: int
    maximum: int
    guidance: str

    @property
    def lessons(self) -> str:
        return f"{self.first_lesson}–{self.last_lesson}"

    @property
    def share(self) -> str:
        return f"{self.minimum}%" if self.minimum == self.maximum else f"{self.minimum}–{self.maximum}%"


CLOSING_QUESTIONS = (
    "Is there Ukrainian, also a title, a heading or a direction, whose words the learner was not taught?",
    "Does the page say something in English that this learner can already understand in Ukrainian?",
    "Is there a Ukrainian line, outside conversations, exercises and word lists, that he could lose without losing "
    "a task, a meaning or a teaching point?",
)


def immersion_steps(course: Path = COURSE) -> list[ImmersionStep]:
    path = course / "immersion.tsv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.reader((line for line in stream if line.strip() and not line.startswith("#")), delimiter="\t")
        next(rows, None)
        steps = [
            ImmersionStep(int(first), int(last), int(words), int(low), int(high), guidance)
            for first, last, words, low, high, guidance in rows
        ]
    if not steps:
        raise ValueError("immersion.tsv has no immersion steps")
    return steps


def immersion_step(lesson: int, words_met: int, course: Path = COURSE) -> ImmersionStep:
    steps = immersion_steps(course)
    # A unit review has already met the next unit's vocabulary count.
    return next(
        (step for step in reversed(steps) if lesson >= step.first_lesson and words_met >= step.words_met), steps[0]
    )


WORD = re.compile(r"[^\W\d_]+(?:['’ʼ‐‑-][^\W\d_]+)*")
ADDRESS = re.compile(r"(?:https?://|www\.|mailto:)[^\s]+|\S+@\S+|(?<!\w)/[\w.-]+(?:/|\.)\S*")


def word_counts(page: Page) -> tuple[int, int]:
    """Count the initial rendered words, including exercise prompts and displayed options."""
    lesson = page.soup.select_one("[data-a1-lesson]") or page.soup.find("main")
    if lesson is None:
        return 0, 0
    lesson = copy(lesson)
    # Exercise images use linked small print for credits; audio clips use the clipCredit CSS module class.
    for tag in lesson.select(
        "script, style, template, [hidden], [aria-hidden=true], .sr-only, .visually-hidden, "
        "footer, nav, figcaption, svg desc, svg title, [data-activity=feedback], [data-activity$=-feedback], "
        "[data-activity] small:has(> a), [class*=_clipCredit_]"
    ):
        tag.extract()
    for tag in lesson.find_all([*BLOCKS, "br", "button", "input", "textarea", "option"]):
        tag.insert_before(" ")
        tag.insert_after(" " + str(tag.get("placeholder", "")) + " ")
    scripts = [
        unicodedata.name(word[0], "").partition(" ")[0]
        for word in WORD.findall(plain(ADDRESS.sub(" ", lesson.get_text())))
    ]
    return scripts.count("CYRILLIC"), scripts.count("LATIN")


def immersion_line(page: Page, words: list[dict[str, Any]]) -> str:
    ukrainian, latin = word_counts(page)
    share = 100 * ukrainian / (ukrainian + latin) if ukrainian + latin else 0.0
    message = f"lesson {page.lesson}: {share:.1f}% Ukrainian words ({ukrainian:,} Ukrainian, {latin:,} English)"
    if page.lesson < FIRST_IMMERSION_LESSON:
        return message
    words_met = sum(row["lesson"] < page.lesson for row in words)
    step = immersion_step(page.lesson, words_met)
    message += f"; {words_met:,} words met before; step {step.lessons} ({step.share})"
    if share < step.minimum or share > step.maximum:
        direction = "below" if share < step.minimum else "above"
        message += f" — NOTE: {direction} the range. Closing reader, record why."
    return message
