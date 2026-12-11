"""Defect-class tests for stress source_info() caching and indexed orthoepy lookups (#13883 AC-01)."""

from __future__ import annotations

import gc
import os
import sqlite3
from pathlib import Path

import pytest
from lu_machinery.lib.readonly_sqlite import SerializedConnection, open_readonly

from scripts.curriculum.evidence.sources import Sources, open_snapshot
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
        conn.executescript(sources_db.ULIF_DICTUA_ENTRIES_DDL)
        conn.executescript(sources_db.ULIF_FORMS_SCHEMA)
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
    conn = sources_db._open_conn(db_path, read_only=True)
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
    conn = sources_db._open_conn(db_path, read_only=True)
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
    degraded = teaching_stress.source_info()
    assert degraded["available"] is False
    assert degraded["rows"] == 0

    conn = sources_db._open_conn(db_path, read_only=True)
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
        assert sources_db.reader_cache_version(conn) is None
        first = stress.source_info()
        conn.execute("UPDATE ulif_forms_build SET source_fingerprint = 'mem-v2' WHERE id = 1")
        second = stress.source_info()
        assert second["ulif"]["build"]["source_fingerprint"] == "mem-v2"
        assert second["digest"] != first["digest"]
    finally:
        conn.close()


def test_selector_switch_during_cold_lookup_never_poisons_old_generation_cache(tmp_path, monkeypatch):
    """Defect class (F1): selector switch between key probe and cache-miss read storing new-generation metadata under old key."""
    gen1_path = tmp_path / "gen1.db"
    gen2_path = tmp_path / "gen2.db"
    _create_stress_sources_db(gen1_path, fingerprint="fp-gen1")
    _create_stress_sources_db(
        gen2_path,
        fingerprint="fp-gen2",
        orthoepy_rows=[
            (
                1,
                "коштує",
                "коштує",
                "Словник наголосів (Микола Погрібний)",
                "коштує",
                "ко\u0301штує і кошту\u0301є",
                "https://slovnyk.me/dict/orthoepy/коштує",
            ),
            (
                2,
                "мами",
                "мами",
                "Микола Погрібний",
                "мами",
                "ма\u0301ми",
                "https://slovnyk.me/dict/orthoepy/мами",
            ),
        ],
    )

    def _switch_after_first_call(first_conn, second_conn):
        calls = 0

        def _get():
            nonlocal calls
            calls += 1
            return first_conn if calls == 1 else second_conn

        return _get

    # 1. Standalone ULIF receipt cache
    r1_ulif = sources_db._open_conn(gen1_path, read_only=True)
    r2_ulif = sources_db._open_conn(gen2_path, read_only=True)
    try:
        monkeypatch.setattr(sources_db, "_get_conn", _switch_after_first_call(r1_ulif, r2_ulif))
        first_ulif = sources_db.ulif_stress_build()
        assert first_ulif["source_fingerprint"] == "fp-gen1"

        monkeypatch.setattr(sources_db, "_get_conn", lambda: r1_ulif)
        assert sources_db.ulif_stress_build()["source_fingerprint"] == "fp-gen1"

        monkeypatch.setattr(sources_db, "_get_conn", lambda: r2_ulif)
        assert sources_db.ulif_stress_build()["source_fingerprint"] == "fp-gen2"
    finally:
        r1_ulif.close()
        r2_ulif.close()

    # 2. Standalone teaching_stress source_info cache
    r1_teach = sources_db._open_conn(gen1_path, read_only=True)
    r2_teach = sources_db._open_conn(gen2_path, read_only=True)
    try:
        monkeypatch.setattr(sources_db, "_get_conn", _switch_after_first_call(r1_teach, r2_teach))
        first_teach = teaching_stress.source_info()
        assert first_teach["rows"] == 1

        monkeypatch.setattr(sources_db, "_get_conn", lambda: r1_teach)
        assert teaching_stress.source_info()["rows"] == 1

        monkeypatch.setattr(sources_db, "_get_conn", lambda: r2_teach)
        assert teaching_stress.source_info()["rows"] == 2
    finally:
        r1_teach.close()
        r2_teach.close()

    # 3. Combined stress.source_info cache
    r1_stress = sources_db._open_conn(gen1_path, read_only=True)
    r2_stress = sources_db._open_conn(gen2_path, read_only=True)
    try:
        monkeypatch.setattr(sources_db, "_get_conn", _switch_after_first_call(r1_stress, r2_stress))
        first_stress = stress.source_info()
        assert first_stress["ulif"]["build"]["source_fingerprint"] == "fp-gen1"
        assert first_stress["teaching"]["rows"] == 1

        monkeypatch.setattr(sources_db, "_get_conn", lambda: r1_stress)
        pinned_gen1 = stress.source_info()
        assert pinned_gen1["ulif"]["build"]["source_fingerprint"] == "fp-gen1"
        assert pinned_gen1["teaching"]["rows"] == 1

        monkeypatch.setattr(sources_db, "_get_conn", lambda: r2_stress)
        gen2_info = stress.source_info()
        assert gen2_info["ulif"]["build"]["source_fingerprint"] == "fp-gen2"
        assert gen2_info["teaching"]["rows"] == 2
    finally:
        r1_stress.close()
        r2_stress.close()


