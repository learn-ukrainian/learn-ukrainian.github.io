"""The conversations of an A1 lesson: each test plants one fault that a learner would hear."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy
import pytest

from scripts.a1_course import conversation
from scripts.a1_course.page import Page
from scripts.a1_course.sound import ANNA, COMMONS, GEMINI, RATE
from tests.a1_course.test_check import island
from tests.a1_course.test_lesson import NEW, built, button, gaps, play, row

LEDA, PUCK, ZEPHYR, SULAFAT, GACRUX = (f"computer-{name}" for name in ("Leda", "Puck", "Zephyr", "Sulafat", "Gacrux"))
ASKS, SAYS = "Хто там?", "Це я!"


def said(text: str, voice: str = LEDA, **more: str) -> dict[str, str]:
    return {"uk": text, "voice": voice, **more}


def table(*rows: str) -> str:
    return f"<table>{''.join(rows)}</table>"


def silent(speaker: str, text: str) -> str:
    return f"<tr><td>{speaker}</td><td>{text}</td><td>English</td></tr>"


def rules(tmp_path: Path, body: str, **about: dict[str, str]) -> list[tuple[str, str]]:
    """The rule and the reason of each fault. Only the tests of the pitch have sound files."""
    return [(rule, why) for rule, _, why in conversation.all_faults(built(tmp_path, body), about, tmp_path)]


def box(*lines: tuple[str, str, str]) -> str:
    exchanges = [{"speaker": who, "text": text, "audioUrl": play(name, "")["url"] if name else ""} for who, name, text in lines]
    return island("DialogueBox", {"exchanges": exchanges})


def test_a_whole_conversation_passes(tmp_path: Path) -> None:
    """Defect class: the check stops a lesson in which nothing is wrong."""
    about = {"a": said(ASKS), "b": said(SAYS, GACRUX), "c": said("Мене́ зва́ти …", PUCK)}
    body = table(row("Olena", "a", ASKS), row("Nina", "b", SAYS)) + box(("Olena", "a", ASKS), ("You", "c", "Мене́ зва́ти …"))
    assert rules(tmp_path, body, **about) == []


def test_the_boy_can_speak_with_sulafat_but_cannot_share_ninas_voice(tmp_path: Path) -> None:
    """Defect class: the check rejects the boy's voice or loses his line when the table omits its translation."""
    body = table(row("Boy", "a", ASKS, ""), row("Nina", "b", SAYS))
    about = {"a": said(ASKS, SULAFAT), "b": said(SAYS, GACRUX)}
    assert gaps(tmp_path, body, **about) == []
    assert rules(tmp_path, body, **about) == []

    about["a"] = said(ASKS, GACRUX)
    assert any("same voice" in reason for reason in gaps(tmp_path, body, **about))
    assert [rule for rule, _ in rules(tmp_path, body, **about)] == ["voice"]


def test_a_phrase_cannot_play_as_separate_words(tmp_path: Path) -> None:
    """Two word buttons in prose or a translation cell cannot stand in for one phrase."""
    phrase = f"{button('a', 'Хто')} {button('b', 'там?')}"
    body = f"<p>{phrase}</p><table><tr><td>{phrase}</td><td>Who?</td></tr></table>"
    body += f"<p class='row'>{phrase}</p><p>{button('a', 'Хто')}! {button('b', 'там')}!</p>"
    body += f"<p>{button('a', 'Хто')}, {button('b', 'там')}</p>"
    assert [rule for rule, _ in rules(tmp_path, body)] == ["row", "row"]


def test_the_whole_conversation_uses_one_take_and_repeats_its_file(tmp_path: Path) -> None:
    """A list, a lone phrase, a different take or a different file on a repeat button must fail."""
    about = {"a": said(ASKS, source=GEMINI), "b": said(SAYS, PUCK, source=GEMINI), "c": said(ASKS, source=GEMINI)}
    body = box(("Olena", "a", ASKS), ("You", "b", SAYS))
    page = built(tmp_path, body + button("a", ASKS))
    take = {"way": "conversation", "raw_sha256": "a" * 64}
    a, b = [play(name, "")["url"][1:] for name in "ab"]
    register = {a: take, b: take}

    def check() -> list[str]:
        return [rule for rule, _, _ in conversation.all_faults(page, about, tmp_path, register)]

    assert check() == []
    for way in ("list", "phrase"):
        register[b] = {**take, "way": way}
        assert check() == ["take"]
    register[b] = {**take, "raw_sha256": "b" * 64}
    assert check() == ["take"]
    about["b"]["source"] = "human"
    assert check() == []
    page = built(tmp_path, body + button("c", ASKS))
    assert check() == ["repeat"]


