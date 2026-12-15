"""Tests for Russian-language literary exclusion and Hrinchenko explanation notices (#13951).

Every test owns its synthetic SQLite and YAML fixtures so the suite runs on a clean
machine without requiring ``data/sources.db``.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sqlite3
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from wiki import sources_db as sdb


@pytest.fixture(scope="module")
def server_module():
    server_path = PROJECT_ROOT / ".mcp" / "servers" / "sources" / "server.py"
    spec = importlib.util.spec_from_file_location("sources_mcp_server_ru_excl", server_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run(coro):
    return asyncio.run(coro)


def _write_exclusion_yaml(path: Path, payload: dict) -> Path:
    path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def _build_literary_and_dict_db() -> sqlite3.Connection:
    """Create an in-memory SQLite DB with literary_texts, literary_fts, textbooks, and grinchenko."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE literary_texts (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT,
            title TEXT,
            text TEXT,
            source_file TEXT,
            source_url TEXT,
            author TEXT,
            work TEXT,
            work_id TEXT,
            year INTEGER,
            genre TEXT,
            language_period TEXT
        );
        CREATE VIRTUAL TABLE literary_fts USING fts5(
            title, text, content='literary_texts', content_rowid='id', tokenize='unicode61'
        );
        CREATE TABLE textbooks (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT,
            title TEXT,
            text TEXT,
            source_file TEXT,
            grade INTEGER,
            author TEXT,
            subject TEXT
        );
        CREATE VIRTUAL TABLE textbooks_fts USING fts5(
            title, text, content='textbooks', content_rowid='id', tokenize='unicode61'
        );
        CREATE TABLE grinchenko (
            id INTEGER PRIMARY KEY,
            word TEXT,
            definition TEXT,
            source TEXT
        );
        CREATE INDEX idx_grinchenko_word ON grinchenko(word COLLATE NOCASE);
        CREATE TABLE esum_etymology_meta (
            id INTEGER PRIMARY KEY,
            lemma TEXT,
            vol INTEGER,
            page INTEGER,
            etymology_text TEXT,
            cognates TEXT,
            source TEXT
        );
        CREATE TABLE style_guide (
            id INTEGER PRIMARY KEY,
            word TEXT,
            text TEXT,
            source TEXT
        );
        """
    )

    pad = " " + ("текст джерела для пошуку " * 16)
    literary_rows = [
        # 1. Whole-work Russian: Shevchenko diary (modern)
        (
            1,
            "shev_c0001",
            "Щоденник",
            "Обрезывая сию первую тетрадь, я подумал о дороге домой и о перочинном ноже." + pad,
            "ukrlib-shevchenko",
            "https://example.invalid/shev-diary",
            "Шевченко Т.",
            "Тарас Шевченко. Щоденник",
            "taras_shevchenko_shchodennyk",
            1857,
            "prose",
            "modern",
        ),
        # 2. Whole-work Russian in middle_ukrainian period: Istoriya Rusiv
        (
            2,
            "rusiv_c0001",
            "Історія Русів",
            "Исторія Русовъ или Малой Россіи начинается описаниемъ древнихъ событий и князей." + pad,
            "wave2-istoriya-rusiv",
            "https://example.invalid/istoriya-rusiv",
            "Невідомий",
            "Історія Русів",
            "istoriya_rusiv",
            1846,
            "chronicle",
            "middle_ukrainian",
        ),
        # 3-6. Mixed collection (Antonovych): Ukrainian chunk flanked by Russian chunk, plus adjacent Ukrainian pair
        (
            3,
            "ant_c0001",
            "Антонович. Вибрані праці",
            "Три національні типи народні проявляють виразну українську вдачу у громаді." + pad,
            "wave10-antonovych",
            "https://example.invalid/antonovych",
            "Антонович В.",
            "Вибрані праці",
            "antonovych_vybrani_pratsi",
            1888,
            "essay",
            "modern",
        ),
        (
            4,
            "ant_c0002",
            "Антонович. Вибрані праці",
            "Моя исповедь написана по-русски и адресована польским дворянам в Киеве." + pad,
            "wave10-antonovych",
            "https://example.invalid/antonovych",
            "Антонович В.",
            "Вибрані праці",
            "antonovych_vybrani_pratsi",
            1862,
            "essay",
            "modern",
        ),
        (
            5,
            "ant_c0003",
            "Антонович. Вибрані праці",
            "Київська громада дбала про українську мову і книжку для школи." + pad,
            "wave10-antonovych",
            "https://example.invalid/antonovych",
            "Антонович В.",
            "Вибрані праці",
            "antonovych_vybrani_pratsi",
            1889,
            "essay",
            "modern",
        ),
        (
            10,
            "ant_c0004",
            "Антонович. Вибрані праці",
            "Просвітницьке товариство видавало підручники для народних читалень." + pad,
            "wave10-antonovych",
            "https://example.invalid/antonovych",
            "Антонович В.",
            "Вибрані праці",
            "antonovych_vybrani_pratsi",
            1890,
            "essay",
            "modern",
        ),
        # 6. Old East Slavic chronicle (must stay!)
        (
            6,
            "pvl_c0001",
            "Повість временних літ",
            "Се повѣсти временьныхъ лѣтъ, откуду есть пошла руская земля і князі київські." + pad,
            "litopys-pvl",
            "https://example.invalid/pvl",
            "Нестор",
            "Повість временних літ",
            "povist_vremyanykh_lit",
            1113,
            "chronicle",
            "old_east_slavic",
        ),
        # 7. Old Ukrainian book language: Skovoroda (must stay!)
        (
            7,
            "skov_c0001",
            "Сад божественних пісень",
            "Всякому городу нрав і права, всяка має свій ум голова у книжній мові Сковороди." + pad,
            "litopys-skovoroda",
            "https://example.invalid/skovoroda",
            "Сковорода Г.",
            "Сад божественних пісень",
            "skovoroda_sad",
            1770,
            "poetry",
            "middle_ukrainian",
        ),
        # 8. Pure modern Ukrainian work (must stay!)
        (
            8,
            "kobzar_c0001",
            "Заповіт",
            "Як умру, то поховайте мене на могилі серед степу широкого на Вкраїні милій." + pad,
            "ukrlib-shevchenko",
            "https://example.invalid/zapovit",
            "Шевченко Т.",
            "Заповіт",
            "taras_shevchenko_zapovit",
            1845,
            "poetry",
            "modern",
        ),
        # 9. Ukrainian row with NULL work_id and NULL chunk_id (SQL three-valued logic guard)
        (
            9,
            None,
            "Безіменна пісня",
            "Унікальнийтокентризначний рядок без ідентифікатора твору мусить залишитись у пошуку." + pad,
            "folk-null-test",
            "https://example.invalid/null",
            "Народна",
            "Народна пісня",
            None,
            1890,
            "folk",
            "modern",
        ),
    ]
    conn.executemany(
        """
        INSERT INTO literary_texts (
            id, chunk_id, title, text, source_file, source_url,
            author, work, work_id, year, genre, language_period
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        literary_rows,
    )
    conn.execute("INSERT INTO literary_fts(literary_fts) VALUES('rebuild')")
    conn.execute(
        "INSERT INTO grinchenko (id, word, definition, source) VALUES (?, ?, ?, ?)",
        (1, "хата", "Изба, дом крестьянский; хата батьківська.", "Грінченко"),
    )
    conn.commit()
    return conn


