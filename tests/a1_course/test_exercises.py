"""Picture judgments in A1 reading exercises: the key and the sound after the answer."""

import pytest

from scripts.a1_course.exercises import RULES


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
