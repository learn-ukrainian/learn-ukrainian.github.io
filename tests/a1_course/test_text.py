import json
from pathlib import Path

import pytest

from scripts.a1_course.course import course_faults, tables
from scripts.a1_course.exercises import exercise_faults
from scripts.a1_course.page import read_page
from scripts.a1_course.text import text_faults, unit_faults
from tests.a1_course.test_check import island
from tests.a1_course.test_teaching import page_at


@pytest.mark.parametrize("body", [
    "<p>It sounds like the oo in pool.</p>",
    "<p>Your tongue rises to make this sound.</p>",
    "<p>Notice the difference. Listen again.</p>",
    "<p>Listen. Repeat. The vowel is short. Try again.</p>",
    "<p>Listen. Repeat.</p><h3>Exercise 1. Practice</h3><p>Read. Say it. Repeat.</p><section><p>Compare.</p></section>",
])
def test_sound_descriptions_and_short_or_interrupted_directions_pass_quietly(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], body: str
) -> None:
    assert not text_faults(page_at(tmp_path, 1, body), 1)
    assert not capsys.readouterr().out


def _write_edition(
    root: Path, lesson: int, version: str = "1.0", *, page: str | None = None, raw: str | None = None
) -> Path:
    path = root / f"site/page-versions/a1/lesson-{lesson:02d}/index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if raw is not None:
        path.write_text(raw, encoding="utf-8")
    else:
        record = {
            "schema": "page-versions.v1",
            "page": page or f"a1/lesson-{lesson:02d}",
            "selected": {"version": version, "date": "2026-12-31", "change": "Test.", "sha256": "a" * 64},
            "kept": [],
        }
        path.write_text(json.dumps(record), encoding="utf-8")
    return path


def test_only_the_published_editions_have_a_passage_maximum(tmp_path: Path) -> None:
    """Defect class: a new edition retains the passage maximum or loses the passage minimum."""

    def length_faults(lesson: int, words: int) -> list[str]:
        page = page_at(tmp_path, lesson, f'<p id="main-text">{"я " * words}</p>')
        return [fault.reason for fault in unit_faults(page, 2)]

    assert length_faults(10, 41)
    assert not length_faults(11, 41)
    assert length_faults(11, 14)


def test_the_reader_judges_familiar_ukrainian_directions_in_new_editions(tmp_path: Path) -> None:
    """Defect class: the English-only direction rule blocks a Ukrainian direction in a new edition."""
    body = '<p class="task">Слу́хайте.</p>'
    assert text_faults(page_at(tmp_path, 10, body), 2)
    assert not text_faults(page_at(tmp_path, 16, body), 2)


def test_lesson_1_draft_of_2_0_uses_new_rules_and_1_3_keeps_old_rules(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: lesson 1 at draft of 2.0 is judged by legacy rules, or edition 1.3 escapes them."""
    row = {**tables().table("lessons.tsv")[0], "teaches": "conversation"}
    talk = island(
        "DialogueBox",
        {
            "isUkrainian": True,
            "exchanges": [{"text": "До́брий день!", "translationEn": "Hello!", "audioUrl": "/a.mp3"}],
        },
    )
    html = (
        f'<main><p>Lesson 1</p><h1>Приві́т!</h1><h2>Приві́т!</h2>'
        f'<p id="main-text">{"ма́ма " * 90}</p>'
        f'<div data-exercise="1"><h3>Exercise 1. Розмо́ва</h3><p>Take turns.</p>{talk}</div></main>'
    )
    html_path = tmp_path / "lesson-01.html"
    html_path.write_text(html, encoding="utf-8")

    _write_edition(tmp_path, 1, "draft of 2.0")
    page_new = read_page(html_path, 1, root=tmp_path)
    assert text_faults(page_new, 1) == []
    assert unit_faults(page_new, 1) == []
    assert "advice:" not in capsys.readouterr().out
    assert course_faults(page_new, row, [], []) == []
    assert exercise_faults(page_new, 1, {}) == []

    _write_edition(tmp_path, 1, "1.3")
    page_old = read_page(html_path, 1, root=tmp_path)
    assert any("only in Ukrainian" in f.reason for f in text_faults(page_old, 1))
    assert any("90 Ukrainian words, unit 1 needs 15–40" in f.reason for f in unit_faults(page_old, 1))
    assert "advice:" in capsys.readouterr().out
    assert any("outline says" in f.reason for f in course_faults(page_old, row, [], []))
    assert any("isUkrainian=False" in f.reason for f in exercise_faults(page_old, 1, {}))


@pytest.mark.parametrize("broken", ["missing", "json", "wrong-page"])
def test_unreadable_edition_record_keeps_old_rules_and_reports_fault(tmp_path: Path, broken: str) -> None:
    """Defect class: breaking or removing an edition record lets a lesson 1–10 page bypass legacy rules silently."""
    html_path = tmp_path / "lesson-01.html"
    html_path.write_text(
        f'<main><p>Lesson 1</p><h1>Приві́т!</h1><h2>Приві́т!</h2><p id="main-text">{"ма́ма " * 90}</p></main>',
        encoding="utf-8",
    )
    if broken == "json":
        _write_edition(tmp_path, 1, raw="{not valid json")
    elif broken == "wrong-page":
        _write_edition(tmp_path, 1, "2.0", page="a1/lesson-02")

    page = read_page(html_path, 1, root=tmp_path)
    u_faults = unit_faults(page, 1)
    assert any(f.place == "edition" and "could not read" in f.reason for f in u_faults), u_faults
    assert any("90 Ukrainian words, unit 1 needs 15–40" in f.reason for f in u_faults), u_faults
    assert any("only in Ukrainian" in f.reason for f in text_faults(page, 1))