def test_wal_only_commit_with_reused_connection_id_never_serves_stale_ulif_build(tmp_path, monkeypatch):
    """Defect class (F2): id(conn) reuse after a WAL-only commit serving a stale ULIF build receipt, and supplied connections bypassing cache."""
    db_path = tmp_path / "wal_sources.db"
    _create_stress_sources_db(db_path, fingerprint="fp-wal-v1")

    writer = sqlite3.connect(db_path)
    try:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("PRAGMA wal_autocheckpoint=0")
        writer.commit()

        # Simulate allocator address reuse deterministically (avoids pymalloc layout flakiness across CI runners).
        monkeypatch.setattr(sources_db, "id", lambda _obj: 0xDEAD_BEEF, raising=False)

        r1 = sources_db._open_conn(db_path, read_only=True)
        holder: list[sqlite3.Connection | None] = [r1]
        monkeypatch.setattr(sources_db, "_get_conn", lambda: holder[0])
        assert sources_db.ulif_stress_build()["source_fingerprint"] == "fp-wal-v1"
        assert stress.source_info()["ulif"]["build"]["source_fingerprint"] == "fp-wal-v1"
        r1.close()
        holder[0] = None
        del r1
        gc.collect()

        st_before = db_path.stat()
        writer.execute("UPDATE ulif_forms_build SET source_fingerprint = 'fp-wal-v2' WHERE id = 1")
        writer.commit()
        st_after = db_path.stat()
        # Confirm the commit stayed in the WAL without modifying the main DB file's stat.
        assert (st_before.st_ino, st_before.st_size, st_before.st_mtime_ns) == (
            st_after.st_ino,
            st_after.st_size,
            st_after.st_mtime_ns,
        )

        r2 = sources_db._open_conn(db_path, read_only=True)
        try:
            holder[0] = r2
            assert sources_db.ulif_stress_build()["source_fingerprint"] == "fp-wal-v2"
            assert stress.source_info()["ulif"]["build"]["source_fingerprint"] == "fp-wal-v2"
        finally:
            holder[0] = None
            r2.close()

        # Supplied plain sqlite3.Connection whose lifecycle cannot be tracked must bypass caching.
        supplied = sqlite3.connect(db_path)
        supplied.row_factory = sqlite3.Row
        executed_sql: list[str] = []
        supplied.set_trace_callback(executed_sql.append)
        try:
            monkeypatch.setattr(sources_db, "_get_conn", lambda: supplied)
            assert sources_db.ulif_stress_build()["source_fingerprint"] == "fp-wal-v2"
            assert sources_db.ulif_stress_build()["source_fingerprint"] == "fp-wal-v2"
            build_queries = [sql for sql in executed_sql if "FROM ulif_forms_build" in sql]
            assert len(build_queries) == 2
        finally:
            supplied.close()
    finally:
        writer.close()


class _FlakyOrthoepyConnection(SerializedConnection):
    """Managed reader that injects a transient OperationalError only on orthoepy SELECTs."""

    fail_orthoepy: bool = False

    def execute(self, sql: str, parameters=(), /):
        if self.fail_orthoepy and "FROM slovnyk_me_entries" in sql:
            raise sqlite3.OperationalError("database is locked")
        return super().execute(sql, parameters)