@pytest.mark.parametrize(
    ("in_talk", "beside", "repeats"),
    [
        (GEMINI, ANNA, False),
        (GEMINI, GEMINI, True),
        (GEMINI, "", True),  # nobody knows who speaks
        (ANNA, COMMONS, True),
        (ANNA, GEMINI, True),
    ],
)
def test_a_person_may_say_a_phrase_that_only_a_computer_says_in_the_talk(
    in_talk: str, beside: str, repeats: bool, tmp_path: Path
) -> None:
    """Defect class: a good recording by a person is refused beside a computer conversation, or a phrase has two computer
    recordings or the voices of two people."""
    body = table(row("Staff", "a", ASKS), row("Guest", "b", SAYS)) + button("c", ASKS)
    about = {"a": said(ASKS, "one", source=in_talk), "b": said(SAYS, "two", source=ANNA), "c": said(ASKS, "three", source=beside)}
    assert ("repeat" in [rule for rule, _ in rules(tmp_path, body, **about)]) is repeats


def playback_table(name: str, *rows: str) -> str:
    sound = play(name, f"{ASKS} {SAYS}")
    whole = f'<button data-whole data-say="{sound["url"]}">Play the conversation</button>'
    return f'<div class="row">{island("WholeConversation", sound, whole)}</div>{table(*rows)}'


def take_faults(tmp_path: Path, body: str, takes: str) -> list[str]:
    about = {
        name: said(text, voice, source=GEMINI)
        for name, text, voice in zip("abcd", (ASKS, SAYS, ASKS, SAYS), (LEDA, PUCK, LEDA, PUCK), strict=True)
    }
    register = {
        play(name, "")["url"][1:]: {"way": "conversation", "raw_sha256": take * 64}
        for name, take in zip("abcd", takes, strict=True)
    }
    return [
        why for rule, _, why in conversation.all_faults(built(tmp_path, body), about, tmp_path, register) if rule == "take"
    ]


def test_two_playback_tables_in_one_part_can_use_separate_takes(tmp_path: Path) -> None:
    """A playback button limits the take check to its table, even when both tables are in one part."""
    first = (row("Olena", "a", ASKS), row("Andrii", "b", SAYS))
    second = (row("Olena", "c", ASKS), row("Andrii", "d", SAYS))
    body = "<h2>At the door</h2>" + playback_table("first", *first) + playback_table("second", *second)
    assert take_faults(tmp_path, body, "aabb") == []
    assert take_faults(tmp_path, body, "aaaa") == []

    other_playback = island("DialogueBox", {}, '<button data-whole data-say="/other.mp3"></button>')
    without_playback = "<h2>At the door</h2>" + other_playback + table(*first) + table(*second)
    assert len(take_faults(tmp_path, without_playback, "aabb")) == 1


def test_a_button_below_its_table_limits_the_take_check_too(tmp_path: Path) -> None:
    """With ``linesFirst`` two conversations of one part are taken for one, or two tables of one recording for two."""
    first, second = (table(row("Olena", a, ASKS), row("Andrii", b, SAYS)) for a, b in ("ab", "cd"))

    def below(name: str) -> str:
        return playback_table(name).removesuffix(table())

    apart = f"{first}{below('first')}<p>Later.</p>{second}{below('second')}"
    shared = f"{first}<p>Then.</p>{second}{below('first')}"

    def takes(body: str, letters: str) -> int:
        return len(take_faults(tmp_path, f"<div data-lines-first><h2>At the door</h2>{body}</div>", letters))

    assert [takes(apart, "aabb"), takes(apart, "abbb")] == [0, 1]
    assert [takes(shared, "aaaa"), takes(shared, "aabb")] == [0, 1]


def test_a_playback_table_cannot_mix_takes(tmp_path: Path) -> None:
    """A conversation with a playback button still fails when its rows come from different takes."""
    body = playback_table("first", row("Olena", "a", ASKS), row("Andrii", "b", SAYS))
    assert len(take_faults(tmp_path, body, "abbb")) == 1


