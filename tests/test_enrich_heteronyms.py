"""Unit tests for Word Atlas heteronym disambiguation (scripts/lexicon/enrich_heteronyms.py)."""

from __future__ import annotations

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


def test_held_word_does_not_come_back_through_the_sum20_fallback(monkeypatch) -> None:
    """Defect: a held pair returns from СУМ-20, because the fallback does not know the held words (#8964)."""
    from scripts.lexicon import sum20_lookup

    articles = [{"stressed_headword": head, "senses": [{"definition": head}]} for head in ("ТЕ́СТИ", "ТЕСТИ́")]
    monkeypatch.setattr(sum20_lookup, "lookup_decolonized_heteronym_evidence", lambda lemma: {"modern_sum20": articles})
    assert len(enrich_heteronyms.build_heteronyms_for_lemma("синтетичнийтест") or []) == 2
    for word in ("копний", "відклад", "провід", "Копний", "ко́пний"):
        assert enrich_heteronyms.build_heteronyms_for_lemma(word) is None, word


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


def _ulif(*records: tuple[str, str], status: str = "ok", complete: bool = True) -> str:
    """A ``query_ulif_records`` reply; without records, an answered miss or an outage."""
    entries = [{"canonical_headword": head, "grammatical_label": "іменник чоловічого роду", "sense_gloss": meaning,
                "status": status, "verified": status == "ok", "sections": {}} for head, meaning in records]
    return json.dumps({"records": [{"word": "fixture", "status": status, "entries": entries,
                                    "authoritative": status == "not_found"}], "local_copy": {"complete": complete}})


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


def _check(*records: tuple[str, str], word: str = "атлас", sum20: str = "No official СУМ-20 entries"):
    """Shown meanings per stressed headword, and the reason when the group is held."""
    sides, reason = source_heteronyms.check_group(word, source_heteronyms.parse_ulif(_ulif(*records)),
                                                  source_heteronyms.parse_sum20(sum20))
    return {side["headword"]: [(card["source"], card["definitions"]) for card in side["definition_cards"]]
            for side in sides}, reason


ULIF = "«Словники України»"


def test_every_group_is_either_shown_from_a_named_source_or_held_with_a_reason() -> None:
    """Defect: a hand edit adds a pair without a source, with one stress twice, or both shows and holds it (#8964)."""
    hosts = {"СУМ-20": "https://sum20ua.com/", ULIF: "https://lcorp.ulif.org.ua/"}
    held = json.loads(source_heteronyms.HELD_PATH.read_text(encoding="utf-8"))
    assert all(group["reason"] for group in held.values())
    assert not set(held) & set(enrich_heteronyms.CURATED_HETERONYMS)
    assert {word: held[word]["reason"] for word in source_heteronyms.READ_AND_HELD} == source_heteronyms.READ_AND_HELD
    for word, sides in enrich_heteronyms.CURATED_HETERONYMS.items():
        heads = [side["headword"] for side in sides]
        assert len(set(heads)) == len(heads) >= 2, word
        for side in sides:
            assert source_heteronyms.plain(side["headword"]) == word
            assert side["headword"].count("\u0301") == 1
            assert side["definition_cards"] and side["examples"] == []
            for card in side["definition_cards"]:
                assert card["source_url"].startswith(hosts[card["source"]]), side["headword"]
                assert card["definitions"] and all(card["definitions"])
            # Base synonyms belong to only one of the stresses, so neither may borrow them.
            assert side["sections"] == {"synonyms": None, "antonyms": None}


def test_meaning_is_the_ulif_text_word_for_word_before_sum20() -> None:
    """Defect: СУМ-20 replaces a meaning that ULIF has, or the ULIF text is changed (decision 1)."""
    shown, _ = _check(("а́тлас", "(альбом (карт); книга - розм.)"), ("атла́с", "(тканина)"), sum20=SUM20_REPLY)
    assert shown == {"а́тлас": [(ULIF, ["альбом (карт); книга - розм."])], "атла́с": [(ULIF, ["тканина"])]}


def test_sum20_fills_only_a_missing_ulif_meaning() -> None:
    """Defect: a mirror, a merged label or the article of the other stress fills a gap, or a side stays empty (decision 2)."""
    shown, _ = _check(("а́тлас", ""), ("атла́с", ""), sum20=SUM20_REPLY)
    assert shown == {"а́тлас": [("СУМ-20", ["іст. Збірник карт", "іст. Збірник таблиць"])],
                     "атла́с": [("СУМ-20", ["Тканина"])]}
    shown, reason = _check(("а́тлас", "(альбом)"), ("атла́с", ""))
    assert shown == {} and reason.startswith("ULIF prints no meaning for атла́с, and our copy")
    shown, reason = _check(("а́тлас", "(альбом)"), ("атла́с", ""), sum20=SUM20_REPLY.replace("1. Тканина", "1. розм. Тканина"))
    assert shown == {} and "prints a label" in reason


