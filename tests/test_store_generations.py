"""Sources store generations: publication under live readers, and the rebuild publisher.

Every interleaving is coordinated with events between real processes (never
sleeps): a reader pauses at a named point, the parent publishes, and the
paused process continues. All stores are synthetic and live under tmp_path.
Staged write sessions, publication failures and the write guard are machinery
behaviour, tested in lu-machinery's tests/storage_callers/.
"""

from __future__ import annotations

import multiprocessing
import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pytest
from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage import generations
from lu_machinery.storage import topology as storage_topology

from tests.test_sources_db import sample_data, sources_report_log_dir  # noqa: F401  (fixtures)

SPAWN = multiprocessing.get_context("spawn")
WAIT = 60  # an event that never fires fails the test instead of hanging it


@pytest.fixture(autouse=True)
def _no_disk_margin(monkeypatch):
    # The real margin (generation + 10 GiB + 4 GiB) is tested on its own below.
    monkeypatch.setenv("LU_EVIDENCE_FREE_DISK_FLOOR_BYTES", "0")
    monkeypatch.setenv("LU_EVIDENCE_WAL_CEILING_BYTES", "0")
    monkeypatch.delenv(generations.ENV_WRITER_FD, raising=False)
    monkeypatch.delenv(generations.ENV_WRITER_SELECTOR, raising=False)


def _legacy_store(selector: Path, value: str = "g0") -> Path:
    selector.parent.mkdir(parents=True, exist_ok=True)
    seed = selector.with_name("seed.db")
    with closing(sqlite3.connect(seed)) as conn:
        assert conn.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        conn.execute("CREATE TABLE t (v TEXT)")
        conn.execute("CREATE TABLE w (v TEXT)")
        conn.execute("INSERT INTO t VALUES (?)", (value,))
        conn.commit()
    seed.rename(selector)
    generations.hold_database(selector)
    return selector


@pytest.fixture
def selector(tmp_path) -> Path:
    path = _legacy_store(tmp_path / "data" / "sources.db")
    with generations.writer_lock(path) as held:
        generations.checkpoint_legacy_store(held)
        generations.publish_generation(path, held, mode="bootstrap")
    return path


def _value(path: Path) -> str:
    with closing(open_readonly(path)) as conn:
        return conn.execute("SELECT v FROM t").fetchone()[0]


def _stage(held: generations.HeldWriter, value: str) -> Path:
    """A candidate built from the generation the lock holder sees, with ``t`` changed."""
    stage = held.data_dir / f"stage-{value}.db"
    with closing(open_readonly(held.generation)) as source, closing(sqlite3.connect(stage)) as target:
        source.backup(target)
        target.execute("UPDATE t SET v = ?", (value,))
        target.commit()
    return stage


def publish(selector: Path, value: str, *, now: datetime | None = None) -> generations.Publication:
    with generations.writer_lock(selector) as held:
        return generations.publish_generation(_stage(held, value), held, now=now)


# --- child processes (module level so the spawn context can import them) ---------------


def reader_child(selector: str, point: str, ready, go, out) -> None:
    try:
        if point == "resolved":
            generation = Path(selector).resolve()
            ready.set()
            assert go.wait(WAIT)
            out.put(_value(generation))
        elif point == "opened":
            with closing(open_readonly(selector)) as conn:
                ready.set()
                assert go.wait(WAIT)
                out.put(conn.execute("SELECT v FROM t").fetchone()[0])
        else:
            with closing(open_readonly(selector, isolation_level=None)) as conn:
                conn.execute("BEGIN")
                first = conn.execute("SELECT v FROM t").fetchone()[0]
                ready.set()
                assert go.wait(WAIT)
                second = conn.execute("SELECT v FROM t").fetchone()[0]
                conn.execute("COMMIT")
                out.put(f"{first}|{second}")
    except BaseException as error:  # report, so the parent fails with the cause
        ready.set()
        out.put(f"error:{error!r}")


def _run(target, *args):
    ready, go, out = SPAWN.Event(), SPAWN.Event(), SPAWN.Queue()
    process = SPAWN.Process(target=target, args=(*args, ready, go, out))
    process.start()
    assert ready.wait(WAIT)
    return process, go, out


def _finish(process, go, out, count: int = 1) -> list[str]:
    go.set()
    results = [out.get(timeout=WAIT) for _ in range(count)]
    process.join(WAIT)
    assert process.exitcode == 0
    assert not any(str(r).startswith("error:") for r in results), results
    return results


# --- layout and selector ---------------------------------------------------------------


