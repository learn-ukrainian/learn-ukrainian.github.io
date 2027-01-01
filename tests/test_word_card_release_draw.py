"""Tests for deterministic Release 1 draw and tamper checks (#14568)."""

from __future__ import annotations

import json
import lzma
import sqlite3
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from scripts.atlas.word_card_release_draw import (
    DrawVerificationError,
    StorePaths,
    compute_draw,
    format_pr_sample,
    verify_draw,
    write_draw,
)


def _mini_quotas() -> tuple[dict[str, int], dict[str, dict[str, int]]]:
    sq = {
        "a1": {"word": 2, "phrase": 0, "name": 0},
        "russian_interference": {
            "candidate_editorial_use": 1, "candidate_uagec_bad_word": 1,
            "candidate_uagec_repeated_use": 1, "candidate_vesum_bad_adjp": 1,
            "control_matched_editorial_use": 1, "control_matched_uagec_bad_word": 1,
            "control_matched_uagec_repeated_use": 1, "control_matched_vesum_bad_adjp": 1,
        },
        "stress_variation": {
            "vesum_declared_doublet": 1, "ulif_lemma_doublet": 1,
            "ulif_inflected_doublet": 0, "competing_stress_entries": 0,
        },
        "historical": {
            "historical_ist": 1, "arch_modern_overlap": 0, "obsolete_grinchenko_1907": 0,
            "obsolete_dict_zast": 0, "vesum_arch": 1,
        },
        "homonyms": {
            "cross_pos_hub": 2, "same_pos_diff_paradigm_diff_stress": 0,
            "same_pos_diff_paradigm_same_stress": 0, "same_paradigm_diff_stress_ulif": 0,
            "same_paradigm_same_stress_ulif": 1,
        },
        "aspect": {
            "paired_1to1": 2, "reciprocal_reflexive_pair": 0, "one_to_many": 0,
            "disputed_link": 0, "biaspectual": 1, "missing_partner": 0,
        },
        "ambiguous_forms": {
            "lemma_collision_3plus": 0, "lemma_collision_2": 2,
            "inflected_shared_3plus": 0, "inflected_shared_2": 0,
        },
        "complex_meanings": {
            "repeated_definitions": 0, "polysemy_8plus": 0, "conflicting_inventories": 0,
            "polysemy_4to7": 1, "submeanings": 1, "thin_or_xref": 0,
        },
        "general_vocabulary": {
            "noun_high_freq": 1, "noun_mid_freq": 0, "noun_rare": 1, "noun_missing_freq": 0,
            "verb_high_freq": 0, "verb_mid_freq": 0, "verb_rare": 0, "verb_missing_freq": 0,
            "adj_high_freq": 0, "adj_mid_freq": 0, "adj_rare": 0, "adj_missing_freq": 0,
            "adv_high_freq": 0, "adv_mid_freq": 0, "adv_rare": 0, "adv_missing_freq": 0,
            "other_high_freq": 0, "other_mid_freq": 0, "other_rare": 0, "other_missing_freq": 0,
        },
    }
    return {g: sum(v.values()) for g, v in sq.items()}, sq


