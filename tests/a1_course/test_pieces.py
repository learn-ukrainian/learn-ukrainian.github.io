"""The order of a conversation in an A1 lesson with ``linesFirst``: each test plants one break of the order."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.a1_course.pieces import piece_faults
from tests.a1_course.test_check import island
from tests.a1_course.test_lesson import built, button, play, row

ASKS, SAYS = "Де сік?", "Сік там."
LATE = "is not in a table before the button of its whole conversation"
SILENT = "has no sound button of its own before the whole conversation"


def table(*lines: str) -> str:
    return f"<table>{''.join(row('Olena', 'a', line) for line in lines)}</table>"


def whole(text: str = f"{ASKS} {SAYS}") -> str:
    return f'<div class="row">{island("WholeConversation", play("whole", text), "<button data-whole>Play the conversation</button>")}</div>'


def talk(*lines: str, recorded: tuple[str, ...] = (), **more: object) -> str:
    exchanges = [{"text": line, "audioUrl": play("x", "")["url"] if line in recorded else ""} for line in lines]
    return island("DialogueBox", {"exchanges": exchanges, **more})


def faults(tmp_path: Path, body: str, *, switch: str = "data-lines-first") -> list[str]:
    page = built(tmp_path, f"<div {switch}><section><h2>In the shop</h2>{body}</section></div>")
    return [fault.reason for fault in piece_faults(page)]


def test_a_conversation_after_its_lines_passes(tmp_path: Path) -> None:
    """Defect class: the check stops a lesson in the right order, also one recording for two tables, two conversations in
    one part, a row with two sentences after a row with the first of them,
    or a row with a button for each of its sentences."""
    said_in_talk = talk(ASKS, SAYS, conversation=play("whole", f"{ASKS} {SAYS}"))
    for body in (
        table(ASKS, SAYS) + whole() + said_in_talk,
        table("Приві́т!", "Як спра́ви? До́бре.", "Приві́т! Як спра́ви?") + whole("Приві́т! Як спра́ви? До́бре. Приві́т! Як спра́ви?"),
        table(ASKS) + "<p>She points.</p>" + table(SAYS) + whole(),
        table(ASKS, SAYS) + whole() + table(SAYS, ASKS) + whole(f"{SAYS} {ASKS}"),
        table(ASKS, f"{ASKS} {SAYS}") + whole(),
        table("").replace(button("a", ""), f"{button('a', ASKS)} {button('b', SAYS)}") + whole(),
    ):
        assert faults(tmp_path, body) == []


def test_a_button_above_the_lines_is_caught(tmp_path: Path) -> None:
    """Defect class: the whole conversation can be played before its lines, or before those in the last of its tables. The
    lines of one conversation do not stand for those of the next. A lesson without the switch keeps its order."""
    assert faults(tmp_path, whole() + table(ASKS, SAYS)) == [f"“{ASKS}” {LATE}", f"“{SAYS}” {LATE}"]
    assert faults(tmp_path, table(ASKS) + whole() + table(SAYS)) == [f"“{SAYS}” {LATE}"]
    assert faults(tmp_path, table(ASKS, SAYS) + whole() + whole(ASKS)) == [f"“{ASKS}” {LATE}"]
    assert faults(tmp_path, whole() + table(ASKS, SAYS), switch="") == []


@pytest.mark.parametrize(
    ("first", "then"), [("Де сік?", "Сік."), ("Де сік?", "Сік?"), ("Де сік?", "Сік там."), ("Сік?", "Сік."), ("Сік там.", "Сік.")]
)
def test_a_line_with_the_same_word_does_not_hide_a_late_line(first: str, then: str, tmp_path: Path) -> None:
    """Defect class: the button stands between two tables, and the line after it repeats a word of the line before it, or
    the whole line. Rows for its single words are not the line."""
    late = [f"“{then}” {LATE}"]
    words = table(*(word for word in then.rstrip(".?").split() if " " in then))
    for text in (f"{first} {then}", f"{then} {first}"):
        assert faults(tmp_path, table(first) + words + whole(text) + table(then)) == late
        assert faults(tmp_path, table(first, then) + whole(f"{text} {then}")) == late
        assert faults(tmp_path, table(first, then, then) + whole(f"{text} {then}")) == []


def test_two_short_sentences_are_not_one_long_one(tmp_path: Path) -> None:
    """Defect class: the words of a line are those of two lines, or another of its sentences asks."""
    for text, line in ((f"{ASKS} Сік. Там.", "Там."), (f"{ASKS} Сік, там?", "Сік, там?")):
        assert f"“{line}” {LATE}" in faults(tmp_path, table(ASKS, SAYS) + whole(text) + table(line))
        said = faults(tmp_path, table(ASKS, SAYS, line) + talk(ASKS, SAYS, conversation=play("whole", text)))
        assert f"“{line}” is not among the lines of the exercise that plays it" in said
    asked = f"<p>{button('b', 'Сік? Там.')}</p>"
    assert faults(tmp_path, table(ASKS) + asked + talk(ASKS, "Сік. Там?", recorded=(ASKS, "Сік. Там?"))) == [f"“Сік. Там?” {SILENT}"]


def test_a_tile_that_shows_and_plays_a_line_is_a_button(tmp_path: Path) -> None:
    """Defect class: the learner has played a line on a tile of an earlier exercise, and the check asks for its button. A
    silent tile, a sound without a tile and a tile in a later exercise do not count."""
    sound, exercise = {SAYS: play("b", "")["url"]}, table(ASKS) + talk(ASKS, SAYS, conversation=play("whole", f"{ASKS} {SAYS}"))
    for name, tiles in (
        ("MatchUpAloud", {"pairs": [{"left": SAYS, "right": "Over there."}]}),
        ("Order", {"items": [SAYS]}),
        ("GroupSort", {"groups": {"Answers": [{"text": SAYS}]}}),
    ):
        assert faults(tmp_path, island(name, {**tiles, "sounds": sound}) + exercise) == []
        for body in (
            island(name, {**tiles, "sounds": {}}) + exercise,
            island(name, {"sounds": sound}) + exercise,
            exercise + island(name, {**tiles, "sounds": sound}),
        ):
            assert faults(tmp_path, body) == [f"“{SAYS}” {SILENT}"]


def test_a_line_without_its_own_button_is_caught(tmp_path: Path) -> None:
    """Defect class: a line stands only in print, or has its button only after the whole conversation. A button in the text
    or in an earlier exercise is one too, also when the line comes back later."""
    printed = table(ASKS, SAYS).replace(button("a", SAYS), f"<b>{SAYS}</b>")
    own = f"<p>{button('b', SAYS)}</p>"
    for before in ("", talk(SAYS)):
        assert faults(tmp_path, before + printed + whole() + own) == [f"“{SAYS}” {SILENT}"]
    in_one_row = table("").replace(button("a", ""), f"{button('a', ASKS)} <b>{SAYS}</b>")
    assert faults(tmp_path, in_one_row + whole() + own) == [f"“{ASKS} {SAYS}” {SILENT}"]
    for before in (own, talk(SAYS, recorded=(SAYS,)), island("FillIn", {}, own)):
        assert faults(tmp_path, before + printed + whole() + own) == []


def test_a_talk_comes_after_its_lines(tmp_path: Path) -> None:
    """Defect class: the button of a speaking exercise plays lines that the learner has not met, as one recording or line
    after line. A single recorded line is no conversation, and the button does not play a silent line. A talk with
    ``conversation: false`` has no button for the whole."""
    silent = [f"“{ASKS}” {SILENT}", f"“{SAYS}” {SILENT}"]
    one = play("whole", f"{ASKS} {SAYS}")
    for more in ({"conversation": one}, {}):
        exercise = talk(ASKS, SAYS, "Дя́кую!", recorded=(ASKS, SAYS), **more)
        assert faults(tmp_path, exercise + table(ASKS, SAYS)) == silent
        assert faults(tmp_path, table(ASKS, SAYS) + exercise) == []
    assert faults(tmp_path, talk(ASKS, SAYS, recorded=(ASKS,))) == []
    assert faults(tmp_path, talk(ASKS, SAYS, recorded=(ASKS, SAYS), conversation=False)) == []


def test_the_recording_of_a_talk_says_only_its_lines(tmp_path: Path) -> None:
    """Defect class: a talk plays a recording that says more than the lines of the exercise."""
    for text in (f"{ASKS} {SAYS} Банк.", f"Банк. {ASKS} {SAYS}", f"{ASKS} Банк. {SAYS}"):
        body = table(ASKS, SAYS, "Банк.") + talk(ASKS, SAYS, conversation=play("whole", text))
        assert faults(tmp_path, body) == ["“Банк.” is not among the lines of the exercise that plays it"]
