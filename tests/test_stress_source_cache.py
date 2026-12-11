"""Defect-class tests for stress source_info() caching and indexed orthoepy lookups (#13883 AC-01)."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from scripts.verification import stress, teaching_stress
from scripts.wiki import slovnyk_me, sources_db


def _create_stress_sources_db(
    path: Path,
    *,
    fingerprint: str = "fp-v1",
    orthoepy_rows: list[tuple[int, str, str, str, str, str, str]] | None = None,
    extra_rows: list[tuple[int, str, str, str, str, str, str, str]] | None = None,
) -> None:
    conn = sqlite3.connect(path)
    try:
        conn.executescript(slovnyk_me.SLOVNYK_ME_SCHEMA_SQL)
        conn.execute(
            """CREATE TABLE ulif_forms_build (
                id INTEGER PRIMARY KEY,
                state TEXT NOT NULL,
                parser_version TEXT NOT NULL,
                total_entries INTEGER NOT NULL DEFAULT 0,
                entries_done INTEGER NOT NULL DEFAULT 0,
                entries_failed INTEGER NOT NULL DEFAULT 0,
                total_forms INTEGER NOT NULL DEFAULT 0,
                started_at TEXT NOT NULL DEFAULT '',
                finished_at TEXT NOT NULL DEFAULT '',
                source_fingerprint TEXT NOT NULL DEFAULT ''
            )"""
        )
        conn.execute("CREATE TABLE ulif_forms (id INTEGER PRIMARY KEY, form_unstressed TEXT)")
        conn.execute(
            "INSERT INTO ulif_forms_build (id, state, parser_version, source_fingerprint) VALUES (1, 'complete', ?, ?)",
            (sources_db.ULIF_FORMS_PARSER_VERSION, fingerprint),
        )
        rows = (
            orthoepy_rows
            if orthoepy_rows is not None
            else [
                (
                    1,
                    "коштує",
                    "коштує",
                    "Словник наголосів (Микола Погрібний)",
                    "коштує",
                    "ко́штує і кошту́є",
                    "https://slovnyk.me/dict/orthoepy/коштує",
                )
            ]
        )
        conn.executemany(
            """INSERT INTO slovnyk_me_entries
               (id, word, normalized_word, dictionary_slug, dictionary_label, title, text, source_url)
               VALUES (?, ?, ?, 'orthoepy', ?, ?, ?, ?)""",
            rows,
        )
        if extra_rows:
            conn.executemany(
                """INSERT INTO slovnyk_me_entries
                   (id, word, normalized_word, dictionary_slug, dictionary_label, title, text, source_url)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                extra_rows,
            )
        conn.commit()
    finally:
        conn.close()


def _bind_temp_sources_db(monkeypatch, db_path: Path) -> None:
    """Point sources_db at *db_path* without mutating the primary checkout DB."""
    monkeypatch.setattr(sources_db, "SOURCES_DB_PATH", db_path)
    monkeypatch.setattr(sources_db, "_conn", None)
    monkeypatch.setattr(sources_db, "_conn_state", None)


def test_source_info_cache_reuses_digest_and_avoids_repeated_orthoepy_full_scans(tmp_path, monkeypatch):
    """Defect class: uncached source_info() re-scanning orthoepy rows and cache poisoning via mutated dict."""
    db_path = tmp_path / "sources.db"
    _create_stress_sources_db(db_path, fingerprint="fp-cache-hit")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    executed_sql: list[str] = []
    conn.set_trace_callback(executed_sql.append)
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    try:
        first = stress.source_info()
        # Mutating the returned envelope must not poison the cached entry.
        first_digest = first["digest"]
        first["digest"] = "mutated-by-caller"
        first["teaching"]["rows"] = -1
        first["ulif"]["build"]["source_fingerprint"] = "mutated"

        for _ in range(9):
            again = stress.source_info()
            assert again["digest"] == first_digest
            assert again["teaching"]["rows"] == 1
            assert again["ulif"]["build"]["source_fingerprint"] == "fp-cache-hit"

        orthoepy_scans = [sql for sql in executed_sql if "FROM slovnyk_me_entries" in sql]
        build_queries = [sql for sql in executed_sql if "FROM ulif_forms_build" in sql]
        assert len(orthoepy_scans) == 1
        assert len(build_queries) == 1
    finally:
        conn.close()