@pytest.fixture
def fixture_exclusion_yaml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    yaml_path = _write_exclusion_yaml(
        tmp_path / "russian_language_works.yaml",
        {
            "version": 1,
            "russian_works": [
                {"work_id": "taras_shevchenko_shchodennyk", "evidence": "Russian diary"},
                {"work_id": "istoriya_rusiv", "evidence": "Russian 1846 treatise"},
            ],
            "mixed_works": [
                {
                    "work_id": "antonovych_vybrani_pratsi",
                    "evidence": "Mixed Ukrainian/Russian collection",
                    "excluded_chunk_ranges": [["ant_c0002", "ant_c0002"]],
                }
            ],
        },
    )
    monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", yaml_path)
    return yaml_path


def test_tracked_russian_language_works_yaml_schema_and_denominator_integrity():
    """Defect class: malformed exclusion YAML, denominator drift, range overlap, or SQLite param overflow."""
    data = yaml.safe_load(sdb.RUSSIAN_LANGUAGE_WORKS_PATH.read_text(encoding="utf-8"))
    assert data["version"] == 1

    denom = data["source_db_denominator"]
    classes = denom["classes"]
    expected_classes = {
        "ukrainian",
        "old_east_slavic",
        "old_ukrainian_book_language",
        "russian",
        "mixed",
    }
    assert set(classes.keys()) == expected_classes
    assert sum(classes[k]["works"] for k in expected_classes) == denom["total_works"] == 3312
    assert sum(classes[k]["passages"] for k in expected_classes) == denom["total_passages"] == 137723

    ru_works = data["russian_works"]
    mixed_works = data["mixed_works"]
    assert len(ru_works) == classes["russian"]["works"] == 23
    assert sum(w["passages"] for w in ru_works) == classes["russian"]["passages"] == 449
    assert len(mixed_works) == classes["mixed"]["works"] == 44
    assert sum(w["total_passages"] for w in mixed_works) == classes["mixed"]["passages"] == 29363
    assert sum(w["excluded_passages"] for w in mixed_works) == classes["mixed"]["excluded_russian_passages"] == 5525
    assert sum(w["kept_passages"] for w in mixed_works) == classes["mixed"]["kept_non_russian_passages"] == 23838

    ru_ids = set()
    for entry in ru_works:
        assert entry["work_id"].strip()
        assert entry["evidence"].strip()
        assert entry["language_period"] != "old_east_slavic"
        assert entry["work_id"] not in ru_ids
        ru_ids.add(entry["work_id"])

    mixed_ids = set()
    for entry in mixed_works:
        assert entry["work_id"].strip()
        assert entry["evidence"].strip()
        assert entry["language_period"] != "old_east_slavic"
        assert entry["work_id"] not in ru_ids
        assert entry["work_id"] not in mixed_ids
        assert entry["excluded_passages"] + entry["kept_passages"] == entry["total_passages"]
        mixed_ids.add(entry["work_id"])
        ranges = entry["excluded_chunk_ranges"]
        assert ranges
        prev_hi = None
        for lo, hi in ranges:
            assert lo <= hi
            if prev_hi is not None:
                assert prev_hi < lo
            prev_hi = hi

    # Loader parses cleanly and generated SQL stays comfortably under SQLite's 999 placeholder limit.
    sql, params = sdb.literary_russian_exclusion_sql("s")
    assert sql.startswith("AND ")
    assert len(params) < 700