def test_transient_orthoepy_select_error_after_healthy_probe_recovers_on_same_connection(tmp_path, monkeypatch):
    """Defect class (F3): transient SELECT error after healthy identity probe cached as unavailable across recovery on same connection."""
    db_path = tmp_path / "flaky_sources.db"
    _create_stress_sources_db(db_path, fingerprint="fp-flaky")
    monkeypatch.setattr(sources_db, "_connection_factory", _FlakyOrthoepyConnection)

    # 1. Degraded teaching_stress.source_info() and stress.source_info() must both recover on the same connection.
    conn1 = sources_db._open_conn(db_path, read_only=True)
    assert isinstance(conn1, _FlakyOrthoepyConnection)
    try:
        conn1.fail_orthoepy = True
        monkeypatch.setattr(sources_db, "_get_conn", lambda: conn1)

        degraded_teaching = teaching_stress.source_info()
        assert degraded_teaching["available"] is False
        assert degraded_teaching["rows"] == 0

        degraded_stress = stress.source_info()
        assert degraded_stress["teaching"]["available"] is False
        assert degraded_stress["teaching"]["rows"] == 0

        # Transient error clears on the exact same connection.
        conn1.fail_orthoepy = False

        recovered_teaching = teaching_stress.source_info()
        assert recovered_teaching["available"] is True
        assert recovered_teaching["rows"] == 1
        assert recovered_teaching["digest"] != degraded_teaching["digest"]

        recovered_stress = stress.source_info()
        assert recovered_stress["teaching"]["available"] is True
        assert recovered_stress["teaching"]["rows"] == 1
        assert recovered_stress["digest"] != degraded_stress["digest"]
    finally:
        conn1.close()

    # 2. Recover directly via stress.source_info() without calling teaching_stress.source_info() first.
    conn2 = sources_db._open_conn(db_path, read_only=True)
    assert isinstance(conn2, _FlakyOrthoepyConnection)
    try:
        conn2.fail_orthoepy = True
        monkeypatch.setattr(sources_db, "_get_conn", lambda: conn2)

        degraded_only_stress = stress.source_info()
        assert degraded_only_stress["teaching"]["available"] is False

        conn2.fail_orthoepy = False
        recovered_only_stress = stress.source_info()
        assert recovered_only_stress["teaching"]["available"] is True
        assert recovered_only_stress["teaching"]["rows"] == 1
        assert recovered_only_stress["digest"] != degraded_only_stress["digest"]
    finally:
        conn2.close()


