"""Playback as shipped by Astro, including choices that only appear after hydration."""

import html
import json
from itertools import permutations
from pathlib import Path
from typing import Any

import pytest

from scripts.lint.sound_contrast import check


def _prop(value: Any) -> list:
    if isinstance(value, list):
        return [1, [_prop(item) for item in value]]
    if isinstance(value, dict):
        return [0, {key: _prop(item) for key, item in value.items()}]
    return [0, value]


def _activity(**props: Any) -> str:
    data = html.escape(json.dumps(_prop(props)[1]))
    return f'<astro-island props="{data}"></astro-island>'


def _page(root: Path, route: str, markup: str) -> None:
    folder = root / route
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(f"<main>{markup}</main>")


@pytest.mark.parametrize("second", ["/first.mp3", "/copy.mp3"])
def test_distinct_lesson_lines_cannot_share_a_url_or_renamed_bytes(tmp_path: Path, second: str) -> None:
    first = '<button data-say="/first.mp3"><span aria-hidden="true">▶</span>r<b>e</b>d</button>'
    (tmp_path / "first.mp3").write_bytes(b"first")
    (tmp_path / "copy.mp3").write_bytes(b"first")
    _page(tmp_path, "lesson", first + _activity(sounds={"Red!": second}))
    assert check(tmp_path) == []
    _page(tmp_path, "lesson", first + _activity(sounds={"blue": second}))
    assert any("red" in fault and "blue" in fault and second in fault for fault in check(tmp_path))


def _shared_recording(root: Path, *words: str) -> list[str]:
    (root / "word.mp3").write_bytes(b"word")
    _page(root, "lesson", "".join(f'<button data-say="/word.mp3">{word}</button>' for word in words))
    return check(root)


@pytest.mark.parametrize("words", [("кафе́", "кафе"), ("кафе", "кафе́")])
def test_a_word_printed_without_its_stress_mark_is_not_a_second_word(tmp_path: Path, words: tuple[str, ...]) -> None:
    assert _shared_recording(tmp_path, *words) == []


@pytest.mark.parametrize("words", [*permutations(("за́мок", "замок", "замо́к")), ("кафе́", "метро"), ("кафе", "метро́")])
def test_an_unmarked_form_cannot_hide_two_words_on_one_recording(tmp_path: Path, words: tuple[str, ...]) -> None:
    assert len(_shared_recording(tmp_path, *words)) == 1


def test_practice_audio_options_collide_only_within_one_question_and_clip(tmp_path: Path) -> None:
    first = {"kind": "audio", "src": "/a.mp3", "audioStart": 1, "audioEnd": 3}
    second = first | {"src": "/b.mp3"}
    (tmp_path / "a.mp3").write_bytes(b"episode")
    (tmp_path / "b.mp3").write_bytes(b"episode")

    def practice(choice: dict) -> list[str]:
        questions = [{"option_media": [first, None, choice]}, {"option_media": [second]}]
        _page(tmp_path, "practice", _activity(questions=questions))
        return check(tmp_path)

    assert practice(second | {"audioStart": 4, "audioEnd": 5}) == []
    assert any("/a.mp3" in fault and "/b.mp3" in fault for fault in practice(second))
    (tmp_path / "b.mp3").write_bytes(b"other episode")
    assert practice(second) == []


def test_picture_quiz_cannot_replay_one_prompt_for_different_hidden_words(tmp_path: Path) -> None:
    for name in ("left", "right"):
        (tmp_path / f"{name}.mp3").write_bytes(name.encode())
    questions = [
        {
            "question": "Which picture?",
            "host": {"kind": "audio", "url": "/left.mp3"},
            "options": [{"text": side, "correct": side == name} for side in ("left", "right")],
            "sounds": [{"text": name, "url": f"/{name}.mp3"}],
        }
        for name in ("left", "right")
    ]
    _page(tmp_path, "practice", _activity(questions=questions))
    assert check(tmp_path)
    questions[1]["host"]["url"] = "/right.mp3"
    _page(tmp_path, "practice", _activity(questions=questions))
    assert check(tmp_path) == []


def test_one_spoken_number_can_describe_different_pictures(tmp_path: Path) -> None:
    (tmp_path / "one.mp3").write_bytes(b"one")
    questions = [
        {
            "question": "Which picture matches the number?",
            "host": {"kind": "audio", "url": "/one.mp3"},
            "options": [{"text": f"one {animal}", "correct": True}, {"text": "two cats", "correct": False}],
            "sounds": [{"text": "one", "url": "/one.mp3"}],
        }
        for animal in ("cat", "whale")
    ]
    _page(tmp_path, "practice", _activity(questions=questions))
    assert check(tmp_path) == []


