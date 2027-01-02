"""The A1 instruction schedule and page checker must catch premature standalone instructions, off-table wording,
schedule limit violations (AC-02), and disagreements with lesson-words.tsv (AC-04)."""

from __future__ import annotations

import copy
from dataclasses import replace
from pathlib import Path

import pytest

from scripts.a1_course import course
from scripts.a1_course.instructions import (
    agreement_faults,
    instruction_faults,
    load_instructions,
    normalize_phrase,
    schedule_faults,
)
from scripts.a1_course.page import read_page
from tests.a1_course.test_lesson_words import lesson_word_faults, load_lesson_words


def _page_from_html(tmp_path: Path, lesson: int, body_html: str):
    path = tmp_path / f"lesson-{lesson:02d}.html"
    path.write_text(f"<html><body><main><h1>Lesson {lesson}</h1>{body_html}</main></body></html>", encoding="utf-8")
    return read_page(path, lesson)


def test_instruction_checker_flags_standalone_before_lesson_on_page_and_dict(tmp_path: Path) -> None:
    """Defect class: allowing a Ukrainian instruction to stand alone before its alone_from lesson or appear before taught_in."""
    table = load_instructions()
    # Ви́беріть. is taught in L10, English beside until L15, behind a tap until L20, alone from L21.
    too_early_page = _page_from_html(
        tmp_path,
        20,
        '<section><h3>Exercise 1. Pick one</h3><p class="task">Ви́беріть.</p></section>',
    )
    faults = instruction_faults(20, too_early_page, table)
    assert len(faults) == 1
    assert "stands alone before lesson 21" in faults[0].reason

    # Behind a tap in L18 (between english_until=15 and tap_until=20) passes; in L15 (<= english_until) fails.
    tap_page_ok = _page_from_html(
        tmp_path,
        18,
        '<section><h3>Exercise 1. Pick one</h3><p class="task" data-gloss="Choose.">Ви́беріть.</p></section>',
    )
    assert instruction_faults(18, tap_page_ok, table) == []
    tap_page_early = _page_from_html(
        tmp_path,
        15,
        '<section><h3>Exercise 1. Pick one</h3><p class="task" data-gloss="Choose.">Ви́беріть.</p></section>',
    )
    tap_faults = instruction_faults(15, tap_page_early, table)
    assert len(tap_faults) == 1
    assert "needs English beside it until lesson 15" in tap_faults[0].reason

    # Alone in L21 passes; bilingual before taught_in (Поєдна́йте. in L10, taught in L11) fails.
    ok_page = _page_from_html(
        tmp_path,
        21,
        '<section><h3>Exercise 1. Pick one</h3><p class="task">☑ Ви́беріть.</p></section>',
    )
    assert instruction_faults(21, ok_page, table) == []

    early_dict = {
        "parts": [
            {
                "title": "Practice",
                "blocks": [
                    {"exercise": {"name": "Pairs", "instruction": "Поєдна́йте. Match."}},
                    {"exercise": {"name": "Check", "instruction": "Послу́хайте й повторі́ть."}},
                ],
            }
        ]
    }
    dict_faults = instruction_faults(10, early_dict, table)
    assert len(dict_faults) == 2
    assert any("appears in Ukrainian before lesson 11" in f.reason for f in dict_faults)
    assert any("stands alone before lesson 21" in f.reason for f in dict_faults)


def test_instruction_checker_flags_other_wording_and_ignores_english_with_ukrainian_examples(tmp_path: Path) -> None:
    """Defect class: allowing paraphrased Ukrainian instructions (synonym, wrong aspect, wrong і/й) or flagging English prose."""
    table = load_instructions()
    bad_page = _page_from_html(
        tmp_path,
        40,
        "".join(
            [
                '<section><h3>Exercise 1. A</h3><p class="task">Обері́ть.</p></section>',
                '<section><h3>Exercise 2. B</h3><p class="task">Слу́хайте й повторі́ть.</p></section>',
                '<section><h3>Exercise 3. C</h3><p class="task">Послу́хайте і повторі́ть.</p></section>',
                '<section><h3>Exercise 4. D</h3><p class="task">Обері́ть. Choose.</p></section>',
                '<section><h3>Exercise 5. E</h3><p class="task">Which word for “your” goes before зо́шит in your question?</p></section>',
            ]
        ),
    )
    faults = instruction_faults(40, bad_page, table)
    assert len(faults) == 4
    assert all("not in instructions.tsv" in f.reason for f in faults)
    assert not any("зо́шит" in f.reason for f in faults)