def test_override_file_drift_mid_lookup_and_mid_batch_keeps_digest_and_decisions_consistent(tmp_path, monkeypatch):
    """Defect class (F4): stress_overrides.yaml revision drift mid-lookup or mid-batch diverging digest from override decisions."""
    db_path = tmp_path / "overrides_drift.db"
    _create_stress_sources_db(db_path, fingerprint="fp-override-drift")
    _bind_temp_sources_db(monkeypatch, db_path)

    overrides_path = tmp_path / "stress_overrides.yaml"
    monkeypatch.setattr(stress, "STRESS_OVERRIDES_PATH", overrides_path)

    def _replace_overrides(content: str) -> None:
        staged = tmp_path / "stress_overrides.staged.yaml"
        staged.write_text(content, encoding="utf-8")
        os.replace(staged, overrides_path)

    try:
        # Subcase A: mid-lookup drift on exact override.
        v1_exact = "село: се\u0301ло\n"
        v2_exact = "село: село\u0301\n"
        _replace_overrides(v1_exact)
        v1_digest = stress.source_info()["overrides_digest"]

        orig_classify = stress._classify_invalid
        swapped = False

        def _swap_exact_mid_lookup(clean: str):
            nonlocal swapped
            if not swapped:
                swapped = True
                _replace_overrides(v2_exact)
            return orig_classify(clean)

        monkeypatch.setattr(stress, "_classify_invalid", _swap_exact_mid_lookup)
        in_flight = stress.verify_stress("село")
        assert in_flight["source"]["overrides_digest"] == v1_digest
        assert in_flight["matches"][0]["stressed_form"] == "се\u0301ло"

        # Next operation boundary picks up v2 for both digest and override.
        monkeypatch.setattr(stress, "_classify_invalid", orig_classify)
        refreshed = stress.verify_stress("село")
        assert refreshed["source"]["overrides_digest"] != v1_digest
        assert refreshed["matches"][0]["stressed_form"] == "село\u0301"

        # Subcase B: mid-lookup drift on pending decision.
        v1_pending = "{}\n"
        v2_pending = "stress_pending:\n  село: contested-v2\n"
        _replace_overrides(v1_pending)
        v1_pending_digest = stress.source_info()["overrides_digest"]
        swapped = False

        def _swap_pending_mid_lookup(clean: str):
            nonlocal swapped
            if not swapped:
                swapped = True
                _replace_overrides(v2_pending)
            return orig_classify(clean)

        monkeypatch.setattr(stress, "_classify_invalid", _swap_pending_mid_lookup)
        in_flight_pending = stress.verify_stress("село")
        assert in_flight_pending["source"]["overrides_digest"] == v1_pending_digest
        assert in_flight_pending["status"] != "pending"

        monkeypatch.setattr(stress, "_classify_invalid", orig_classify)
        refreshed_pending = stress.verify_stress("село")
        assert refreshed_pending["source"]["overrides_digest"] != v1_pending_digest
        assert refreshed_pending["status"] == "pending"
        assert refreshed_pending["reason"] == "contested-v2"

        # Subcase C: mid-lookup drift on scoped overrides.
        v1_scoped = "{}\n"
        v2_scoped = (
            "scoped_overrides:\n"
            "  - form: кому\n"
            "    lemma: хто\n"
            "    required_tags: [Case=Dat]\n"
            "    stressed_form: кому\u0301\n"
            "    sources: [test-source]\n"
        )
        _replace_overrides(v1_scoped)
        v1_scoped_digest = stress.source_info()["overrides_digest"]
        swapped = False
        fake_vesum = [{"lemma": "хто", "pos": "noun", "tags": "noun:anim:m:v_dav:pron:int"}]

        def _swap_scoped_mid_lookup(word_form: str):
            nonlocal swapped
            if not swapped:
                swapped = True
                _replace_overrides(v2_scoped)
            return fake_vesum

        monkeypatch.setattr(stress, "_vesum_lookup", _swap_scoped_mid_lookup)
        in_flight_scoped = stress.verify_stress("кому", tags="Case=Dat")
        assert in_flight_scoped["source"]["overrides_digest"] == v1_scoped_digest
        assert all(m["source"] != "override" for m in in_flight_scoped["matches"])

        refreshed_scoped = stress.verify_stress("кому", tags="Case=Dat")
        assert refreshed_scoped["source"]["overrides_digest"] != v1_scoped_digest
        assert refreshed_scoped["stress_source"] == "override"
        assert refreshed_scoped["matches"][0]["stressed_form"] == "кому\u0301"

        # Subcase D: mid-batch drift in verify_stresses().
        v1_batch = "село: се\u0301ло\nвікно: ві\u0301кно\n"
        v2_batch = "село: се\u0301ло\nвікно: вікно\u0301\n"
        _replace_overrides(v1_batch)
        v1_batch_digest = stress.source_info()["overrides_digest"]
        calls = 0

        def _swap_mid_batch(clean: str):
            nonlocal calls
            calls += 1
            if calls == 2:
                _replace_overrides(v2_batch)
            return orig_classify(clean)

        monkeypatch.setattr(stress, "_classify_invalid", _swap_mid_batch)
        batch = stress.verify_stresses(["село", "вікно"])
        assert batch["source"]["overrides_digest"] == v1_batch_digest
        assert batch["words"][1]["readings"][0]["stressed_form"] == "ві\u0301кно"

        monkeypatch.setattr(stress, "_classify_invalid", orig_classify)
        refreshed_batch = stress.verify_stresses(["вікно"])
        assert refreshed_batch["source"]["overrides_digest"] != v1_batch_digest
        assert refreshed_batch["words"][0]["readings"][0]["stressed_form"] == "вікно\u0301"
    finally:
        if sources_db._conn is not None:
            sources_db._conn.close()