def test_bootstrap_makes_the_legacy_file_the_first_generation(tmp_path):
    selector = _legacy_store(tmp_path / "data" / "sources.db")
    inode = selector.stat().st_ino
    with generations.writer_lock(selector) as held:
        generations.checkpoint_legacy_store(held)
        publication = generations.publish_generation(selector, held, mode="bootstrap")
    assert selector.is_symlink()
    assert os.readlink(selector) == f"sources-generations/{publication.generation.name}"
    assert publication.generation.stat().st_ino == inode  # the same file, not a copy
    assert generations.is_held(publication.generation)
    assert not Path(f"{selector}-wal").exists() and not Path(f"{selector}-shm").exists()
    assert generations.read_receipt(publication.generation)["state"] == "published"
    assert _value(selector) == "g0"


def test_publication_refuses_a_regular_file_except_in_bootstrap(tmp_path):
    selector = _legacy_store(tmp_path / "data" / "sources.db")
    with generations.writer_lock(selector) as held:
        with pytest.raises(generations.GenerationError, match="selector_is_regular_file"):
            generations.publish_generation(_stage(held, "g1"), held)
    assert not selector.is_symlink()


def test_bootstrap_refuses_while_an_idle_reader_is_connected(tmp_path):
    selector = _legacy_store(tmp_path / "data" / "sources.db")
    with closing(open_readonly(selector)) as reader:
        assert reader.execute("SELECT v FROM t").fetchone() == ("g0",)  # connected, no transaction
        with generations.writer_lock(selector) as held:
            with pytest.raises(generations.GenerationError, match="store_in_use"):
                generations.checkpoint_legacy_store(held)
    assert not selector.is_symlink()


def test_bootstrap_refuses_while_a_reader_holds_a_transaction(tmp_path):
    selector = _legacy_store(tmp_path / "data" / "sources.db")
    with closing(open_readonly(selector, isolation_level=None)) as reader:
        reader.execute("BEGIN")
        reader.execute("SELECT v FROM t").fetchone()
        generations.lift_database(selector)
        with closing(sqlite3.connect(selector)) as writer:
            writer.execute("INSERT INTO w VALUES ('pending')")
            writer.commit()
            with generations.writer_lock(selector) as held, pytest.raises(generations.GenerationError):
                generations.checkpoint_legacy_store(held)
        reader.execute("COMMIT")
    assert not selector.is_symlink()


@pytest.mark.parametrize("text,reason", [
    ("/abs/sources-generations/sources.20260101T000000Z-0123456789ab.db", "selector_target_outside_generations"),
    ("../sources-generations/sources.20260101T000000Z-0123456789ab.db", "selector_target_outside_generations"),
    ("sources-generations/other.db", "selector_target_outside_generations"),
    ("sources-generations/sources.20260101T000000Z-0123456789ab.db", "selected_generation_missing"),
    # The link text must be exact, not merely normalize to a generation.
    ("./sources-generations/sources.20260101T000000Z-0123456789ab.db", "selector_target_outside_generations"),
    ("sources-generations//sources.20260101T000000Z-0123456789ab.db", "selector_target_outside_generations"),
    ("sources-generations/./sources.20260101T000000Z-0123456789ab.db", "selector_target_outside_generations"),
    ("sources-generations/sources.20260101T000000Z-0123456789ab.db/", "selector_target_outside_generations"),
])
def test_selector_is_confined_to_the_generation_directory(tmp_path, text, reason):
    data = tmp_path / "data"
    (data / "sources-generations").mkdir(parents=True)
    (data / "sources.db").symlink_to(text)
    state = generations.inspect_selector(data / "sources.db")
    assert (state.layout, state.reason) == ("invalid", reason)
    with pytest.raises(generations.GenerationError, match=reason):
        with generations.writer_lock(data / "sources.db"):
            pass


def test_generation_directory_must_be_real(tmp_path, selector):
    elsewhere = tmp_path / "elsewhere"
    (selector.parent / "sources-generations").rename(elsewhere)
    (selector.parent / "sources-generations").symlink_to(elsewhere)
    assert generations.inspect_selector(selector).reason == "generations_dir_not_real_directory"


# --- readers ---------------------------------------------------------------------------


@pytest.mark.parametrize("point", ["resolved", "opened", "transaction"])
def test_paused_readers_see_only_their_generation_across_publications(selector, point):
    expected_old = "g0"
    for step in range(1, 4):
        value = f"g{step}"
        process, go, out = _run(reader_child, str(selector), point)
        publish(selector, value)
        assert _value(selector) == value  # a new open sees only the new generation
        [result] = _finish(process, go, out)
        assert result == (f"{expected_old}|{expected_old}" if point == "transaction" else expected_old)
        expected_old = value


# --- writers ---------------------------------------------------------------------------