def test_a_talk_can_explicitly_opt_out_of_the_take_check(tmp_path: Path) -> None:
    """A speak-your-own-lines exercise may use independent prompts with no whole conversation."""
    exchanges = [
        {"speaker": "Olena", "text": ASKS, "audioUrl": play("a", ASKS)["url"]},
        {"speaker": "You", "text": SAYS},
        {"speaker": "Olena", "text": ASKS, "audioUrl": play("c", ASKS)["url"]},
    ]
    assert len(take_faults(tmp_path, island("DialogueBox", {"exchanges": exchanges}), "aabb")) == 1
    body = island("DialogueBox", {"exchanges": exchanges, "conversation": False})
    assert take_faults(tmp_path, body, "aabb") == []


def role_play(*lines: tuple[str, str, str], **props: bool) -> str:
    exchanges = [{"speaker": who, "text": text, "audioUrl": play(name, "")["url"] if name else ""} for who, name, text in lines]
    return island("DialogueBox", {"exchanges": exchanges, **props})


def test_the_learner_says_their_own_lines_in_a_role_play(tmp_path: Path) -> None:
    """Defect class: a role-play is refused because nobody recorded the line that the learner says."""
    lines = (("Olena", "a", ASKS), ("You", "", SAYS))
    assert rules(tmp_path, role_play(*lines, conversation=False), a=said(ASKS)) == []


def test_every_other_line_needs_its_recording(tmp_path: Path) -> None:
    """Defect class: the allowance for a role-play hides a silent partner, a wrong recording of the learner's line, or a
    silent line of the learner in another conversation under the same heading."""
    silent_line = [("silent", "“Це я!” has no recording")]
    partner = role_play(("You", "a", ASKS), ("Olena", "", SAYS), conversation=False)
    assert rules(tmp_path, partner, a=said(ASKS)) == silent_line
    half = role_play(("Olena", "a", ASKS), ("You", "b", SAYS), conversation=False)
    assert [rule for rule, _ in rules(tmp_path, half, a=said(ASKS), b=said("Це", PUCK))] == ["part"]
    lines = (("Olena", "a", ASKS), ("You", "", SAYS))
    both = f"<h3>Exercise 1. Talk</h3>{role_play(*lines, conversation=False)}{role_play(*lines)}"
    assert rules(tmp_path, both, a=said(ASKS)) == silent_line


def test_an_order_with_whole_playback_checks_takes_without_a_question(tmp_path: Path) -> None:
    """Explicit playback defines a conversation even when the exchange has no question mark."""
    props = {
        "items": [SAYS, ASKS.replace("?", "!")],
        "sounds": {SAYS: play("b", SAYS)["url"], ASKS.replace("?", "!"): play("a", ASKS)["url"]},
    }
    assert take_faults(tmp_path, island("Order", props), "abbb") == []
    body = island("Order", {**props, "conversation": play("whole", " ".join(props["items"]))})
    assert len(take_faults(tmp_path, body, "abbb")) == 1


@pytest.mark.parametrize("speaker", ["Olena", "You"])
def test_a_glued_line_is_caught(speaker: str, tmp_path: Path) -> None:
    """Defect class: a learner hears a line put together from words or from sentences, in two files or in one."""
    cell = f"<td>{button('a', 'Хто')} {button('b', 'там')}?</td>"
    about = {"a": said("хто"), "b": said("там"), "c": said(ASKS, joined="yes")}
    two = f"<tr><td>{speaker}</td>{cell}<td>English</td></tr>"
    assert ("glued", "“Хто там?” is glued from 2 recordings: a, b") in rules(tmp_path, table(two), **about)
    one = rules(tmp_path, table(row(speaker, "c", ASKS)), **about)
    assert one == [("glued", "“Хто там?” is glued from parts in one file: c")]


def test_a_silent_line_in_the_middle_is_caught(tmp_path: Path) -> None:
    """Defect class: a conversation goes silent in the middle, in a table or in a box."""
    about = {"a": said(ASKS), "c": said("Ти де?")}
    rows = table(row("Olena", "a", ASKS), silent("Nina", SAYS), row("Olena", "c", "Ти де?"))
    lines = box(("Olena", "a", ASKS), ("Nina", "", SAYS), ("Olena", "c", "Ти де?"))
    for body in (rows, lines):
        assert rules(tmp_path, body, **about) == [("silent", "“Це я!” has no recording")]


