"""#11115: the Sources MCP server heals a stale long-lived database connection.

A server that has been up for days keeps process-wide SQLite connections. When
the database file is rewritten under one, the held connection raises
``DatabaseError: database disk image is malformed`` although a fresh connection
reads the file fine. These tests drive the real ``collection_stats`` tool (real
``_get_conn``/``_open_conn`` cache in ``wiki.sources_db``) against a temporary
database, break the held connection by truncating the file in place, and check
the discard-reopen-retry path, the typed failure and the request-log record.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import importlib.util
import inspect
import json
import shutil
import sqlite3
import subprocess
import sys
import threading
from pathlib import Path
from typing import ClassVar

import mcp
import pytest
import requests

SERVER_PATH = Path(__file__).resolve().parents[1] / ".mcp" / "servers" / "sources" / "server.py"
ROW_COUNT = 400


def _load_sources_server():
    assert requests.__name__ == "requests"
    assert mcp.__name__ == "mcp"
    spec = importlib.util.spec_from_file_location("mcp_sources_db_self_heal_server", SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def server():
    return _load_sources_server()


@pytest.fixture()
def sdb(server):
    """The ``wiki.sources_db`` module the server's tools use (importable once the server loaded)."""
    return importlib.import_module("wiki.sources_db")


@pytest.fixture()
def db(server, sdb, tmp_path, monkeypatch):
    path = tmp_path / "sources.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE textbooks (id INTEGER PRIMARY KEY, body TEXT)")
    conn.executemany("INSERT INTO textbooks (body) VALUES (?)", [("т" * 200,)] * ROW_COUNT)
    conn.commit()
    conn.close()
    monkeypatch.setattr(sdb, "SOURCES_DB_PATH", path)
    monkeypatch.setattr(sdb, "_conn", None)
    monkeypatch.setattr(sdb, "_connection_factory", server._ObservedConnection)
    monkeypatch.setenv("LU_MCP_SOURCES_LOG_DIR", str(tmp_path / "logs"))
    yield path
    held = sdb._conn
    monkeypatch.setattr(sdb, "_conn", None)
    if held is not None:
        held.close()


def _stats(server, name: str = "collection_stats"):
    return asyncio.run(server._dispatch_tool_call(name, {}))


def _log_entries(tmp_path: Path) -> list[dict]:
    log = tmp_path / "logs" / "mcp-sources-requests.jsonl"
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


def _truncate_in_place(path: Path) -> bytes:
    original = path.read_bytes()
    with open(path, "r+b") as handle:
        handle.truncate(5000)
    return original


def _restore_in_place(path: Path, original: bytes) -> None:
    with open(path, "r+b") as handle:
        handle.write(original)
        handle.truncate(len(original))


def test_held_connection_that_raises_database_error_is_replaced_and_call_succeeds(server, sdb, db, monkeypatch):
    content, is_error, _ = _stats(server)  # opens and caches the process-wide connection
    assert is_error is False and json.loads(content[0].text) == {"textbooks": ROW_COUNT}
    held = sdb._conn
    assert held is not None

    original = _truncate_in_place(db)
    with pytest.raises(sqlite3.DatabaseError, match="malformed"):
        held.execute("SELECT COUNT(*) FROM textbooks").fetchone()  # the held connection is bad

    # The file is healthy again by the time the server reopens (the incident's state:
    # a fresh connection reads the file fine).
    real_discard = server._discard_cached_connections

    def restore_then_discard(database, seen=None):
        _restore_in_place(db, original)
        return real_discard(database, seen)

    monkeypatch.setattr(server, "_discard_cached_connections", restore_then_discard)

    content, is_error, _ = _stats(server)
    assert is_error is False
    assert json.loads(content[0].text) == {"textbooks": ROW_COUNT}
    assert sdb._conn is not held and sdb._conn is not None


def test_persistent_failure_returns_typed_error_naming_the_database(server, sdb, db, tmp_path):
    _stats(server)
    _truncate_in_place(db)  # stays damaged: the reopen fails too

    content, is_error, typed = _stats(server)

    assert is_error is True
    payload = json.loads(content[0].text)
    assert payload == typed
    assert payload["status"] == "error"
    assert payload["error_code"] == "database_unavailable"
    assert payload["database"] == "sources.db"
    assert payload["error_class"] == "DatabaseError"
    assert payload["retried"] is True and payload["reopened"] is True
    assert str(tmp_path) not in content[0].text and "malformed" not in content[0].text


def test_wire_path_carries_the_typed_error_not_a_bare_tool_call_failed(server, sdb, db):
    _stats(server)
    _truncate_in_place(db)

    params = server.CallToolRequestParams(name="collection_stats", arguments={})
    result = asyncio.run(server._on_call_tool(None, params))

    assert result.is_error is True
    assert result.content[0].text != "Tool call failed: collection_stats."
    assert json.loads(result.content[0].text)["error_code"] == "database_unavailable"
    assert result.structured_content["database"] == "sources.db"


def test_recovered_self_heal_is_recorded_in_the_request_log(server, sdb, db, tmp_path, monkeypatch):
    _stats(server)
    original = _truncate_in_place(db)
    real_discard = server._discard_cached_connections

    def restore_then_discard(database, seen=None):
        _restore_in_place(db, original)
        return real_discard(database, seen)

    monkeypatch.setattr(server, "_discard_cached_connections", restore_then_discard)
    _stats(server)

    healed = _log_entries(tmp_path)[-1]
    assert healed["tool"] == "collection_stats"
    assert healed["self_heal"] == {
        "database": "sources.db",
        "error_class": "DatabaseError",
        "reopened": True,
        "recovered": True,
    }
    assert "error" not in healed
    assert str(tmp_path) not in json.dumps(healed)


