"""Picture judgments and whole-statement playback in A1 reading exercises."""

import pytest

from scripts.a1_course.exercises import RULES


@pytest.mark.parametrize(
    ("statement", "picture", "key", "spoken", "fault"),
    [
        ("Це хліб.", "хліб", True, "Це хліб.", ""),
        ("Це не музе́й.", "музе́й", False, "Це не музе́й.", ""),
        ("Це банк.", "банк", False, "Це банк.", "the key must be True"),
        ("Це хліб.", "хліб", True, "хліб", "recording"),
        ("Це сіль.", "го́луб", False, "Це хліб.", "recording"),
        ("Це сіль.", "", False, "Це сіль.", "picture"),
    ],
)
def test_picture_key_and_spoken_statement_cannot_mask_each_others_errors(
    statement: str, picture: str, key: bool, spoken: str, fault: str
) -> None:
    """A full sentence must neither invalidate the right key nor hide a wrong key or a partial recording."""
    item = {
        "image": {"src": "photo.webp", "alt": "A picture"},
        "statement": statement,
        "pictureWord": picture,
        "isTrue": key,
        "explanation": "Compare the picture with the statement.",
        "sound": {"url": "/audio/statement.mp3", "text": spoken},
    }
    faults = list(RULES["TrueFalseQuestion"](item, {}, lambda _: False))
    if fault:
        assert len(faults) == 1 and fault in faults[0]
    else:
        assert not faults
