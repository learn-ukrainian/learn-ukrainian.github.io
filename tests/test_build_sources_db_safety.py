"""Safety tests for scripts/wiki/build_sources_db.py.

Bug history: before the --force / --dry-run / preserve-wiki guards,
build_sources_db.py would unconditionally `db.unlink()` on its FIRST
action. This made even `--help` a destructive operation (there was no
argparse; the module would run `build()` at import time). The script
destroyed a populated sources.db mid-session, including the wikipedia
table that the separate fetch_wikipedia.py had spent API budget to
populate.

These tests lock in the safety behavior:
- Refuse to touch a populated DB without --force
- --dry-run never mutates filesystem or DB state
- Fresh builds (empty or missing DB) work without --force
- Wikipedia table snapshot + restore across rebuilds
- --no-preserve-wiki opt-out
- CLI exit codes (2 when refusing, 0 on success)
"""
from __future__ import annotations

import hashlib
import importlib.util
import sqlite3
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.lexicon import ulif_raw_cache

pytestmark = pytest.mark.reads_content

ROOT = Path(__file__).resolve().parents[1]

# Load the module directly since scripts/wiki isn't on sys.path normally
_SPEC = importlib.util.spec_from_file_location(
    "build_sources_db", ROOT / "scripts" / "wiki" / "build_sources_db.py",
)
assert _SPEC is not None and _SPEC.loader is not None
bs = importlib.util.module_from_spec(_SPEC)
sys.modules["build_sources_db"] = bs
_SPEC.loader.exec_module(bs)