def test_exclusion_loader_fails_closed_on_missing_or_malformed_yaml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Defect class: fail-open silent bypass when exclusion YAML is missing, malformed, or conflicting."""
    # Missing file
    monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", tmp_path / "does_not_exist.yaml")
    with pytest.raises(RuntimeError, match="unavailable"):
        sdb.literary_russian_exclusion_sql("s")

    # Wrong version
    bad_ver = _write_exclusion_yaml(tmp_path / "bad_ver.yaml", {"version": 99, "russian_works": [], "mixed_works": []})
    monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", bad_ver)
    with pytest.raises(ValueError, match="version == 1"):
        sdb.literary_russian_exclusion_sql("s")

    # Overlapping work_id in both russian_works and mixed_works
    overlap = _write_exclusion_yaml(
        tmp_path / "overlap.yaml",
        {
            "version": 1,
            "russian_works": [{"work_id": "dup_work"}],
            "mixed_works": [{"work_id": "dup_work", "excluded_chunk_ranges": [["a_c0001", "a_c0002"]]}],
        },
    )
    monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", overlap)
    with pytest.raises(ValueError, match="both russian_works and mixed_works"):
        sdb.literary_russian_exclusion_sql("s")

    # Inverted range [hi, lo]
    inverted = _write_exclusion_yaml(
        tmp_path / "inverted.yaml",
        {
            "version": 1,
            "russian_works": [],
            "mixed_works": [{"work_id": "m_work", "excluded_chunk_ranges": [["m_c0010", "m_c0002"]]}],
        },
    )
    monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", inverted)
    with pytest.raises(ValueError, match="Inverted chunk range"):
        sdb.literary_russian_exclusion_sql("s")

    # Unsafe SQL alias rejected
    valid = _write_exclusion_yaml(
        tmp_path / "valid.yaml",
        {"version": 1, "russian_works": [{"work_id": "w1"}], "mixed_works": []},
    )
    monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", valid)
    with pytest.raises(ValueError, match="Invalid SQL table alias"):
        sdb.literary_russian_exclusion_sql("s; DROP TABLE literary_texts")


def test_default_search_literary_excludes_russian_and_keeps_ukrainian_mixed_and_oes(
    fixture_exclusion_yaml: Path,
):
    """Defect class: default search_literary returning Russian works/passages or dropping OES/Skovoroda/Ukrainian mixed."""
    conn = _build_literary_and_dict_db()
    with sdb.using_connection(conn):
        # Whole-work Russian excluded by default
        assert sdb.search_literary({"обрезывая", "тетрадь"}, max_total=10) == []
        assert sdb.search_literary({"исторія", "россіи"}, max_total=10) == []

        # Mixed collection: Russian passage excluded, Ukrainian passages kept
        assert sdb.search_literary({"исповедь", "дворянам"}, max_total=10) == []
        ukr_mixed = sdb.search_literary({"національні", "народні"}, max_total=10)
        assert [row["chunk_id"] for row in ukr_mixed] == ["ant_c0001"]
        assert "language" not in ukr_mixed[0]

        # Old East Slavic chronicle stays intact (AC-03)
        oes = sdb.search_literary({"руская", "земля"}, max_total=10)
        assert [row["chunk_id"] for row in oes] == ["pvl_c0001"]

        # Old Ukrainian book language (Skovoroda) stays intact
        skov = sdb.search_literary({"сковороди", "книжній"}, max_total=10)
        assert [row["chunk_id"] for row in skov] == ["skov_c0001"]

        # Modern Ukrainian stays intact
        ukr = sdb.search_literary({"поховайте", "могилі"}, max_total=10)
        assert [row["chunk_id"] for row in ukr] == ["kobzar_c0001"]


def test_sql_null_work_id_and_chunk_id_not_dropped_by_three_valued_logic(
    fixture_exclusion_yaml: Path,
):
    """Defect class: SQL three-valued logic (NOT (NULL = ...)) silently dropping rows with NULL work_id/chunk_id."""
    conn = _build_literary_and_dict_db()
    with sdb.using_connection(conn):
        rows = sdb.search_literary({"унікальнийтокентризначний"}, max_total=10)
        assert len(rows) == 1
        assert rows[0]["id"] == 9


def test_default_search_sources_and_neighbor_expansion_block_russian_leak(
    fixture_exclusion_yaml: Path, monkeypatch: pytest.MonkeyPatch
):
    """Defect class: search_sources or _expand_literary_neighbors leaking Russian passages into Ukrainian results."""
    conn = _build_literary_and_dict_db()
    monkeypatch.setattr(sdb, "_CORPORA", ("modern_literary", "archaic_literary"))
    monkeypatch.setattr(sdb, "rerank_candidates", lambda query, candidates, **kwargs: candidates)

    with sdb.using_connection(conn):
        # Default unified search blocks Shevchenko Russian diary and Istoriya Rusiv
        assert sdb.search_sources("обрезывая первую тетрадь", track="b2", limit=5) == []
        assert sdb.search_sources("россіи древнихъ", track="hist", strategy="archaic_metadata", limit=5) == []

        # Old East Slavic chronicle still returns in archaic_metadata & unified search (AC-03)
        oes_archaic = sdb.search_sources("руская земля", track="oes", strategy="archaic_metadata", limit=5)
        assert [r["chunk_id"] for r in oes_archaic] == ["pvl_c0001"]

        # Neighbor expansion on ant_c0001 MUST NOT pull adjacent Russian chunk ant_c0002 into full_text!
        mixed_hits = sdb.search_sources("національні типи народні", track="hist", limit=5)
        assert len(mixed_hits) == 1
        assert mixed_hits[0]["chunk_id"] == "ant_c0001"
        assert "исповедь" not in mixed_hits[0]["full_text"]
        assert "modern_literary:ant_c0002" not in mixed_hits[0]["context_unit_keys"]
        assert "language" not in mixed_hits[0]

        # Explicit include_russian=True returns Russian diary and labels it
        ru_hits = sdb.search_sources("обрезывая первую тетрадь", track="b2", limit=5, include_russian=True)
        assert len(ru_hits) == 1
        assert ru_hits[0]["chunk_id"] == "shev_c0001"
        assert ru_hits[0]["language"] == "ru"
        assert ru_hits[0]["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE
        assert ru_hits[0]["russian_language_notice"].startswith(
            "RUSSIAN SOURCE. DO NOT USE FOR TEXT, FACTS OR MEANING. "
        )

        # Explicit include_russian=True on archaic_metadata returns Istoriya Rusiv labelled as Russian
        ru_archaic = sdb.search_sources(
            "россіи древнихъ", track="hist", strategy="archaic_metadata", limit=5, include_russian=True
        )
        assert len(ru_archaic) == 1
        assert ru_archaic[0]["chunk_id"] == "rusiv_c0001"
        assert ru_archaic[0]["language"] == "ru"


def test_explicit_include_russian_in_search_literary_labels_only_russian_rows(
    fixture_exclusion_yaml: Path,
):
    """Defect class: include_russian=True omitting Russian label or mislabelling Ukrainian rows."""
    conn = _build_literary_and_dict_db()
    with sdb.using_connection(conn):
        ru_whole = sdb.search_literary({"обрезывая", "тетрадь"}, max_total=5, include_russian=True)
        assert len(ru_whole) == 1
        assert ru_whole[0]["chunk_id"] == "shev_c0001"
        assert ru_whole[0]["language"] == "ru"
        assert ru_whole[0]["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE

        ru_mixed = sdb.search_literary({"исповедь", "дворянам"}, max_total=5, include_russian=True)
        assert len(ru_mixed) == 1
        assert ru_mixed[0]["chunk_id"] == "ant_c0002"
        assert ru_mixed[0]["language"] == "ru"

        ukr = sdb.search_literary({"поховайте", "могилі"}, max_total=5, include_russian=True)
        assert len(ukr) == 1
        assert "language" not in ukr[0]
        assert "russian_language_notice" not in ukr[0]


def test_mcp_handlers_filter_russian_by_default_and_label_when_included(
    server_module, fixture_exclusion_yaml: Path, monkeypatch: pytest.MonkeyPatch
):
    """Defect class: MCP tools leaking Russian literary passages by default or omitting Russian notices on opt-in."""
    conn = _build_literary_and_dict_db()
    monkeypatch.setattr(sdb, "_CORPORA", ("modern_literary", "archaic_literary"))
    monkeypatch.setattr(sdb, "rerank_candidates", lambda query, candidates, **kwargs: candidates)

    with sdb.using_connection(conn):
        # 1. search_literary
        _, env_default = _run(server_module.handle_search_literary({"query": "обрезывая тетрадь"}))
        assert env_default["hits"] == []

        content_ru, env_ru = _run(
            server_module.handle_search_literary({"query": "обрезывая тетрадь", "include_russian": True})
        )
        assert len(env_ru["hits"]) == 1
        assert env_ru["hits"][0]["language"] == "ru"
        assert env_ru["hits"][0]["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE
        assert content_ru[0].text.splitlines()[0] == sdb.RUSSIAN_LITERARY_NOTICE
        assert content_ru[0].text.startswith("RUSSIAN SOURCE. DO NOT USE FOR TEXT, FACTS OR MEANING. ")

        # Ukrainian-only search_literary with include_russian=True must not prepend the Russian notice
        content_ukr, env_ukr = _run(
            server_module.handle_search_literary({"query": "поховайте могилі", "include_russian": True})
        )
        assert len(env_ukr["hits"]) == 1
        assert not content_ukr[0].text.startswith("RUSSIAN SOURCE.")

        # 2. search_sources
        _, src_default = _run(server_module.handle_search_sources({"query": "обрезывая первую тетрадь"}))
        assert src_default["hits"] == []

        src_content_ru, src_env_ru = _run(
            server_module.handle_search_sources({"query": "обрезывая первую тетрадь", "include_russian": True})
        )
        assert len(src_env_ru["hits"]) == 1
        assert src_env_ru["hits"][0]["language"] == "ru"
        assert src_env_ru["hits"][0]["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE
        assert src_content_ru[0].text.splitlines()[0] == sdb.RUSSIAN_LITERARY_NOTICE
        assert "[RUSSIAN — not Ukrainian]" in src_content_ru[0].text

        src_content_ukr, src_env_ukr = _run(
            server_module.handle_search_sources({"query": "поховайте могилі", "include_russian": True})
        )
        assert len(src_env_ukr["hits"]) == 1
        assert not src_content_ukr[0].text.startswith("RUSSIAN SOURCE.")

        # 3. get_full_text
        full_default = _run(server_module.handle_get_full_text({"work": "обрезывая тетрадь"}))
        assert "No literary text found" in full_default[0].text

        full_ru = _run(server_module.handle_get_full_text({"work": "обрезывая тетрадь", "include_russian": True}))
        assert full_ru[0].text.splitlines()[0] == sdb.RUSSIAN_LITERARY_NOTICE
        assert "Обрезывая" in full_ru[0].text

        full_ukr = _run(server_module.handle_get_full_text({"work": "поховайте могилі", "include_russian": True}))
        assert not full_ukr[0].text.startswith("RUSSIAN SOURCE.")

        # 4. get_chunk_context
        ctx_default_content, ctx_default = _run(server_module.handle_get_chunk_context({"chunk_id": "ant_c0002"}))
        assert ctx_default["hits"] == []
        assert "withheld" in ctx_default_content[0].text.lower()
        assert "russian" in ctx_default_content[0].text.lower()
        assert "include_russian=true" in ctx_default_content[0].text
        assert "Моя исповедь" not in ctx_default_content[0].text

        ctx_content_ru, ctx_env_ru = _run(
            server_module.handle_get_chunk_context({"chunk_id": "ant_c0002", "include_russian": True})
        )
        assert len(ctx_env_ru["hits"]) == 1
        assert ctx_env_ru["hits"][0]["language"] == "ru"
        assert ctx_env_ru["hits"][0]["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE
        assert ctx_content_ru[0].text.splitlines()[0] == sdb.RUSSIAN_LITERARY_NOTICE

        # Non-excluded Ukrainian chunk in same mixed work still accessible by default and without Russian notice
        ctx_ukr_content, ctx_ukr = _run(
            server_module.handle_get_chunk_context({"chunk_id": "ant_c0001", "include_russian": True})
        )
        assert len(ctx_ukr["hits"]) == 1
        assert "language" not in ctx_ukr["hits"][0]
        assert not ctx_ukr_content[0].text.startswith("RUSSIAN SOURCE.")

        # 5. verify_quote
        vq_default = json.loads(
            _run(
                server_module.handle_verify_quote(
                    {"author": "Шевченко", "text": "Обрезывая сию первую тетрадь"}
                )
            )[0].text
        )
        assert vq_default["matched"] is False
        assert "russian_language_notice" not in vq_default

        vq_ru_raw = _run(
            server_module.handle_verify_quote(
                {
                    "author": "Шевченко",
                    "text": "Обрезывая сию первую тетрадь",
                    "include_russian": True,
                }
            )
        )[0].text
        vq_ru = json.loads(vq_ru_raw)
        assert vq_ru["matched"] is True
        assert next(iter(vq_ru.keys())) == "russian_language_notice"
        assert vq_ru["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE
        assert vq_ru["matched_lines"][0]["language"] == "ru"
        assert vq_ru["matched_lines"][0]["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE

        vq_ukr = json.loads(
            _run(
                server_module.handle_verify_quote(
                    {
                        "author": "Шевченко",
                        "text": "Як умру, то поховайте мене на могилі",
                        "include_russian": True,
                    }
                )
            )[0].text
        )
        assert vq_ukr["matched"] is True
        assert "russian_language_notice" not in vq_ukr

        # 6. verify_source_attribution(source="literary")
        vsa_default = json.loads(
            _run(
                server_module.handle_verify_source_attribution(
                    {"source": "literary", "claim": "обрезывая тетрадь"}
                )
            )[0].text
        )
        assert vsa_default["discusses"] is False
        assert vsa_default["evidence"] == []
        assert "russian_language_notice" not in vsa_default

        vsa_ru = json.loads(
            _run(
                server_module.handle_verify_source_attribution(
                    {"source": "literary", "claim": "обрезывая тетрадь", "include_russian": True}
                )
            )[0].text
        )
        assert vsa_ru["evidence_count"] == 1
        assert next(iter(vsa_ru.keys())) == "russian_language_notice"
        assert vsa_ru["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE
        assert vsa_ru["evidence"][0]["language"] == "ru"
        assert vsa_ru["evidence"][0]["russian_language_notice"] == sdb.RUSSIAN_LITERARY_NOTICE

        vsa_ukr = json.loads(
            _run(
                server_module.handle_verify_source_attribution(
                    {"source": "literary", "claim": "поховайте могилі", "include_russian": True}
                )
            )[0].text
        )
        assert vsa_ukr["evidence_count"] == 1
        assert "russian_language_notice" not in vsa_ukr


def test_grinchenko_1907_results_warn_russian_explanations_across_db_and_mcp(server_module):
    """Defect class: Hrinchenko 1907 results omitting Russian-explanation warning (AC-04)."""
    conn = _build_literary_and_dict_db()
    with sdb.using_connection(conn):
        # Direct DB lookup
        hits = sdb.search_grinchenko_1907("хата")
        assert len(hits) == 1
        assert hits[0]["explanation_language"] == "ru"
        assert "Russian" in hits[0]["notice"]
        assert "NEVER quote" in hits[0]["notice"]

        # Batch DB lookup
        batched = sdb.search_grinchenko_batch(["хата"])
        assert batched["хата"][0]["explanation_language"] == "ru"
        assert "Russian" in batched["хата"][0]["notice"]

        # Heritage lookup
        with patch.object(sdb, "search_slovnyk_me_with_status", return_value=([], [])):
            heritage = sdb.search_heritage("хата", include_live_slovnyk=False)
        assert heritage[0]["source_family"] == "grinchenko"
        assert heritage[0]["explanation_language"] == "ru"
        assert "Russian" in heritage[0]["notice"]

        # MCP search_grinchenko_1907 (hit and empty)
        prose_hit, env_hit = _run(
            server_module.handle_dict_search({"query": "хата"}, "grinchenko_dict", "Грінченко")
        )
        assert 'Found 1 results in **Грінченко** for: "хата"' in prose_hit[0].text
        assert "explanations are in Russian" in prose_hit[0].text
        assert "do not quote as meaning" in prose_hit[0].text.lower()
        assert env_hit["hits"][0]["explanation_language"] == "ru"
        assert "Russian" in env_hit["hits"][0]["notice"]

        prose_miss, _ = _run(
            server_module.handle_dict_search({"query": "неіснуючеслово"}, "grinchenko_dict", "Грінченко")
        )
        assert "explanations are in Russian" in prose_miss[0].text

        # MCP search_heritage
        with patch.object(sdb, "search_slovnyk_me_with_status", return_value=([], [])):
            heritage_text = _run(
                server_module.handle_search_heritage({"query": "хата", "include_live_slovnyk": False})
            )[0].text
        assert "Explanation language**: Russian" in heritage_text

        # MCP verify_source_attribution(source="grinchenko_1907")
        vsa_gr = json.loads(
            _run(
                server_module.handle_verify_source_attribution({"source": "grinchenko_1907", "claim": "хата"})
            )[0].text
        )
        assert vsa_gr["discusses"] is True
        assert vsa_gr["explanation_language"] == "ru"
        assert "Russian" in vsa_gr["notice"]
        assert vsa_gr["evidence"][0]["explanation_language"] == "ru"
        assert "Russian" in vsa_gr["evidence"][0]["notice"]
        assert "Russian" in vsa_gr["completeness_note"]


def test_expand_literary_neighbors_does_not_bridge_across_excluded_russian_chunks(
    fixture_exclusion_yaml: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Defect class: neighbor expansion splicing non-adjacent passages across an excluded Russian gap (#13958 F3)."""
    conn = _build_literary_and_dict_db()
    with sdb.using_connection(conn):
        # ant_c0001 (UK) -> ant_c0002 (RU, excluded) -> ant_c0003 (UK) -> ant_c0004 (UK)
        left_hit = {
            "corpus": "modern_literary",
            "parent_key": "antonovych_vybrani_pratsi",
            "chunk_id": "ant_c0001",
            "full_text": "Три національні типи народні.",
        }
        expanded_left = sdb._expand_literary_neighbors(left_hit)
        assert expanded_left["context_unit_keys"] == ["modern_literary:ant_c0001"]
        assert "исповедь" not in expanded_left["full_text"]
        assert "Київська громада" not in expanded_left["full_text"]

        # Expanding ant_c0003 keeps truly adjacent Ukrainian neighbor ant_c0004,
        # without reaching backward across excluded ant_c0002 into ant_c0001.
        right_hit = {
            "corpus": "modern_literary",
            "parent_key": "antonovych_vybrani_pratsi",
            "chunk_id": "ant_c0003",
            "full_text": "Київська громада.",
        }
        expanded_right = sdb._expand_literary_neighbors(right_hit)
        assert expanded_right["context_unit_keys"] == [
            "modern_literary:ant_c0003",
            "modern_literary:ant_c0004",
        ]
        assert "Три національні типи" not in expanded_right["full_text"]
        assert "Просвітницьке товариство" in expanded_right["full_text"]

        # With include_russian=True, the real adjacent neighbor ant_c0002 is included and labelled.
        expanded_ru = sdb._expand_literary_neighbors(left_hit, include_russian=True)
        assert expanded_ru["context_unit_keys"] == [
            "modern_literary:ant_c0001",
            "modern_literary:ant_c0002",
        ]
        assert expanded_ru["language"] == "ru"

        # Missing exclusion YAML fails closed instead of silently returning unfiltered neighbors.
        monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", tmp_path / "missing.yaml")
        with pytest.raises(RuntimeError, match="unavailable"):
            sdb._expand_literary_neighbors(left_hit)