def test_failed_self_heal_is_recorded_in_the_request_log(server, sdb, db, tmp_path):
    _stats(server)
    _truncate_in_place(db)
    _stats(server)

    failed = _log_entries(tmp_path)[-1]
    assert failed["self_heal"] == {
        "database": "sources.db",
        "error_class": "DatabaseError",
        "reopened": True,
        "recovered": False,
    }
    assert failed["error"].startswith("SourcesDatabaseUnavailable")
    assert str(tmp_path) not in json.dumps(failed)


def test_privacy_mode_log_keeps_self_heal_and_no_error_text(server, sdb, db, tmp_path):
    _stats(server)
    _truncate_in_place(db)
    asyncio.run(server._dispatch_tool_call("collection_stats", {"_privacy_mode": True}))

    entry = _log_entries(tmp_path)[-1]
    assert entry["privacy_mode"] is True
    assert entry["self_heal"]["recovered"] is False
    assert entry["error_class"] == "SourcesDatabaseUnavailable"
    assert "unavailable after reopen" not in json.dumps(entry)


def test_healthy_call_has_no_self_heal_field(server, sdb, db, tmp_path):
    _stats(server)
    assert "self_heal" not in _log_entries(tmp_path)[-1]


def test_database_error_that_is_not_a_stale_connection_is_not_retried(server, monkeypatch):
    calls: list[int] = []

    async def bad_query(_arguments):
        calls.append(1)
        raise sqlite3.OperationalError('fts5: syntax error near "("')

    monkeypatch.setattr(server, "handle_collection_stats", bad_query)
    content, is_error, typed = _stats(server)

    assert is_error is True and typed is None
    assert calls == [1]
    assert "fts5: syntax error" in content[0].text


def test_discard_covers_both_import_names_and_leaves_other_databases_alone(server, monkeypatch):
    class Store:
        def __init__(self) -> None:
            self._conn = object()

        @staticmethod
        def _read_db_path() -> Path:
            return Path("fake-store")

        @staticmethod
        def _open_conn(path: Path, *, read_only: bool) -> object:
            assert read_only
            return object()

    class Vesum:
        _vesum_conn = object()
        closed = 0

        def close_vesum_conn(self) -> None:
            self.closed += 1
            self._vesum_conn = None

    short, full, vesum = Store(), Store(), Vesum()
    old_short, old_full = short._conn, full._conn
    monkeypatch.setitem(server.sys.modules, "wiki.sources_db", short)
    monkeypatch.setitem(server.sys.modules, "scripts.wiki.sources_db", full)
    monkeypatch.setitem(server.sys.modules, "scripts.verification.vesum", vesum)
    monkeypatch.delitem(server.sys.modules, "verification.vesum", raising=False)
    assert server._discard_cached_connections("sources.db") is True
    assert short._conn is not None and short._conn is not old_short
    assert full._conn is not None and full._conn is not old_full
    assert short._conn is not full._conn
    assert vesum._vesum_conn is not None and vesum.closed == 0

    assert server._discard_cached_connections("vesum.db") is True
    assert vesum._vesum_conn is None and vesum.closed == 1

    assert server._discard_cached_connections("vesum.db") is False  # nothing cached any more


# --- #11115 round 2: false recovery, connection race, WikiCache close ---------


def _add_dictionary_tables(path: Path) -> None:
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE style_guide (id INTEGER PRIMARY KEY, word TEXT, text TEXT)")
    conn.execute("INSERT INTO style_guide (word, text) VALUES ('Приймати участь', 'брати участь')")
    conn.execute("CREATE TABLE grinchenko (id INTEGER PRIMARY KEY, word TEXT, text TEXT)")
    conn.execute("INSERT INTO grinchenko (word, text) VALUES ('Вода', 'рідина')")
    conn.commit()
    conn.close()


def _flaky_factory(server, message: str, failures: int | None = None):
    """A connection class whose data queries raise ``OperationalError(message)``.

    The class counts down ``failures`` raises (``None``: every query fails);
    ``PRAGMA`` statements always work so a connection can be opened.
    """

    class State:
        left = failures

    def raise_error(self, sql, *args, **kwargs):
        if str(sql).lstrip().upper().startswith("PRAGMA"):
            return sqlite3.Cursor.execute(self, sql, *args, **kwargs)
        if State.left is not None:
            if State.left <= 0:
                return sqlite3.Cursor.execute(self, sql, *args, **kwargs)
            State.left -= 1
        raise sqlite3.OperationalError(message)

    class FlakyCursor(server._ObservedCursor):
        execute = server._observe(raise_error)

    class FlakyConnection(server._ObservedConnection):
        def cursor(self, factory=FlakyCursor):
            return super().cursor(factory)

    FlakyConnection.state = State
    return FlakyConnection


def _observed_connection_at(server, path: Path):
    conn = sqlite3.connect(
        f"{path.as_uri()}?mode=ro", uri=True, factory=server._ObservedConnection, check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    return conn


def _dispatch(server, name: str, arguments: dict):
    return asyncio.run(server._dispatch_tool_call(name, dict(arguments)))


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        # ``_dict_lookup_contains`` swallows OperationalError and returns [].
        ("search_style_guide", {"query": "участь"}),
        # ``_dict_lookup`` (exact and prefix path) swallows it the same way.
        ("search_grinchenko_1907", {"query": "Вода"}),
    ],
)
def test_retry_that_swallows_a_disk_error_is_a_typed_error_not_an_empty_result(
    server, sdb, db, tmp_path, monkeypatch, tool, arguments
):
    _add_dictionary_tables(db)
    healthy, is_error, _ = _dispatch(server, tool, arguments)  # opens and caches the process-wide connection
    assert is_error is False and "No results" not in healthy[0].text
    _truncate_in_place(db)  # first attempt: malformed, propagates out of the helper
    # The reopened connection (made through the installed factory) swallows a disk error on every query.
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error"))

    content, is_error, typed = _dispatch(server, tool, arguments)

    assert is_error is True
    payload = json.loads(content[0].text)
    assert payload == typed
    assert payload["status"] == "error" and payload["error_code"] == "database_unavailable"
    assert payload["database"] == "sources.db" and payload["error_class"] == "OperationalError"
    assert "No results" not in content[0].text
    heal = _log_entries(tmp_path)[-1]["self_heal"]
    assert heal["recovered"] is False and heal["error_class"] == "DatabaseError"


