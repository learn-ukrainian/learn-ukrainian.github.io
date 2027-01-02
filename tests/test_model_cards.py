"""Contract and defect-catching tests for the ten model word cards (#14568)."""

from __future__ import annotations

import copy
import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

from scripts.atlas import model_cards as mc
from scripts.atlas.model_cards_page import render_page


def _make_mini_stores(tmp_path: Path) -> tuple[sqlite3.Connection, sqlite3.Connection]:
    src = sqlite3.connect(":memory:")
    src.execute("CREATE TABLE ulif_forms (id INT, entry_id INT, form_unstressed TEXT, form_stressed TEXT)")
    src.execute("CREATE TABLE sum20_mirror_articles (id INT, article_text TEXT)")
    src.execute("CREATE TABLE pravopys_paragraphs (number TEXT, text_normalized TEXT)")
    src.execute("CREATE TABLE textbooks (id INT, text TEXT)")
    src.executemany(
        "INSERT INTO ulif_forms VALUES (?,?,?,?)",
        [
            (1, 30318, "буду", "бу́ду"),
            (10, 100, "писати", "писа́ти"),
            (11, 100, "пишу", "пишу́"),
            (12, 101, "хвалити", "хвали́ти"),
            (13, 102, "величенький", "величе́нький"),
            (14, 103, "величезний", "величе́зний"),
            (15, 104, "роки", "ро́ки́"),
            (16, 105, "один", "оди́н"),
            (17, 105, "одного", "одного́"),
        ],
    )
    src.execute("INSERT INTO sum20_mirror_articles VALUES (85858, 'ПИСА́ТИ. 1. Зображувати графічні знаки. Писати текст.')")
    src.execute("INSERT INTO sum20_mirror_articles VALUES (81714, 'ПЕРЕД (ПЕ́РЕДІ, ПЕ́РЕДО), прийм.')")
    src.execute("INSERT INTO pravopys_paragraphs VALUES ('44', 'Частки пишемо окремо.')")
    src.execute("INSERT INTO pravopys_paragraphs VALUES ('105', 'У займенниках оди́н до о́дного наголос на першому складі.')")
    src.execute("INSERT INTO textbooks VALUES (1, 'Ти пишеш слова ручкою.')")

    ves = sqlite3.connect(":memory:")
    ves.execute("CREATE TABLE forms_all (id INT, word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)")
    ves.executemany(
        "INSERT INTO forms_all VALUES (?,?,?,?,?)",
        [
            (100, "писати", "писати", "verb", "verb:imperf:inf"),
            (101, "пишу", "писати", "verb", "verb:imperf:pres:s:1"),
            (102, "буду", "бути", "verb", "verb:imperf:futr:s:1"),
            (200, "перед", "перед", "noun", "noun:inanim:m:v_naz"),
            (201, "перед", "перед", "prep", "prep"),
            (202, "переді", "переді", "prep", "prep"),
        ],
    )
    return src, ves


def test_registry_data_and_rendered_html_satisfy_ac03_ac04_ac05(tmp_path: Path) -> None:
    """Defect class: missing POS/field, stale open.tsv, duplicate label, English/CEFR/folding/internal jargon."""
    data = json.loads(mc.DEFAULT_CARDS.read_text(encoding="utf-8"))
    html = render_page(data)
    res = mc.verify_completeness_and_labels(data, mc.DEFAULT_LABELS, mc.DEFAULT_OPEN, html)
    assert res["errors"] == [], res["errors"]
    assert res["label_count"] >= 60
    assert res["html"]["external_refs"] == 0
    assert res["html"]["details_tags"] == 0
    assert res["html"]["cefr_hits"] == []
    assert res["html"]["exception_hits"] == []
    assert res["html"]["english_hits"] == []
    assert res["html"]["internal_hits"] == []
    assert res["html"]["monosyllable_stress_hits"] == []
    assert res["html"]["size_bytes"] <= 6 * 1024 * 1024
    # AC-06: verb card carries Anna comparison; cross-references rendered for pointers
    verb = next(c for c in data["cards"] if c["pos"] == "дієслово")
    assert verb["display_headword"] == "писа́ти | написа́ти"
    assert len(verb["anna_comparison"]["groups"]) == 3
    assert "поганий, знач. 3:" in html and "одинак, знач. 1:" in html