def test_get_chunk_context_reports_withheld_russian_chunk_distinct_from_missing(
    server_module, fixture_exclusion_yaml: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Defect class: get_chunk_context reporting an excluded Russian chunk as not found (#13958 F4)."""
    conn = _build_literary_and_dict_db()
    with sdb.using_connection(conn):
        # 1. Excluded chunk in mixed work: no text returned, explains Russian withholding and opt-in flag.
        mixed_content, mixed_env = _run(server_module.handle_get_chunk_context({"chunk_id": "ant_c0002"}))
        assert mixed_env["hits"] == []
        mixed_text = mixed_content[0].text
        assert "No context found" not in mixed_text
        assert "ant_c0002" in mixed_text
        assert "Russian" in mixed_text
        assert "include_russian=true" in mixed_text
        assert "Моя исповедь" not in mixed_text

        # 2. Excluded chunk in whole-work Russian entry: same distinct withholding notice.
        whole_content, whole_env = _run(server_module.handle_get_chunk_context({"chunk_id": "shev_c0001"}))
        assert whole_env["hits"] == []
        whole_text = whole_content[0].text
        assert "No context found" not in whole_text
        assert "shev_c0001" in whole_text
        assert "Russian" in whole_text
        assert "include_russian=true" in whole_text
        assert "Обрезывая" not in whole_text

        # 3. Truly non-existent chunk ID still reports "No context found".
        missing_content, missing_env = _run(
            server_module.handle_get_chunk_context({"chunk_id": "nonexistent_c9999"})
        )
        assert missing_env["hits"] == []
        assert missing_content[0].text == "No context found for chunk: nonexistent_c9999"

        # 4. Missing exclusion YAML fails closed.
        monkeypatch.setattr(sdb, "RUSSIAN_LANGUAGE_WORKS_PATH", tmp_path / "missing.yaml")
        with pytest.raises(RuntimeError, match="unavailable"):
            _run(server_module.handle_get_chunk_context({"chunk_id": "ant_c0001"}))