def test_swallowed_damage_on_a_first_attempt_over_a_cached_connection_is_healed(server, sdb, db, tmp_path, monkeypatch):
    _add_dictionary_tables(db)
    _dispatch(server, "search_style_guide", {"query": "участь"})
    # The cached connection fails once and the helper swallows it.
    failing = _cache_a_damaged_connection(server, sdb, db, monkeypatch, failures=1)
    monkeypatch.setattr(sdb, "_connection_factory", server._ObservedConnection)

    content, is_error, _ = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is False and "Приймати участь" in content[0].text
    assert sdb._conn is not failing
    assert _log_entries(tmp_path)[-1]["self_heal"] == {
        "database": "sources.db",
        "error_class": "OperationalError",
        "reopened": True,
        "recovered": True,
    }


def test_thread_reader_damage_is_healed_instead_of_being_cached_as_a_dictionary_miss(
    server, sdb, db, tmp_path, monkeypatch,
):
    _add_dictionary_tables(db)
    generation = tmp_path / "sources-generations" / "test.db"
    generation.parent.mkdir()
    db.replace(generation)
    generation.chmod(0o444)
    monkeypatch.setattr(sdb, "SOURCES_DB_PATH", generation)
    monkeypatch.setattr(sdb, "_thread_connection_factory", server._ObservedThreadConnection)
    queried = []
    original = server._ObservedThreadCursor.execute

    def fail_once(cursor, sql, *args):
        if "SELECT * FROM style_guide" in sql:
            queried.append(cursor.connection)
            if len(queried) == 1:
                raise sqlite3.OperationalError("disk I/O error")
        return original(cursor, sql, *args)

    monkeypatch.setattr(server._ObservedThreadCursor, "execute", server._observe(fail_once))
    content, is_error, _ = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is False and "Приймати участь" in content[0].text
    assert len(queried) == 2 and queried[0] is not queried[1]
    heal = _log_entries(tmp_path)[-1]["self_heal"]
    assert heal["recovered"] is True and heal["reopened"] is True


@pytest.mark.parametrize(("tool", "args", "read_query", "healthy_text"), [
    ("search_style_guide", {"query": "участь"}, "SELECT * FROM style_guide", "Приймати участь"),
    ("query_ulif_records", {"words": ["вода"]}, "FROM sqlite_master", "missing_table"),
])
def test_missing_published_generation_during_reopen_is_a_typed_error_not_a_dictionary_miss(
    server, sdb, db, tmp_path, monkeypatch, tool, args, read_query, healthy_text,
):
    _add_dictionary_tables(db)
    generation = tmp_path / "sources-generations" / "test.db"
    generation.parent.mkdir()
    db.replace(generation)
    generation.chmod(0o444)
    monkeypatch.setattr(sdb, "SOURCES_DB_PATH", generation)
    monkeypatch.setattr(sdb, "_thread_connection_factory", server._ObservedThreadConnection)
    withdrawn = generation.with_suffix(".withdrawn")
    original = server._ObservedThreadCursor.execute

    def withdraw_generation(cursor, sql, *args):
        if read_query in sql and not withdrawn.exists():
            generation.replace(withdrawn)
            raise sqlite3.OperationalError("disk I/O error")
        return original(cursor, sql, *args)

    monkeypatch.setattr(server._ObservedThreadCursor, "execute", server._observe(withdraw_generation))
    content, is_error, typed = _dispatch(server, tool, args)

    assert is_error is True and json.loads(content[0].text) == typed
    assert typed["error_code"] == "database_unavailable" and typed["database"] == "sources.db"
    assert typed["reopened"] is False
    assert _heal_record(tmp_path)["recovered"] is False

    monkeypatch.setattr(server._ObservedThreadCursor, "execute", original)
    withdrawn.replace(generation)
    content, is_error, _ = _dispatch(server, tool, args)
    assert is_error is False and healthy_text in content[0].text


def test_swallowed_absent_table_is_not_a_database_failure(server, sdb, db, tmp_path):
    _dispatch(server, "collection_stats", {})  # no style_guide table in this database

    content, is_error, typed = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is False and typed["status"] == "empty"
    assert "No results" in content[0].text
    assert "self_heal" not in _log_entries(tmp_path)[-1]


def test_swallowed_absent_table_on_a_first_attempt_does_not_start_a_heal(server, sdb, db, tmp_path, monkeypatch):
    _dispatch(server, "collection_stats", {})  # no style_guide table in this database
    reopened: list[object] = []
    monkeypatch.setattr(server, "_discard_cached_connections", lambda *args: reopened.append(args))

    content, is_error, typed = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is False and typed["status"] == "empty"
    assert "No results" in content[0].text
    assert reopened == []
    assert "self_heal" not in _log_entries(tmp_path)[-1]