def test_ac01_rejects_unattested_form_and_wrong_stress(tmp_path: Path) -> None:
    """Defect class: fabricated inflection form or wrong stress slips past ULIF/VESUM check."""
    src, ves = _make_mini_stores(tmp_path)
    good: dict[str, Any] = {
        "cards": [{
            "id": "pysaty", "pos": "дієслово",
            "headword_forms": [{"plain": "писати", "stressed": "писа́ти", "origin": "vesum", "vesum_form_id": 100, "ulif_form_ids": [10]}],
            "tables": [{"caption": "Теперішній час", "rows": [{"label": "я", "cells": [{"forms": [
                {"plain": "пишу", "stressed": "пишу́", "origin": "vesum", "vesum_form_id": 101, "ulif_form_ids": [11]},
                {"plain": "буду писати", "stressed": "бу́ду писа́ти", "origin": "synthesized"},
            ]}]}]}],
        }],
    }
    assert mc.verify_forms_and_stresses(good, src, ves)["different"] == 0

    # Wrong POS VESUM ID (noun row cited for prep card) must fail AC-01
    bad_pos: dict[str, Any] = {"cards": [{"id": "pered", "pos": "прийменник", "headword_forms": [{"plain": "перед", "stressed": "пе́ред", "origin": "vesum", "vesum_form_id": 200, "ulif_form_ids": []}]}]}
    assert mc.verify_forms_and_stresses(bad_pos, src, ves)["different"] == 1

    # Wrong fallback stress (переді́ instead of пе́реді in mirror article) must fail AC-01
    bad_fb: dict[str, Any] = {"cards": [{"id": "pered", "pos": "прийменник", "headword_forms": [{"plain": "перед", "stressed": "пе́ред", "origin": "vesum", "vesum_form_id": 201, "ulif_form_ids": []}], "variants": [{"plain": "переді", "stressed": "переді́", "origin": "vesum", "vesum_form_id": 202, "ulif_form_ids": [], "stress_source": "sum20_mirror_articles:81714"}]}]}
    assert mc.verify_forms_and_stresses(bad_fb, src, ves)["different"] == 1
    good_fb = copy.deepcopy(bad_fb)
    good_fb["cards"][0]["variants"][0]["stressed"] = "пе́реді"
    assert mc.verify_forms_and_stresses(good_fb, src, ves)["different"] == 0

    # Wrong stress WITH original ulif_form_ids intact must still fail AC-01
    bad_stress = copy.deepcopy(good)
    bad_stress["cards"][0]["tables"][0]["rows"][0]["cells"][0]["forms"][0]["stressed"] = "пи́шу"
    res_stress = mc.verify_forms_and_stresses(bad_stress, src, ves)
    assert res_stress["different"] == 1
    assert "ulif_stress_mismatch" in res_stress["errors"][0]["reason"]

    # Missing stress on polysyllabic form WITH original ulif_form_ids intact must fail AC-01
    missing_stress = copy.deepcopy(good)
    missing_stress["cards"][0]["headword_forms"][0]["stressed"] = "писати"
    res_miss = mc.verify_forms_and_stresses(missing_stress, src, ves)
    assert res_miss["different"] == 1

    bad_form = copy.deepcopy(good)
    bad_form["cards"][0]["headword_forms"][0]["plain"] = "писатии"
    res_form = mc.verify_forms_and_stresses(bad_form, src, ves)
    assert res_form["different"] >= 1

    # Wrong stress inside a rendered usage mark (хва́лити instead of ULIF хвали́ти) must fail AC-01
    bad_mark = copy.deepcopy(good)
    bad_mark["cards"][0]["extra_idioms"] = [{"note": "зі словами «хва́лити» тощо"}]
    assert mc.verify_forms_and_stresses(bad_mark, src, ves)["different"] == 1
    bad_mark["cards"][0]["extra_idioms"][0]["note"] = "зі словами «хвали́ти» тощо"
    assert mc.verify_forms_and_stresses(bad_mark, src, ves)["different"] == 0


