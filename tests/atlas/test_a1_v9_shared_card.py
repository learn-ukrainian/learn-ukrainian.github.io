"""Contract tests for A1 v9 to shared word-card v1 conversion (#15285, PR 2).

Each test targets a specific defect class: schema violation, silent data loss on A1-to-shared
conversion, missing 27-field outcome accounting, page-value parity drift, or acceptance of
unsourced values / local sense numbers / missing field outcomes.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from scripts.atlas import word_card_fields as fields_mod
from scripts.atlas.a1_v9 import shared_card as sc
from scripts.atlas.a1_v9 import site_export
from scripts.atlas.a1_v9.sources import Refusal, text_sha256

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = Draft202012Validator(json.loads((ROOT / "schemas/word-card-v1.schema.json").read_text(encoding="utf-8")))
WS1, WS2 = "ws_23456789abcd", "ws_23456789abce"
WC1, WC2 = "wc_23456789abcd", "wc_23456789abce"
DEC_SHA = "b" * 64


def _base_record(**overrides: Any) -> dict[str, Any]:
    """Minimal valid finished noun `word-card.v3` fixture with full source provenance."""
    definition, ex_text = "Велика водна поверхня.", "Я люблю море."
    rec: dict[str, Any] = {
        "schema": "word-card.v3", "card_id": WC1, "word_id": "W-1", "headword": "море", "homonym": None,
        "stress": {"state": "marked", "readings": [{"reading": "мо́ре", "evidence": ["ulif_forms:101"]}]},
        "grammar": {"pos": "noun", "pos_label": "іменник", "stored_pos": "noun", "gender": "середній рід", "gender_label": "середній рід", "number": None, "animacy": "неістота"},
        "identity": {
            "vesum_entry_ids": [10], "vesum_citation": [1001, "noun:inanim:n:v_naz"],
            "ulif": {"state": "bound", "ulif_entry_id": 20, "headword": "мо́ре", "label": "іменник середнього роду", "sha256": "a" * 64},
            "dictionary": {"source": "sum20_articles", "id": 55, "sha256": "c" * 64, "partition": "article", "redirect": None},
        },
        "dictionary_header": {
            "text": "МО́РЕ, я, с., діал.", "locator": "sum20_articles:55 [0:19]",
            "government": [{"frame": "чого", "reading": None, "locator": "sum20_articles:55 [12:16]"}],
            "labels": [{"label": "діал.", "locator": "sum20_articles:55 [14:19]"}], "singular_only": [],
        },
        "senses": [
            {
                "sense_id": "s1", "number": 1, "definition": definition, "definition_locator": "sum20_articles:55 [20:42]",
                "qualifier": "чого, перен., діал.", "qualifier_locator": "sum20_articles:55 [18:36]",
                "government": [{"frame": "чого", "reading": None, "locator": "sum20_articles:55 [18:22]"}],
                "singular_only": ["sum20_articles:55 [18:28]"], "plural_only": [], "illustrations": ["sum20_articles:55 [43:60]"],
                "lasting": {"sense_id": WS1, "reason": None, "parent_sense_id": None, "locator": "sum20_articles:55 [20:42]", "definition_sha256": text_sha256(definition)},
            },
            {
                "sense_id": "s2", "number": 2, "definition": "Зменш.-пестл. до дід 1.", "definition_locator": "sum20_articles:55 [70:93]",
                "qualifier": "архт.", "qualifier_locator": "sum20_articles:55 [64:69]",
                "government": [], "singular_only": [], "plural_only": [], "illustrations": [],
                "cross_reference": {"status": "resolved", "target": "дід", "sense_number": 1, "definition": "Батько батька або матері.", "definition_locator": "sum20_articles:99 [10:35]", "definition_sha256": text_sha256("Батько батька або матері."), "source": "sum20_articles", "id": 99},
                "lasting": {"sense_id": WS2, "reason": None, "parent_sense_id": None, "locator": "sum20_articles:55 [70:93]", "definition_sha256": text_sha256("Зменш.-пестл. до дід 1.")},
            },
        ],
        "aspect_partners": [],
        "paradigm": {
            "profile": "nominal", "number": "ulif_no_plural", "plural_note": "УМІФ не подає форм множини",
            "unshown_plural": [{"case": "v_naz", "plain": "моря", "vesum_form_id": 1009, "tags": "noun:inanim:p:v_naz", "source": "vesum"}],
            "table": {
                "columns": [{"key": "s", "label": "однина"}],
                "cells": {
                    "s": [
                        {
                            "slot": "s:v_naz", "label": "Називний", "obligation": "required", "form_state": "attested", "stress_state": "marked",
                            "forms": [{"plain": "море", "origin": "vesum", "vesum_form_id": 1001, "tags": "noun:inanim:n:v_naz", "condition": None, "stress": {"state": "marked", "readings": [{"reading": "мо́ре", "evidence": ["ulif_forms:101"]}]}}],
                            "unshown_ulif_forms": [{"plain": "морьо", "origin": "ulif", "ulif_form_id": 202, "note": "vesum_subst", "tags": "n:v_naz", "stress": {"state": "marked", "readings": [{"reading": "мо́рьо", "evidence": ["ulif_forms:202"]}]}}],
                        },
                        {"slot": "s:v_kly", "label": "Кличний", "obligation": "optional", "form_state": "unresolved:omitted", "stress_state": None, "forms": []},
                    ]
                },
            },
        },
        "restrictions": [{"kind": "singularia_tantum", "sense_id": "s1", "evidence": ["sum20_articles:55 [18:28]"]}],
        "withheld": [{"plain": "морце", "tags": "noun:inanim:n:v_naz:rare", "vesum_form_id": 1010, "reason": "vesum_rare"}],
        "omitted_variants": [{"plain": "морі", "slot": "s:v_mis", "vesum_form_id": 1011, "reason": "omitted_unverified_variant", "stress": "unresolved:ulif_slot_omitted"}],
        "examples": [
            {"state": "admitted", "sense_id": "s1", "text": ex_text, "attribution": "Підручник, 2 клас", "value_sha256": "d" * 64, "passage": {"table": "textbooks", "id": 42, "chunk_id": "c1", "source_file": "2-klas-ukrmova-2025", "span": [0, len(ex_text)], "chunk_sha256": "e" * 64}, "review": {"id": "rev-1", "reviewer_model": "gpt-6.2-sol", "verdict": "APPROVE"}},
            {"state": "pending_admission", "sense_id": "s1", "text": "Море шумить.", "reason": "sentence_too_short", "passage": {"table": "textbooks", "id": 43, "span": [0, 12], "chunk_sha256": "f" * 64}, "review": {"state": "pending_admission", "reason": "sentence_too_short"}},
        ],
        "meaning_form_link_sha256": "1" * 64,
        "views": {"a1": {"sense_id": "s1", "lesson": 7, "decision": {"source_file": "2026-12-16-approve-1.json", "picked_by": {"model": "gemini-4-neon-high", "family": "google"}, "approved_by": {"model": "gpt-6.2-sol", "family": "openai"}}}},
        "publication": {"status": "ready", "blockers": [], "blocked_cells": [], "holds": [], "notices": []},
    }
    rec.update(overrides)
    return rec


def test_noun_preserves_all_evidence_without_dropping_labels_government_unshown_or_waiting_idioms() -> None:
    """Defect class: silent loss of qualifiers, government, dialect labels, unshown/withheld forms, or waiting idioms."""
    idioms = {
        "build_sha256": "9" * 64,
        "placed": [{"key": "abc123", "entry": "море#1", "source": "ulif", "articles": [], "marks": [], "variants": []}],
        "waiting": [{"entry": "море#1", "idiom_key": "море по коліна", "display_name": "мо́ре по колі́на", "source": "frazeolohichnyi_2003", "wait_reason": "several_entries"}],
    }
    card = sc.to_shared_card(_base_record(), idioms=idioms, decision_file_sha256=DEC_SHA)
    assert list(SCHEMA.iter_errors(card)) == []
    by_field: dict[str, list[dict[str, Any]]] = {}
    for a in card["assertions"]:
        by_field.setdefault(a["field"], []).append(a)
    assert {a["subject"]["kind"] for a in by_field["government"]} == {"card", "sense"}
    assert all(a["locator"].startswith("sum20_articles:55 [") for a in by_field["government"])
    assert {a["subject"]["kind"] for a in by_field["regional"]} == {"card", "sense"}
    assert any("архт." in a["value"] for a in by_field["style"])
    assert by_field["diminutives"][0]["value"]["target"] == "дід"
    nonvoting_notes = {a.get("mapping", {}).get("note", "") for a in card["assertions"] if a.get("mapping")}
    assert {"unshown_plural:ulif_no_plural", "unshown_ulif:vesum_subst", "vesum_rare", "omitted_unverified_variant", "candidate:sentence_too_short", "idiom_waiting:several_entries"} <= nonvoting_notes
    empty_slot = next(r for r in card["field_outcomes"] if r.get("slot") == "s:v_kly")
    assert empty_slot["reason"] == "extraction_not_finished" and "slot_reason:s:v_kly:unresolved:omitted" in empty_slot["evidence_refs"]
    assert by_field["gender"][0]["value"]["code"] == "n"
    assert by_field["grammar"][0]["value"]["paradigm_number"] == "ulif_no_plural"
    assert by_field["grammar"][0]["value"]["restrictions"][0]["kind"] == "singularia_tantum"


def test_verb_pair_synthesized_components_structural_absence_and_partner_evidence() -> None:
    """Defect class: loss of aspect partner evidence, synthesized form components, or structural slot absence."""
    rec = _base_record(
        card_id=WC1, headword="прилетіти",
        grammar={"pos": "verb", "pos_label": "дієслово", "stored_pos": "verb", "aspect": "perf", "aspect_label": "доконаний вид", "conjugation": ["II дієвідміна"], "reflexive": None},
        aspect_partners=[
            {"lemma": "прилітати", "aspect": "imperf", "evidence": "sum20_mirror_articles:101 [10:39]", "vesum_entry_ids": [99], "state": "bound", "card_id": WC2, "anna_500_cross_check": []},
            {"lemma": "літати", "aspect": "imperf", "evidence": None, "vesum_entry_ids": [], "state": "held:aspect_pair_unreviewed", "card_id": None, "anna_500_cross_check": [12]},
        ],
        paradigm={
            "profile": "verb_paired",
            "own_columns": [{
                "aspect": "perf", "lemma": "прилетіти", "vesum_entry_id": 10, "conjugation": "II дієвідміна",
                "sections": {
                    "inf": [{"slot": "inf", "label": "інфінітив", "obligation": "required", "form_state": "attested", "stress_state": "marked", "forms": [{"plain": "прилетіти", "origin": "vesum", "vesum_form_id": 500, "tags": "verb:perf:inf", "condition": None, "stress": {"state": "marked", "readings": [{"reading": "прилеті́ти", "evidence": ["ulif_forms:500"]}]}}]}],
                    "pres": [{"slot": "pres:s:1", "label": "я", "obligation": "required", "form_state": "structurally_absent:aspect_ineligible", "stress_state": None, "forms": []}],
                },
            }],
            "partner_columns": [{
                "aspect": "imperf", "lemma": "прилітати", "vesum_entry_id": 99, "conjugation": "I дієвідміна",
                "sections": {
                    "futr_analytic": [{"slot": "futr_analytic:s:1", "label": "я", "obligation": "required", "form_state": "synthesized", "stress_state": "marked", "forms": [{"plain": "буду прилітати", "origin": "synthesized", "vesum_form_id": None, "rule": "pravopys_2019_115_8_1a", "condition": None, "components": ["буду", "прилітати"], "stress": {"state": "marked", "readings": [{"reading": "бу́ду приліта́ти", "evidence": ["ulif_forms:1", "ulif_forms:2"]}]}}]}],
                },
            }],
        },
    )
    card = sc.to_shared_card(rec, decision_file_sha256=DEC_SHA)
    assert list(SCHEMA.iter_errors(card)) == []
    assert any(link["type"] == "aspect_pair" and link["state"] == "active" for link in card["links"])
    ap_asserts = [a for a in card["assertions"] if a["field"] == "aspect_pair"]
    assert len(ap_asserts) == 2 and any(a.get("mapping", {}).get("confidence") == "unresolved" for a in ap_asserts)
    synth = next(a for a in card["assertions"] if a["field"] == "paradigm" and a["value"]["slot"] == "imperf:futr_analytic:s:1")
    assert synth["producer"]["method"] == "rule" and synth["value"]["forms"][0]["components"] == ["буду", "прилітати"]
    absent = next(r for r in card["field_outcomes"] if r.get("slot") == "perf:pres:s:1")
    assert absent["reason"] == "does_not_apply" and "slot_reason:perf:pres:s:1:structurally_absent:aspect_ineligible" in absent["evidence_refs"]


def test_source_disagreement_on_form_homograph_links_and_complete_vs_incomplete_dictionary_search() -> None:
    """Defect class: masking source disagreements, dropping homograph links, or misclassifying unsearched dicts as no_evidence."""
    rec_a = _base_record(card_id=WC1, headword="цей")
    rec_a["paradigm"]["table"]["cells"]["s"][0]["forms"][0]["stress"]["source_disagreement"] = {
        "norm": "pravopys_2019_111", "norm_reading": "цьо́му", "ulif_readings": ["цьому́"], "ulif_evidence": ["ulif_forms:999"],
    }
    rec_b = _base_record(
        card_id=WC2, headword="цей", senses=[], examples=[], views={"a1": {"sense_id": None}},
        identity={"vesum_entry_ids": [11], "vesum_citation": [1002, "noun:inanim:m:v_naz"], "ulif": {"state": "unresolved:ulif_entry_missing"}, "dictionary": {"source": None, "id": None}},
        publication={"status": "held", "blockers": [], "blocked_cells": [], "holds": ["held:dictionary_entry_missing"], "notices": []},
    )
    rec_c = copy.deepcopy(rec_b)
    rec_c["card_id"], rec_c["headword"] = "wc_23456789abcf", "інше"
    rec_c["publication"]["holds"] = ["held:dictionary_homonym_unbound"]

    cards = sc.convert_build([rec_a, rec_b, rec_c])
    assert all(list(SCHEMA.iter_errors(c)) == [] for c in cards)
    slot_row = next(r for r in cards[0]["field_outcomes"] if r.get("slot") == "s:v_naz")
    assert slot_row["reason"] == "sources_disagree" and len(slot_row["evidence_refs"]) == 2
    assert all(any(link["type"] == "homograph_of" and link["state"] == "active" for link in c["links"]) for c in cards[:2])
    assert next(r for r in cards[1]["field_outcomes"] if r["field"] == "definition_uk")["reason"] == "no_evidence"
    assert next(r for r in cards[2]["field_outcomes"] if r["field"] == "definition_uk")["reason"] == "extraction_not_finished"
    cov = sc.coverage_table(cards)
    assert set(cov) == set(fields_mod.FIELD_GROUPS) and all(sum(row.values()) == len(cards) for row in cov.values())


def test_page_value_parity_matches_site_export_and_marks_lesson_policy_excluded() -> None:
    """Defect class: shared-card projection dropping values currently exported by site_export.py (AC-02)."""
    rec = _base_record()
    exported = site_export.project_site_card(rec, decision_file_sha256=DEC_SHA)
    shared = sc.to_shared_card(rec, decision_file_sha256=DEC_SHA)
    assert sc.compare_with_site_export([shared], {"cards": [exported]}) == {
        "compared": 1, "diff_count": 0, "diffs": [], "policy_excluded_count": 1,
    }


def test_opposite_cases_refuse_unsourced_value_local_sense_id_and_missing_outcome(tmp_path: Path) -> None:
    """Defect class: accepting a value without source, a local sense id as lasting, a field without outcome, or malformed JSON CLI input (AC-04)."""
    bad_stress = _base_record()
    bad_stress["stress"] = {"state": "marked", "readings": [{"reading": "мо́ре", "evidence": []}]}
    with pytest.raises(Refusal, match="value_without_source:stress"):
        sc.to_shared_card(bad_stress)
    bad_def = _base_record()
    bad_def["senses"][0]["definition_locator"] = ""
    with pytest.raises(Refusal, match="value_without_source:definition_uk"):
        sc.to_shared_card(bad_def)
    bad_form = _base_record()
    bad_form["paradigm"]["table"]["cells"]["s"][0]["forms"][0]["vesum_form_id"] = None
    with pytest.raises(Refusal, match="value_without_source:paradigm"):
        sc.to_shared_card(bad_form)
    bad_sense = _base_record()
    bad_sense["senses"][1]["lasting"]["sense_id"] = "s2"
    with pytest.raises(Refusal, match="local_sense_id_as_lasting"):
        sc.to_shared_card(bad_sense)
    with pytest.raises(Refusal, match="local_sense_id_as_lasting"):
        sc.to_shared_card(_base_record(), sense_ids={"s2": "s2"})
    good = sc.to_shared_card(_base_record(), decision_file_sha256=DEC_SHA)
    missing_group = copy.deepcopy(good)
    missing_group["field_outcomes"] = [r for r in missing_group["field_outcomes"] if r["field"] != "etymology"]
    with pytest.raises(Refusal, match="field_without_outcome:etymology"):
        sc.validate_outcomes(missing_group)
    blank_row = copy.deepcopy(good)
    blank_row["field_outcomes"][0] = {"subject": WC1, "field": "spelling", "evidence_refs": []}
    with pytest.raises(Refusal, match="field_without_outcome:no_evidence_refs"):
        sc.validate_outcomes(blank_row)
    (tmp_path / "cards.jsonl").write_text("[1, 2, 3]\n", encoding="utf-8")
    assert sc.main(["--build", str(tmp_path)]) == 2
    assert sc.main(["--build", str(tmp_path / "missing")]) == 2