def test_retry_over_a_rebuilt_database_missing_a_table_is_a_typed_error_not_an_empty_result(
    server, sdb, db, tmp_path, monkeypatch
):
    _add_dictionary_tables(db)
    healthy, is_error, _ = _dispatch(server, "search_style_guide", {"query": "участь"})
    assert is_error is False and "Приймати участь" in healthy[0].text
    _truncate_in_place(db)  # first attempt: malformed
    rebuilt = db.with_name("rebuilt.db")  # a valid database from a schema change: no style_guide table
    conn = sqlite3.connect(rebuilt)
    conn.execute("CREATE TABLE textbooks (id INTEGER PRIMARY KEY, body TEXT)")
    conn.commit()
    conn.close()
    monkeypatch.setattr(sdb, "_read_db_path", lambda: rebuilt)  # the reopen now finds the rebuilt file

    content, is_error, typed = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is True
    payload = json.loads(content[0].text)
    assert payload == typed
    assert payload["status"] == "error" and payload["error_code"] == "database_unavailable"
    assert payload["database"] == "sources.db" and payload["error_class"] == "OperationalError"
    assert "No results" not in content[0].text
    heal = _log_entries(tmp_path)[-1]["self_heal"]
    assert heal["recovered"] is False and heal["error_class"] == "DatabaseError"


def test_failed_reopen_replaces_the_held_connection_with_one_that_fails_every_query(server, sdb, db, monkeypatch):
    _stats(server)
    held = sdb._conn

    def cannot_reopen():
        raise FileNotFoundError("sources database is being rebuilt")

    monkeypatch.setattr(sdb, "_read_db_path", cannot_reopen)

    assert server._discard_cached_connections("sources.db") is False
    assert sdb._conn is not held and isinstance(sdb._conn, server._UnavailableConnection)
    for call in (
        lambda: sdb._conn.execute("SELECT 1"),
        lambda: sdb._conn.cursor(),
        lambda: sdb._conn.executemany("SELECT ?", [(1,)]),
        lambda: sdb._conn.executescript("SELECT 1"),
    ):
        with pytest.raises(sqlite3.OperationalError, match="unable to open database file"):
            call()


@pytest.mark.parametrize("transition", ["heal", "publish"])
def test_legacy_reader_keeps_a_usable_connection_when_the_cache_changes(server, sdb, db, transition):
    _stats(server)
    held = sdb._conn
    source, first_line = inspect.getsourcelines(sdb._cached_reader)  # the cache behind _get_conn
    return_line = first_line + next(i for i, text in enumerate(source) if text in {"    return _conn\n", "    return conn\n"})
    code = sdb._cached_reader.__code__
    paused, resume = threading.Event(), threading.Event()
    outcome: dict[str, object] = {}

    def trace_calls(frame, event, arg):
        if frame.f_code is not code:
            return None

        def trace_lines(frame, event, arg):
            if event == "line" and frame.f_lineno == return_line:
                paused.set()
                assert resume.wait(timeout=30)
            return trace_lines

        return trace_lines

    def reader():
        sys.settrace(trace_calls)
        try:
            outcome["conn"] = sdb._get_conn()
        finally:
            sys.settrace(None)

    thread = threading.Thread(target=reader)
    thread.start()
    try:
        assert paused.wait(timeout=30)
        if transition == "heal":
            assert server._discard_cached_connections("sources.db") is True
        else:
            generation = db.parent / "sources-generations" / "published.db"
            generation.parent.mkdir()
            shutil.copyfile(db, generation)
            generation.chmod(0o444)
            selector = db.with_suffix(".next")
            selector.symlink_to(generation)
            selector.replace(db)
            assert sdb._cached_reader().execute("SELECT COUNT(*) FROM textbooks").fetchone()[0] == ROW_COUNT
            assert sdb._conn is None
    finally:
        resume.set()
        thread.join(timeout=30)

    returned = outcome["conn"]
    assert returned is not None
    assert returned.execute("SELECT COUNT(*) FROM textbooks").fetchone()[0] == ROW_COUNT  # open and usable
    assert returned is held or (transition == "heal" and returned is sdb._conn)


def test_simultaneous_heals_of_one_stale_connection_reopen_once(server, sdb, db, tmp_path, monkeypatch):
    _stats(server)
    original = _truncate_in_place(db)
    opens: list[int] = []
    real_open = sdb._open_conn

    def counting_open(*args, **kwargs):
        opens.append(1)
        return real_open(*args, **kwargs)

    monkeypatch.setattr(sdb, "_open_conn", counting_open)

    async def scenario():
        failed = 0
        both_failed = asyncio.Event()
        attempts = {"a": 0, "b": 0}

        def handler_for(name):
            async def handler():
                attempts[name] += 1
                if attempts[name] > 1:
                    return await server.handle_collection_stats({})
                try:
                    return await server.handle_collection_stats({})
                except sqlite3.DatabaseError:
                    nonlocal failed
                    failed += 1
                    if failed == 2:  # both callers hold the stale connection's failure before either heals
                        _restore_in_place(db, original)
                        both_failed.set()
                    await both_failed.wait()
                    raise

            return handler

        heals = {"a": {}, "b": {}}
        results = await asyncio.gather(
            server._call_with_database_self_heal(handler_for("a"), heals["a"]),
            server._call_with_database_self_heal(handler_for("b"), heals["b"]),
        )
        return results, heals, attempts

    results, heals, attempts = asyncio.run(scenario())

    assert attempts == {"a": 2, "b": 2}
    assert [json.loads(r[0].text) for r in results] == [{"textbooks": ROW_COUNT}] * 2
    assert len(opens) == 1
    assert all(h["reopened"] is True and h["recovered"] is True for h in heals.values())


# --- #11115 round 4: every connection is observed from its first open --------


def _heal_record(tmp_path: Path) -> dict:
    return _log_entries(tmp_path)[-1]["self_heal"]


def test_server_installs_the_observed_connection_for_both_import_names():
    own_copy = _load_sources_server()  # a fresh load installs its own class, whatever an earlier load left
    for name in ("wiki.sources_db", "scripts.wiki.sources_db"):
        assert importlib.import_module(name)._connection_factory is own_copy._ObservedConnection


