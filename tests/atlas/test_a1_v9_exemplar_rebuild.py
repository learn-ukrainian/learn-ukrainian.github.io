"""End-to-end rebuild and source-loss guard tests for the A1 v9 exemplar word card (#11943)."""

from __future__ import annotations

import copy
import hashlib
import json
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import pytest

from scripts.atlas.a1_v9 import decisions, site_export
from scripts.atlas.a1_v9.sources import Refusal, SourceReaders
from scripts.atlas.a1_v9.words import ROOT

EXEMPLAR_CARD_ID = "wc_ypzn1h33by3s"
EXEMPLAR_HEADWORD = "бачити"
EXEMPLAR_DECISION_PATH = ROOT / decisions.DECISIONS_DIR / f"{EXEMPLAR_CARD_ID}.json"
SITE_CARDS_PATH = ROOT / site_export.SITE_CARDS_FILE


def _valid_word_card_v3() -> dict[str, Any]:
    """Minimal complete `word-card.v3` finished record for offline source-loss mutation tests."""
    return {
        "card_id": EXEMPLAR_CARD_ID,
        "headword": EXEMPLAR_HEADWORD,
        "grammar": {
            "pos": "verb",
            "pos_label": "дієслово",
            "aspect": "imperf",
            "aspect_label": "недоконаний вид",
            "conjugation": ["II дієвідміна"],
            "gender": None,
            "gender_label": None,
            "animacy": None,
        },
        "stress": {
            "state": "marked",
            "readings": [{"reading": "ба́чити", "evidence": ["ulif_forms:252896"]}],
        },
        "identity": {
            "vesum_entry_ids": [18381],
            "vesum_citation": [310349, "verb:imperf:inf"],
            "ulif": {
                "by_aspect": [
                    {
                        "aspect": "imperf",
                        "headword": "ба́чити",
                        "label": "дієслово недоконаного виду",
                        "sha256": "5bcec6daa7d31ac270e62633c586c9f904c446f0d60b1283aa514468fa3c8580",
                        "state": "bound",
                        "ulif_entry_id": 22798,
                    }
                ]
            },
            "dictionary": {
                "id": 5703,
                "partition": "article",
                "redirect": None,
                "sha256": "f67ddb18c1080cb66c373eb5bd4de8d65697b4e91c9b1a545d1ce00a3a5da868",
                "source": "sum20_mirror_articles",
            },
        },
        "meaning_form_link_sha256": "601ffd1e0f5e97943f9d709ac52d0c1baeda84ed092abea08ccdf008a04100e9",
        "senses": [
            {
                "sense_id": "s2",
                "number": 2,
                "qualifier": "кого, що.",
                "government": [{"frame": "кого, що", "reading": "кого, що"}],
                "definition": "Сприймати очима, спостерігати.",
                "definition_locator": "sum20_mirror_articles:5703 [458:488]",
                "lasting": {
                    "sense_id": "ws_5v0mwxs1yer7",
                    "reason": None,
                    "parent_sense_id": None,
                    "locator": "sum20_mirror_articles:5703 [458:488]",
                    "definition_sha256": "86708343c961b91adc99a0061fabfc5bd8c14ff697b6466449c4112d90837814",
                },
            }
        ],
        "examples": [
            {
                "state": "admitted",
                "sense_id": "s2",
                "text": "Я його у вікно бачила.",
                "attribution": "Заболотний · 9-klas-ukrlit-zabolotnyi-2026 · Сторінка 260",
                "value_sha256": "99e5007cf3627346af13b4b62149a9de6dd88023fd89b5539be119dc5e0ae50d",
                "passage": {
                    "table": "textbooks",
                    "id": 98692,
                    "chunk_id": "9-klas-ukrlit-zabolotnyi-2026_s0268",
                    "source_file": "9-klas-ukrlit-zabolotnyi-2026",
                    "span": [345, 367],
                    "chunk_sha256": "eddd5869184c92ee4f9bfb49151b9ad4cedeaca6bb414776676ba60d7254e48f",
                },
                "review": {
                    "id": "wc-v9-next-readm-sol",
                    "reviewer_model": "gpt-6.2-sol",
                    "verdict": "APPROVE",
                },
            }
        ],
        "paradigm": {
            "profile": "verb_paired",
            "partner_columns": [],
            "own_columns": [
                {
                    "aspect": "imperf",
                    "conjugation": ["II дієвідміна"],
                    "lemma": "бачити",
                    "vesum_entry_id": 18381,
                    "sections": {
                        "inf": [
                            {
                                "label": "інфінітив",
                                "obligation": "required",
                                "form_state": "attested",
                                "forms": [
                                    {
                                        "origin": "vesum",
                                        "plain": "бачити",
                                        "vesum_form_id": 310349,
                                        "stress": {
                                            "state": "marked",
                                            "readings": [{"reading": "ба́чити", "evidence": ["ulif_forms:252896"]}],
                                        },
                                    }
                                ],
                            }
                        ]
                    },
                }
            ],
        },
        "publication": {"status": "ready", "blockers": [], "holds": [], "notices": []},
        "views": {
            "a1": {
                "lesson": 25,
                "sense_id": "s2",
                "decision": {
                    "source_file": f"{EXEMPLAR_CARD_ID}.json",
                    "picked_by": {"model": "claude-opus-5-5", "family": "anthropic", "task": "wc-v9-next"},
                    "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "wc-v9-next-readm-sol"},
                },
            }
        },
    }


