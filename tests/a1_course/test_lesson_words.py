"""The A1 lesson-words schedule must stay bounded, deduplicated, off review lessons, and forward-returning."""

from __future__ import annotations

import collections
import copy
import re
from pathlib import Path

import pytest

from scripts.a1_course import course

COURSE = Path(__file__).resolve().parents[2] / "plans/a1-course"
LESSON_WORDS_PATH = COURSE / "lesson-words.tsv"
REQUIRED_COLUMNS = (
    "lesson",
    "word",
    "lemma",
    "stressed",
    "english",
    "group",
    "first_use",
    "returns",
    "in_words_tsv",
    "source",
    "meaning_source",
    "stress_source",
)
VALID_GROUPS = {"direction", "language", "grammar", "explanation"}
ACUTE = "\u0301"
EDGE_PUNCT = "!?.,:;«»\"'()[]"


def load_lesson_words(path: Path = LESSON_WORDS_PATH) -> tuple[tuple[str, ...], list[dict]]:
    head, *lines = path.read_text(encoding="utf-8").splitlines()
    columns = tuple(head.split("\t"))
    rows = []
    for line in lines:
        row = dict(zip(columns, line.split("\t"), strict=True))
        row["lesson"] = int(row["lesson"])
        rows.append(row)
    return columns, rows


def _norm_word(text: str) -> str:
    return text.replace(ACUTE, "").replace("’", "'").strip(EDGE_PUNCT).lower()


def lesson_word_faults(
    rows: list[dict],
    lessons: list[dict],
    words: list[dict] | None = None,
) -> list[str]:
    """Return every schedule fault in lesson-words.tsv rows."""
    errors: list[str] = []
    by_num = {row["lesson"]: row for row in lessons}
    words_by_lemma: dict[str, set[int]] = collections.defaultdict(set)
    if words is not None:
        for w in words:
            words_by_lemma[w["lemma"].replace("’", "'").lower()].add(w["lesson"])
            words_by_lemma[w["word"].replace("’", "'").lower()].add(w["lesson"])

    per_lesson: collections.Counter[int] = collections.Counter()
    seen_words: collections.Counter[str] = collections.Counter()
    seen_lemmas: collections.Counter[str] = collections.Counter()

    for idx, row in enumerate(rows, start=2):
        lesson = row["lesson"]
        label = f"row {idx} ({row['word']}, lesson {lesson})"

        if not (10 <= lesson <= 114):
            errors.append(f"RANGE {label}: lesson must be in 10..114")
        if lesson > 99:
            errors.append(f"CUTOFF {label}: every lesson word must be introduced by lesson 99")
        if lesson in by_num and by_num[lesson]["kind"] == "review":
            errors.append(f"REVIEW {label}: review lessons cannot introduce new lesson words")

        per_lesson[lesson] += 1
        norm_w = _norm_word(row["word"])
        norm_l = row["lemma"].replace("’", "'").strip().lower()
        seen_words[norm_w] += 1
        seen_lemmas[norm_l] += 1

        if row["group"] not in VALID_GROUPS:
            errors.append(f"GROUP {label}: unknown group {row['group']!r}")
        if _norm_word(row["stressed"]) != norm_w:
            errors.append(f"STRESS {label}: stressed form {row['stressed']!r} does not match word {row['word']!r}")
        for col in ("english", "first_use", "source", "meaning_source", "stress_source"):
            if not row[col].strip():
                errors.append(f"EMPTY {label}: missing {col}")

        returns = row["returns"].strip()
        if returns == "every lesson":
            if row["group"] != "direction":
                errors.append(f"RETURNS {label}: only direction rows may use 'every lesson'")
            elif lesson >= 114:
                errors.append(f"RETURNS {label}: 'every lesson' needs at least one later lesson")
        else:
            tokens = returns.split()
            if not tokens or not all(re.fullmatch(r"\d+", tok) for tok in tokens):
                errors.append(f"RETURNS {label}: invalid returns value {returns!r}")
            else:
                later = [int(tok) for tok in tokens]
                if any(n <= lesson or n not in by_num for n in later):
                    errors.append(f"RETURNS {label}: every return lesson must be after {lesson} and in 1..114")
                if later != sorted(set(later)):
                    errors.append(f"RETURNS {label}: returns must be strictly ascending without duplicates")
                if len(later) < 4:
                    errors.append(f"RETURNS {label}: needs at least 4 later lessons, got {len(later)}")

        if words is not None:
            in_w = row["in_words_tsv"].strip()
            known_lessons = words_by_lemma.get(norm_l, set())
            if in_w == "new":
                if known_lessons:
                    errors.append(
                        f"WORDS_TSV {label}: marked 'new' but lemma {norm_l!r} is in words.tsv at {sorted(known_lessons)}"
                    )
            elif not re.fullmatch(r"\d+", in_w) or int(in_w) not in known_lessons:
                errors.append(
                    f"WORDS_TSV {label}: in_words_tsv={in_w!r} disagrees with words.tsv {sorted(known_lessons)}"
                )

    for lesson, count in sorted(per_lesson.items()):
        if count > 3:
            errors.append(f"CAP lesson {lesson}: {count} new lesson words exceed the limit of 3")
    for word, count in sorted(seen_words.items()):
        if count > 1:
            errors.append(f"DUPLICATE word {word!r}: listed {count} times")
    for lemma, count in sorted(seen_lemmas.items()):
        if count > 1:
            errors.append(f"DUPLICATE lemma {lemma!r}: listed {count} times")

    return errors