def _build_stores(root: Path, *, reverse_rows: bool = False) -> StorePaths:
    root.mkdir(parents=True, exist_ok=True)
    order = (lambda seq: list(reversed(seq))) if reverse_rows else (lambda seq: list(seq))

    a1 = {
        "rows": [
            {"card_id": "wc_a1_00000001", "word": "мама", "pos": "noun", "entry": 1, "kind": "word"},
            {"card_id": "wc_a1_00000002", "word": "маму", "pos": "noun", "entry": 1, "kind": "word", "form_of": "wc_a1_00000001"},
        ]
    }
    a1_path = root / "words.json"
    a1_path.write_text(json.dumps(a1, ensure_ascii=False), encoding="utf-8")

    # VESUM rows: (entry_id, word_form, word_form_folded, lemma, lemma_folded, pos, tags, source_comment)
    vesum_rows = [
        (1, "мама", "мама", "мама", "мама", "noun", "noun:anim:f:v_naz", None),
        (1, "маму", "маму", "мама", "мама", "noun", "noun:anim:f:v_zna", None),
        # Russian interference candidates: editorial rejects_use, ua_gec :bad, ua_gec >=2 docs, vesum adjp:actv:bad
        (10, "знаходитися", "знаходитися", "знаходитися", "знаходитися", "verb", "verb:imperf:inf", None),
        (11, "охотно", "охотно", "охотно", "охотно", "adv", "adv:bad", None),
        (12, "діючий", "діючий", "діючий", "діючий", "adj", "adj:m:v_naz:adjp:actv:imperf:bad", None),
        (13, "вірно", "вірно", "вірно", "вірно", "adv", "adv", None),
        # Editorial recommended (may be control, never candidate), editorial ambiguous, and single-doc UA-GEC
        (14, "вантажівка", "вантажівка", "вантажівка", "вантажівка", "noun", "noun:inanim:f:v_naz", None),
        (15, "башта", "башта", "башта", "башта", "noun", "noun:inanim:f:v_naz", None),
        (16, "ніякий", "ніякий", "ніякий", "ніякий", "adj", "adj:m:v_naz", None),
        (17, "наскільки", "наскільки", "наскільки", "наскільки", "adv", "adv", None),
        # Stress variation
        (20, "броня", "броня", "броня", "броня", "noun", "noun:inanim:f:v_naz", "xv2 броня́; бро́ня"),
        (21, "помилка", "помилка", "помилка", "помилка", "noun", "noun:inanim:f:v_naz", None),
        # Historical
        (30, "боярин", "боярин", "боярин", "боярин", "noun", "noun:anim:m:v_naz", None),
        (31, "ректи", "ректи", "ректи", "ректи", "verb", "verb:imperf:inf:arch", None),
        # Homonyms (cross-POS hub + ULIF-only homonym)
        (40, "поза", "поза", "поза", "поза", "noun", "noun:inanim:f:v_naz", None),
        (41, "поза", "поза", "поза", "поза", "prep", "prep", None),
        (42, "ключ", "ключ", "ключ", "ключ", "noun", "noun:inanim:m:v_naz", None),
        # Aspect (paired_1to1 + biaspectual)
        (50, "писати", "писати", "писати", "писати", "verb", "verb:imperf:inf", None),
        (51, "написати", "написати", "написати", "написати", "verb", "verb:perf:inf", None),
        (52, "атакувати", "атакувати", "атакувати", "атакувати", "verb", "verb:imperf:inf", None),
        # Ambiguous forms (lemma collision: 2 distinct entries share "мати")
        (60, "мати", "мати", "мати", "мати", "noun", "noun:anim:f:v_naz", None),
        (61, "мати", "мати", "мати", "мати", "verb", "verb:imperf:inf", None),
        # Complex meanings
        (70, "голова", "голова", "голова", "голова", "noun", "noun:inanim:f:v_naz", None),
        (71, "пень", "пень", "пень", "пень", "noun", "noun:inanim:m:v_naz", None),
        # Matched controls + general vocabulary + forbidden SUM-11 bait
        (80, "вежа", "вежа", "вежа", "вежа", "noun", "noun:inanim:f:v_naz", None),
        (81, "вгору", "вгору", "вгору", "вгору", "adv", "adv", None),
        (82, "чинний", "чинний", "чинний", "чинний", "adj", "adj:m:v_naz", None),
        (83, "жити", "жити", "жити", "жити", "verb", "verb:imperf:inf", None),
        (84, "правильно", "правильно", "правильно", "правильно", "adv", "adv", None),
        (90, "місто", "місто", "місто", "місто", "noun", "noun:inanim:n:v_naz", None),
        (91, "криниця", "криниця", "криниця", "криниця", "noun", "noun:inanim:f:v_naz", None),
        (99, "совєтбаїт", "совєтбаїт", "совєтбаїт", "совєтбаїт", "noun", "noun:inanim:m:v_naz", None),
    ]
    vesum_db = root / "fixture_vesum.sqlite"
    with sqlite3.connect(vesum_db) as con:
        con.execute(
            "CREATE TABLE forms_all (entry_id INTEGER, word_form TEXT, word_form_folded TEXT, "
            "lemma TEXT, lemma_folded TEXT, pos TEXT, tags TEXT, source_comment TEXT)"
        )
        con.executemany("INSERT INTO forms_all VALUES (?,?,?,?,?,?,?,?)", order(vesum_rows))

    sources_db = root / "fixture_sources.sqlite"
    with sqlite3.connect(sources_db) as con:
        con.executescript(
            """
            CREATE TABLE ulif_dictua_entries (id INTEGER, normalized_query TEXT, canonical_headword TEXT, grammatical_label TEXT, status TEXT, homonym_checked INTEGER);
            CREATE TABLE ulif_forms (id INTEGER, entry_id INTEGER, form_stressed TEXT, is_lemma INTEGER, dual_stress_flag INTEGER);
            CREATE TABLE slovnyk_me_entries (id INTEGER, dictionary_slug TEXT, normalized_word TEXT, is_russianism INTEGER, text TEXT, use_role TEXT, sovietization_risk INTEGER);
            CREATE TABLE sum20_articles (wordid INTEGER, normalized_lookup_key TEXT, article_text TEXT, quarantine_reason TEXT);
            CREATE TABLE sum20_mirror_articles (id INTEGER, normalized_lookup_key TEXT, article_text TEXT, senses_json TEXT);
            CREATE TABLE grinchenko (id INTEGER, word TEXT);
            CREATE TABLE ua_gec_errors (id INTEGER, error TEXT, correct TEXT, error_type TEXT, source_lang TEXT, doc_id TEXT);
            CREATE TABLE textbook_sections (section_number TEXT, source_file TEXT, full_text TEXT);
            """
        )
        con.executemany(
            "INSERT INTO ulif_dictua_entries VALUES (?,?,?,?,?,?)",
            order([
                (1, "помилка", "по́ми́лка", "іменник жіночого роду", "ok", 1),
                (2, "ключ", "ключ", "іменник чоловічого роду", "ok", 1),
                (3, "ключ", "ключ", "іменник чоловічого роду", "ok", 1),
                (4, "атакувати", "атакува́ти", "дієслово недоконаного і доконаного виду", "ok", 1),
                (5, "вежа", "ве́жа", "іменник жіночого роду", "ok", 1),
                (6, "вгору", "вго́ру", "прислівник", "ok", 1),
                (7, "чинний", "чи́нний", "прикметник", "ok", 1),
                (8, "місто", "мі́сто", "іменник середнього роду", "ok", 1),
                (9, "криниця", "крини́ця", "іменник жіночого роду", "ok", 1),
                (10, "жити", "жи́ти", "дієслово недоконаного виду", "ok", 1),
                (11, "правильно", "пра́вильно", "прислівник", "ok", 1),
                (12, "вантажівка", "вантажі́вка", "іменник жіночого роду", "ok", 1),
            ]),
        )
        con.executemany("INSERT INTO ulif_forms VALUES (?,?,?,?,?)", order([(1, 1, "по́ми́лка", 1, 1)]))
        con.executemany(
            "INSERT INTO slovnyk_me_entries VALUES (?,?,?,?,?,?,?)",
            order([
                (101, "khreshchatyk", "знаходитися", 0, "Тепер докладніше про неправильне використання дієслова знаходитися у російських кальках.", "reference", 0),
                (102, "davydov", "совєтбаїт", 1, "неправильне використання слова совєтбаїт", "reference", 1),
                (105, "linguistic_norm", "вантажівка", 1, "Вантажівка — правильна форма (непр. грузовик).", "reference", 0),
                (106, "davydov", "башта", 1, "Обидва слова відповідають російському іменнику башня.", "reference", 0),
                (103, "vts", "боярин", 0, "боя́рин, ч., іст. Великий феодал.", "reference", 0),
                (104, "vts", "писати", 0, "писа́ти, недок., написа́ти, док.", "reference", 0),
            ]),
        )
        con.executemany(
            "INSERT INTO sum20_mirror_articles VALUES (?,?,?,?)",
            order([
                (201, "голова", "1. Частина тіла. 2. Розум. 3. Керівник. 4. Одиниця ліку.", json.dumps({"senses": [{"definition": f"d{i}"} for i in range(4)]})),
                (202, "пень", "1. Частина стовбура // Переносно: некмітлива людина.", json.dumps({"senses": [{"definition": "Частина стовбура"}]})),
            ]),
        )
        con.executemany(
            "INSERT INTO ua_gec_errors VALUES (?,?,?,?,?,?)",
            order([
                (301, "охотно", "охоче", "F/Calque", "ru", "doc1"),
                (302, "вірно", "правильно", "F/Calque", "ru", "doc1"),
                (303, "вірно", "правильно", "F/Calque", "ru", "doc2"),
                (304, "ніякий", "жодний", "F/Calque", "ru", "doc3"),
                # Cross-source regression: recommended editorial headword also listed in UA-GEC must stay excluded.
                (305, "вантажівка", "машина", "F/Calque", "ru", "doc1"),
                (306, "вантажівка", "машина", "F/Calque", "ru", "doc2"),
                # Non-ru UA-GEC multi-doc calque (e.g. English L1 only) must be excluded and counted.
                (307, "наскільки", "як", "F/Calque", "en", "doc4"),
                (308, "наскільки", "яке", "F/Calque", "", "doc5"),
            ]),
        )

    grac_db = root / "fixture_grac.sqlite"
    with sqlite3.connect(grac_db) as con:
        con.execute("CREATE TABLE items (attr TEXT, str TEXT, frq INTEGER)")
        con.executemany("INSERT INTO items VALUES (?,?,?)", order([("lemma", "місто", 25000), ("lemma", "башта", 1500)]))

    uber_xz = root / "ubertext_freq.csv.xz"
    ub_lines = ["місто,NOUN,60000", "криниця,NOUN,42", "вежа,NOUN,2000"]
    with lzma.open(uber_xz, "wt", encoding="utf-8") as stream:
        stream.write("lemma,pos,count\n" + "\n".join(order(ub_lines)) + "\n")

    return StorePaths(a1_words=a1_path, vesum_db=vesum_db, sources_db=sources_db, grac_db=grac_db, ubertext_xz=uber_xz)


