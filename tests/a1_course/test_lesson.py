"""What a learner hears in a whole A1 lesson: each test plants one gap in a small page."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.a1_course import course, lesson, sound
from scripts.a1_course.page import Page, read_page
from tests.a1_course.test_check import island

SITE = Path(__file__).resolve().parents[2] / "site"
NEW = 99  # a lesson without known gaps


def play(name: str, text: str) -> dict[str, str]:
    return {"url": f"/audio/a1/lesson-99/{name}.mp3", "text": text}


def button(name: str, text: str) -> str:
    return f'<button data-say="/audio/a1/lesson-99/{name}.mp3">{text}</button>'


def built(tmp_path: Path, body: str, number: int = NEW) -> Page:
    path = tmp_path / "index.html"
    path.write_text(f"<main><h1>Photos</h1>{body}</main>", encoding="utf-8")
    return read_page(path, number)


def gaps(tmp_path: Path, body: str, **about: dict[str, str]) -> list[str]:
    return [fault.reason for fault in lesson.lesson_faults(built(tmp_path, body), about)]


@pytest.mark.parametrize(
    ("voice", "passes"),
    [
        ("computer-Sulafat", True),
        ("computer-Leda and computer-Puck", True),
        ("computer-Leda and Puck", False),
        ("computer-Leda, computer-Puck", False),
        ("computer-Leda and computer-Leda", False),
    ],
)
def test_lesson_names_two_distinct_computer_voices_in_the_required_form(tmp_path: Path, voice: str, passes: bool) -> None:
    found = gaps(tmp_path, "", conversation={"source": sound.GEMINI, "voice": voice})
    if passes:
        assert found == []
    else:
        assert len(found) == 1 and voice in found[0]


def row(speaker: str, name: str, text: str, english: str = "<td>English</td>") -> str:
    return f"<tr><td>{speaker}</td><td>{button(name, text)}</td>{english}</tr>"


@pytest.mark.parametrize("voice", ["computer-Achird", "computer-Umbriel"])
def test_nazar_and_olha_have_distinct_voices_without_translations(tmp_path: Path, voice: str) -> None:
    """Defect class: the check refuses a candidate or drops an untranslated speaker and misses a shared voice."""
    body = f"<table>{row('Nazar', 'a', 'Хто там?', '')}{row('Olha', 'b', 'Це я!', '')}</table>"
    about = {
        "a": {"source": sound.GEMINI, "voice": voice},
        "b": {"source": sound.GEMINI, "voice": "computer-Gacrux"},
        "whole": {"source": sound.GEMINI, "voice": f"{voice} and computer-Gacrux"},
    }
    assert gaps(tmp_path, body, **about) == []
    about["b"] = about["a"]
    reasons = gaps(tmp_path, body, **about)
    assert any("same voice" in reason for reason in reasons)
    assert any("does not fit Olha" in reason for reason in reasons)


@pytest.mark.parametrize(
    "voice", ["computer-Achernar", "computer-Laomedeia", "computer-Autonoe", "computer-Aoede", "computer-voice_h5mqoljvmpq9"]
)
def test_the_lighter_voices_fit_a_woman_and_no_man(tmp_path: Path, voice: str) -> None:
    """Defect class: a new woman's voice is refused, passes for a man, or opens the door to a voice nobody approved."""
    def talk(voice: str, who: str = "Mariia") -> list[str]:
        body = f"<table>{row('Editor', 'a', 'Хто там?')}{row(who, 'b', 'Це я!')}</table>"
        about = {name: {"source": sound.GEMINI, "voice": own} for name, own in (("a", "computer-Gacrux"), ("b", voice))}
        about["whole"] = {"source": sound.GEMINI, "voice": f"computer-Gacrux and {voice}"}
        return gaps(tmp_path, body, **about)

    assert talk(voice) == []
    assert talk(voice, "Andrii") == [f"the voice {voice} does not fit Andrii"]
    refused = talk("computer-Kore")
    assert len(refused) == 2 and all("computer-Kore” is no voice of the course" in reason for reason in refused)


