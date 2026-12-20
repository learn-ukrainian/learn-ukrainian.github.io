"""Content-addressed, local cache for raw ULIF DictUA responses."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from compression import zstd
from functools import lru_cache
from pathlib import Path

from lu_machinery.lib.readonly_sqlite import open_readonly as _shared_open_readonly
from lu_machinery.storage.topology import GENERATIONS_DIRNAME, is_generation_name

RAW_TABLE = "ulif_dictua_raw_responses"
DICT_TABLE = "ulif_dictua_raw_dictionary"
DICT_SCHEMA = """
CREATE TABLE ulif_dictua_raw_dictionary (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    dict_id INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    content BLOB NOT NULL
)
"""
RAW_SCHEMA = """
CREATE TABLE IF NOT EXISTS ulif_dictua_raw_responses (
    response_sha256 TEXT PRIMARY KEY,
    body BLOB NOT NULL,
    content_type TEXT NOT NULL DEFAULT 'text/html; charset=utf-8',
    stored_at TEXT NOT NULL DEFAULT ''
)
"""


def _primary_checkout() -> Path:
    root = Path(__file__).resolve().parents[2]
    git_marker = root / ".git"
    if git_marker.is_file():
        git_dir = Path(git_marker.read_text(encoding="utf-8").strip().removeprefix("gitdir: "))
        common = git_dir / "commondir"
        if common.exists():
            return (git_dir / common.read_text(encoding="utf-8").strip()).resolve().parent
    return root


def _store_dir(source_db: str | Path) -> Path:
    """The directory beside the store selector, from path and link metadata only.

    A generation, or a selector that resolves to one, maps to the directory that
    holds the generation directory; any other path keeps its own parent. Unlike
    ``store_data_dir`` this never consults the primary checkout's live store, so
    network acquisition against a fixture reads nothing of the real store.
    """
    resolved = Path(source_db).resolve()
    if resolved.parent.name == GENERATIONS_DIRNAME and is_generation_name(resolved.name):
        return resolved.parent.parent
    return resolved.parent


def cache_path(source_db: str | Path | None = None) -> Path:
    """Return the shared primary data cache, or a fixture DB's sibling cache.

    ``LU_ULIF_RAW_CACHE`` always wins. Explicit source DB paths permit isolated
    fixture runs without touching the primary checkout's live cache.
    """
    if override := os.environ.get("LU_ULIF_RAW_CACHE"):
        return Path(override).expanduser().resolve()
    if source_db is not None:
        return _store_dir(source_db) / "lexicon/cache/ulif_raw.sqlite"
    return _primary_checkout() / "data/lexicon/cache/ulif_raw.sqlite"


def open_cache(path: str | Path | None = None, *, create: bool = True) -> sqlite3.Connection:
    """Open the cache; read paths fail if migration has not created it."""
    target = Path(path) if path is not None else cache_path()
    if create:
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(target, timeout=30)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(RAW_SCHEMA)
        conn.commit()
    else:
        conn = _shared_open_readonly(target.resolve())
    return conn


# Zstandard frame magic (RFC 8878). A legacy body can itself be a frame,
# so a matching original digest always takes precedence over the marker.
_ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"


@lru_cache(maxsize=2)
def _checked_dictionary(dict_id: int, sha: str, content: bytes) -> zstd.ZstdDict:
    # Cache only identical persisted values, never a path or a dictionary ID:
    # different databases can share either, and a damaged row must fail closed.
    if not isinstance(content, bytes) or hashlib.sha256(content).hexdigest() != sha:
        raise ValueError("ULIF dictionary hash mismatch")
    try:
        dictionary = zstd.ZstdDict(content)
    except zstd.ZstdError as exc:
        raise ValueError("Invalid ULIF dictionary") from exc
    if not dict_id or dictionary.dict_id != dict_id:
        raise ValueError("ULIF dictionary ID mismatch")
    return dictionary


def load_dictionary(conn: sqlite3.Connection) -> zstd.ZstdDict | None:
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (DICT_TABLE,)).fetchone():
        return None
    row = conn.execute(f"SELECT dict_id, sha256, content FROM {DICT_TABLE} WHERE singleton=1").fetchone()
    if row is None:
        raise ValueError("Missing ULIF dictionary")
    return _checked_dictionary(*row)


def decode_body(
    sha: str,
    stored: bytes,
    conn: sqlite3.Connection,
    *,
    dictionary: zstd.ZstdDict | None = None,
    require_compressed: bool = False,
) -> bytes:
    """Return only the original, digest-verified bytes of a cache row."""
    if not require_compressed and hashlib.sha256(stored).hexdigest() == sha:
        return stored
    if stored.startswith(_ZSTD_MAGIC):
        try:
            dict_id = zstd.get_frame_info(stored).dictionary_id
            if dict_id:
                dictionary = dictionary or load_dictionary(conn)
                if dictionary is None or dictionary.dict_id != dict_id:
                    raise ValueError(f"Missing or mismatched ULIF dictionary for frame: {sha}")
            frame = zstd.ZstdDecompressor(zstd_dict=dictionary if dict_id else None)
            body = frame.decompress(stored)
        except zstd.ZstdError as exc:
            raise ValueError(f"Invalid ULIF raw response frame: {sha}") from exc
        if frame.eof and not frame.unused_data and hashlib.sha256(body).hexdigest() == sha:
            return body
    raise ValueError(f"ULIF raw response hash mismatch: {sha}")


def encode_body(body: bytes, *, dictionary: zstd.ZstdDict | None = None) -> bytes:
    """Only bulk migration uses the dictionary embedded in its output file."""
    return zstd.compress(body, level=9, zstd_dict=dictionary.as_digested_dict if dictionary else None)


def put(
    sha: str,
    body: bytes,
    content_type: str = "text/html; charset=utf-8",
    stored_at: str = "",
    *,
    path: str | Path | None = None,
    conn: sqlite3.Connection | None = None,
) -> None:
    """Store one verified blob; an existing digest is immutable.

    An owned connection commits before returning. A borrowed connection is
    committed by its caller, allowing the offline migration to batch writes.
    Fetches write standalone frames even in a migrated database.
    """
    if len(sha) != 64 or hashlib.sha256(body).hexdigest() != sha:
        raise ValueError(f"ULIF raw response hash mismatch: {sha}")
    owned = conn is None
    if owned:
        conn = open_cache(path)
    assert conn is not None
    try:
        conn.execute(
            f"INSERT OR IGNORE INTO {RAW_TABLE} (response_sha256, body, content_type, stored_at) VALUES (?, ?, ?, ?)",
            (sha, encode_body(body), content_type, stored_at),
        )
        row = conn.execute(f"SELECT body FROM {RAW_TABLE} WHERE response_sha256 = ?", (sha,)).fetchone()
        if row is None or decode_body(sha, bytes(row[0]), conn) != body:
            raise ValueError(f"ULIF raw response hash mismatch: {sha}")
        if owned:
            conn.commit()
    finally:
        if owned:
            conn.close()


def get(sha: str, *, path: str | Path | None = None, conn: sqlite3.Connection | None = None) -> bytes | None:
    """Read a body and reject corruption instead of returning untrusted bytes."""
    if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError(f"Invalid ULIF raw response SHA-256: {sha}")
    owned = conn is None
    if owned:
        conn = open_cache(path, create=False)
    assert conn is not None
    try:
        row = conn.execute(f"SELECT body FROM {RAW_TABLE} WHERE response_sha256 = ?", (sha,)).fetchone()
        if row is None:
            return None
        return decode_body(sha, bytes(row[0]), conn)
    finally:
        if owned:
            conn.close()


def resolve_ref(ref: str, *, path: str | Path | None = None) -> bytes | None:
    """Verify a reference and every nested reference in a JSON manifest."""
    if not ref.startswith("sha256:"):
        return None
    visiting: set[str] = set()

    def resolve(sha: str) -> bytes | None:
        if sha in visiting:
            raise ValueError(f"ULIF raw response manifest cycle: {sha}")
        visiting.add(sha)
        try:
            body = get(sha, path=path)
            if body is None:
                return None
            try:
                manifest = json.loads(body)
            except UnicodeDecodeError, json.JSONDecodeError:
                return body
            if isinstance(manifest, dict) and (
                not manifest
                or any(isinstance(value, str) and value.startswith("sha256:") for value in manifest.values())
            ):
                for nested in manifest.values():
                    if not isinstance(nested, str) or not nested.startswith("sha256:"):
                        raise ValueError(f"Invalid ULIF raw response manifest: {sha}")
                for nested in manifest.values():
                    if resolve(nested.removeprefix("sha256:")) is None:
                        return None
            return body
        finally:
            visiting.remove(sha)

    return resolve(ref.removeprefix("sha256:"))