def test_initial_connection_that_swallows_a_disk_error_is_healed_on_the_first_call(
    server, sdb, db, tmp_path, monkeypatch
):
    _add_dictionary_tables(db)
    assert sdb._conn is None  # first call after server start: nothing cached, no earlier heal
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error", failures=1))

    content, is_error, typed = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is False and "Приймати участь" in content[0].text and typed["status"] != "empty"
    assert _heal_record(tmp_path) == {
        "database": "sources.db",
        "error_class": "OperationalError",
        "reopened": True,
        "recovered": True,
    }


def test_initial_connection_that_keeps_swallowing_a_disk_error_is_a_typed_error(server, sdb, db, tmp_path, monkeypatch):
    _add_dictionary_tables(db)
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error"))

    content, is_error, typed = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is True
    assert json.loads(content[0].text) == typed
    assert typed["error_code"] == "database_unavailable" and typed["database"] == "sources.db"
    assert "No results" not in content[0].text
    assert _heal_record(tmp_path)["recovered"] is False


def _cache_a_damaged_connection(server, sdb, db, monkeypatch, failures: int | None):
    """Cache a connection whose data queries fail with a disk error the helper swallows."""
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error", failures=failures))
    damaged = sdb._open_conn(db, read_only=True)
    sdb._conn = damaged
    return damaged


def test_reopen_failure_never_reuses_the_damaged_connection_and_the_next_call_heals(
    server, sdb, db, tmp_path, monkeypatch
):
    _add_dictionary_tables(db)
    _dispatch(server, "search_style_guide", {"query": "участь"})
    damaged = _cache_a_damaged_connection(server, sdb, db, monkeypatch, failures=1)
    monkeypatch.setattr(sdb, "_connection_factory", server._ObservedConnection)
    real_path = sdb._read_db_path

    def path_missing():
        raise FileNotFoundError(f"Sources database not found at {tmp_path}")

    monkeypatch.setattr(sdb, "_read_db_path", path_missing)

    content, is_error, typed = _dispatch(server, "search_style_guide", {"query": "участь"})

    # Its one failure is spent, so reusing the damaged connection would have succeeded: it is not reused.
    assert is_error is True and "Приймати участь" not in content[0].text
    assert json.loads(content[0].text) == typed
    assert typed["error_code"] == "database_unavailable" and typed["database"] == "sources.db"
    assert typed["error_class"] == "OperationalError" and typed["reopened"] is False
    assert str(tmp_path) not in content[0].text
    assert sdb._conn is not damaged
    assert _heal_record(tmp_path)["recovered"] is False and _heal_record(tmp_path)["reopened"] is False

    monkeypatch.setattr(sdb, "_read_db_path", real_path)  # the file can be opened again
    content, is_error, _ = _dispatch(server, "search_style_guide", {"query": "участь"})

    assert is_error is False and "Приймати участь" in content[0].text
    assert not isinstance(sdb._conn, server._UnavailableConnection)
    assert _heal_record(tmp_path) == {
        "database": "sources.db",
        "error_class": "OperationalError",
        "reopened": True,
        "recovered": True,
    }


def test_reopen_failure_with_a_persistent_error_is_a_typed_error_in_privacy_mode_too(
    server, sdb, db, tmp_path, monkeypatch
):
    _add_dictionary_tables(db)
    healthy, is_error, _ = _dispatch(server, "search_style_guide", {"query": "участь"})
    assert is_error is False and "Приймати участь" in healthy[0].text
    damaged = _cache_a_damaged_connection(server, sdb, db, monkeypatch, failures=None)

    def path_missing():
        raise FileNotFoundError(f"Sources database not found at {tmp_path}")

    monkeypatch.setattr(sdb, "_read_db_path", path_missing)

    _content, is_error, typed = _dispatch(server, "search_style_guide", {"query": "участь", "_privacy_mode": True})

    assert is_error is True and typed["error_code"] == "database_unavailable"
    assert typed["reopened"] is False and sdb._conn is not damaged
    entry = _log_entries(tmp_path)[-1]
    assert entry["self_heal"]["recovered"] is False and entry["self_heal"]["reopened"] is False
    assert entry["privacy_mode"] is True and str(tmp_path) not in json.dumps(entry)


def test_connection_opened_for_another_database_path_is_observed_too(server, sdb, db, tmp_path):
    other = tmp_path / "other.db"
    seed = sqlite3.connect(other)
    seed.execute("CREATE TABLE t (id INTEGER)")
    seed.commit()
    seed.close()
    other_conn = sdb._get_conn_for(other)
    try:
        assert type(other_conn) is server._ObservedConnection
    finally:
        other_conn.close()


def test_swallowed_damage_that_ends_in_another_exception_is_the_reported_failure(server, sdb, db):
    async def swallow_damage_then_break():
        conn = _observed_connection_at(server, db)
        with contextlib.suppress(sqlite3.OperationalError):
            conn.execute("SELECT * FROM textbooks WHERE no_such_column_here = 1").fetchall()
        raise AttributeError("derived from the swallowed error")

    with pytest.raises(sqlite3.OperationalError, match="no such column"):
        asyncio.run(server._run_attempt(swallow_damage_then_break, server._FIRST_ATTEMPT_MARKERS))


def test_exception_that_is_not_preceded_by_swallowed_damage_is_left_alone(server):
    async def breaks():
        raise AttributeError("unrelated")

    with pytest.raises(AttributeError, match="unrelated"):
        asyncio.run(server._run_attempt(breaks, server._FIRST_ATTEMPT_MARKERS))