@pytest.mark.parametrize(
    ("voices", "reason"),
    [
        (("computer-Puck", "computer-Leda", "computer-Puck"), ""),
        (("tohaomg", "anna", "tohaomg"), ""),
        (("computer-Puck", "computer-Leda", "tohaomg"), "Andrii speaks with 2 voices: computer-Puck, tohaomg"),
        (("computer-Puck", "computer-Puck", "computer-Puck"), "Andrii and Nina speak with the same voice: computer-Puck"),
        (("anna", "halia", "anna"), "the voice anna does not fit Andrii"),
        (("computer-Gacrux", "computer-Leda", "computer-Gacrux"), "the voice computer-Gacrux does not fit Andrii"),
        (("tohaomg", "computer-Puck", "tohaomg"), "the voice computer-Puck does not fit Nina"),
    ],
)
@pytest.mark.parametrize("as_table", [True, False])
def test_each_person_of_a_conversation_has_one_fitting_voice(
    voices: tuple[str, ...], reason: str, as_table: bool, tmp_path: Path
) -> None:
    """Defect class: a man speaks with a woman's voice, one person with two voices, or two people with one."""
    lines = [("Andrii", "a", "Хто там?"), ("Nina", "b", "Це я!"), ("Andrii", "c", "Ти де?")]
    if as_table:  # the last row has its English elsewhere
        rows = [row(*line, *([""] if n == 2 else [])) for n, line in enumerate(lines)]
        body = f"<table>{''.join(rows)}</table>"
    else:
        body = island("DialogueBox", {"exchanges": [{"speaker": who, "text": text, "audioUrl": play(name, "")["url"]}
                                                    for who, name, text in lines]})  # fmt: skip
    about = {name: {"uk": text, "voice": voice} for (_, name, text), voice in zip(lines, voices, strict=True)}
    found = gaps(tmp_path, body, **about)
    assert found == [] if not reason else reason in found, found


def test_one_scene_in_several_tables_is_one_conversation(tmp_path: Path) -> None:
    """Defect class: a smaller heading inside a scene lets a person change the voice; or two exercises count as one."""
    first, second = (f"<table>{row('Mariia', name, text)}</table>" for name, text in (("a", "Хто там?"), ("b", "Ти де?")))
    about = {"a": {"uk": "Хто там?", "voice": "computer-Leda"}, "b": {"uk": "Ти де?", "voice": "computer-Zephyr"}}
    scene = f"<h2>To the table</h2><h3>At the exit</h3>{first}<h3>Inside</h3>{second}"
    assert gaps(tmp_path, scene, **about) == ["Mariia speaks with 2 voices: computer-Leda, computer-Zephyr"]
    for heads in (("<h2>Outside</h2>", "<h2>Inside</h2>"), ("<h3>Exercise 1. A</h3>", "<h3>Exercise 2. B</h3>")):
        assert gaps(tmp_path, f"<h2>All</h2>{heads[0]}{first}{heads[1]}{second}", **about) == []


def test_a_person_who_reads_is_the_same_person(tmp_path: Path) -> None:
    """Defect class: “Nina reads” counts as a second person with the voice of Nina, or may have another voice."""
    zephyr, leda = {"voice": "computer-Zephyr"}, {"voice": "computer-Leda"}
    # The second row has its English beside it or elsewhere on the page.
    for one, other, english in (("Nina", "Nina reads", "<td>English</td>"), ("Guest", "Guest reads", ""),
                                ("Guest reads", "Guest", "")):  # fmt: skip
        body = f"<table>{row(one, 'a', 'Хто там?')}{row(other, 'b', 'Ти де?', english)}</table>"
        assert gaps(tmp_path, body, a=zephyr, b=zephyr) == []
        found = gaps(tmp_path, body, a=zephyr, b=leda)
        assert found == [f"{one.split()[0]} speaks with 2 voices: computer-Zephyr, computer-Leda"]


def test_a_known_person_needs_no_english_on_the_page(tmp_path: Path) -> None:
    """Defect class: a scene without any English is no conversation, and nobody looks at its voices."""
    scene = f"<table>{row('Nina', 'a', 'Хто там?', '')}{row('Olena', 'b', 'Це я!', '')}</table>"
    labels = f"<table>{row('Place', 'a', 'Хто там?', '')}{row('Role', 'b', 'Це я!', '')}</table>"
    about = {name: {"voice": "computer-Leda"} for name in "ab"}
    assert gaps(tmp_path, scene, **about) == ["Nina and Olena speak with the same voice: computer-Leda"]
    assert gaps(tmp_path, labels, **about) == []


def test_the_learners_own_line_may_have_any_voice(tmp_path: Path) -> None:
    """Defect class: the learner repeats the line of a person, and the check asks for a voice of their own."""
    body = f"<table>{row('Nina', 'a', 'Хто там?')}{row('You', 'a', 'Хто там?')}{row('Olena', 'b', 'Це я!')}</table>"
    zephyr = {"voice": "computer-Zephyr"}
    assert gaps(tmp_path, body, a=zephyr, b={"voice": "computer-Leda"}) == []
    assert gaps(tmp_path, body, a=zephyr, b=zephyr) == ["Nina and Olena speak with the same voice: computer-Zephyr"]


def test_a_table_of_words_is_no_conversation(tmp_path: Path) -> None:
    """Defect class: a table that compares words is judged as people who speak with one voice."""
    head = "<tr><th>Who</th><th>Ukrainian</th><th>English</th></tr>"
    body = f"<table>{head}{row('He', 'a', 'він')}{row('She', 'b', 'вона́')}</table><table>{row('One', 'a', 'він', '')}</table>"
    assert gaps(tmp_path, body, a={"voice": "anna"}, b={"voice": "anna"}) == []