def test_instructions_table_meets_ac02_limits_and_ac04_agreement() -> None:
    """Defect class: AC-02 table limit violations or contradictions between instructions.tsv and lesson-words.tsv."""
    instructions = load_instructions()
    assert 15 <= len(instructions) <= 25
    data = course.tables()
    lessons = data.table("lessons.tsv")
    words = data.table("words.tsv")
    assert schedule_faults(instructions, lessons) == []

    _, lw_rows = load_lesson_words()
    assert lesson_word_faults(lw_rows, lessons, words) == []
    assert agreement_faults(instructions, lw_rows) == []

    # Frequent instructions must fade strictly faster than rare ones.
    core_spans = [r.alone_from - r.taught_in for r in instructions if r.count >= 20]
    regular_spans = [r.alone_from - r.taught_in for r in instructions if 8 <= r.count <= 19]
    rare_spans = [r.alone_from - r.taught_in for r in instructions if r.count <= 7]
    assert max(core_spans) < min(regular_spans) < min(rare_spans)


@pytest.mark.parametrize(
    ("code", "mutator"),
    [
        ("ORDER", lambda rows: rows.__setitem__(0, replace(rows[0], count=1))),
        (
            "REVIEW",
            lambda rows: rows.__setitem__(
                0, replace(rows[0], taught_in=17, english_until=22, tap_until=27, alone_from=28)
            ),
        ),
        (
            "CAP",
            lambda rows: rows.__setitem__(
                0, replace(rows[0], taught_in=10, english_until=15, tap_until=20, alone_from=21)
            ),
        ),
        (
            "CUTOFF",
            lambda rows: rows.__setitem__(
                -1, replace(rows[-1], taught_in=75, english_until=87, tap_until=99, alone_from=100)
            ),
        ),
        ("STAGES", lambda rows: rows.__setitem__(0, replace(rows[0], alone_from=rows[0].tap_until + 2))),
        ("FADE", lambda rows: rows.__setitem__(0, replace(rows[0], english_until=20, tap_until=30, alone_from=31))),
        (
            "FIXED",
            lambda rows: rows.__setitem__(
                2, replace(rows[2], taught_in=18, english_until=23, tap_until=28, alone_from=29)
            ),
        ),
    ],
)
def test_schedule_validator_catches_ac02_defects(code: str, mutator: object) -> None:
    """Defect class: silent pass when instructions.tsv breaks ordering, review ban, cap, cutoff, stages, fading, or fixed L10."""
    lessons = course.tables().table("lessons.tsv")
    broken = list(load_instructions())
    mutator(broken)
    faults = schedule_faults(broken, lessons)
    assert any(f.startswith(code) for f in faults), faults


def test_agreement_validator_catches_ac04_contradictions() -> None:
    """Defect class: silent pass when lesson-words.tsv places a direction word in another lesson or keeps an unsettled verb form."""
    instructions = load_instructions()
    _, base_lw = load_lesson_words()

    moved = copy.deepcopy(base_lw)
    for row in moved:
        if normalize_phrase(row["word"]) == "поєднайте":
            row["lesson"] = 24
            break
    faults = agreement_faults(instructions, moved)
    assert any(f.startswith("MISMATCH") and "Поєдна́йте" in f for f in faults), faults

    conflicting = copy.deepcopy(base_lw)
    conflicting.append({**base_lw[0], "lesson": 16, "word": "Слу́хайте", "lemma": "слухати", "stressed": "слу́хайте"})
    conflict_faults = agreement_faults(instructions, conflicting)
    assert any(f.startswith("CONFLICT") for f in conflict_faults), conflict_faults
