"""Check Ukrainian exercise instructions against plans/a1-course/instructions.tsv."""

from __future__ import annotations

import collections
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from scripts.a1_course.page import ACUTE, CYRILLIC, Fault, Line, Page

COURSE = Path(__file__).resolve().parents[2] / "plans/a1-course"
INSTRUCTIONS_PATH = COURSE / "instructions.tsv"
REQUIRED_COLUMNS = (
    "phrase",
    "english",
    "learner_action",
    "exercise_kinds",
    "count",
    "sign",
    "sound",
    "taught_in",
    "english_until",
    "tap_until",
    "alone_from",
    "sources",
)
LATIN = re.compile(r"[A-Za-z]")
WORD = re.compile(r"[а-яіїєґ']+")
TRAILING_PUNCT = ".!?"
SEPARATOR_CHARS = " \t\n\r—–-/:()[]«»\"'"
SETTLED_ALTERNATIVES = (
    ("послухайте", "слухайте"),
    ("прочитайте", "читайте"),
    ("напишіть", "пишіть"),
)


@dataclass(frozen=True)
class Instruction:
    phrase: str
    english: str
    learner_action: str
    exercise_kinds: str
    count: int
    sign: str
    sound: str
    taught_in: int
    english_until: int
    tap_until: int
    alone_from: int
    sources: str


def normalize_phrase(text: str, signs: Iterable[str] = ()) -> str:
    """Normalize an instruction phrase for exact-word comparison (ignoring stress marks and apostrophe glyphs)."""
    cleaned = text.strip()
    sign_set = {s for s in signs if s}
    while cleaned and cleaned[0] in sign_set:
        cleaned = cleaned[1:].strip()
    cleaned = cleaned.replace(ACUTE, "").replace("’", "'").replace("ʼ", "'")
    cleaned = re.sub(r"\s+", " ", cleaned).strip().rstrip(TRAILING_PUNCT).strip()
    return cleaned.lower()


