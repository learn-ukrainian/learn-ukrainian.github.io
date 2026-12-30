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
FLASH = "gemini-2.5-flash-preview-tts"
OTHER = "gemini-3.8-flash-tts"


def said(text: str, voice: str = LEDA, **more: str) -> dict[str, str]:
    return {"uk": text, "voice": voice, **more}


def table(*rows: str) -> str:
    return f"<table>{''.join(rows)}</table>"


def silent(speaker: str, text: str) -> str:
    return f"<tr><td>{speaker}</td><td>{text}</td><td>English</td></tr>"


def register_for(*names: str) -> dict[str, dict[str, str]]:
    return {play(name, "")["url"][1:]: {"model": FLASH} for name in names}


def rules(tmp_path: Path, body: str, **about: dict[str, str]) -> list[tuple[str, str]]:
    """The rule and the reason of each fault. Only the tests of the pitch have sound files."""
    faults = conversation.all_faults(built(tmp_path, body), about, tmp_path, register_for(*about))
    return [(rule, why) for rule, _, why in faults]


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
    take = {"way": "conversation", "raw_sha256": "a" * 64, "model": FLASH}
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
    register = {play("a", "")["url"][1:]: {"model": FLASH, "way": "conversation", "raw_sha256": "a" * 64}}
    faults = conversation.all_faults(built(tmp_path, body), about, tmp_path, register)
    assert ("repeat" in [rule for rule, _, _ in faults]) is repeats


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
        play(name, "")["url"][1:]: {"way": "conversation", "raw_sha256": take * 64, "model": FLASH}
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
    assert len(found) == 1 and found[0][0] == "voice"
    assert all(word in found[0][1] for word in ("Staff", SAYS, LEDA, PUCK, "b.mp3"))


def test_an_unassigned_nazar_keeps_one_voice_across_scenes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A blank assignment accepts the first voice but cannot let Nazar change voices between scenes."""
    path = tmp_path / "persons.tsv"
    path.write_text("person\tvoice\tmodel\tfrom_lesson\treference\nNazar\t\t\t10\t\n", encoding="utf-8")
    monkeypatch.setattr(conversation, "COURSE_VOICES", conversation.read_people(path))
    body = table(row("Назар", "a", ASKS, "")) + box(("Nazar answers", "b", SAYS))
    assert rules(tmp_path, body, a=said(ASKS, PUCK), b=said(SAYS, PUCK)) == []
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS, PUCK), b=said(SAYS, LEDA))] == ["voice"]


@pytest.mark.parametrize(("person", "voice"), [
    ("Anton", PUCK), ("Nina Melnyk", SULAFAT), ("Назар", "computer-Achird"), ("Ольга", "computer-voice_h5mqoljvmpq9"),
])
def test_the_new_cast_members_have_their_own_assignments(tmp_path: Path, person: str, voice: str) -> None:
    """A person with a chosen voice must not get that of another person, nor keep the one from before the choice."""
    def heard(voice: str) -> list[str]:
        return [rule for rule, _ in rules(tmp_path, box((person, "a", ASKS)), a=said(ASKS, voice)) if rule == "voice"]

    assert heard(voice) == []
    assert heard(GACRUX) == ["voice"]


@pytest.mark.parametrize("line", [
    "Nnia\tGacrux\t\t10\t",
    "Nina\tKore\t\t10\t",
    "Nina\tGacrux\tgemini-3.1-flash-tts-preview\t10\t",
    "Nina\tGacrux\t\t115\t",
])
def test_an_invalid_assignment_cannot_silently_leave_a_person_unbound(tmp_path: Path, line: str) -> None:
    """Reject an unknown name, unknown voice, forbidden model or lesson beyond the course."""
    path = tmp_path / "persons.tsv"
    path.write_text(f"person\tvoice\tmodel\tfrom_lesson\treference\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"persons\.tsv"):
        conversation.read_people(path)


def test_a_course_person_missing_from_the_table_is_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Removing a person's row cannot turn their voice into a free choice from lesson 10."""
    monkeypatch.setattr(conversation, "COURSE_VOICES", {})
    body = box(("Nina", "a", ASKS))
    about = {"a": said(ASKS, GACRUX, source=GEMINI)}
    assert conversation.all_faults(built(tmp_path, body, 9), about, tmp_path, register_for("a")) == []
    faults = conversation.conversation_faults(built(tmp_path, body, 10), about, tmp_path, register_for("a"))
    assert len(faults) == 1 and all(word in str(faults[0]) for word in ("Nina", "persons.tsv", "a.mp3"))