def test_other_consumers_of_sources_db_get_an_unobserved_reader_when_the_factory_is_unset(server, sdb, db, monkeypatch):
    monkeypatch.setattr(sdb, "_connection_factory", None)

    readonly = sdb._open_conn(db, read_only=True)
    writable = sdb._open_conn(db.parent / "plain.db")
    try:
        assert isinstance(readonly, sqlite3.Connection) and type(writable) is sqlite3.Connection
        assert not isinstance(readonly, server._ObservedConnection)
        assert readonly.row_factory is sqlite3.Row
        assert readonly.execute("PRAGMA busy_timeout").fetchone()[0] == sdb._SQLITE_BUSY_TIMEOUT_MS
    finally:
        readonly.close()
        writable.close()
    with pytest.raises(PermissionError, match=r"sources\.db"):
        sdb._open_conn(db)


def test_sources_db_default_factory_is_unset_without_the_server():
    root = Path(__file__).resolve().parents[1]
    program = f"import sys; sys.path.insert(0, {str(root)!r}); import scripts.wiki.sources_db as m; print(m._connection_factory)"
    result = subprocess.run(
        [sys.executable, "-I", "-c", program], capture_output=True, text=True, check=True, timeout=300
    )
    assert result.stdout.strip() == "None"


@pytest.fixture()
def fake_wiki_cache(monkeypatch):
    wiki_cache = importlib.import_module("rag.wiki_cache")

    class FakeCache:
        instances: ClassVar[list[FakeCache]] = []
        fail = False

        def __init__(self) -> None:
            self.closed = False
            FakeCache.instances.append(self)

        def get(self, *_args):
            if FakeCache.fail:
                raise RuntimeError("cache read failed")
            return "cached text"

        def is_negative(self, _value) -> bool:
            return False

        def close(self) -> None:
            self.closed = True

    monkeypatch.setattr(wiki_cache, "WikiCache", FakeCache)
    return FakeCache


def test_wikipedia_cache_is_closed_after_a_call(server, fake_wiki_cache):
    result = asyncio.run(server._query_wikipedia({"query": "Київ", "mode": "search"}))

    assert result[0].text == "cached text"
    assert [cache.closed for cache in fake_wiki_cache.instances] == [True]


def test_wikipedia_cache_is_closed_when_the_call_raises(server, fake_wiki_cache):
    fake_wiki_cache.fail = True
    with pytest.raises(RuntimeError, match="cache read failed"):
        asyncio.run(server._query_wikipedia({"query": "Київ", "mode": "search"}))

    assert [cache.closed for cache in fake_wiki_cache.instances] == [True]


# --- #11115 round 5: worker context and Wikipedia corruption -----------------


def _threaded_corpus_lookup(sdb, monkeypatch):
    """Keep the real search_sources thread pool and the error-swallowing reader."""
    monkeypatch.setattr(sdb, "_CORPORA", ("damaged", "healthy"))
    monkeypatch.setattr(sdb, "_prepare_query", lambda query, track: ([], {query}, query))
    monkeypatch.setattr(sdb, "_expand_neighbor_context", lambda hit: hit)
    monkeypatch.setattr(sdb, "_apply_context_cap", lambda track, hits: hits)

    def corpus_lookup(corpus, **kwargs):
        if corpus == "damaged":
            sdb.search_style_guide(kwargs["dense_query"])
            return []
        return [{"unit_key": "healthy:1", "title": "healthy corpus", "final_score": 1.0}]

    monkeypatch.setattr(sdb, "_dispatch_corpus_search", corpus_lookup)
    return corpus_lookup


@pytest.mark.parametrize("failures", [1, None])
def test_corpus_worker_swallowed_damage_heals_or_fails_without_partial_success(
    server, sdb, db, tmp_path, monkeypatch, failures
):
    _add_dictionary_tables(db)
    _threaded_corpus_lookup(sdb, monkeypatch)
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error", failures))
    # Open before fan-out, as the live server does once its connection is cached.
    sdb._get_conn()

    content, is_error, typed = _dispatch(server, "search_sources", {"query": "участь"})

    assert _heal_record(tmp_path)["recovered"] is (failures == 1)
    if failures is None:
        assert is_error is True and typed["error_code"] == "database_unavailable"
        assert "healthy corpus" not in content[0].text
    else:
        assert is_error is False and "healthy corpus" in content[0].text


def test_corpus_worker_damage_on_retry_does_not_log_recovered(server, sdb, db, tmp_path, monkeypatch):
    _add_dictionary_tables(db)
    _threaded_corpus_lookup(sdb, monkeypatch)
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error"))
    sdb._get_conn()
    real_handler = server.handle_search_sources
    calls = []

    async def fail_first(arguments):
        calls.append(1)
        if len(calls) == 1:
            sdb._get_conn().execute("SELECT * FROM textbooks")
        return await real_handler(arguments)

    monkeypatch.setattr(server, "handle_search_sources", fail_first)
    content, is_error, typed = _dispatch(server, "search_sources", {"query": "участь"})

    assert is_error is True and typed["error_code"] == "database_unavailable"
    assert "healthy corpus" not in content[0].text
    assert calls == [1, 1]
    assert _heal_record(tmp_path)["recovered"] is False


def test_concurrent_requests_keep_worker_damage_in_their_own_attempt(server, sdb, db, monkeypatch):
    _add_dictionary_tables(db)
    lookup = _threaded_corpus_lookup(sdb, monkeypatch)
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error"))
    sdb._get_conn()
    overlap = threading.Barrier(2)

    def concurrent_lookup(corpus, **kwargs):
        if corpus == "damaged":
            overlap.wait(timeout=30)
            if kwargs["dense_query"] == "healthy":
                return []
        return lookup(corpus, **kwargs)

    monkeypatch.setattr(sdb, "_dispatch_corpus_search", concurrent_lookup)

    async def scenario():
        async def request(query):
            async def handler():
                return await asyncio.to_thread(sdb.search_sources, query, track="")

            return await server._run_attempt(handler, server._FIRST_ATTEMPT_MARKERS)

        return await asyncio.gather(request("damaged"), request("healthy"), return_exceptions=True)

    damaged, healthy = asyncio.run(scenario())
    assert isinstance(damaged, sqlite3.OperationalError)
    assert str(damaged) == "disk I/O error"
    assert [hit["unit_key"] for hit in healthy] == ["healthy:1"]
    assert server._ATTEMPT_DAMAGE.get() is None