@pytest.mark.data_tier("sources", "vesum")
def test_exemplar_card_rebuilds_from_main_and_matches_committed_site_cards(tmp_path: Path) -> None:
    """Defect class: main cannot rebuild the finished exemplar A1 card from committed inputs alone,
    or the committed exemplar drifts from the live VESUM/ULIF/Sources rebuild."""
    with ExitStack() as stack:
        readers = SourceReaders(ROOT, stack)
        doc = site_export.export_site_cards(
            ROOT, readers, out_path=tmp_path / "site-cards.json", words=[EXEMPLAR_HEADWORD]
        )

    assert doc["schema"] == site_export.SITE_CARDS_SCHEMA
    assert [card["card_id"] for card in doc["cards"]] == [EXEMPLAR_CARD_ID]
    card = doc["cards"][0]
    assert card["slug"] == EXEMPLAR_HEADWORD
    assert card["display_headword"] == "ба́чити"
    assert card["meaning"]["source"]["table"] == "sum20_mirror_articles"
    assert card["meaning"]["source"]["label"] == "СУМ-20 (дзеркало)"
    assert card["examples"][0]["text"] == "Я його у вікно бачила."

    site_doc = json.loads(SITE_CARDS_PATH.read_text(encoding="utf-8"))
    assert card == next(card for card in site_doc["cards"] if card["card_id"] == EXEMPLAR_CARD_ID)


@pytest.mark.data_tier("sources", "vesum")
@pytest.mark.parametrize(
    "tamper_name",
    [
        "definition_digest_drift",
        "meaning_form_link_drift",
        "example_value_digest_drift",
        "same_family_approval",
    ],
)
def test_exemplar_rebuild_fails_when_decision_source_binding_breaks(tmp_path: Path, tamper_name: str) -> None:
    """Defect class: builder accepts a committed decision record whose source digest or independent
    cross-family approval was tampered with or went stale."""
    tampered_dir = tmp_path / "decisions"
    tampered_dir.mkdir()
    doc = json.loads(EXEMPLAR_DECISION_PATH.read_text(encoding="utf-8"))
    entry = doc["cards"][EXEMPLAR_CARD_ID]

    if tamper_name == "definition_digest_drift":
        entry["definition_sha256"] = "0" * 64
    elif tamper_name == "meaning_form_link_drift":
        entry["meaning_form_link_sha256"] = "0" * 64
    elif tamper_name == "example_value_digest_drift":
        entry["examples"][0]["value_sha256"] = "0" * 64
    elif tamper_name == "same_family_approval":
        entry["approved_by"] = copy.deepcopy(entry["picked_by"])

    (tampered_dir / f"{EXEMPLAR_CARD_ID}.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    with ExitStack() as stack:
        readers = SourceReaders(ROOT, stack)
        with pytest.raises(Refusal, match="decided_card_not_finished"):
            site_export.export_site_cards(
                ROOT,
                readers,
                out_path=tmp_path / "site-cards.json",
                decisions_dir=tampered_dir,
            )


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        ("drop_meaning_source_table", "meaning_source_missing"),
        ("drop_meaning_locator", "meaning_locator_missing"),
        ("drop_sense_identity", "sense_identity_missing"),
        ("drop_approved_sense", "meaning_sense_missing"),
        ("drop_examples", "example_source_missing"),
        ("drop_example_passage_sha", "example_provenance_missing"),
        ("drop_example_review_approve", "example_review_missing"),
        ("drop_headword_stress_evidence", "headword_stress_source_missing"),
        ("drop_vesum_entries", "vesum_source_missing"),
        ("drop_ulif_entries", "ulif_source_missing"),
        ("drop_form_vesum_id", "forms_source_missing"),
        ("drop_form_stress_evidence", "form_stress_source_missing"),
        ("same_family_decision", "decision_provenance_missing"),
        ("unprojected_cross_reference", "cross_reference_sense_not_projected"),
    ],
)
def test_validate_finished_card_sources_refuses_loss_of_any_source(mutation: str, expected_reason: str) -> None:
    """Defect class: site card exporter silently emits a card after any field (meaning, sense identity,
    example, stress, VESUM forms, ULIF identity, or cross-family decision) loses its verified source."""
    record = _valid_word_card_v3()
    site_export.validate_finished_card_sources(record)

    if mutation == "drop_meaning_source_table":
        record["identity"]["dictionary"]["source"] = "unsourced"
    elif mutation == "drop_meaning_locator":
        record["senses"][0]["definition_locator"] = ""
    elif mutation == "drop_sense_identity":
        record["senses"][0].pop("lasting", None)
    elif mutation == "drop_approved_sense":
        record["views"]["a1"]["sense_id"] = None
    elif mutation == "drop_examples":
        record["examples"] = []
    elif mutation == "drop_example_passage_sha":
        record["examples"][0]["passage"]["chunk_sha256"] = ""
    elif mutation == "drop_example_review_approve":
        record["examples"][0]["review"]["verdict"] = "PENDING"
    elif mutation == "drop_headword_stress_evidence":
        record["stress"]["readings"][0]["evidence"] = []
    elif mutation == "drop_vesum_entries":
        record["identity"]["vesum_entry_ids"] = []
    elif mutation == "drop_ulif_entries":
        record["identity"]["ulif"] = {}
    elif mutation == "drop_form_vesum_id":
        record["paradigm"]["own_columns"][0]["sections"]["inf"][0]["forms"][0]["vesum_form_id"] = None
    elif mutation == "drop_form_stress_evidence":
        record["paradigm"]["own_columns"][0]["sections"]["inf"][0]["forms"][0]["stress"]["readings"][0]["evidence"] = []
    elif mutation == "same_family_decision":
        record["views"]["a1"]["decision"]["approved_by"] = copy.deepcopy(record["views"]["a1"]["decision"]["picked_by"])
    elif mutation == "unprojected_cross_reference":
        record["senses"][0]["cross_reference"] = {"status": "resolved", "target": "інший", "definition": "Тлумачення."}

    with pytest.raises(Refusal, match=expected_reason):
        site_export.validate_finished_card_sources(record)


