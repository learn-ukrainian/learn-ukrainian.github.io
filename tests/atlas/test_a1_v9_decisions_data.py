"""Integrity checks on committed A1 v9 card decisions."""

from scripts.atlas.a1_v9 import decisions, examples
from scripts.atlas.a1_v9.words import ROOT

DECISIONS_PATH = ROOT / decisions.DECISIONS_DIR


def test_committed_cards_have_one_decision() -> None:
    cards, _ = decisions.load_decisions(DECISIONS_PATH)
    assert cards, "No committed A1 card decisions found"
    conflicts = sorted(card_id for card_id, card in cards.items() if card.get("_conflict"))
    assert not conflicts, f"Cards decided in more than one file: {conflicts}"


def test_committed_decisions_have_independent_readers() -> None:
    cards, _ = decisions.load_decisions(DECISIONS_PATH)
    for card_id, card in cards.items():
        location = f"{card['_source_file']} / {card_id}"
        families = []
        for field, roster in (("picked_by", examples.MODEL_FAMILIES), ("approved_by", examples.UKRAINIAN_REVIEWERS)):
            reader = card.get(field)
            assert isinstance(reader, dict), f"{location}: missing {field} reader"
            model, task = reader.get("model"), reader.get("task")
            assert isinstance(model, str) and model in roster, f"{location}: unknown {field} model {model!r}"
            assert isinstance(task, str) and task.strip(), f"{location}: missing {field} task"
            family = roster[model]
            assert reader.get("family") == family, f"{location}: wrong {field} family for {model}"
            families.append(family)
        assert families[0] != families[1], f"{location}: both readers belong to {families[0]}"

    for card_id, binding in decisions.load_bindings(DECISIONS_PATH).items():
        valid, reason = decisions.validate_binding(binding)
        assert valid, f"{binding['_source_file']} / {card_id}: {reason}"