def test_a_recording_of_half_a_line_is_caught(tmp_path: Path) -> None:
    """Defect class: a line has one recording, but it says only the first sentence, or the data does not say what."""
    body = table(row("Olena", "a", f"{SAYS} {ASKS}"))
    assert rules(tmp_path, body, a=said(SAYS)) == [("part", "“Це я! Хто там?” is not what its recording a says: “Це я!”")]
    assert [rule for rule, _ in rules(tmp_path, body, a=said(""))] == ["part"]


def test_a_person_keeps_one_voice_through_the_lesson(tmp_path: Path) -> None:
    """Defect class: a person has another voice in the next scene, or not the voice of the course."""
    scenes = f"<h2>Outside</h2>{table(row('Staff', 'a', ASKS))}<h2>Inside</h2>{table(row('Staff', 'b', SAYS))}"
    assert rules(tmp_path, scenes, a=said(ASKS, PUCK), b=said(SAYS, PUCK)) == []
    found = rules(tmp_path, scenes, a=said(ASKS, PUCK), b=said(SAYS, LEDA))
    assert found == [("voice", "Staff says “Це я!” with computer-Leda, not computer-Puck")]


@pytest.mark.parametrize("first, second", [("computer-Achird", "computer-Umbriel"), ("computer-Umbriel", "computer-Achird")])
def test_nazar_keeps_one_candidate_across_scenes(tmp_path: Path, first: str, second: str) -> None:
    """Defect class: a candidate is refused, a third voice passes, or Nazar changes voices between scenes."""
    body = table(row("Назар", "a", ASKS, "")) + box(("Nazar answers", "b", SAYS))
    # After the listening decision, the other candidate must fail even if it is used consistently.
    choice = conversation.COURSE_VOICES.get("Nazar")
    expected = ["voice", "voice"] if isinstance(choice, str) and first != choice else []
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS, first), b=said(SAYS, first))] == expected
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS, first), b=said(SAYS, second))] == ["voice"]
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS, PUCK))] == ["voice"]


def test_olha_has_gacrux_even_on_her_first_line(tmp_path: Path) -> None:
    """Defect class: the first line assigns Olha another woman's voice."""
    body = box(("Ольга", "a", ASKS))
    assert rules(tmp_path, body, a=said(ASKS, GACRUX)) == []
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS, LEDA))] == ["voice"]


@pytest.mark.parametrize(
    ("person", "voice"),
    [
        ("Olena", LEDA),
        ("Mariia", LEDA),
        ("Mum", LEDA),
        ("Nina", GACRUX),
        ("Editor", GACRUX),
        ("Andrii", PUCK),
        ("Dad", PUCK),
        ("Vira", SULAFAT),
    ],
)
def test_a_person_of_the_course_has_the_same_voice_in_every_lesson(person: str, voice: str, tmp_path: Path) -> None:
    """Defect class: a person of an earlier lesson comes back with the voice of somebody else."""
    body = table(row(person, "a", ASKS))
    assert rules(tmp_path, body, a=said(ASKS, voice)) == []
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS, "anna"))] == ["voice"]


@pytest.mark.parametrize("person", ["Nina", "Editor"])
def test_zephyr_is_refused_for_a_new_recording_of_nina_or_the_editor(person: str, tmp_path: Path) -> None:
    """Defect class: the allowance for a published conversation lets Zephyr through in a new lesson."""
    page = built(tmp_path, table(row(person, "a", ASKS, "")))
    faults = conversation.conversation_faults(page, {"a": said(ASKS, ZEPHYR)}, tmp_path)
    assert len(faults) == 1 and person in faults[0].reason and GACRUX in faults[0].reason


def test_the_learner_and_the_partner_have_two_voices(tmp_path: Path) -> None:
    """Defect class: the learner's own line has the voice of the partner. Repeating the partner's line is no fault."""
    body = box(("Olena", "a", ASKS), ("You", "a", ASKS), ("You", "b", SAYS))
    assert rules(tmp_path, body, a=said(ASKS), b=said(SAYS, ZEPHYR)) == []
    found = rules(tmp_path, body, a=said(ASKS), b=said(SAYS))
    assert found == [("shared", "You and Olena speak with the same voice: computer-Leda")]


