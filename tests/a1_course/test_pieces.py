"""The order of a conversation in an A1 lesson with ``linesFirst``: each test plants one break of the order."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.a1_course.pieces import piece_faults
from tests.a1_course.test_check import island
from tests.a1_course.test_lesson import NEW, built, button, play, row

ASKS, SAYS = "Де сік?", "Сік там."
FACTS = {word: {"lemmas": [word]} for word in ("де", "сік", "там")}
TABLE = [{"lesson": 1, "word": word, "also": "", "lemma": word} for word in FACTS]
LINES = f"<table>{row('Nina', 'a', ASKS, '<td>Where’s the juice?</td>')}{row('Olena', 'b', SAYS, '<td>Over there.</td>')}</table>"


def whole(text: str = f"{ASKS} {SAYS}") -> str:
    return f'<div class="row">{island("WholeConversation", play("whole", text), "<button data-whole>Play the conversation</button>")}</div>'


def faults(tmp_path: Path, body: str, *, table: list[dict] = TABLE, switch: str = "data-lines-first", dist: str = "") -> list[str]:
    page = built(tmp_path, f"<div {switch}><section><h2>In the shop</h2>{body}</section></div>")
    return [fault.reason for fault in piece_faults(page, tmp_path / (dist or "none"), FACTS, table)]


def test_a_conversation_after_its_lines_passes(tmp_path: Path) -> None:
    """Defect class: the check stops a lesson in the right order, also one with a stage direction, with its meanings in the
    text, or with one recording for two tables."""
    in_text = f"<p>Nina looks round. {button('a', ASKS)} “Where’s the juice?” Olena points. {button('b', SAYS)} means “Over there.”</p>"
    bare = f"<table>{row('Nina', 'a', ASKS, '<td></td>')}{row('Olena', 'b', SAYS, '<td>(She points.)</td>')}</table>"
    two = LINES.replace("</tr><tr>", "</tr></table><p>She points.</p><table><tr>")
    talk = island("DialogueBox", {"conversation": play("whole", f"{ASKS} {SAYS}"), "exchanges": [{"text": ASKS}, {"text": SAYS}]})
    for body in (LINES + whole(), in_text + bare + whole(), two + whole(), LINES + whole() + talk):
        assert faults(tmp_path, body) == []


def test_a_button_above_the_lines_is_caught(tmp_path: Path) -> None:
    """Defect class: the whole conversation can be played before its lines, or before those in the last of its tables. A
    lesson without the switch keeps its order until it is reworked."""
    late = "is not in a table before the button of its whole conversation"
    assert faults(tmp_path, whole() + LINES) == [f"“{ASKS}” {late}", f"“{SAYS}” {late}"]
    between = LINES.replace("</tr><tr>", f"</tr></table>{whole()}<table><tr>")
    assert faults(tmp_path, between) == [f"“{SAYS}” {late}"]
    assert faults(tmp_path, whole() + LINES, switch="") == []


def test_a_line_without_its_own_button_is_caught(tmp_path: Path) -> None:
    """Defect class: a line stands only in print, or has its button only after the whole conversation."""
    printed = LINES.replace(button("b", SAYS), f"<b>{SAYS}</b>")
    assert faults(tmp_path, printed + whole() + f"<p>{button('b', SAYS)}</p>") == [
        f"“{SAYS}” has no sound button of its own before the whole conversation"
    ]


@pytest.mark.parametrize("cell", ["<td></td>", "<td>(She points to the shelf.)</td>"])
def test_a_line_without_a_meaning_is_caught(cell: str, tmp_path: Path) -> None:
    """Defect class: a line has no English before the button: none, only what somebody does, or only later."""
    bare = LINES.replace("<td>Over there.</td>", cell)
    after = f"<p>{button('b', SAYS)} “Over there.”</p>"
    assert faults(tmp_path, bare + whole() + after) == [f"“{SAYS}” has no English meaning before the whole conversation"]


@pytest.mark.parametrize(
    ("after", "means"),
    [
        ("“Over there.”", True),
        ("is “over there”.", True),
        ("means over there.", True),
        ("is a usual answer. The words mean “juice is there”.", True),
        ("She points to the sign “Juice”.", False),
        ("is her answer. The sign says “Juice”.", False),
        ("(“Juice” is on the sign.)", False),
    ],
)
def test_only_words_about_the_line_give_its_meaning(after: str, means: bool, tmp_path: Path) -> None:
    """Defect class: a quotation or a sentence about something else hides that a line has no meaning."""
    bare = LINES.replace("<td>Over there.</td>", "<td></td>")
    assert faults(tmp_path, f"<p>Olena answers. {button('b', SAYS)} {after}</p>{bare}{whole()}") == (
        [] if means else [f"“{SAYS}” has no English meaning before the whole conversation"]
    )


def test_a_talk_that_plays_line_after_line_is_a_whole_conversation(tmp_path: Path) -> None:
    """Defect class: a speaking exercise without one recording of the whole plays all its lines before the learner met
    them. A single recorded line is no conversation, and the button does not play a silent line."""

    def talk(*recorded: str, **more: object) -> str:
        lines = [{"text": text, "audioUrl": play("x", "")["url"] if text in recorded else ""} for text in (ASKS, SAYS, "Дя́кую!")]
        return island("DialogueBox", {"exchanges": lines, **more})

    for more in ({}, {"conversation": False}):
        assert len(faults(tmp_path, talk(ASKS, SAYS, **more))) == 4
        assert faults(tmp_path, LINES + talk(ASKS, SAYS, **more)) == []
        assert faults(tmp_path, talk(ASKS, **more)) == []


def test_a_talk_does_not_explain_its_own_lines(tmp_path: Path) -> None:
    """Defect class: a speaking exercise, whose button stands above its lines, is the first place with a line."""
    lines = [{"text": SAYS, "translationEn": "Over there.", "audioUrl": play("b", "")["url"]}]
    talk = island("DialogueBox", {"conversation": play("whole", SAYS), "exchanges": lines})
    assert len(faults(tmp_path, talk)) == 2


def test_an_earlier_lesson_gives_a_meaning_and_a_later_one_does_not(tmp_path: Path) -> None:
    """Defect class: the same words in an earlier lesson are forgotten, or a later lesson counts as an earlier one."""
    bare = LINES.replace("<td>Over there.</td>", "<td></td>")
    for number, missing in ((NEW - 1, 0), (NEW + 1, 1)):
        other = tmp_path / f"dist-{number}/a1/lesson-{number}/index.html"
        other.parent.mkdir(parents=True)
        other.write_text(f"<main><ul><li>{button('b', SAYS)} <span>Over there.</span></li></ul></main>", encoding="utf-8")
        assert len(faults(tmp_path, bare + whole(), dist=f"dist-{number}")) == missing


def test_a_word_explained_later_or_never_is_caught(tmp_path: Path) -> None:
    """Defect class: a conversation has a word that the course explains only after it, in a later lesson or never. The word
    list of the lesson counts as an explanation wherever it stands."""

    def found(after: str = "", **change: object) -> list[str]:
        table = [{**entry, **change} if entry["word"] == "сік" else entry for entry in TABLE]
        return faults(tmp_path, LINES + whole() + after, table=[entry for entry in table if entry["lesson"]])

    says = "the conversation says “сік”, which the course explains"
    card = f"<ul><li>{button('c', 'сік')} <span>juice</span></li></ul>"
    assert found(lesson=NEW + 1) == [f"{says} only in lesson {NEW + 1}"]
    assert found(lesson=0) == [f"{says} never"]
    assert found(card, lesson=0) == [f"{says} only after it"]
    assert found(f"<div id='words'>{card}</div>", lesson=0) == []
