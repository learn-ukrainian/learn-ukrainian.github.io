"""Picture judgments in A1 reading exercises, and what belongs to an exercise."""

import html
import json
from pathlib import Path

import pytest

from scripts.a1_course.conversation import all_faults
from scripts.a1_course.exercises import RULES, exercise_faults
from scripts.a1_course.page import read_page


@pytest.mark.parametrize(
    ("statement", "picture", "key", "spoken", "fault"),
    [
        ("Це хліб.", "хліб", True, "Це хліб.", ""),
        ("Це хліб.", "хліб", True, "хліб", ""),
        ("Це не банк.", "готе́ль", True, "Це не банк.", ""),
        ("Це банк.", "готе́ль", False, "готе́ль", ""),
        ("Це банк.", "готе́ль", False, "Це готе́ль.", ""),
        ("Це банк.", None, False, "готе́ль", ""),
        ("Це банк.", "готе́ль", False, "Це банк.", "the recording says"),
        ("Це банк.", None, False, "Це банк.", "the key must be True"),
        ("Це не музе́й.", "музе́й", False, "Це не музе́й.", "the recording says"),
        ("Це не музе́й.", None, False, "Це не музе́й.", "the picture needs"),
        ("Це хліб.", "хліб", True, "Це сіль.", "the recording says"),
        ("Це банк.", "банк", False, "Це банк.", "the key must be True"),
        ("Це сіль.", "", False, "го́луб", "the picture needs"),
    ],
)
def test_wrong_key_or_false_sentence_after_a_picture_is_a_fault(
    statement: str, picture: str | None, key: bool, spoken: str, fault: str
) -> None:
    """A key that contradicts the picture, or a false sentence played as the answer, must stop the lesson."""
    item = {
        "image": {"src": "photo.webp", "alt": "A picture"},
        "statement": statement,
        "isTrue": key,
        "explanation": "Compare the picture with the statement.",
        "sound": {"url": "/audio/statement.mp3", "text": spoken},
    }
    if picture is not None:
        item["pictureWord"] = picture
    faults = list(RULES["TrueFalseQuestion"](item, {}, lambda _: False))
    if fault:
        assert len(faults) == 1 and fault in faults[0]
    else:
        assert not faults


def _island(name: str, props: dict[str, list]) -> str:
    """A component as Astro writes it, with its data already as [type, value]."""
    return (
        f"<astro-island opts='{json.dumps({'name': name})}' props=\"{html.escape(json.dumps(props))}\"></astro-island>"
    )


def test_exercise_controls_only_require_english_in_the_published_editions(tmp_path: Path) -> None:
    """Defect class: the legacy English control check blocks a new edition or misses a published edition."""
    built = tmp_path / "lesson.html"
    talk = _island("DialogueBox", {"isUkrainian": [0, True]})
    built.write_text(f"<main><h3>Exercise 1. Talk</h3><p>Take turns.</p>{talk}</main>", encoding="utf-8")

    def language_faults(number: int) -> list[str]:
        return [
            fault.reason
            for fault in exercise_faults(read_page(built, number), 2, {})
            if "buttons and feedback can turn Ukrainian" in fault.reason
        ]

    assert language_faults(10)
    assert not language_faults(11)


def test_role_play_allows_only_the_learner_to_go_without_a_recording(tmp_path: Path) -> None:
    """Defect class: a role-play rejects the learner's silent line or lets the speaking partner go silent."""
    prompt = {"speaker": "Anna", "text": "Це сік?", "audioUrl": "/a.mp3", "translationEn": "Is it juice?"}
    response = {"speaker": "You", "text": "Так, це сік.", "translationEn": "Yes, it is juice."}

    def faults(lines: list[dict[str, str]], mode: bool | None) -> tuple[list[str], list[str]]:
        props = {
            "isUkrainian": [0, False],
            "exchanges": [1, [[0, {key: [0, value] for key, value in line.items()}] for line in lines]],
        }
        if mode is not None:
            props["conversation"] = [0, mode]
        built = tmp_path / "index.html"
        talk = _island("DialogueBox", props)
        built.write_text(
            f"<main><div data-exercise='1'><h3>Exercise 1. Talk</h3><p>Take turns.</p>{talk}</div></main>",
            encoding="utf-8",
        )
        page = read_page(built, 1)
        return (
            [fault.reason for fault in exercise_faults(page, 1, {})],
            [reason for _, _, reason in all_faults(page, {}, tmp_path)],
        )

    assert faults([prompt, response], False) == ([], [])
    for lines, mode in [([prompt, response], None), ([{**prompt, "audioUrl": ""}, response], False)]:
        exercise, conversation = faults(lines, mode)
        assert len(exercise) == len(conversation) == 1
    exercise, conversation = faults([prompt, {**response, "translationEn": ""}], False)
    assert len(exercise) == 1
    assert not conversation


def test_a_conversation_after_an_exercise_is_no_part_of_it(tmp_path: Path) -> None:
    """Defect class: the button of a conversation that stands right after an exercise counts as part of the exercise. The
    check then asks for a rule for it, or takes an empty exercise for a full one."""
    line = [
        0,
        {"speaker": [0, "Ні́на"], "text": [0, "Це сік?"], "audioUrl": [0, "/a.mp3"], "translationEn": [0, "Is it?"]},
    ]
    talk = _island("DialogueBox", {"exchanges": [1, [line]], "isUkrainian": [0, False]})
    table = (
        _island("WholeConversation", {"url": [0, "/b.mp3"], "text": [0, "Це сік?"]})
        + "<table><tr><td>Ні́на</td></tr></table>"
    )

    def faults(exercise: str) -> list[str]:
        built = tmp_path / "index.html"
        task = f"<div data-exercise='1'><h3>Exercise 1. Talk</h3><p>Read the lines.</p>{exercise}</div>"
        built.write_text(f"<main><h1>Hello</h1>{task}{table}</main>", encoding="utf-8")
        page = read_page(built, 1)
        assert "WholeConversation" in [part.name for part in page.components]
        return [fault.reason for fault in exercise_faults(page, 1, {})]

    assert faults(talk) == []
    assert faults("") == ["a heading without an exercise"]