@pytest.mark.parametrize(
    ("text", "refused"),
    [("Ду́же приє́мно!", set()), ("Ду́же!", {"дуже"}), ("Приє́мно!", {"приємно"}), ("Приє́мно ду́же!", {"дуже", "приємно"})],
)
def test_the_greeting_of_lesson_1_may_come_back_only_as_a_whole(tmp_path: Path, text: str, refused: set[str]) -> None:
    """Defect class: a phrase heard in lesson 1 is refused in lesson 3, or its words pass before their letters are taught."""
    tables = course.tables()
    page = built(tmp_path, f"<p>{text}</p>", 3)
    found = course.course_faults(page, tables.table("lessons.tsv")[2], tables.table("words.tsv"), tables.LETTERS)
    assert {fault.reason.split("”")[0][1:] for fault in found if "letters not taught yet" in fault.reason} == refused


def test_only_the_google_voices_of_the_course_speak(tmp_path: Path) -> None:
    """Defect class: the course refuses Gacrux or Sulafat or accepts an unapproved Google voice."""
    found = gaps(tmp_path, "", a={"source": sound.GEMINI, "voice": "computer-Kore"})
    assert len(found) == 1 and "computer-Kore" in found[0]
    for name in ("Leda", "Puck", "Zephyr", "Gacrux", "Sulafat"):
        assert gaps(tmp_path, "", a={"source": sound.GEMINI, "voice": f"computer-{name}"}) == []


@pytest.mark.site_toolchain
@pytest.mark.parametrize("parts", ["['a', 'b']", "[]", "null", "undefined"])
@pytest.mark.parametrize("reused", [False, True])
def test_a_recording_joined_from_parts_is_refused(parts: str, reused: bool, tmp_path: Path) -> None:
    """Defect class: a sentence glued together from words of several people passes as a recording of the sentence."""
    entry = f"{{ uk: 'Хто там?', parts: {parts} }}"
    code = f"const old = {{ a: {entry} }};\nexport const lesson = {{ parts: ['one', 'two'] }};\n"
    code += f"export const recordings = {{ joined: {'{ ...old.a }' if reused else entry}, good: {{ source: 'x' }} }};"
    (tmp_path / "lesson.ts").write_text(code, encoding="utf-8")
    page = built(tmp_path, button("joined", "Хто там?"))
    found = lesson.lesson_faults(page, sound.sources(page, tmp_path / "lesson.ts", SITE))
    assert [(fault.place, fault.reason.split(";")[0]) for fault in found] == [("joined", "is joined from parts")]


def test_known_gaps_are_printed_until_there_are_more_or_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: an excess gap passes, a repaired lesson fails, or a new lesson is excused."""
    monkeypatch.setattr(lesson, "KNOWN_GAPS", {3: {"voice": 1}})
    about = {"a": {"voice": "anna"}, "b": {"voice": "halia"}, "c": {"voice": "anna"}}
    one = f"<table>{row('Mariia', 'a', 'Хто там?')}{row('Mariia', 'b', 'Ти де?')}</table>"
    two = one.replace("</table>", f"{row('Nina', 'c', 'Це я!')}</table>")
    assert lesson.lesson_faults(built(tmp_path, one, 3), about) == []
    assert "known gap, waits for #14882: lesson 3: Photos: Mariia speaks with 2 voices" in capsys.readouterr().out
    assert len(lesson.lesson_faults(built(tmp_path, two, 3), about)) == 2
    assert lesson.lesson_faults(built(tmp_path, "", 3), {}) == []
    assert capsys.readouterr().out.splitlines() == ["lesson 3 has no gaps any more: take it off KNOWN_GAPS, #14882"]
    assert len(lesson.lesson_faults(built(tmp_path, one, 4), about)) == 1


def test_the_list_of_known_gaps_gets_no_new_lesson() -> None:
    """Defect class: a new lesson with several voices for one person is waved through by a new entry."""
    assert set(lesson.KNOWN_GAPS) <= set(range(3, 7)), "only lessons from before these rules may stand here"


def test_lesson_four_has_no_allowance_for_a_join_or_a_shared_voice(tmp_path: Path) -> None:
    """The edition 1.1 model allowance must not restore the retired sound gaps."""
    body = f"<table>{row('Mariia', 'a', 'Хто там?')}{row('Andrii', 'b', 'Це я!')}</table>"
    page = built(tmp_path, body, 4)
    about = {"a": {"voice": "computer-Leda", "joined": "yes"}, "b": {"voice": "computer-Leda"}}
    faults = lesson.lesson_faults(page, about)
    assert any("joined" in fault.reason for fault in faults)
    assert any("same voice" in fault.reason for fault in faults)