@pytest.mark.parametrize(("records", "reason"), [
    ([("а́тлас", "(альбом)"), ("а́тлас", "(книга)")], "one stress only"),
    ([("а́тла́с", "(альбом)"), ("атла́с", "(тканина)")], "ULIF allows both stresses: а́тла́с"),
    ([("А́тлас", "(річка в Україні)"), ("атла́с", "(тканина)")], "only as a name: а́тлас"),
    ([("а́тлас", "(тканина)"), ("атла́с", "(тканина)")], "does not tell"),
    ([("а́тлас", "(старіший; вищий)"), ("атла́с", "(вищий)")], "does not tell"),
    ([("а́тлас", "(від: за́города)"), ("атла́с", "(від: загоро́да)")], "does not tell"),
    ([("а́тлас", "(альбом)"), ("атла́с", "(те ж, що 'атла́с')")], "does not tell"),
])
def test_group_without_two_stresses_and_two_meanings_is_held(records, reason) -> None:
    """Defect: a learner is shown a pair whose stress or meaning does not differ (decision 4)."""
    shown, found = _check(*records)
    assert shown == {} and reason in found


def test_group_with_two_stresses_and_two_meanings_is_shown() -> None:
    """Defect: a name, a second meaning or a plain pointer hides a good pair (decision 4)."""
    shown, _ = _check(("А́тлас", "(річка в Україні)"), ("а́тлас", "(альбом)"), ("а́тлас", "(книга)"), ("атла́с", "(тканина)"))
    assert shown == {"а́тлас": [(ULIF, ["альбом", "книга"])], "атла́с": [(ULIF, ["тканина"])]}
    for records in ([("а́тлас", "(від: во́ло)"), ("атла́с", "(від: віл)")],
                    [("а́тлас", "(від: жир - масть у картах)"), ("атла́с", "(від: жир - речовина)")]):
        assert len(_check(*records)[0]) == 2
    assert list(_check(("Ма́сниця", "(свято)"), ("масни́ця", "(посудина)"), word="масниця")[0]) == ["Ма́сниця", "масни́ця"]


def test_unavailable_dictionary_stops_the_run_and_is_never_a_miss(tmp_path: Path, monkeypatch, capsys) -> None:
    """Defect: an outage is recorded as "not in the dictionary", so confirmed pairs vanish from the page (decision 6)."""
    for reply in (_ulif(("а́тлас", ""), status="unavailable"), _ulif(status="unavailable"),
                  _ulif(("а́тлас", "(альбом)"), complete=False)):
        with pytest.raises(source_heteronyms.LookupUnavailable):
            source_heteronyms.parse_ulif(reply)
    assert source_heteronyms.parse_ulif(_ulif(status="not_found")) == []
    with pytest.raises(source_heteronyms.LookupUnavailable):
        source_heteronyms.parse_sum20("")

    server = source_heteronyms.Sources()
    for reply in ("No official СУМ-20 entries", "**СУМ-20 mirror entries for 'атлас'**\n\n**АТЛАС** — mirror"):
        monkeypatch.setattr(server, "call", lambda tool, arguments, reply=reply: reply)
        with pytest.raises(source_heteronyms.LookupUnavailable):
            server.lookup("замок")

    kept, held = tmp_path / "kept.json", tmp_path / "held.json"
    kept.write_text('{"замок": []}', encoding="utf-8")
    held.write_text("{}", encoding="utf-8")

    def outage(self, tool, arguments):
        raise source_heteronyms.LookupUnavailable(tool)

    monkeypatch.setattr(source_heteronyms.Sources, "call", outage)
    monkeypatch.setattr(source_heteronyms, "KEPT_PATH", kept)
    monkeypatch.setattr(source_heteronyms, "HELD_PATH", held)
    monkeypatch.setattr("sys.argv", ["source_heteronyms.py"])
    assert source_heteronyms.main() == 1
    assert "UNAVAILABLE" in capsys.readouterr().err
    assert (kept.read_text(encoding="utf-8"), held.read_text(encoding="utf-8")) == ('{"замок": []}', "{}")


@pytest.mark.parametrize("writes", [0, 1, 2])
def test_interrupted_run_loses_no_word(tmp_path: Path, monkeypatch, writes: int) -> None:
    """Defect: a run stopped in or between its writes loses a word that changed files, or leaves a file that cannot be read."""
    kept, held = tmp_path / "kept.json", tmp_path / "held.json"
    kept.write_text('{"атлас": []}', encoding="utf-8")
    held.write_text('{"замок": {}}', encoding="utf-8")
    monkeypatch.setattr(source_heteronyms, "KEPT_PATH", kept)
    monkeypatch.setattr(source_heteronyms, "HELD_PATH", held)
    monkeypatch.setattr(source_heteronyms.Sources, "lookup", lambda self, word: ([], []))
    # Both words change files: атлас is held now and замок is shown.
    monkeypatch.setattr(source_heteronyms, "check_group",
                        lambda word, records, articles: ([{"headword": word}], "") if word == "замок" else ([], "reason"))
    monkeypatch.setattr("sys.argv", ["source_heteronyms.py"])
    write_text, done = Path.write_text, []

    def stop_after(self, text, **kwargs):
        if len(done) == writes:
            write_text(self, text[:5], **kwargs)
            raise KeyboardInterrupt
        done.append(self)
        return write_text(self, text, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", stop_after)
        with pytest.raises(KeyboardInterrupt):
            source_heteronyms.main()
    assert source_heteronyms.main() == 0
    assert (list(json.loads(kept.read_text(encoding="utf-8"))), list(json.loads(held.read_text(encoding="utf-8")))) == (["замок"], ["атлас"])