@pytest.fixture(autouse=True)
def _isolate_literary_report(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Successful rebuilds must not leave validation reports in checkout logs."""
    monkeypatch.setattr(bs, "LOG_DIR", tmp_path / "logs")


@pytest.mark.parametrize("relative", [False, True], ids=["redirected-default", "relative-override"])
def test_rebuild_reserves_embeddings_outside_checkout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, relative: bool) -> None:
    manifest = tmp_path / "embeddings/manifest.db"
    assert manifest == bs.DEFAULT_MANIFEST_DB
    if relative:
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr(bs, "DEFAULT_MANIFEST_DB", Path("relative-embeddings/manifest.db"))
        manifest = tmp_path / bs.DEFAULT_MANIFEST_DB
    empty = tmp_path / "empty"
    empty.mkdir()
    with patch.object(bs, "_ingest_jsonl", return_value=0):
        result = bs.build(
            db_path=tmp_path / "sources.db", external_dir=empty,
            textbook_dir=empty, gdrive_dir=empty,
        )
    assert result.is_file()
    assert manifest.is_file()
    with sqlite3.connect(manifest) as conn:
        rows = conn.execute("SELECT corpus, path, rows, dims, dtype FROM embedding_shards").fetchall()
    assert rows == [("ukrainian_wiki", "ukrainian_wiki/shard-000001.npy", 0, 1024, "float16")]
    # Exercise the real writer: an empty reservation still produces a NumPy shard.
    import numpy as np

    vectors = np.load(manifest.parent / rows[0][1], allow_pickle=False)
    assert vectors.shape == (0, 1024)
    assert vectors.dtype == np.float16
    assert not (ROOT / "data/embeddings").exists()


def _make_populated_db(path: Path, *, with_wiki: bool = False) -> None:
    """Create a minimal valid sources.db with rows in the main tables."""
    conn = sqlite3.connect(str(path))
    # Main content tables (simplified — just the columns _db_is_populated checks)
    conn.executescript("""
        CREATE TABLE textbooks (id INTEGER PRIMARY KEY, text TEXT);
        CREATE TABLE literary_texts (id INTEGER PRIMARY KEY, text TEXT);
        CREATE TABLE external_articles (id INTEGER PRIMARY KEY, text TEXT);
    """)
    conn.executemany("INSERT INTO textbooks (text) VALUES (?)", [("x",)] * 100)
    conn.executemany("INSERT INTO literary_texts (text) VALUES (?)", [("y",)] * 50)
    conn.executemany("INSERT INTO external_articles (text) VALUES (?)", [("z",)] * 25)
    if with_wiki:
        conn.executescript("""
            CREATE TABLE wikipedia (
                id INTEGER PRIMARY KEY, title TEXT, url TEXT,
                text TEXT, char_count INTEGER, fetched_at TEXT
            );
            CREATE TABLE wikipedia_negative_cache (
                topic TEXT PRIMARY KEY, tried_at TEXT DEFAULT ''
            );
        """)
        conn.execute(
            "INSERT INTO wikipedia (title, url, text, char_count, fetched_at) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Київ", "http://uk.wikipedia.org/wiki/Київ", "Text body", 9, "2026-04-11"),
        )
        conn.execute(
            "INSERT INTO wikipedia (title, url, text, char_count, fetched_at) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Шевченко", "http://uk.wikipedia.org/wiki/Шевченко", "Text", 4, "2026-04-11"),
        )
        conn.execute(
            "INSERT INTO wikipedia_negative_cache (topic, tried_at) VALUES (?, ?)",
            ("Аналіз: Наслідки", "2026-04-11"),
        )
    conn.commit()
    conn.close()


def _add_ulif_dictua_cache(path: Path) -> None:
    """Add a minimal valid official DictUA cache to an existing legacy DB."""
    from scripts.lexicon import ulif_raw_cache
    from wiki import sources_db as sdb

    conn = sqlite3.connect(str(path))
    sdb.ensure_ulif_dictua_schema(conn)
    body = b"<html>cached</html>"
    digest = hashlib.sha256(body).hexdigest()
    ulif_raw_cache.put(digest, body, "text/html", "2026-07-15T00:00:00+00:00", path=ulif_raw_cache.cache_path(path))
    conn.execute(
        """
        INSERT INTO ulif_dictua_entries
            (id, normalized_query, canonical_headword, raw_response_ref,
             retrieved_at, response_sha256, parser_version, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            7, "привіт", "привіт", f"sha256:{digest}",
            "2026-07-15T00:00:00+00:00", digest, "ulif-dictua-v1", "ok",
        ),
    )
    conn.execute(
        """
        INSERT INTO ulif_dictua_sections
            (id, entry_id, kind, source_order, sense_or_group_id, payload_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (11, 7, "paradigm", 0, "paradigm:1", '{"rows":[["Називний","привіт"]]}'),
    )
    conn.commit()
    conn.close()


# ──────────────────────────────────────────────────────────────────────
# _db_is_populated
# ──────────────────────────────────────────────────────────────────────


class TestDbIsPopulated:
    def test_missing_db_returns_false(self, tmp_path):
        assert bs._db_is_populated(tmp_path / "nonexistent.db") == (False, 0)

    def test_empty_db_returns_false(self, tmp_path):
        p = tmp_path / "empty.db"
        conn = sqlite3.connect(str(p))
        conn.executescript(
            "CREATE TABLE textbooks (id INTEGER PRIMARY KEY);"
            "CREATE TABLE literary_texts (id INTEGER PRIMARY KEY);"
            "CREATE TABLE external_articles (id INTEGER PRIMARY KEY);"
        )
        conn.close()
        populated, total = bs._db_is_populated(p)
        assert populated is False
        assert total == 0

    def test_populated_db_returns_counts(self, tmp_path):
        p = tmp_path / "full.db"
        _make_populated_db(p)
        populated, total = bs._db_is_populated(p)
        assert populated is True
        assert total == 175  # 100 + 50 + 25

    def test_db_without_main_tables_returns_false(self, tmp_path):
        p = tmp_path / "wrongtables.db"
        conn = sqlite3.connect(str(p))
        conn.executescript("CREATE TABLE not_ours (x INTEGER);")
        conn.close()
        populated, total = bs._db_is_populated(p)
        assert populated is False
        assert total == 0


# ──────────────────────────────────────────────────────────────────────
# #1563 file-size primary guard
# ──────────────────────────────────────────────────────────────────────


class TestFileSizeGuard:
    """Regression tests for the #1563 file-size primary guard.

    On 2026-04-25, data/sources.db was wiped to 0 bytes after running
    build_sources_db.py without --force. Hypothesized cause: a transient
    sqlite COUNT error inside _db_is_populated() returned (False, 0)
    even though the file was a populated 1.46 GB database. The build()
    function then proceeded past the safety check and ran db.unlink().

    These tests lock in the file-size primary guard: a file larger
    than MIN_PROTECTED_DB_BYTES is treated as populated regardless of
    what sqlite says about it.
    """

    def test_large_file_with_empty_main_tables_is_protected(self, tmp_path):
        """File >1 MB but main tables empty → populated=True.

        This is the exact failure shape: real sources.db has hundreds
        of MB of dictionary tables (sum11, vesum-equivalent, etc.) but
        if textbooks/literary_texts/external_articles ever happen to
        return 0 (e.g., test data, mid-rebuild state, or a transient
        lock causing OperationalError → suppress → 0), the file-size
        guard must keep the verdict at populated.
        """
        p = tmp_path / "big_empty_main.db"
        conn = sqlite3.connect(str(p))
        conn.executescript("""
            CREATE TABLE textbooks (id INTEGER PRIMARY KEY);
            CREATE TABLE literary_texts (id INTEGER PRIMARY KEY);
            CREATE TABLE external_articles (id INTEGER PRIMARY KEY);
            CREATE TABLE sum11 (id INTEGER PRIMARY KEY, headword TEXT, definition TEXT);
        """)
        # Inflate the file with non-main-table content so it's > 1 MB.
        # Each row ~2 KB; 1000 rows comfortably exceeds the 1 MB threshold.
        big_text = "x" * 2048
        conn.executemany(
            "INSERT INTO sum11 (headword, definition) VALUES (?, ?)",
            [(f"word{i}", big_text) for i in range(1000)],
        )
        conn.commit()
        conn.close()

        assert p.stat().st_size > bs.MIN_PROTECTED_DB_BYTES
        populated, total = bs._db_is_populated(p)
        assert populated is True, (
            "file >1 MB must be protected even when main tables are empty "
            "(the #1563 wipe vector)"
        )
        assert total == 0  # diagnostic count is honest; verdict is not gated on it

    def test_large_file_protected_when_sqlite_connect_raises(self, tmp_path, monkeypatch):
        """File >1 MB but sqlite3.connect() raises → populated=True.

        Defense in depth: if a pathological SQLite state (corrupt header,
        WAL conflict, file lock) makes connect() raise, we still refuse
        to destroy a multi-MB file. Original code returned (False, 0)
        on sqlite3.Error and proceeded to unlink — that is the wipe.
        """
        p = tmp_path / "big_unreadable.db"
        # Write a 2 MB file of arbitrary bytes — connect() will fail to
        # open it as sqlite (header is wrong).
        p.write_bytes(b"\x00" * (2 * 1024 * 1024))
        assert p.stat().st_size > bs.MIN_PROTECTED_DB_BYTES

        # Belt + suspenders: also patch sqlite3.connect to raise even
        # if the OS magic accepts the file for some reason. Mock with
        # side_effect avoids unused-arg lint warnings vs a hand-rolled
        # def _raising_connect(*args, **kwargs).
        from unittest.mock import MagicMock
        raising = MagicMock(side_effect=sqlite3.OperationalError("simulated transient lock"))
        monkeypatch.setattr(bs.sqlite3, "connect", raising)

        populated, total = bs._db_is_populated(p)
        assert populated is True, (
            "file >1 MB must be protected even when sqlite errors "
            "(this is exactly the #1563 wipe vector)"
        )
        assert total == 0

    def test_small_corrupt_file_returns_false(self, tmp_path):
        """File <1 MB + sqlite errors → populated=False (legacy behavior).

        For small files, the file-size guard does not kick in. A file
        below the threshold is almost certainly a stub from a fresh
        sqlite3.connect() init (which makes <1 KB files) or an aborted
        rebuild. Destructive rebuild without --force is the intended
        behavior here. We don't want the new guard to break the
        "first-time build, no real DB yet" path.
        """
        p = tmp_path / "small_garbage.db"
        p.write_bytes(b"\x00garbage\x00")  # tiny + invalid sqlite
        assert p.stat().st_size < bs.MIN_PROTECTED_DB_BYTES

        populated, total = bs._db_is_populated(p)
        assert populated is False
        assert total == 0

    def test_refusal_message_reports_file_size(self, tmp_path, capsys):
        """Refusal print must include the file size, not just the row count.

        Before the #1563 fix, the message said "(N rows across main tables)".
        That was misleading when the issue was a transient COUNT error
        producing N=0 on a real DB. Post-fix it must include MB so an
        operator can immediately tell the file is non-trivially sized.
        """
        p = tmp_path / "big_empty_main.db"
        conn = sqlite3.connect(str(p))
        conn.executescript("""
            CREATE TABLE textbooks (id INTEGER PRIMARY KEY);
            CREATE TABLE literary_texts (id INTEGER PRIMARY KEY);
            CREATE TABLE external_articles (id INTEGER PRIMARY KEY);
            CREATE TABLE bulk (id INTEGER PRIMARY KEY, payload TEXT);
        """)
        conn.executemany(
            "INSERT INTO bulk (payload) VALUES (?)",
            [("x" * 2048,) for _ in range(1000)],
        )
        conn.commit()
        conn.close()
        assert p.stat().st_size > bs.MIN_PROTECTED_DB_BYTES

        bs.build(db_path=p, force=False)
        out = capsys.readouterr().out
        assert "MB on disk" in out, (
            f"refusal message must report file size, not just row count.\n"
            f"got: {out}"
        )
        assert "--force" in out


# ──────────────────────────────────────────────────────────────────────
# Wikipedia snapshot + restore
# ──────────────────────────────────────────────────────────────────────


class TestWikipediaSnapshot:
    def test_extract_from_populated_db(self, tmp_path):
        p = tmp_path / "with_wiki.db"
        _make_populated_db(p, with_wiki=True)
        wiki_rows, neg_rows = bs._extract_wikipedia_snapshot(p)
        assert len(wiki_rows) == 2
        assert len(neg_rows) == 1
        titles = {r[0] for r in wiki_rows}
        assert titles == {"Київ", "Шевченко"}
        assert neg_rows[0][0] == "Аналіз: Наслідки"

    def test_extract_from_db_without_wiki_tables(self, tmp_path):
        p = tmp_path / "no_wiki.db"
        _make_populated_db(p, with_wiki=False)
        wiki_rows, neg_rows = bs._extract_wikipedia_snapshot(p)
        assert wiki_rows == []
        assert neg_rows == []

    def test_extract_from_missing_db(self, tmp_path):
        wiki_rows, neg_rows = bs._extract_wikipedia_snapshot(tmp_path / "missing.db")
        assert wiki_rows == []
        assert neg_rows == []

    def test_restore_into_fresh_db(self, tmp_path):
        p = tmp_path / "fresh.db"
        conn = sqlite3.connect(str(p))
        # Create just the wikipedia schema
        conn.executescript("""
            CREATE TABLE wikipedia (
                id INTEGER PRIMARY KEY, title TEXT, url TEXT,
                text TEXT, char_count INTEGER, fetched_at TEXT
            );
            CREATE TABLE wikipedia_negative_cache (
                topic TEXT PRIMARY KEY, tried_at TEXT DEFAULT ''
            );
        """)
        wiki_rows = [("Test", "http://test", "Body", 4, "2026-04-11")]
        neg_rows = [("dead topic", "2026-04-11")]
        bs._restore_wikipedia_snapshot(conn, wiki_rows, neg_rows)
        conn.commit()
        w_count = conn.execute("SELECT COUNT(*) FROM wikipedia").fetchone()[0]
        n_count = conn.execute("SELECT COUNT(*) FROM wikipedia_negative_cache").fetchone()[0]
        conn.close()
        assert w_count == 1
        assert n_count == 1


# ──────────────────────────────────────────────────────────────────────
# build() safety gates
# ──────────────────────────────────────────────────────────────────────


class TestBuildSafetyGates:
    def test_refuses_to_destroy_populated_db_without_force(self, tmp_path, capsys):
        p = tmp_path / "populated.db"
        _make_populated_db(p)
        mtime_before = p.stat().st_mtime
        size_before = p.stat().st_size

        result = bs.build(db_path=p, force=False)

        # DB file still exists and is byte-identical
        assert p.exists()
        assert p.stat().st_mtime == mtime_before
        assert p.stat().st_size == size_before
        assert result == p

        out = capsys.readouterr().out
        assert "already populated" in out
        assert "--force" in out

    def test_dry_run_never_mutates(self, tmp_path, capsys):
        p = tmp_path / "populated.db"
        _make_populated_db(p)
        mtime_before = p.stat().st_mtime
        size_before = p.stat().st_size

        bs.build(db_path=p, force=True, dry_run=True)

        assert p.exists()
        assert p.stat().st_mtime == mtime_before
        assert p.stat().st_size == size_before

        out = capsys.readouterr().out
        assert "DRY RUN" in out
        assert "175 rows" in out

    def test_dry_run_on_missing_db(self, tmp_path, capsys):
        p = tmp_path / "absent.db"
        bs.build(db_path=p, dry_run=True)
        assert not p.exists()
        out = capsys.readouterr().out
        assert "DRY RUN" in out
        assert "no existing populated DB" in out


# ──────────────────────────────────────────────────────────────────────
# Wikipedia preservation across rebuild (integration, stubbed ingest)
# ──────────────────────────────────────────────────────────────────────


class TestWikipediaPreservation:
    def test_wiki_rows_survive_force_rebuild(self, tmp_path):
        p = tmp_path / "populated.db"
        _make_populated_db(p, with_wiki=True)

        # Patch the expensive ingest path so the test is fast + offline
        with patch.object(bs, "_ingest_jsonl", return_value=0):
            # Patch GDRIVE_DATA + EXTERNAL_DIR to empty tmp dirs so the
            # real ingest loops over zero files cleanly
            empty_gd = tmp_path / "empty_gd"
            empty_gd.mkdir()
            (empty_gd / "textbook_chunks").mkdir()
            (empty_gd / "literary_texts").mkdir()
            empty_ext = tmp_path / "empty_ext"
            empty_ext.mkdir()
            with patch.object(bs, "GDRIVE_DATA", empty_gd), \
                 patch.object(bs, "EXTERNAL_DIR", empty_ext):
                bs.build(db_path=p, force=True, preserve_wiki=True)

        # Verify wikipedia rows were preserved
        conn = sqlite3.connect(str(p))
        try:
            wiki_count = conn.execute("SELECT COUNT(*) FROM wikipedia").fetchone()[0]
            neg_count = conn.execute(
                "SELECT COUNT(*) FROM wikipedia_negative_cache"
            ).fetchone()[0]
        finally:
            conn.close()
        assert wiki_count == 2, f"wikipedia rows lost: {wiki_count}"
        assert neg_count == 1, f"negative cache lost: {neg_count}"

    def test_no_preserve_wiki_wipes_the_tables(self, tmp_path):
        p = tmp_path / "populated.db"
        _make_populated_db(p, with_wiki=True)

        with patch.object(bs, "_ingest_jsonl", return_value=0):
            empty_gd = tmp_path / "empty_gd"
            empty_gd.mkdir()
            (empty_gd / "textbook_chunks").mkdir()
            (empty_gd / "literary_texts").mkdir()
            empty_ext = tmp_path / "empty_ext"
            empty_ext.mkdir()
            with patch.object(bs, "GDRIVE_DATA", empty_gd), \
                 patch.object(bs, "EXTERNAL_DIR", empty_ext):
                bs.build(db_path=p, force=True, preserve_wiki=False)

        # wikipedia table should be empty (schema still created by rebuild)
        conn = sqlite3.connect(str(p))
        try:
            wiki_count = conn.execute("SELECT COUNT(*) FROM wikipedia").fetchone()[0]
            neg_count = conn.execute(
                "SELECT COUNT(*) FROM wikipedia_negative_cache"
            ).fetchone()[0]
        finally:
            conn.close()
        assert wiki_count == 0
        assert neg_count == 0

    def test_ulif_cache_survives_force_rebuild(self, tmp_path):
        p = tmp_path / "populated.db"
        _make_populated_db(p)
        _add_ulif_dictua_cache(p)
        digest = hashlib.sha256(b"<html>cached</html>").hexdigest()

        with patch.object(bs, "_ingest_jsonl", return_value=0):
            empty_gd = tmp_path / "empty_gd"
            empty_gd.mkdir()
            (empty_gd / "textbook_chunks").mkdir()
            (empty_gd / "literary_texts").mkdir()
            empty_ext = tmp_path / "empty_ext"
            empty_ext.mkdir()
            with patch.object(bs, "GDRIVE_DATA", empty_gd), \
                 patch.object(bs, "EXTERNAL_DIR", empty_ext):
                bs.build(db_path=p, force=True)

        conn = sqlite3.connect(str(p))
        try:
            assert conn.execute("SELECT 1 FROM sqlite_master WHERE name='ulif_dictua_raw_responses'").fetchone() is None
            assert ulif_raw_cache.get(digest, path=ulif_raw_cache.cache_path(p)) == b"<html>cached</html>"
            entry = conn.execute(
                "SELECT id, normalized_query, status FROM ulif_dictua_entries"
            ).fetchone()
            assert entry == (7, "привіт", "ok")
            section = conn.execute(
                "SELECT entry_id, kind FROM ulif_dictua_sections"
            ).fetchone()
            assert section == (7, "paradigm")
        finally:
            conn.close()


class TestSum20Preservation:
    def test_sum20_tables_survive_force_rebuild(self, tmp_path):
        from wiki.sum20_official import ensure_sum20_official_schema

        p = tmp_path / "populated.db"
        _make_populated_db(p)
        conn = sqlite3.connect(str(p))
        ensure_sum20_official_schema(conn)
        conn.execute(
            """
            INSERT INTO sum20_articles
                (id, wordid, normalized_lookup_key, headword, stressed_headword,
                 article_html, article_text, definition_text, official_url,
                 fetched_at, content_sha256, parser_version)
            VALUES (5, 77, 'привіт', 'привіт', 'приві́т', '<p/>', 'привіт', 'вітання',
                    'https://example.invalid/77', '2026-10-01', 'abc', 'v')
            """
        )
        conn.execute(
            "INSERT INTO sum20_senses (article_id, sense_order, definition) VALUES (5, 1, 'вітання')"
        )
        # A table a later change adds: only the name prefix identifies it.
        conn.execute("CREATE TABLE sum20_mirror_rows (id INTEGER PRIMARY KEY, body TEXT)")
        conn.execute("INSERT INTO sum20_mirror_rows (body) VALUES ('дзеркало')")
        # Ordinary data whose name looks like a full-text shadow table.
        conn.execute("CREATE TABLE sum20_articles_fts_content (id INTEGER PRIMARY KEY, body TEXT)")
        conn.execute("INSERT INTO sum20_articles_fts_content (body) VALUES ('не тінь')")
        conn.commit()
        conn.close()

        empty_gd = tmp_path / "empty_gd"
        empty_gd.mkdir()
        (empty_gd / "textbook_chunks").mkdir()
        (empty_gd / "literary_texts").mkdir()
        empty_ext = tmp_path / "empty_ext"
        empty_ext.mkdir()
        with patch.object(bs, "_ingest_jsonl", return_value=0), \
             patch.object(bs, "GDRIVE_DATA", empty_gd), \
             patch.object(bs, "EXTERNAL_DIR", empty_ext):
            bs.build(db_path=p, force=True)

        conn = sqlite3.connect(str(p))
        try:
            assert conn.execute("SELECT wordid, headword FROM sum20_articles").fetchall() == [(77, "привіт")]
            assert conn.execute("SELECT article_id, definition FROM sum20_senses").fetchall() == [(5, "вітання")]
            assert conn.execute("SELECT body FROM sum20_mirror_rows").fetchall() == [("дзеркало",)]
            assert conn.execute("SELECT body FROM sum20_articles_fts_content").fetchall() == [("не тінь",)]
            # Lookup indexes are named idx_sum20_*, so the name prefix alone misses them.
            assert {
                "idx_sum20_articles_lookup", "idx_sum20_senses_article", "idx_sum20_citations_article",
            } <= {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
            assert conn.execute(
                "SELECT rowid FROM sum20_articles_fts WHERE sum20_articles_fts MATCH 'привіт'"
            ).fetchall() == [(5,)]
        finally:
            conn.close()


# ──────────────────────────────────────────────────────────────────────
# #4859 — build validation + failure-atomic forced rebuild
# ──────────────────────────────────────────────────────────────────────


class TestBuildValidation:
    """Row-count + FTS integrity validation that must run BEFORE the
    atomic swap (#4859 acceptance: "FTS + row-count validation runs
    before swap")."""

    def test_raises_on_row_count_mismatch(self, tmp_path):
        db_path = tmp_path / "validate.db"
        conn = sqlite3.connect(str(db_path))
        conn.executescript(bs.SCHEMA)
        conn.commit()
        with pytest.raises(bs.BuildValidationError, match="textbooks"):
            bs._validate_build(conn, {"textbooks": 5})
        conn.close()

    def test_passes_on_matching_empty_db(self, tmp_path):
        db_path = tmp_path / "validate.db"
        conn = sqlite3.connect(str(db_path))
        conn.executescript(bs.SCHEMA)
        conn.commit()
        # Should not raise: 0 rows expected, 0 rows present, fresh FTS
        # shadow tables are trivially consistent with empty content.
        bs._validate_build(conn, {"textbooks": 0, "external_articles": 0})
        conn.close()


class TestForcedRebuildFailureAtomicity:
    """#4859: any failure during a forced rebuild — including a
    validation failure — must leave the pre-existing live DB untouched
    and must not swap the temp file into place."""

    def test_validation_failure_prevents_swap(self, tmp_path):
        p = tmp_path / "populated.db"
        _make_populated_db(p)
        original_bytes = p.read_bytes()

        empty_gd = tmp_path / "empty_gd"
        (empty_gd / "textbook_chunks").mkdir(parents=True)
        (empty_gd / "literary_texts").mkdir(parents=True)
        empty_ext = tmp_path / "empty_ext"
        empty_ext.mkdir()

        def _boom(conn, expected_counts):
            raise bs.BuildValidationError("synthetic validation failure for #4859 test")

        with patch.object(bs, "_ingest_jsonl", return_value=0), \
             patch.object(bs, "_validate_build", side_effect=_boom), \
             patch.object(bs, "GDRIVE_DATA", empty_gd), \
             patch.object(bs, "EXTERNAL_DIR", empty_ext):
            with pytest.raises(bs.BuildValidationError):
                bs.build(db_path=p, force=True)

        # Live DB is byte-identical — the swap never happened.
        assert p.read_bytes() == original_bytes

        leftovers = list(tmp_path.glob(f".{p.name}.*"))
        assert leftovers == [], f"temp build artifacts leaked: {leftovers}"

    def test_ingest_failure_prevents_swap(self, tmp_path):
        """A raise during ingestion (not just explicit validation) must
        also leave the live DB untouched — atomicity covers the whole
        build, not only the final validation call."""
        p = tmp_path / "populated.db"
        _make_populated_db(p)
        original_bytes = p.read_bytes()

        empty_gd = tmp_path / "empty_gd"
        (empty_gd / "textbook_chunks").mkdir(parents=True)
        (empty_gd / "literary_texts").mkdir(parents=True)
        empty_ext = tmp_path / "empty_ext"
        empty_ext.mkdir()

        def _explode(*_args, **_kwargs):
            raise ValueError("simulated malformed-JSONL failure mid-ingest")

        with patch.object(bs, "_ingest_jsonl", side_effect=_explode), \
             patch.object(bs, "GDRIVE_DATA", empty_gd), \
             patch.object(bs, "EXTERNAL_DIR", empty_ext):
            with pytest.raises(ValueError, match="simulated malformed-JSONL"):
                bs.build(db_path=p, force=True)

        assert p.read_bytes() == original_bytes
        leftovers = list(tmp_path.glob(f".{p.name}.*"))
        assert leftovers == [], f"temp build artifacts leaked: {leftovers}"


# ──────────────────────────────────────────────────────────────────────
# CLI argument parsing
# ──────────────────────────────────────────────────────────────────────


class TestCliParse:
    def test_default_no_flags(self):
        args = bs._parse_args([])
        assert args.force is False
        assert args.dry_run is False
        assert args.no_preserve_wiki is False
        assert args.db_path is None

    def test_force_flag(self):
        args = bs._parse_args(["--force"])
        assert args.force is True

    def test_dry_run_flag(self):
        args = bs._parse_args(["--dry-run"])
        assert args.dry_run is True

    def test_no_preserve_wiki_flag(self):
        args = bs._parse_args(["--no-preserve-wiki"])
        assert args.no_preserve_wiki is True

    def test_db_path_override(self):
        args = bs._parse_args(["--db-path", "/tmp/test.db"])
        assert args.db_path == Path("/tmp/test.db")

    def test_combined_flags(self):
        args = bs._parse_args(["--force", "--dry-run", "--no-preserve-wiki"])
        assert args.force is True
        assert args.dry_run is True
        assert args.no_preserve_wiki is True

    def test_help_flag_does_not_touch_disk(self, capsys):
        # Critical safety test: `--help` must exit cleanly without any
        # destructive side effects. Before the fix, running any flag at
        # all would nuke sources.db.
        with pytest.raises(SystemExit) as exc_info:
            bs._parse_args(["--help"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "usage:" in captured.out


class TestJournalModeAfterRebuild:
    """#8527: the live path is WAL again after the atomic swap, so evidence readers that pin a
    snapshot never block the ULIF walk's commits."""

    def _rebuild(self, tmp_path: Path) -> Path:
        p = tmp_path / "populated.db"
        _make_populated_db(p)
        with patch.object(bs, "_ingest_jsonl", return_value=0):
            empty_gd = tmp_path / "empty_gd"
            empty_gd.mkdir()
            (empty_gd / "textbook_chunks").mkdir()
            (empty_gd / "literary_texts").mkdir()
            empty_ext = tmp_path / "empty_ext"
            empty_ext.mkdir()
            with patch.object(bs, "GDRIVE_DATA", empty_gd), patch.object(bs, "EXTERNAL_DIR", empty_ext):
                bs.build(db_path=p, force=True)
        return p

    def test_rebuild_leaves_wal_and_a_pinned_reader_never_blocks_a_writer(self, tmp_path, capsys):
        from scripts.curriculum.evidence import sources

        p = self._rebuild(tmp_path)
        assert "journal_mode=wal declared" in capsys.readouterr().out

        # PRAGMA on a fresh connection and the file header both say WAL.
        conn = sqlite3.connect(str(p))
        try:
            assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        finally:
            conn.close()
        assert p.read_bytes()[18:20] == b"\x02\x02"
        assert sources.journal_mode_from_header(p) == "wal"

        # A pinned evidence snapshot on the rebuilt file …
        with sources.Sources(sources_db=p) as api:
            assert api.get_textbook_file_chunks("after-rebuild") == []
            assert api.journal_mode == "wal"
            # … while a second connection commits a write, promptly and without "database is locked".
            writer = sqlite3.connect(str(p), timeout=2.0)
            try:
                with writer:
                    writer.execute(
                        "INSERT INTO textbooks (chunk_id, title, text, source_file) VALUES (?, ?, ?, ?)",
                        ("c-new", "t", "text written past a pinned reader", "after-rebuild"),
                    )
            finally:
                writer.close()
            assert api.get_textbook_file_chunks("after-rebuild") == []  # the snapshot is unchanged
        fresh = sqlite3.connect(str(p))
        try:
            assert fresh.execute("SELECT COUNT(*) FROM textbooks WHERE source_file='after-rebuild'").fetchone()[0] == 1
        finally:
            fresh.close()

    def test_published_generation_reports_its_delete_journal_mode(self, tmp_path, capsys):
        from lu_machinery.storage import generations

        selector = tmp_path / generations.SELECTOR_NAME
        _make_populated_db(selector)
        bs.declare_wal(selector)
        selector.chmod(0o444)
        with generations.writer_lock(selector) as held:
            previous = generations.publish_generation(selector, held, mode="bootstrap").generation
        bs.build(selector, tmp_path, tmp_path, tmp_path, force=True)
        published = selector.resolve(strict=True)
        assert published != previous
        assert published.read_bytes()[18:20] == b"\x01\x01"
        assert f"Published generation {published.name} (journal_mode=delete)" in capsys.readouterr().out

    def test_declare_wal_fails_loudly_when_sqlite_declines(self, tmp_path):
        p = tmp_path / "plain.db"
        _make_populated_db(p)
        fake = type("FakeConn", (), {})()
        fake.execute = lambda sql: type("Cur", (), {"fetchone": staticmethod(lambda: ("delete",))})()
        fake.close = lambda: None
        with patch.object(bs.sqlite3, "connect", return_value=fake):
            with pytest.raises(RuntimeError, match="expected 'wal'"):
                bs.declare_wal(p)


@pytest.mark.parametrize("mutation", ["missing", "lost_row", "reorder_rows", "pos", "shrink", "reorder_items", "replace_item"])
def test_dmklinger_rebuild_refuses_loss_and_preserves_target(tmp_path, mutation):
    import json

    db, gd = tmp_path / "staged.db", tmp_path / "bulk"
    source = gd / "dmklinger-uk-en/chunks.jsonl"
    source.parent.mkdir(parents=True)
    old = [
        {"word": "sample", "pos": "noun", "translations": ["one", "two"], "text": "stable"},
        {"word": "sample", "pos": "verb", "translations": ["three"], "text": "stable"},
        {"word": "sample", "pos": "noun", "translations": ["duplicate"], "text": "stable"},
    ]
    source.write_text("".join(json.dumps(row) + "\n" for row in old))
    with sqlite3.connect(db) as conn:
        conn.executescript(bs.SCHEMA)
        bs._ingest_jsonl(conn, "dmklinger_uk_en", source, ["word", "pos", "translations", "text", "source"], "fixture")
    before = db.read_bytes()
    if mutation == "missing":
        source.unlink()
    else:
        proposed = json.loads(json.dumps(old))
        if mutation == "lost_row":
            proposed.pop()
        elif mutation == "reorder_rows":
            proposed.reverse()
        elif mutation == "pos":
            proposed[0]["pos"] = "changed"
        elif mutation == "shrink":
            proposed[0]["translations"].pop()
        elif mutation == "reorder_items":
            proposed[0]["translations"].reverse()
        else:
            proposed[0]["translations"][0] = "changed"
        source.write_text("".join(json.dumps(row) + "\n" for row in proposed))
    with pytest.raises(bs.BuildValidationError, match="dmklinger conservation"):
        bs.build(db_path=db, external_dir=tmp_path / "empty", textbook_dir=tmp_path / "empty", gdrive_dir=gd, force=True)
    assert db.read_bytes() == before
    assert not list(tmp_path.glob(".staged.db.*.building*"))


@pytest.mark.parametrize("existing", ["absent", "no_table", "empty", "populated"])
def test_dmklinger_fixture_build_and_monotonic_rebuild(tmp_path, existing):
    import json

    db, gd = tmp_path / "staged.db", tmp_path / "bulk"
    source = gd / "dmklinger-uk-en/chunks.jsonl"
    source.parent.mkdir(parents=True)
    entries = [
        {"word": "sample", "pos": "noun", "translations": ["one"], "text": "stable", "source": "fixture"},
        {"word": "sample", "pos": "noun", "translations": ["duplicate"], "text": "stable", "source": "fixture"},
    ]
    source.write_text("".join(json.dumps(row) + "\n" for row in entries))
    if existing != "absent":
        with sqlite3.connect(db) as conn:
            if existing == "no_table":
                conn.execute("CREATE TABLE unrelated (value TEXT)")
            else:
                conn.executescript(bs.SCHEMA)
                if existing == "populated":
                    bs._ingest_jsonl(conn, "dmklinger_uk_en", source, ["word", "pos", "translations", "text", "source"], "fixture")
    entries[0]["translations"].append("new item")
    source.write_text("".join(json.dumps(row) + "\n" for row in entries))
    bs.build(db_path=db, external_dir=tmp_path / "empty", textbook_dir=tmp_path / "empty", gdrive_dir=gd, force=True)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT word,pos,translations FROM dmklinger_uk_en ORDER BY id").fetchall() == [
            ("sample", "noun", '["one", "new item"]'), ("sample", "noun", '["duplicate"]'),
        ]


def test_first_time_build_without_db_path_creates_store_and_dry_run_succeeds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: first-time build_sources_db.py without --db-path fails with store_missing on an empty data/ dir."""
    repo = tmp_path / "repo"
    (repo / "data").mkdir(parents=True)
    empty = tmp_path / "empty"
    empty.mkdir()

    monkeypatch.delenv("LU_SOURCES_DB", raising=False)
    monkeypatch.setattr(bs, "PROJECT_ROOT", repo)
    monkeypatch.setattr(bs, "EXTERNAL_DIR", empty)
    monkeypatch.setattr(bs, "DEFAULT_MANIFEST_DB", tmp_path / "embeddings" / "manifest.db")

    dry_target = bs.build(external_dir=empty, textbook_dir=empty, gdrive_dir=empty, dry_run=True)
    assert dry_target == repo / "data" / "sources.db"
    assert not dry_target.exists()

    with patch.object(bs, "_ingest_jsonl", return_value=0):
        built = bs.build(external_dir=empty, textbook_dir=empty, gdrive_dir=empty)
    assert built == repo / "data" / "sources.db"
    assert built.is_file()


def test_linked_worktree_implicit_build_refuses_without_mutating_primary_selector(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: implicit build_sources_db --force from a linked worktree overwrites primary live store and drops external_articles."""
    from lu_machinery.storage import generations

    primary = tmp_path / "primary"
    selector = primary / "data" / generations.SELECTOR_NAME
    selector.parent.mkdir(parents=True)
    _make_populated_db(selector)
    bs.declare_wal(selector)
    selector.chmod(0o444)
    with generations.writer_lock(selector) as held:
        previous = generations.publish_generation(selector, held, mode="bootstrap").generation

    gitdir = primary / ".git" / "worktrees" / "worker"
    gitdir.mkdir(parents=True)
    worktree = primary / ".worktrees" / "dispatch" / "agy" / "worker"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    empty = tmp_path / "empty"
    empty.mkdir()

    monkeypatch.delenv("LU_SOURCES_DB", raising=False)
    monkeypatch.setattr(bs, "PROJECT_ROOT", worktree)
    monkeypatch.setattr(bs, "EXTERNAL_DIR", worktree / "data" / "external_articles")
    monkeypatch.setattr(bs, "DEFAULT_MANIFEST_DB", tmp_path / "embeddings" / "manifest.db")

    with pytest.raises(RuntimeError, match="--db-path"):
        bs.build(textbook_dir=empty, gdrive_dir=empty, force=True)

    assert selector.resolve(strict=True) == previous
    with sqlite3.connect(str(selector.resolve(strict=True))) as conn:
        assert conn.execute("SELECT COUNT(*) FROM external_articles").fetchone()[0] == 25


def test_build_with_env_selector_override_publishes_new_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: LU_SOURCES_DB selector override is dereferenced to a generation path and fails rebuild_requires_selector."""
    from lu_machinery.storage import generations

    store_dir = tmp_path / "store"
    store_dir.mkdir()
    selector = store_dir / generations.SELECTOR_NAME
    _make_populated_db(selector)
    bs.declare_wal(selector)
    selector.chmod(0o444)
    with generations.writer_lock(selector) as held:
        previous = generations.publish_generation(selector, held, mode="bootstrap").generation

    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("LU_SOURCES_DB", str(selector))
    monkeypatch.setattr(bs, "DEFAULT_MANIFEST_DB", tmp_path / "embeddings" / "manifest.db")

    with patch.object(bs, "_ingest_jsonl", return_value=0):
        bs.build(external_dir=empty, textbook_dir=empty, gdrive_dir=empty, force=True)

    published = selector.resolve(strict=True)
    assert published != previous
    assert published.read_bytes()[18:20] == b"\x01\x01"
