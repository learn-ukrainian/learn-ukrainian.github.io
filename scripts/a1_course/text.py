"""What the text of an A1 lesson must not hold: production notes, descriptions of sounds, orders outside an exercise,
and a syllable called a beat."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from scripts.a1_course.immersion import FIRST_IMMERSION_LESSON, uses_legacy_immersion
from scripts.a1_course.page import CYRILLIC, Fault, Line, Page, plain
from scripts.audit.check_lesson_text import scan_text
from scripts.audit.cleaners import calculate_immersion
from scripts.audit.content_surface_gates import scan_surface_text
from scripts.curriculum.pedagogy_config import get_immersion_range

PRODUCTION_NOTE = re.compile(
    r"\b\d+ min(?:ute)?s?\b|marks a recording|not counted|\bthis page\b|\bdraft\b|\bpreview\b|\bTODO\b|\bVERIFY\b"
    r"|\bPR #?\d|#\d{3,}|\bcto-|\ba1l\d",
    re.I,
)
SOUND_DESCRIPTION = re.compile(
    r"sounds? like the (?![А-ЯІЇЄҐ]\b|\s)|sounds? like (?:an? |English|in )|pronounced (?:like|as)|as in (?:the )?English"
    r"|\bas in “|close to the|\b(?:rolled|vibration|loch|hiss|breathy|softer than)\b"
    # A throat is also a word of the lesson about health, so it counts only beside a sound.
    r"|\b(?:sounds?|letters?|vowels?|air|round|voice)\b[^.!?]*\b(?:throat|lips|tongue|teeth)\b"
    r"|\b(?:throat|lips|tongue|teeth)\b[^.!?]*\b(?:sounds?|letters?|vowels?|air|round|voice)\b",
    re.I,
)
ORDER = re.compile(
    r"(?:^|[.!?:—] )(?:(?:Now|Then|First|Next|Please|And|So),? )?"
    r"((?:[Ll]isten|[Ww]atch|[Rr]ead|[Ll]ook|[Tt]ap|[Cc]lick|[Pp]ress|[Pp]lay|[Cc]hoose|[Rr]epeat|[Ss]ay|[Tt]ry|[Nn]otice"
    r"|[Rr]emember|[Cc]ompare|[Ff]ind|[Ww]rite|[Tt]race|[Ll]earn(?! Ukrainian\b)|[Tt]ake|[Oo]pen|[Gg]o|[Pp]oint|[Cc]opy|[Tt]ype|[Ii]magine"
    r"|[Tt]hink|[Cc]over|[Cc]ount|[Mm]atch|[Pp]ick|[Uu]se|[Pp]ut|[Mm]ake|[Dd]o|[Dd]on[’']t|[Ll]et[’']s)\b(?! you\b)[^.!?]*)"
)
# A syllable is a syllable, also for a beginner. The beat of a song or a heart is another matter, so only a beat that is
# counted, compared or placed in a word is meant.
BEAT = re.compile(
    r"\b(?:a|one|two|three|four|five|six|\d+|how many|each|every|first|second|third|last|next|strong(?:er|est)?"
    r"|stressed|weak(?:er)?|long|short|extra)\s+beats?\b(?! of (?:the |a )?(?:heart|music|song|drum))"
    r"|\bbeats? (?:in|of) (?:a|the|each|every|this|that) (?:word|name|greeting|phrase)\b",
    re.I,
)
APOLOGY = "AI apology text"  # as the shared scan calls it
TAUGHT_APOLOGY = re.compile(r"\bsorry,? (?:but )?I\b", re.I)
# The earlier policy for published editions.
ENGLISH_UNTIL_UNIT = 6
DIRECTIONS = {"instruction", "title", "hint", "label"}


def _described(line: Line) -> str:
    return f"“{line.text[:90]}”"


def _line_faults(line: Line, legacy_english: bool, title: str, native: bool = False) -> Iterator[str]:
    prose = line.text
    if native:
        # A learner's time estimate and preview controls are not editorial notes.
        prose = re.sub(r"\bAllow (?:about )?\d+(?:[–-]\d+)? minutes\b", "", prose)
        if line.key == "listen-control" and re.fullmatch(r"Preview [А-Яа-яІіЇїЄєҐґ]", prose):
            prose = ""
        if line.activity:
            prose = re.sub(r"\b((?:Tap|Choose|Select) [^.]+ for a )preview\b", r"\1", prose)
        # Asking about intonation, spatial distance and a gloss in context describe no sound.
        prose = re.sub(r"\bsound like a (?:question|statement|exclamation)\b|\bclose to the (?=camera\b)", "", prose)
        if line.key == "word-gloss":
            prose = re.sub(r", as in (?=“)", ", ", prose)
    if found := PRODUCTION_NOTE.search(prose):
        yield f"a note about the making of the lesson, “{found[0]}”: {_described(line)}"
    if found := SOUND_DESCRIPTION.search(prose):
        yield f"describes how something sounds, “{found[0]}”: {_described(line)}"
    if found := BEAT.search(line.text):
        yield f"calls a syllable a beat, “{found[0]}”: {_described(line)}"
    may_order = line.in_exercise or line.text == title or line.activity
    orders = re.sub(r"^Remember (?:the|those|this|that) [^.!?]+\?", "?", line.text) if native else line.text
    if line.kind in ("text", "heading") and not may_order and (found := ORDER.search(orders)):
        yield f"gives an order outside an exercise: “{found[1][:90]}”"
    is_direction = line.kind == "heading" or (line.kind == "label" and line.key != "spoken-sample") or line.key in DIRECTIONS
    only_ukrainian = CYRILLIC.search(line.text) and not re.search("[A-Za-z]", line.text)
    if legacy_english and is_direction and only_ukrainian:
        yield f"a direction or heading only in Ukrainian: {_described(line)}"


def _surface(text: str) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = scan_surface_text(text, level="a1", include_language_policy=False)["findings"]
    return found


def text_faults(page: Page, unit: int) -> list[Fault]:
    legacy_english = uses_legacy_immersion(page.lesson, root=page.root, edition=page.edition) and unit <= ENGLISH_UNTIL_UNIT
    faults = [
        Fault(page.lesson, line.place, reason)
        for line in page.lines
        for reason in _line_faults(line, legacy_english, page.title, page.native)
    ]
    # “Sorry, I don't understand” is the title of lesson 16; the shared scan takes it for the apology of a model.
    english = [page.title, *page.meanings.values(), *(line.text for line in page.lines if line.key == "translationEn")]
    taught = [phrase for phrase in english if TAUGHT_APOLOGY.search(phrase)]
    for line in page.lines:
        rest = line.text
        for phrase in taught:
            rest = rest.replace(phrase, " ")
        surface = _surface(line.text)
        if APOLOGY not in [f["message"] for f in _surface(rest)]:
            surface = [f for f in surface if f["message"] != APOLOGY]
        faults += [Fault(page.lesson, line.place, f"{f['message']}: “{f['text']}”") for f in surface]
        faults += [Fault(page.lesson, line.place, f.problem) for f in scan_text(line.text, Path("lesson.md")) if f.level == "error"]  # fmt: skip
    return list(dict.fromkeys(faults))


def unit_faults(page: Page, unit: int) -> list[Fault]:
    """Keep the original checks for published editions and a passage minimum for new editions."""
    edition_errors: list[str] = []
    legacy = uses_legacy_immersion(page.lesson, root=page.root, edition=page.edition, errors=edition_errors)
    faults = [Fault(page.lesson, "edition", err) for err in edition_errors]
    if legacy and page.lesson < FIRST_IMMERSION_LESSON:
        prose = " ".join(line.text for line in page.lines if line.kind in ("text", "heading") and not line.in_exercise)
        minimum, maximum = get_immersion_range("a1", page.lesson)
        print(f"lesson {page.lesson}: {calculate_immersion(prose):.1f}% Ukrainian in prose (advice: {minimum}–{maximum}%)")
    low, high = ((15, 40), (40, 70), (70, 100), (100, 150), (150, 200))[(unit - 1) // 3]
    if page.passage is None:
        faults.append(Fault(page.lesson, "main text", "mark one passage with id=main-text"))
    else:
        count = len(re.findall(r"[а-яіїєґ]+(?:['’ʼ-][а-яіїєґ]+)*", plain(" ".join(page.passage))))
        if count < low or (legacy and count > high):
            limits = f"{low}–{high}" if legacy else f"at least {low}"
            faults.append(Fault(page.lesson, "main text", f"{count} Ukrainian words, unit {unit} needs {limits}"))
    if not legacy:
        return faults
    for line in page.lines:
        uk, en = CYRILLIC.search(line.text), re.search("[A-Za-z]", line.text)
        if 4 <= unit <= 6 and line.key == "lesson-heading" and not (uk and en):
            faults.append(Fault(page.lesson, line.place, "the heading needs Ukrainian and English"))
        if unit >= 7 and line.key == "instruction" and en and not uk:
            faults.append(Fault(page.lesson, line.place, "give familiar instructions in Ukrainian"))
    return faults