@pytest.fixture()
def wikipedia_store(db, tmp_path, monkeypatch):
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE wikipedia (id INTEGER PRIMARY KEY, title TEXT, url TEXT, text TEXT)")
    conn.execute("INSERT INTO wikipedia VALUES (1, 'fixture', 'https://example.org/article', 'article body')")
    conn.commit()
    conn.close()
    wiki_cache = importlib.import_module("rag.wiki_cache")
    cache_type = wiki_cache.WikiCache
    cache_path = tmp_path / "wiki-cache.db"
    monkeypatch.setattr(wiki_cache, "WikiCache", lambda: cache_type(cache_path))
    source_query = importlib.import_module("rag.source_query")
    live_calls = []

    def live_miss(*args, **kwargs):
        live_calls.append(1)
        return None

    monkeypatch.setattr(source_query, "wikipedia_extract", live_miss)
    return cache_type, cache_path, live_calls


def test_wikipedia_corruption_is_not_cached_as_missing_and_repair_finds_article(
    server, sdb, db, tmp_path, wikipedia_store
):
    cache_type, cache_path, live_calls = wikipedia_store
    original = db.read_bytes()
    db.write_bytes(b"not a database" * 1000)

    content, is_error, typed = _dispatch(server, "query_wikipedia", {"query": "fixture", "mode": "extract"})

    assert is_error is True and typed["error_code"] == "database_unavailable"
    assert "not found" not in content[0].text
    assert _heal_record(tmp_path)["recovered"] is False
    cache = cache_type(cache_path)
    try:
        assert cache.get("extract", "fixture") is None
    finally:
        cache.close()
    _restore_in_place(db, original)

    content, is_error, _ = _dispatch(server, "query_wikipedia", {"query": "fixture", "mode": "extract"})

    assert is_error is False and "article body" in content[0].text
    assert live_calls == []


def test_wikipedia_lookup_uses_factory_and_retries_a_transient_error(
    server, sdb, db, tmp_path, monkeypatch, wikipedia_store
):
    monkeypatch.setattr(sdb, "_connection_factory", _flaky_factory(server, "disk I/O error", failures=1))

    content, is_error, _ = _dispatch(server, "query_wikipedia", {"query": "fixture", "mode": "extract"})

    assert is_error is False and "article body" in content[0].text
    assert _heal_record(tmp_path)["recovered"] is True
    assert wikipedia_store[2] == []


@pytest.mark.parametrize("observed", [False, True])
def test_wal_side_files_are_preexisting_readonly_open_behavior(server, sdb, tmp_path, monkeypatch, observed):
    path = tmp_path / "wal-reader.db"
    with contextlib.closing(sqlite3.connect(path)) as seed:
        assert seed.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        seed.execute("CREATE TABLE article (body TEXT)")
        seed.execute("INSERT INTO article VALUES ('committed')")
        seed.commit()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["wal-reader.db"]
    monkeypatch.setattr(sdb, "_connection_factory", server._ObservedConnection if observed else None)

    # A plain mode=ro open already creates SQLite's WAL coordination files.
    # Healing uses the same URI and must retain visibility of concurrent WAL commits.
    with contextlib.closing(sdb._open_conn(path, read_only=True)) as reader:
        assert reader.execute("SELECT body FROM article").fetchone()[0] == "committed"
        assert sorted(p.name for p in tmp_path.iterdir()) == [
            "wal-reader.db", "wal-reader.db-shm", "wal-reader.db-wal"
        ]
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            reader.execute("INSERT INTO article VALUES ('forbidden')")


@pytest.mark.parametrize("observed", [False, True])
@pytest.mark.parametrize("operation", ["execute", "fetchone", "fetchmany", "fetchall", "close"])
def test_shared_reader_serializes_native_cursor_calls(server, sdb, db, monkeypatch, observed, operation):
    """#11330: a second cursor must not enter SQLite while another call is in flight.

    Pause immediately before the first native call. The contender either waits
    for the connection lock or enters SQLite unsafely. Both paths release the
    first caller through an event, so failure needs neither sleeps nor a race.
    """
    from concurrent.futures import ThreadPoolExecutor

    monkeypatch.setattr(sdb, "_connection_factory", server._ObservedConnection if observed else None)
    conn = sdb._get_conn()
    first_inside, contender_reached = threading.Event(), threading.Event()
    overlaps = []
    native_name = operation
    cursors = [conn.execute("SELECT id FROM textbooks ORDER BY id LIMIT 2") for _ in range(2)]

    class SignallingLock:
        def __init__(self):
            self.lock = threading.RLock()

        def __enter__(self):
            if first_inside.is_set():
                contender_reached.set()
            self.lock.acquire()
            return self

        def __exit__(self, *args):
            self.lock.release()

        def acquire(self, blocking=True):
            return self.lock.acquire(blocking=blocking)

        def release(self):
            self.lock.release()

    # This probe delegates mutual exclusion to a real RLock. Without production
    # locking it is simply unused, and the native-call probe observes overlap.
    if hasattr(conn, "__dict__"):
        conn._operation_lock = SignallingLock()

    def call(index):
        def profile(frame, event, arg):
            if getattr(arg, "__name__", "") != native_name:
                return
            if getattr(arg, "__self__", frame.f_locals.get("self")) is not cursors[index]:
                return
            if index == 0 and event in {"c_return", "c_exception"}:
                first_inside.clear()
                return
            if event != "c_call":
                return
            if index == 0:
                first_inside.set()
                assert contender_reached.wait(timeout=30)
            else:
                if first_inside.is_set():
                    overlaps.append("second native call entered before first returned")
                contender_reached.set()

        sys.setprofile(profile)
        try:
            cursor = cursors[index]
            if operation == "execute":
                return cursor.execute("SELECT id FROM textbooks ORDER BY id LIMIT 2").fetchall()
            return getattr(cursor, operation)()
        finally:
            sys.setprofile(None)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(call, 0)
        assert first_inside.wait(timeout=30)
        second = pool.submit(call, 1)
        first_result = first.result(timeout=30)
        second_result = second.result(timeout=30)
    assert overlaps == []
    if operation in {"execute", "fetchall"}:
        assert [row[0] for row in first_result] == [1, 2]
        assert [row[0] for row in second_result] == [1, 2]
    elif operation == "fetchone":
        assert first_result[0] == second_result[0] == 1
    elif operation == "fetchmany":
        assert [row[0] for row in first_result] == [row[0] for row in second_result] == [1]
    else:
        assert first_result is second_result is None


