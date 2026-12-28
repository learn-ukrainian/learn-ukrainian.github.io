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
    in_text = f"<p>Nina looks round. {button('a', ASKS)} “Where’s the juice?” Olena points. {button('b', SAYS)} (“Over there.”)</p>"
    bare = f"<table>{row('Nina', 'a', ASKS, '<td></td>')}{row('Olena', 'b', SAYS, '<td>(She points.)</td>')}</table>"
    two = LINES.replace("</tr><tr>", "</tr></table><p>She points.</p><table><tr>")
    talk = island("DialogueBox", {"conversation": play("whole", f"{ASKS} {SAYS}"), "exchanges": [{"text": ASKS}, {"text": SAYS}]})
    one_row = f"<table>{row('Nina', 'a', ASKS)}{row('Nina', 'c', f'{ASKS} {SAYS}')}</table>"
    card = island("LetterGrid", {"letters": [{"key_word": text, "note": "English"} for text in (ASKS, SAYS)]})
    again = f"<p>{button('a', ASKS)} “Where’s the juice?” {button('b', SAYS)} “Over there.”</p>"
    with_word = LINES.replace("there.", "there, <b>там</b>.")
    for body in (
        LINES + whole(),
        with_word + whole(),
        in_text + bare + whole(),
        card + bare + whole() + again,
        two + whole(),
        one_row + whole(),
        LINES + whole() + talk,
    ):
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


@pytest.mark.parametrize("cell", ["<td></td>", "<td>(She points to the shelf.)</td>", "<td>at the end</td>", "<td></td><td>polite</td>", "<td>(She greets <b>О́льга</b>.)</td>"])
def test_a_line_without_a_meaning_is_caught(cell: str, tmp_path: Path) -> None:
    """Defect class: a line has no English before the button: none, only what somebody does, where a letter stands or
    a note, or only later."""
    bare = LINES.replace("<td>Over there.</td>", cell)
    card = island("LetterGrid", {"letters": [{"key_word": SAYS, "note": "Over there."}]})
    for after in (f"<p>{button('b', SAYS)} “Over there.”</p>", card):
        assert faults(tmp_path, bare + whole() + after) == [f"“{SAYS}” has no English meaning before the whole conversation"]


@pytest.mark.parametrize(
    ("after", "means"),
    [
        ("“Over there.”", True),
        ("— “over there”.", True),
        ("(“Over there.”)", True),
        ("means “over there”.", False),
        ("is a usual answer. The words mean “juice is there”.", False),
        ("She points to the sign “Juice”.", False),
        ("Olena points at the door. The sign means “exit”.", False),
        ("(“Juice” is on the sign.)", False),
    ],
)
def test_in_a_paragraph_only_a_quotation_after_the_button_is_a_meaning(after: str, means: bool, tmp_path: Path) -> None:
    """Defect class: a sentence of the text, about the line or about something else, hides that a line has no meaning."""
    bare = LINES.replace("<td>Over there.</td>", "<td></td>")
    assert len(faults(tmp_path, f"<p><b>{SAYS}</b> {after}</p>{bare}{whole()}")) == 1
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


@pytest.mark.parametrize(
    ("first", "then"), [("Де сік?", "Сік."), ("Де сік?", "Сік?"), ("Де сік?", "Сік там."), ("Сік?", "Сік."), ("Сік там.", "Сік.")]
)
def test_a_line_with_the_same_word_does_not_hide_a_late_line(first: str, then: str, tmp_path: Path) -> None:
    """Defect class: the button stands between two tables, and the line after it repeats a word of the line before it, or
    the whole line. Rows for its single words are not the line."""
    row = "<table><tr><td>Olena</td><td>{}</td><td>{}</td></tr></table>"
    before, after = (row.format(button("a", text), "Juice.") for text in (first, then))
    late = [f"“{then}” is not in a table before the button of its whole conversation"]
    words = "".join(row.format(button("w", word), "Juice.") for word in then.rstrip(".?").split() if len(then.split()) > 1)
    for text in (f"{first} {then}", f"{then} {first}"):
        assert faults(tmp_path, before + words + whole(text) + after) == late
        assert faults(tmp_path, before + after + whole(f"{text} {then}")) == late
        assert faults(tmp_path, before + after + after + whole(f"{text} {then}")) == []
        bare = row.format(button("a", first), "")
        assert faults(tmp_path, bare + after + whole(text)) == [f"“{first}” has no English meaning before the whole conversation"]


def test_the_recording_of_a_talk_is_checked_beyond_its_lines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a talk plays a recording that says more than the lines of the exercise."""

    def talk(text: str) -> str:
        return island("DialogueBox", {"conversation": play("whole", text), "exchanges": [{"text": ASKS}, {"text": SAYS}]})

    monkeypatch.setitem(FACTS, "банк", {"lemmas": ["банк"]})
    assert faults(tmp_path, LINES + talk(f"{ASKS} {SAYS}")) == []
    assert faults(tmp_path, LINES + talk(f"{ASKS} {SAYS} Банк.")) == [
        "“Банк.” is not among the lines of the exercise that plays it",
        "the conversation says “банк”, which the course explains never",
    ]


def test_a_table_of_examples_gives_only_its_own_meanings(tmp_path: Path) -> None:
    """Defect class: a table compares two examples, and the meaning of the second one hides that the first has none."""
    bare = LINES.replace("<td>Over there.</td>", "<td></td>")
    for own, missing in (("", [f"“{SAYS}” has no English meaning before the whole conversation"]), (" “Over there.”", [])):
        examples = f"<table><tr><td>{button('b', SAYS)}{own}</td><td>{button('d', 'хліб')} bread</td></tr></table>"
        assert faults(tmp_path, examples + bare + whole()) == missing


def test_a_talk_does_not_explain_lines(tmp_path: Path) -> None:
    """Defect class: a speaking exercise is the first place with a line, its own or one of a later conversation."""
    lines = [{"text": SAYS, "translationEn": "Over there.", "audioUrl": play("b", "")["url"]}]
    talk = island("DialogueBox", {"conversation": play("whole", SAYS), "exchanges": lines})
    assert len(faults(tmp_path, talk)) == 2
    one = island("DialogueBox", {"exchanges": lines})
    assert faults(tmp_path, one + talk) == faults(tmp_path, talk)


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
    asked = f"<p>{button('c', 'Сік?')} “Juice?”</p>"
    assert faults(tmp_path, card + LINES + whole() + asked, table=[entry for entry in TABLE if entry["word"] != "сік"]) == []