def test_publication_refuses_when_the_current_generation_changed_under_the_lock(selector):
    with generations.writer_lock(selector) as held:
        stage = _stage(held, "g1")
        info = held.generation.stat()
        os.utime(held.generation, ns=(info.st_atime_ns, info.st_mtime_ns + 1))
        with pytest.raises(generations.GenerationError, match="current_generation_changed"):
            generations.publish_generation(stage, held)
    assert _value(selector) == "g0"


def test_only_the_canonical_selector_carries_the_lock(selector, monkeypatch):
    old = selector.resolve()
    publish(selector, "g1")
    previous = selector.with_name("previous.db")
    previous.symlink_to(f"sources-generations/{old.name}")
    with pytest.raises(generations.GenerationError, match="selector_not_canonical"):
        with generations.writer_lock(previous):
            pass
    assert generations.is_held(old)
    with generations.writer_lock(selector) as held:
        # A child told to use another link in the same directory is not authorized. The child also
        # gets a valid bound stage, which a staged session passes down with the lock (lu-machinery
        # 0.1.90; earlier releases ignore it), so only the selector link differs.
        stage = selector.parent / ".sources-staging.0123456789abcdef.db"
        stage.write_bytes(b"")
        bound = stage.lstat()
        monkeypatch.setenv("LU_SOURCES_STAGING", str(stage))
        monkeypatch.setenv("LU_SOURCES_STAGING_ID", f"{bound.st_dev}:{bound.st_ino}")
        monkeypatch.setenv(generations.ENV_WRITER_FD, str(held.fd))
        monkeypatch.setenv(generations.ENV_WRITER_SELECTOR, str(previous))
        assert generations._current(selector.parent) is held  # this process still holds it
        from lu_machinery.lib import readonly_sqlite

        assert readonly_sqlite.inherited_store_writer(selector.parent) is None
        monkeypatch.setenv(generations.ENV_WRITER_SELECTOR, str(selector))
        assert readonly_sqlite.inherited_store_writer(selector.parent) is not None


# --- rebuild ---------------------------------------------------------------------------


def test_rebuild_publishes_a_generation_and_refuses_the_legacy_live_file(
    tmp_path, sample_data, monkeypatch, sources_report_log_dir  # noqa: F811
):
    import wiki.build_sources_db as bdb

    monkeypatch.setattr(bdb, "PROJECT_ROOT", sample_data["project_root"])
    inputs = (sample_data["ext_dir"], sample_data["tb_dir"], sample_data["gdrive"])
    data = tmp_path / "store"
    data.mkdir()
    legacy = data / "sources.db"
    bdb.build(legacy, *inputs)  # an ordinary path: the in-place build is unchanged
    # Still an ordinary path: mark the file that becomes the generation the rebuild replaces.
    with closing(sqlite3.connect(legacy)) as conn:
        conn.execute("CREATE TABLE marker (v TEXT)")
        conn.execute("INSERT INTO marker VALUES ('old generation')")
        conn.commit()
    monkeypatch.setattr(storage_topology, "live_store_path", lambda: legacy)
    with pytest.raises(generations.GenerationError, match="rebuild_requires_selector"):
        bdb.build(legacy, *inputs, force=True)
    # Held before checkpoint and publish. hold_database refuses the configured legacy file,
    # so this disposable fixture sets 0444 itself, including sidecars the build left behind.
    for candidate in (legacy, Path(f"{legacy}-wal"), Path(f"{legacy}-shm"), Path(f"{legacy}-journal")):
        if candidate.is_file() and not candidate.is_symlink():
            candidate.chmod(0o444)
    with generations.writer_lock(legacy) as held:
        generations.checkpoint_legacy_store(held)
        # A fixed earlier stamp keeps the bootstrap generation's name distinct from the rebuild's.
        generations.publish_generation(legacy, held, mode="bootstrap", now=datetime(2026, 1, 1, tzinfo=UTC))
    old = legacy.resolve()
    with closing(open_readonly(legacy, isolation_level=None)) as reader:
        reader.execute("BEGIN")
        assert reader.execute("SELECT v FROM marker").fetchone()[0] == "old generation"
        bdb.build(legacy, *inputs, force=True)
        assert legacy.resolve() != old and legacy.is_symlink()
        assert reader.execute("SELECT v FROM marker").fetchone()[0] == "old generation"
        reader.execute("COMMIT")
    with closing(open_readonly(legacy)) as fresh:
        assert not fresh.execute("SELECT name FROM sqlite_master WHERE name = 'marker'").fetchall()
    assert generations.is_held(legacy.resolve())
    assert generations.read_receipt(legacy.resolve())["previous"] == old.name
    with closing(open_readonly(legacy)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM sum11").fetchone()[0] == 1