def test_repeating_a_partner_does_not_change_the_learners_pitch(tmp_path: Path) -> None:
    """A partner's high voice must not count as a jump in the learner's own low voice."""
    for name, hz in (("a", 300), ("b", 120), ("c", 135)):
        tone(tmp_path / play(name, "")["url"][1:], hz)
    body = box(("Olena", "a", ASKS), ("You", "a", ASKS), ("You", "b", SAYS), ("You", "c", "Ти де?"))
    about = {"a": said(ASKS), "b": said(SAYS, PUCK), "c": said("Ти де?", PUCK)}
    assert rules(tmp_path, body, **about) == []
    tone(tmp_path / play("c", "")["url"][1:], 300)
    assert [rule for rule, _ in rules(tmp_path, body, **about)] == ["pitch"]


def order(*lines: tuple[str, str]) -> str:
    sounds = {text: play(name, "")["url"] for name, text in lines if name}
    return f"<h3>Exercise 1. In order</h3>{island('Order', {'items': [text for _, text in lines], 'sounds': sounds})}"


def test_a_conversation_to_put_in_order_is_a_conversation(tmp_path: Path) -> None:
    """Defect class: lines without names, which the learner puts in order, are silent or have one voice for two people."""
    body = order(("a", ASKS), ("b", SAYS))
    assert rules(tmp_path, body, a=said(ASKS), b=said(SAYS, ZEPHYR)) == []
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS), b=said(SAYS))] == ["shared"]
    assert rules(tmp_path, order(("a", ASKS), ("", SAYS)), a=said(ASKS)) == [("silent", "“Це я!” has no recording")]
    words, story = order(("a", "борщ"), ("", "кафе́")), order(("a", "Це мій кіт."), ("b", SAYS))
    assert rules(tmp_path, words, a=said("борщ")) == []
    assert rules(tmp_path, story, a=said("Це мій кіт."), b=said(SAYS)) == [], "one person tells a story"


def test_an_exchange_printed_inside_a_question_is_a_conversation(tmp_path: Path) -> None:
    """Defect class: the learner reads a question and its answer, and only the answer can be heard."""

    def quiz(*names: str) -> str:
        right = {"text": "я", "correct": True}
        questions = [{"question": "At the door: **Хто там? — Це ___!**", "options": [{"text": "ти", "correct": False}, right],
                      "sounds": [play(name, "") for name in names]}]  # fmt: skip
        return island("Quiz", {"questions": questions})

    about = {"a": said(ASKS), "b": said(SAYS), "both": said(f"{ASKS} {SAYS}")}
    assert rules(tmp_path, quiz("b"), **about) == [("silent", "“Хто там?” has no recording")]
    assert rules(tmp_path, quiz("a", "b"), **about) == rules(tmp_path, quiz("both"), **about) == []


def test_a_nameless_conversation_in_an_exercise_is_checked(tmp_path: Path) -> None:
    """Defect class: before the learner knows who speaks, the lines of an exercise may be glued or silent."""
    rows = table(f"<tr><td>{button('a', 'Хто')} {button('b', 'там')}?</td><td>Who’s there?</td></tr>",
                 f"<tr><td>{SAYS}</td><td>It’s me!</td></tr>")  # fmt: skip
    found = rules(tmp_path, f"<h3>Exercise 1. Two views</h3>{rows}", a=said("хто"), b=said("там"))
    assert [rule for rule, _ in found] == ["glued", "silent"]


def test_a_row_that_nobody_says_is_no_conversation(tmp_path: Path) -> None:
    """Defect class: a word list, a table of forms or a card with a name is asked for a recording and a voice."""
    head = "<tr><th>Who</th><th>Ukrainian</th></tr>"
    lists = [
        table(silent("One", "оди́н").replace("English", "")),
        table(head, silent("He", "він"), silent("She", "вона́")),
        "<table><tr><td>Ковале́нко</td><td>Kovalenko</td><td>surname</td></tr></table>",
        "<h3>Exercise 1. Forms</h3><table><tr><td>мій кіт</td><td>my cat</td></tr><tr><td>кіт</td><td>cat</td></tr></table>",
        "<h3>Exercise 2. Captions</h3><table><tr><td>Це мій кіт.</td><td>my cat</td></tr><tr><td>Це я!</td><td>me</td></tr></table>",
        "<h3>Exercise 3. The pin</h3><table><tr><td>Who?</td><td>___</td></tr><tr><td>On the pin</td><td>___</td></tr></table>",
        "<table><tr><td>Nina</td><td>Is this juice?</td></tr></table>",
    ]
    assert rules(tmp_path, "".join(lists)) == []


