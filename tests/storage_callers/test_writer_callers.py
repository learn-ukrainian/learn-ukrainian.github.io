"""Public writer entry points preserve transactions and close before lock release."""

import contextlib
import hashlib
import json
import sqlite3
from datetime import UTC, datetime

import pytest
from lu_machinery.storage import generations, topology

from scripts.ingest import dictionary_ingest as writer


class Adapter:
    source = "fixture"

    def __init__(self):
        self.connection = None

    def parse(self, text):
        return [text]

    def ensure_schema(self, connection):
        self.connection = connection
        connection.execute("CREATE TABLE IF NOT EXISTS proof(value TEXT)")

    def insert_row(self, connection, row):
        connection.execute("INSERT INTO proof VALUES (?)", (row,))
        return True

    def rebuild_fts(self, connection):
        pass


def test_public_cli_help_exposes_creation_declarations(capsys):
    with pytest.raises(SystemExit) as stopped:
        writer.main(["--help"])
    assert stopped.value.code == 0
    help_text = capsys.readouterr().out
    assert "--db-role {active,staging,shadow}" in help_text
    assert "--create-db" in help_text


def test_public_ingest_requires_declared_creation_and_dry_run_creates_nothing(tmp_path):
    path = tmp_path / "output.db"
    source = tmp_path / "input.txt"
    source.write_text("preserved")
    with pytest.raises(ValueError, match="store_missing"):
        writer.ingest(Adapter(), source, path, dry_run=False, force=False)
    assert not path.exists()
    writer.ingest(Adapter(), source, path, dry_run=True, force=False, db_role="staging", create=True)
    assert not path.exists()
    writer.ingest(Adapter(), source, path, dry_run=False, force=False, db_role="staging", create=True)
    writer.ingest(Adapter(), source, path, dry_run=False, force=False)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT value FROM proof").fetchall() == [("preserved",), ("preserved",)]


def _select_delete_generation(selector):
    """Point ``selector`` at one held DELETE-mode generation with its published receipt: the published store layout."""
    directory = selector.parent / generations.GENERATIONS_DIRNAME
    directory.mkdir(parents=True)
    seed = directory / "seed.db"
    with contextlib.closing(sqlite3.connect(seed)) as connection:
        connection.execute("CREATE TABLE seed(value TEXT)")
        connection.commit()
    content = seed.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    generation = directory / generations.generation_name(digest, datetime(2026, 1, 1, tzinfo=UTC))
    seed.rename(generation)
    generations.hold_database(generation)
    receipt = {
        "schema": generations.RECEIPT_SCHEMA,
        "generation": generation.name,
        "previous": None,
        "sha256": digest,
        "size_bytes": len(content),
        "published_at": "2026-01-01T00:00:00Z",
        "mode": "bootstrap",
        "state": "published",
    }
    generations.receipt_path(generation).write_text(json.dumps(receipt), encoding="utf-8")
    selector.symlink_to(f"{generations.GENERATIONS_DIRNAME}/{generation.name}")


def test_live_writer_connection_closes_before_lock_release(tmp_path, monkeypatch):
    root = tmp_path / "primary"
    (root / ".git").mkdir(parents=True)
    (root / "data").mkdir()
    path = root / "data" / "sources.db"
    _select_delete_generation(path)
    # The store's free-space margins are machinery settings; this store is a few kilobytes.
    monkeypatch.setenv("LU_EVIDENCE_FREE_DISK_FLOOR_BYTES", "0")
    monkeypatch.setenv("LU_SOURCES_STAGE_GROWTH_BYTES", "0")
    monkeypatch.delenv(generations.ENV_WRITER_FD, raising=False)
    monkeypatch.delenv(generations.ENV_WRITER_SELECTOR, raising=False)
    source = tmp_path / "input.txt"
    source.write_text("committed")
    monkeypatch.setattr(topology, "live_store_path", lambda: path)
    monkeypatch.setattr(writer, "__file__", str(root / "scripts/ingest/dictionary_ingest.py"))
    adapter = Adapter()

    @contextlib.contextmanager
    def observed(request):
        with generations.store_writer(request) as selected:
            yield selected
            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                adapter.connection.execute("SELECT 1")
    monkeypatch.setattr(writer, "store_writer", observed)
    writer.ingest(adapter, source, path, dry_run=False, force=False)
    from lu_machinery.lib.readonly_sqlite import open_readonly

    with open_readonly(path) as connection:
        assert connection.execute("SELECT value FROM proof").fetchall() == [("committed",)]
