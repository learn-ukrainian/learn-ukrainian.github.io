"""Unit tests for Word Atlas heteronym disambiguation (scripts/lexicon/enrich_heteronyms.py)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from scripts.lexicon import enrich_heteronyms, source_heteronyms
from scripts.lexicon.sum20_lookup import lookup_sum11_colonization_context
from tests.helpers.sum20_store import canonical_sum20_store as canonical_sum20_store


def test_colonization_context_builder_sets_explicit_citation_marker(tmp_path: Path) -> None:
    db = tmp_path / "sources.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE sum11 (word TEXT, definition TEXT, text TEXT, "
                     "sovietization_risk INTEGER, sovietization_keywords TEXT)")
        conn.execute("INSERT INTO sum11 VALUES (?, ?, ?, ?, ?)", ("тест", "fixture", "", 0, ""))
    context = lookup_sum11_colonization_context("тест", db)
    assert context is not None
    assert context["red_flag"] is True
    assert context["sovietization_risk"] == 0


def test_apply_heteronyms_to_db(tmp_path: Path):
    """Verify apply_heteronyms updates SQLite database properly for all heteronym lemmas."""
    db_path = tmp_path / "test_atlas.db"
    dummy_manifest = tmp_path / "empty_manifest.json"
    dummy_manifest.write_text("{}", encoding="utf-8")

    conn = sqlite3.connect(db_path)
    conn.execute(
        """CREATE TABLE article_payloads (
            slug TEXT PRIMARY KEY,
            route_order INTEGER,
            payload_json TEXT NOT NULL,
            is_public_route INTEGER NOT NULL DEFAULT 1
        )"""
    )
    conn.execute(
        """CREATE TABLE articles (
            slug TEXT PRIMARY KEY,
            display_head TEXT NOT NULL,
            pos TEXT,
            gloss TEXT,
            heritage_classification TEXT
        )"""
    )

    initial_records = [
        ("город", "город", "vegetable garden", "authentic-archaism", {"items": ["місто"]}),
        ("замок", "замок", "castle / lock", "standard", {"items": ["палац"]}),
        ("атлас", "атлас", "atlas / satin", "standard", None),
    ]
    for slug, head, gloss, heritage, syns in initial_records:
        sec = {"synonyms": syns} if syns else {}
        p = {"lemma": slug, "url_slug": slug, "gloss": gloss, "heritage_status": {"classification": heritage}, "sections": sec,
             "enrichment": {"stress": {"form": "за́мок", "ipa": "stored IPA of за́мок"}}}
        conn.execute("INSERT INTO article_payloads VALUES (?, 1, ?, 1)", (slug, json.dumps(p)))
        conn.execute("INSERT INTO articles VALUES (?, ?, 'noun', ?, ?)", (slug, head, gloss, heritage))
    conn.commit()
    conn.close()

    counts = enrich_heteronyms.apply_heteronyms(
        db_path=db_path, manifest_path=dummy_manifest, lemmas=["город", "замок", "атлас"]
    )
    assert counts["db_payloads"] == 3
    assert counts["db_articles"] == 3

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Verify город
    g_row = cur.execute("SELECT payload_json FROM article_payloads WHERE slug = 'город'").fetchone()
    assert g_row is not None
    g_payload = json.loads(g_row[0])
    assert len(g_payload["heteronyms"]) == 2
    assert g_payload["heteronyms"][0]["headword"] == "горо́д"
    assert g_payload["display_head"] == "горо́д"
    # The sourced entry has no gloss, heritage label or synonyms: the base values must survive.
    assert g_payload["heritage_status"]["classification"] == "authentic-archaism"
    assert g_payload["sections"]["synonyms"]["items"] == ["місто"]

    # Verify замок
    z_row = cur.execute("SELECT payload_json FROM article_payloads WHERE slug = 'замок'").fetchone()
    assert z_row is not None
    z_payload = json.loads(z_row[0])
    assert len(z_payload["heteronyms"]) == 2
    assert z_payload["display_head"] == "за́мок"
    # The stored IPA stays with its own stressed form and is not given to another one.
    assert z_payload["enrichment"]["stress"]["ipa"] == "stored IPA of за́мок"
    assert g_payload["enrichment"]["stress"]["ipa"] is None
    z_art = cur.execute("SELECT display_head, gloss FROM articles WHERE slug = 'замок'").fetchone()
    assert z_art == ("за́мок", "castle / lock")

    # Verify атлас
    a_row = cur.execute("SELECT payload_json FROM article_payloads WHERE slug = 'атлас'").fetchone()
    assert a_row is not None
    a_payload = json.loads(a_row[0])
    assert len(a_payload["heteronyms"]) == 2
    assert a_payload["display_head"] == "а́тлас"
    a_art = cur.execute("SELECT display_head, gloss FROM articles WHERE slug = 'атлас'").fetchone()
    assert a_art == ("а́тлас", "atlas / satin")

    conn.close()


def test_apply_heteronyms_to_manifest(tmp_path: Path):
    """Verify apply_heteronyms updates JSON manifest properly for all heteronyms."""
    manifest_path = tmp_path / "lexicon-manifest.json"
    data = {
        "entries": [
            {
                "lemma": "город",
                "url_slug": "город",
                "gloss": "vegetable garden",
                "heritage_status": {"classification": "authentic-archaism"},
            },
            {
                "lemma": "замок",
                "url_slug": "замок",
                "gloss": "castle / lock",
                "heritage_status": {"classification": "standard"},
            },
            {
                "lemma": "атлас",
                "url_slug": "атлас",
                "gloss": "atlas / satin",
                "heritage_status": {"classification": "standard"},
            },
        ]
    }
    manifest_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    dummy_db = tmp_path / "empty.db"
    counts = enrich_heteronyms.apply_heteronyms(
        db_path=dummy_db, manifest_path=manifest_path, lemmas=["город", "замок", "атлас"]
    )
    assert counts["manifest_entries"] == 3

    updated = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = {e["lemma"]: e for e in updated["entries"]}

    assert entries["город"]["display_head"] == "горо́д"
    assert entries["город"]["gloss"] == "vegetable garden"

    assert entries["замок"]["display_head"] == "за́мок"

    assert entries["атлас"]["display_head"] == "а́тлас"


def test_curated_heteronyms_ts_parity():
    """Verify site/src/lib/lexicon/curated-heteronyms.ts exactly matches enrich_heteronyms.CURATED_HETERONYMS."""
    ts_file = Path(__file__).resolve().parents[1] / "site" / "src" / "lib" / "lexicon" / "curated-heteronyms.ts"
    assert ts_file.is_file(), f"Expected {ts_file} to exist"
    content = ts_file.read_text(encoding="utf-8")

    prefix = "export const CURATED_HETERONYMS: Record<string, LexiconEntry[]> = "
    start_idx = content.find(prefix)
    assert start_idx != -1, f"Could not find CURATED_HETERONYMS assignment in {ts_file}"
    start_idx += len(prefix)
    end_idx = content.find(";\n\nexport function getEffectiveHeteronyms", start_idx)
    assert end_idx != -1, f"Could not find end of CURATED_HETERONYMS object in {ts_file}"
    json_literal = content[start_idx:end_idx].strip()
    ts_data = json.loads(json_literal)

    assert set(ts_data.keys()) == set(enrich_heteronyms.CURATED_HETERONYMS.keys())

    for lemma, py_items in enrich_heteronyms.CURATED_HETERONYMS.items():
        ts_items = ts_data[lemma]
        assert len(ts_items) == len(py_items)
        for i, py_item in enumerate(py_items):
            ts_item = ts_items[i]
            assert ts_item["lemma"] == lemma
            assert ts_item["url_slug"] == lemma
            ts_item_clean = {k: v for k, v in ts_item.items() if k not in ("lemma", "url_slug")}
            assert ts_item_clean == py_item, f"Drift detected for {lemma} entry #{i} ({py_item['headword']})"


def test_homonyms_with_numeric_suffixes_and_identical_stress_not_treated_as_heteronyms(
    monkeypatch, capsys, canonical_sum20_store,
):
    """Separate dictionary article numbers from headword before comparing stress (#8039).

    Ensures that homonyms with identical stress but distinct article numbers (e.g. ТЕ́СТ 1 and ТЕ́СТ 2)
    are not treated as heteronyms, and that numeric suffixes are stripped from headwords.
    """
    from scripts.lexicon import sum20_lookup

    synthetic_same_stress = {
        "lemma": "синтетичнийтест",
        "modern_sum20": [
            {
                "stressed_headword": "ТЕ́СТ 1",
                "grammar": "іменник",
                "senses": [{"definition": "Перше значення тесту"}],
            },
            {
                "stressed_headword": "ТЕ́СТ 2",
                "grammar": "іменник",
                "senses": [{"definition": "Друге значення тесту"}],
            },
        ],
        "soviet_colonization_context": None,
    }

    monkeypatch.setattr(
        sum20_lookup,
        "lookup_decolonized_heteronym_evidence",
        lambda lemma: synthetic_same_stress,
    )
    result_same = enrich_heteronyms.build_heteronyms_for_lemma("синтетичнийтест")
    assert result_same is None

    synthetic_diff_stress = {
        "lemma": "синтетичнийтест",
        "modern_sum20": [
            {
                "stressed_headword": "ТЕ́СТ 1",
                "grammar": "іменник",
                "senses": [{"definition": "Перше значення тесту"}],
            },
            {
                "stressed_headword": "ТЕСТІ́ 2",
                "grammar": "іменник",
                "senses": [{"definition": "Друге значення тесту"}],
            },
        ],
        "soviet_colonization_context": None,
    }

    monkeypatch.setattr(
        sum20_lookup,
        "lookup_decolonized_heteronym_evidence",
        lambda lemma: synthetic_diff_stress,
    )
    result_diff = enrich_heteronyms.build_heteronyms_for_lemma("синтетичнийтест")
    assert result_diff is not None
    assert len(result_diff) == 2
    assert result_diff[0]["headword"] == "ТЕ́СТ"
    assert result_diff[1]["headword"] == "ТЕСТІ́"

    # Scanner classification uses actual live official rows, never the mocked
    # modern_sum20 bundle, curated early returns, mirrors, or SUM-11 text.
    with sqlite3.connect(canonical_sum20_store) as conn:
        conn.executemany(
            "INSERT INTO sum20_articles (wordid, normalized_lookup_key, stressed_headword, official_url, "
            "headword, article_html, article_text, definition_text, fetched_at, content_sha256, parser_version, "
            "quarantine_reason) VALUES (?, ?, ?, ?, '', '', '', '', 'fixture', 'fixture', ?, ?)",
            [
                (1, "same", "SÁME 1", "fixture:1", "fixture", ""),
                (2, "same", "SÀME 2", "fixture:2", "fixture", ""),
                (3, "candidate", "CÁNDIDATE 1", "fixture:3", "fixture", ""),
                (4, "candidate", "CANDIDÁTE 2", "fixture:4", "fixture", ""),
                (5, "candidate", "CÁNDIDATE 3", "fixture:5", "fixture", ""),
                (6, "same", "SAMÉ", "fixture:6", "fixture", "quarantined"),
                (7, "same", "SAMÉ", "fixture:7", "v1-official-codification", ""),
                (8, "unlabelled", "", "fixture:8", "fixture", ""),
                (9, "article", "ÁRTICLE", "fixture:9", "fixture", ""),
            ],
        )
        conn.execute("UPDATE sum20_articles SET article_text = 'ÁRTICLE, ARTÍCLE' WHERE wordid = 9")
        conn.execute("CREATE TABLE sum20_slovnyk_articles (lemma TEXT, text TEXT, role TEXT)")
        conn.execute("INSERT INTO sum20_slovnyk_articles VALUES ('same', 'SÁME SAMÉ', 'mirror_candidate')")
        conn.execute("CREATE TABLE sum11 (word TEXT, definition TEXT)")
        conn.execute("INSERT INTO sum11 VALUES ('same', 'SÁME SAMÉ')")
    monkeypatch.setattr(enrich_heteronyms, "ROOT", canonical_sum20_store.parent)
    monkeypatch.setattr(enrich_heteronyms, "CURATED_HETERONYMS", {"candidate": [{}, {}], "missing": [{}, {}]})
    monkeypatch.setattr("sys.argv", ["enrich_heteronyms.py", "--scan"])
    assert enrich_heteronyms.main() == 0
    scan = json.loads(capsys.readouterr().out)
    assert scan["read_status"] == "COMPLETE"
    assert scan["coverage_status"] == "candidate_evidence_only"
    assert scan["parent_denominator"] == {"groups": 2, "variants": 4}
    assert scan["live_rows"] == 7
    assert scan["live_lookup_keys"] == {"count": 4, "keys": ["article", "candidate", "same", "unlabelled"]}
    assert scan["candidate_groups"] == {"count": 1, "keys": ["candidate"]}
    assert scan["candidate_groups_in_curated"] == scan["candidate_groups"]
    assert scan["candidate_groups_outside_curated"] == {"count": 0, "keys": []}
    assert scan["curated_groups_without_candidate_evidence"] == {"count": 1, "keys": ["missing"]}
    assert scan["unresolved_lookup_groups"] == {"count": 0, "keys": []}
    assert scan["unresolved_row_wordids"] == []
    assert scan["groups"]["same"]["state"] == "no_distinct_stress_evidence"
    assert scan["groups"]["article"]["state"] == "no_distinct_stress_evidence"
    assert scan["rows"][0] == {
        "wordid": 1, "normalized_lookup_key": "same", "stressed_headword": "SÁME 1",
        "official_url": "fixture:1", "parser_version": "fixture", "lookup_groups": ["same"],
    }
    assert scan["source"]["custody"] == "open_sum20/read-only"
    assert len(scan["source"]["rows_sha256"]) == 64
    # Candidate residual is a set difference, even with more curated groups.
    monkeypatch.setattr(enrich_heteronyms, "CURATED_HETERONYMS", {"missing": [{}, {}]})
    assert enrich_heteronyms.scan_modern_candidates()["candidate_groups_outside_curated"] == {
        "count": 1, "keys": ["candidate"],
    }


def test_build_heteronyms_for_lemma_preserves_all_homonyms_when_stresses_differ(
    monkeypatch, capsys, canonical_sum20_store,
):
    """Verify that when multiple articles share stress but at least one differs, ALL articles are preserved."""
    from scripts.lexicon import sum20_lookup

    synthetic_three_articles = {
        "lemma": "синтетичнийтест",
        "modern_sum20": [
            {
                "stressed_headword": "ТЕ́СТ 1",
                "grammar": "іменник",
                "senses": [{"definition": "Перше значення тесту"}],
            },
            {
                "stressed_headword": "ТЕ́СТ 2",
                "grammar": "іменник",
                "senses": [{"definition": "Друге значення тесту"}],
            },
            {
                "stressed_headword": "ТЕСТІ́ 3",
                "grammar": "іменник",
                "senses": [{"definition": "Третє значення тесту"}],
            },
        ],
        "soviet_colonization_context": None,
    }

    monkeypatch.setattr(
        sum20_lookup,
        "lookup_decolonized_heteronym_evidence",
        lambda lemma: synthetic_three_articles,
    )
    result = enrich_heteronyms.build_heteronyms_for_lemma("синтетичнийтест")
    assert result is not None
    assert len(result) == 3
    assert result[0]["headword"] == "ТЕ́СТ"
    assert result[0]["gloss"] == "Перше значення тесту"
    assert result[1]["headword"] == "ТЕ́СТ"
    assert result[1]["gloss"] == "Друге значення тесту"
    assert result[2]["headword"] == "ТЕСТІ́"
    assert result[2]["gloss"] == "Третє значення тесту"

    # Prefix matches must expose overlapping custody rather than silently
    # inventing a partition or double-counting these rows as candidates.
    with sqlite3.connect(canonical_sum20_store) as conn:
        conn.executemany(
            "INSERT INTO sum20_articles (wordid, normalized_lookup_key, stressed_headword, official_url, "
            "headword, article_html, article_text, definition_text, fetched_at, content_sha256, parser_version) "
            "VALUES (?, ?, ?, ?, '', '', '', '', 'fixture', 'fixture', 'fixture')",
            [(1, "prefix", "PRÉFIX", "fixture:1"), (2, "prefix 2", "PREFÍX 2", "fixture:2"),
             (3, "", "", "fixture:3")],
        )
    monkeypatch.setattr(enrich_heteronyms, "ROOT", canonical_sum20_store.parent)
    scan = enrich_heteronyms.scan_modern_candidates()
    assert scan["coverage_status"] == "UNKNOWN"
    assert scan["candidate_groups"] == {"count": 0, "keys": []}
    assert scan["unresolved_lookup_groups"] == {"count": 2, "keys": ["prefix", "prefix 2"]}
    assert scan["unresolved_row_wordids"] == [2, 3]
    assert scan["rows"][1]["lookup_groups"] == ["prefix", "prefix 2"]
    assert scan["rows"][2]["lookup_groups"] == []

    monkeypatch.setattr("sys.argv", ["enrich_heteronyms.py", "--scan"])
    # An available empty schema is a completed read with no evidence, not a
    # dictionary-validity verdict. A missing schema or refused store is UNKNOWN.
    with sqlite3.connect(canonical_sum20_store) as conn:
        conn.execute("DELETE FROM sum20_articles")
    assert enrich_heteronyms.main() == 0
    empty = json.loads(capsys.readouterr().out)
    assert empty["live_rows"] == 0
    assert empty["candidate_groups"] == {"count": 0, "keys": []}
    assert empty["curated_groups_without_candidate_evidence"]["count"] == len(enrich_heteronyms.CURATED_HETERONYMS)
    with sqlite3.connect(canonical_sum20_store) as conn:
        conn.execute("ALTER TABLE sum20_articles RENAME TO unavailable_articles")
    assert enrich_heteronyms.main() == 1
    unknown = json.loads(capsys.readouterr().out)
    assert unknown == {"read_status": "UNKNOWN", "coverage_status": "UNKNOWN",
                       "reason": "sum20_articles_schema_unavailable", "owner": "official SUM-20 store custodian"}
    monkeypatch.setenv("LU_SOURCES_DB", str(canonical_sum20_store.parent / "missing.sqlite"))
    assert enrich_heteronyms.main() == 1
    assert json.loads(capsys.readouterr().out)["reason"] == "store_missing"

    # An SQL read failure must not become a successful empty inventory.
    with sqlite3.connect(canonical_sum20_store) as conn:
        conn.execute("CREATE TABLE sum20_articles (wordid, normalized_lookup_key, stressed_headword, official_url, "
                     "parser_version, quarantine_reason)")
        conn.execute("INSERT INTO sum20_articles VALUES (1, 'fixture', '', '', 'fixture', '')")
    monkeypatch.setenv("LU_SOURCES_DB", str(canonical_sum20_store))
    from lu_machinery.lib.readonly_sqlite import open_readonly

    def refused_read(**kwargs):
        conn = open_readonly(canonical_sum20_store)
        conn.row_factory = sqlite3.Row
        conn.set_authorizer(lambda action, *args: sqlite3.SQLITE_DENY if action == sqlite3.SQLITE_READ else sqlite3.SQLITE_OK)
        return conn

    monkeypatch.setattr(enrich_heteronyms, "open_sum20", refused_read)
    assert enrich_heteronyms.main() == 1
    assert json.loads(capsys.readouterr().out)["reason"] == "sum20_articles_read_unavailable"


ULIF_SOURCE = source_heteronyms.ULIF_LABEL


def _ulif(*heads: str, status: str = "ok") -> str:
    """A ``query_ulif_records`` reply with one entry per stressed headword; without any, an answered miss or an outage."""
    entries = [{"canonical_headword": head, "grammatical_label": "іменник чоловічого роду", "status": status,
                "verified": status == "ok", "sections": {}} for head in heads]
    return json.dumps({"records": [{"word": "fixture", "status": status, "entries": entries,
                                    "authoritative": status == "not_found"}], "local_copy": {"complete": True}})


def _in_vesum(definition: str) -> list[str]:
    return []


def _vts(text: str) -> dict[str, str]:
    return {"word": "fixture", "source_url": "https://slovnyk.me/dict/vts/fixture", "text": text,
            "content_sha256": hashlib.sha256(text.encode()).hexdigest()}


SUM20_REPLY = """**Official СУМ-20 entries for 'атлас'**

**А́ТЛАС** (ч., іст.)
**Source**: Словник української мови у 20 томах
**URL**: https://sum20ua.com/?wordid=1824
1. Збірник карт
2. Збірник таблиць
— Анатомічний атлас

**АТЛА́С 1** (ч.)
**Source**: Словник української мови у 20 томах
**URL**: https://sum20ua.com/?wordid=1825
1. Тканина
2. перен. Шовкова тканина

**АТЛАС** — mirror · differs_from_official
**URL**: https://slovnyk.me/dict/newsum/fixture
1. Копія
"""


def test_no_group_or_variant_is_lost_between_the_shown_and_held_files() -> None:
    """Defect: a run or a hand edit drops a checked pair without a recorded reason (#8964)."""
    groups = source_heteronyms.read_groups()
    assert (len(groups), sum(map(len, groups.values()))) == (420, 841)
    held = json.loads(source_heteronyms.HELD_PATH.read_text(encoding="utf-8"))["groups"]
    assert all(group["reason"] and all(variant["reason"] for variant in group["variants"]) for group in held.values())


def test_every_shown_heteronym_has_a_modern_source() -> None:
    """Defect: a shown meaning, example or stress rests on a Soviet or unnamed source (#8964)."""
    hosts = {"СУМ-20": "https://sum20ua.com/", "ВТС": "https://slovnyk.me/dict/vts/"}
    for lemma, entries in enrich_heteronyms.CURATED_HETERONYMS.items():
        heads = [entry["headword"] for entry in entries]
        assert len(set(heads)) == len(heads) >= 2, lemma
        for entry in entries:
            assert entry["headword"].replace("\u0301", "") == lemma
            assert entry["stress"]["form"] == entry["headword"]
            assert entry["stress"]["source"] in {ULIF_SOURCE, "СУМ-20"}
            assert entry["definition_cards"] and entry["examples"] == []
            for card in entry["definition_cards"]:
                assert card["source_url"].startswith(hosts[card["source"]]), entry["headword"]
                assert card["definitions"] and all(card["definitions"])
            assert not {"soviet_colonization_context", "distinction_note", "meaning"} & set(entry), lemma
            # Base synonyms belong to only one of the stresses, so neither may borrow them.
            assert entry["sections"] == {"synonyms": None, "antonyms": None}


def test_vts_homonyms_keep_their_own_stress_and_meaning() -> None:
    """Defect: the meaning or usage label of one stress is shown under the other."""
    article = _vts(
        "fixture I з`амок-мка, ч. 1》 Укріплене житло феодала. || Великий будинок; палац. "
        "2》 заст., рідко. Тюремна будівля; тюрма. II зам`ок-мка, ч., зах. 1》 у сполуч. На замок: Фраза. "
        "2》 Пристрій для замикання (див. двері) і т. ін. Під замком. Джерело: ВТС на Slovnyk.me"
    )
    parsed = source_heteronyms.parse_vts(article, "замок")
    assert [(part["head"], part["definitions"]) for part in parsed] == [
        ("за́мок", ["Укріплене житло феодала.", "заст., рідко. Тюремна будівля; тюрма."]),
        ("замо́к", ["зах. Пристрій для замикання (див. двері) і т. ін."]),
    ]


def test_vts_noun_sense_keeps_its_grammar_label_and_adverb_form_is_left_out() -> None:
    """Defect: the main noun sense of an adjective disappears, or an inflected form's sense is given to the headword."""
    article = _vts("наречений I нареч`ений-а, -е. 1》 Те саме, що названий. 2》 у знач. ім. наречений, -ного, ч. Чоловік. "
                   "3》 у знач. присл. нареченим. По дорозі.")
    assert source_heteronyms.parse_vts(article, "наречений")[0]["definitions"] == [
        "Те саме, що названий.", "у знач. ім. Чоловік."]


def test_vts_article_with_unreadable_homonym_numbers_gives_no_meaning() -> None:
    """Defect: numbered homonyms that cannot be told apart are attached to a guessed stress."""
    for text in ("замок I з`амок-мка, ч. Житло. III зам`ок-мка, ч. Пристрій.",
                 "замок I з`амок-мка, ч. Житло. II зам`ку, присл. Пристрій.",
                 "замок з`амок I -мка, ч. Житло. II -мка, ч. Пристрій."):
        assert [(part["head"], part["definitions"], part["unclear"])
                for part in source_heteronyms.parse_vts(_vts(text), "замок")] == [("за́мок", [], True)]
    assert source_heteronyms.parse_vts(None, "замок") == []


def test_sum20_uses_official_articles_and_never_a_merged_label() -> None:
    """Defect: a mirror copy or a merged sub-sense label is quoted as СУМ-20, or the label of the headword is lost."""
    both = ["іст. Збірник карт", "іст. Збірник таблиць"]
    assert source_heteronyms.parse_sum20(SUM20_REPLY) == [
        {"head": "а́тлас", "url": "https://sum20ua.com/?wordid=1824", "aspect": set(), "partial": both, "definitions": both},
        {"head": "атла́с", "url": "https://sum20ua.com/?wordid=1825", "aspect": set(), "partial": ["Тканина"], "definitions": []},
    ]


def test_group_is_shown_only_with_two_confirmed_and_different_variants() -> None:
    """Defect: a pair is shown although one stress or one meaning has no modern source."""
    heads = ["а́тлас", "атла́с"]
    both = _vts("атлас I `атлас-у, ч. Збірник карт. II атл`ас-у, ч. Шовкова тканина.")
    replies = {"ulif": _ulif(*heads), "sum20": "No official СУМ-20 entries"}
    kept, held = source_heteronyms.check_group("атлас", heads, replies, both, _in_vesum)
    assert [entry["definition_cards"][0]["definitions"] for entry in kept] == [["Збірник карт."], ["Шовкова тканина."]]
    assert held == {}

    kept, held = source_heteronyms.check_group("атлас", heads, {**replies, "ulif": _ulif("а́тлас")}, both, _in_vesum)
    assert kept == []
    assert {variant["headword"]: variant["reason"] for variant in held["variants"]} == {
        "а́тлас": "confirmed, but the group is held",
        "атла́с": "stressed form is not a headword in ULIF or СУМ-20",
    }

    # A usage label or a trailing sense number does not tell a learner the two words apart.
    for text in ("атлас I `атлас-у, ч., розм. Дія за знач. атласити. II атл`ас-у, ч. Дія за знач. атласити 1-3).",
                 "атлас I `атлас-у, ч. Прикм. до вугор I. II атл`ас-у, ч. Прикм. до вугор II."):
        kept, held = source_heteronyms.check_group("атлас", heads, replies, _vts(text), _in_vesum)
        assert kept == [] and "does not tell the stresses apart" in held["reason"]

    # Two stress marks in one headword are two readings. A learner would read them as one word with two stresses.
    two = ["а́тла́с", "атла́с"]
    kept, held = source_heteronyms.check_group("атлас", two, {**replies, "ulif": _ulif(*two)}, both, _in_vesum)
    assert kept == [] and held["variants"][0]["reason"] == "ULIF prints two stresses in one headword"

    kept, held = source_heteronyms.check_group("атлас", heads, replies, None, _in_vesum)
    assert kept == [] and held["stressed_headwords_found"]["vts"] == "no stored article"


def test_meaning_of_the_other_aspect_is_not_shown_under_a_stress() -> None:
    """Defect: ВТС prints the perfective meaning under the imperfective stress, as it does for відкидати."""
    heads = ["відкида́ти", "відки́дати"]
    entries = [{"canonical_headword": head, "grammatical_label": f"дієслово {aspect} виду", "status": "ok", "verified": True,
                "sections": {}} for head, aspect in zip(heads, ("недоконаного", "доконаного"), strict=True)]
    replies = {"ulif": json.dumps({"records": [{"word": "fixture", "status": "ok", "entries": entries}],
                                   "local_copy": {"complete": True}}), "sum20": "No official СУМ-20 entries"}
    right = ("відкидати I відкид`ати-аю, -аєш, недок., відкинути, -ну, док. 1》 Кидати вбік. 2》 Відводити геть. "
             "II відк`идати-аю, -аєш, док. Відкинути за кілька разів.")
    swapped = right.replace("відкид`ати", "X").replace("відк`идати", "відкид`ати").replace("X", "відк`идати")
    kept, _ = source_heteronyms.check_group("відкидати", heads, replies, _vts(right), _in_vesum)
    assert [entry["short_label"] for entry in kept] == ["Кидати вбік.", "Відкинути за кілька разів."]
    kept, held = source_heteronyms.check_group("відкидати", heads, replies, _vts(swapped), _in_vesum)
    assert kept == [] and {variant["reason"] for variant in held["variants"]} == {
        "the dictionaries disagree on which stress has which aspect"}


def test_old_spellings_of_a_stressed_form_find_their_dictionary_headword() -> None:
    """Defect: a confirmed stress is called missing, because the old list has two marks or ULIF has a capital letter."""
    found = {"ulif": source_heteronyms.parse_ulif(_ulif("на́тяжка", "натя́жка", "Ма́сниця", "бо́втну́ти")), "sum20": []}
    assert source_heteronyms.single_reading("на́тя́жка", ["на́тя́жка", "натя́жка"], found) == "на́тяжка"
    assert source_heteronyms.single_reading("бо́втну́ти", ["бо́втну́ти"], found) == "бо́втну́ти"
    assert source_heteronyms.has_stress("ма́сниця", found)


def test_short_label_is_cut_at_a_complete_word() -> None:
    """Defect: the tab text ends on a preposition or inside an open bracket."""
    long = "а" * 100
    assert source_heteronyms._short(f"{long} слово для {long}") == f"{long} слово…"
    assert source_heteronyms._short(f"{long} слово (про щось {long})") == f"{long} слово…"
    labels = [entry["short_label"] for entries in enrich_heteronyms.CURATED_HETERONYMS.values() for entry in entries]
    assert all(label.count("(") == label.count(")") for label in labels if label.endswith("…"))
    assert not {label[:-1].split()[-1] for label in labels if label.endswith("…")} & source_heteronyms.FUNCTION_WORDS


def test_definition_with_a_word_outside_vesum_is_not_shown(monkeypatch) -> None:
    """Defect: a Russianism in the wording of a dictionary is shown to a learner as Ukrainian."""
    server = source_heteronyms.Sources()
    absent = {"гвоздь", "рожево-синій", "кристалічний"}
    monkeypatch.setattr(server, "call", lambda tool, arguments: "\n".join(
        f"- **{word}** — {'NOT FOUND' if word.lower() in absent else 'FOUND (1 analysis)'}" for word in arguments["words"]))
    assert server.missing("Рожево-синій, у знач. ім. Зменш. до гвоздь II.") == ["гвоздь"]
    assert server.missing("Який не працює в даний момент; рідкокристалічний.") == ["даний"]

    heads = ["а́тлас", "атла́с"]
    replies = {"ulif": _ulif(*heads), "sum20": "No official СУМ-20 entries"}
    vts = _vts("атлас I `атлас-у, ч. 1》 Гвоздь у стіні. 2》 Частина цієї речі. 3》 Збірник карт. II атл`ас-у, ч. Шовкова тканина.")
    kept, held = source_heteronyms.check_group("атлас", heads, replies, vts, server.missing)
    assert [entry["definition_cards"][0]["definitions"] for entry in kept] == [["Збірник карт."], ["Шовкова тканина."]]

    vts = _vts("атлас I `атлас-у, ч. Гвоздь у стіні. II атл`ас-у, ч. Шовкова тканина.")
    kept, held = source_heteronyms.check_group("атлас", heads, replies, vts, server.missing)
    assert kept == [] and held["variants"][0]["reason"].endswith(": Гвоздь")

    monkeypatch.setattr(server, "call", lambda tool, arguments: "database is not ready")
    with pytest.raises(source_heteronyms.LookupUnavailable):
        server.missing("Новий текст.")


def test_every_word_of_every_shown_definition_was_found_in_vesum() -> None:
    """Defect: an edit or a new definition brings a word that nobody looked up in ВЕСУМ (#8964)."""
    found = set(json.loads(source_heteronyms.HELD_PATH.read_text(encoding="utf-8"))["words_found_in_vesum"])
    texts = [text for entries in enrich_heteronyms.CURATED_HETERONYMS.values() for entry in entries
             for card in entry["definition_cards"] for text in card["definitions"]]
    shown = {word for text in texts for word in source_heteronyms.checked_words(text)}
    assert shown == found
    assert not {"гвоздь", "захоплюючий", "розових", "зазнайство", "Судорожно"} & shown
    assert [text for text in texts if source_heteronyms.calques(text)] == []
    heads = [entry["headword"] for entries in enrich_heteronyms.CURATED_HETERONYMS.values() for entry in entries]
    assert [head for head in heads if head.count("\u0301") != 1] == []
    assert not {"недіючий", "світок", "навидіти", "тучний"} & set(enrich_heteronyms.CURATED_HETERONYMS)


def test_unavailable_dictionary_is_an_error_not_a_miss(tmp_path: Path, monkeypatch, capsys) -> None:
    """Defect: an outage is recorded as "not in the dictionary", so confirmed pairs vanish from the page."""
    with pytest.raises(source_heteronyms.LookupUnavailable):
        source_heteronyms.parse_ulif(_ulif("а́тлас", status="unavailable"))
    with pytest.raises(source_heteronyms.LookupUnavailable):
        source_heteronyms.parse_ulif(_ulif(status="unavailable"))
    assert source_heteronyms.parse_ulif(_ulif(status="not_found")) == []
    with pytest.raises(source_heteronyms.LookupUnavailable):
        source_heteronyms.parse_sum20("")
    assert source_heteronyms.parse_ulif(_ulif("Гвоздик", status="not_found")) == []

    server = source_heteronyms.Sources()
    for reply in ("No official СУМ-20 entries", "**СУМ-20 mirror entries for 'атлас'**\n\n**АТЛАС** — mirror"):
        monkeypatch.setattr(server, "call", lambda tool, arguments, reply=reply: reply)
        with pytest.raises(source_heteronyms.LookupUnavailable):
            server.lookup("замок")

    kept, held, export = (tmp_path / name for name in ("kept.json", "held.json", "vts.jsonl"))
    kept.write_text(json.dumps({"замок": [{"headword": "за́мок"}]}), encoding="utf-8")
    held.write_text(json.dumps({"groups": {}}), encoding="utf-8")
    export.write_text(json.dumps({**_vts("замок"), "text": "changed"}) + "\n", encoding="utf-8")
    before = kept.read_bytes(), held.read_bytes()
    monkeypatch.setattr(source_heteronyms, "KEPT_PATH", kept)
    monkeypatch.setattr(source_heteronyms, "HELD_PATH", held)
    monkeypatch.setattr("sys.argv", ["source_heteronyms.py", "--vts", str(export)])
    assert source_heteronyms.main() == 1
    assert "UNAVAILABLE" in capsys.readouterr().err
    assert (kept.read_bytes(), held.read_bytes()) == before