def load_instructions(path: Path = INSTRUCTIONS_PATH) -> list[Instruction]:
    """Read plans/a1-course/instructions.tsv and fail loudly on missing or malformed data."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        raise ValueError(f"{path}: empty table")
    columns = tuple(lines[0].split("\t"))
    if columns != REQUIRED_COLUMNS:
        raise ValueError(f"{path}: expected columns {REQUIRED_COLUMNS}, got {columns}")
    rows: list[Instruction] = []
    for idx, line in enumerate(lines[1:], start=2):
        fields = line.split("\t")
        if len(fields) != len(REQUIRED_COLUMNS):
            raise ValueError(f"{path}:{idx}: expected {len(REQUIRED_COLUMNS)} columns, got {len(fields)}")
        data = dict(zip(REQUIRED_COLUMNS, fields, strict=True))
        rows.append(
            Instruction(
                phrase=data["phrase"],
                english=data["english"],
                learner_action=data["learner_action"],
                exercise_kinds=data["exercise_kinds"],
                count=int(data["count"]),
                sign=data["sign"],
                sound=data["sound"],
                taught_in=int(data["taught_in"]),
                english_until=int(data["english_until"]),
                tap_until=int(data["tap_until"]),
                alone_from=int(data["alone_from"]),
                sources=data["sources"],
            )
        )
    return rows


def _extract_items(page_data: Page | Mapping[str, Any] | Iterable[Any]) -> list[tuple[str, str, bool]]:
    """Return (place, instruction_text, has_tap_gloss) tuples from a Page, raw lesson dict, or iterable."""
    if isinstance(page_data, Page):
        tap_texts: set[str] = set()
        if page_data.soup is not None:
            for tag in page_data.soup.select(".task[data-gloss], .task [data-gloss]"):
                task_tag = tag if "task" in (tag.get("class") or ()) else tag.find_parent(class_="task")
                if task_tag is not None:
                    tap_texts.add(re.sub(r"\s+", " ", task_tag.get_text(" ", strip=True)).strip())
        return [
            (line.place, line.text, line.text.strip() in tap_texts)
            for line in page_data.lines
            if line.key == "instruction"
        ]

    if isinstance(page_data, Mapping):
        items: list[tuple[str, str, bool]] = []
        if "parts" in page_data:
            for part in page_data.get("parts") or ():
                part_title = str(part.get("title") or "lesson")
                for block in part.get("blocks") or ():
                    if isinstance(block, Mapping) and isinstance(block.get("exercise"), Mapping):
                        ex = block["exercise"]
                        text = str(ex.get("instruction") or "").strip()
                        if text:
                            place = str(ex.get("name") or part_title)
                            has_tap = bool(ex.get("gloss") or ex.get("english") or ex.get("tap"))
                            items.append((place, text, has_tap))
        if "exercises" in page_data:
            for idx, ex in enumerate(page_data.get("exercises") or (), start=1):
                if isinstance(ex, Mapping) and (text := str(ex.get("instruction") or "").strip()):
                    place = str(ex.get("name") or f"Exercise {idx}")
                    has_tap = bool(ex.get("gloss") or ex.get("english") or ex.get("tap"))
                    items.append((place, text, has_tap))
        if "instructions" in page_data:
            items.extend(_extract_items(page_data["instructions"]))
        return items

    items = []
    for idx, entry in enumerate(page_data, start=1):
        if isinstance(entry, Line):
            if not entry.key or entry.key == "instruction":
                items.append((entry.place, entry.text, False))
        elif isinstance(entry, Mapping):
            text = str(entry.get("instruction") or entry.get("text") or "").strip()
            if text:
                place = str(entry.get("place") or entry.get("name") or f"Exercise {idx}")
                has_tap = bool(entry.get("gloss") or entry.get("english") or entry.get("tap"))
                items.append((place, text, has_tap))
        elif isinstance(entry, str) and entry.strip():
            items.append((f"Exercise {idx}", entry.strip(), False))
    return items


def _split_ukrainian_lead(text: str, signs: set[str]) -> tuple[str, bool] | None:
    """If an instruction starts with Ukrainian, return (ukrainian_part, has_english_beside); else None."""
    cleaned = text.strip()
    while cleaned and cleaned[0] in signs:
        cleaned = cleaned[1:].strip()
    if not cleaned:
        return None
    cyr = CYRILLIC.search(cleaned)
    if not cyr:
        return None
    lat = LATIN.search(cleaned)
    if lat and lat.start() < cyr.start():
        return None
    if not lat:
        return cleaned, False
    uk_part = cleaned[: lat.start()].rstrip(SEPARATOR_CHARS)
    return (uk_part, True) if uk_part else None


def instruction_faults(
    lesson: int,
    page_data: Page | Mapping[str, Any] | Iterable[Any],
    table: Sequence[Instruction] | None = None,
) -> list[Fault]:
    """Return a Fault for each instruction standing alone before its lesson or using words not in instructions.tsv."""
    rows = list(load_instructions() if table is None else table)
    signs = {row.sign for row in rows if row.sign}
    by_phrase = {normalize_phrase(row.phrase, signs): row for row in rows}
    faults: list[Fault] = []

    for place, text, has_tap in _extract_items(page_data):
        split = _split_ukrainian_lead(text, signs)
        if split is None:
            continue
        uk_part, has_english_beside = split
        key = normalize_phrase(uk_part, signs)
        entry = by_phrase.get(key)
        if entry is None:
            faults.append(Fault(lesson, place, f"instruction wording not in instructions.tsv: “{uk_part}”"))
            continue
        if lesson < entry.taught_in:
            faults.append(
                Fault(lesson, place, f"“{entry.phrase}” appears in Ukrainian before lesson {entry.taught_in}")
            )
            continue
        if not has_english_beside:
            if has_tap:
                if lesson <= entry.english_until:
                    faults.append(
                        Fault(
                            lesson,
                            place,
                            f"“{entry.phrase}” needs English beside it until lesson {entry.english_until}",
                        )
                    )
            elif lesson < entry.alone_from:
                faults.append(Fault(lesson, place, f"“{entry.phrase}” stands alone before lesson {entry.alone_from}"))
    return faults


def schedule_faults(rows: Sequence[Instruction], lessons: Sequence[Mapping[str, Any]]) -> list[str]:
    """Validate AC-02 limits on instructions.tsv rows."""
    errors: list[str] = []
    by_num = {int(row["lesson"]): row for row in lessons}
    per_lesson: collections.Counter[int] = collections.Counter()
    seen_phrases: collections.Counter[str] = collections.Counter()
    seen_signs: collections.Counter[str] = collections.Counter()
    seen_sounds: collections.Counter[str] = collections.Counter()
    prev_count: int | None = None

    for idx, row in enumerate(rows, start=2):
        label = f"row {idx} ({row.phrase})"
        norm = normalize_phrase(row.phrase)
        seen_phrases[norm] += 1
        seen_signs[row.sign] += 1
        seen_sounds[row.sound] += 1
        per_lesson[row.taught_in] += 1

        if prev_count is not None and row.count > prev_count:
            errors.append(f"ORDER {label}: count {row.count} follows lower count {prev_count}")
        prev_count = row.count

        if len(row.sign) != 1:
            errors.append(f"SIGN {label}: sign must be one symbol, got {row.sign!r}")
        if not re.fullmatch(r"[a-z0-9-]+\.mp3", row.sound):
            errors.append(f"SOUND {label}: invalid sound filename {row.sound!r}")
        if not (10 <= row.taught_in <= 99):
            errors.append(f"RANGE {label}: taught_in {row.taught_in} outside 10..99")
        if row.taught_in in by_num and by_num[row.taught_in]["kind"] == "review":
            errors.append(f"REVIEW {label}: review lesson {row.taught_in} cannot teach a new instruction")
        if not (row.taught_in <= row.english_until < row.tap_until and row.alone_from == row.tap_until + 1):
            errors.append(
                f"STAGES {label}: invalid stage bounds ({row.taught_in}, {row.english_until}, {row.tap_until}, {row.alone_from})"
            )
        if row.alone_from > 99:
            errors.append(f"CUTOFF {label}: alone_from {row.alone_from} exceeds lesson 99")

        span = row.alone_from - row.taught_in
        if row.count >= 20 and span > 11:
            errors.append(f"FADE {label}: frequent instruction (count={row.count}) fades too slowly (span={span})")
        if row.count <= 7 and span < 25:
            errors.append(f"FADE {label}: rare instruction (count={row.count}) fades too quickly (span={span})")

    for lesson, count in sorted(per_lesson.items()):
        if count > 2:
            errors.append(f"CAP lesson {lesson}: {count} new instructions exceed limit of 2")
    for phrase, count in sorted(seen_phrases.items()):
        if count > 1:
            errors.append(f"DUPLICATE phrase {phrase!r}: listed {count} times")
    for sign, count in sorted(seen_signs.items()):
        if count > 1:
            errors.append(f"DUPLICATE sign {sign!r}: used {count} times")
    for sound, count in sorted(seen_sounds.items()):
        if count > 1:
            errors.append(f"DUPLICATE sound {sound!r}: used {count} times")

    l10 = {normalize_phrase(row.phrase) for row in rows if row.taught_in == 10}
    if l10 != {"послухайте й повторіть", "виберіть"}:
        errors.append(f"FIXED lesson 10 must teach Послу́хайте й повторі́ть. and Ви́беріть., got {sorted(l10)}")
    return errors


def agreement_faults(
    instructions: Sequence[Instruction],
    lesson_words: Sequence[Mapping[str, Any]],
) -> list[str]:
    """Verify AC-04: direction words in lesson-words.tsv match the earliest lesson their phrase is taught."""
    errors: list[str] = []
    earliest_by_word: dict[str, int] = {}
    for row in instructions:
        for token in WORD.findall(normalize_phrase(row.phrase)):
            if token not in earliest_by_word or row.taught_in < earliest_by_word[token]:
                earliest_by_word[token] = row.taught_in

    direction_lessons: dict[str, int] = {}
    for word_row in lesson_words:
        if word_row["group"] != "direction":
            continue
        word = normalize_phrase(str(word_row["word"]))
        lesson = int(word_row["lesson"])
        direction_lessons[word] = lesson
        if word not in earliest_by_word:
            errors.append(f"MISSING direction {word_row['word']!r} (lesson {lesson}) is not used in instructions.tsv")
        elif earliest_by_word[word] != lesson:
            errors.append(
                f"MISMATCH direction {word_row['word']!r}: lesson-words.tsv says {lesson}, "
                f"instructions.tsv teaches it in lesson {earliest_by_word[word]}"
            )

    for chosen, rejected in SETTLED_ALTERNATIVES:
        if chosen in direction_lessons and rejected in direction_lessons:
            errors.append(f"CONFLICT both {chosen!r} and {rejected!r} appear in lesson-words.tsv")
        if rejected in direction_lessons:
            errors.append(f"UNSETTLED direction {rejected!r} should use settled form {chosen!r}")
        if rejected in earliest_by_word:
            errors.append(f"UNSETTLED instruction uses {rejected!r} instead of settled form {chosen!r}")
    return errors
