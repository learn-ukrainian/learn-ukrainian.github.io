"""The committed A1 v9 decisions: one per card, each made by two readers of different companies (#11943)."""

from __future__ import annotations

from scripts.atlas.a1_v9 import decisions
from scripts.atlas.a1_v9.words import ROOT


def test_every_card_has_one_decision_by_two_readers_of_different_companies() -> None:
    """Defect class: a second file decides a card again (the builder then drops both decisions), or a decision
    names one reader, two models of one company, or a company that does not make the named model."""
    by_card, _files = decisions.load_decisions(ROOT / decisions.DECISIONS_DIR)
    assert by_card

    assert [card_id for card_id, decision in by_card.items() if decision.get("_conflict")] == []

    wrong_readers = []
    for card_id, decision in by_card.items():
        readers = [decision.get("picked_by") or {}, decision.get("approved_by") or {}]
        companies = [decisions.model_family(str(reader.get("model") or "")) for reader in readers]
        named = [reader.get("family") for reader in readers]
        if not all(companies) or companies != named or len(set(companies)) != 2:
            wrong_readers.append((card_id, readers))
    assert wrong_readers == []
