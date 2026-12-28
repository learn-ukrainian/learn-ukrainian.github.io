"""The writers' list of texts without a recording (scripts/a1_course/aloud.py)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.a1_course import aloud

LESSON = """
const sounds = { sik: { url: '/sik.mp3', text: 'Це сік?' }, mak: { url: '/mak.mp3', text: 'мак' } };
export const lesson = {
  number: 4, title: 'Кіт', cover: { lead: '{mak}', text: ['**мак**'] }, sounds, credits: { title: '', text: [] },
  parts: [{ id: 'food', title: 'Сир', blocks: [
    { p: 'The question is **Це сік?**, the letter is **к**.' },
    { exercise: { kind: 'quiz', name: 'Дім', instruction: 'Choose.', questions: [{
      question: 'What is it?', options: [{ text: 'Це сік.', correct: true }, { text: 'мак', correct: false }],
      explanation: 'It is мак.',
    }] } },
  ] }],
};
"""


@pytest.fixture
def data(tmp_path: Path) -> Path:
    folder = tmp_path / "lesson-04"
    folder.mkdir()
    (folder / "lesson.ts").write_text(LESSON, encoding="utf-8")
    return tmp_path


@pytest.mark.site_toolchain
def test_the_list_names_what_the_page_leaves_silent(data: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: the list calls a statement recorded because the question is, or names titles, letters or words
    that have a button."""
    assert aloud.main(["4", "--json", "--data", str(data)]) == 0
    silent = {"lesson": 4, "section": "food", "exercise": 1, "place": "choice", "text": "Це сік."}
    assert json.loads(capsys.readouterr().out) == [silent]
    assert aloud.main(["--data", str(data)]) == 0
    line = capsys.readouterr().out.splitlines()[0]
    assert all(str(value) in line for value in silent.values())


@pytest.mark.site_toolchain
def test_the_list_cuts_a_question_where_the_page_does(data: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: the list reads a question without its bold print or its gap. It then calls a phrase recorded that has no
    button on the page, or asks for a recording of half a sentence."""
    lesson = data / "lesson-04/lesson.ts"
    text = """
    const quiz = [{ question: 'Is **Це** сік? How does she finish **Мене́ зва́ти …**?', options: [] }];
    const gaps = [{ sentence: 'Так, ___, **це мак**.', answer: 'а', options: [] }];
    export const lesson = { number: 4, title: '', cover: { lead: '', text: [] }, credits: { title: '', text: [] },
      sounds: { sik: { url: '/1.mp3', text: 'Це сік?' }, name: { url: '/2.mp3', text: 'Мене́ зва́ти …' } },
      parts: [{ id: 'food', title: '', blocks: [
        { exercise: { kind: 'quiz', name: '', questions: quiz } }, { exercise: { kind: 'fill-in', name: '', items: gaps } },
      ] }] };
    """
    lesson.write_text(text, encoding="utf-8")
    assert aloud.main(["--json", "--data", str(data)]) == 0
    listed = [(item["exercise"], item["text"]) for item in json.loads(capsys.readouterr().out)]
    assert listed == [(1, "Це"), (1, "сік?")]


@pytest.mark.site_toolchain
def test_lesson_data_that_cannot_be_read_is_not_an_empty_list(data: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a broken lesson looks like one in which every word has a recording."""
    (data / "lesson-04/lesson.ts").write_text("export const lesson = {", encoding="utf-8")
    assert aloud.main(["--data", str(data)]) == 2
    printed = capsys.readouterr()
    assert printed.out == ""
    assert "lesson.ts" in printed.err


@pytest.mark.parametrize(("folder", "asked"), [("lesson-04", ["4", "5"]), ("drafts", [])])
def test_a_lesson_that_is_not_there_is_not_an_empty_list(
    folder: str, asked: list[str], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a wrong number or folder looks like a lesson in which every word has a recording."""
    (tmp_path / folder).mkdir()
    (tmp_path / folder / "lesson.ts").write_text(LESSON, encoding="utf-8")
    assert aloud.main([*asked, "--data", str(tmp_path)]) == 2
    assert capsys.readouterr().out == ""