def test_source_info_invalidates_stale_digest_after_sources_db_file_change(tmp_path, monkeypatch):
    """Defect class: stale source_info() digest after sources.db changes in-place or via atomic inode replacement."""
    db_path = tmp_path / "sources.db"
    _create_stress_sources_db(db_path, fingerprint="fp-initial")
    _bind_temp_sources_db(monkeypatch, db_path)
    try:
        first = stress.source_info()
        assert first["ulif"]["build"]["source_fingerprint"] == "fp-initial"
        assert first["teaching"]["rows"] == 1

        # In-place SQLite commit from a second writer connection.
        writer = sqlite3.connect(db_path)
        try:
            writer.execute("UPDATE ulif_forms_build SET source_fingerprint = 'fp-inplace-write' WHERE id = 1")
            writer.execute(
                """INSERT INTO slovnyk_me_entries
                   (id, word, normalized_word, dictionary_slug, dictionary_label, title, text, source_url)
                   VALUES (2, 'мами', 'мами', 'orthoepy', 'Микола Погрібний', 'мами', 'ма́ми',
                           'https://slovnyk.me/dict/orthoepy/мами')"""
            )
            writer.commit()
        finally:
            writer.close()

        second = stress.source_info()
        assert second["digest"] != first["digest"]
        assert second["ulif"]["digest"] != first["ulif"]["digest"]
        assert second["ulif"]["build"]["source_fingerprint"] == "fp-inplace-write"
        assert second["teaching"]["digest"] != first["teaching"]["digest"]
        assert second["teaching"]["rows"] == 2

        # Atomic replacement on disk (new inode, size, mtime_ns).
        replacement_path = tmp_path / "sources.next.db"
        _create_stress_sources_db(
            replacement_path,
            fingerprint="fp-replaced-inode",
            orthoepy_rows=[
                (
                    10,
                    "розбір",
                    "розбір",
                    "Микола Погрібний",
                    "розбір",
                    "ро́збір",
                    "https://slovnyk.me/dict/orthoepy/розбір",
                )
            ],
        )
        os.replace(replacement_path, db_path)

        third = stress.source_info()
        assert third["digest"] != second["digest"]
        assert third["ulif"]["build"]["source_fingerprint"] == "fp-replaced-inode"
        assert third["teaching"]["rows"] == 1
        assert third["teaching"]["digest"] != second["teaching"]["digest"]
        assert third["teaching"]["digest"] != first["teaching"]["digest"]
    finally:
        if sources_db._conn is not None:
            sources_db._conn.close()


def test_source_info_and_overrides_invalidate_stale_digest_after_overrides_file_change(tmp_path, monkeypatch):
    """Defect class: stale overrides_digest and _load_overrides() after stress_overrides.yaml edit, replace, or delete."""
    overrides_path = tmp_path / "stress_overrides.yaml"
    overrides_path.write_text("абетка: абе\u0301тка\n", encoding="utf-8")
    monkeypatch.setattr(stress, "STRESS_OVERRIDES_PATH", overrides_path)

    db_path = tmp_path / "sources.db"
    _create_stress_sources_db(db_path, fingerprint="fp-overrides")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    try:
        first = stress.source_info()
        assert stress._load_overrides() == {"абетка": "абе\u0301тка"}

        # Edit changing both size and mtime_ns.
        overrides_path.write_text("абетка: абе\u0301тка\nсело: село\u0301\n", encoding="utf-8")
        st = overrides_path.stat()
        os.utime(overrides_path, ns=(st.st_atime_ns, st.st_mtime_ns + 10_000_000))
        second = stress.source_info()
        assert second["overrides_digest"] != first["overrides_digest"]
        assert second["digest"] != first["digest"]
        assert stress._load_overrides()["село"] == "село\u0301"

        # Atomic replacement with a new inode and identical byte length.
        next_overrides = tmp_path / "stress_overrides.next.yaml"
        same_len_content = "абетка: а\u0301бетка\nсело: се\u0301ло\n"
        assert len(same_len_content.encode("utf-8")) == overrides_path.stat().st_size
        next_overrides.write_text(same_len_content, encoding="utf-8")
        os.replace(next_overrides, overrides_path)
        third = stress.source_info()
        assert third["overrides_digest"] != second["overrides_digest"]
        assert third["digest"] != second["digest"]
        assert stress._load_overrides()["абетка"] == "а\u0301бетка"

        # Deletion clears overrides and updates the digest.
        overrides_path.unlink()
        fourth = stress.source_info()
        assert fourth["overrides_digest"] != third["overrides_digest"]
        assert fourth["digest"] != third["digest"]
        assert stress._load_overrides() == {}
    finally:
        conn.close()