def test_lesson_words_table_meets_schedule_and_source_contract() -> None:
    """Defect class: malformed columns, out-of-range lessons, review introductions, cap overflow, or stale words.tsv links."""
    columns, rows = load_lesson_words()
    assert columns == REQUIRED_COLUMNS
    assert 70 <= len(rows) <= 90
    data = course.tables()
    lessons = data.table("lessons.tsv")
    words = data.table("words.tsv")
    assert lesson_word_faults(rows, lessons, words) == []
    # Lesson 10 introduces the fixed opening instruction verbs; lesson 16 keeps teacher-spoken classroom commands.
    l10 = {_norm_word(r["word"]) for r in rows if r["lesson"] == 10}
    assert l10 == {"послухайте", "повторіть", "виберіть"}
    l16 = {_norm_word(r["word"]) for r in rows if r["lesson"] == 16}
    assert l16 == {"скажіть", "відповідайте"}


@pytest.mark.parametrize(
    ("code", "mutator"),
    [
        ("RANGE", lambda rows: rows[0].update({"lesson": 9})),
        ("RANGE", lambda rows: rows[0].update({"lesson": 115})),
        ("CUTOFF", lambda rows: rows[-1].update({"lesson": 101})),
        ("REVIEW", lambda rows: rows[0].update({"lesson": 17})),
        ("DUPLICATE", lambda rows: rows.append({**rows[0], "lesson": 97})),
        (
            "CAP",
            lambda rows: rows.append(
                {
                    **rows[0],
                    "lesson": 10,
                    "word": "Зразо́к",
                    "lemma": "зразок",
                    "stressed": "зразо́к",
                    "in_words_tsv": "new",
                }
            ),
        ),
        ("RETURNS", lambda rows: rows[4].update({"returns": "11 14 18 21"})),
        ("RETURNS", lambda rows: rows[4].update({"returns": "14 18 21"})),
    ],
)
def test_lesson_words_validator_catches_each_schedule_defect(code: str, mutator: object) -> None:
    """Defect class: silent pass when a row violates range, review, duplicate, per-lesson cap, or return ordering rules."""
    _, base_rows = load_lesson_words()
    lessons = course.tables().table("lessons.tsv")
    broken = copy.deepcopy(base_rows)
    mutator(broken)
    faults = lesson_word_faults(broken, lessons)
    assert any(fault.startswith(code) for fault in faults), faults
