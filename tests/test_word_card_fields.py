"""Contract tests for the reusable, pre-admission field inventory."""

import json
from pathlib import Path

import pytest

from scripts.atlas import word_card_resolver as resolver
from tests.test_word_card_resolver import assertion

EXAMPLES = Path(__file__).resolve().parents[1] / "docs/atlas/word-cards/examples"


def card_with(*claims):
    return {"card_id": "wc_x", "key_at_creation": {"pos": "noun"}, "links": [],
            "senses": [{"sense_id": "ws_x", "state": "active"}], "assertions": list(claims),
            "build": {"inputs": {"S": {"consumed": {"content_sha256": "a" * 64}}}}}


def outcomes(card, field, ledger=None):
    resolver._recompute(card, ledger=ledger or {"fields": {}})
    return [row for row in card["field_outcomes"] if row["field"] == field]


def test_no_evidence_requires_all_negative_lookup_receipts():
    sources = {key: {"has": False, "used": False, "reason": "source_absent"}
               for key in ("sum20", "sum20_slovnyk_mirror", "vts_busel_slovnyk_me")}
    ledger = {"fields": {"definition_uk": {"disposition": "source_absent", "sources": sources}}}
    card = card_with()
    assert outcomes(card, "definition_uk", ledger)[0]["reason"] == "no_evidence"
    del sources["sum20"]
    assert outcomes(card, "definition_uk", ledger)[0]["reason"] == "extraction_not_finished"
    card["field_outcomes"][0]["reason"] = "no_evidence"
    assert all(r.get("reason") != "no_evidence" for r in resolver.public_projection(card)["field_outcomes"])


def test_parallel_definitions_keep_both_citations():
    claims = [assertion(source, source, 1, "definition_uk", source, "ws_x", "sense") for source in ("a", "b")]
    row, = outcomes(card_with(*claims), "definition_uk")
    assert row["subject"] == "ws_x" and "reason" not in row
    assert set(row["evidence_refs"]) == {a["assertion_id"] for a in claims}


def test_declared_stress_variant_is_populated():
    card = card_with(assertion("a", "A", 1, "stress", "x|y"), assertion("b", "B", 1, "stress", "x"))
    row, = outcomes(card, "stress")
    assert "reason" not in row and len(row["evidence_refs"]) == 2
    assert card["fields"]["stress"]["state"] == "variant"


def test_conflict_and_held_slot_do_not_hide_a_supported_slot():
    card = card_with(assertion("a", "A", 1, "paradigm", "one=x"), assertion("b", "B", 1, "paradigm", "one=y"),
                     assertion("a", "A", 1, "paradigm", "two=z"))
    ledger = {"fields": {}, "held": [{"kind": "paradigm_slot", "slot": "three"}]}
    rows = {r["slot"]: r for r in outcomes(card, "paradigm", ledger)}
    assert rows["one"]["reason"] == "sources_disagree"
    assert rows["three"]["reason"] == "extraction_not_finished"
    assert rows["two"]["evidence_refs"] == [card["assertions"][2]["assertion_id"]]


@pytest.mark.parametrize(("example", "field"), [
    ("kliuch-1", "spelling"), ("vybihaty-imperf", "aspect_pair"), ("zamok-castle", "homograph_of"),
])
def test_legacy_report_prints_all_groups_with_cited_values_or_reasons(example, field, capsys):
    from scripts.atlas.word_card_fields import main

    assert main([str(EXAMPLES / f"{example}.json")]) == 0
    report = json.loads(capsys.readouterr().out)
    assert len(report) == 27
    assert all(rows and all(bool(r.get("values")) != bool(r.get("reason")) for r in rows) for rows in report.values())
    assert any(source["source_id"] and source["locator"] and value["value"]
               for row in report[field] for value in row["values"] for source in value.get("sources", [value]))
    assert report["excluded"][0]["reason"] == "does_not_apply"