@pytest.mark.parametrize("first, second", [(ANNA, GEMINI), (GEMINI, ANNA), (ANNA, COMMONS)])
def test_a_human_line_still_counts_towards_one_voice(tmp_path: Path, first: str, second: str) -> None:
    """A change of speaker between two scenes is audible even when a line has no computer model."""
    body = box(("Olha", "a", ASKS)) + box(("Olha", "b", SAYS))
    about = {
        "a": said(ASKS, GACRUX if first == GEMINI else "anna", source=first),
        "b": said(SAYS, GACRUX if second == GEMINI else "halia", source=second),
    }
    register = register_for(*(name for name, item in about.items() if item["source"] == GEMINI))
    faults = conversation.all_faults(built(tmp_path, body, 5), about, tmp_path, register)
    assert [rule for rule, _, _ in faults] == ["voice"]
    assert all(word in faults[0][2] for word in ("Olha", about["a"]["voice"], about["b"]["voice"]))


def test_you_can_play_two_peoples_files_from_other_scenes(tmp_path: Path) -> None:
    """When the learner swaps parts, the original speakers still own their recordings."""
    body = box(("You", "a", ASKS)) + box(("You", "b", SAYS))
    body += "<h2>Outside</h2>" + table(row("Olena", "a", ASKS)) + "<h2>Inside</h2>" + table(row("Andrii", "b", SAYS))
    about = {"a": said(ASKS, LEDA, source=GEMINI), "b": said(SAYS, PUCK, source=GEMINI)}
    register = register_for("a", "b")
    register[play("b", "")["url"][1:]] = {"model": OTHER}
    assert conversation.all_faults(built(tmp_path, body, 5), about, tmp_path, register) == []


def test_the_whole_conversation_must_use_the_model_of_its_lines(tmp_path: Path) -> None:
    """A whole playback cannot use a different model or a forbidden one even if its cut lines pass."""
    body = playback_table("whole", row("Olena", "a", ASKS), row("Andrii", "b", SAYS))
    page = built(tmp_path, body, 4)
    about = {
        "a": said(ASKS, LEDA, source=GEMINI), "b": said(SAYS, PUCK, source=GEMINI),
        "whole": said(f"{ASKS} {SAYS}", f"{LEDA} and {PUCK}", source=GEMINI),
    }
    take = {"model": FLASH, "way": "conversation", "raw_sha256": "a" * 64}
    register = {play(name, "")["url"][1:]: take for name in ("a", "b", "whole")}
    assert conversation.all_faults(page, about, tmp_path, register) == []
    whole = play("whole", "")["url"][1:]
    register[whole] = {**take, "model": OTHER}
    faults = conversation.conversation_faults(page, about, tmp_path, register)
    assert any(all(word in str(fault) for word in ("whole.mp3", "a.mp3", OTHER, FLASH)) for fault in faults)
    banned = "gemini-3.8-flash-lite-tts"
    register = {key: {**take, "model": banned} for key in register}
    faults = conversation.conversation_faults(page, about, tmp_path, register)
    assert any("whole.mp3" in str(fault) and banned in str(fault) for fault in faults)


def test_a_non_reader_line_in_prose_cannot_use_the_readers_model(tmp_path: Path) -> None:
    """A line outside a table can still be a person's line. The reader's own words may use this model."""
    page = built(tmp_path, f"<p>{button('a', ASKS)} {button('b', SAYS)}</p>", 5)
    about = {"a": said(ASKS, PUCK, source=GEMINI), "b": said(SAYS, LEDA, source=GEMINI)}
    model = "gemini-3.1-flash-tts-preview"
    register = {play(name, "")["url"][1:]: {"model": model} for name in "ab"}
    faults = conversation.conversation_faults(page, about, tmp_path, register)
    assert len(faults) == 1 and all(word in str(faults[0]) for word in ("a.mp3", PUCK, model))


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
def test_a_person_of_the_course_keeps_the_voice_from_lesson_ten(person: str, voice: str, tmp_path: Path) -> None:
    """Defect class: a person of an earlier lesson comes back with the voice of somebody else."""
    body = table(row(person, "a", ASKS))
    assert rules(tmp_path, body, a=said(ASKS, voice)) == []
    other = LEDA if voice != LEDA else PUCK
    assert [rule for rule, _ in rules(tmp_path, body, a=said(ASKS, other))] == ["voice"]


