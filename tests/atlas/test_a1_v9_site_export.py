"""One page for a spelling, one card for a word: `site-export` with cards that look alike (#15283)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from scripts.atlas.a1_v9 import site_export
from scripts.atlas.a1_v9.sources import Refusal
from tests.atlas.test_a1_v9_exemplar_rebuild import _valid_word_card_v3

ADVERB, PARTICLE, CONTROL = "wc_tdpr4c96sg4p", "wc_zcbh1yxrx2hd", "wc_ypzn1h33by3s"
CONJUNCTION, THAT, FRIEND, SECOND = "wc_medpnn5g4x38", "wc_hqegd3tewbkh", "wc_qp5msqsb9fzq", "wc_an861bqca1g6"
WORDS = {ADVERB: "так", PARTICLE: "так", CONTROL: "бачити", CONJUNCTION: "та", THAT: "той", FRIEND: "друг"}
# Rows as they stand in registry/atlas/a1-v9/words.json. `другий` has no finished card here.
ROWS: list[dict[str, Any]] = [
    *({"card_id": card_id, "word": word} for card_id, word in WORDS.items()),
    {"card_id": SECOND, "word": "другий"},
    {"card_id": "wc_r77bd1r6a8t2", "word": "та", "form_of": THAT},
    {"card_id": "wc_026n2mjexcaz", "word": "друга", "form_of": FRIEND},
    {"card_id": "wc_h4mpys8mqrk7", "word": "друга", "form_of": SECOND},
    {"card_id": "wc_fc4xtcm47js1", "word": "бачу", "form_of": CONTROL},
]


def _export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, card_ids: list[str], rows: list[dict[str, Any]] = ROWS
) -> bytes:
    """Run the exporter over approved fixture records that `build_course` hands over in `card_ids` order."""
    records = [{**_valid_word_card_v3(), "card_id": card_id, "headword": WORDS[card_id]} for card_id in card_ids]

    def build(_root: Path, _readers: Any, out_dir: Path, **_kwargs: Any) -> dict[str, int]:
        lines = [json.dumps(record, ensure_ascii=False) + "\n" for record in records]
        (out_dir / "cards.jsonl").write_text("".join(lines), encoding="utf-8")
        return {"finished": len(set(card_ids)), "waiting": 0}

    decisions = {card_id: {"word": WORDS[card_id], "_file_sha256": "0" * 64} for card_id in card_ids}
    monkeypatch.setattr(site_export, "build_course", build)
    monkeypatch.setattr(site_export, "load_decisions", lambda _dir: (decisions, []))
    words_path, out_path = tmp_path / "words.json", tmp_path / "site-cards.json"
    words_path.write_text(json.dumps({"rows": rows}, ensure_ascii=False), encoding="utf-8")
    site_export.export_site_cards(tmp_path, None, out_path, words_path=words_path)
    return out_path.read_bytes()


def test_two_approved_cards_of_one_spelling_are_both_exported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the export stops at the second card of a spelling, or changes an unrelated card."""
    alone = json.loads(_export(tmp_path, monkeypatch, [CONTROL]))
    doc = json.loads(_export(tmp_path, monkeypatch, [ADVERB, PARTICLE, CONTROL]))
    assert {card["card_id"]: card["slug"] for card in doc["cards"]} == {
        ADVERB: "так",
        PARTICLE: "так",
        CONTROL: "бачити",
    }
    assert [card for card in doc["cards"] if card["card_id"] == CONTROL] == alone["cards"]


def test_output_does_not_depend_on_the_order_of_cards_or_words(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the order of the input decides which of two words comes first."""
    ids = list(WORDS)
    assert _export(tmp_path, monkeypatch, ids) == _export(tmp_path, monkeypatch, ids[::-1], ROWS[::-1])


def test_the_same_card_twice_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a true duplicate silently overwrites the first record of the same card."""
    with pytest.raises(Refusal, match="duplicate_card_id"):
        _export(tmp_path, monkeypatch, [ADVERB, ADVERB])


def test_a_linked_form_of_a_shared_spelling_points_to_its_exported_card(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a linked form is lost, becomes a card, points to a card that is not exported,
    or a form with a spelling of its own (`бачу`) opens a new page."""
    doc = json.loads(_export(tmp_path, monkeypatch, [CONJUNCTION, THAT, FRIEND, CONTROL]))
    assert [(form["slug"], form["target_card_id"]) for form in doc["linked_forms"]] == [("друга", FRIEND), ("та", THAT)]
    assert len(doc["cards"]) == 4
    assert "linked_forms" not in json.loads(_export(tmp_path, monkeypatch, [CONTROL]))
