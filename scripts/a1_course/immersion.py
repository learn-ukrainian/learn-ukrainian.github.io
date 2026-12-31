"""Vocabulary-based immersion guidance and advisory word counts for the A1 course."""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from copy import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts.a1_course.page import BLOCKS, Page, plain

ROOT = Path(__file__).resolve().parents[2]
COURSE = ROOT / "plans/a1-course"
FIRST_IMMERSION_LESSON = 10
# Published editions below 2.0 keep the previous policy until those lessons are revised.
LAST_LEGACY_IMMERSION_LESSON = 10
EDITION_RE = re.compile(r"0\.9|(?:draft of )?([1-9][0-9]*)\.(?:0|[1-9][0-9]*)")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate field")
    return obj


def _read_edition_version(lesson: int, root: Path) -> str:
    page_name = f"a1/lesson-{lesson:02d}"
    rel = Path("site/page-versions") / page_name / "index.json"
    path = root / rel
    if path.is_symlink() or path.resolve(strict=True) != root.resolve() / rel:
        raise ValueError("linked path")
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(data, dict) or data.get("schema") != "page-versions.v1":
        raise ValueError("invalid schema")
    if data.get("page") != page_name:
        raise ValueError(f"names page {data.get('page')!r}")
    version = data["selected"].get("version") if isinstance(data.get("selected"), dict) else None
    if not isinstance(version, str) or not EDITION_RE.fullmatch(version):
        raise ValueError(f"invalid version {version!r}")
    return version


def uses_legacy_immersion(
    lesson: int, *, root: Path | None = None, edition: str | None = None, errors: list[str] | None = None
) -> bool:
    """Return True when legacy rules hold (lessons 1–10 below edition 2.0, or unreadable edition)."""
    if lesson > LAST_LEGACY_IMMERSION_LESSON:
        return False
    try:
        version = edition if edition is not None else _read_edition_version(lesson, ROOT if root is None else root)
        if not (match := EDITION_RE.fullmatch(version)):
            raise ValueError(f"invalid version {version!r}")
        return int(match.group(1) or 0) < 2
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        if errors is not None:
            errors.append(f"could not read edition record for a1/lesson-{lesson:02d}: {exc}")
        return True


EXPECTED_IMMERSION_HEADER = [
    "first_lesson",
    "last_lesson",
    "words_met_before",
    "minimum",
    "review_minimum",
    "guidance",
]
VALID_LESSON_KINDS = frozenset({"lesson", "review"})


@dataclass(frozen=True)
class ImmersionStep:
    first_lesson: int
    last_lesson: int
    words_met: int
    minimum: int
    review_minimum: int
    guidance: str

    @property
    def lessons(self) -> str:
        return f"{self.first_lesson}–{self.last_lesson}"

    def limit(self, kind: str = "lesson") -> int:
        if kind == "review":
            return self.review_minimum
        if kind == "lesson":
            return self.minimum
        raise ValueError(f"Unknown lesson kind {kind!r}; expected one of {sorted(VALID_LESSON_KINDS)}")

    def share(self, kind: str = "lesson") -> str:
        return f"at least {self.limit(kind)}%"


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
        header = next(rows, None)
        if header != EXPECTED_IMMERSION_HEADER:
            raise ValueError(f"immersion.tsv has unexpected header {header!r}; expected {EXPECTED_IMMERSION_HEADER!r}")
        steps = [
            ImmersionStep(int(first), int(last), int(words), int(low), int(review_low), guidance)
            for first, last, words, low, review_low, guidance in rows
        ]
    if not steps:
        raise ValueError("immersion.tsv has no immersion steps")
    for step in steps:
        if not (0 <= step.minimum <= 100 and 0 <= step.review_minimum <= 100):
            raise ValueError(f"immersion.tsv step {step.lessons} has limit outside 0–100")
    return steps


def immersion_step_for(lesson: int, words_met: int, course: Path = COURSE) -> ImmersionStep | None:
    steps = immersion_steps(course)
    if lesson < steps[0].first_lesson:
        return None
    # A unit review has already met the next unit's vocabulary count.
    return next(
        (step for step in reversed(steps) if lesson >= step.first_lesson and words_met >= step.words_met), steps[0]
    )


def immersion_step(lesson: int, words_met: int, course: Path = COURSE) -> ImmersionStep:
    step = immersion_step_for(lesson, words_met, course)
    if step is None:
        raise ValueError(f"immersion.tsv has no step for lesson {lesson}")
    return step


def lesson_kind(lesson: int, course: Path = COURSE) -> str:
    path = course / "lessons.tsv"
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            raw_lesson = row.get("lesson")
            if isinstance(raw_lesson, str) and raw_lesson.isdigit() and int(raw_lesson) == lesson:
                kind = row.get("kind")
                if not isinstance(kind, str) or kind not in VALID_LESSON_KINDS:
                    raise ValueError(f"lessons.tsv lesson {lesson} has invalid kind {kind!r}")
                return kind
    raise ValueError(f"lessons.tsv has no lesson {lesson}")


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


def immersion_line(
    page: Page,
    words: list[dict[str, Any]],
    *,
    kind: str | None = None,
    course: Path = COURSE,
) -> str:
    ukrainian, latin = word_counts(page)
    share = 100 * ukrainian / (ukrainian + latin) if ukrainian + latin else 0.0
    message = f"lesson {page.lesson}: {share:.1f}% Ukrainian words ({ukrainian:,} Ukrainian, {latin:,} English)"
    if page.lesson < FIRST_IMMERSION_LESSON and uses_legacy_immersion(
        page.lesson, root=page.root, edition=page.edition
    ):
        return message
    words_met = sum(row["lesson"] < page.lesson for row in words)
    step = immersion_step_for(page.lesson, words_met, course)
    if step is None:
        return message
    resolved_kind = lesson_kind(page.lesson, course) if kind is None else kind
    minimum = step.limit(resolved_kind)
    step_label = f"{step.lessons}, review" if resolved_kind == "review" else step.lessons
    message += f"; {words_met:,} words met before; step {step_label} ({step.share(resolved_kind)})"
    if share < minimum:
        message += " — NOTE: below the lower limit. Closing reader, record why."
    return message