def test_site_export_refuses_word_filter_without_explicit_out() -> None:
    """Defect class: `site-export --word` without `--out` overwrites the full committed site card file
    with a filtered subset or reports false drift under `--check`."""
    with pytest.raises(Refusal, match="site_export_word_filter_requires_out"):
        site_export.export_site_cards(ROOT, readers=None, words=[EXEMPLAR_HEADWORD])
    with pytest.raises(Refusal, match="site_export_word_filter_requires_out"):
        site_export.export_site_cards(
            ROOT, readers=None, out_path=SITE_CARDS_PATH, words=[EXEMPLAR_HEADWORD], check=True
        )


def test_committed_exemplar_decision_and_site_card_stay_bound() -> None:
    """Defect class: committed site-cards.json diverges from its committed decision record
    file digest, sense choice, example passage digest, or cross-family attribution."""
    decision_bytes = EXEMPLAR_DECISION_PATH.read_bytes()
    decision_sha = hashlib.sha256(decision_bytes).hexdigest()
    decision_doc = json.loads(decision_bytes.decode("utf-8"))
    site_doc = json.loads(SITE_CARDS_PATH.read_text(encoding="utf-8"))

    assert decision_doc["schema"] == decisions.SCHEMA
    assert site_doc["schema"] == site_export.SITE_CARDS_SCHEMA
    assert site_doc["decisions_dir"] == decisions.DECISIONS_DIR
    assert EXEMPLAR_CARD_ID in decision_doc["cards"]

    dec = decision_doc["cards"][EXEMPLAR_CARD_ID]
    card = next(c for c in site_doc["cards"] if c["card_id"] == EXEMPLAR_CARD_ID)

    assert card["provenance"]["decision"]["file_sha256"] == decision_sha
    assert card["provenance"]["decision"]["picked_by"] == dec["picked_by"]
    assert card["provenance"]["decision"]["approved_by"] == dec["approved_by"]
    assert (
        card["provenance"]["decision"]["picked_by"]["family"] != card["provenance"]["decision"]["approved_by"]["family"]
    )
    assert card["meaning"]["sense_id"] == dec["sense_id"]
    assert card["meaning"]["canonical_sense_id"] == "ws_5v0mwxs1yer7"
    assert card["meaning"]["sense_identity"]["sense_id"] == "ws_5v0mwxs1yer7"
    assert card["meaning"]["sense_identity"]["locator"] == card["meaning"]["definition_locator"]
    assert card["meaning"]["definition_sha256"] == dec["definition_sha256"]
    assert card["provenance"]["meaning_form_link_sha256"] == dec["meaning_form_link_sha256"]
    assert card["examples"][0]["text"] == dec["examples"][0]["text"]
    assert card["examples"][0]["canonical_sense_id"] == "ws_5v0mwxs1yer7"
    assert card["examples"][0]["sense_identity"] == card["meaning"]["sense_identity"]
    assert card["examples"][0]["passage"]["chunk_sha256"] == dec["examples"][0]["passage"]["chunk_sha256"]