def test_ac02_rejects_fabricated_definition_and_missing_qualifier(tmp_path: Path) -> None:
    """Defect class: invented Ukrainian sentence/definition or dropped dictionary usage mark."""
    src, _ = _make_mini_stores(tmp_path)
    built = tmp_path / "built.jsonl"
    built.write_text(
        json.dumps({"headword": "писати", "senses": [{"sense_id": "s1", "qualifier": "перен.", "plural_only": True, "qualifier_locator": "sum20_mirror_articles:85858 [0:6]"}]}, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    good: dict[str, Any] = {
        "cards": [{
            "id": "pysaty",
            "headword_forms": [{"plain": "писати"}],
            "senses": [{
                "number": "1", "sense_id": "s1", "marks": ["переносно", "тільки в множині"],
                "definition": "Зображувати графічні знаки.", "source_locator": "sum20_mirror_articles:85858",
                "examples": [{"text": "Ти пишеш слова ручкою.", "source_locator": "textbooks:1"}],
            }],
        }],
    }
    ok = mc.verify_texts(good, src, None, None, {}, {}, built_path=built)
    assert ok["different"] == 0
    assert ok["qualifiers_in_input"] == 2 and ok["qualifiers_on_page"] == 2

    # Fabricated sentence must fail AC-02
    bad_sent = copy.deepcopy(good)
    bad_sent["cards"][0]["senses"][0]["examples"][0]["text"] = "Вигадане речення без джерела."
    assert mc.verify_texts(bad_sent, src, None, None, {}, {}, built_path=built)["different"] == 1

    # Partial qualifier loss in BOTH directions must fail AC-02
    bad_qual = copy.deepcopy(good)
    bad_qual["cards"][0]["senses"][0]["marks"] = ["переносно"]
    res_q = mc.verify_texts(bad_qual, src, None, None, {}, {}, built_path=built)
    assert res_q["different"] == 1
    assert res_q["qualifiers_on_page"] == 1

    bad_qual_rev = copy.deepcopy(good)
    bad_qual_rev["cards"][0]["senses"][0]["marks"] = ["тільки в множині"]
    res_q_rev = mc.verify_texts(bad_qual_rev, src, None, None, {}, {}, built_path=built)
    assert res_q_rev["different"] == 1
    assert res_q_rev["qualifiers_on_page"] == 1

    # Merged two-source quotation must fail AC-02
    bad_merged = copy.deepcopy(good)
    bad_merged["cards"][0]["senses"][0]["examples"][0]["text"] = "Ти пишеш слова ручкою (приказка); Ти пишеш слова ручкою."
    assert mc.verify_texts(bad_merged, src, None, None, {}, {}, built_path=built)["different"] >= 1

    # Expanded idiom note moving stress away from raw source_note (хвали́ти -> хва́лити) must fail AC-02
    idioms_db = {"idioms": {"k1": {"phrase": "на всі боки", "note": "зі сл. хвали́ти і т.ін"}}}
    bad_note = copy.deepcopy(good)
    bad_note["cards"][0]["extra_idioms"] = [{"phrase": "на всі боки", "source_note": "зі сл. хвали́ти і т.ін", "note": "зі словами «хва́лити» тощо", "source_locator": "ulif_idioms:k1"}]
    assert mc.verify_texts(bad_note, src, None, None, idioms_db, {}, built_path=built)["different"] == 1
    bad_note["cards"][0]["extra_idioms"][0]["note"] = "зі словами «хвали́ти» тощо"
    assert mc.verify_texts(bad_note, src, None, None, idioms_db, {}, built_path=built)["different"] == 0


def test_ac04_ac05_rejects_english_cefr_folding_internal_jargon_monosyllable_stress_and_external_url() -> None:
    """Defect class: forbidden English, CEFR level, folded <details>, internal mirror tag, monosyllable stress, or external URL."""
    data = json.loads(mc.DEFAULT_CARDS.read_text(encoding="utf-8"))
    html = render_page(data)
    poisoned = html.replace("</body>", '<details><summary>A1 noun (дзеркало) де́нь</summary><img src="https://example.com/x.png"></details></body>')
    res = mc.verify_completeness_and_labels(data, mc.DEFAULT_LABELS, mc.DEFAULT_OPEN, poisoned)
    tags = " ".join(res["errors"])
    for expected in ("html_not_offline", "html_has_folded_details", "html_has_cefr", "html_has_english", "html_has_internal_jargon", "html_has_monosyllable_stress"):
        assert expected in tags, f"Missing {expected} in {res['errors']}"


def test_render_page_only_unknown_id_fails_closed() -> None:
    """Defect class: unknown card ID silently renders an empty page instead of raising."""
    data = json.loads(mc.DEFAULT_CARDS.read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="card_not_found:missing"):
        render_page(data, only_id="missing")


def test_ac01_rejects_wrong_stress_in_diminutives_word_family_synonyms_antonyms_and_collocations(tmp_path: Path) -> None:
    """Defect class: wrong stress in diminutives, word_family, synonyms, antonyms, or collocations slips past ULIF check."""
    src, ves = _make_mini_stores(tmp_path)
    base: dict[str, Any] = {
        "cards": [{
            "id": "pysaty",
            "pos": "дієслово",
            "headword_forms": [{"plain": "писати", "stressed": "писа́ти", "origin": "vesum", "vesum_form_id": 100, "ulif_form_ids": [10]}],
            "senses": [{"number": "1", "marks": [], "synonyms": ["ро́ки"], "antonyms": ["величе́нький"]}],
            "diminutives": [{"word": "величе́нький"}],
            "word_family": [{"word": "величе́зний, величе́нький"}],
            "collocations": [{"phrase": "оди́н до о́дного", "source_locator": "pravopys_paragraphs:105"}],
        }],
    }
    assert mc.verify_forms_and_stresses(base, src, ves)["different"] == 0

    for label, mutate in (
        ("diminutives", lambda c: c["diminutives"][0].update({"word": "вели́ченький"})),
        ("word_family", lambda c: c["word_family"][0].update({"word": "величе́зний, вели́ченький"})),
        ("synonyms", lambda c: c["senses"][0].update({"synonyms": ["вели́ченький"]})),
        ("antonyms", lambda c: c["senses"][0].update({"antonyms": ["вели́ченький"]})),
        ("collocations", lambda c: c["collocations"][0].update({"phrase": "вели́ченький дім", "source_locator": "pravopys_paragraphs:44"})),
    ):
        broken = copy.deepcopy(base)
        mutate(broken["cards"][0])
        res = mc.verify_forms_and_stresses(broken, src, ves)
        assert res["different"] == 1, f"{label} did not reject вели́ченький: {res}"

    # Contextual override without supporting source_locator must also fail
    bad_override = copy.deepcopy(base)
    bad_override["cards"][0]["collocations"] = [{"phrase": "оди́н до о́дного", "source_locator": "pravopys_paragraphs:44"}]
    assert mc.verify_forms_and_stresses(bad_override, src, ves)["different"] == 1


def test_ac02_fails_closed_when_built_cards_input_is_missing_or_incomplete(tmp_path: Path) -> None:
    """Defect class: missing, empty, or incomplete built-cards input silently skips qualifier verification."""
    src, _ = _make_mini_stores(tmp_path)
    cards: dict[str, Any] = {
        "cards": [{
            "id": "pysaty",
            "headword_forms": [{"plain": "писати"}],
            "senses": [{
                "number": "1", "sense_id": "s1", "marks": [],
                "definition": "Зображувати графічні знаки.", "source_locator": "sum20_mirror_articles:85858",
                "examples": [],
            }],
        }],
    }
    with pytest.raises(FileNotFoundError, match="built_cards_missing"):
        mc.verify_texts(cards, src, None, None, {}, {}, built_path=tmp_path / "missing.jsonl")
    with pytest.raises(FileNotFoundError, match="built_cards_missing"):
        mc.verify_texts(cards, src, None, None, {}, {}, built_path=None)

    empty_built = tmp_path / "empty.jsonl"
    empty_built.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="built_cards_empty"):
        mc.verify_texts(cards, src, None, None, {}, {}, built_path=empty_built)

    other_built = tmp_path / "other.jsonl"
    other_built.write_text(json.dumps({"headword": "день", "senses": []}, ensure_ascii=False) + "\n", encoding="utf-8")
    res = mc.verify_texts(cards, src, None, None, {}, {}, built_path=other_built)
    assert res["different"] == 1
    assert res["errors"][0]["kind"] == "missing_built_card"
