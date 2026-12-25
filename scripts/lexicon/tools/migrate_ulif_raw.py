#!/usr/bin/env python3
"""Compress an independent ULIF cache or migrate legacy bodies out of sources.db.

Use only in a fenced offline window after a verified backup; never run during a crawl.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
from compression import zstd
from contextlib import closing
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from lu_machinery.lib.readonly_sqlite import (
    open_readonly as _shared_open_readonly,
)
from lu_machinery.lib.readonly_sqlite import (
    refuse_writable_corpus_database,
)
from lu_machinery.storage.generations import store_kind
from lu_machinery.storage.topology import StoreRefusal, resolve_store, unavailable_store_path

from scripts.lexicon import ulif_raw_cache
from scripts.wiki import sources_db

GIB = 1024**3
BATCH_SIZE = 10_000
TRAINING_ROWS = 500
DICTIONARY_BYTES = 64 * 1024
RAW_TABLE = ulif_raw_cache.RAW_TABLE
ROOT = Path(__file__).resolve().parents[3]


def _table_counts(conn: sqlite3.Connection, *, exclude_raw: bool = False) -> dict[str, int]:
    names = [
        str(row[0])
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
    ]
    return {
        name: int(conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0])
        for name in names
        if not (exclude_raw and name == RAW_TABLE)
    }


def _raw_digest(conn: sqlite3.Connection, *, require_compressed: bool = False) -> str:
    digest = hashlib.sha256()
    dictionary = ulif_raw_cache.load_dictionary(conn)
    for row in conn.execute(
        f"SELECT response_sha256, body, content_type, stored_at FROM {RAW_TABLE} ORDER BY response_sha256"
    ):
        sha, stored, content_type, stored_at = row
        body = ulif_raw_cache.decode_body(
            sha, stored, conn, dictionary=dictionary, require_compressed=require_compressed
        )
        for value in (sha, body, content_type, stored_at):
            data = bytes(value) if isinstance(value, bytes) else value.encode("utf-8")
            digest.update(len(data).to_bytes(8, "big"))
            digest.update(data)
    return digest.hexdigest()


def _no_holders(db: Path) -> None:
    paths = [str(p) for p in (db, Path(f"{db}-wal"), Path(f"{db}-shm")) if p.exists()]
    try:
        result = subprocess.run(["lsof", "-t", "--", *paths], capture_output=True, text=True, check=False, timeout=30)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("lsof preflight timed out") from exc
    if result.returncode == 0 or result.stdout.strip():
        raise RuntimeError("SQLite database has open holders; stop services and writers")
    if result.returncode != 1:
        raise RuntimeError(f"lsof preflight failed (exit {result.returncode})")


def _verify_rows(
    source: sqlite3.Connection,
    target: sqlite3.Connection,
    *,
    copied: int | None = None,
    require_compressed: bool = False,
) -> int:
    count = int(source.execute(f"SELECT COUNT(*) FROM {RAW_TABLE}").fetchone()[0])
    target_count = target.execute(f"SELECT COUNT(*) FROM {RAW_TABLE}").fetchone()[0]
    if (copied is not None and copied != count) or target_count != count:
        raise RuntimeError("raw row counts differ between source and cache")
    # Both scans validate every decoded SHA. Compare the ordered, length-prefixed
    # rows too: two valid caches of equal size may differ in keys or metadata.
    if _raw_digest(source) != _raw_digest(target, require_compressed=require_compressed):
        raise RuntimeError("raw rows differ between source and cache")
    if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise RuntimeError("cache integrity_check failed")
    return count


def _offline_cache(path: Path) -> sqlite3.Connection:
    # An offline, self-contained file can be read without creating WAL sidecars.
    if not path.is_file() or path.is_symlink():
        raise RuntimeError(f"expected a regular cache file: {path}")
    _no_holders(path)
    for suffix in ("-wal", "-journal"):
        sidecar = Path(f"{path}{suffix}")
        if sidecar.exists() and sidecar.stat().st_size:
            raise RuntimeError(f"checkpoint the cache before compression: {sidecar}")
    return _shared_open_readonly(path, immutable=True)


def _train_dictionary(source: sqlite3.Connection, target: sqlite3.Connection) -> zstd.ZstdDict | None:
    # Digest order samples across crawls. Bound training to 500 * 64 KiB.
    # Small caches use standalone frames instead of carrying a dictionary.
    dictionary = ulif_raw_cache.load_dictionary(source)
    samples = [
        ulif_raw_cache.decode_body(sha, stored, source, dictionary=dictionary)[:DICTIONARY_BYTES]
        for sha, stored in source.execute(
            f"SELECT response_sha256, body FROM {RAW_TABLE} ORDER BY response_sha256 LIMIT ?", (TRAINING_ROWS,)
        )
    ]
    if len(samples) < TRAINING_ROWS or sum(map(len, samples)) < 10 * DICTIONARY_BYTES:
        return None
    trained = zstd.train_dict(samples, DICTIONARY_BYTES)
    content = trained.dict_content
    target.execute(ulif_raw_cache.DICT_SCHEMA)
    target.execute(
        f"INSERT INTO {ulif_raw_cache.DICT_TABLE} VALUES (1, ?, ?, ?)",
        (trained.dict_id, hashlib.sha256(content).hexdigest(), content),
    )
    return trained


def _copy_cache(source: sqlite3.Connection, new: Path) -> None:
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(f"{new}{suffix}").exists():
            raise RuntimeError("cache output has stale SQLite sidecars")
    new.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(new)) as target:
        target.execute(ulif_raw_cache.RAW_SCHEMA)
        existing = ulif_raw_cache.load_dictionary(source)
        trained = _train_dictionary(source, target)
        rows = source.execute(f"SELECT response_sha256, body, content_type, stored_at FROM {RAW_TABLE}")
        for index, (sha, stored, content_type, stored_at) in enumerate(rows, 1):
            body = ulif_raw_cache.decode_body(sha, stored, source, dictionary=existing)
            target.execute(
                f"INSERT INTO {RAW_TABLE} (response_sha256, body, content_type, stored_at) VALUES (?, ?, ?, ?)",
                (sha, ulif_raw_cache.encode_body(body, dictionary=trained), content_type, stored_at),
            )
            if index % BATCH_SIZE == 0:
                target.commit()
        target.commit()


def compress_cache(cache: Path, *, verify_only: bool = False) -> dict:
    """Create and/or verify a sibling copy. A failed copy is never reused."""
    new = cache.with_name(cache.name + ".new")
    if not verify_only:
        with closing(_offline_cache(cache)) as source:
            tables = set(_table_counts(source))
            if tables - {ulif_raw_cache.DICT_TABLE} != {RAW_TABLE}:
                raise RuntimeError("expected a standalone ULIF raw cache")
            _copy_cache(source, new)
    # Reopen both files so changes since the copy began cannot be hidden
    # by the immutable reader's page cache.
    with closing(_offline_cache(cache)) as source, closing(_offline_cache(new)) as verified:
        count = _verify_rows(source, verified, require_compressed=True)
        dictionary = ulif_raw_cache.load_dictionary(verified)
        source_bytes = source.execute(f"SELECT COALESCE(SUM(length(body)), 0) FROM {RAW_TABLE}").fetchone()[0]
        stored_bytes = verified.execute(f"SELECT COALESCE(SUM(length(body)), 0) FROM {RAW_TABLE}").fetchone()[0]
    return {
        "source": str(cache),
        "output": str(new),
        "verified_rows": count,
        "source_bytes": cache.stat().st_size,
        "output_bytes": new.stat().st_size,
        "source_body_bytes": source_bytes,
        "stored_body_bytes": stored_bytes,
        "dictionary_bytes": len(dictionary.dict_content) if dictionary else 0,
    }


def _checkpoint(conn: sqlite3.Connection, db: Path) -> None:
    busy, _log, _done = conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if busy or (Path(f"{db}-wal").exists() and Path(f"{db}-wal").stat().st_size):
        raise RuntimeError("sources.db checkpoint is busy or WAL is not empty")


def _preflight(db: Path) -> dict[str, int]:
    kind = store_kind(db).kind
    if kind != "other":
        # This migration renames a compacted copy over the file. Any path the
        # Sources classifier recognises (selector, generation, stage, the
        # pre-bootstrap live file, or a hard-link alias of a store file) must
        # never be renamed over: that would replace the selector link or
        # detach a published inode. Only an unrelated file ("other") may be.
        raise RuntimeError(f"{db} is a Sources store file (kind {kind}); this migration must not rename over it")
    if not db.is_file():
        raise RuntimeError(f"sources database missing: {db}")
    _no_holders(db)
    refuse_writable_corpus_database(db)
    conn = sqlite3.connect(db, timeout=0)
    try:
        if RAW_TABLE not in _table_counts(conn):
            raise RuntimeError("legacy ULIF raw table is missing")
        _checkpoint(conn, db)
        raw_bytes = int(conn.execute(f"SELECT COALESCE(SUM(LENGTH(body)), 0) FROM {RAW_TABLE}").fetchone()[0])
        raw_pages = int(
            conn.execute("SELECT COALESCE(SUM(pgsize), 0) FROM dbstat WHERE name = ?", (RAW_TABLE,)).fetchone()[0]
        )
        compact_estimate = max(0, db.stat().st_size - raw_pages)
        free = shutil.disk_usage(db.parent).free
        required = raw_bytes + compact_estimate + 2 * GIB
        if free < required:
            raise RuntimeError(f"insufficient free space: {free} < {required} bytes")
        if db.with_name(f"{db.name}.new").exists() or db.with_name(f"{db.name}.pre-8800").exists():
            raise RuntimeError("migration output or rollback copy already exists")
        return {
            "raw_bytes": raw_bytes,
            "estimated_compact_bytes": compact_estimate,
            "free_bytes": free,
            "required_bytes": required,
            "raw_rows": int(conn.execute(f"SELECT COUNT(*) FROM {RAW_TABLE}").fetchone()[0]),
        }
    finally:
        conn.close()


def migrate(db: Path, cache: Path) -> dict:
    report: dict = {"source": str(db), "cache": str(cache), "preflight": _preflight(db)}
    refuse_writable_corpus_database(db)
    conn = sqlite3.connect(db, timeout=0)
    raw = ulif_raw_cache.open_cache(cache)
    new = db.with_name(f"{db.name}.new")
    old = db.with_name(f"{db.name}.pre-8800")
    try:
        # WAL readers may continue, but no writer can add a row before DROP commits.
        conn.execute("BEGIN IMMEDIATE")
        before = _table_counts(conn, exclude_raw=True)
        cursor = conn.execute(
            f"SELECT response_sha256, body, content_type, stored_at FROM {RAW_TABLE} ORDER BY response_sha256"
        )
        copied = 0
        while batch := cursor.fetchmany(BATCH_SIZE):
            for sha, body, content_type, stored_at in batch:
                ulif_raw_cache.put(sha, bytes(body), content_type, stored_at, conn=raw)
            raw.commit()
            if raw.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]:
                raise RuntimeError("cache checkpoint busy")
            copied += len(batch)
        _verify_rows(conn, raw, copied=copied)
        report["copied_rows"] = copied
        raw.close()
        raw = None

        conn.execute(f"DROP TABLE {RAW_TABLE}")
        conn.commit()
        conn.execute("VACUUM INTO ?", (str(new),))
        compact = _shared_open_readonly(new)
        try:
            if compact.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("compact database integrity_check failed")
            after = _table_counts(compact)
            if after != before:
                raise RuntimeError("other table counts changed during migration")
        finally:
            compact.close()
        compact_writable = sqlite3.connect(new)
        try:
            mode = str(compact_writable.execute("PRAGMA journal_mode=WAL").fetchone()[0]).lower()
            if mode != "wal":
                raise RuntimeError(f"compact database journal_mode={mode!r}, expected 'wal'")
        finally:
            compact_writable.close()
        _checkpoint(conn, db)
    finally:
        if conn.in_transaction:
            conn.rollback()
        conn.close()
        if raw is not None:
            raw.close()
    _no_holders(db)
    for suffix in ("-wal", "-shm"):
        sidecar = Path(f"{db}{suffix}")
        if sidecar.exists():
            sidecar.unlink()
    db.rename(old)
    try:
        new.rename(db)
    except OSError:
        old.rename(db)
        raise
    live = _shared_open_readonly(db)
    try:
        mode = str(live.execute("PRAGMA journal_mode").fetchone()[0]).lower()
        if mode != "wal":
            raise RuntimeError(f"swapped sources.db journal_mode={mode!r}, expected 'wal'")
    finally:
        live.close()
    report["compact_bytes"] = db.stat().st_size
    report["tables_preserved"] = before
    report["post_drop_copy"] = str(old)
    report["recovery"] = "Restore the raw table from the cache and the restic backup."
    return report


def _lookup_sample(db: Path) -> list[str]:
    conn = _shared_open_readonly(db)
    try:
        rows = list(
            conn.execute(
                "SELECT DISTINCT e.normalized_query, e.status, s.kind "
                "FROM ulif_dictua_entries e LEFT JOIN ulif_dictua_sections s ON s.entry_id=e.id"
            )
        )
    finally:
        conn.close()
    strata: dict[str, set[str]] = {}
    for word, status, kind in rows:
        strata.setdefault(f"status:{status}", set()).add(word)
        if kind:
            strata.setdefault(f"kind:{kind}", set()).add(word)
    ordered = {
        key: sorted(words, key=lambda value: hashlib.sha256(value.encode()).digest())
        for key, words in sorted(strata.items())
    }
    selected: list[str] = []
    seen: set[str] = set()
    for rank in range(200):
        for words in ordered.values():
            if len(selected) == 200:
                break
            if rank < len(words) and words[rank] not in seen:
                seen.add(words[rank])
                selected.append(words[rank])
        if len(selected) == 200:
            break
    for word in sorted({row[0] for row in rows}, key=lambda value: hashlib.sha256(value.encode()).digest()):
        if len(selected) == 200:
            break
        if word not in seen:
            selected.append(word)
            seen.add(word)
    return selected


def _lookups(db: Path, words: list[str]) -> list[dict]:
    return [
        {
            "word": word,
            "entry": sources_db.get_ulif_dictua_entry(word, db_path=db),
            "sections": {
                kind: sources_db.search_ulif_dictua_sections(word, kind, db_path=db)
                for kind in sources_db.ULIF_DICTUA_SECTION_KINDS
            },
        }
        for word in words
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compress a standalone ULIF cache or move legacy ULIF bodies out of sources.db.\nUse only in a fenced offline window after a restore-tested backup.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python scripts/lexicon/tools/migrate_ulif_raw.py --check --db copy.db
  .venv/bin/python scripts/lexicon/tools/migrate_ulif_raw.py --compress-cache --cache raw.sqlite
  .venv/bin/python scripts/lexicon/tools/migrate_ulif_raw.py --execute --db copy.db
  .venv/bin/python scripts/lexicon/tools/migrate_ulif_raw.py --verify-cache --cache raw.sqlite
Outputs: JSON report on stdout. --compress-cache exclusively creates CACHE.new and verifies it.
         --verify-cache reads both files. Neither swaps files. Stop all users and checkpoint first.
         For legacy sources.db extraction only, --execute writes the cache and swaps sources.db.
         sources.db.pre-8800 is the post-DROP file, not a pre-migration image.
         Recover the raw table from the cache and the restic backup.
Exit codes: 0 success; 1 precondition, integrity, or lookup mismatch.
Related: issue #8800 Plan v3 and backup issue #8811.""",
    )
    parser.add_argument(
        "--db",
        type=Path,
        help="Sources SQLite path (default: the resolved sources store; --check and --execute need a path)",
    )
    parser.add_argument(
        "--cache", type=Path, default=None, help="Raw cache SQLite path (default: data/lexicon/cache/ulif_raw.sqlite)"
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "--compress-cache", action="store_true", help="Compress --cache to a new sibling and verify (default: off)"
    )
    action.add_argument(
        "--verify-cache", action="store_true", help="Recheck --cache against its .new sibling (default: off)"
    )
    action.add_argument(
        "--check", action="store_true", help="Check writer, checkpoint, and disk preconditions (default: off)"
    )
    action.add_argument("--execute", action="store_true", help="Copy, verify, compact, and swap (default: off)")
    action.add_argument(
        "--record-lookups",
        metavar="FILE",
        type=Path,
        help="Write up to 200 fixed stratified ULIF lookup outputs (JSON)",
    )
    action.add_argument(
        "--compare-lookups", metavar="FILE", type=Path, help="Compare ULIF lookup outputs with a recorded JSON file"
    )
    args = parser.parse_args(argv)
    if args.db is not None:
        db = args.db.resolve()
    else:
        resolved = resolve_store("sources", ROOT)
        db = unavailable_store_path("sources") if isinstance(resolved, StoreRefusal) else resolved.path
    cache = args.cache or ulif_raw_cache.cache_path(db)
    try:
        if args.db is None and (args.check or args.execute):
            # The default is the store in use, whatever file it names; it is never swapped.
            raise RuntimeError("--check and --execute need --db with a copy, never the store in use")
        if args.check:
            result = _preflight(db)
        elif args.execute:
            result = migrate(db, cache)
        elif args.compress_cache or args.verify_cache:
            result = compress_cache(cache, verify_only=args.verify_cache)
        elif args.record_lookups:
            words = _lookup_sample(db)
            payload = {"words": words, "lookups": _lookups(db, words)}
            args.record_lookups.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True), encoding="utf-8")
            result = {"recorded": len(words), "file": str(args.record_lookups)}
        else:
            expected = json.loads(args.compare_lookups.read_text(encoding="utf-8"))
            actual = _lookups(db, expected["words"])
            if actual != expected["lookups"]:
                raise RuntimeError("ULIF lookup outputs differ from recorded sample")
            result = {"compared": len(actual), "identical": True}
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, sqlite3.Error, RuntimeError, ValueError, zstd.ZstdError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