def test_lesson_snapshot_caches_stress_metadata_and_avoids_repeated_orthoepy_scans(tmp_path, monkeypatch):
    """Defect class (F5): repeated full orthoepy scans on a lesson snapshot through Sources.stress_for_form()."""
    db_path = tmp_path / "lesson_sources.db"
    _create_stress_sources_db(db_path, fingerprint="fp-lesson-v1")

    # Enable WAL so a concurrent writer can commit while the lesson snapshot stays pinned.
    writer = sqlite3.connect(db_path)
    try:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.commit()

        overrides_path = tmp_path / "stress_overrides.yaml"
        overrides_path.write_text("{}\n", encoding="utf-8")
        monkeypatch.setattr(stress, "STRESS_OVERRIDES_PATH", overrides_path)

        synthetic_vesum = {
            "вода": [{"lemma": "вода", "pos": "noun", "tags": "noun:inanim:f:v_naz"}],
            "кава": [{"lemma": "кава", "pos": "noun", "tags": "noun:inanim:f:v_naz"}],
            "хата": [{"lemma": "хата", "pos": "noun", "tags": "noun:inanim:f:v_naz"}],
            "книга": [{"lemma": "книга", "pos": "noun", "tags": "noun:inanim:f:v_naz"}],
        }
        monkeypatch.setattr(stress, "_vesum_lookup", lambda form: list(synthetic_vesum.get(form, [])))

        with Sources(sources_db=db_path, vesum_db=tmp_path / "unused_vesum.db") as src:
            conn = src._db()
            assert isinstance(conn, sources_db.CachedReaderConnection)
            assert conn.in_transaction is True
            assert sources_db.reader_cache_version(conn) is not None

            executed_sql: list[str] = []
            conn.set_trace_callback(executed_sql.append)

            results = [
                src.stress_for_form(form, "noun:inanim:f:v_naz")
                for form in ("вода", "кава", "хата")
            ]
            digests = [res.content_hash for res in results]
            assert len(set(digests)) == 1
            pinned_digest = digests[0]

            orthoepy_scans = [sql for sql in executed_sql if "FROM slovnyk_me_entries" in sql]
            build_queries = [sql for sql in executed_sql if "FROM ulif_forms_build" in sql]
            assert len(orthoepy_scans) == 1
            assert len(build_queries) == 1

            # A concurrent WAL commit must neither break snapshot isolation nor trigger another scan.
            writer.execute("UPDATE ulif_forms_build SET source_fingerprint = 'fp-lesson-v2' WHERE id = 1")
            writer.execute(
                """INSERT INTO slovnyk_me_entries
                   (id, word, normalized_word, dictionary_slug, dictionary_label, title, text, source_url)
                   VALUES (2, 'мами', 'мами', 'orthoepy', 'Микола Погрібний', 'мами', 'ма\u0301ми',
                           'https://slovnyk.me/dict/orthoepy/мами')"""
            )
            writer.commit()

            fourth = src.stress_for_form("книга", "noun:inanim:f:v_naz")
            assert conn.in_transaction is True
            assert fourth.content_hash == pinned_digest
            assert fourth.raw["source"]["ulif"]["build"]["source_fingerprint"] == "fp-lesson-v1"
            assert fourth.raw["source"]["teaching"]["rows"] == 1
            assert len([sql for sql in executed_sql if "FROM slovnyk_me_entries" in sql]) == 1
            assert len([sql for sql in executed_sql if "FROM ulif_forms_build" in sql]) == 1

        # Cleanup rolls back and closes the pinned snapshot connection.
        assert src._conn is None
        with pytest.raises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")

        # A new Sources session opens a fresh snapshot and observes the committed WAL update.
        with Sources(sources_db=db_path, vesum_db=tmp_path / "unused_vesum.db") as fresh_src:
            fresh_conn = fresh_src._db()
            fresh_sql: list[str] = []
            fresh_conn.set_trace_callback(fresh_sql.append)

            fresh_a = fresh_src.stress_for_form("вода", "noun:inanim:f:v_naz")
            fresh_b = fresh_src.stress_for_form("кава", "noun:inanim:f:v_naz")
            assert fresh_a.content_hash == fresh_b.content_hash
            assert fresh_a.content_hash != pinned_digest
            assert fresh_a.raw["source"]["ulif"]["build"]["source_fingerprint"] == "fp-lesson-v2"
            assert fresh_a.raw["source"]["teaching"]["rows"] == 2
            assert len([sql for sql in fresh_sql if "FROM slovnyk_me_entries" in sql]) == 1
            assert len([sql for sql in fresh_sql if "FROM ulif_forms_build" in sql]) == 1

        # Arbitrary supplied connections through using_connection() must stay uncached.
        for supplied in (
            open_readonly(db_path),
            open_readonly(db_path, factory=SerializedConnection),
            open_snapshot(db_path),
        ):
            try:
                assert sources_db.reader_cache_version(supplied) is None
                supplied.row_factory = sqlite3.Row
                supplied_sql: list[str] = []
                supplied.set_trace_callback(supplied_sql.append)
                with sources_db.using_connection(supplied):
                    for _ in range(3):
                        info = stress.source_info()
                        assert info["teaching"]["rows"] == 2
                assert len([sql for sql in supplied_sql if "FROM slovnyk_me_entries" in sql]) == 3
            finally:
                supplied.close()
    finally:
        writer.close()