def test_the_table_sets_the_model_from_its_first_lesson(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A single consistent model can still be wrong for a returning person once the table assigns it."""
    path = tmp_path / "persons.tsv"
    path.write_text(f"person\tvoice\tmodel\tfrom_lesson\treference\nOlha\tGacrux\t{OTHER}\t12\t\n", encoding="utf-8")
    monkeypatch.setattr(conversation, "COURSE_VOICES", conversation.read_people(path))
    body = box(("Ольга", "a", ASKS))
    about = {"a": said(ASKS, GACRUX, source=GEMINI)}
    register = register_for("a")
    assert conversation.all_faults(built(tmp_path, body, 11), about, tmp_path, register) == []
    faults = conversation.conversation_faults(built(tmp_path, body, 12), about, tmp_path, register)
    assert len(faults) == 1 and all(word in str(faults[0]) for word in ("lesson 12", "Olha", "a.mp3", OTHER, FLASH))
    register[play("a", "")["url"][1:]] = {"model": OTHER}
    assert conversation.all_faults(built(tmp_path, body, 12), about, tmp_path, register) == []


def test_you_keeps_one_voice_and_model_across_printed_turns(tmp_path: Path) -> None:
    """A learner hears a change of voice or model between two named turns of You."""
    body = box(("You", "a", ASKS)) + box(("You", "b", SAYS))
    about = {"a": said(ASKS, LEDA, source=GEMINI), "b": said(SAYS, PUCK, source=GEMINI)}
    register = register_for("a", "b")
    page = built(tmp_path, body, 1)
    assert [rule for rule, _, _ in conversation.all_faults(page, about, tmp_path, register)] == ["voice"]
    about["b"]["voice"] = LEDA
    assert conversation.all_faults(page, about, tmp_path, register) == []
    register[play("b", "")["url"][1:]] = {"model": OTHER}
    faults = conversation.conversation_faults(page, about, tmp_path, register)
    assert len(faults) == 1 and all(word in str(faults[0]) for word in ("You", "a.mp3", "b.mp3", OTHER, FLASH))


def test_a_person_may_change_voice_between_early_lessons(tmp_path: Path) -> None:
    """A single voice in lesson 9 may differ from the voice assigned from lesson 10."""
    body = table(row("Nina", "a", ASKS))
    about = {"a": said(ASKS, LEDA, source=GEMINI)}
    register = register_for("a")
    for number in (1, 9):
        assert conversation.all_faults(built(tmp_path, body, number), about, tmp_path, register) == []
    faults = conversation.all_faults(built(tmp_path, body, 10), about, tmp_path, register)
    assert len(faults) == 1 and all(word in faults[0][2] for word in ("Nina", LEDA, GACRUX, "a.mp3", FLASH))


def test_one_person_cannot_change_model_between_a_scene_and_a_single_line(tmp_path: Path) -> None:
    """Even with the same voice, a borrowed line from another model must name both files and models."""
    body = table(row("Olha", "a", ASKS), row("Andrii", "c", SAYS)) + box(("Ольга", "b", "Ти де?"))
    body = body.replace("lesson-99/b.mp3", "lesson-02/b.mp3")
    about = {
        "a": said(ASKS, GACRUX, source=GEMINI),
        "b": said("Ти де?", GACRUX, source=GEMINI),
        "c": said(SAYS, PUCK, source=GEMINI),
    }
    first, second = "audio/a1/lesson-99/a.mp3", "audio/a1/lesson-02/b.mp3"
    take = {"model": FLASH, "way": "conversation", "raw_sha256": "a" * 64}
    register = {first: take, second: {"model": OTHER}, "audio/a1/lesson-99/c.mp3": take}
    page = built(tmp_path, body, 9)
    faults = conversation.conversation_faults(page, about, tmp_path, register)
    assert len(faults) == 1
    assert all(word in str(faults[0]) for word in ("lesson 9", "Olha", first, second, FLASH, OTHER))
    register[second] = {"model": FLASH}
    assert conversation.conversation_faults(page, about, tmp_path, register) == []


@pytest.mark.parametrize("model", ["gemini-3.8-flash-lite-tts", "gemini-3.1-flash-tts-preview"])
def test_a_forbidden_model_fails_even_on_one_line(tmp_path: Path, model: str) -> None:
    """The reader's model and the lite model cannot speak for a person, even in an early lesson."""
    page = built(tmp_path, box(("Guest", "a", ASKS)) + button("b", "кіт"), 1)
    about = {"a": said(ASKS, source=GEMINI), "b": said("кіт", source=GEMINI)}
    register = {play(name, "")["url"][1:]: {"model": model} for name in "ab"}
    faults = conversation.conversation_faults(page, about, tmp_path, register)
    assert len(faults) == 1 and all(word in str(faults[0]) for word in ("lesson 1", "Guest", "a.mp3", model))
    register[play("a", "")["url"][1:]] = {"model": FLASH}
    assert conversation.conversation_faults(page, about, tmp_path, register) == []


def test_a_persons_missing_register_row_names_the_file(tmp_path: Path) -> None:
    """A named line without provenance cannot pass the conversation check, even on an old edition."""
    page = built(tmp_path, box(("Olha", "a", ASKS)) + '<div data-page-version><span>Version 1.1</span></div>', 1)
    about = {"a": said(ASKS, GACRUX, source=GEMINI)}
    faults = conversation.conversation_faults(page, about, tmp_path, {})
    assert len(faults) == 1 and all(word in str(faults[0]) for word in ("lesson 1", "Olha", "a.mp3", "recordings.tsv"))


@pytest.mark.parametrize("source", [ANNA, COMMONS])
def test_human_lines_need_no_model_or_computer_voice(tmp_path: Path, source: str) -> None:
    """A human recording must never be treated as a computer take for a named person."""
    page = built(tmp_path, box(("Olha", "a", ASKS)), 10)
    assert conversation.all_faults(page, {"a": said(ASKS, "anna", source=source)}, tmp_path, {}) == []


@pytest.mark.parametrize("person", ["Nina", "Editor"])
def test_zephyr_is_refused_for_a_new_recording_of_nina_or_the_editor(person: str, tmp_path: Path) -> None:
    """Defect class: the allowance for a published conversation lets Zephyr through in a new lesson."""
    page = built(tmp_path, table(row(person, "a", ASKS, "")))
    faults = conversation.conversation_faults(page, {"a": said(ASKS, ZEPHYR)}, tmp_path, register_for("a"))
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


def test_the_learners_part_as_olena_has_olenas_voice(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: “You” in the part of Olena counts as the learner of another scene, so the check refuses Olena's own
    voice, misses a second voice of Olena, or no longer hears that she and her partner share one."""
    for name, hz in (("a", 150), ("b", 300)):
        tone(tmp_path / play(name, "")["url"][1:], hz)
    monkeypatch.setattr(conversation, "PARTS", {play("b", "")["url"]: "Olena"})
    body = table(row("You", "a", ASKS), row("Ivan", "c", SAYS), row("You", "b", "Це хліб."))
    about = {"a": said(ASKS, LEDA), "b": said("Це хліб.", ZEPHYR), "c": said(SAYS, PUCK)}

    def rules(body: str, **about: dict[str, str]) -> list[tuple[str, str]]:
        faults = conversation.all_faults(built(tmp_path, body, 1), about, tmp_path, register_for(*about))
        return [(rule, why) for rule, _, why in faults]

    assert rules(body, **about) == []
    assert rules(body, **about | {"b": said("Це хліб.", PUCK)}) == [("shared", f"You and Ivan speak with the same voice: {PUCK}")]
    twice = body + box(("Olena", "d", "Так."))
    assert [rule for rule, _ in rules(twice, **about, d=said("Так.", LEDA))] == ["voice"]
    monkeypatch.setattr(conversation, "PARTS", {})
    assert sorted(rule for rule, _ in rules(body, **about)) == ["pitch", "voice"]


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


def test_one_sentence_with_three_final_marks_is_no_conversation(tmp_path: Path) -> None:
    """Defect class: a table that compares a question, a statement and an exclamation in the same words is told to use one
    take of a conversation. A different answer in the last row makes it a conversation again."""

    def found(last: str) -> list[str]:
        lines = {"a": "Кафе́ відчи́нено?", "b": "Кафе́ відчи́нено.", "c": last}
        rows = "".join(f"<tr><td>{button(name, text)}</td><td>English</td></tr>" for name, text in lines.items())
        about = {name: said(text, source=GEMINI) for name, text in lines.items()}
        return [rule for rule, _ in rules(tmp_path, f"<h3>Exercise 1. The sign</h3><table>{rows}</table>", **about)]

    assert found("Кафе́ відчи́нено!") == []
    assert found("Так, відчи́нено!") == ["take", "take", "take"]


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
        faults = conversation.conversation_faults(page, {"a": said(ASKS)}, tmp_path, register_for("a"))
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