def test_indexed_orthoepy_query_uses_word_index_and_matches_full_scan(tmp_path, monkeypatch):
    """Defect class: orthoepy dual-stress lookup scanning full dict index or diverging from full-table scan results."""
    db_path = tmp_path / "orthoepy.db"
    orthoepy_rows = [
        (
            1,
            "коштує",
            "коштує",
            "Орфоепічний словник (Микола Погрібний)",
            "коштує",
            "ко\u0301штує і кошту\u0301є",
            "https://slovnyk.me/dict/orthoepy/коштує",
        ),
        (
            2,
            "мами",
            "мами",
            "Pohribnyi",
            "мами",
            "мами\u0301, ма\u0301ми",
            "https://slovnyk.me/dict/orthoepy/мами",
        ),
        (
            3,
            "розбір",
            "розбір",
            "Микола Погрібний",
            "розбір",
            "ро\u0301збір",
            "https://slovnyk.me/dict/orthoepy/розбір-1",
        ),
        (
            4,
            "розбір",
            "розбір",
            "Микола Погрібний",
            "розбір",
            "розбі\u0301р",
            "https://slovnyk.me/dict/orthoepy/розбір-2",
        ),
        (
            5,
            "картковий",
            "картковий",
            "Невідоме джерело",
            "картковий",
            "карткови\u0301й",
            "https://slovnyk.me/dict/orthoepy/картковий",
        ),
    ]
    extra_rows = [
        (
            100,
            "коштує",
            "коштує",
            "vts",
            "Микола Погрібний",
            "коштує",
            "кошту\u0301є",
            "https://slovnyk.me/dict/vts/коштує",
        ),
    ]
    _create_stress_sources_db(db_path, orthoepy_rows=orthoepy_rows, extra_rows=extra_rows)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    executed_sql: list[str] = []
    conn.set_trace_callback(executed_sql.append)
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    try:
        cases = [
            ("коштує", [1, 4]),
            ("Коштує", [1, 4]),
            ("мами", [1, 3]),
            ("розбір", [1, 4]),
            ("картковий", [1, 4, 6]),
            ("немаєслова", [1, 3]),
        ]
        # Verify the indexed query runs via idx_slovnyk_me_word, never idx_slovnyk_me_dict or table SCAN.
        executed_sql.clear()
        indexed_results = {
            (form, tuple(allowed)): teaching_stress.sourced_teaching_choice(form, allowed) for form, allowed in cases
        }
        selects = [sql for sql in executed_sql if "FROM slovnyk_me_entries" in sql]
        assert len(selects) == len(cases)
        for sql in selects:
            plan = [row[3] for row in conn.execute("EXPLAIN QUERY PLAN " + sql)]
            assert any("idx_slovnyk_me_word" in step for step in plan), plan
            assert not any("idx_slovnyk_me_dict" in step for step in plan), plan
            assert not any(step.startswith("SCAN ") for step in plan), plan

        # Compare every result against the full-table scan via dictionary_rows().
        full_rows = teaching_stress.dictionary_rows()
        assert full_rows is not None
        monkeypatch.setattr(teaching_stress, "dictionary_rows", lambda: full_rows)
        for form, allowed in cases:
            full_scan_result = teaching_stress.sourced_teaching_choice(form, allowed)
            assert indexed_results[(form, tuple(allowed))] == full_scan_result

        assert indexed_results[("коштує", (1, 4))]["pedagogical_stressed_form"] == "ко\u0301штує"
        assert indexed_results[("Коштує", (1, 4))]["pedagogical_stressed_form"] == "Ко\u0301штує"
        assert indexed_results[("мами", (1, 3))]["pedagogical_stressed_form"] == "мами\u0301"
        assert indexed_results[("розбір", (1, 4))] is None
        assert indexed_results[("картковий", (1, 4, 6))] is None
        assert indexed_results[("немаєслова", (1, 3))] is None
    finally:
        conn.close()


def test_transient_sources_db_error_is_never_cached_in_source_info(tmp_path, monkeypatch):
    """Defect class: transient sqlite3.OperationalError poisoned into source_info() cache across recovery."""
    db_path = tmp_path / "sources.db"
    _create_stress_sources_db(db_path, fingerprint="fp-recovered")

    def locked_conn():
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(sources_db, "_get_conn", locked_conn)
    assert sources_db.sources_db_identity() is None
    degraded = teaching_stress.source_info()
    assert degraded["available"] is False
    assert degraded["rows"] == 0

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    try:
        recovered = teaching_stress.source_info()
        assert recovered["available"] is True
        assert recovered["rows"] == 1
        assert recovered["digest"] != degraded["digest"]
    finally:
        conn.close()


def test_in_memory_sources_db_bypasses_file_identity_cache_without_stale_reuse(monkeypatch):
    """Defect class: in-memory SQLite DB lacking on-disk identity serving stale source_info() after schema/row edits."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(slovnyk_me.SLOVNYK_ME_SCHEMA_SQL)
    conn.execute("CREATE TABLE ulif_forms_build (id INTEGER PRIMARY KEY, state TEXT, source_fingerprint TEXT)")
    conn.execute("CREATE TABLE ulif_forms (id INTEGER PRIMARY KEY, form_unstressed TEXT)")
    conn.execute("INSERT INTO ulif_forms_build VALUES (1, 'complete', 'mem-v1')")
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    try:
        assert sources_db.sources_db_identity() is None
        first = stress.source_info()
        conn.execute("UPDATE ulif_forms_build SET source_fingerprint = 'mem-v2' WHERE id = 1")
        second = stress.source_info()
        assert second["ulif"]["build"]["source_fingerprint"] == "mem-v2"
        assert second["digest"] != first["digest"]
    finally:
        conn.close()