def tone(path: Path, hz: float, seconds: float = 0.6) -> None:
    """A voice-like tone: the ground note is weaker than its first overtone, as in many recordings of people."""
    t = numpy.arange(int(seconds * RATE)) / RATE
    samples = sum(part * numpy.sin(2 * numpy.pi * hz * n * t) for n, part in ((1, 0.15), (2, 0.3), (3, 0.15)))
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes((numpy.concatenate([samples, numpy.zeros(RATE // 5)]) * 32767).astype("<i2").tobytes())


def test_the_pitch_of_a_voice_is_measured(tmp_path: Path) -> None:
    """Defect class: a loud overtone or a second period counts as the pitch, or a moment of sound as a whole line."""
    for hz in (85, 111, 148, 220, 333):
        tone(tmp_path / "a.mp3", hz)
        assert conversation.pitch(tmp_path / "a.mp3") == pytest.approx(hz, rel=0.01)
    tone(tmp_path / "a.mp3", 200, seconds=0.1)
    assert conversation.pitch(tmp_path / "a.mp3") is None
    (tmp_path / "a.mp3").write_bytes(b"no sound")
    assert conversation.pitch(tmp_path / "a.mp3") is None


@pytest.mark.parametrize(
    ("low", "high", "jumps"),
    [
        (("Хліб, будь ла́ска.", 111), ("Дя́кую! До поба́чення!", 220), True),  # Puck in lesson 4
        (("А це?", 149), ("Хто це?", 316), True),  # Puck in lesson 8
        (("Будь ла́ска!", 169), ("Приві́т!", 233), False),  # Anna Ohoiko in lesson 2
        (("Мене́ зва́ти Марі́я.", 200), ("Це мій та́то.", 300), True),  # seven semitones between two statements
        (("Мене́ зва́ти Марі́я.", 200), ("Хто там?", 300), False),  # a question lies higher
        (("Хто там?", 200), ("Мене́ зва́ти Марі́я.", 300), True),  # but a statement above a question does not
    ],
)
def test_a_jump_in_pitch_is_caught(low: tuple[str, float], high: tuple[str, float], jumps: bool, tmp_path: Path) -> None:
    """Defect class: one person sounds like two, or a lively question of the same person is stopped."""
    for name, (_, hz) in zip("ab", (low, high), strict=True):
        tone(tmp_path / play(name, "")["url"][1:], hz)
    body = table(row("Staff", "a", low[0]), row("Staff", "b", high[0]))
    found = rules(tmp_path, body, a=said(low[0], PUCK), b=said(high[0], PUCK))
    assert [rule for rule, _ in found] == (["pitch"] if jumps else [])
    apart = table(row("Staff", "a", low[0]), row("Guest", "b", high[0]))
    assert rules(tmp_path, apart, a=said(low[0], PUCK), b=said(high[0], PUCK)) == [], "two people may lie far apart"


def test_known_faults_are_printed_until_there_are_more_or_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a fault of today turns main red, one more hides behind it, or a repaired lesson stays on the list."""
    monkeypatch.setattr(conversation, "KNOWN_FAULTS", {3: ("2026-12-27", "waits for a take", {"silent": 2}, "1.0")})

    def check(*rows: str, number: int = 3, version: str = "1.0") -> tuple[int, str]:
        page: Page = built(tmp_path, table(*rows) + f"<small data-page-version><span>Version {version} ·</span></small>", number)
        faults = conversation.conversation_faults(page, {"a": said(ASKS)}, tmp_path)
        return len(faults), capsys.readouterr().out

    one, two, three = (silent("Olena", text) for text in (ASKS, SAYS, "Ти де?"))
    count, out = check(one, two)
    assert count == 0 and out.count("known fault, 2026-12-27, waits for a take, #14872: lesson 3") == 2
    assert check(one, two, three)[0] == 3
    assert "has 1 faults, not 2: lower KNOWN_FAULTS" in check(one)[1]
    count, out = check(row("Olena", "a", ASKS))
    assert count == 0 and "lesson 3 has no such faults any more: take it off KNOWN_FAULTS" in out
    assert check(one, number=NEW) == (1, "")
    assert check(one, version="1.1")[0] == 1


def test_the_list_of_known_faults_gets_no_new_lesson() -> None:
    """Defect class: a new lesson with glued or silent lines is waved through by a new entry."""
    assert set(conversation.KNOWN_FAULTS) <= set(range(1, 11)), "only lessons from before this check may stand here"