def test_one_dialogue_can_answer_several_different_questions(tmp_path: Path) -> None:
    (tmp_path / "talk.mp3").write_bytes(b"whole conversation")
    questions = []
    for question, word in (("Who?", "Sam"), ("Where?", "London")):
        (tmp_path / f"{word}.mp3").write_bytes(word.encode())
        questions.append({
            "question": question, "host": {"kind": "audio", "url": "/talk.mp3"},
            "options": [{"text": word, "correct": True}], "sounds": [{"text": word, "url": f"/{word}.mp3"}],
        })
    _page(tmp_path, "practice", _activity(questions=questions))
    assert check(tmp_path) == []


def test_absent_build_and_missing_recording_cannot_pass_as_distinct(tmp_path: Path) -> None:
    assert check(tmp_path)
    _page(tmp_path, "lesson", _activity(exchanges=[{"text": "first", "audioUrl": "/absent.wav"}]))
    assert any("absent.wav" in fault for fault in check(tmp_path))


def test_practice_examples_cannot_share_recordings(tmp_path: Path) -> None:
    (tmp_path / "one.mp3").write_bytes(b"one")
    (tmp_path / "two.mp3").write_bytes(b"one")
    practice = [{"audio": {"src": f"/{name}.mp3"}} for name in ("one", "two")]
    _page(tmp_path, "practice", _activity(examples=["first", "second"], practice=practice))
    assert any("first" in fault and "second" in fault for fault in check(tmp_path))
    (tmp_path / "two.mp3").write_bytes(b"two")
    assert check(tmp_path) == []


FIGURES = [
    ("0", "нуль"),
    ("5", "пʼять"),
    ("9", "де́в'ять"),
    ("11", "одина́дцять"),
    ("21", "два́дцять оди́н"),
    ("«21».", "два́дцять оди́н"),
    ("40", "со́рок"),
    ("40", "сорок"),
    ("41", "со́рок оди́н"),
    ("50", "п’ятдеся́т"),
    ("90", "дев'яно́сто"),
]


@pytest.mark.parametrize(("figure", "word"), FIGURES)
def test_a_figure_and_the_word_it_is_read_as_are_one_word(tmp_path: Path, figure: str, word: str) -> None:
    """Defect class: a slip “21” that rightly plays «два́дцять оди́н» stops the lesson."""
    (tmp_path / "number.mp3").write_bytes(b"number")
    button = f'<button data-say="/number.mp3">{word}</button>'
    _page(tmp_path, "lesson", button + _activity(sounds={figure: "/number.mp3"}))
    assert check(tmp_path) == []


WRONG_FIGURES = [
    ("22", "два́дцять оди́н"),
    ("31", "два́дцять оди́н"),
    ("20", "два́дцять оди́н"),
    ("12", "одина́дцять"),
    ("19", "де́в'ять"),
    ("2", "три"),
    ("100", "два́дцять оди́н"),
    ("−10", "де́сять"),
    ("-10", "де́сять"),
    ("+10", "де́сять"),
    ("5%", "п'ять"),
    ("40", "соро́к"),
    ("№ 5", "п'ять"),
]


@pytest.mark.parametrize(("figure", "word"), WRONG_FIGURES)
def test_a_figure_that_plays_another_number_is_a_fault(tmp_path: Path, figure: str, word: str) -> None:
    """Defect class: a slip plays another number, lacks its sign or has a wrong stress, and the figure hides it."""
    (tmp_path / "number.mp3").write_bytes(b"number")
    button = f'<button data-say="/number.mp3">{word}</button>'
    _page(tmp_path, "lesson", button + _activity(sounds={figure: "/number.mp3"}))
    assert len(check(tmp_path)) == 1


def test_two_figures_with_one_recording_are_a_fault(tmp_path: Path) -> None:
    """Defect class: two slips with different figures play the same recording."""
    (tmp_path / "number.mp3").write_bytes(b"number")
    _page(tmp_path, "lesson", _activity(sounds={"11": "/number.mp3", "12": "/number.mp3"}))
    assert len(check(tmp_path)) == 1


def test_highlighting_preserves_the_space_between_words(tmp_path: Path) -> None:
    (tmp_path / "hello.mp3").write_bytes(b"hello")
    button = '<button data-say="/hello.mp3">{}</button>'
    _page(tmp_path, "lesson", button.format("good day") + button.format("good <b>d</b>ay"))
    assert check(tmp_path) == []


def test_bad_activity_props_report_the_page_and_keep_checking(tmp_path: Path) -> None:
    _page(tmp_path, "bad", '<astro-island props="[]">/bad.mp3</astro-island>')
    _page(tmp_path, "later", '<button data-say="/missing.mp3">word</button>')
    faults = check(tmp_path)
    assert any("bad/index.html" in fault for fault in faults)
    assert any("missing.mp3" in fault for fault in faults)