def test_reproducible_bytes_and_row_order_invariance(tmp_path: Path) -> None:
    """Defect class: non-deterministic draw or SQLite/CSV row-order sensitivity (AC-02)."""
    quotas, sq = _mini_quotas()
    stores_a = _build_stores(tmp_path / "a", reverse_rows=False)
    stores_b = _build_stores(tmp_path / "b", reverse_rows=True)

    rows1, man1 = compute_draw(stores_a, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    rows2, man2 = compute_draw(stores_a, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    rows_rev, man_rev = compute_draw(stores_b, quotas=quotas, strata_quotas=sq, reading_per_group=1)

    w1, d1 = write_draw(tmp_path / "out1", rows1, man1)
    w2, d2 = write_draw(tmp_path / "out2", rows2, man2)
    wr, dr = write_draw(tmp_path / "out_rev", rows_rev, man_rev)
    assert w1.read_bytes() == w2.read_bytes() == wr.read_bytes()
    assert d1.read_bytes() == d2.read_bytes() == dr.read_bytes()


def test_no_duplicates_and_no_split_aspect_or_spelling_families(tmp_path: Path) -> None:
    """Defect class: duplicate words or split aspect/spelling families across train and eval (AC-03)."""
    quotas, sq = _mini_quotas()
    stores = _build_stores(tmp_path / "s")
    rows, manifest = compute_draw(stores, quotas=quotas, strata_quotas=sq, reading_per_group=1)

    assert manifest["totals"]["drawn"] == sum(quotas.values())
    assert manifest["totals"]["missing"] == 0
    assert len({r["id"] for r in rows}) == len(rows)

    by_spelling: dict[str, list[dict]] = {}
    for r in rows:
        by_spelling.setdefault(r["spelling"].lower(), []).append(r)
    for sp, group_rows in by_spelling.items():
        assert len({r["split"] for r in group_rows}) == 1, f"spelling {sp} split across train/eval"
    assert by_spelling["писати"][0]["split"] == by_spelling["написати"][0]["split"]
    assert by_spelling["мама"][0]["split"] == by_spelling["маму"][0]["split"]
    assert len(by_spelling["поза"]) == 2
    assert by_spelling["поза"][0]["family"] == by_spelling["поза"][1]["family"]


def test_russian_interference_evidence_and_allowed_sources(tmp_path: Path) -> None:
    """Defect class: missing Russian-interference evidence_kind, recommended/ambiguous leakage, or sovietized bait (AC-04)."""
    quotas, sq = _mini_quotas()
    # Request 3 editorial candidates: only 1 clean single-entry rejection exists alongside sovietized, recommended,
    # ambiguous, two conflicting two-article headwords, and multi-entry spellings (обабіч editorial, круг UA-GEC).
    sq["russian_interference"]["candidate_editorial_use"] = 3
    sq["russian_interference"]["candidate_uagec_repeated_use"] = 2
    sq["russian_interference"]["candidate_uagec_bad_word"] = 2
    quotas["russian_interference"] = sum(sq["russian_interference"].values())
    stores = _build_stores(tmp_path / "s")
    with sqlite3.connect(stores.vesum_db) as con:
        con.executemany(
            "INSERT INTO forms_all VALUES (?,?,?,?,?,?,?,?)",
            [
                (18, "втілювати", "втілювати", "втілювати", "втілювати", "verb", "verb:imperf:inf", None),
                (19, "збігати", "збігати", "збігати", "збігати", "verb", "verb:imperf:inf", None),
                (25, "паддінг", "паддінг", "паддінг", "паддінг", "noun", "noun:inanim:m:v_naz:bad", None),
                # Two standard VESUM entries for one spelling with one editorial warning -> MUST be excluded (ambiguous_entry)
                (26, "обабіч", "обабіч", "обабіч", "обабіч", "adv", "adv", None),
                (27, "обабіч", "обабіч", "обабіч", "обабіч", "prep", "prep", None),
                # Two standard VESUM entries for one spelling with UA-GEC repeated use -> MUST be excluded (ambiguous_entry)
                (28, "круг", "круг", "круг", "круг", "noun", "noun:inanim:m:v_naz", None),
                (28, "кругу", "кругу", "круг", "круг", "noun", "noun:inanim:m:v_rod", None),
                (29, "круг", "круг", "круг", "круг", "prep", "prep", None),
                # VESUM :bad exception: bad entry stays eligible even when spelling also has a standard entry
                (32, "шлем", "шлем", "шлем", "шлем", "noun", "noun:inanim:m:v_naz:xp1", None),
                (33, "шлем", "шлем", "шлем", "шлем", "noun", "noun:inanim:m:v_naz:bad:xp2", None),
                (33, "шлемі", "шлемі", "шлем", "шлем", "noun", "noun:inanim:m:v_mis:bad:xp2", None),
            ],
        )
    with sqlite3.connect(stores.sources_db) as con:
        con.executemany(
            "INSERT INTO slovnyk_me_entries VALUES (?,?,?,?,?,?,?)",
            [
                # Two-article conflict (rejects_use + ambiguous) -> MUST stay excluded and counted in ambiguous_editorial
                (107, "khreshchatyk", "втілювати", 1, "неправильно: втілювати у виробництво", "reference", 0),
                (108, "davydov", "втілювати", 1, "Порівняйте вживання російського слова.", "reference", 0),
                # Two-article conflict (rejects_use + recommended) -> MUST stay excluded and counted in recommended_editorial
                (109, "khreshchatyk", "збігати", 1, "неправильно: збігати в магазин", "reference", 0),
                (110, "linguistic_norm", "збігати", 1, "Збігати — правильна форма (непр. сбігати).", "reference", 0),
                # Multi-entry editorial spelling -> MUST stay excluded and counted in ambiguous_entry
                (111, "linguistic_norm", "обабіч", 1, "Неправильно: Обабіч горіло маленьке вогнище.", "reference", 0),
            ],
        )
        # Padded source_lang=' ru ' must NOT satisfy raw source_lang == 'ru';
        # круг (2 std VESUM entries) -> ambiguous_entry; шлемі (unique VESUM :bad entry 33) -> admitted!
        con.executemany(
            "INSERT INTO ua_gec_errors VALUES (?,?,?,?,?,?)",
            [
                (309, "паддінг", "відступ", "F/Calque", " ru ", "doc9"),
                (310, "кругу", "колі", "F/Calque", "ru", "doc10"),
                (311, "кругу", "колі", "F/Calque", "ru", "doc11"),
                (312, "шлемі", "шоломі", "F/Calque", "ru", "doc12"),
            ],
        )
    rows, manifest = compute_draw(stores, quotas=quotas, strata_quotas=sq, reading_per_group=1)

    cands = [r for r in rows if r["group"] == "russian_interference" and r["stratum"].startswith("candidate_")]
    assert len(cands) == 5
    by_sp = {r["spelling"]: r for r in cands}
    assert by_sp["знаходитися"]["evidence_kind"] == "rejects_use"
    assert by_sp["вірно"]["evidence_kind"] == "rejects_use"
    assert by_sp["охотно"]["evidence_kind"] == "rejects_word"
    assert by_sp["шлем"]["id"] == "vesum:entry:33"
    assert by_sp["шлем"]["evidence_kind"] == "rejects_word"
    assert by_sp["діючий"]["evidence_kind"] == "rejects_word"
    assert all(r["mark"].startswith(("slovnyk_me:", "ua_gec_errors:", "vesum:")) for r in cands)
    assert not ({"совєтбаїт", "вантажівка", "башта", "ніякий", "наскільки", "втілювати", "збігати", "паддінг", "обабіч", "круг"} & set(by_sp))
    assert manifest["russian_interference_excluded"] == {
        "ambiguous_editorial": 2,
        "ambiguous_entry": 2,
        "conflicting_editorial": 2,
        "no_ru_uagec": 2,
        "recommended_editorial": 2,
        "single_doc_uagec": 1,
    }
    # Sample formatting escapes literal pipes inside source marks so Markdown tables keep all columns.
    w_path, _ = write_draw(tmp_path / "sample_out", rows, manifest)
    with_pipe = json.loads(w_path.read_text(encoding="utf-8").split("\n")[0])
    with_pipe["for_reading"] = True
    with_pipe["mark"] = "ulif:competing_stress:а́|б́"
    w_path.write_text(json.dumps(with_pipe, ensure_ascii=False) + "\n", encoding="utf-8")
    assert r"`ulif:competing_stress:а́\|б́`" in format_pr_sample(w_path, per_group=1)


def test_verify_fails_on_changed_store(tmp_path: Path) -> None:
    """Defect class: silent store modification passing list verification (AC-05)."""
    quotas, sq = _mini_quotas()
    stores = _build_stores(tmp_path / "s")
    rows, manifest = compute_draw(stores, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    w_path, d_path = write_draw(tmp_path / "out", rows, manifest)
    verify_draw(stores, d_path, w_path, expected_quotas=quotas, expected_strata_quotas=sq, reading_per_group=1)

    # Changing parsed senses_json while preserving sense count/stratum must also trip store_changed.
    stores2 = _build_stores(tmp_path / "s2")
    rows2, manifest2 = compute_draw(stores2, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    w2, d2 = write_draw(tmp_path / "out2", rows2, manifest2)
    with sqlite3.connect(stores2.sources_db) as con:
        con.execute(
            "UPDATE sum20_mirror_articles SET senses_json = ? WHERE id = 201",
            (json.dumps({"senses": [{"definition": f"alt{i}"} for i in range(4)]}),),
        )
    with pytest.raises(DrawVerificationError, match="store_changed"):
        verify_draw(stores2, d2, w2, expected_quotas=quotas, expected_strata_quotas=sq, reading_per_group=1)

    # Raw UA-GEC whitespace mutation (preserving stripped mark and stratum) must also trip store_changed.
    stores3 = _build_stores(tmp_path / "s3")
    rows3, manifest3 = compute_draw(stores3, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    w3, d3 = write_draw(tmp_path / "out3", rows3, manifest3)
    with sqlite3.connect(stores3.sources_db) as con:
        con.execute("UPDATE ua_gec_errors SET correct = correct || ' ' WHERE id = 301")
    with pytest.raises(DrawVerificationError, match="store_changed"):
        verify_draw(stores3, d3, w3, expected_quotas=quotas, expected_strata_quotas=sq, reading_per_group=1)

    # Malformed non-object draw.json fails closed with DrawVerificationError rather than AttributeError.
    bad_draw = tmp_path / "bad_draw.json"
    bad_draw.write_text("[]\n", encoding="utf-8")
    with pytest.raises(DrawVerificationError, match="invalid_manifest_shape"):
        verify_draw(stores, bad_draw, w_path, expected_quotas=quotas, expected_strata_quotas=sq, reading_per_group=1)

    with sqlite3.connect(stores.grac_db) as con:
        con.execute("UPDATE items SET frq = 99999 WHERE str = 'башта'")
    with pytest.raises(DrawVerificationError, match="store_changed"):
        verify_draw(stores, d_path, w_path, expected_quotas=quotas, expected_strata_quotas=sq, reading_per_group=1)


def test_verify_fails_on_changed_quota(tmp_path: Path) -> None:
    """Defect class: silent quota change passing list verification (AC-05)."""
    quotas, sq = _mini_quotas()
    stores = _build_stores(tmp_path / "s")
    rows, manifest = compute_draw(stores, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    w_path, d_path = write_draw(tmp_path / "out", rows, manifest)

    altered = {**quotas, "historical": quotas["historical"] + 1}
    with pytest.raises(DrawVerificationError, match="quota_changed"):
        verify_draw(stores, d_path, w_path, expected_quotas=altered, expected_strata_quotas=sq, reading_per_group=1)


def test_verify_fails_on_removed_word(tmp_path: Path) -> None:
    """Defect class: silent word removal from words.jsonl passing verification (AC-05)."""
    quotas, sq = _mini_quotas()
    stores = _build_stores(tmp_path / "s")
    rows, manifest = compute_draw(stores, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    w_path, d_path = write_draw(tmp_path / "out", rows, manifest)

    trimmed = "\n".join(w_path.read_text(encoding="utf-8").splitlines()[:-1]) + "\n"
    w_path.write_text(trimmed, encoding="utf-8")
    with pytest.raises(DrawVerificationError, match="words_digest_mismatch"):
        verify_draw(stores, d_path, w_path, expected_quotas=quotas, expected_strata_quotas=sq, reading_per_group=1)


def test_verify_survives_later_a1_commit_and_unread_sources_table(tmp_path: Path) -> None:
    """Defect class: brittle verify failing on later A1 commits or unrelated new tables in sources.db."""
    quotas, sq = _mini_quotas()
    repo = tmp_path / "repo"
    stores = _build_stores(repo)
    a1_rel = "registry/atlas/a1-v9/words.json"
    tracked_a1 = repo / a1_rel
    tracked_a1.parent.mkdir(parents=True, exist_ok=True)
    tracked_a1.write_bytes(stores.a1_words.read_bytes())

    env_git = ["git", "-C", str(repo)]
    subprocess.run([*env_git, "init", "-q"], check=True, timeout=30)
    subprocess.run([*env_git, "config", "user.email", "test@example.invalid"], check=True, timeout=30)
    subprocess.run([*env_git, "config", "user.name", "Test"], check=True, timeout=30)
    subprocess.run([*env_git, "add", a1_rel], check=True, timeout=30)
    subprocess.run([*env_git, "commit", "-q", "-m", "initial a1"], check=True, timeout=30)
    c1 = subprocess.check_output([*env_git, "rev-parse", "HEAD"], text=True, timeout=30).strip()

    gen1 = repo / "fixture_sources.gen1.sqlite"
    gen2 = repo / "fixture_sources.gen2.sqlite"
    stores.sources_db.rename(gen1)
    active_sources = repo / "fixture_sources_active.sqlite"
    active_sources.symlink_to(gen1.name)

    pinned = replace(stores, a1_words=tracked_a1, sources_db=active_sources, a1_commit=c1, a1_git_path=a1_rel, git_root=repo)
    rows, manifest = compute_draw(pinned, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    assert manifest["stores"]["a1_words"]["commit"] == c1
    assert manifest["stores"]["sources"]["generation"] == "fixture_sources.gen1.sqlite"
    w_path, d_path = write_draw(tmp_path / "out", rows, manifest)

    # Later commit mutates a1-v9/words.json AND a new Sources generation adds an unrelated table and flips selector.
    tracked_a1.write_text(json.dumps({"rows": []}), encoding="utf-8")
    subprocess.run([*env_git, "add", a1_rel], check=True, timeout=30)
    subprocess.run([*env_git, "commit", "-q", "-m", "later a1 change"], check=True, timeout=30)
    gen2.write_bytes(gen1.read_bytes())
    with sqlite3.connect(gen2) as con:
        con.execute("CREATE TABLE puls_levels_future (word TEXT, level TEXT)")
        con.execute("INSERT INTO puls_levels_future VALUES ('мама', 'A1')")
    active_sources.unlink()
    active_sources.symlink_to(gen2.name)

    # Passing current (unpinned) stores with git_root + switched generation still verifies cleanly.
    current = replace(stores, a1_words=tracked_a1, sources_db=active_sources, git_root=repo)
    verified = verify_draw(current, d_path, w_path, expected_quotas=quotas, expected_strata_quotas=sq, reading_per_group=1)
    assert verified["stores"]["a1_words"]["commit"] == c1
    assert verified["stores"]["sources"]["generation"] == "fixture_sources.gen1.sqlite"


def test_non_headword_advp_compc_comps_excluded_without_ulif_headword(tmp_path: Path) -> None:
    """Defect class: drawing VESUM advp/compc/comps form lemmas that lack a matching ULIF headword."""
    quotas, sq = _mini_quotas()
    stores = _build_stores(tmp_path / "s")
    with sqlite3.connect(stores.vesum_db) as con:
        con.executemany(
            "INSERT INTO forms_all VALUES (?,?,?,?,?,?,?,?)",
            [
                # Non-headword forms without matching ULIF headwords -> MUST be excluded outside A1
                (201, "дисциплінувавши", "дисциплінувавши", "дисциплінувавши", "дисциплінувавши", "advp", "advp:perf", None),
                (202, "густіше", "густіше", "густіше", "густіше", "adv", "adv:compc", None),
                (203, "щонайкорявіше", "щонайкорявіше", "щонайкорявіше", "щонайкорявіше", "adv", "adv:comps", None),
                # Mismatched ULIF word class (ULIF has adv, VESUM has advp) -> MUST still be excluded
                (204, "крокуючи", "крокуючи", "крокуючи", "крокуючи", "advp", "advp:imperf", None),
                # Genuine ULIF headword with matching word class -> MUST stay eligible & be drawn
                (205, "молодший", "молодший", "молодший", "молодший", "adj", "adj:m:v_naz:compc", None),
            ],
        )
    with sqlite3.connect(stores.sources_db) as con:
        con.executemany(
            "INSERT INTO ulif_dictua_entries VALUES (?,?,?,?,?,?)",
            [
                (501, "молодший", "моло́дший", "прикметник, вищий ступінь", "ok", 1),
                (502, "крокуючи", "кроку́ючи", "прислівник", "ok", 1),
            ],
        )
    sq["general_vocabulary"]["adj_missing_freq"] = 1
    sq["general_vocabulary"]["adv_missing_freq"] = 2
    sq["general_vocabulary"]["other_missing_freq"] = 2
    quotas["general_vocabulary"] = sum(sq["general_vocabulary"].values())

    rows, manifest = compute_draw(stores, quotas=quotas, strata_quotas=sq, reading_per_group=1)
    drawn_spellings = {r["spelling"] for r in rows}
    assert "молодший" in drawn_spellings
    assert drawn_spellings.isdisjoint({"дисциплінувавши", "густіше", "щонайкорявіше", "крокуючи"})
    assert manifest["excluded_form_entries_by_tag"] == {"advp": 2, "compc": 1, "comps": 1}
