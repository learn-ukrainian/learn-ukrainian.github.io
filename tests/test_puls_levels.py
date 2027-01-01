"""Tests for the shared PULS CEFR lookup, all five callers, and PULS ingest/check (#15303)."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

import pytest

from scripts.analytics.vocab_progression import PulsLookup
from scripts.atlas.a1_v9 import sources as a1_sources
from scripts.ingest import puls_ingest
from scripts.lexicon import curated_seed_atlas_admission as admission
from scripts.lexicon import enrich_manifest
from scripts.lexicon.puls_levels import (
    PulsIndex,
    clear_puls_index_cache,
    expand_stored_word,
    normalize_puls_pos,
    normalize_puls_query,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCES_SERVER_PATH = PROJECT_ROOT / ".mcp" / "servers" / "sources" / "server.py"


def _entry(
    idx: int,
    word: str,
    level: str,
    pos: str,
    guideword: str = "",
    kind: str = "значення",
) -> dict[str, str]:
    suffix = f": {guideword}" if guideword else ""
    return {
        "id": f"puls-{idx}",
        "word": word,
        "guideword": guideword,
        "level": level,
        "pos": pos,
        "type": kind,
        "text": f"{word} ({level}, {pos}){suffix}",
        "source": "PULS (puls.peremova.org)",
    }


FIXTURE_ENTRIES: list[dict[str, str]] = [
    _entry(1, "вже, уже", "A1", "прислівник"),
    _entry(2, "іти, йти", "A1", "дієслово (недок.)", "дієслова руху"),
    _entry(3, "п&#39;ять", "A1", "числівник"),
    _entry(4, "Привіт!", "A1", "вигук"),
    _entry(5, "рік", "A1", "іменник"),
    _entry(6, "вірш", "A2", "іменник"),
    _entry(7, "багаж", "A2", "іменник"),
    _entry(8, "Cпасибі!", "A2", "вигук"),  # Latin C (U+0043)
    _entry(9, "спасибі", "B2", "іменник"),
    _entry(10, "здоров&#39;я", "A1", "іменник"),
    _entry(11, "На здоров&#39;я!", "A2", ""),
    _entry(12, "Запам&#39;ятайте!", "A1", "вигук"),
    _entry(13, "дух", "C1", "іменник"),
    _entry(14, "дух", "B2", "іменник"),
    _entry(15, "мак", "B2", "іменник", "квітка"),
    _entry(16, "мак", "B1", "іменник", "спеція"),
    _entry(17, "камера схову", "B1", "іменник", kind="фраза"),
    _entry(18, "перед тим, як", "B1", "сполучник", kind="фраза"),
    _entry(19, "будь-який", "B1", "займенник"),
    _entry(20, "Як справи?", "A1", ""),
    _entry(21, "Люкс!", "B2", "вигук"),
    _entry(22, "люкс", "A2", "іменник"),
    _entry(23, "ітися, йтися", "A1", "дієслово"),
    _entry(24, "йтися", "B1", "дієслово"),
    _entry(25, "Земля", "B1", "іменник", "планета"),
    _entry(26, "земля", "A1", "іменник"),
    _entry(27, "OK!", "A1", "вигук"),
    _entry(28, "дорогий", "A1", "прикметник"),
    _entry(29, "дорогий", "A1", "прикметник"),
    _entry(30, "рука", "B2", "іменник"),
    _entry(31, "рука", "A1", "іменник", "частина тіла"),
]


def _load_sources_server() -> Any:
    mod_name = "_test_puls_sources_server"
    cached = sys.modules.get(mod_name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(mod_name, SOURCES_SERVER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def ingested_puls_db(tmp_path: Path) -> tuple[Path, Path]:
    clear_puls_index_cache()
    jsonl = tmp_path / "entries.jsonl"
    jsonl.write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in FIXTURE_ENTRIES) + "\n",
        encoding="utf-8",
    )
    db = tmp_path / "puls_fixture.db"
    report = puls_ingest.ingest_puls(jsonl, db, db_role="staging", create=True)
    assert report["ok"] is True
    return jsonl, db


def test_expand_stored_word_and_normalize_query() -> None:
    """Defect class: HTML entities, Latin lookalikes, trailing !?.…, variants, or apostrophes mis-expanded."""
    assert expand_stored_word("п&#39;ять") == (True, ["п'ять"])
    assert expand_stored_word("Запам&#39;ятайте!") == (True, ["запам'ятайте"])
    assert expand_stored_word("На здоров&#39;я!") == (True, ["На здоров'я!", "На здоров'я"])
    assert expand_stored_word("Як справи?") == (True, ["Як справи?", "Як справи"])
    assert expand_stored_word("Подивіться…") == (True, ["подивіться"])
    assert expand_stored_word("вже, уже") == (False, ["вже", "уже"])
    assert expand_stored_word("Привіт!") == (True, ["привіт"])
    assert expand_stored_word("Cпасибі!") == (True, ["спасибі"])
    assert expand_stored_word("OK!") == (True, ["ok"])
    assert expand_stored_word("камера схову") == (True, ["камера схову"])
    assert expand_stored_word("перед тим, як") == (True, ["перед тим, як"])
    assert normalize_puls_query("п’я́ть") == "п'ять"
    assert normalize_puls_query("пʼять") == "п'ять"
    assert normalize_puls_pos("дієслово (док.)") == "verb"
    assert normalize_puls_pos("іменник") == "noun"
    assert normalize_puls_pos("вигук") == "intj"


@pytest.mark.parametrize(
    ("word", "expected"),
    [
        ("вже", "A1"),
        ("уже", "A1"),
        ("іти", "A1"),
        ("йти", "A1"),
        ("п'ять", "A1"),
        ("п’ять", "A1"),
        ("пʼять", "A1"),
        ("привіт", "A1"),
        ("рік", "A1"),
        ("вірш", "A2"),
        ("багаж", "A2"),
        ("спасибі", "A2"),
        ("здоров'я", "A1"),
        ("здоров’я", "A1"),
        ("здоровʼя", "A1"),
        ("запам'ятайте", "A1"),
        ("дух", "B2"),
        ("мак", "B1"),
        ("люкс", "A2"),
        ("йтися", "B1"),
        ("рука", "A1"),
        ("земля", "A1"),
        ("камера", None),
        ("схову", None),
        ("перед", None),
        ("як", None),
        ("будь", None),
        ("ок", None),
    ],
)
def test_all_five_places_agree_on_puls_levels(
    ingested_puls_db: tuple[Path, Path],
    word: str,
    expected: str | None,
) -> None:
    """Defect class: one of the five PULS callers diverges on variants, apostrophes, exclamations, or phrases."""
    from wiki import sources_db

    _, db = ingested_puls_db
    server = _load_sources_server()
    conn = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        reader = a1_sources.SourceReaders.__new__(a1_sources.SourceReaders)
        reader.sources = conn
        assert reader.puls_level(word) == expected

        with sources_db.using_connection(conn):
            _content, envelope = asyncio.run(
                server.handle_dict_search({"query": word, "limit": 3}, "puls_cefr", "PULS CEFR")
            )
        mcp_hits = envelope["hits"]
        assert (mcp_hits[0]["level"] if mcp_hits else None) == expected

        enriched = enrich_manifest._puls_cefr(conn, word)  # type: ignore[arg-type]
        assert (enriched["level"] if enriched else None) == expected

        admitted = admission._puls_cefr_level(word, db)
        assert (admitted[0] if admitted else None) == expected

        lookup = PulsLookup(db)
        try:
            lookup.prefetch([word])
            assert lookup.level_for(word) == expected
        finally:
            lookup.close()
    finally:
        conn.close()


def test_own_rows_word_class_and_lowest_level_resolution(ingested_puls_db: tuple[Path, Path]) -> None:
    """Defect class: multiple own rows ignore caller word class or fail to return the lowest level."""
    _, db = ingested_puls_db
    conn = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)
    try:
        index = PulsIndex.from_connection(conn)
        # спасибі: A2 (interjection, Cпасибі!) by default or for interjection, B2 only for noun.
        assert index.level_for("спасибі") == "A2"
        assert index.level_for("спасибі", pos="вигук") == "A2"
        assert index.level_for("спасибі", pos="intj") == "A2"
        assert index.level_for("спасибі", pos="іменник") == "B2"
        assert index.level_for("спасибі", pos="noun") == "B2"
        # люкс: A2 (noun) by default or for noun, B2 for interjection.
        assert index.level_for("люкс") == "A2"
        assert index.level_for("люкс", pos="іменник") == "A2"
        assert index.level_for("люкс", pos="вигук") == "B2"
        # Multiple own rows of the same class pick the lowest level.
        assert index.level_for("дух") == "B2"
        assert index.level_for("дух", pos="іменник") == "B2"
        assert index.level_for("мак") == "B1"
        assert index.level_for("мак", pos="іменник") == "B1"
        # здоров'я and its phrase На здоров'я! stay distinct.
        assert index.level_for("здоров'я") == "A1"
        assert index.level_for("На здоров'я") == "A2"
        assert index.level_for("привіт") == "A1"
        assert index.level_for("привіт", pos="вигук") == "A1"
        # Unknown/unlisted POS falls back to lowest own level.
        assert index.level_for("привіт", pos="іменник") == "A1"
    finally:
        conn.close()


def test_puls_index_fails_closed_when_table_missing(tmp_path: Path) -> None:
    """Defect class: missing puls_cefr table raises instead of failing closed to no level."""
    db = tmp_path / "empty.db"
    conn = sqlite3.connect(db)
    try:
        index = PulsIndex.from_connection(conn)
        assert index.level_for("рік") is None
        assert index.rows_for("рік") == []
        assert enrich_manifest._puls_cefr(conn, "рік") is None  # type: ignore[arg-type]
    finally:
        conn.close()


def test_puls_ingest_keeps_verbatim_text_and_repeated_rows(ingested_puls_db: tuple[Path, Path]) -> None:
    """Defect class: ingest rewrites stored spellings or silently drops repeated-text source rows."""
    jsonl, db = ingested_puls_db
    conn = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)
    try:
        stored_words = [row[0] for row in conn.execute("SELECT word FROM puls_cefr ORDER BY id").fetchall()]
    finally:
        conn.close()
    assert len(stored_words) == len(FIXTURE_ENTRIES)
    assert "п&#39;ять" in stored_words
    assert "Cпасибі!" in stored_words
    assert stored_words.count("дорогий") == 2

    report = puls_ingest.check_puls(jsonl, db)
    assert report["ok"] is True
    assert report["file"]["rows"] == len(FIXTURE_ENTRIES)
    assert report["table"]["rows"] == len(FIXTURE_ENTRIES)
    assert report["missing_from_table_count"] == 0
    assert report["extra_in_table_count"] == 0


def test_puls_check_fails_when_one_row_is_removed(ingested_puls_db: tuple[Path, Path]) -> None:
    """Defect class: AC-05 parity check passes after a row (unique or duplicate-text) is deleted."""
    jsonl, db = ingested_puls_db
    conn = sqlite3.connect(db)
    try:
        with conn:
            conn.execute("DELETE FROM puls_cefr WHERE id = (SELECT id FROM puls_cefr WHERE word = 'дорогий' LIMIT 1)")
    finally:
        conn.close()

    report = puls_ingest.check_puls(jsonl, db)
    assert report["ok"] is False
    assert report["file"]["rows"] == len(FIXTURE_ENTRIES)
    assert report["table"]["rows"] == len(FIXTURE_ENTRIES) - 1
    assert report["missing_from_table_count"] == 1
    assert puls_ingest.main(["check", "--jsonl", str(jsonl), "--db", str(db)]) == 1


def test_puls_check_fails_when_level_differs(ingested_puls_db: tuple[Path, Path]) -> None:
    """Defect class: parity check only compares total row count and misses a changed level."""
    jsonl, db = ingested_puls_db
    conn = sqlite3.connect(db)
    try:
        with conn:
            conn.execute("UPDATE puls_cefr SET level = 'B2' WHERE word = 'рік'")
    finally:
        conn.close()

    report = puls_ingest.check_puls(jsonl, db)
    assert report["ok"] is False
    assert report["file"]["rows"] == report["table"]["rows"]
    assert report["missing_from_table_count"] == 1
    assert report["extra_in_table_count"] == 1