def test_corpus_workers_keep_held_readers_usable_across_one_shared_heal(server, sdb, db, monkeypatch):
    """#11330: healing while both real Wikipedia FTS workers hold the cache reopens once."""
    from concurrent.futures import ThreadPoolExecutor

    with contextlib.closing(sqlite3.connect(db)) as seed:
        seed.execute("CREATE TABLE wikipedia (id INTEGER PRIMARY KEY, title TEXT, url TEXT, text TEXT)")
        seed.execute("INSERT INTO wikipedia VALUES (1, 'fixture', 'https://example.org/article', 'article body')")
        seed.execute("CREATE VIRTUAL TABLE wikipedia_fts USING fts5(title, text, content='wikipedia')")
        seed.execute("INSERT INTO wikipedia_fts(wikipedia_fts) VALUES ('rebuild')")
        seed.commit()
    held = sdb._get_conn()
    seen = server._connection_generations()
    acquired = threading.Barrier(3)
    resume = threading.Event()
    real_get = sdb._get_conn
    real_open = sdb._open_conn
    opens = []
    held_by_workers = []

    def counting_open(*args, **kwargs):
        opens.append(1)
        return real_open(*args, **kwargs)

    def hold_reader():
        conn = real_get()
        held_by_workers.append(conn)
        acquired.wait(timeout=30)
        assert resume.wait(timeout=30)
        return conn

    monkeypatch.setattr(sdb, "_open_conn", counting_open)
    monkeypatch.setattr(sdb, "_get_conn", hold_reader)
    monkeypatch.setattr(sdb, "_candidate_tokenizer", lambda corpus: None)
    monkeypatch.setattr(sdb, "rerank_candidates", lambda query, candidates, **kwargs: candidates)

    def lookup():
        return sdb._dispatch_corpus_search(
            "wikipedia", bucket_a_phrases=[], bucket_b_keywords={"article"},
            dense_query="article", track="", candidate_k_per_corpus=2,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(lookup) for _ in range(2)]
        try:
            acquired.wait(timeout=30)
            assert server._discard_cached_connections("sources.db", seen) is True
            assert server._discard_cached_connections("sources.db", seen) is True
        finally:
            resume.set()
        results = [future.result(timeout=30) for future in futures]
    assert held_by_workers == [held, held]
    assert [[row["title"] for row in result] for result in results] == [["fixture"], ["fixture"]]
    assert [[row["text"] for row in result] for result in results] == [["article body"], ["article body"]]
    assert opens == [1]
    assert sdb._conn is not held
    held.close()


def test_one_tool_attempt_reads_one_sources_generation(server, sdb, db):
    """A publication that reopens the cache mid-call does not split one attempt across generations."""
    _stats(server)
    replacement = sdb._open_conn(db, read_only=True)
    seen: list[object] = []

    async def handler():
        seen.append(sdb._get_conn())
        sdb._conn = replacement  # what the cache does when the selector moves
        seen.append(sdb._get_conn())
        return "done"

    assert asyncio.run(server._run_attempt(handler, ())) == "done"
    assert seen[0] is seen[1] and seen[0] is not replacement
    assert sdb._get_conn() is replacement  # the next attempt reads the new connection


def test_both_sources_db_import_names_read_the_attempts_generation(server, sdb, db, tmp_path, monkeypatch):
    """The two module copies keep separate caches; one attempt still reads one file."""
    full = importlib.import_module("scripts.wiki.sources_db")
    assert full is not sdb
    moved = tmp_path / "moved.db"
    shutil.copyfile(db, moved)
    elsewhere = full._open_conn(moved, read_only=True)
    stat = moved.stat()
    monkeypatch.setattr(full, "SOURCES_DB_PATH", moved)
    monkeypatch.setattr(full, "_conn", elsewhere)
    monkeypatch.setattr(full, "_conn_state", (elsewhere, moved, (stat.st_ino, stat.st_mtime_ns, stat.st_size)))
    _stats(server)
    files: list[str] = []

    async def handler():
        for module in (sdb, full):
            files.append(module._get_conn().execute("PRAGMA database_list").fetchone()[2])
        return "done"

    try:
        assert asyncio.run(server._run_attempt(handler, ())) == "done"
        assert files[0] == files[1] == str(db.resolve())
        assert full._get_conn() is elsewhere  # outside an attempt each cache answers for itself
    finally:
        elsewhere.close()
