"""SQLite interface for ALL source content — replaces Qdrant RAG entirely.

FTS5 tables (prose search):
- search_textbooks() — textbook chunks
- search_external() — external articles (ULP, blogs, YouTube)
- search_literary() — literary texts (chronicles, poetry, legal)

Indexed tables (dictionary headword lookup):
- search_grinchenko_1907() — Грінченко
- search_esum() — ЕСУМ etymological dictionary
- search_idioms() — Фразеологічний
- search_synonyms() — Ukrajinet WordNet
- translate_en_uk() — Балла EN→UK
- query_cefr_level() — PULS CEFR
- search_style_guide() — Антоненко-Давидович
- search_slovnyk_me() — curated slovnyk.me verification snapshots / live lookup
- search_heritage() — merged Ukrainian heritage-defense lookup
- lookup_by_url() — external article URL lookup

Helpers:
- clip_quote_safe() — quote-safe clipping keeping «» balanced
"""

import contextvars
import functools
import hashlib
import json
import os
import re
import sqlite3
import sys
import threading
from bisect import bisect_left
from collections import defaultdict
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path, PosixPath
from typing import Any, cast

import yaml

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "scripts.wiki"

from lu_machinery.lib.readonly_sqlite import (
    SerializedConnection,
    SQLiteConnection,
    open_readonly,
    refuse_writable_corpus_database,
)
from lu_machinery.storage.generations import (
    GENERATIONS_DIRNAME,
    one_generation,
    reader_pin,
    store_writer,
    track_connection,
)

from scripts.lexicon import ulif_raw_cache
from scripts.lexicon.esum_garbled import (
    garbled_esum_entry,
    has_mojibake_marker,
    strip_garbled_tail,
    trim_curated_goroh_text,
)
from scripts.lexicon.runner.ulif_dictua_store import (
    ULIF_DICTUA_ENTRIES_DDL,
    ulif_dictua_entries_table_sql,
)

# ``python -m scripts.wiki.sources_db`` puts the repository root on sys.path.
# The top-level ``audit/`` tree is a namespace package, so ``import audit``
# never reaches ``scripts/audit`` and ``from audit.config`` dies before
# argparse. Other ``python -m scripts…`` entry points insert ``scripts/``
# first (``scripts/wiki/review.py``, ``scripts/wiki/rebuild.py``).
_SCRIPTS_DIR = str(Path(__file__).resolve().parents[1])
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from . import slovnyk_me
from .channels import rank_external_hits
from .chunking import ChunkedPiece, chunk_text, policy_for
from .dense_rerank import _get_tokenizer, dense_rerank_enabled, rerank_candidates, rerank_sections  # noqa: F401
from .query_builder import build_query_buckets
from .reader_metadata import columns_on as _columns_on
from .reader_metadata import reader_metadata as _reader_metadata
from .sources_schema import normalize_source_filename
from .sum20_official import (
    PARSER_VERSION as SUM20_PARSER_VERSION,
)
from .sum20_official import (
    SUM20_ATTRIBUTION_LABEL,
    SUM20_SOURCE_ID,
    normalize_sum20_lookup,
    sum20_live_article_where,
)
from .textbook_subjects import normalize_subject_slug

PROJECT_ROOT = Path(__file__).resolve().parents[2]
class _CompatSourcesPath(PosixPath):
    """Marker Path subclass for compat ``SOURCES_DB_PATH`` lookups."""


def __getattr__(name: str) -> Path:
    if name == "SOURCES_DB_PATH":
        from lu_machinery.storage.topology import STORE_FILES, StoreRefusal, resolve_store, unavailable_store_path

        resolved = resolve_store("sources", PROJECT_ROOT)
        target = (
            unavailable_store_path("sources") / STORE_FILES["sources"][0]
            if isinstance(resolved, StoreRefusal)
            else resolved.path
        )
        return _CompatSourcesPath(target)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
TRACK_PRIORS_PATH = PROJECT_ROOT / "scripts" / "wiki" / "track_priors.yaml"
RUSSIAN_LANGUAGE_WORKS_PATH = PROJECT_ROOT / "scripts" / "wiki" / "russian_language_works.yaml"
RUSSIAN_LITERARY_NOTICE = (
    "RUSSIAN SOURCE. DO NOT USE FOR TEXT, FACTS OR MEANING. "
    "This literary passage is in Russian (excluded from default Ukrainian-only searches); "
    "do not quote or present it as Ukrainian text."
)
GRINCHENKO_EXPLANATION_NOTICE = (
    "Hrinchenko (1907) explanations are in Russian (pre-1918 lexicographic metalanguage); "
    "use only for historical Ukrainian headword/usage attestation, NEVER quote its "
    "explanations as a meaning."
)
# Per-component path length limit is ~255 bytes on macOS HFS+/APFS and most
# Linux filesystems. Long Cyrillic plan-topic concatenations (>1 KB) trigger
# OSError "File name too long" inside Path.exists(). Caller fallbacks can
# swallow that and falsely mark plan references as corpus_missing (#1901).
_MAX_PATH_PROBE_BYTES = 255

_conn: sqlite3.Connection | None = None
_conn_state: tuple[SQLiteConnection, Path, tuple[int, int]] | None = None
_conn_lock = threading.Lock()
_active_connection: contextvars.ContextVar[sqlite3.Connection | None] = contextvars.ContextVar(
    "sources_db_active_connection", default=None
)


def _one_generation_lookup(function: Callable[..., Any]) -> Callable[..., Any]:
    """Run a lookup that reads several times inside ``one_generation``."""

    @functools.wraps(function)
    def lookup(*args: Any, **kwargs: Any) -> Any:
        with one_generation():
            return function(*args, **kwargs)

    return lookup


@contextmanager
def using_connection(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Use ``conn`` for ``_get_conn()`` for the rest of this task/request."""
    token = _active_connection.set(conn)
    try:
        yield conn
    finally:
        _active_connection.reset(token)


# ── ULIF DictUA cache -------------------------------------------------

ULIF_DICTUA_SOURCE_ID = "ulif_dictua"
ULIF_DICTUA_OFFICIAL_URL = "https://lcorp.ulif.org.ua/dictua"
ULIF_DICTUA_ATTRIBUTION_LABEL = (
    "«Словники України» (Український мовно-інформаційний фонд НАН України)"
)
ULIF_DICTUA_SECTION_KINDS = ("paradigm", "synonyms", "antonyms", "phraseology")
ULIF_DICTUA_MIGRATE_MESSAGE = (
    "ulif_dictua_entries is not on the homonym-safe schema; "
    "run `python -m scripts.wiki.sources_db --migrate` on this database"
)

# DictUA's parsed material stays here; exact HTTP bodies live in the raw cache.
ULIF_DICTUA_SCHEMA = """
CREATE TABLE IF NOT EXISTS ulif_dictua_sections (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES ulif_dictua_entries(id) ON DELETE CASCADE,
    kind TEXT NOT NULL CHECK (kind IN ('paradigm', 'synonyms', 'antonyms', 'phraseology')),
    source_order INTEGER NOT NULL CHECK (source_order >= 0),
    sense_or_group_id TEXT NOT NULL DEFAULT '',
    payload_json TEXT NOT NULL,
    UNIQUE(entry_id, kind, source_order)
);
CREATE INDEX IF NOT EXISTS idx_ulif_dictua_sections_entry_kind_order
    ON ulif_dictua_sections(entry_id, kind, source_order);
"""

ULIF_FORMS_PARSER_VERSION = "ulif-forms-v4"

ULIF_FORMS_SCHEMA = """
CREATE TABLE IF NOT EXISTS ulif_forms (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES ulif_dictua_entries(id) ON DELETE CASCADE,
    entry_key TEXT NOT NULL,
    form_unstressed TEXT NOT NULL,
    form_stressed TEXT NOT NULL,
    stress_vowel_indices TEXT NOT NULL DEFAULT '[]',
    grammatical_tags TEXT NOT NULL DEFAULT '[]',
    unmapped_labels TEXT NOT NULL DEFAULT '[]',
    variant_order INTEGER NOT NULL DEFAULT 1,
    preposition TEXT NOT NULL DEFAULT '',
    marked_asterisk INTEGER NOT NULL DEFAULT 0,
    is_lemma INTEGER NOT NULL DEFAULT 0,
    is_invariable INTEGER NOT NULL DEFAULT 0,
    dual_stress_flag INTEGER NOT NULL DEFAULT 0,
    pedagogical_stressed_form TEXT NOT NULL DEFAULT '',
    source_page_sha256 TEXT NOT NULL DEFAULT '',
    parser_version TEXT NOT NULL DEFAULT '',
    source_entry_fingerprint TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_ulif_forms_entry_id ON ulif_forms(entry_id);
CREATE INDEX IF NOT EXISTS idx_ulif_forms_form_unstressed ON ulif_forms(form_unstressed);

CREATE TABLE IF NOT EXISTS ulif_forms_failures (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES ulif_dictua_entries(id) ON DELETE CASCADE,
    reason TEXT NOT NULL,
    locator TEXT NOT NULL DEFAULT '',
    UNIQUE(entry_id)
);
CREATE INDEX IF NOT EXISTS idx_ulif_forms_failures_entry_id ON ulif_forms_failures(entry_id);

CREATE TABLE IF NOT EXISTS ulif_forms_build (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    state TEXT NOT NULL CHECK (state IN ('building', 'complete', 'failed')),
    parser_version TEXT NOT NULL,
    total_entries INTEGER NOT NULL DEFAULT 0,
    entries_done INTEGER NOT NULL DEFAULT 0,
    entries_failed INTEGER NOT NULL DEFAULT 0,
    total_forms INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL DEFAULT '',
    finished_at TEXT NOT NULL DEFAULT '',
    source_fingerprint TEXT NOT NULL DEFAULT ''
);
"""

_ULIF_ENTRY_MIGRATION_COLUMNS = frozenset({
    "homonym_index",
    "grammatical_label",
    "sense_gloss",
    "content_sha256",
    "register_position",
    "homonym_checked",
})


def normalize_ulif_dictua_query(word: str) -> str:
    """Return DictUA's stable, case-insensitive cache key for *word*."""
    return " ".join(word.split()).casefold()


def _ulif_table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return _reader_metadata(conn, f"table:{name}", lambda: conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,),
    ).fetchone() is not None)


def _ulif_entry_columns(conn: sqlite3.Connection) -> set[str]:
    if not _ulif_table_exists(conn, "ulif_dictua_entries"):
        return set()
    return set(_columns_on(conn, "ulif_dictua_entries"))


def _ulif_has_homonym_unique(conn: sqlite3.Connection) -> bool:
    for index in conn.execute("PRAGMA index_list(ulif_dictua_entries)"):
        if index[2] != 1:
            continue
        names = [str(row[2]) for row in conn.execute(f"PRAGMA index_info({index[1]!r})")]
        if names == ["normalized_query", "homonym_index"]:
            return True
    return False


def _ulif_dictua_schema_current(conn: sqlite3.Connection) -> bool:
    columns = _ulif_entry_columns(conn)
    if not columns >= _ULIF_ENTRY_MIGRATION_COLUMNS or not _ulif_has_homonym_unique(conn):
        return False
    sql = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'ulif_dictua_entries'"
    ).fetchone()[0]
    return "'site_has_no_table'" in sql


def migrate_ulif_dictua_entries(conn: sqlite3.Connection) -> bool:
    """Rebuild ``ulif_dictua_entries`` onto the homonym-safe schema.

    Existing rows become ``homonym_index = 1`` and ``homonym_checked = 0``
    when those columns are absent. ``sense_gloss`` is copied or stored as
    ``''``. ``content_sha256`` is filled from ``response_sha256`` when the
    old table has no separate content hash. Entry ids stay put so section
    rows keep their foreign keys. A second call is a no-op. This does not
    touch a legacy ``ulif_entries`` dump table.

    The rebuild is one transaction: ``BEGIN IMMEDIATE``, then individual
    ``execute`` calls for create, copy, drop, and rename. ``executescript``
    is not used, because it commits before the first statement. Any failure
    rolls the transaction back, so a crash between the copy and the rename
    leaves the original table in place.

    This function is the migration entry point. Read connections must not
    call it.
    """
    previous_isolation = conn.isolation_level
    conn.isolation_level = None
    previous_fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
    conn.execute("PRAGMA foreign_keys=OFF")
    try:
        if not _ulif_table_exists(conn, "ulif_dictua_entries"):
            conn.execute(ulif_dictua_entries_table_sql())
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_ulif_dictua_entries_status
                ON ulif_dictua_entries(status, normalized_query)
                """
            )
            return False
        if _ulif_dictua_schema_current(conn):
            return False

        columns = _ulif_entry_columns(conn)

        def expr(name: str, fallback: str) -> str:
            if name not in columns:
                return fallback
            if name == "content_sha256":
                return (
                    "CASE WHEN content_sha256 != '' THEN content_sha256 "
                    "ELSE response_sha256 END"
                )
            if name == "homonym_index":
                return "COALESCE(homonym_index, 1)"
            if name == "homonym_checked":
                return "COALESCE(homonym_checked, 0)"
            return f"COALESCE({name}, {fallback})"

        select_list = ", ".join(
            (
                "id",
                "normalized_query",
                expr("homonym_index", "1"),
                "canonical_headword",
                expr("grammatical_label", "''"),
                expr("sense_gloss", "''"),
                expr("content_sha256", "response_sha256"),
                expr("register_position", "''"),
                expr("homonym_checked", "0"),
                "raw_response_ref",
                "retrieved_at",
                "response_sha256",
                "parser_version",
                "status",
            )
        )
        begun = False
        try:
            conn.execute("BEGIN IMMEDIATE")
            begun = True
            conn.execute("DROP TABLE IF EXISTS ulif_dictua_entries_mig")
            conn.execute(ulif_dictua_entries_table_sql("ulif_dictua_entries_mig"))
            conn.execute(
                f"""
                INSERT INTO ulif_dictua_entries_mig (
                    id, normalized_query, homonym_index, canonical_headword,
                    grammatical_label, sense_gloss, content_sha256, register_position,
                    homonym_checked, raw_response_ref, retrieved_at, response_sha256,
                    parser_version, status
                )
                SELECT {select_list}
                FROM ulif_dictua_entries
                """
            )
            conn.execute("DROP TABLE ulif_dictua_entries")
            conn.execute("ALTER TABLE ulif_dictua_entries_mig RENAME TO ulif_dictua_entries")
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_ulif_dictua_entries_status
                ON ulif_dictua_entries(status, normalized_query)
                """
            )
            conn.execute("COMMIT")
            begun = False
        except Exception:
            if begun:
                conn.execute("ROLLBACK")
            raise
        return True
    finally:
        conn.execute(f"PRAGMA foreign_keys={'ON' if previous_fk else 'OFF'}")
        conn.isolation_level = previous_isolation


def ensure_ulif_dictua_schema(conn: sqlite3.Connection) -> None:
    """Create DictUA cache tables when they are absent.

    Does not migrate or rebuild an entries table that already exists.
    Call ``migrate_ulif_dictua_entries`` (or ``python -m scripts.wiki.sources_db
    --migrate``) for that. A write against an old table raises instead of
    dropping it.
    """
    conn.execute("PRAGMA foreign_keys=ON")
    if not _ulif_table_exists(conn, "ulif_dictua_entries"):
        conn.executescript(ULIF_DICTUA_ENTRIES_DDL)
    # Sections reference entries, so the entry table has to exist first.
    # CREATE TABLE IF NOT EXISTS does not rewrite an entries table that
    # still has the spelling-only unique key.
    conn.executescript(ULIF_DICTUA_SCHEMA)
    conn.executescript(ULIF_FORMS_SCHEMA)
    if _ulif_table_exists(conn, "ulif_forms"):
        cols = {r[1] for r in conn.execute("PRAGMA table_info(ulif_forms)")}
        if "source_entry_fingerprint" not in cols:
            conn.execute("ALTER TABLE ulif_forms ADD COLUMN source_entry_fingerprint TEXT NOT NULL DEFAULT ''")
    if _ulif_table_exists(conn, "ulif_forms_build"):
        cols = {r[1] for r in conn.execute("PRAGMA table_info(ulif_forms_build)")}
        if "source_fingerprint" not in cols:
            conn.execute("ALTER TABLE ulif_forms_build ADD COLUMN source_fingerprint TEXT NOT NULL DEFAULT ''")
    conn.commit()


def _ulif_dictua_conn(
    db_path: str | Path | None = None,
    *,
    create: bool = False,
) -> sqlite3.Connection | None:
    """Open a DictUA connection.

    ``create=False`` is the read path: it never creates tables and never
    migrates. ``create=True`` creates missing tables for a write and still
    does not migrate an existing table.
    """
    path = Path(db_path) if db_path is not None else _read_db_path(allow_missing_override=create)
    if not path.exists():
        if not create:
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = _open_conn(path, read_only=not create)
    if create:
        if _ulif_table_exists(conn, "ulif_dictua_entries") and not _ulif_dictua_schema_current(conn):
            conn.close()
            raise RuntimeError(ULIF_DICTUA_MIGRATE_MESSAGE)
        ensure_ulif_dictua_schema(conn)
    return conn


def _ulif_dictua_payloads(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        return [payload]
    return []


def _ulif_dictua_provenance(row: sqlite3.Row) -> dict:
    keys = row.keys()
    content_sha256 = row["content_sha256"] if "content_sha256" in keys and row["content_sha256"] else row["response_sha256"]
    return {
        "source_id": ULIF_DICTUA_SOURCE_ID,
        "official_url": ULIF_DICTUA_OFFICIAL_URL,
        "attribution_label": ULIF_DICTUA_ATTRIBUTION_LABEL,
        "retrieved_at": row["retrieved_at"],
        "content_sha256": content_sha256,
        "parser_version": row["parser_version"],
        "status": row["status"],
    }


def _materialize_ulif_dictua_entry(
    conn: sqlite3.Connection,
    entry: sqlite3.Row,
) -> dict:
    """Hydrate one DictUA entry without flattening its relation groups."""
    if _ulif_table_exists(conn, "ulif_dictua_sections"):
        section_rows = conn.execute(
            """
            SELECT kind, source_order, sense_or_group_id, payload_json
            FROM ulif_dictua_sections
            WHERE entry_id = ?
            ORDER BY kind, source_order
            """,
            (entry["id"],),
        ).fetchall()
    else:
        section_rows = []
    sections: dict[str, list[dict]] = {}
    from scripts.lexicon.runner.ulif_dictua_parse import correct_cached_ulif_relation_terms

    for row in section_rows:
        try:
            payload = json.loads(row["payload_json"])
        except json.JSONDecodeError:
            payload = {"raw_payload_json": row["payload_json"]}
        if not isinstance(payload, dict):
            payload = {"value": payload}
        payload.setdefault("source_order", row["source_order"])
        payload.setdefault("sense_or_group_id", row["sense_or_group_id"])
        correct_cached_ulif_relation_terms(payload, str(row["kind"]))
        sections.setdefault(row["kind"], []).append(payload)

    materialized_sections: dict[str, object] = {}
    for kind, payloads in sections.items():
        # Paradigms are one structured table; relation kinds deliberately
        # remain ordered groups rather than a bag of individual words.
        materialized_sections[kind] = payloads[0] if kind == "paradigm" else payloads

    word = entry["canonical_headword"] or entry["normalized_query"]
    section_summary = ", ".join(materialized_sections) or "entry"
    definition = f"Official DictUA {section_summary} for {word}."
    keys = entry.keys()

    return {
        "word": word,
        "canonical_headword": entry["canonical_headword"],
        "normalized_query": entry["normalized_query"],
        "homonym_index": entry["homonym_index"] if "homonym_index" in keys else 1,
        "grammatical_label": entry["grammatical_label"] if "grammatical_label" in keys else "",
        "sense_gloss": entry["sense_gloss"] if "sense_gloss" in keys else "",
        "register_position": entry["register_position"] if "register_position" in keys else "",
        "homonym_checked": entry["homonym_checked"] if "homonym_checked" in keys else 0,
        # These conventional dictionary keys keep ULIF rows consumable by
        # existing dictionary renderers without replacing their nested data.
        "source": ULIF_DICTUA_ATTRIBUTION_LABEL,
        "definition": definition,
        "text": definition,
        "raw_response_ref": entry["raw_response_ref"],
        "sections": materialized_sections,
        **_ulif_dictua_provenance(entry),
    }


def _ulif_entry_index(row: sqlite3.Row) -> int:
    keys = row.keys()
    if "homonym_index" not in keys or row["homonym_index"] is None:
        return 1
    return int(row["homonym_index"])


def _ulif_entry_identity(row: sqlite3.Row) -> dict:
    keys = row.keys()
    return {
        "homonym_index": _ulif_entry_index(row),
        "canonical_headword": row["canonical_headword"],
        "grammatical_label": row["grammatical_label"] if "grammatical_label" in keys else "",
        "sense_gloss": row["sense_gloss"] if "sense_gloss" in keys else "",
    }


def _load_ulif_dictua_rows(conn: sqlite3.Connection, normalized: str) -> list[sqlite3.Row]:
    """Rows for one spelling. An un-migrated table has no ``homonym_index``."""
    if not _ulif_table_exists(conn, "ulif_dictua_entries"):
        return []
    if "homonym_index" in _ulif_entry_columns(conn):
        return list(conn.execute(
            """
            SELECT * FROM ulif_dictua_entries
            WHERE normalized_query = ?
            ORDER BY homonym_index
            """,
            (normalized,),
        ))
    return list(conn.execute(
        """
        SELECT * FROM ulif_dictua_entries
        WHERE normalized_query = ?
        """,
        (normalized,),
    ))


def _ulif_dictua_ambiguous(normalized: str, rows: list[sqlite3.Row]) -> dict:
    return {
        "status": "ambiguous",
        "normalized_query": normalized,
        "entries": [_ulif_entry_identity(row) for row in rows],
    }


def get_ulif_dictua_entries(
    word: str,
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Return every cached entry for *word*, ordered by ``homonym_index``.

    Each row includes ``canonical_headword``, ``grammatical_label``, and
    ``sense_gloss``. An un-migrated spelling-only row is reported as
    ``homonym_index = 1``.
    """
    normalized = normalize_ulif_dictua_query(word)
    if not normalized:
        return []
    conn = _ulif_dictua_conn(db_path)
    if conn is None:
        return []
    try:
        return [
            _materialize_ulif_dictua_entry(conn, row)
            for row in _load_ulif_dictua_rows(conn, normalized)
        ]
    finally:
        conn.close()


def get_ulif_dictua_entry(
    word: str,
    *,
    homonym_index: int | None = None,
    db_path: str | Path | None = None,
) -> dict | None:
    """Return one cached DictUA entry, or an ambiguous listing.

    Pass ``homonym_index`` to select one entry of a spelling group. Without
    it, a single stored entry is returned (an un-migrated row counts as index
    1). Two or more entries return ``{"status": "ambiguous", "entries": [...]}``
    instead of silently using index 1.
    """
    normalized = normalize_ulif_dictua_query(word)
    if not normalized:
        return None
    conn = _ulif_dictua_conn(db_path)
    if conn is None:
        return None
    try:
        rows = _load_ulif_dictua_rows(conn, normalized)
        if homonym_index is not None:
            for row in rows:
                if _ulif_entry_index(row) == homonym_index:
                    return _materialize_ulif_dictua_entry(conn, row)
            return None
        if not rows:
            return None
        if len(rows) == 1:
            return _materialize_ulif_dictua_entry(conn, rows[0])
        return _ulif_dictua_ambiguous(normalized, rows)
    finally:
        conn.close()


def compute_ulif_entry_fingerprint(
    entry_row: dict[str, Any] | sqlite3.Row,
    section_rows: list[dict[str, Any] | sqlite3.Row] | None = None,
) -> str:
    """Compute deterministic SHA-256 fingerprint for a single ULIF source entry.

    Covers id, normalized_query, canonical headword, grammatical label, sense gloss,
    homonym indices, raw response ref, status, and all ordered section payloads.
    """
    h = hashlib.sha256()
    keys = entry_row.keys() if hasattr(entry_row, "keys") else ()
    h.update(str(entry_row["id"] if "id" in keys and entry_row["id"] is not None else 0).encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["normalized_query"] if "normalized_query" in keys and entry_row["normalized_query"] else "").encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["canonical_headword"] if "canonical_headword" in keys and entry_row["canonical_headword"] else "").encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["grammatical_label"] if "grammatical_label" in keys and entry_row["grammatical_label"] else "").encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["sense_gloss"] if "sense_gloss" in keys and entry_row["sense_gloss"] else "").encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["homonym_index"] if "homonym_index" in keys and entry_row["homonym_index"] is not None else 1).encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["homonym_checked"] if "homonym_checked" in keys and entry_row["homonym_checked"] is not None else 0).encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["raw_response_ref"] if "raw_response_ref" in keys and entry_row["raw_response_ref"] else "").encode("utf-8"))
    h.update(b"\x00")
    h.update(str(entry_row["status"] if "status" in keys and entry_row["status"] else "").encode("utf-8"))
    if section_rows:
        def _sec_sort_key(s: Any) -> tuple[str, int, int]:
            s_keys = s.keys() if hasattr(s, "keys") else ()
            k = str(s["kind"]) if "kind" in s_keys and s["kind"] else ""
            so = int(s["source_order"]) if "source_order" in s_keys and s["source_order"] is not None else 0
            sid = int(s["id"]) if "id" in s_keys and s["id"] is not None else 0
            return (k, so, sid)

        sorted_sections = sorted(section_rows, key=_sec_sort_key)
        for s in sorted_sections:
            s_keys = s.keys() if hasattr(s, "keys") else ()
            h.update(b"\x00")
            h.update(str(s["kind"] if "kind" in s_keys and s["kind"] else "").encode())
            h.update(b"\x00")
            h.update(str(s["source_order"] if "source_order" in s_keys and s["source_order"] is not None else 0).encode())
            h.update(b"\x00")
            h.update(str(s["sense_or_group_id"] if "sense_or_group_id" in s_keys and s["sense_or_group_id"] else "").encode())
            h.update(b"\x00")
            payload = s["payload_json"] if "payload_json" in s_keys and s["payload_json"] else ""
            h.update(payload.encode() if isinstance(payload, str) else str(payload).encode())
    return h.hexdigest()


def compute_ulif_source_fingerprint(conn: sqlite3.Connection) -> str:
    """Compute whole-source verification fingerprint over all verified entries and sections.

    Uses the exact same projection as compute_ulif_entry_fingerprint for consistency.
    """
    if not _ulif_table_exists(conn, "ulif_dictua_entries"):
        return ""
    if not _ulif_table_exists(conn, "ulif_dictua_sections"):
        return ""

    h = hashlib.sha256()

    entries_cursor = conn.execute(
        """
        SELECT id, normalized_query, homonym_index, canonical_headword,
               grammatical_label, sense_gloss, raw_response_ref, homonym_checked, status
        FROM ulif_dictua_entries
        WHERE homonym_checked = 1
        ORDER BY id
        """
    )
    sections_cursor = conn.execute(
        """
        SELECT id, entry_id, kind, source_order, sense_or_group_id, payload_json
        FROM ulif_dictua_sections
        ORDER BY entry_id, kind, source_order, id
        """
    )

    current_sec = sections_cursor.fetchone()
    for entry in entries_cursor:
        entry_id = int(entry["id"])
        entry_secs: list[sqlite3.Row] = []
        while current_sec is not None and int(current_sec["entry_id"]) < entry_id:
            current_sec = sections_cursor.fetchone()
        while current_sec is not None and int(current_sec["entry_id"]) == entry_id:
            entry_secs.append(current_sec)
            current_sec = sections_cursor.fetchone()
        entry_fp = compute_ulif_entry_fingerprint(entry, entry_secs)
        h.update(f"{entry_id}:{entry_fp}\n".encode())

    return h.hexdigest()


def _derive_identity_from_raw(
    *,
    entry_id: int,
    homonym_index: int,
    stored_headword: str,
    stored_grammar: str,
    stored_gloss: str,
    raw_response_ref: str,
    entry_forms: list[dict[str, Any]],
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    from scripts.lexicon.runner.ulif_dictua_parse import (
        ULIF_FORMS_PARSER_VERSION,
        parse_ulif_entry,
    )

    path = Path(db_path) if db_path is not None else _read_db_path(allow_missing_override=True)
    cache = ulif_raw_cache.cache_path(path)

    if not cache.exists():
        lemma_form = next((f for f in entry_forms if f.get("is_lemma")), None)
        if lemma_form:
            return {
                "canonical_headword": lemma_form.get("form_stressed") or "",
                "grammatical_label": stored_grammar,
                "sense_gloss": stored_gloss,
                "is_invariable": lemma_form.get("is_invariable", False),
                "parser_version": lemma_form.get("parser_version", ULIF_FORMS_PARSER_VERSION),
                "source_page_sha256": lemma_form.get("source_page_sha256", ""),
                "stored_matches_raw": None,
                "mismatches": None,
                "source": "derived_forms_table",
                "error": "raw_cache_unavailable",
            }
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_cache_unavailable",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    if not raw_response_ref or not raw_response_ref.startswith("sha256:"):
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_manifest_missing",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    manifest_sha = raw_response_ref.removeprefix("sha256:")
    try:
        manifest_bytes = ulif_raw_cache.get(manifest_sha, path=cache)
    except ValueError:
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_manifest_corrupt",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }
    except (sqlite3.Error, OSError):
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_cache_unavailable",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    if manifest_bytes is None:
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_manifest_missing",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    try:
        manifest = json.loads(manifest_bytes)
    except Exception:
        manifest = None

    if not isinstance(manifest, dict):
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_manifest_malformed",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    if "paradigm" not in manifest:
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "raw_entry_page_absent": True,
            "weaker_provenance": "stored_columns_only",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
        }

    par_ref = manifest["paradigm"]
    if not isinstance(par_ref, str) or not par_ref.startswith("sha256:"):
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_paradigm_ref_malformed",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    par_sha = par_ref.removeprefix("sha256:")
    try:
        par_html = ulif_raw_cache.get(par_sha, path=cache)
    except ValueError:
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_paradigm_corrupt",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }
    except (sqlite3.Error, OSError):
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_cache_unavailable",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    if par_html is None:
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": "raw_paradigm_missing",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    try:
        parsed = parse_ulif_entry(
            par_html.decode("utf-8", errors="replace"),
            homonym_index=homonym_index,
        )
    except Exception as ex:
        return {
            "canonical_headword": stored_headword,
            "grammatical_label": stored_grammar,
            "sense_gloss": stored_gloss,
            "is_invariable": False,
            "error": f"extraction_failed: {type(ex).__name__}: {ex}",
            "locator": f"ulif:entry:{entry_id}",
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "stored_columns_assertion",
            "weaker_provenance": "stored_columns_only",
        }

    parsed_headword = parsed.get("canonical_headword") or ""
    if not parsed_headword:
        is_empty = parsed.get("is_empty_visible_article", False)
        err = "empty_visible_article" if is_empty else "unrecognized_article_defect"
        return {
            "canonical_headword": "",
            "error": err,
            "locator": f"ulif:entry:{entry_id}",
            "parser_version": parsed.get("parser_version", ULIF_FORMS_PARSER_VERSION),
            "source_page_sha256": par_sha,
            "stored_matches_raw": None,
            "mismatches": None,
            "source": "raw_entry_page",
            "unavailable_relation_blobs": [],
        }

    unavailable_relations: list[dict[str, Any]] = []
    for rel_kind in ("synonyms", "antonyms", "phraseology"):
        if rel_kind in manifest:
            rel_ref = manifest[rel_kind]
            if not isinstance(rel_ref, str) or not rel_ref.startswith("sha256:") or len(rel_ref) != 71:
                unavailable_relations.append({
                    "tab": rel_kind,
                    "ref": str(rel_ref),
                    "error": "corrupt_blob",
                    "locator": f"ulif:entry:{entry_id}:{rel_kind}",
                })
            else:
                rel_sha = rel_ref.removeprefix("sha256:")
                try:
                    rel_bytes = ulif_raw_cache.get(rel_sha, path=cache)
                    if rel_bytes is None:
                        unavailable_relations.append({
                            "tab": rel_kind,
                            "ref": rel_ref,
                            "error": "missing_blob",
                            "locator": f"ulif:entry:{entry_id}:{rel_kind}:{rel_ref}",
                        })
                except ValueError:
                    unavailable_relations.append({
                        "tab": rel_kind,
                        "ref": rel_ref,
                        "error": "corrupt_blob",
                        "locator": f"ulif:entry:{entry_id}:{rel_kind}:{rel_ref}",
                    })
                except Exception:
                    unavailable_relations.append({
                        "tab": rel_kind,
                        "ref": rel_ref,
                        "error": "raw_cache_error",
                        "locator": f"ulif:entry:{entry_id}:{rel_kind}:{rel_ref}",
                    })

    mismatches = []
    if stored_headword != parsed_headword:
        mismatches.append("canonical_headword")
    if stored_grammar != (parsed.get("grammatical_label") or ""):
        mismatches.append("grammatical_label")
    if stored_gloss != (parsed.get("sense_gloss") or ""):
        mismatches.append("sense_gloss")

    return {
        "canonical_headword": parsed_headword,
        "grammatical_label": parsed.get("grammatical_label") or "",
        "sense_gloss": parsed.get("sense_gloss") or "",
        "is_invariable": parsed.get("is_invariable", False),
        "printed_homonym_number": parsed.get("printed_homonym_number"),
        "parser_version": parsed.get("parser_version", ULIF_FORMS_PARSER_VERSION),
        "source_page_sha256": par_sha,
        "stored_matches_raw": (len(mismatches) == 0),
        "mismatches": mismatches,
        "source": "raw_entry_page",
        "unavailable_relation_blobs": unavailable_relations,
    }


def get_ulif_word_records(
    words: str | list[str] | tuple[str, ...],
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Return complete ULIF source word records for one or more Ukrainian words.

    Exposes all verified harvested material for every source homonym:
    canonical headword, grammatical label, complete sense gloss, full
    ordered section payloads (including raw_html and unknown keys), forms rows
    or explicit forms_state, and separate raw-derived identity attribution.
    """
    records, _ = get_ulif_records_with_local_copy(words, db_path=db_path)
    return records


def _ulif_reader(db_path: str | Path | None) -> SQLiteConnection:
    if db_path is not None:
        return cast(SQLiteConnection, _thread_reader(Path(db_path)))
    override = _active_connection.get()
    if override is not None:
        return cast(SQLiteConnection, override)
    pin = reader_pin()
    if pin is None:
        return cast(SQLiteConnection, _thread_reader(_read_db_path(), slot="sources"))
    with pin.lock:
        if pin.generation is None:
            pin.generation = _read_db_path()
        return cast(SQLiteConnection, _thread_reader(pin.generation, slot="sources"))


@contextmanager
def _ulif_lookup(db_path: str | Path | None) -> Iterator[tuple[Any, dict[str, Any]]]:
    with one_generation():
        try:
            conn: Any = _ulif_reader(db_path)
        except FileNotFoundError:
            if db_path is None and _sources_missing_observer is not None:
                _sources_missing_observer()
            yield None, {"state": "unavailable", "complete": False}
        else:
            yield conn, ulif_local_copy(conn)


def get_ulif_records_with_local_copy(
    words: str | list[str] | tuple[str, ...], *, db_path: str | Path | None = None,
) -> tuple[list[dict], dict[str, Any]]:
    """Return DictUA word records and the copy receipt from the same reader."""
    word_list = [words] if isinstance(words, str) else list(words)
    with _ulif_lookup(db_path) as (conn, local_copy):
        if conn is None or not _ulif_table_exists(conn, "ulif_dictua_entries"):
            return [
                {
                    "word": w,
                    "normalized_query": normalize_ulif_dictua_query(w),
                    "status": "unavailable",
                    "verified": False,
                    "entry_count": 0,
                    "entries": [],
                }
                for w in word_list
            ], local_copy

        has_failures_table = _ulif_table_exists(conn, "ulif_forms_failures")
        has_sections_table = _ulif_table_exists(conn, "ulif_dictua_sections")

        copy_complete = local_copy["complete"]
        if copy_complete:
            global_forms_state = "complete"
        elif local_copy["state"] in {"missing_table", "unmigrated_entries", "unbuilt"}:
            global_forms_state = str(local_copy["state"])
        elif local_copy.get("state") != "complete":
            global_forms_state = str(local_copy.get("state"))
        elif local_copy.get("parser_version") != ULIF_FORMS_PARSER_VERSION:
            global_forms_state = "stale_parser_version"
        else:
            global_forms_state = "missing_source_fingerprint"

        records: list[dict] = []
        for word in word_list:
            normalized = normalize_ulif_dictua_query(word)
            if not normalized:
                records.append({
                    "word": word,
                    "normalized_query": "",
                    "status": "invalid_input",
                    "verified": False,
                    "entry_count": 0,
                    "entries": [],
                })
                continue

            # The register key first: a leftover per-query row stored under a
            # stress-marked spelling must not hide the checked register entry.
            rows = _load_ulif_dictua_rows(conn, ulif_lookup_key(word)) or _load_ulif_dictua_rows(conn, normalized)
            if not rows:
                miss = {
                    "word": word,
                    "normalized_query": normalized,
                    "status": "not_found" if copy_complete else "unavailable",
                    "authoritative": copy_complete,
                    "verified": False,
                    "entry_count": 0,
                    "entries": [],
                }
                if not copy_complete:
                    miss["reason"] = "local_copy_incomplete"
                records.append(miss)
                continue

            entries: list[dict] = []
            for row in rows:
                entry_id = int(row["id"])
                keys = row.keys()
                homonym_index = (
                    int(row["homonym_index"])
                    if "homonym_index" in keys and row["homonym_index"] is not None
                    else 1
                )
                homonym_checked = (
                    int(row["homonym_checked"])
                    if "homonym_checked" in keys and row["homonym_checked"] is not None
                    else 0
                )
                is_verified = (homonym_checked == 1)

                stored_headword = str(row["canonical_headword"] if "canonical_headword" in keys and row["canonical_headword"] else "")
                stored_grammar = str(row["grammatical_label"] if "grammatical_label" in keys and row["grammatical_label"] else "")
                stored_gloss = str(row["sense_gloss"] if "sense_gloss" in keys and row["sense_gloss"] else "")
                register_pos = str(row["register_position"] if "register_position" in keys and row["register_position"] else "")
                raw_ref = str(row["raw_response_ref"] if "raw_response_ref" in keys and row["raw_response_ref"] else "")
                retrieved_at = str(row["retrieved_at"] if "retrieved_at" in keys and row["retrieved_at"] else "")
                resp_sha = str(row["response_sha256"] if "response_sha256" in keys and row["response_sha256"] else "")
                content_sha = str(
                    row["content_sha256"]
                    if "content_sha256" in keys and row["content_sha256"]
                    else resp_sha
                )
                parser_v = str(row["parser_version"] if "parser_version" in keys and row["parser_version"] else "")
                status = str(row["status"] if "status" in keys and row["status"] else "")

                if not is_verified:
                    entries.append({
                        "entry_id": entry_id,
                        "homonym_index": homonym_index,
                        "canonical_headword": stored_headword,
                        "grammatical_label": stored_grammar,
                        "sense_gloss": stored_gloss,
                        "register_position": register_pos,
                        "homonym_checked": homonym_checked,
                        "verified": False,
                        "status": status,
                        "raw_response_ref": raw_ref,
                        "retrieved_at": retrieved_at,
                        "response_sha256": resp_sha,
                        "content_sha256": content_sha,
                        "parser_version": parser_v,
                        "identity_from_raw": None,
                        "sections": {},
                        "sections_state": "unverified",
                        "forms": [],
                        "forms_state": "unverified",
                    })
                    continue

                # Verified entry: load complete section payloads without collapsing
                if has_sections_table:
                    from scripts.lexicon.runner.ulif_dictua_parse import correct_cached_ulif_relation_terms

                    sections: dict[str, list[dict]] = {k: [] for k in ULIF_DICTUA_SECTION_KINDS}
                    sections_state = "complete"
                    sec_rows = conn.execute(
                        """
                        SELECT id, kind, source_order, sense_or_group_id, payload_json
                        FROM ulif_dictua_sections
                        WHERE entry_id = ?
                        ORDER BY kind, source_order, id
                        """,
                        (entry_id,),
                    ).fetchall()
                    for s_row in sec_rows:
                        kind = str(s_row["kind"])
                        sec_id = int(s_row["id"])
                        src_order = int(s_row["source_order"])
                        group_id = str(s_row["sense_or_group_id"])
                        raw_json_str = s_row["payload_json"]
                        try:
                            payload = json.loads(raw_json_str)
                            if not isinstance(payload, dict):
                                payload = {"value": payload}
                        except Exception:
                            payload = {
                                "error": "malformed_stored_json",
                                "raw_payload_json": raw_json_str,
                            }
                        payload_copy = dict(payload)
                        if "section_id" not in payload_copy:
                            payload_copy["section_id"] = sec_id
                        if "source_order" not in payload_copy:
                            payload_copy["source_order"] = src_order
                        if "sense_or_group_id" not in payload_copy:
                            payload_copy["sense_or_group_id"] = group_id
                        if "locator" not in payload_copy:
                            payload_copy["locator"] = f"ulif:section:{sec_id}"
                        correct_cached_ulif_relation_terms(payload_copy, kind)
                        sections.setdefault(kind, []).append(payload_copy)
                else:
                    sections = {}
                    sections_state = "missing_table"
                    sec_rows = []

                entry_forms: list[dict[str, Any]] = []
                entry_forms_state = global_forms_state
                entry_forms_failure = None

                current_entry_fp = compute_ulif_entry_fingerprint(row, sec_rows)

                if global_forms_state == "complete":
                    f_rows = conn.execute(
                        """
                        SELECT entry_key, form_unstressed, form_stressed,
                               stress_vowel_indices, grammatical_tags, unmapped_labels,
                               variant_order, preposition, marked_asterisk, is_lemma,
                               is_invariable, dual_stress_flag, pedagogical_stressed_form,
                               source_page_sha256, parser_version, source_entry_fingerprint
                        FROM ulif_forms
                        WHERE entry_id = ?
                        ORDER BY id
                        """,
                        (entry_id,),
                    ).fetchall()
                    if f_rows:
                        row_validation_error: str | None = None
                        for f_row in f_rows:
                            stored_fp = f_row["source_entry_fingerprint"]
                            stored_pv = f_row["parser_version"]
                            if stored_pv != ULIF_FORMS_PARSER_VERSION:
                                row_validation_error = "stale_parser_version"
                                break
                            if not stored_fp or stored_fp != current_entry_fp:
                                row_validation_error = "stale_source_snapshot"
                                break
                        if row_validation_error is not None:
                            entry_forms_state = row_validation_error
                        else:
                            for f_row in f_rows:
                                f_dict = dict(f_row)
                                for json_col in ("stress_vowel_indices", "grammatical_tags", "unmapped_labels"):
                                    try:
                                        f_dict[json_col] = json.loads(f_dict[json_col])
                                    except Exception:
                                        f_dict[json_col] = []
                                for bool_col in ("marked_asterisk", "is_lemma", "is_invariable", "dual_stress_flag"):
                                    f_dict[bool_col] = bool(f_dict[bool_col])
                                entry_forms.append(f_dict)
                            entry_forms_state = "complete"

                    if has_failures_table:
                        fail_row = conn.execute(
                            "SELECT reason, locator FROM ulif_forms_failures WHERE entry_id = ?",
                            (entry_id,),
                        ).fetchone()
                        if fail_row:
                            entry_forms_state = str(fail_row["reason"])
                            entry_forms_failure = {
                                "reason": str(fail_row["reason"]),
                                "locator": str(fail_row["locator"]),
                            }
                            if str(fail_row["reason"]) != "raw_entry_page_absent":
                                entry_forms = []
                        elif not f_rows:
                            entry_forms_state = "missing_forms"
                else:
                    if has_failures_table:
                        fail_row = conn.execute(
                            "SELECT reason, locator FROM ulif_forms_failures WHERE entry_id = ?",
                            (entry_id,),
                        ).fetchone()
                        if fail_row:
                            entry_forms_state = str(fail_row["reason"])
                            entry_forms_failure = {
                                "reason": str(fail_row["reason"]),
                                "locator": str(fail_row["locator"]),
                            }
                    entry_forms = []

                identity_from_raw = _derive_identity_from_raw(
                    entry_id=entry_id,
                    homonym_index=homonym_index,
                    stored_headword=stored_headword,
                    stored_grammar=stored_grammar,
                    stored_gloss=stored_gloss,
                    raw_response_ref=raw_ref,
                    entry_forms=entry_forms,
                    db_path=db_path,
                )

                if entry_forms_state == "complete" and entry_forms:
                    raw_page_sha = identity_from_raw.get("source_page_sha256")
                    for f in entry_forms:
                        form_page_sha = f.get("source_page_sha256")
                        if form_page_sha and raw_page_sha and form_page_sha != raw_page_sha:
                            entry_forms_state = "stale_source_page"
                            entry_forms = []
                            break

                entry_dict = {
                    "entry_id": entry_id,
                    "homonym_index": homonym_index,
                    "canonical_headword": stored_headword,
                    "grammatical_label": stored_grammar,
                    "sense_gloss": stored_gloss,
                    "register_position": register_pos,
                    "homonym_checked": homonym_checked,
                    "verified": True,
                    "status": status,
                    "raw_response_ref": raw_ref,
                    "retrieved_at": retrieved_at,
                    "response_sha256": resp_sha,
                    "content_sha256": content_sha,
                    "parser_version": parser_v,
                    "identity_from_raw": identity_from_raw,
                    "sections": sections,
                    "sections_state": sections_state,
                    "forms": entry_forms,
                    "forms_state": entry_forms_state,
                }
                if entry_forms_failure is not None:
                    entry_dict["forms_failure"] = entry_forms_failure

                entries.append(entry_dict)

            all_verified = all(e["verified"] for e in entries)
            any_verified = any(e["verified"] for e in entries)
            if all_verified:
                word_status = "ok"
            elif any_verified:
                word_status = "partial_unverified"
            else:
                word_status = "unverified"

            word_record = {
                "word": word,
                "normalized_query": normalized,
                "status": word_status,
                "verified": all_verified,
                "entry_count": len(entries),
                "entries": entries,
            }

            records.append(word_record)

        return records, local_copy


def resolve_ulif_dictua_raw_response(
    raw_response_ref: str,
    *,
    db_path: str | Path | None = None,
) -> bytes | None:
    """Resolve a ``sha256:<digest>`` raw-response reference from the cache."""
    path = Path(db_path) if db_path is not None else _read_db_path(allow_missing_override=True)
    cache = ulif_raw_cache.cache_path(path)
    return ulif_raw_cache.resolve_ref(raw_response_ref, path=cache)


def store_ulif_dictua_entry(
    *,
    word: str,
    canonical_headword: str,
    sections: dict[str, object],
    raw_responses: dict[str, str | bytes],
    retrieved_at: str,
    parser_version: str,
    status: str,
    homonym_index: int = 1,
    grammatical_label: str = "",
    sense_gloss: str = "",
    register_position: str = "",
    homonym_checked: int = 0,
    content_sha256: str = "",
    db_path: str | Path | None = None,
    conn: sqlite3.Connection | None = None,
) -> dict | None:
    """Persist one complete DictUA response and return its materialized form.

    Transient failures are intentionally never persisted: a network outage is
    not evidence that a Ukrainian word does not exist.

    Pass ``conn`` to join a caller's parsed-entry transaction: this function
    then does not commit or close that connection. Raw bodies and the manifest
    always commit independently to the cache before the entry is written.
    """
    if status == "transient_error":
        return None
    if status not in {"ok", "not_found", "parse_error", "site_has_no_table"}:
        raise ValueError(f"Unsupported DictUA cache status: {status}")
    if homonym_index < 1:
        raise ValueError(f"homonym_index must be 1-based, got {homonym_index}")
    if homonym_checked not in {0, 1}:
        raise ValueError(f"homonym_checked must be 0 or 1, got {homonym_checked}")
    normalized = normalize_ulif_dictua_query(word)
    if not normalized:
        return None

    owns_conn = conn is None
    if owns_conn:
        conn = _ulif_dictua_conn(db_path, create=True)
    assert conn is not None
    prior_factory = conn.row_factory
    conn.row_factory = sqlite3.Row
    try:
        raw_refs: dict[str, str] = {}
        source_path = Path(db_path) if db_path is not None else Path(
            conn.execute("PRAGMA database_list").fetchone()[2]
        )
        raw_cache_path = ulif_raw_cache.cache_path(source_path)
        for kind, response in sorted(raw_responses.items()):
            body = response.encode("utf-8") if isinstance(response, str) else response
            digest = hashlib.sha256(body).hexdigest()
            ulif_raw_cache.put(digest, body, stored_at=retrieved_at, path=raw_cache_path)
            raw_refs[kind] = f"sha256:{digest}"

        manifest = json.dumps(raw_refs, ensure_ascii=False, sort_keys=True).encode("utf-8")
        response_sha256 = hashlib.sha256(manifest).hexdigest()
        # A repaired reading of the same captured article keeps the original
        # retrieval timestamp and every section that was already readable.
        original_entry = None
        if homonym_checked and status in {"ok", "site_has_no_table"}:
            original_entry = conn.execute(
                """
                SELECT id, retrieved_at FROM ulif_dictua_entries
                WHERE normalized_query = ? AND homonym_index = ? AND register_position = ?
                  AND response_sha256 = ? AND homonym_checked = 1 AND status = 'parse_error'
                """,
                (normalized, homonym_index, register_position, response_sha256),
            ).fetchone()
            if original_entry is not None:
                retrieved_at = original_entry["retrieved_at"]
        ulif_raw_cache.put(
            response_sha256, manifest, "application/json", retrieved_at, path=raw_cache_path
        )
        raw_response_ref = f"sha256:{response_sha256}"
        stored_content_sha256 = content_sha256 or response_sha256

        conn.execute(
            """
            INSERT INTO ulif_dictua_entries
                (normalized_query, homonym_index, canonical_headword, grammatical_label,
                 sense_gloss, content_sha256, register_position, homonym_checked,
                 raw_response_ref, retrieved_at, response_sha256, parser_version, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(normalized_query, homonym_index) DO UPDATE SET
                canonical_headword = excluded.canonical_headword,
                grammatical_label = excluded.grammatical_label,
                sense_gloss = excluded.sense_gloss,
                content_sha256 = excluded.content_sha256,
                register_position = excluded.register_position,
                homonym_checked = excluded.homonym_checked,
                raw_response_ref = excluded.raw_response_ref,
                retrieved_at = excluded.retrieved_at,
                response_sha256 = excluded.response_sha256,
                parser_version = excluded.parser_version,
                status = excluded.status
            """,
            (
                normalized,
                homonym_index,
                canonical_headword,
                grammatical_label,
                sense_gloss,
                stored_content_sha256,
                register_position,
                homonym_checked,
                raw_response_ref,
                retrieved_at,
                response_sha256,
                parser_version,
                status,
            ),
        )
        entry = conn.execute(
            """
            SELECT * FROM ulif_dictua_entries
            WHERE normalized_query = ? AND homonym_index = ?
            """,
            (normalized, homonym_index),
        ).fetchone()
        assert entry is not None
        existing_kinds: set[str] = set()
        if original_entry is None:
            conn.execute("DELETE FROM ulif_dictua_sections WHERE entry_id = ?", (entry["id"],))
        else:
            existing_kinds = {
                row["kind"]
                for row in conn.execute(
                    "SELECT DISTINCT kind FROM ulif_dictua_sections WHERE entry_id = ?", (original_entry["id"],)
                )
            }
        if status in {"ok", "parse_error", "site_has_no_table"}:
            for kind in ULIF_DICTUA_SECTION_KINDS:
                if kind in existing_kinds:
                    continue
                for source_order, original in enumerate(_ulif_dictua_payloads(sections.get(kind))):
                    payload = dict(original)
                    payload.setdefault("source_order", source_order)
                    payload.setdefault("sense_or_group_id", f"{kind}:{source_order + 1}")
                    raw_ref = raw_refs.get(kind)
                    if raw_ref:
                        payload.setdefault("raw_response_ref", raw_ref)
                    conn.execute(
                        """
                        INSERT INTO ulif_dictua_sections
                            (entry_id, kind, source_order, sense_or_group_id, payload_json)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            entry["id"],
                            kind,
                            source_order,
                            str(payload["sense_or_group_id"]),
                            json.dumps(payload, ensure_ascii=False, sort_keys=True),
                        ),
                    )
        if owns_conn:
            conn.commit()
        return _materialize_ulif_dictua_entry(conn, entry)
    finally:
        conn.row_factory = prior_factory
        if owns_conn:
            conn.close()


def extract_ulif_dictua_snapshot(
    db_path: str | Path,
) -> tuple[list[tuple], list[tuple], list[tuple]]:
    """Read cache rows for an atomic sources.db rebuild, tolerating legacy DBs."""
    path = Path(db_path)
    if not path.exists():
        return [], [], []
    conn: sqlite3.Connection | None = None
    try:
        conn = _open_conn(path, read_only=True)
        raw_rows: list[tuple] = []  # Cache is independent of the sources.db rebuild.
        columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(ulif_dictua_entries)")}
        if "homonym_index" in columns and "sense_gloss" in columns:
            entry_sql = """
            SELECT id, normalized_query, homonym_index, canonical_headword,
                   grammatical_label, sense_gloss, content_sha256, register_position,
                   homonym_checked, raw_response_ref, retrieved_at, response_sha256,
                   parser_version, status
            FROM ulif_dictua_entries
            ORDER BY id
            """
        elif "homonym_index" in columns:
            entry_sql = """
            SELECT id, normalized_query, homonym_index, canonical_headword,
                   grammatical_label, content_sha256, register_position, homonym_checked,
                   raw_response_ref, retrieved_at, response_sha256, parser_version, status
            FROM ulif_dictua_entries
            ORDER BY id
            """
        else:
            entry_sql = """
            SELECT id, normalized_query, 1, canonical_headword,
                   '', response_sha256, '', 0,
                   raw_response_ref, retrieved_at, response_sha256, parser_version, status
            FROM ulif_dictua_entries
            ORDER BY id
            """
        entry_rows = list(conn.execute(entry_sql))
        section_rows = list(conn.execute(
            """
            SELECT id, entry_id, kind, source_order, sense_or_group_id, payload_json
            FROM ulif_dictua_sections
            ORDER BY id
            """
        ))
        return raw_rows, entry_rows, section_rows
    except sqlite3.Error:
        return [], [], []
    finally:
        if conn is not None:
            conn.close()


def restore_ulif_dictua_snapshot(
    conn: sqlite3.Connection,
    raw_rows: list[tuple],
    entry_rows: list[tuple],
    section_rows: list[tuple],
) -> None:
    """Restore parsed rows after verifying their independently stored raw refs."""
    ensure_ulif_dictua_schema(conn)
    source_path = Path(conn.execute("PRAGMA database_list").fetchone()[2])
    raw_cache_path = ulif_raw_cache.cache_path(source_path)
    for sha, body, content_type, stored_at in raw_rows:
        ulif_raw_cache.put(sha, body, content_type, stored_at, path=raw_cache_path)
    for entry in entry_rows:
        # The raw reference precedes the retrieved_at column in every supported width.
        ref = str(entry[-5])
        if ref and ulif_raw_cache.resolve_ref(ref, path=raw_cache_path) is None:
            raise ValueError(f"Missing ULIF raw response: {ref}")
    if entry_rows:
        width = len(entry_rows[0])
        if width == 14:
            conn.executemany(
                """
                INSERT OR IGNORE INTO ulif_dictua_entries
                    (id, normalized_query, homonym_index, canonical_headword,
                     grammatical_label, sense_gloss, content_sha256, register_position,
                     homonym_checked, raw_response_ref, retrieved_at, response_sha256,
                     parser_version, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                entry_rows,
            )
        elif width == 13:
            conn.executemany(
                """
                INSERT OR IGNORE INTO ulif_dictua_entries
                    (id, normalized_query, homonym_index, canonical_headword,
                     grammatical_label, content_sha256, register_position, homonym_checked,
                     raw_response_ref, retrieved_at, response_sha256, parser_version, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                entry_rows,
            )
        elif width == 8:
            # Snapshots taken before the homonym key existed.
            conn.executemany(
                """
                INSERT OR IGNORE INTO ulif_dictua_entries
                    (id, normalized_query, homonym_index, canonical_headword,
                     grammatical_label, content_sha256, register_position, homonym_checked,
                     raw_response_ref, retrieved_at, response_sha256, parser_version, status)
                VALUES (?, ?, 1, ?, '', '', '', 0, ?, ?, ?, ?, ?)
                """,
                entry_rows,
            )
        else:
            raise ValueError(f"Unsupported DictUA entry snapshot width: {width}")
    if section_rows:
        conn.executemany(
            """
            INSERT OR IGNORE INTO ulif_dictua_sections
                (id, entry_id, kind, source_order, sense_or_group_id, payload_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            section_rows,
        )


def search_ulif_dictua_sections(
    word: str,
    kind: str,
    *,
    limit: int = 20,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Return structured DictUA relation results, one record per homonym.

    A spelling stored as several entries used to come back empty: the single
    getter reports ``status="ambiguous"`` and this function treated that as a
    miss. Each entry with status ``ok`` and a non-empty ``kind`` section is
    returned in ``homonym_index`` order, up to ``limit``. The nested group
    payload stays on the record.
    """
    if kind not in ULIF_DICTUA_SECTION_KINDS or limit < 1:
        return []
    matches: list[dict] = []
    for record in get_ulif_dictua_entries(word, db_path=db_path):
        sections = record.get("sections")
        if (
            record.get("status") != "ok"
            or not isinstance(sections, dict)
            or not sections.get(kind)
        ):
            continue
        record["matched_section"] = kind
        matches.append(record)
        if len(matches) >= limit:
            break
    return matches


# ── Local ULIF copy: the only answer path of the Sources ULIF tools ---------

_ULIF_APOSTROPHES = str.maketrans({"’": "'", "ʼ": "'", "`": "'"})
#: Inflected-form owners listed for a non-headword query.
_ULIF_FORM_OWNER_LIMIT = 20


def ulif_lookup_key(word: str) -> str:
    """Return the register key of *word*: unstressed, ASCII apostrophe, casefolded.

    The DictUA walk stores every checked headword under this shape, so a
    stress-marked or typographic-apostrophe query reaches the same entry.
    """
    return normalize_ulif_dictua_query(word.replace("́", "").translate(_ULIF_APOSTROPHES))


_ULIF_LOCAL_COPY_TABLES = ("ulif_dictua_entries", "ulif_dictua_sections", "ulif_forms", "ulif_forms_failures")


def ulif_local_copy(conn: sqlite3.Connection) -> dict[str, Any]:
    """Return the local-copy receipt, independent of any caller mutations."""
    identity = _reader_metadata(conn, "ulif_local_copy", lambda: _read_ulif_local_copy(conn))
    return deepcopy(identity)


def _read_ulif_local_copy(conn: Any) -> dict[str, Any]:
    """Identity of the local DictUA copy, from the forms build receipt.

    ``complete`` is true only when every table of the copy is present, the
    entries table has its register flag, and the receipt is a finished build of
    the current parser with a source fingerprint. Only then is a miss a
    statement about ULIF itself.
    """
    missing = [name for name in (*_ULIF_LOCAL_COPY_TABLES, "ulif_forms_build") if not _ulif_table_exists(conn, name)]
    if missing:
        return {"state": "missing_table", "missing_tables": missing, "complete": False}
    if "homonym_checked" not in _ulif_entry_columns(conn):
        return {"state": "unmigrated_entries", "complete": False}
    row = conn.execute("SELECT * FROM ulif_forms_build WHERE id = 1").fetchone()
    if row is None:
        return {"state": "unbuilt", "complete": False}
    columns = row.keys()
    identity = {
        key: row[key]
        for key in (
            "state", "parser_version", "started_at", "finished_at", "source_fingerprint",
            "total_entries", "entries_done", "entries_failed", "total_forms",
        )
        if key in columns
    }
    identity["complete"] = (
        identity.get("state") == "complete"
        and identity.get("parser_version") == ULIF_FORMS_PARSER_VERSION
        and bool(identity.get("source_fingerprint"))
    )
    return identity


def _ulif_forms_build_failure(conn: sqlite3.Connection, entry_id: int) -> dict | None:
    if not _ulif_table_exists(conn, "ulif_forms_failures"):
        return None
    row = conn.execute(
        "SELECT reason, locator FROM ulif_forms_failures WHERE entry_id = ?", (entry_id,)
    ).fetchone()
    return {"reason": row["reason"], "locator": row["locator"]} if row is not None else None


def _ulif_lookup_status(status: str, forms_failure: dict | None) -> str:
    # Older builds recorded confirmed empty articles in the forms receipt.
    if status == "parse_error" and (forms_failure or {}).get("reason") != "empty_visible_article":
        return "not_read"
    return status


def _ulif_form_owners(conn: sqlite3.Connection, word: str) -> list[dict]:
    """Checked headwords that list *word* as one of their forms."""
    if not _ulif_table_exists(conn, "ulif_forms"):
        return []
    cleaned = " ".join(word.replace("́", "").translate(_ULIF_APOSTROPHES).split())
    for candidate in dict.fromkeys((cleaned, cleaned.lower(), cleaned.title())):
        rows = conn.execute(
            """SELECT DISTINCT e.id, e.canonical_headword, e.homonym_index, e.grammatical_label
               FROM ulif_forms AS f JOIN ulif_dictua_entries AS e ON e.id = f.entry_id
               WHERE f.form_unstressed = ? AND e.homonym_checked = 1
               ORDER BY e.id LIMIT ?""",
            (candidate, _ULIF_FORM_OWNER_LIMIT),
        ).fetchall()
        if rows:
            return [
                {
                    "entry_id": row["id"],
                    "canonical_headword": row["canonical_headword"],
                    "homonym_index": row["homonym_index"],
                    "grammatical_label": row["grammatical_label"],
                }
                for row in rows
            ]
    return []


def _ulif_source_fields() -> dict[str, str]:
    return {
        "source_id": ULIF_DICTUA_SOURCE_ID,
        "official_url": ULIF_DICTUA_OFFICIAL_URL,
        "attribution_label": ULIF_DICTUA_ATTRIBUTION_LABEL,
    }


def read_ulif_local_copy(*, db_path: str | Path | None = None) -> dict[str, Any]:
    """Return the copy receipt from the read-only Sources reader."""
    with _ulif_lookup(db_path) as (_, local_copy):
        return local_copy


def query_ulif_local(
    word: str,
    sections: tuple[str, ...] | list[str] = ULIF_DICTUA_SECTION_KINDS,
    *,
    db_path: str | Path | None = None,
) -> dict:
    """Answer a ULIF lookup from the local DictUA copy only; never the network.

    Only register rows from the walk (``homonym_checked = 1``) count. A hit is
    the stored entry with the requested sections, and ``ambiguous`` lists its
    homonyms. A recorded unread page returns ``not_read``; an empty article
    known from the register returns ``site_has_no_table``. A miss is
    authoritative only when the forms build receipt is complete.
    """
    requested = tuple(dict.fromkeys(sections))
    unknown = set(requested) - set(ULIF_DICTUA_SECTION_KINDS)
    if unknown:
        raise ValueError(f"Unknown ULIF sections: {', '.join(sorted(unknown))}")
    key = ulif_lookup_key(word)
    base = {"word": word, "normalized_query": key, **_ulif_source_fields()}
    with _ulif_lookup(db_path) as (conn, local_copy):
        if conn is None:
            return {**base, "status": "unavailable", "reason": "sources_db_missing", "sections": {}}
        # An un-migrated table has no homonym_checked column and therefore no register rows.
        checked = "homonym_checked" in _ulif_entry_columns(conn) if key else False
        cached = _load_ulif_dictua_rows(conn, key) if key else []
        rows = [row for row in cached if row["homonym_checked"] == 1] if checked else []
        if len(rows) > 1:
            entries = []
            for row in rows:
                identity = _ulif_entry_identity(row)
                failure = _ulif_forms_build_failure(conn, row["id"])
                identity["status"] = _ulif_lookup_status(row["status"], failure)
                identity["forms_build_failure"] = failure
                entries.append(identity)
            return {**base, "status": "ambiguous", "entries": entries, "local_copy": local_copy}
        if rows:
            failure = _ulif_forms_build_failure(conn, rows[0]["id"])
            if _ulif_lookup_status(rows[0]["status"], failure) != "not_read":
                entry = _materialize_ulif_dictua_entry(conn, rows[0])
                entry["sections"] = {kind: entry["sections"][kind] for kind in requested if kind in entry["sections"]}
                entry["forms_build_failure"] = failure
                entry["local_copy"] = local_copy
                return entry
        if any(row["status"] == "parse_error" for row in cached):
            return {
                **base,
                "status": "not_read",
                "reason": "article_unread",
                "sections": {},
                "local_copy": local_copy,
            }
        if not local_copy["complete"]:
            return {
                **base, "status": "unavailable", "reason": "local_copy_incomplete",
                "sections": {}, "local_copy": local_copy,
            }
        return {
            **base,
            "status": "not_found",
            "authoritative": True,
            "sections": {},
            "forms_build_failure": None,
            "inflected_form_of": _ulif_form_owners(conn, word) if key else [],
            "local_copy": local_copy,
        }


#: Max wait (ms) for SQLite to acquire a shared read lock when another
#: process holds it (e.g. a concurrent `build_sources_db.py` ingest
#: during #1188 Diasporiana that rebuilt `literary_texts` FTS5 indices
#: while a wiki compile was reading — see 2026-04-18 smoke-test race).
_SQLITE_BUSY_TIMEOUT_MS = 30_000

#: Retry wrapper for `_fts_search` — on `sqlite3.OperationalError`
#: (typically "database is locked"), wait this many seconds and try
#: once more. Two retries total (≈4.5s max extra wait). If it still
#: fails, callers get a loud empty-with-exception instead of silent [].
_FTS_RETRY_DELAYS_S: tuple[float, ...] = (0.5, 4.0)
_CORPORA = (
    "textbook_sections",
    "modern_literary",
    "archaic_literary",
    "external",
    "wikipedia",
    "ukrainian_wiki",
)
_PRIOR_KEY_BY_CORPUS = {
    "textbook_sections": "textbook",
    "modern_literary": "modern_literary",
    "archaic_literary": "archaic_literary",
    "external": "external",
    "wikipedia": "wikipedia",
    "ukrainian_wiki": "ukrainian_wiki",
}
RRF_K = 60


def _load_track_priors() -> dict[str, dict[str, float]]:
    if not TRACK_PRIORS_PATH.exists():
        return {}
    data = yaml.safe_load(TRACK_PRIORS_PATH.read_text(encoding="utf-8")) or {}
    return {
        str(track): {str(corpus): float(weight) for corpus, weight in priors.items()}
        for track, priors in data.items()
        if isinstance(priors, dict)
    }


_TRACK_PRIORS = _load_track_priors()


def _read_db_path(*, allow_missing_override: bool = False) -> Path:
    """Resolve the database used by lookups, including sparse worktrees."""
    from lu_machinery.storage.topology import (
        ENV_SOURCES_DB,
        STORE_FILES,
        ActiveDatabaseNetworkError,
        StoreRefusal,
        is_network_filesystem_path,
        resolve_store,
        unavailable_store_path,
    )

    override = globals().get("SOURCES_DB_PATH")
    if override is not None and not isinstance(override, _CompatSourcesPath):
        override_path = Path(override)
        if not (
            override_path.name == STORE_FILES["sources"][0]
            and override_path.parent.name == "data"
            and override_path.parent.parent == PROJECT_ROOT
        ):
            return override_path.resolve()

    resolved = resolve_store("sources", PROJECT_ROOT)
    if isinstance(resolved, StoreRefusal):
        if resolved.reason.startswith("locality_"):
            raise ActiveDatabaseNetworkError(
                "Active sources.db must remain on local storage; "
                f"refused network path ({resolved.reason}). Use repository store."
            )
        if resolved.reason == "store_missing":
            env_override = os.environ.get(ENV_SOURCES_DB)
            if env_override:
                candidate = Path(env_override).expanduser()
                if is_network_filesystem_path(candidate):
                    raise ActiveDatabaseNetworkError(
                        "Active sources.db must remain on local storage; "
                        f"refused network path ({candidate}). Use repository store."
                    )
                return candidate.resolve() if allow_missing_override else candidate
            return unavailable_store_path("sources")
        raise FileNotFoundError(f"Sources database unavailable ({resolved.reason})")
    return resolved.path


# ``None`` keeps the default factory: a serialized reader or a plain writer.
# The Sources MCP server installs a subclass that also reports database errors
# the helpers below swallow (#11115).
_connection_factory: type[sqlite3.Connection] | None = None
_thread_connection_factory: type[SQLiteConnection] | None = None
_sources_missing_observer: Callable[[], None] | None = None
_vesum_failure_observer: Callable[[OSError | sqlite3.Error], None] | None = None


def set_connection_factory(
    factory: type[sqlite3.Connection] | None,
    *,
    thread_factory: type[SQLiteConnection] | None = None,
    observe_sources_missing: Callable[[], None] | None = None,
    observe_vesum_failure: Callable[[OSError | sqlite3.Error], None] | None = None,
) -> None:
    """Use ``factory`` for later Sources connections (``None``: unobserved)."""
    global _connection_factory, _thread_connection_factory, _sources_missing_observer, _vesum_failure_observer
    _connection_factory = factory
    _thread_connection_factory = thread_factory
    _sources_missing_observer = observe_sources_missing
    _vesum_failure_observer = observe_vesum_failure


def observe_vesum_read_failure(exc: OSError | sqlite3.Error) -> None:
    """Report VESUM failures that the cursor observer cannot see, including open errors."""
    if _vesum_failure_observer is not None:
        _vesum_failure_observer(exc)


def _open_writer_conn(db_path: Path, options: dict[str, Any]) -> sqlite3.Connection:
    """Writable connection (schema create / migrate): never a shared reader.

    Allowlisted in tests/test_sources_db_hardening.py; ``_open_conn`` is not.
    """
    return sqlite3.connect(str(db_path), check_same_thread=False, **options)


_READER_CACHE_ATTR = "_sources_db_reader_cache"
_READER_CACHE_LOCK_ATTR = "_sources_db_reader_cache_lock"
_thread_readers = threading.local()
_reader_epoch = 0
_generation_cache_lock = threading.Lock()
_generation_cache: dict[tuple[Path, int, int], tuple[Any, dict[str, Any]]] = {}


def _is_readonly_generation(path: Path, mode: int) -> bool:
    return path.parent.name == GENERATIONS_DIRNAME and mode & 0o222 == 0


def _generation_metadata(path: Path, inode: int, mtime_ns: int) -> tuple[Any, dict[str, Any]]:
    key = (path, inode, mtime_ns)
    with _generation_cache_lock:
        value = _generation_cache.pop(key, None)
        if value is None:
            value = (threading.RLock(), {})
        _generation_cache[key] = value
        if len(_generation_cache) > 8:
            del _generation_cache[next(iter(_generation_cache))]
        return value


def invalidate_thread_readers() -> None:
    """Make the next lookup reopen its own reader after a failed MCP attempt."""
    global _reader_epoch
    with _generation_cache_lock:
        _reader_epoch += 1
        _generation_cache.clear()


class CachedReaderConnection(SerializedConnection):
    """Read-only SQLite connection carrying its own per-reader metadata cache.

    Pass as ``factory=CachedReaderConnection`` to ``open_readonly(...)`` when an
    owned read-only snapshot (such as ``Sources._db()``) opts into the
    reader-owned cache without caching arbitrary supplied connections.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        setattr(self, _READER_CACHE_ATTR, {})
        setattr(self, _READER_CACHE_LOCK_ATTR, threading.Lock())


def _open_conn(db_path: Path, *, read_only: bool = False, thread_bound: bool = False) -> sqlite3.Connection:
    if read_only:
        # Only thread-owned readers may use CPython's statement cache (#11217).
        conn = open_readonly(
            db_path,
            check_same_thread=thread_bound,
            factory=(cast(Any, _thread_connection_factory) or _ThreadReaderConnection) if thread_bound
            else (_connection_factory or CachedReaderConnection),
        )
    else:
        refuse_writable_corpus_database(db_path, factory="scripts/wiki/sources_db.py")
        options: dict[str, Any] = {} if _connection_factory is None else {"factory": _connection_factory}
        conn = _open_writer_conn(db_path, options)
        # The store writer lock closes it before release if its owner has not.
        track_connection(db_path, conn)
    conn.row_factory = sqlite3.Row
    # Concurrent readers must wait for a concurrent writer rather
    # than silently returning empty rowsets — see §race-condition
    # comment on `_SQLITE_BUSY_TIMEOUT_MS` above.
    conn.execute(f"PRAGMA busy_timeout = {_SQLITE_BUSY_TIMEOUT_MS}")
    # SQLite's default page cache (2 MB) stays: every worker thread owns a reader, and a
    # larger one is private memory per thread for pages the system already caches
    # (agentic-machinery/machinery#3475).
    # Published generations use atomic replacement. Mutable files can be
    # truncated in place, which makes mapped pages unsafe to read.
    if thread_bound and _is_readonly_generation(db_path, db_path.stat().st_mode):
        conn.execute("PRAGMA mmap_size = 2147483648")
    if read_only and getattr(conn, _READER_CACHE_ATTR, None) is None:
        try:
            setattr(conn, _READER_CACHE_ATTR, {})
            setattr(conn, _READER_CACHE_LOCK_ATTR, threading.Lock())
        except AttributeError:
            pass
    return conn


class _ThreadReaderConnection(CachedReaderConnection):
    """The library's read-only reader factory with thread affinity enabled."""

    generation_metadata: tuple[Any, dict[str, Any]]
    generation_path: Path
    generation_version: int
    sealed_generation: bool


def _thread_reader(path: Path, *, slot: str | None = None) -> _ThreadReaderConnection:
    path = path.resolve()
    stat = path.stat()
    if not stat.st_size:
        raise FileNotFoundError("Sources database is empty")
    identity = (path, stat.st_ino, stat.st_mtime_ns)
    epoch = _reader_epoch
    if getattr(_thread_readers, "epoch", None) != epoch:
        _thread_readers.epoch = epoch
        _thread_readers.connections = {}
    connections: dict[str | Path, tuple[tuple[Path, int, int], _ThreadReaderConnection]] = _thread_readers.connections
    key = slot or path
    entry = connections.pop(key, None)
    published = _is_readonly_generation(path, stat.st_mode)
    if entry is None or entry[0] != identity:
        conn = cast(_ThreadReaderConnection, _open_conn(path, read_only=True, thread_bound=True))
        conn.generation_path = path
        if published:
            conn.generation_metadata = _generation_metadata(*identity)
        entry = (identity, conn)
    conn = entry[1]
    conn.sealed_generation = published
    if not published:
        # A writer in WAL mode may change the database without touching its
        # main file. Use SQLite's change counter for explicitly supplied files.
        version = conn.execute("PRAGMA data_version").fetchone()[0]
        if getattr(conn, "generation_version", None) != version:
            conn.generation_version = version
            conn.generation_metadata = threading.RLock(), {}
    connections[key] = entry
    if len(connections) > 3:
        del connections[next(iter(connections))]
    return conn


def _get_conn() -> sqlite3.Connection:
    """The request's connection, a pinned generation's reader, or the cached reader."""
    override = _active_connection.get()
    if override is not None:
        return override
    try:
        pin = reader_pin()
        if pin is None:
            return _cached_reader()
        with pin.lock:
            if pin.generation is not None and pin.generation.parent.name == GENERATIONS_DIRNAME:
                return _thread_reader(pin.generation, slot="sources")
            reader = pin.readers.get(__name__)
            if reader is None:
                reader = _cached_reader()
                path = getattr(reader, "generation_path", None)
                if path is None:
                    path = Path(reader.execute("PRAGMA database_list").fetchone()[2])
                if pin.generation is None:
                    pin.generation = path
                elif path != pin.generation:
                    # The cache moved after another reader fixed this request's generation.
                    reader = _open_conn(pin.generation, read_only=True)
                if path.parent.name != GENERATIONS_DIRNAME:
                    pin.readers[__name__] = reader
            return reader
    except FileNotFoundError:
        if _sources_missing_observer is not None:
            _sources_missing_observer()
        raise


def _cached_reader() -> SQLiteConnection:
    """Reuse the cached reader until the selector's target, inode or mtime changes."""
    global _conn, _conn_state
    if _conn is None:
        path = _read_db_path()
        if path.parent.name == GENERATIONS_DIRNAME:
            return cast(SQLiteConnection, _thread_reader(path, slot="sources"))
    with _conn_lock:
        if _conn is not None and _conn_state is not None and _conn_state[0] is not _conn:
            # The MCP self-healer replaced the cached connection directly.
            try:
                path = _read_db_path()
                stat = path.stat()
                _conn_state = (_conn, path, (stat.st_ino, stat.st_mtime_ns, stat.st_size))
            except OSError:
                _conn_state = (_conn, _conn_state[1], _conn_state[2])
        else:
            if _conn is not None and _conn_state is not None and _conn_state[1].parent.name == GENERATIONS_DIRNAME:
                # The cached reader holds a generation: re-resolve the selector on
                # every request. After a publication, calls already running keep
                # their reference to the old connection and its whole generation;
                # dropping the cache's reference closes it once the last one ends.
                reopen_path = _read_db_path()
                if reopen_path != _conn_state[1]:
                    fresh = _open_conn(reopen_path, read_only=True)
                    stat = reopen_path.stat()
                    _conn = fresh
                    _conn_state = (fresh, reopen_path, (stat.st_ino, stat.st_mtime_ns, stat.st_size))
            # Stat the current connection path if open, else resolve via _read_db_path.
            path = _conn_state[1] if (_conn is not None and _conn_state is not None) else _read_db_path()
            try:
                if not path.is_file() or not (stat := path.stat()).st_size:
                    raise FileNotFoundError(
                        f"Sources database not found at {path}. Run: .venv/bin/python scripts/wiki/build_sources_db.py"
                    )
            except OSError:
                if _conn is None:
                    raise
                # A missing path does not invalidate an already open reader.
            else:
                identity = (stat.st_ino, stat.st_mtime_ns, stat.st_size)
                if _conn is None or _conn_state is None:
                    fresh = _open_conn(path, read_only=True)
                    _conn = fresh
                    _conn_state = (fresh, path, identity)
                else:
                    old_identity = _conn_state[2]
                    # Reopen when the file was replaced on disk (inode or mtime changed).
                    # A file truncated in-place with the same inode is a damaged connection,
                    # not a replaced database; keep the held connection so self-heal triggers.
                    file_replaced = (
                        stat.st_ino != old_identity[0]
                        or (stat.st_mtime_ns != old_identity[1] and stat.st_size >= old_identity[2])
                    )
                    if file_replaced:
                        reopen_path = _read_db_path()
                        if reopen_path.parent.name == GENERATIONS_DIRNAME:
                            reader = _thread_reader(reopen_path, slot="sources")
                            _conn = _conn_state = None
                            return cast(SQLiteConnection, reader)
                        fresh = _open_conn(reopen_path, read_only=True)
                        _conn = fresh
                        _conn_state = (fresh, reopen_path, identity)
        conn = _conn
    return conn


def reader_cache_version(conn: Any) -> tuple[Any, ...] | None:
    """Return a version key for a managed read-only *conn*, or None to bypass caching.

    Only read-only readers carrying per-reader cache slots — opened through
    ``_open_conn(..., read_only=True)`` or ``open_readonly(..., factory=CachedReaderConnection)`` —
    participate in caching. Arbitrary supplied connections (plain
    ``sqlite3.Connection``, generic ``using_connection()`` handles, in-memory
    databases) have no reader cache attached and bypass caching cleanly,
    avoiding ``id(conn)`` reuse hazards.
    """
    if getattr(conn, _READER_CACHE_ATTR, None) is None:
        return None
    try:
        data_version_row = conn.execute("PRAGMA data_version").fetchone()
        schema_version_row = conn.execute("PRAGMA schema_version").fetchone()
    except (sqlite3.Error, AttributeError, TypeError):
        return None
    data_version = data_version_row[0] if data_version_row is not None else None
    schema_version = schema_version_row[0] if schema_version_row is not None else None
    total_changes = getattr(conn, "total_changes", None)
    return (data_version, schema_version, total_changes)


def reader_cache_get(conn: Any, slot: str, key: tuple[Any, ...]) -> Any:
    """Return the cached value on *conn* for *slot* if *key* matches, else None."""
    cache = getattr(conn, _READER_CACHE_ATTR, None)
    lock = getattr(conn, _READER_CACHE_LOCK_ATTR, None)
    if cache is None or lock is None:
        return None
    with lock:
        entry = cache.get(slot)
        if entry is not None and entry[0] == key:
            return entry[1]
    return None


def reader_cache_set(conn: Any, slot: str, key: tuple[Any, ...], value: Any) -> None:
    """Store *value* on *conn* under single-entry *slot* keyed by *key*."""
    cache = getattr(conn, _READER_CACHE_ATTR, None)
    lock = getattr(conn, _READER_CACHE_LOCK_ATTR, None)
    if cache is None or lock is None:
        return
    with lock:
        cache[slot] = (key, value)


def _read_ulif_stress_build(conn: Any) -> dict[str, Any]:
    if not _ulif_table_exists(conn, "ulif_forms_build") or not _ulif_table_exists(conn, "ulif_forms"):
        return {"state": "missing_table"}
    row = conn.execute("SELECT * FROM ulif_forms_build WHERE id = 1").fetchone()
    return dict(row) if row is not None else {"state": "unbuilt"}


def _ulif_stress_build_on(conn: Any) -> dict[str, Any]:
    version = reader_cache_version(conn)
    if version is not None:
        cached = reader_cache_get(conn, "ulif_stress_build", version)
        if cached is not None:
            return dict(cached)
    build = _read_ulif_stress_build(conn)
    if version is not None and reader_cache_version(conn) == version:
        reader_cache_set(conn, "ulif_stress_build", version, dict(build))
    return build


def ulif_stress_build() -> dict[str, Any]:
    """Read the forms build receipt; never initialize or migrate the source DB."""
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return {"state": "unavailable"}
    return _ulif_stress_build_on(conn)


_DEFAULT_ULIF_STRESS_BUILD = ulif_stress_build


def using_default_ulif_stress_build() -> bool:
    """Return True when ``ulif_stress_build`` has not been monkeypatched."""
    return ulif_stress_build is _DEFAULT_ULIF_STRESS_BUILD


def orthoepy_rows(normalized_word: str) -> list[dict[str, Any]] | None:
    """Return orthoepy dictionary rows for *normalized_word* via ``idx_slovnyk_me_word``.

    Uses ``+dictionary_slug='orthoepy'`` so SQLite probes ``idx_slovnyk_me_word``
    instead of scanning all orthoepy rows through ``idx_slovnyk_me_dict``.
    Returns None when the database or table is unavailable.
    """
    query = (
        "SELECT id,word,normalized_word,dictionary_label,title,text,source_url "
        "FROM slovnyk_me_entries "
        "WHERE +dictionary_slug='orthoepy' AND normalized_word=? COLLATE NOCASE "
        "ORDER BY id"
    )
    keys = tuple(dict.fromkeys((normalized_word, normalized_word.translate(str.maketrans("’ʼ`", "'''")))))
    try:
        conn = _get_conn()
        if len(keys) == 1:
            return [slovnyk_me.clean_stored_entry_row(dict(row)) for row in conn.execute(query, (keys[0],))]
        seen: dict[int, dict[str, Any]] = {}
        for key in keys:
            for row in conn.execute(query, (key,)):
                record = slovnyk_me.clean_stored_entry_row(dict(row))
                seen[record["id"]] = record
        return [seen[row_id] for row_id in sorted(seen)]
    except (sqlite3.Error, OSError):
        return None


@_one_generation_lookup
def ulif_stress_rows(form: str) -> list[dict[str, Any]]:
    """Indexed per-form lookup of checked entries only (#8400 rule 3).

    The complete build receipt is required so a partial rebuild cannot
    silently become stress evidence. Each returned row retains its source ids.
    """
    build = ulif_stress_build()
    if (build.get("state") != "complete"
            or build.get("parser_version") != ULIF_FORMS_PARSER_VERSION
            or not build.get("source_fingerprint")):
        return []
    # Preserve proper-name case; only try spelling variants after an exact miss.
    normalized = form.translate(str.maketrans("’ʼ`", "'''"))
    candidates = list(dict.fromkeys((normalized, normalized.lower(), normalized.title())))
    for candidate in candidates:
        rows = _get_conn().execute(
            """SELECT f.*, e.normalized_query, e.canonical_headword,
                      e.grammatical_label, e.homonym_index
               FROM ulif_forms AS f JOIN ulif_dictua_entries AS e ON e.id = f.entry_id
               WHERE f.form_unstressed = ? AND e.homonym_checked = 1
               ORDER BY f.entry_id, f.id""",
            (candidate,),
        )
        found = [dict(row) for row in rows]
        if found:
            return found
    return []


def _get_conn_for(db_path: str | Path | None = None) -> sqlite3.Connection:
    if db_path is None:
        return _get_conn()
    source_db = Path(db_path).resolve()
    if not source_db.is_file() or not source_db.stat().st_size:
        raise FileNotFoundError(
            f"Sources database not found at {source_db}. Run: .venv/bin/python scripts/wiki/build_sources_db.py"
        )
    return _open_conn(source_db, read_only=True)


def _close_if_temporary(conn: sqlite3.Connection, db_path: str | Path | None) -> None:
    if db_path is not None:
        conn.close()


def _build_fts_query(keywords: set[str], min_len: int = 3) -> str | None:
    """Build an FTS5 MATCH query. Terms are sorted so the string ignores hash seed."""
    terms = []
    for kw in sorted(keywords):
        if len(kw) < min_len:
            continue
        # Strip FTS5 special characters that break MATCH syntax
        clean = kw.replace('"', '').replace("'", '').replace('/', ' ').strip()
        if len(clean) >= min_len:
            terms.append(f'"{clean}"')
    return " OR ".join(terms) if terms else None


def _is_noise(text: str) -> bool:
    """Detect chunks that are noise — no citable content for wiki articles.

    Catches:
    1. TOC pages — dot leaders (". . . . 154") with section numbers
    2. Publisher/metadata fragments — multiple rnk.com.ua URLs
    """
    # TOC pages: 3+ dot-leader patterns
    if text.count(". . .") >= 3:
        return True

    # Publisher/URL fragments
    return text.count("rnk.com.ua") >= 2


def _kw_score(text: str, title: str, keywords: set[str]) -> int:
    """Count keyword hits using space-padded matching.

    Returns 0 for TOC/noise chunks regardless of keyword matches.
    """
    if _is_noise(text):
        return 0
    searchable = f" {title} {text} ".lower()
    return sum(1 for w in keywords if f" {w} " in searchable)


def _table_columns(table: str, db_path: str | Path | None = None) -> set[str]:
    """Return the column names for a SQLite table."""
    conn = None
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return set()
    try:
        return set(_columns_on(conn, table))
    finally:
        _close_if_temporary(conn, db_path)


def _build_preserving_fts_query(terms: list[str] | tuple[str, ...]) -> str | None:
    """Build an FTS5 OR query without stripping apostrophes."""
    cleaned_terms: list[str] = []
    for raw in terms:
        term = str(raw or "").replace('"', " ").strip()
        if not term:
            continue
        cleaned_terms.append(f'"{term}"')
    return " OR ".join(cleaned_terms) if cleaned_terms else None


def _bucket_a_plaintext(bucket_a_phrases: list[str]) -> list[str]:
    return [phrase.strip().strip('"') for phrase in bucket_a_phrases if phrase.strip().strip('"')]


def _tokenize_normalized_text(text: str) -> set[str]:
    tokens: set[str] = set()
    for token in _normalize_text(text).replace("/", " ").replace("-", " ").split():
        cleaned = token.strip(".,;:!?\"«»()[]{}")
        if cleaned:
            tokens.add(cleaned)
    return tokens


def _normalize_text(text: str) -> str:
    from .diagnostics.retrieval_playback import normalize_text

    return normalize_text(text)


def _transcription_filter(
    conn: sqlite3.Connection, table: str, *, alias: str = "s", include_superseded: bool = False
) -> str:
    """Exclude retained historical transcriptions on migrated schemas before SQL LIMIT."""
    if include_superseded:
        return ""
    columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
    if "transcription_status" not in columns:
        return ""
    return f" AND COALESCE({alias}.transcription_status, '') != 'superseded'"


def _search_sections_fts5(
    bucket_a_phrases: list[str],
    bucket_b_keywords: set[str],
    *,
    track: str,
    max_chunk_candidates: int = 100,
    max_sections: int = 30,
    include_superseded: bool = False,
) -> list[dict]:
    """Return section and unsectioned chunk candidates from textbook FTS5 hits."""
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    terms = [*_bucket_a_plaintext(bucket_a_phrases), *sorted(bucket_b_keywords)]
    fts_query = _build_preserving_fts_query(terms)
    if not fts_query:
        return []

    # #1340 (2026-04-20): grade filter intentionally NOT applied here.
    # CEFR (L2 framework) does not map onto Ukrainian school grades
    # (L1 native staging). Grade 5 systematic phonetics is exactly
    # what an adult L2 A1 learner needs — adult metacognition makes
    # grade-5/6 explicit grammar appropriate even when grade-1/2
    # picture-driven primers are not. Dense rerank + per-track priors
    # in track_priors.yaml handle topic relevance; an a-priori grade
    # gate masks corpus coverage we explicitly want.
    # See docs/session-state/2026-04-20-plan-audit-a1a2.md for context.
    # `track` retained in signature for future soft-prior use; do NOT
    # re-add a hard `grade IN (...)` filter without an empirical
    # diagnostic showing dense rerank cannot handle the topic.
    _ = track  # keep parameter live for downstream callers

    status_filter = _transcription_filter(conn, "textbooks", include_superseded=include_superseded)
    rows = conn.execute(
        f"""
        SELECT
            s.id,
            s.chunk_id,
            s.title,
            s.text,
            s.source_file,
            s.grade,
            s.author,
            s.parent_section_id,
            bm25(textbooks_fts, 5.0, 1.0) AS rank
        FROM textbooks_fts
        JOIN textbooks s ON s.id = textbooks_fts.rowid
        WHERE textbooks_fts MATCH ? {status_filter}
        ORDER BY rank, s.id
        LIMIT ?
        """,
        (fts_query, max_chunk_candidates),
    ).fetchall()

    if not rows:
        return []

    bucket_a_plain = [_normalize_text(phrase) for phrase in _bucket_a_plaintext(bucket_a_phrases)]
    normalized_bucket_b = {_normalize_text(keyword) for keyword in bucket_b_keywords}

    by_section: dict[int, dict] = defaultdict(lambda: {
        "bucket_a_hits": 0,
        "bucket_b_hits": 0,
        "best_rank": float("inf"),
        "matched_chunk_ids": [],
    })
    by_chunk: dict[str, dict] = {}
    chunk_rows: dict[str, sqlite3.Row] = {}

    for row in rows:
        text = str(row["text"] or "")
        title = str(row["title"] or "")
        searchable = _normalize_text(f"{title}\n{text}")
        tokens = _tokenize_normalized_text(searchable)

        bucket_a_hit = any(phrase in searchable for phrase in bucket_a_plain)
        bucket_b_hit = bool(tokens & normalized_bucket_b)
        if not bucket_a_hit and not bucket_b_hit:
            continue

        if row["parent_section_id"] is None:
            chunk_id = str(row["chunk_id"])
            aggregated = by_chunk.setdefault(chunk_id, {
                "bucket_a_hits": 0,
                "bucket_b_hits": 0,
                "best_rank": float("inf"),
                "matched_chunk_ids": [],
            })
            chunk_rows[chunk_id] = row
        else:
            section_id = int(row["parent_section_id"])
            aggregated = by_section[section_id]
        aggregated["bucket_a_hits"] += int(bucket_a_hit)
        aggregated["bucket_b_hits"] += int(bucket_b_hit)
        aggregated["best_rank"] = min(float(row["rank"] or 0.0), aggregated["best_rank"])
        aggregated["matched_chunk_ids"].append(str(row["chunk_id"]))

    if not by_section and not by_chunk:
        return []

    ranked_candidates = sorted(
        [
            {
                "kind": "section",
                "candidate_id": section_id,
                "bucket_a_hits": data["bucket_a_hits"],
                "bucket_b_hits": data["bucket_b_hits"],
                "section_score": (data["bucket_a_hits"] * 3) + data["bucket_b_hits"],
                "best_rank": data["best_rank"],
                "matched_chunk_ids": data["matched_chunk_ids"],
            }
            for section_id, data in by_section.items()
        ]
        + [
            {
                "kind": "chunk",
                "candidate_id": chunk_id,
                "bucket_a_hits": data["bucket_a_hits"],
                "bucket_b_hits": data["bucket_b_hits"],
                "section_score": (data["bucket_a_hits"] * 3) + data["bucket_b_hits"],
                "best_rank": data["best_rank"],
                "matched_chunk_ids": data["matched_chunk_ids"],
            }
            for chunk_id, data in by_chunk.items()
        ],
        key=lambda row: (
            -int(row["section_score"]),
            float(row["best_rank"]),
            (0, int(row["candidate_id"]))
            if row["kind"] == "section"
            else (1, str(row["candidate_id"])),
        ),
    )
    selected_candidates = ranked_candidates[:max_sections]
    if by_section and not any(row["kind"] == "section" for row in selected_candidates):
        selected_candidates[-1:] = [next(row for row in ranked_candidates if row["kind"] == "section")]
        selected_candidates.sort(
            key=lambda row: (
                -int(row["section_score"]),
                float(row["best_rank"]),
                (0, int(row["candidate_id"]))
                if row["kind"] == "section"
                else (1, str(row["candidate_id"])),
            ),
        )

    section_ids = [
        int(row["candidate_id"])
        for row in selected_candidates
        if row["kind"] == "section"
    ]
    section_meta: dict[int, dict] = {}
    if section_ids:
        placeholders = ",".join("?" * len(section_ids))
        section_rows = conn.execute(
            f"""
            SELECT
                section_id,
                source_file,
                grade,
                section_title,
                section_number,
                page_start,
                page_end,
                chunk_count,
                full_text
            FROM textbook_sections
            WHERE section_id IN ({placeholders})
            {_transcription_filter(conn, "textbook_sections", alias="textbook_sections", include_superseded=include_superseded)}
            """,
            tuple(section_ids),
        ).fetchall()
        section_meta = {int(row["section_id"]): dict(row) for row in section_rows}

    results: list[dict] = []
    for ranked in selected_candidates:
        if ranked["kind"] == "chunk":
            row = chunk_rows[str(ranked["candidate_id"])]
            chunk_id = str(row["chunk_id"])
            text = str(row["text"] or "")
            results.append({
                **dict(row),
                **{key: value for key, value in ranked.items() if key not in {"kind", "candidate_id"}},
                "full_text": text,
                "fts_score": float(ranked["best_rank"]),
                "unit_key": f"textbook_sections:{chunk_id}",
                "corpus": "textbook_sections",
                "parent_key": str(row["source_file"] or ""),
                "source_type": "textbook",
            })
            continue

        meta = section_meta.get(int(ranked["candidate_id"]))
        if not meta:
            continue
        results.append({
            **meta,
            **{key: value for key, value in ranked.items() if key not in {"kind", "candidate_id"}},
            "section_id": int(ranked["candidate_id"]),
            "text": meta["full_text"],
            "chunk_id": f"S{ranked['candidate_id']}",
            "corpus": "textbook_sections",
            # Do NOT set "unit_key" here — the dispatcher computes it
            # downstream without the "S" prefix to match the embedding
            # manifest's seeded keys (`textbook_sections:{id}`). Setting
            # it here with the S-prefix would shadow the correct value
            # and break dense rerank lookup. See #1466 regression fix.
            "title": meta["section_title"],
            "source_type": "textbook",
        })
    return results


def _build_dense_query(bucket_a_phrases: list[str], bucket_b_keywords: set[str], fallback: str) -> str:
    dense_query = " ".join(
        [*(phrase.strip().strip('"') for phrase in bucket_a_phrases), *sorted(bucket_b_keywords)]
    ).strip()
    return dense_query or str(fallback)


def _prepare_query(query: str | Path, track: str) -> tuple[list[str], set[str], str]:
    candidate_path = Path(query)
    is_path = False
    if isinstance(query, Path) or len(str(query).encode("utf-8")) <= _MAX_PATH_PROBE_BYTES:
        try:
            is_path = candidate_path.exists()
        except OSError:
            is_path = False
    if is_path:
        bucket_a_phrases, bucket_b_keywords = build_query_buckets(candidate_path, track)
        return bucket_a_phrases, bucket_b_keywords, _build_dense_query(
            bucket_a_phrases,
            bucket_b_keywords,
            candidate_path.stem.replace("-", " "),
        )

    raw_query = _normalize_text(str(query))
    bucket_a_phrases: list[str] = []
    if _is_bucket_a_query(raw_query):
        bucket_a_phrases.append(f'"{raw_query}"')
    bucket_b_keywords = _tokenize_normalized_text(raw_query)
    return bucket_a_phrases, bucket_b_keywords, _build_dense_query(
        bucket_a_phrases,
        bucket_b_keywords,
        raw_query,
    )


def _is_bucket_a_query(phrase: str) -> bool:
    words = phrase.split()
    return bool(phrase) and (len(words) >= 3 or len(phrase) >= 10)


def _corpus_prior(track: str, corpus: str) -> float:
    prior_key = _PRIOR_KEY_BY_CORPUS[corpus]
    return float(_TRACK_PRIORS.get(track, {}).get(prior_key, 1.0))


def _fts_terms(bucket_a_phrases: list[str], bucket_b_keywords: set[str]) -> list[str]:
    return [*_bucket_a_plaintext(bucket_a_phrases), *sorted(bucket_b_keywords)]


@dataclass(frozen=True)
class _RussianLiteraryExclusions:
    russian_work_ids: tuple[str, ...]
    russian_work_id_set: frozenset[str]
    mixed_ranges: tuple[tuple[str, tuple[tuple[str, str], ...]], ...]
    mixed_ranges_by_work: dict[str, tuple[tuple[str, str], ...]]


_RUSSIAN_EXCLUSIONS_CACHE: dict[tuple[str, int, int, int], _RussianLiteraryExclusions] = {}
_RUSSIAN_EXCLUSIONS_LOCK = threading.Lock()
_SQL_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _load_russian_literary_exclusions(
    path: Path | None = None,
) -> _RussianLiteraryExclusions:
    """Load and validate the tracked Russian-language literary exclusion list (#13951).

    Fails closed (raises ``RuntimeError`` / ``ValueError``) if the list is missing,
    unreadable, or structurally invalid so writer/reviewer searches never silently
    fall back to returning unfiltered Russian-language works.
    """
    resolved = (path or RUSSIAN_LANGUAGE_WORKS_PATH).resolve()
    try:
        st = resolved.stat()
    except OSError as exc:
        raise RuntimeError(
            f"Russian-language literary exclusion list is unavailable at {resolved}: {exc}"
        ) from exc

    cache_key = (str(resolved), st.st_mtime_ns, st.st_size, st.st_ino)
    with _RUSSIAN_EXCLUSIONS_LOCK:
        cached = _RUSSIAN_EXCLUSIONS_CACHE.get(cache_key)
        if cached is not None:
            return cached

    try:
        raw_text = resolved.read_text(encoding="utf-8")
        data = yaml.safe_load(raw_text)
    except (OSError, yaml.YAMLError) as exc:
        raise RuntimeError(
            f"Failed to parse Russian-language literary exclusion list {resolved}: {exc}"
        ) from exc

    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError(
            f"Invalid Russian-language literary exclusion list {resolved}: expected mapping with version == 1"
        )

    raw_russian = data.get("russian_works")
    raw_mixed = data.get("mixed_works")
    if not isinstance(raw_russian, list) or not isinstance(raw_mixed, list):
        raise ValueError(
            f"Invalid Russian-language literary exclusion list {resolved}: "
            "'russian_works' and 'mixed_works' must be lists"
        )

    russian_ids: list[str] = []
    seen_russian: set[str] = set()
    for entry in raw_russian:
        if not isinstance(entry, dict):
            raise ValueError(f"Invalid russian_works entry in {resolved}: expected mapping")
        work_id = entry.get("work_id")
        if not isinstance(work_id, str) or not work_id.strip():
            raise ValueError(f"Invalid russian_works work_id in {resolved}: {work_id!r}")
        work_id = work_id.strip()
        if work_id in seen_russian:
            raise ValueError(f"Duplicate work_id in russian_works ({resolved}): {work_id!r}")
        seen_russian.add(work_id)
        russian_ids.append(work_id)

    mixed_by_work: dict[str, tuple[tuple[str, str], ...]] = {}
    for entry in raw_mixed:
        if not isinstance(entry, dict):
            raise ValueError(f"Invalid mixed_works entry in {resolved}: expected mapping")
        work_id = entry.get("work_id")
        if not isinstance(work_id, str) or not work_id.strip():
            raise ValueError(f"Invalid mixed_works work_id in {resolved}: {work_id!r}")
        work_id = work_id.strip()
        if work_id in seen_russian:
            raise ValueError(
                f"work_id appears in both russian_works and mixed_works ({resolved}): {work_id!r}"
            )
        if work_id in mixed_by_work:
            raise ValueError(f"Duplicate work_id in mixed_works ({resolved}): {work_id!r}")
        raw_ranges = entry.get("excluded_chunk_ranges")
        if not isinstance(raw_ranges, list) or not raw_ranges:
            raise ValueError(
                f"mixed_works entry {work_id!r} in {resolved} must declare non-empty excluded_chunk_ranges"
            )
        parsed_ranges: list[tuple[str, str]] = []
        for rng in raw_ranges:
            if (
                not isinstance(rng, (list, tuple))
                or len(rng) != 2
                or not isinstance(rng[0], str)
                or not isinstance(rng[1], str)
                or not rng[0].strip()
                or not rng[1].strip()
            ):
                raise ValueError(
                    f"Invalid chunk range {rng!r} for {work_id!r} in {resolved}: expected [start, end] strings"
                )
            lo, hi = rng[0].strip(), rng[1].strip()
            if lo > hi:
                raise ValueError(
                    f"Inverted chunk range [{lo!r}, {hi!r}] for {work_id!r} in {resolved}"
                )
            parsed_ranges.append((lo, hi))
        mixed_by_work[work_id] = tuple(sorted(parsed_ranges))

    russian_sorted = tuple(sorted(russian_ids))
    mixed_sorted = tuple(sorted(mixed_by_work.items()))
    loaded = _RussianLiteraryExclusions(
        russian_work_ids=russian_sorted,
        russian_work_id_set=frozenset(russian_sorted),
        mixed_ranges=mixed_sorted,
        mixed_ranges_by_work=mixed_by_work,
    )
    with _RUSSIAN_EXCLUSIONS_LOCK:
        for stale in [k for k in _RUSSIAN_EXCLUSIONS_CACHE if k[0] == str(resolved) and k != cache_key]:
            del _RUSSIAN_EXCLUSIONS_CACHE[stale]
        _RUSSIAN_EXCLUSIONS_CACHE[cache_key] = loaded
    return loaded


def literary_russian_exclusion_sql(alias: str = "s") -> tuple[str, list[str]]:
    """SQL ``AND`` clauses and parameters dropping Russian-language ``literary_texts`` rows.

    Shared by every writer/reviewer reader of ``literary_texts`` (#13951).
    Uses ``coalesce(..., '')`` on both ``work_id`` and ``chunk_id`` so NULL values
    never trigger SQL three-valued logic drops.
    """
    if not _SQL_IDENTIFIER_RE.match(alias):
        raise ValueError(f"Invalid SQL table alias: {alias!r}")
    exclusions = _load_russian_literary_exclusions()
    clauses: list[str] = []
    params: list[str] = []
    if exclusions.russian_work_ids:
        slots = ", ".join("?" for _ in exclusions.russian_work_ids)
        clauses.append(f"AND coalesce({alias}.work_id, '') NOT IN ({slots})")
        params.extend(exclusions.russian_work_ids)
    if exclusions.mixed_ranges:
        work_clauses: list[str] = []
        for work_id, ranges in exclusions.mixed_ranges:
            range_clauses: list[str] = []
            params.append(work_id)
            for lo, hi in ranges:
                if lo == hi:
                    range_clauses.append(f"coalesce({alias}.chunk_id, '') = ?")
                    params.append(lo)
                else:
                    range_clauses.append(f"coalesce({alias}.chunk_id, '') BETWEEN ? AND ?")
                    params.extend((lo, hi))
            work_clauses.append(f"(coalesce({alias}.work_id, '') = ? AND ({' OR '.join(range_clauses)}))")
        clauses.append(f"AND NOT ({' OR '.join(work_clauses)})")
    return "\n".join(clauses), params


def is_russian_literary_row(work_id: str, chunk_id: str = "") -> bool:
    """Return True if a ``literary_texts`` row is classed as Russian-language."""
    exclusions = _load_russian_literary_exclusions()
    clean_work_id = str(work_id or "").strip()
    if not clean_work_id:
        return False
    if clean_work_id in exclusions.russian_work_id_set:
        return True
    ranges = exclusions.mixed_ranges_by_work.get(clean_work_id)
    if not ranges:
        return False
    clean_chunk_id = str(chunk_id or "").strip()
    if not clean_chunk_id:
        return False
    return any(lo <= clean_chunk_id <= hi for lo, hi in ranges)


def annotate_russian_literary_hit(
    hit: dict[str, Any],
    *,
    work_id: str | None = None,
) -> dict[str, Any]:
    """Attach Russian-language metadata when ``hit`` is a Russian literary passage.

    Non-Russian hits are returned unmodified so caller schemas stay unchanged.
    """
    resolved_work_id = str(
        work_id if work_id is not None else (hit.get("work_id") or hit.get("parent_key") or "")
    ).strip()
    resolved_chunk_id = str(hit.get("chunk_id") or "").strip()
    if is_russian_literary_row(resolved_work_id, resolved_chunk_id):
        return {
            **hit,
            "language": "ru",
            "russian_language_notice": RUSSIAN_LITERARY_NOTICE,
        }
    return hit


def _search_literary_candidates(
    bucket_a_phrases: list[str],
    bucket_b_keywords: set[str],
    *,
    corpus: str,
    candidate_k: int,
    include_russian: bool = False,
) -> list[dict]:
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    fts_query = _build_preserving_fts_query(_fts_terms(bucket_a_phrases, bucket_b_keywords))
    if not fts_query:
        return []

    periods = ("modern",) if corpus == "modern_literary" else ("middle_ukrainian", "old_east_slavic")
    placeholders = ",".join("?" * len(periods))
    excluded_sql = ""
    excluded_params: list[str] = []
    if not include_russian:
        excluded_sql, excluded_params = literary_russian_exclusion_sql("s")
    rows = conn.execute(
        f"""
        SELECT
            s.id,
            s.chunk_id,
            s.title,
            s.text,
            s.source_file,
            s.source_url,
            s.author,
            s.work,
            s.work_id,
            s.language_period,
            bm25(literary_fts, 5.0, 1.0) AS rank
        FROM literary_fts
        JOIN literary_texts s ON s.id = literary_fts.rowid
        WHERE literary_fts MATCH ?
          AND s.language_period IN ({placeholders})
        {excluded_sql}
        ORDER BY rank, s.id
        LIMIT ?
        """,
        (fts_query, *periods, *excluded_params, candidate_k),
    ).fetchall()

    results: list[dict] = []
    for row in rows:
        item: dict[str, Any] = {
            "unit_key": f"{corpus}:{row['chunk_id']}",
            "corpus": corpus,
            "source_type": "literary",
            "chunk_id": str(row["chunk_id"] or ""),
            "title": str(row["title"] or ""),
            "text": str(row["text"] or ""),
            "full_text": str(row["text"] or ""),
            "source_file": str(row["source_file"] or ""),
            "source_url": str(row["source_url"] or ""),
            "parent_key": str(row["work_id"] or row["source_file"] or ""),
            "author": str(row["author"] or ""),
            "work": str(row["work"] or ""),
            "language_period": str(row["language_period"] or ""),
            "fts_score": float(row["rank"] or 0.0),
            "row_id": int(row["id"]),
        }
        if include_russian:
            item = annotate_russian_literary_hit(item, work_id=str(row["work_id"] or ""))
        results.append(item)
    return results


def _search_external_candidates(
    bucket_a_phrases: list[str],
    bucket_b_keywords: set[str],
    *,
    candidate_k: int,
) -> list[dict]:
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    fts_query = _build_preserving_fts_query(_fts_terms(bucket_a_phrases, bucket_b_keywords))
    if not fts_query:
        return []

    rows = conn.execute(
        """
        SELECT
            s.id,
            s.chunk_id,
            s.title,
            s.text,
            s.source_file,
            s.url,
            s.domain,
            s.speaker,
            bm25(external_fts, 5.0, 1.0) AS rank
        FROM external_fts
        JOIN external_articles s ON s.id = external_fts.rowid
        WHERE external_fts MATCH ?
        ORDER BY rank, s.id
        LIMIT ?
        """,
        (fts_query, candidate_k),
    ).fetchall()

    candidates: list[dict] = []
    tokenizer = _candidate_tokenizer("external")
    for row in rows:
        parent_id = str(row["chunk_id"] or row["id"])
        full_text = str(row["text"] or "")
        for piece in _candidate_pieces(full_text, corpus="external", tokenizer=tokenizer):
            unit_key = (
                f"external:{parent_id}:chunk_{piece.chunk_index}"
                if piece.extra_metadata
                else f"external:{parent_id}"
            )
            candidates.append({
                "unit_key": unit_key,
                "corpus": "external",
                "source_type": "external",
                "chunk_id": str(row["chunk_id"] or ""),
                "title": str(row["title"] or ""),
                "text": piece.text,
                "full_text": piece.text,
                "source_file": str(row["source_file"] or ""),
                "parent_key": str(row["source_file"] or ""),
                "url": str(row["url"] or ""),
                "source_name": str(row["domain"] or row["source_file"] or ""),
                "speaker": str(row["speaker"] or ""),
                "chunk_index": piece.chunk_index,
                "parent_unit_key": f"external:{parent_id}",
                "fts_score": float(row["rank"] or 0.0),
            })
    return candidates


def _search_wikipedia_candidates(
    bucket_a_phrases: list[str],
    bucket_b_keywords: set[str],
    *,
    candidate_k: int,
) -> list[dict]:
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    fts_query = _build_preserving_fts_query(_fts_terms(bucket_a_phrases, bucket_b_keywords))
    if not fts_query:
        return []

    rows = conn.execute(
        """
        SELECT
            s.id,
            s.title,
            s.url,
            s.text,
            bm25(wikipedia_fts, 5.0, 1.0) AS rank
        FROM wikipedia_fts
        JOIN wikipedia s ON s.id = wikipedia_fts.rowid
        WHERE wikipedia_fts MATCH ?
        ORDER BY rank, s.id
        LIMIT ?
        """,
        (fts_query, candidate_k),
    ).fetchall()

    candidates: list[dict] = []
    tokenizer = _candidate_tokenizer("wikipedia")
    for row in rows:
        title = str(row["title"] or "")
        full_text = str(row["text"] or "")
        for piece in _candidate_pieces(full_text, corpus="wikipedia", tokenizer=tokenizer):
            unit_key = (
                f"wikipedia:{title}:chunk_{piece.chunk_index}"
                if piece.extra_metadata
                else f"wikipedia:{title}"
            )
            candidates.append(
                {
                    "unit_key": unit_key,
                    "corpus": "wikipedia",
                    "source_type": "wikipedia",
                    "title": title,
                    "text": piece.text,
                    "full_text": piece.text,
                    "parent_key": title,
                    "url": str(row["url"] or ""),
                    "chunk_index": piece.chunk_index,
                    "source_name": "Wikipedia",
                    "fts_score": float(row["rank"] or 0.0),
                }
            )
    return candidates


# Compiled A1 pedagogy articles (wiki/pedagogy/a1/, ingested with track "a1") are
# obsolete retrieval material: core A1 lessons are built from locked evidence packs,
# never from the wiki (fresh-build requirements R-11, R-25 and Q10; #13295). Their
# rows stay in sources.db; search_sources excludes them, matching either column so a
# row with only one of them set is still excluded. Emptying both tuples restores the
# previous behaviour.
_EXCLUDED_UKRAINIAN_WIKI_TRACKS: tuple[str, ...] = ("a1",)
_EXCLUDED_UKRAINIAN_WIKI_PATH_PREFIXES: tuple[str, ...] = ("wiki/pedagogy/a1/",)


def _ukrainian_wiki_exclusion_sql(alias: str) -> tuple[str, list[str]]:
    """SQL ``AND`` clauses and parameters dropping excluded ukrainian_wiki rows.

    Track comparison ignores ASCII case and surrounding ASCII whitespace. Paths compare with
    backslashes folded to slashes; a prefix matches as written or after one literal ``./``
    or ``/``, so a real directory such as ``.wiki`` keeps its dot. ``LIKE`` is ASCII
    case-insensitive, and ``%``, ``_`` and ``\\`` in a prefix are escaped.
    """
    clauses: list[str] = []
    params: list[str] = []
    if _EXCLUDED_UKRAINIAN_WIKI_TRACKS:
        slots = ", ".join("?" for _ in _EXCLUDED_UKRAINIAN_WIKI_TRACKS)
        clauses.append(
            f"AND lower(trim(coalesce({alias}.track, ''), ' ' || char(9, 10, 11, 12, 13))) NOT IN ({slots})"
        )
        params.extend(track.strip().lower() for track in _EXCLUDED_UKRAINIAN_WIKI_TRACKS)
    for prefix in _EXCLUDED_UKRAINIAN_WIKI_PATH_PREFIXES:
        escaped = prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        for lead in ("", "./", "/"):
            clauses.append(
                f"AND replace(coalesce({alias}.article_path, ''), char(92), '/') NOT LIKE ? ESCAPE char(92)"
            )
            params.append(lead + escaped + "%")
    return "\n".join(clauses), params


def _search_ukrainian_wiki_candidates(
    bucket_a_phrases: list[str],
    bucket_b_keywords: set[str],
    *,
    candidate_k: int,
) -> list[dict]:
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    fts_query = _build_preserving_fts_query(_fts_terms(bucket_a_phrases, bucket_b_keywords))
    if not fts_query:
        return []

    try:
        tables = {
            str(row["name"])
            for row in conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type IN ('table', 'view')
                  AND name IN ('ukrainian_wiki', 'ukrainian_wiki_fts')
                """
            ).fetchall()
        }
    except (sqlite3.Error, SystemError):
        return []
    if {"ukrainian_wiki", "ukrainian_wiki_fts"} - tables:
        return []

    excluded_sql, excluded_params = _ukrainian_wiki_exclusion_sql("s")
    try:
        rows = conn.execute(
            f"""
            SELECT
                s.id,
                s.passage_id,
                s.article_slug,
                s.article_title,
                s.article_path,
                s.track,
                s.section_path,
                s.paragraph_start,
                s.paragraph_end,
                s.word_count,
                s.char_count,
                s.text,
                bm25(ukrainian_wiki_fts, 5.0, 2.0, 1.0) AS rank
            FROM ukrainian_wiki_fts
            JOIN ukrainian_wiki s ON s.id = ukrainian_wiki_fts.rowid
            WHERE ukrainian_wiki_fts MATCH ?
            {excluded_sql}
            ORDER BY rank, s.id
            LIMIT ?
            """,
            (fts_query, *excluded_params, candidate_k),
        ).fetchall()
    except (sqlite3.Error, SystemError):
        return []

    return [
        {
            "unit_key": f"ukrainian_wiki:{row['passage_id']}",
            "corpus": "ukrainian_wiki",
            "source_type": "ukrainian_wiki",
            "chunk_id": str(row["passage_id"] or ""),
            "title": str(row["article_title"] or ""),
            "text": str(row["text"] or ""),
            "full_text": str(row["text"] or ""),
            "source_file": str(row["article_path"] or ""),
            "parent_key": str(row["article_slug"] or ""),
            "track": str(row["track"] or ""),
            "section_path": str(row["section_path"] or ""),
            "paragraph_start": int(row["paragraph_start"] or 0),
            "paragraph_end": int(row["paragraph_end"] or 0),
            "word_count": int(row["word_count"] or 0),
            "char_count": int(row["char_count"] or 0),
            "source_name": "Ukrainian wiki",
            "fts_score": float(row["rank"] or 0.0),
            "row_id": int(row["id"]),
        }
        for row in rows
    ]


def _candidate_tokenizer(corpus: str):
    """The BGE-M3 tokenizer when ``corpus`` search reranks with dense vectors.

    Chunking exists only to align candidates with index rows, so keyword-only
    search (no index, dense switched off, or unavailable tokenizer assets)
    returns ``None`` without loading transformers or torch; each hit then
    stays one whole unit.
    """

    if not dense_rerank_enabled(corpus):
        return None
    try:
        return _get_tokenizer()
    except (ImportError, OSError, ValueError):
        return None


def _candidate_pieces(text: str, *, corpus: str, tokenizer) -> list[ChunkedPiece]:
    if tokenizer is None:
        return [ChunkedPiece(chunk_index=0, text=text)] if text else []
    return list(chunk_text(text, policy=policy_for(corpus), tokenizer=tokenizer))


def _expand_to_chunk_candidates(
    parent_candidates: list[dict],
    *,
    corpus: str,
    parent_id_field: str,
    text_field: str = "text",
) -> list[dict]:
    """Fan out each parent-level candidate into chunk-level
    candidates whose ``unit_key``s match the manifest written by
    ``load_corpus_units``.

    Each input candidate's ``parent_id_field`` (e.g. ``section_id``)
    plus the corpus name forms the parent unit_key; the chunker
    appends ``:chunk_N`` only when the policy actually splits the
    text into multiple pieces. Single-chunk pieces preserve the
    original parent unit_key so short sections / articles stay
    identifiable by their natural id.

    Codex review (msg #459): textbook and external candidate paths
    were emitting parent ``unit_key``s after step 1 chunked the
    manifest entries — every chunked unit got a dense rerank miss
    + zero score. This helper fixes that uniformly.
    """

    tokenizer = _candidate_tokenizer(corpus)
    expanded: list[dict] = []
    for parent in parent_candidates:
        parent_id_value = parent.get(parent_id_field)
        if parent_id_value is None:
            continue
        parent_unit_key = f"{corpus}:{parent_id_value}"
        full_text = str(parent.get(text_field, "") or "")
        if not full_text:
            continue
        pieces = _candidate_pieces(full_text, corpus=corpus, tokenizer=tokenizer)
        if not pieces:
            continue
        for piece in pieces:
            unit_key = (
                f"{parent_unit_key}:chunk_{piece.chunk_index}"
                if piece.extra_metadata
                else parent_unit_key
            )
            expanded.append({
                **parent,
                "corpus": corpus,
                "unit_key": unit_key,
                "parent_unit_key": parent_unit_key,
                "parent_key": str(parent.get("source_file") or parent.get("parent_key", "")),
                "text": piece.text,
                "full_text": piece.text,
                "chunk_index": piece.chunk_index,
                "fts_score": float(
                    parent.get("fts_score") or parent.get("best_rank", 0.0) or 0.0
                ),
            })
    return expanded


@_one_generation_lookup
def _dispatch_corpus_search(
    corpus: str,
    *,
    bucket_a_phrases: list[str],
    bucket_b_keywords: set[str],
    dense_query: str,
    track: str,
    candidate_k_per_corpus: int,
    include_russian: bool = False,
) -> list[dict]:
    if corpus == "textbook_sections":
        textbook_candidates = _search_sections_fts5(
            bucket_a_phrases,
            bucket_b_keywords,
            track=track,
            max_sections=candidate_k_per_corpus,
            max_chunk_candidates=max(candidate_k_per_corpus * 4, candidate_k_per_corpus),
        )
        # Each FTS5-matched section's full_text is fanned out into
        # chunk-level candidates whose unit_keys match the manifest
        # entries written by load_corpus_units. Without this, the
        # dense rerank lookup misses every chunked section's
        # sub-units and zeroes out the score (Codex msg #459).
        candidates = [
            expanded
            for candidate in textbook_candidates
            for expanded in (
                _expand_to_chunk_candidates(
                    [candidate],
                    corpus="textbook_sections",
                    parent_id_field=(
                        "section_id" if candidate.get("section_id") is not None else "chunk_id"
                    ),
                )
            )
        ]
    elif corpus in {"modern_literary", "archaic_literary"}:
        candidates = _search_literary_candidates(
            bucket_a_phrases,
            bucket_b_keywords,
            corpus=corpus,
            candidate_k=candidate_k_per_corpus,
            include_russian=include_russian,
        )
    elif corpus == "external":
        candidates = _search_external_candidates(
            bucket_a_phrases,
            bucket_b_keywords,
            candidate_k=candidate_k_per_corpus,
        )
    elif corpus == "wikipedia":
        candidates = _search_wikipedia_candidates(
            bucket_a_phrases,
            bucket_b_keywords,
            candidate_k=candidate_k_per_corpus,
        )
    elif corpus == "ukrainian_wiki":
        candidates = _search_ukrainian_wiki_candidates(
            bucket_a_phrases,
            bucket_b_keywords,
            candidate_k=candidate_k_per_corpus,
        )
    else:
        return []

    # Textbook keyword_rank follows _search_sections_fts5 order: section_score
    # first, then best BM25, shared by sections and unsectioned chunks. In
    # mixed sets, dense scores (~0.3–0.8 × prior) outrank keyword RRF scores
    # (~0.016 × prior) by design.
    for idx, candidate in enumerate(candidates, start=1):
        candidate.setdefault("keyword_rank", idx)

    reranked = rerank_candidates(
        dense_query,
        candidates,
        corpus=corpus,
        limit=candidate_k_per_corpus,
    )
    prior = _corpus_prior(track, corpus)
    for rank_idx, row in enumerate(reranked, start=1):
        row["prior_weight"] = prior
        keyword_rank = int(row.get("keyword_rank") or rank_idx)
        keyword_score = 1.0 / (RRF_K + keyword_rank)
        row["keyword_rank"] = keyword_rank
        row["keyword_score"] = keyword_score
        row["rrf_score"] = keyword_score * prior

        is_dense = row.get("ranking") == "dense" or float(row.get("dense_score", 0.0)) != 0.0
        if is_dense:
            row["ranking"] = "dense"
            row["final_score"] = float(row.get("dense_score", 0.0)) * prior
        else:
            row["ranking"] = "keyword_rrf"
            row["final_score"] = row["rrf_score"]
    return reranked


def _expand_literary_neighbors(match: dict, *, include_russian: bool = False) -> dict:
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return match

    if not include_russian:
        # Validate the exclusion list up front so missing/malformed YAML fails closed.
        _load_russian_literary_exclusions()

    parent_key = str(match.get("parent_key", "")).strip()
    chunk_id = str(match.get("chunk_id", "")).strip()
    # A store may have no index on source_file, and then the OR below reads the whole
    # table. Only a key that names a source file needs it, so list those names once
    # per generation and answer every other key from the work_id index.
    source_files = _reader_metadata(conn, "literary_source_files", lambda: frozenset(
        str(row[0]) for row in conn.execute("SELECT DISTINCT source_file FROM literary_texts")
    ))
    where, params = "work_id = ?", [parent_key]
    if parent_key in source_files:
        where, params = "(work_id = ? OR source_file = ?)", [parent_key, parent_key]
    # Find the neighbours first; only their texts are read.
    keys = conn.execute(
        f"SELECT id, chunk_id FROM literary_texts WHERE {where} ORDER BY id", params
    ).fetchall()
    target_index = next(
        (
            index
            for index, row in enumerate(keys)
            if str(row["chunk_id"] or "") == chunk_id
        ),
        None,
    )
    if target_index is None:
        return match

    start = max(0, target_index - 1)
    window_ids = [row["id"] for row in keys[start:target_index + 2]]
    window = conn.execute(
        f"""
        SELECT id, chunk_id, work_id, text
        FROM literary_texts
        WHERE id IN ({",".join("?" * len(window_ids))})
        ORDER BY id
        """,
        window_ids,
    ).fetchall()
    target = window[target_index - start]
    if not include_russian and is_russian_literary_row(
        str(target["work_id"] or ""),
        str(target["chunk_id"] or ""),
    ):
        return match

    if include_russian:
        context_rows = window
    else:
        context_rows = [
            row
            for row in window
            if not is_russian_literary_row(str(row["work_id"] or ""), str(row["chunk_id"] or ""))
        ]
    full_text = "\n\n".join(str(row["text"] or "") for row in context_rows if str(row["text"] or "").strip())
    expanded = {
        **match,
        "full_text": full_text or str(match.get("full_text", "")),
        "context_unit_keys": [f"{match['corpus']}:{row['chunk_id']}" for row in context_rows],
    }
    if include_russian and any(
        is_russian_literary_row(str(row["work_id"] or ""), str(row["chunk_id"] or ""))
        for row in context_rows
    ):
        expanded["language"] = "ru"
        expanded["russian_language_notice"] = RUSSIAN_LITERARY_NOTICE
    return expanded


def _expand_wikipedia_neighbors(match: dict) -> dict:
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return match

    title = str(match.get("parent_key", "")).strip()
    row = conn.execute(
        "SELECT text FROM wikipedia WHERE title = ? LIMIT 1",
        (title,),
    ).fetchone()
    if row is None:
        return match

    pieces = _candidate_pieces(str(row["text"] or ""), corpus="wikipedia", tokenizer=_candidate_tokenizer("wikipedia"))
    chunk_index = int(match.get("chunk_index", 0))
    context = pieces[max(0, chunk_index - 1):chunk_index + 2]
    if not context:
        return match

    return {
        **match,
        "full_text": "\n\n".join(piece.text for piece in context),
        "context_unit_keys": [
            f"wikipedia:{title}:chunk_{piece.chunk_index}"
            if piece.extra_metadata
            else f"wikipedia:{title}"
            for piece in context
        ],
    }


def _expand_ukrainian_wiki_neighbors(match: dict) -> dict:
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return match

    article_slug = str(match.get("parent_key", "")).strip()
    start_paragraph = int(match.get("paragraph_start", 0))
    end_paragraph = int(match.get("paragraph_end", 0))
    excluded_sql, excluded_params = _ukrainian_wiki_exclusion_sql("w")
    try:
        rows = conn.execute(
            f"""
            SELECT passage_id, text
            FROM ukrainian_wiki w
            WHERE article_slug = ?
              AND paragraph_start <= ?
              AND paragraph_end >= ?
            {excluded_sql}
            ORDER BY paragraph_start, id
            """,
            (article_slug, end_paragraph + 1, start_paragraph - 1, *excluded_params),
        ).fetchall()
    except (sqlite3.Error, SystemError):
        return match
    if not rows:
        return match

    context_rows = [row for row in rows if str(row["text"] or "").strip()]
    if not context_rows:
        return match

    return {
        **match,
        "full_text": "\n\n".join(str(row["text"] or "") for row in context_rows),
        "context_unit_keys": [f"ukrainian_wiki:{row['passage_id']}" for row in context_rows],
    }


@_one_generation_lookup
def _expand_neighbor_context(match: dict, *, include_russian: bool = False) -> dict:
    corpus = str(match.get("corpus", ""))
    if corpus in {"modern_literary", "archaic_literary"}:
        return _expand_literary_neighbors(match, include_russian=include_russian)
    if corpus == "wikipedia":
        return _expand_wikipedia_neighbors(match)
    if corpus == "ukrainian_wiki":
        return _expand_ukrainian_wiki_neighbors(match)
    return match


def _apply_context_cap(track: str, matches: list[dict]) -> list[dict]:
    from .enrichment import SOURCE_CHAR_CAPS

    char_cap = int(SOURCE_CHAR_CAPS.get(track, 110_000))
    total = 0
    selected: list[dict] = []
    seen_contexts: set[tuple] = set()

    for match in matches:
        full_text = str(match.get("full_text") or match.get("text") or "")
        if not full_text.strip():
            continue
        context_key = (
            str(match.get("corpus", "")),
            str(match.get("parent_key", "")),
            tuple(match.get("context_unit_keys", []) or [str(match.get("unit_key", ""))]),
        )
        if context_key in seen_contexts:
            continue

        if not selected and len(full_text) > char_cap:
            trimmed = {**match, "full_text": full_text[:char_cap], "text": full_text[:char_cap]}
            selected.append(trimmed)
            break

        if total + len(full_text) > char_cap:
            continue

        selected.append({**match, "text": full_text})
        total += len(full_text)
        seen_contexts.add(context_key)

    return selected


def _search_archaic_metadata(
    bucket_a_phrases: list[str],
    bucket_b_keywords: set[str],
    *,
    limit: int,
    include_russian: bool = False,
) -> list[dict]:
    candidates = _search_literary_candidates(
        bucket_a_phrases,
        bucket_b_keywords,
        corpus="archaic_literary",
        candidate_k=limit,
        include_russian=include_russian,
    )
    return [
        {
            **candidate,
            "dense_score": 0.0,
            "prior_weight": 1.0,
            "final_score": 0.0,
        }
        for candidate in candidates[:limit]
    ]


def _is_textbook_section(match: dict) -> bool:
    """Return whether a result satisfies the textbook-corpus guarantee."""
    return match.get("corpus") == "textbook_sections"


@_one_generation_lookup
def search_sources(
    query: str | Path,
    *,
    track: str,
    strategy: str = "unified_dense",
    limit: int = 10,
    candidate_k_per_corpus: int = 30,
    include_russian: bool = False,
) -> list[dict]:
    """Unified source search entry point for compile-layer retrieval."""
    if strategy == "archaic_metadata":
        bucket_a_phrases, bucket_b_keywords, _ = _prepare_query(query, track)
        return _apply_context_cap(
            track,
            _search_archaic_metadata(
                bucket_a_phrases,
                bucket_b_keywords,
                limit=limit,
                include_russian=include_russian,
            ),
        )
    require_textbook_section = strategy == "modern_dense_section"
    if strategy == "modern_dense_section":
        strategy = "unified_dense"
    if strategy != "unified_dense":
        raise ValueError(f"Unsupported search_sources strategy: {strategy}")

    bucket_a_phrases, bucket_b_keywords, dense_query = _prepare_query(query, track)
    if not dense_query.strip():
        return []

    with ThreadPoolExecutor(max_workers=len(_CORPORA)) as executor:
        futures = [
            executor.submit(
                # Each worker gets its own Context, sharing the request's
                # mutable damage record with the caller (#11115).
                contextvars.copy_context().run,
                _dispatch_corpus_search,
                corpus,
                bucket_a_phrases=bucket_a_phrases,
                bucket_b_keywords=bucket_b_keywords,
                dense_query=dense_query,
                track=track,
                candidate_k_per_corpus=candidate_k_per_corpus,
                include_russian=include_russian,
            )
            for corpus in _CORPORA
        ]
        merged: list[dict] = []
        for future in futures:
            merged.extend(future.result())

    if merged and all(row.get("ranking") == "keyword_rrf" for row in merged):
        merged.sort(
            key=lambda row: (
                -float(row.get("final_score", 0.0)),
                str(row.get("corpus", "")),
                str(row.get("unit_key", "")),
            )
        )
    else:
        merged.sort(
            key=lambda row: (
                -float(row.get("final_score", 0.0)),
                -float(row.get("dense_score", 0.0)),
                float(row.get("fts_score", row.get("rank", 0.0)) or 0.0),
                str(row.get("unit_key", "")),
            )
        )
    if include_russian:
        expanded = [
            _expand_neighbor_context(match, include_russian=True)
            for match in merged[:max(limit * 3, limit)]
        ]
    else:
        expanded = [_expand_neighbor_context(match) for match in merged[:max(limit * 3, limit)]]
    capped = _apply_context_cap(track, expanded)
    # The guarantee applies to what the caller receives, so check the
    # returned slice, not the longer capped list.
    if require_textbook_section and not any(
        _is_textbook_section(match) for match in capped[:limit]
    ):
        textbook_section = next(
            (
                match
                for match in [*capped, *expanded]
                if _is_textbook_section(match)
            ),
            None,
        )
        if textbook_section is None:
            raw_textbook_section = next(
                (
                    match
                    for match in merged
                    if _is_textbook_section(match)
                ),
                None,
            )
            if raw_textbook_section is not None:
                textbook_section = _expand_neighbor_context(raw_textbook_section)
        if textbook_section is not None:
            capped = [
                textbook_section,
                *[
                    match
                    for match in capped
                    if not _is_textbook_section(match)
                    or match.get("unit_key") != textbook_section.get("unit_key")
                ],
            ]
    return capped[:limit]


# ── FTS5 search functions (prose) ───────────────────────────────


# Track→grade mapping was REMOVED in #1340 (2026-04-20). See
# `docs/architecture/adr/adr-007-no-hard-grade-filter-for-cefr-retrieval.md`
# for the full rationale, alternatives considered, and verification
# strategy. Short version: CEFR L2 levels and Ukrainian L1 school
# grades are orthogonal scaffolding systems — dense rerank (#1348)
# is the source of truth for topic relevance, not a hard SQL gate.
#
# DO NOT re-introduce a hard `WHERE grade IN (...)` filter without
# updating ADR-007 first. Soft priors at the rerank layer are fine.


def _fts_search(fts_table: str, data_table: str,
                keywords: set[str], max_total: int,
                extra_cols: str = "",
                min_text_len: int = 300,
                extra_where: str = "",
                extra_params: tuple = ()) -> list[dict]:
    """Generic FTS5 search across any prose table.

    Args:
        min_text_len: Minimum text length to include (default 300).
            Filters noise: TOC pages, captions, exercise headers,
            publisher fragments, OCR artifacts. 300 chars ≈ 2 sentences
            of real content — below that, chunks rarely contain
            anything the wiki compiler can cite.
            Set to 0 to disable.

    Race-safe: retries on `sqlite3.OperationalError` (typically
    "database is locked") per `_FTS_RETRY_DELAYS_S`. If all retries
    exhaust the error propagates — caller can decide policy. See
    2026-04-18 smoke-test note on `_SQLITE_BUSY_TIMEOUT_MS`.
    """
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    fts_query = _build_fts_query(keywords)
    if not fts_query:
        return []

    cols = f"s.*, bm25({fts_table}, 5.0, 1.0) AS rank"
    if extra_cols:
        cols = f"s.*, {extra_cols}, bm25({fts_table}, 5.0, 1.0) AS rank"

    length_filter = ""
    if min_text_len > 0:
        length = "length(s.text)"
        if (
            getattr(conn, "sealed_generation", False)
            and data_table in {"literary_texts", "textbooks"}
            and "char_count" in _columns_on(conn, data_table)
        ):
            # Mutable copies can change text independently of the stored count.
            length = "coalesce(nullif(s.char_count, 0), length(s.text))"
        length_filter = f"AND {length} >= {min_text_len}"

    sql = f"""SELECT {cols}
            FROM {fts_table}
            JOIN {data_table} s ON s.id = {fts_table}.rowid
            WHERE {fts_table} MATCH ?
            {length_filter}
            {extra_where}
            ORDER BY rank, s.id
            LIMIT ?"""
    params = (fts_query, *extra_params, max_total)

    attempt_delays: tuple[float, ...] = (0.0, *_FTS_RETRY_DELAYS_S)
    last_exc: sqlite3.OperationalError | None = None
    for attempt_delay in attempt_delays:
        if attempt_delay > 0:
            import sys as _sys
            import time as _time
            print(
                f"  ⚠️  FTS5 query on {fts_table} retrying in "
                f"{attempt_delay}s (DB lock / FTS rebuild race)",
                file=_sys.stderr,
            )
            _time.sleep(attempt_delay)
        try:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]
        except sqlite3.OperationalError as exc:
            last_exc = exc
            continue
    # All retries exhausted
    assert last_exc is not None
    raise last_exc


@_one_generation_lookup
def search_textbooks(
    ukr_keywords: set[str],
    max_total: int = 40,
    *,
    track: str | None = None,
    subject: str | None = None,
    source_file: str | None = None,
    include_superseded: bool = False,
) -> list[dict]:
    """Deprecated chunk-level FTS5 textbook search kept for backward compatibility.

    `include_superseded=True` explicitly retrieves historical transcriptions.
    Filters out TOC pages and short noise chunks before returning.
    Requests extra rows from FTS5 to compensate for filtered-out noise.

    `track`: accepted for backward compatibility with existing callers;
    the value is no longer consulted. `subject` filters against the
    canonical `textbooks.subject` slug. This function is deprecated; use
    `search_sources` for new code.
    """
    _ = track  # accepted for backward compatibility; ignored
    source_filter_requested = source_file is not None
    normalized_source_file = normalize_source_filename(source_file or "")
    if source_filter_requested and not normalized_source_file:
        return []
    extra_where = ""
    extra_params: tuple = ()
    if subject and source_filter_requested:
        normalized_subject = normalize_subject_slug(subject)
        if normalized_subject is None:
            return []
        if "subject" not in _table_columns("textbooks"):
            raise sqlite3.OperationalError(
                "textbooks.subject column missing; run "
                "scripts/migrations/2026-07-06-add-subject-to-textbooks.py"
            )
        extra_where = "AND s.subject = ? AND s.source_file = ?"
        extra_params = (normalized_subject, normalized_source_file)
    elif subject:
        normalized_subject = normalize_subject_slug(subject)
        if normalized_subject is None:
            return []
        if "subject" not in _table_columns("textbooks"):
            raise sqlite3.OperationalError(
                "textbooks.subject column missing; run "
                "scripts/migrations/2026-07-06-add-subject-to-textbooks.py"
            )
        extra_where = "AND s.subject = ?"
        extra_params = (normalized_subject,)
    elif source_filter_requested:
        extra_where = "AND s.source_file = ?"
        extra_params = (normalized_source_file,)
    if not include_superseded and "transcription_status" in _table_columns("textbooks"):
        extra_where += " AND COALESCE(s.transcription_status, '') != 'superseded'"
    # Request 2x to compensate for filtered TOC/noise chunks
    rows = _fts_search(
        "textbooks_fts", "textbooks", ukr_keywords, max_total * 2,
        extra_where=extra_where, extra_params=extra_params,
    )
    results = []
    for r in rows:
        if source_filter_requested and normalize_source_filename(str(r.get("source_file", ""))) != normalized_source_file:
            continue
        text = r.get("text", "")
        if _is_noise(text):
            continue
        r["_kw_score"] = _kw_score(text, r.get("title", ""), ukr_keywords)
        r["source_type"] = "textbook"
        r["section_title"] = r.get("title", "")
        results.append(r)
        if len(results) >= max_total:
            break
    return results


_NAME_SETS: dict[tuple[object, ...], frozenset[str]] = {}
_NAME_SETS_LOCK = threading.Lock()


def _store_name_set(sql: str) -> frozenset[str]:
    """The values ``sql`` selects, built once per store file identity (#13469).

    A published generation is a new file, so (path, inode, mtime) binds the
    set to the generation the caller's connection reads. Filter checks use it
    on a miss instead of scanning an unindexed column per call.
    """
    conn = _get_conn()
    path = next((str(row[2]) for row in conn.execute("PRAGMA database_list") if row[1] == "main"), "")
    try:
        stat = os.stat(path) if path else None
    except OSError:
        stat = None
    if stat is None:  # an in-memory or unstatable store has no identity to cache under
        return frozenset(str(row[0]) for row in conn.execute(sql) if row[0] is not None)
    identity = (path, stat.st_ino, stat.st_mtime_ns)
    with _NAME_SETS_LOCK:
        cached = _NAME_SETS.get((sql, *identity))
    if cached is None:
        cached = frozenset(str(row[0]) for row in conn.execute(sql) if row[0] is not None)
        with _NAME_SETS_LOCK:
            # Keep every set of the generation being read; drop other generations of the same store.
            for stale in [key for key in _NAME_SETS if key[1] == path and key[1:] != identity]:
                del _NAME_SETS[stale]
            _NAME_SETS[(sql, *identity)] = cached
    return cached


@_one_generation_lookup
def unresolved_textbook_filters(
    subject: object = None, source_file: object = None, *, include_superseded: bool = False
) -> list[str]:
    """The ``search_textbooks`` filters that name no textbook it can search, one phrase each.

    ``search_textbooks`` answers such a filter with an empty list, the same
    answer as a genuine miss, so its caller must tell them apart (#13469).
    Values resolve against the rows that search reads: superseded
    transcriptions count only with ``include_superseded``. An empty subject is
    no filter; a source file that normalizes to nothing names no textbook.
    """
    visible = ""
    if not include_superseded and "transcription_status" in _table_columns("textbooks"):
        visible = " WHERE COALESCE(transcription_status, '') != 'superseded'"
    unresolved: list[str] = []
    if subject not in (None, ""):
        slug = normalize_subject_slug(subject) if isinstance(subject, str) else None
        if slug is None or slug not in _store_name_set(f"SELECT DISTINCT subject FROM textbooks{visible}"):
            unresolved.append(f"unknown subject {subject!r}")
    if source_file is not None:
        normalized = normalize_source_filename(source_file) if isinstance(source_file, str) else ""
        if not normalized or normalized not in _store_name_set(f"SELECT DISTINCT source_file FROM textbooks{visible}"):
            unresolved.append(f"unknown source_file {source_file!r}")
    return unresolved


@_one_generation_lookup
def literary_authors() -> frozenset[str]:
    """Every ``literary_texts.author`` value; ``handle_verify_quote`` matches its author filter against these."""
    return _store_name_set("SELECT DISTINCT author FROM literary_texts")


@_one_generation_lookup
def search_external(
    ukr_keywords: set[str],
    max_total: int = 10,
    exclude_urls: set[str] | None = None,
    *,
    channel: str | None = None,
    register: str | None = None,
    decolonization: str | None = None,
    min_quality_tier: int | None = None,
    track: str | None = None,
) -> list[dict]:
    """Search external articles via FTS5."""
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    fts_query = _build_fts_query(ukr_keywords)
    if not fts_query:
        return []

    columns = _table_columns("external_articles")
    where = ["external_fts MATCH ?"]
    params: list[object] = [fts_query]
    if channel:
        if "channel_id" not in columns:
            return []
        where.append("s.channel_id = ?")
        params.append(channel)
    if register:
        if "register_tag" not in columns:
            return []
        where.append("s.register_tag = ?")
        params.append(register)
    if decolonization:
        if "decolonization_tag" not in columns:
            return []
        where.append("s.decolonization_tag = ?")
        params.append(decolonization)
    if min_quality_tier is not None:
        if "quality_tier" not in columns:
            return []
        where.append("COALESCE(s.quality_tier, 99) <= ?")
        params.append(int(min_quality_tier))

    # ``max_total * 15`` cushion (was * 5) so the Python-side affinity +
    # quality re-ranker has a deeper candidate pool to work with. With * 5,
    # high-affinity chunks with weaker BM25 scores were being truncated
    # before reaching ``rank_external_hits``. Gemini review #354 (#1324)
    # item 8.
    rows = conn.execute(
        f"""SELECT s.*, bm25(external_fts) AS rank
            FROM external_fts
            JOIN external_articles s ON s.id = external_fts.rowid
            WHERE {' AND '.join(where)}
            ORDER BY rank, s.id
            LIMIT ?""",
        (*params, max_total * 15),
    ).fetchall()

    skip = exclude_urls or set()
    results: list[dict] = []
    seen_chunk_ids: set[str] = set()
    channels: dict[str, dict] = {}
    try:
        from .channels import load_channels

        channels = load_channels()
    except Exception:
        channels = {}

    for row in rows:
        r = dict(row)
        url = str(r.get("url", "")).strip()
        if url in skip:
            continue
        chunk_id = str(r.get("chunk_id", "")).strip()
        if chunk_id and chunk_id in seen_chunk_ids:
            continue
        if chunk_id:
            seen_chunk_ids.add(chunk_id)

        source_file = str(r.get("source_file", "")).strip()
        channel_meta = channels.get(source_file, {})
        channel_id = str(r.get("channel_id", "") or source_file).strip()
        quality_tier = int(r.get("quality_tier", channel_meta.get("quality_tier", 2)) or 2)
        speaker = str(r.get("speaker", "") or channel_meta.get("host", "")).strip()
        register_tag = str(r.get("register_tag", "") or channel_meta.get("register_tag", "")).strip()
        decolonization_tag = str(
            r.get("decolonization_tag", "") or channel_meta.get("decolonization_tag", "")
        ).strip()
        channel_name = str(channel_meta.get("name", "")).strip()

        r["_kw_score"] = _kw_score(r.get("text", ""), r.get("title", ""), ukr_keywords)
        r["source_type"] = "external"
        r["channel_id"] = channel_id
        r["speaker"] = speaker
        r["register_tag"] = register_tag
        r["decolonization_tag"] = decolonization_tag
        r["quality_tier"] = quality_tier
        r["source_name"] = channel_name or r.get("domain", r.get("source_file", ""))
        r["text"] = r.get("text", "")[:6000]
        r["fts_score"] = float(r.get("rank", 0.0) or 0.0)
        r["adjusted_score"] = r["fts_score"]
        results.append(r)

    if track:
        results = rank_external_hits(
            results,
            track=track,
            apply_quality_without_track=False,
        )

    return results[:max_total]


def search_literary(
    ukr_keywords: set[str],
    max_total: int = 20,
    *,
    include_russian: bool = False,
) -> list[dict]:
    """Chunk-level literary FTS5 search; excludes Russian-language works/passages by default."""
    extra_where = ""
    extra_params: tuple[str, ...] = ()
    if not include_russian:
        excluded_sql, excluded_params = literary_russian_exclusion_sql("s")
        extra_where = excluded_sql
        extra_params = tuple(excluded_params)
    rows = _fts_search(
        "literary_fts",
        "literary_texts",
        ukr_keywords,
        max_total,
        extra_where=extra_where,
        extra_params=extra_params,
    )
    results: list[dict] = []
    for r in rows:
        r["_kw_score"] = _kw_score(r.get("text", ""), r.get("title", ""), ukr_keywords)
        r["source_type"] = "literary"
        if include_russian:
            r = annotate_russian_literary_hit(r)
        results.append(r)
    return results


@_one_generation_lookup
def search_wikipedia(ukr_keywords: set[str], max_total: int = 10) -> list[dict]:
    """Search Wikipedia articles via FTS5."""
    try:
        conn = _get_conn()
        # Check if wikipedia table exists
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='wikipedia'"
        ).fetchall()]
        if "wikipedia" not in tables:
            return []
    except (FileNotFoundError, Exception):
        return []

    rows = _fts_search("wikipedia_fts", "wikipedia", ukr_keywords, max_total)
    for r in rows:
        r["_kw_score"] = _kw_score(r.get("text", ""), r.get("title", ""), ukr_keywords)
        r["source_type"] = "wikipedia"
        r["source_name"] = "Wikipedia"
        r["text"] = r.get("text", "")[:5000]
    return rows


# ── Dictionary lookup functions (indexed tables) ────────────────


def _fold_dict_key(value: str) -> str:
    """Case-fold and normalize a headword/query for Cyrillic-safe matching.

    SQLite's `COLLATE NOCASE` only folds ASCII A-Z, so a lowercase Cyrillic
    query (e.g. "приймати") never matches a capitalized headword (e.g.
    "Приймати") through SQL alone. Python's Unicode-aware `.lower()` does,
    and stripping combining acute (U+0301) plus surrounding quotes/guillemets
    («», "", '') lets quoted, stressed, and unstressed forms match each other.
    """
    cleaned = str(value or "").replace("\u0301", "").strip()
    cleaned = cleaned.strip("«»\"'“”„`").strip()
    return cleaned.lower()


_SQLITE_MAX_LIKE_PATTERN_BYTES = 50_000


def _dictionary_fuzzy_query_is_safe(query: str) -> bool:
    """Whether a prefix pattern stays within SQLite's default LIKE limit.

    The Sources runtime is compiled with ``MAX_LIKE_PATTERN_LENGTH=50000``.
    A whole source document can legitimately reach the heritage aggregator,
    but it is not a useful dictionary prefix/body query.  Keep exact metadata
    matching available while skipping LIKE and FTS fuzzy paths that would
    otherwise raise ``LIKE or GLOB pattern too complex``.
    """
    return len(query.encode("utf-8")) + 1 <= _SQLITE_MAX_LIKE_PATTERN_BYTES


def _dict_lookup_contains(
    conn: sqlite3.Connection,
    table: str,
    word: str,
    limit: int,
) -> list[dict]:
    """Case-fold + substring headword and body match for small multi-word tables.

    Loads the full table (e.g. `style_guide`'s ~340 rows) since headwords
    there are phrases rather than single tokens — a SQL prefix `LIKE` would
    match "Приймати" but miss "На протязі" for a "протязі" query. Exact
    (case-folded) headword matches are ranked first, followed by substring
    headword matches, followed by body text matches.
    """
    query_key = _fold_dict_key(word)
    if not query_key:
        return []

    def load_folded_rows() -> list[tuple[dict, str, str]]:
        items = (dict(row) for row in conn.execute(f"SELECT * FROM {table} ORDER BY rowid"))
        return [(item, _fold_dict_key(str(item.get("word", ""))), _fold_dict_key(str(item.get("text", ""))))
                for item in items]

    try:
        rows = _reader_metadata(conn, f"folded_rows:{table}", load_folded_rows)
    except sqlite3.OperationalError:
        return []

    exact: list[dict] = []
    partial: list[dict] = []
    body: list[dict] = []
    for item, headword_key, text_key in rows:
        if headword_key:
            if headword_key == query_key:
                exact.append(item)
                continue
            if query_key in headword_key or headword_key in query_key:
                partial.append(item)
                continue
        if text_key and query_key in text_key:
            body.append(item)

    return [dict(item) for item in (exact + partial + body)[:limit]]


def _dict_lookup(
    table: str,
    word: str,
    limit: int = 10,
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Generic headword lookup on an indexed dictionary table."""
    conn = None
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return []

    try:
        cleaned_word = _fold_dict_key(word)
        query_variants = list(dict.fromkeys([
            word.strip(),
            cleaned_word,
            cleaned_word.capitalize(),
            cleaned_word.upper(),
            word.replace("\u0301", "").strip(),
        ]))
        query_variants = [v for v in query_variants if v]

        # Exact match first, then prefix match
        try:
            # Use the NOCASE index to find candidates, but only the original
            # input may match case-insensitively. Keep the binary variant test.
            variants = [*query_variants, word]
            placeholders = ",".join("?" for _ in variants)
            binary = ",".join("?" for _ in query_variants)
            rows = conn.execute(
                f"SELECT * FROM {table} WHERE word COLLATE NOCASE IN ({placeholders}) "
                f"AND (word IN ({binary}) OR word = ? COLLATE NOCASE) "
                "ORDER BY word COLLATE NOCASE, rowid LIMIT ?",
                (*variants, *variants, limit),
            ).fetchall()
            if not rows and cleaned_word:
                rows = conn.execute(
                    f"SELECT * FROM {table} WHERE word LIKE ? OR word LIKE ? COLLATE NOCASE "
                    "ORDER BY word COLLATE NOCASE, rowid LIMIT ?",
                    (f"{cleaned_word}%", f"{word}%", limit),
                ).fetchall()
        except sqlite3.OperationalError:
            return []

        return [dict(r) for r in rows]
    finally:
        _close_if_temporary(conn, db_path)


def _dictionary_prefix_batches(words: list[str]) -> Iterator[tuple[str, str, list[str]]]:
    """Build the request CTE and optional index bounds for each kind of LIKE."""
    ranges: list[str] = []
    patterns: list[str] = []
    for word in words:
        # Preserve the original statement's all-or-nothing LIKE length error.
        if not _dictionary_fuzzy_query_is_safe(word):
            patterns = words
            ranges = []
            break
        # LIKE stops at NUL and decodes U+FFFE and U+FFFF as U+FFFD.
        # A successor must also be a valid Unicode scalar.
        if re.search(r"[%_\x00\ufffd-\uffff]", word) or word[-1] in "\ud7ff\U0010ffff":
            patterns.append(word)
            continue
        # SQLite NOCASE folds ASCII only. In particular, Z sorts as z.
        last = word[-1].lower() if word[-1].isascii() else word[-1]
        ranges.extend((word, word[:-1] + chr(ord(last) + 1)))

    if ranges:
        values = ", ".join(["(?, ?)"] * (len(ranges) // 2))
        yield (
            f"requested(word, stop) AS (VALUES {values})",
            "candidate.word >= requested.word COLLATE NOCASE "
            "AND candidate.word < requested.stop COLLATE NOCASE AND",
            ranges,
        )
    if patterns:
        values = ", ".join(["(?)"] * len(patterns))
        yield f"requested(word) AS (VALUES {values})", "", patterns


def _batch_dict_lookup(
    table: str,
    words: list[str],
    limit: int = 1,
    *,
    db_path: str | Path | None = None,
) -> dict[str, list[dict]]:
    """Look up many dictionary headwords without issuing one query per word.

    This is the batch counterpart to :func:`_dict_lookup`: exact headwords
    take precedence and unmatched requests then use its prefix fallback.  A
    chunk is deliberately much smaller than SQLite's conservative 999
    placeholder limit, so callers can batch the MCP tool's 500-word cap
    safely on older SQLite builds too.
    """
    requested = list(dict.fromkeys(str(word) for word in words if str(word).strip()))
    results: dict[str, list[dict]] = {word: [] for word in requested}
    if not requested:
        return results

    conn = None
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return results

    try:
        for start in range(0, len(requested), 400):
            chunk = requested[start:start + 400]
            values = ", ".join("(?)" for _ in chunk)
            rows = conn.execute(
                f"""
                WITH requested(word) AS (VALUES {values}),
                ranked AS (
                    SELECT
                        requested.word AS requested_word,
                        dictionary.*,
                        ROW_NUMBER() OVER (
                            PARTITION BY requested.word
                            ORDER BY dictionary.word COLLATE NOCASE
                        ) AS result_order
                    FROM requested
                    JOIN {table} AS dictionary
                      ON dictionary.word = requested.word COLLATE NOCASE
                )
                SELECT * FROM ranked
                WHERE result_order <= ?
                """,
                (*chunk, limit),
            ).fetchall()
            for row in rows:
                item = dict(row)
                requested_word = item.pop("requested_word")
                item.pop("result_order", None)
                results[requested_word].append(item)

            missing = [word for word in chunk if not results[word]]
            if not missing:
                continue

            for cte, bounds, params in _dictionary_prefix_batches(missing):
                rows = conn.execute(
                    f"""
                    WITH {cte}
                    SELECT requested.word AS requested_word, dictionary.*
                    FROM requested
                    JOIN {table} AS dictionary
                      ON dictionary.id = (
                        SELECT candidate.id
                        FROM {table} AS candidate
                        WHERE {bounds} candidate.word LIKE requested.word || '%' COLLATE NOCASE
                        ORDER BY candidate.word COLLATE NOCASE
                        LIMIT 1
                      )
                    """,
                    params,
                ).fetchall()
                for row in rows:
                    item = dict(row)
                    requested_word = item.pop("requested_word")
                    results[requested_word].append(item)
    except sqlite3.OperationalError:
        return results
    finally:
        _close_if_temporary(conn, db_path)

    return results


def search_grinchenko_1907(
    word: str,
    limit: int = 10,
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Look up word in Грінченко (historical dictionary; explanations are in Russian)."""
    rows = _dict_lookup("grinchenko", word, limit, db_path=db_path)
    return [
        {**row, "explanation_language": "ru", "notice": GRINCHENKO_EXPLANATION_NOTICE}
        for row in rows
    ]


def search_grinchenko_batch(
    words: list[str],
    *,
    db_path: str | Path | None = None,
) -> dict[str, list[dict]]:
    """Return the best Грінченко hit for each requested word in batched SQL."""
    grouped = _batch_dict_lookup("grinchenko", words, limit=1, db_path=db_path)
    return {
        key: [
            {**row, "explanation_language": "ru", "notice": GRINCHENKO_EXPLANATION_NOTICE}
            for row in rows
        ]
        for key, rows in grouped.items()
    }


def search_balla_en_uk_batch(
    words: list[str],
    *,
    db_path: str | Path | None = None,
) -> dict[str, list[dict]]:
    """Return the best Балла EN→UK hit for each requested English headword."""
    return _batch_dict_lookup("balla_en_uk", words, limit=1, db_path=db_path)


@_one_generation_lookup
def search_dmklinger_uk_en_batch(
    words: list[str],
    *,
    db_path: str | Path | None = None,
) -> dict[str, list[dict]]:
    """Batch-lookup dmklinger UK→EN by stress-normalized exact headword.

    ``dmklinger_uk_en`` stores stressed headwords (e.g. ``робо́та``). Plain
    equality therefore misses almost everything; strip U+0301 on both sides
    and match case-insensitively in 400-row chunks (same budget as
    :func:`_batch_dict_lookup`).
    """
    requested = list(dict.fromkeys(str(word) for word in words if str(word).strip()))
    results: dict[str, list[dict]] = {word: [] for word in requested}
    if not requested:
        return results

    conn = None
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return results

    try:
        if not _table_columns("dmklinger_uk_en", db_path):
            return results
        for start in range(0, len(requested), 400):
            chunk = requested[start:start + 400]
            # Query keys are stress-stripped so callers can pass either form.
            plain_keys = [_strip_combining_acute(word) for word in chunk]
            values = ", ".join("(?)" for _ in plain_keys)
            rows = conn.execute(
                f"""
                WITH requested(word) AS (VALUES {values}),
                ranked AS (
                    SELECT
                        requested.word AS requested_word,
                        dictionary.*,
                        ROW_NUMBER() OVER (
                            PARTITION BY requested.word
                            ORDER BY dictionary.word COLLATE NOCASE
                        ) AS result_order
                    FROM requested
                    JOIN dmklinger_uk_en AS dictionary
                      ON replace(dictionary.word, char(0x301), '')
                         = requested.word COLLATE NOCASE
                )
                SELECT * FROM ranked
                WHERE result_order <= 1
                """,
                plain_keys,
            ).fetchall()
            by_plain: dict[str, list[dict]] = {key: [] for key in plain_keys}
            for row in rows:
                item = dict(row)
                plain = item.pop("requested_word")
                item.pop("result_order", None)
                by_plain.setdefault(plain, []).append(item)
            for original, plain in zip(chunk, plain_keys, strict=True):
                results[original] = list(by_plain.get(plain, []))
    except sqlite3.OperationalError:
        return results
    finally:
        _close_if_temporary(conn, db_path)

    return results


@_one_generation_lookup
def search_esum_batch(
    words: list[str],
    *,
    db_path: str | Path | None = None,
) -> dict[str, list[dict]]:
    """Exact-lemma ЕСУМ meta hits for many words (no FTS body scan)."""
    requested = list(dict.fromkeys(str(word) for word in words if str(word).strip()))
    results: dict[str, list[dict]] = {word: [] for word in requested}
    if not requested:
        return results

    conn = None
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return results

    try:
        if not _table_columns("esum_etymology_meta", db_path):
            return results
        for start in range(0, len(requested), 400):
            chunk = requested[start:start + 400]
            values = ", ".join("(?)" for _ in chunk)
            rows = conn.execute(
                f"""
                WITH requested(word) AS (VALUES {values}),
                ranked AS (
                    SELECT
                        requested.word AS requested_word,
                        meta.id,
                        meta.lemma,
                        meta.etymology_text,
                        meta.cognates,
                        meta.vol,
                        meta.page,
                        meta.source,
                        ROW_NUMBER() OVER (
                            PARTITION BY requested.word
                            ORDER BY meta.vol, meta.page, meta.lemma
                        ) AS result_order
                    FROM requested
                    JOIN esum_etymology_meta AS meta
                      ON meta.lemma = requested.word COLLATE NOCASE
                )
                SELECT * FROM ranked
                WHERE result_order <= 1
                """,
                chunk,
            ).fetchall()
            for row in rows:
                item = dict(row)
                requested_word = item.pop("requested_word")
                item.pop("result_order", None)
                results[requested_word].append(item)
    except sqlite3.OperationalError:
        return results
    finally:
        _close_if_temporary(conn, db_path)

    return results


@_one_generation_lookup
def search_slovnyk_me_entries_batch(
    words: list[str],
    *,
    dictionaries: list[str] | tuple[str, ...] | None = None,
    db_path: str | Path | None = None,
) -> dict[str, list[dict]]:
    """Exact ``normalized_word`` hits on curated slovnyk.me entries (batched).

    Missing table → empty hits (production sources.db may not ship the table).
    Overlap-blocked dictionaries are excluded, matching single-word search;
    ``dictionaries`` narrows the rest (the first hit per word is by row id, so a
    caller that reads one gloss must name the explanatory dictionary it means).
    """
    requested = list(dict.fromkeys(str(word) for word in words if str(word).strip()))
    results: dict[str, list[dict]] = {word: [] for word in requested}
    if not requested:
        return results

    conn = None
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return results

    try:
        if not _table_columns("slovnyk_me_entries", db_path):
            return results
        blocked = tuple(slovnyk_me.OVERLAP_BLOCKED_DICTS)
        block_filter = ""
        block_params: list[object] = []
        if dictionaries:
            allowed = _resolved_slovnyk_dicts(dictionaries)
            if not allowed:
                return results
            block_filter = f" AND dictionary.dictionary_slug IN ({','.join('?' for _ in allowed)})"
            block_params = allowed
        elif blocked:
            block_filter = (
                f" AND dictionary.dictionary_slug NOT IN "
                f"({','.join('?' for _ in blocked)})"
            )
            block_params = list(blocked)

        for start in range(0, len(requested), 400):
            chunk = requested[start:start + 400]
            normalized = [slovnyk_me.normalize_word(word) for word in chunk]
            # Map normalized form back to original request keys (first wins).
            originals_by_norm: dict[str, list[str]] = {}
            for original, norm in zip(chunk, normalized, strict=True):
                if not norm:
                    continue
                originals_by_norm.setdefault(norm, []).append(original)
            norms = list(originals_by_norm)
            if not norms:
                continue
            values = ", ".join("(?)" for _ in norms)
            rows = conn.execute(
                f"""
                WITH requested(word) AS (VALUES {values}),
                ranked AS (
                    SELECT
                        requested.word AS requested_word,
                        dictionary.*,
                        ROW_NUMBER() OVER (
                            PARTITION BY requested.word
                            ORDER BY dictionary.id
                        ) AS result_order
                    FROM requested
                    JOIN slovnyk_me_entries AS dictionary
                      ON dictionary.normalized_word = requested.word
                    WHERE 1=1{block_filter}
                )
                SELECT * FROM ranked
                WHERE result_order <= 1
                """,
                (*norms, *block_params),
            ).fetchall()
            by_norm: dict[str, list[dict]] = {norm: [] for norm in norms}
            for row in rows:
                item = dict(row)
                norm = item.pop("requested_word")
                item.pop("result_order", None)
                by_norm.setdefault(norm, []).append(
                    _normalize_slovnyk_row(item, norm)
                )
            for norm, originals in originals_by_norm.items():
                hits = by_norm.get(norm, [])
                for original in originals:
                    results[original] = list(hits)
    finally:
        _close_if_temporary(conn, db_path)

    return results


def _strip_combining_acute(value: str) -> str:
    """Remove U+0301 combining acute from a dictionary headword or query."""
    return value.replace("\u0301", "")


def clip_quote_safe(text: str, max_chars: int = 500, *, ellipsis: str = "") -> str:
    """Clip *text* to at most *max_chars*, keeping Ukrainian guillemets «» balanced.

    If truncating at *max_chars* cuts off inside a quoted section, leaving an
    unclosed opening guillemet «, the quote is balanced by closing with »
    (or removing a trailing orphan «).
    """
    if not text:
        return ""
    if max_chars <= 0:
        return ""
    if len(text) <= max_chars:
        return text

    target_len = max_chars
    if ellipsis:
        target_len = max(0, max_chars - len(ellipsis))

    raw_clip = text[:target_len]
    stripped = raw_clip.rstrip()
    if stripped.endswith("«"):
        stripped = stripped[:-1].rstrip()
        return (stripped + ellipsis) if stripped else ""

    if ellipsis:
        stripped += ellipsis

    open_count = stripped.count("«")
    close_count = stripped.count("»")
    if open_count > close_count:
        stripped += "»" * (open_count - close_count)

    return stripped


quote_safe_clip = clip_quote_safe


def _escape_fts5_phrase(term: str) -> str:
    """Build a safe FTS5 phrase query for a user-supplied term."""
    cleaned = term.replace("\x00", " ").replace('"', " ").strip()
    if not cleaned:
        return ""
    return f'"{cleaned}"'


def _outside_loaded_esum_volume(query: str, volume: int | None) -> bool:
    """Avoid misleading body-text hits for headwords outside staged volumes."""
    if volume != 1:
        return False
    normalized = query.strip().lower()
    if not normalized or not normalized.replace("'", "").replace("’", "").isalpha():
        return False
    return not normalized.startswith(("а", "б", "в", "г", "ґ"))


def _single_loaded_esum_volume(conn: sqlite3.Connection) -> int | None:
    rows = _reader_metadata(conn, "esum_volumes", lambda: conn.execute(
        "SELECT DISTINCT vol FROM esum_etymology_meta ORDER BY vol LIMIT 2"
    ).fetchall())
    if len(rows) == 1:
        return int(rows[0]["vol"])
    return None


_SQLITE_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def _esum_stressed_lemmas(conn: SQLiteConnection) -> list[tuple[str, str]]:
    return sorted(
        (lemma.replace("\u0301", "").translate(_SQLITE_ASCII_LOWER), lemma)
        for (lemma,) in conn.execute(
            "SELECT DISTINCT lemma FROM esum_etymology_meta WHERE instr(lemma, char(0x301)) > 0"
        )
    )


def _esum_lemma_where(
    conn: SQLiteConnection, query_variants: list[str], clean_query: str, prefix: bool,
) -> tuple[str, list[object]]:
    # Published stores index the original lemma. Resolve only the spellings
    # that the old stress-stripping SQL could match beyond that index.
    aliases: list[str] = []
    use_index = getattr(conn, "generation_metadata", None) is not None and not any(
        character in clean_query for character in "%_\0"
    )
    if use_index:
        lemmas = _reader_metadata(conn, "esum_stressed_lemmas", lambda: _esum_stressed_lemmas(conn))
        key = clean_query.translate(_SQLITE_ASCII_LOWER)
        start = bisect_left(lemmas, (key, ""))
        for index in range(start, len(lemmas)):
            folded, lemma = lemmas[index]
            if folded != key and (not prefix or not folded.startswith(key)):
                break
            aliases.append(lemma)
            if len(aliases) > 512:
                # Bound bind variables for broad prefixes on older SQLite builds.
                use_index = False
                break

    exact = list(dict.fromkeys([*query_variants, *aliases])) if use_index else query_variants
    placeholders = ",".join("?" for _ in exact)
    folded_sql = "lemma" if use_index else "replace(lemma, char(0x301), '')"
    where = f"lemma IN ({placeholders}) OR {folded_sql} = ? COLLATE NOCASE"
    params: list[object] = [*exact, clean_query]
    if prefix:
        where += " OR lemma LIKE ? COLLATE NOCASE"
        params.append(f"{clean_query}%")
        if not use_index:
            where += f" OR {folded_sql} LIKE ? COLLATE NOCASE"
            params.append(f"{clean_query}%")
    return f"({where})", params


def _goroh_override_for_esum(conn: sqlite3.Connection, lemma: str) -> dict[str, str] | None:
    if not garbled_esum_entry(lemma):
        return None
    try:
        row = conn.execute(
            """
            SELECT etymology_text, source_url
            FROM goroh_etymology
            WHERE requested_lemma = ? AND etymology_text != ''
            LIMIT 1
            """,
            (lemma,),
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    if not row or not row["etymology_text"]:
        return None
    return {
        "etymology_text": trim_curated_goroh_text(row["etymology_text"], lemma),
        "source": "Горох (за ЕСУМ)",
        "source_url": row["source_url"],
    }


def _clean_garbled_esum_results(conn: sqlite3.Connection, rows: list[dict]) -> list[dict]:
    cleaned: list[dict] = []
    for row in rows:
        lemma = str(row.get("lemma") or "")
        if not garbled_esum_entry(lemma):
            if has_mojibake_marker(str(row.get("etymology_text") or "")):
                continue
            cleaned.append(row)
            continue
        item = dict(row)
        override = _goroh_override_for_esum(conn, lemma)
        if override:
            item.update(override)
        else:
            item["etymology_text"] = strip_garbled_tail(str(item.get("etymology_text") or ""), lemma)
            if has_mojibake_marker(str(item.get("etymology_text") or "")):
                continue
            item["source"] = f"{item.get('source') or 'ЕСУМ'} (garbled tail stripped)"
        cleaned.append(item)
    return cleaned


def _esum_match_tier(query: str, lemma: str) -> int:
    """Return ranking tier for ESUM lemma matches (0=exact, 1=prefix, 2=contains, 3=body)."""
    q = _fold_dict_key(query)
    l = _fold_dict_key(lemma)
    if not q or not l:
        return 0
    if l == q:
        return 0
    if l.startswith(q):
        return 1
    if q in l:
        return 2
    return 3


@_one_generation_lookup
def search_esum(
    query: str,
    volume: int | None = None,
    limit: int = 5,
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Search ЕСУМ etymology entries.

    Exact lemma matches are returned first, followed by FTS5 body matches.
    Volume can be restricted for staged ingestion; #1662 loads volume 1 only.
    """
    try:
        conn = _get_conn() if db_path is None else _thread_reader(Path(db_path))
        if not _columns_on(conn, "esum_etymology") or not _columns_on(conn, "esum_etymology_meta"):
            return []
        loaded_volume = volume if volume is not None else _single_loaded_esum_volume(conn)
        if _outside_loaded_esum_volume(query, loaded_volume):
            return []

        limit = max(1, min(limit, 20))
        clean_query = _fold_dict_key(query)
        if not clean_query:
            return []

        query_variants = list(dict.fromkeys([
            query.strip(),
            clean_query,
            clean_query.capitalize(),
            clean_query.upper(),
            query.replace("\u0301", "").strip(),
        ]))
        fuzzy_query_is_safe = _dictionary_fuzzy_query_is_safe(clean_query)
        meta_where, meta_params = _esum_lemma_where(cast(SQLiteConnection, conn), query_variants, clean_query, fuzzy_query_is_safe)
        meta_vol_filter = ""
        if volume is not None:
            meta_vol_filter = " AND vol = ?"
            meta_params.append(volume)
        meta_params.append(limit * 3)

        meta_rows = conn.execute(
            f"""
            SELECT id AS rowid, lemma, etymology_text, cognates, vol, page, source
            FROM esum_etymology_meta
            WHERE {meta_where}{meta_vol_filter}
            ORDER BY vol, page, lemma
            LIMIT ?
            """,
            tuple(meta_params),
        ).fetchall()

        candidates: dict[int, dict] = {}
        for row in meta_rows:
            item = dict(row)
            item["source"] = item.get("source") or "ЕСУМ"
            candidates[item["rowid"]] = item

        fts_query = _escape_fts5_phrase(clean_query) if fuzzy_query_is_safe else ""
        if fts_query:
            fts_params: list[object] = [fts_query]
            fts_vol_filter = ""
            if volume is not None:
                fts_vol_filter = " AND vol = ?"
                fts_params.append(volume)
            fts_params.append(max(limit * 4, 30))

            fts_rows = conn.execute(
                f"""
                SELECT rowid, lemma, etymology_text, cognates, vol, page
                FROM esum_etymology
                WHERE esum_etymology MATCH ?{fts_vol_filter}
                ORDER BY rank, rowid
                LIMIT ?
                """,
                tuple(fts_params),
            ).fetchall()
            for idx, row in enumerate(fts_rows):
                rowid = row["rowid"]
                if rowid not in candidates:
                    item = dict(row)
                    item["source"] = "ЕСУМ"
                    item["_fts_order"] = idx
                    candidates[rowid] = item

        if not candidates:
            return []

        cleaned = _clean_garbled_esum_results(conn, list(candidates.values()))
        cleaned.sort(
            key=lambda row: (
                _esum_match_tier(query, row.get("lemma", "")),
                row.get("_fts_order", 0),
                int(row.get("vol") or 0),
                int(row.get("page") or 0),
                len(str(row.get("lemma") or "")),
                str(row.get("lemma") or ""),
            )
        )
        for item in cleaned:
            item.pop("_fts_order", None)

        return cleaned[:limit]
    except FileNotFoundError:
        return []


def translate_en_uk(
    word: str,
    limit: int = 10,
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Look up English→Ukrainian translation in Балла."""
    return _dict_lookup("balla_en_uk", word, limit, db_path=db_path)


def search_idioms(word: str, limit: int = 10) -> list[dict]:
    """Look up idioms, preferring structured official DictUA results."""
    ulif_results = search_ulif_dictua_sections(word, "phraseology", limit=limit)
    fallback = _dict_lookup("frazeolohichnyi", word, limit)
    return (ulif_results + fallback)[:limit]


def search_synonyms(word: str, limit: int = 20) -> list[dict]:
    """Look up synonyms, preferring structured official DictUA results."""
    ulif_results = search_ulif_dictua_sections(word, "synonyms", limit=limit)
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return ulif_results

    # Search in the 'words' field (comma-separated synset members)
    try:
        rows = conn.execute(
            "SELECT * FROM ukrajinet WHERE words LIKE ? COLLATE NOCASE LIMIT ?",
            (f"%{word}%", limit),
        ).fetchall()
    except sqlite3.OperationalError:
        return ulif_results
    return (ulif_results + [dict(r) for r in rows])[:limit]


def query_cefr_level(
    word: str,
    limit: int = 5,
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Look up CEFR level for a word in PULS vocabulary."""
    return _dict_lookup("puls_cefr", word, limit=limit, db_path=db_path)


def query_cefr_levels(
    words: list[str],
    *,
    db_path: str | Path | None = None,
) -> dict[str, list[dict]]:
    """Return a PULS CEFR hit only when the folded headword is the folded word.

    ``_batch_dict_lookup`` still falls through to a prefix ``LIKE``. A level
    counts only when :func:`_fold_dict_key` of the headword equals
    :func:`_fold_dict_key` of the requested word — the same fold the MCP
    ``query_cefr_level`` filter uses. ``будь`` must not report ``будь-який``.
    Any other row is the existing empty list. Other dictionaries keep the
    prefix fallback.
    """
    found = _batch_dict_lookup("puls_cefr", words, limit=1, db_path=db_path)
    exact: dict[str, list[dict]] = {}
    for word, hits in found.items():
        folded = _fold_dict_key(word)
        exact[word] = [hit for hit in hits if _fold_dict_key(str(hit.get("word") or "")) == folded]
    return exact


def search_style_guide(
    word: str,
    limit: int = 5,
    *,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Look up calques/Russianisms in Антоненко-Давидович style guide.

    Headwords are often multi-word phrases ("Приймати участь", "На
    протязі"), so matching is case-insensitive (Cyrillic-safe, unlike SQL
    `COLLATE NOCASE`) and phrase-substring in headwords as well as body
    text matches — see :func:`_dict_lookup_contains`.
    """
    try:
        conn = _get_conn() if db_path is None else _thread_reader(Path(db_path))
    except FileNotFoundError:
        return []
    rows = _dict_lookup_contains(conn, "style_guide", word, limit)
    for row in rows:
        row["source"] = row.get("source") or "Антоненко-Давидович"
    return rows


def search_ua_gec_errors(
    query: str,
    *,
    tag_filter: list[str] | None = None,
    limit: int = 10,
    require_native_author: bool = False,
) -> list[dict]:
    """Look up russianisms/calques in UA-GEC corpus."""
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return []

    # Whole learner/source sentences are valid inputs here.  Passing them
    # directly to FTS5 lets ordinary quotes, operators, or punctuation become
    # MATCH syntax (and an unmatched quote raises a terminal SQLite error).
    # Treat the exact supplied text as a literal phrase, as the sibling ESUM
    # lookup already does, and fail closed to no results for empty punctuation.
    fts_query = _escape_fts5_phrase(query)
    if not fts_query:
        return []

    # error_type exists in BOTH the FTS table (f) and the data table (m), so
    # every non-FTS predicate must carry its table alias — an unqualified
    # `error_type IN (...)` raises "ambiguous column name". Build each clause
    # already-qualified instead of prefixing the whole WHERE with `f.` (which
    # only attached to the first clause and left the rest ambiguous).
    where_clauses = ["f.ua_gec_errors_fts MATCH ?"]
    params = [fts_query]

    if tag_filter:
        placeholders = ",".join("?" for _ in tag_filter)
        where_clauses.append(f"m.error_type IN ({placeholders})")
        params.extend(tag_filter)

    if require_native_author:
        where_clauses.append("m.is_native = 1")

    where_stmt = " AND ".join(where_clauses)

    sql = f"""
        SELECT m.error, m.correct, m.error_type, m.doc_id, m.is_native, m.source_lang
        FROM ua_gec_errors_fts f
        JOIN ua_gec_errors m ON f.rowid = m.id
        WHERE {where_stmt}
        ORDER BY f.rank
        LIMIT ?
    """
    params.append(limit)

    rows = conn.execute(sql, tuple(params)).fetchall()
    return [dict(r) for r in rows]


@_one_generation_lookup
def ua_gec_error_types() -> frozenset[str]:
    """Every stored UA-GEC ``error_type``: the values ``tag_filter`` can name."""
    return _store_name_set("SELECT DISTINCT error_type FROM ua_gec_errors")


def unresolved_slovnyk_dicts(dictionaries: list[object] | tuple[object, ...]) -> list[str]:
    """Requested slovnyk.me dictionaries this search cannot read, one phrase each.

    Unknown slugs and dictionaries blocked in favour of a local tool are both
    skipped by ``_search_slovnyk_me_db`` and ``slovnyk_me.fetch_entries``, so a
    miss says nothing about them (#13469).
    """
    unresolved: list[str] = []
    for slug in dictionaries:
        canonical = slovnyk_me.resolve_dict_slug(slug) if isinstance(slug, str) else ""
        if canonical in slovnyk_me.OVERLAP_BLOCKED_DICTS:
            unresolved.append(f"{slug!r} (use {slovnyk_me.OVERLAP_BLOCKED_DICTS[canonical]})")
        elif canonical not in slovnyk_me.SLOVNYK_ME_DICTS:
            unresolved.append(f"unknown {slug!r}")
    return unresolved


def _normalize_slovnyk_row(row: dict, query: str) -> dict:
    row = slovnyk_me.clean_stored_entry_row(row)
    row["is_modern"] = bool(row.get("is_modern"))
    row["is_dialect"] = bool(row.get("is_dialect"))
    row["is_russianism"] = bool(row.get("is_russianism"))
    row["sovietization_risk"] = int(row.get("sovietization_risk") or 0)
    row["score"] = float(row.get("score") or slovnyk_me.score_slovnyk_row(row, query))
    row.setdefault("source", "slovnyk.me")
    return row


def _resolved_slovnyk_dicts(dictionaries: list[str] | tuple[str, ...] | None) -> list[str]:
    if not dictionaries:
        return []
    resolved: list[str] = []
    for slug in dictionaries:
        canonical = slovnyk_me.resolve_dict_slug(slug)
        if canonical in slovnyk_me.OVERLAP_BLOCKED_DICTS:
            continue
        if canonical not in resolved:
            resolved.append(canonical)
    return resolved


@_one_generation_lookup
def _search_slovnyk_me_db(
    query: str,
    *,
    limit: int,
    dictionaries: list[str] | tuple[str, ...] | None,
    db_path: str | Path | None = None,
) -> list[dict]:
    conn = None
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return []
    try:
        if not _table_columns("slovnyk_me_entries", db_path):
            return []

        variants = slovnyk_me.query_variants(query)
        normalized_variants = [slovnyk_me.normalize_word(variant) for variant in variants]
        dicts = _resolved_slovnyk_dicts(dictionaries)

        dict_filter = ""
        dict_params: list[object] = []
        if dicts:
            dict_filter = f" AND dictionary_slug IN ({','.join('?' for _ in dicts)})"
            dict_params = [*dicts]
        elif dictionaries:
            return []
        else:
            blocked = tuple(slovnyk_me.OVERLAP_BLOCKED_DICTS)
            dict_filter = f" AND dictionary_slug NOT IN ({','.join('?' for _ in blocked)})"
            dict_params = [*blocked]

        seen_ids: set[int] = set()
        rows: list[dict] = []

        def add_fetched(fetched: list[sqlite3.Row]) -> None:
            for fetched_row in fetched:
                item = dict(fetched_row)
                row_id = int(item["id"])
                if row_id in seen_ids:
                    continue
                seen_ids.add(row_id)
                rows.append(_normalize_slovnyk_row(item, query))

        placeholders = ",".join("?" for _ in normalized_variants)
        exact = conn.execute(
            f"""
            SELECT *
            FROM slovnyk_me_entries
            WHERE normalized_word IN ({placeholders}){dict_filter}
            LIMIT ?
            """,
            (*normalized_variants, *dict_params, limit),
        ).fetchall()
        add_fetched(exact)

        if len(rows) < limit:
            prefix_where = " OR ".join("normalized_word LIKE ?" for _ in normalized_variants)
            prefix_params = [f"{variant}%" for variant in normalized_variants]
            prefix = conn.execute(
                f"""
                SELECT *
                FROM slovnyk_me_entries
                WHERE ({prefix_where}){dict_filter}
                LIMIT ?
                """,
                (*prefix_params, *dict_params, limit),
            ).fetchall()
            add_fetched(prefix)

        if len(rows) < limit and _table_columns("slovnyk_me_entries_fts", db_path):
            fts_query = _escape_fts5_phrase(query)
            if fts_query:
                try:
                    fts = conn.execute(
                        f"""
                        SELECT e.*, bm25(slovnyk_me_entries_fts) AS fts_rank
                        FROM slovnyk_me_entries_fts
                        JOIN slovnyk_me_entries e ON e.id = slovnyk_me_entries_fts.rowid
                        WHERE slovnyk_me_entries_fts MATCH ?{dict_filter}
                        ORDER BY fts_rank
                        LIMIT ?
                        """,
                        (fts_query, *dict_params, limit),
                    ).fetchall()
                    add_fetched(fts)
                except sqlite3.OperationalError:
                    pass

        rows.sort(key=lambda row: row["score"], reverse=True)
        return rows[:limit]
    finally:
        _close_if_temporary(conn, db_path)


@_one_generation_lookup
def _dictionaries_not_recorded_missing(
    query: str,
    dictionaries: list[str] | tuple[str, ...] | None,
    db_path: str | Path | None,
) -> list[str]:
    """Dictionaries a live fetch may still try: those without a recorded 404 for every query variant.

    ``slovnyk_me_lookup_misses`` holds the cache's observed 404s; asking slovnyk.me
    again would only repeat a known answer. A missing table records nothing.
    """
    candidates = list(dictionaries or slovnyk_me.DEFAULT_SLOVNYK_ME_DICTS)
    try:
        conn = _get_conn_for(db_path)
    except FileNotFoundError:
        return candidates
    try:
        if not _table_columns("slovnyk_me_lookup_misses", db_path):
            return candidates
        variants = [slovnyk_me.normalize_word(v) for v in slovnyk_me.query_variants(query)]
        marks = ",".join("?" for _ in variants)
        missed: dict[str, set[str]] = {}
        for slug, word in conn.execute(
            f"SELECT dictionary_slug, normalized_word FROM slovnyk_me_lookup_misses "
            f"WHERE normalized_word IN ({marks})",
            variants,
        ):
            missed.setdefault(slug, set()).add(word)
        return [
            slug for slug in candidates
            if missed.get(slovnyk_me.resolve_dict_slug(slug), set()) < set(variants)
        ]
    except sqlite3.OperationalError:
        return candidates
    finally:
        _close_if_temporary(conn, db_path)


def search_slovnyk_me(
    query: str,
    limit: int = 10,
    dictionaries: list[str] | tuple[str, ...] | None = None,
    *,
    live: bool = False,
    db_path: str | Path | None = None,
) -> list[dict]:
    """Search curated slovnyk.me rows, optionally falling back to live direct pages.

    `live=True` fetches only /dict/{slug}/{word} pages for the explicit query
    and known variants. It does not call slovnyk.me /search and does not crawl
    sitemaps. Use :func:`search_slovnyk_me_with_status` where an outage must not
    read as "no results" (#9005).
    """
    rows, _outages = search_slovnyk_me_with_status(
        query, limit, dictionaries, live=live, db_path=db_path
    )
    return rows


@_one_generation_lookup
def search_slovnyk_me_with_status(
    query: str,
    limit: int = 10,
    dictionaries: list[str] | tuple[str, ...] | None = None,
    *,
    live: bool = False,
    db_path: str | Path | None = None,
) -> tuple[list[dict], list[dict]]:
    """:func:`search_slovnyk_me` plus the live fetches that failed (#9005).

    Returns ``(rows, outages)``; ``outages`` lists one record per live direct-entry
    fetch that failed (see ``slovnyk_me.fetch_entries``). Empty ``rows`` with
    non-empty ``outages`` means "unavailable", never "not found".
    """
    outages: list[dict] = []
    limit = max(1, min(limit, 20))
    rows = _search_slovnyk_me_db(
        query,
        limit=limit,
        dictionaries=dictionaries,
        db_path=db_path,
    )
    if len(rows) >= limit or not live:
        return rows[:limit], outages

    live_dictionaries = _dictionaries_not_recorded_missing(query, dictionaries, db_path)
    if not live_dictionaries:
        return rows[:limit], outages
    live_rows = [
        _normalize_slovnyk_row(row, query)
        for row in slovnyk_me.fetch_entries(
            query,
            dictionaries=live_dictionaries,
            limit=limit - len(rows),
            outages=outages,
        )
    ]
    seen = {
        (row.get("dictionary_slug", ""), row.get("source_url", ""))
        for row in rows
    }
    for row in live_rows:
        key = (row.get("dictionary_slug", ""), row.get("source_url", ""))
        if key not in seen:
            seen.add(key)
            rows.append(row)
    rows.sort(key=lambda row: row["score"], reverse=True)
    return rows[:limit], outages


def _json_object(value: object) -> dict[str, object]:
    try:
        decoded = yaml.safe_load(str(value or "{}"))
    except yaml.YAMLError:
        return {}
    return decoded if isinstance(decoded, dict) else {}


def _json_string_list(value: object) -> list[str]:
    try:
        decoded = yaml.safe_load(str(value or "[]"))
    except yaml.YAMLError:
        return []
    return [str(item) for item in decoded] if isinstance(decoded, list) else []


def _sum20_sources_reader(path: Path) -> SQLiteConnection:
    # Import verification queries an unsealed candidate before closing its last
    # connection. A pooled reader would keep that candidate's WAL sidecar alive.
    if _is_readonly_generation(path, path.stat().st_mode):
        return cast(SQLiteConnection, _thread_reader(path, slot="sources"))
    return cast(SQLiteConnection, open_readonly(path))


def query_sum20(query: str, *, db_path: str | Path | None = None) -> list[dict]:
    """Return every exact-matching СУМ-20 article: official records, then served mirror records.

    Both collections are populated only by explicit offline writers; this
    reader has no live fallback. Official records carry their stored ``wordid``
    provenance. Imported mirror records follow ``sum20-mirror-rule-v1``
    (``scripts.wiki.sum20_mirror``) and carry their mirror URL, fetch time and
    ``official_relation``; they never use the official ``source_id``.
    An omitted ``db_path`` uses ``data/lexdata.db`` when that file already holds
    ``sum20_articles``; otherwise it uses the read-only sources collection.
    ``LEXDATA_DB_PATH`` is exclusive and never falls back.
    """
    normalized_lookup_key = normalize_sum20_lookup(query)
    if not normalized_lookup_key:
        return []
    from scripts.lexicon.sum20_store import open_sum20

    conn = open_sum20(db_path, repository_root=PROJECT_ROOT, borrow_sources=_sum20_sources_reader)
    try:
        columns = _columns_on(conn, "sum20_articles")
        if not columns:
            return _sum20_mirror_records(conn, db_path, normalized_lookup_key)
        where = sum20_live_article_where(columns, prefix=False)
        articles = conn.execute(
            f"SELECT * FROM sum20_articles WHERE {where} ORDER BY wordid",
            (normalized_lookup_key,),
        ).fetchall()
        records: list[dict] = []
        for article in articles:
            article_id = int(article["id"])
            senses = [
                {
                    "sense_order": int(sense["sense_order"]),
                    "definition": str(sense["definition"]),
                    "register_labels": _json_string_list(sense["register_labels"]),
                }
                for sense in conn.execute(
                    """
                    SELECT sense_order, definition, register_labels
                    FROM sum20_senses
                    WHERE article_id = ?
                    ORDER BY sense_order
                    """,
                    (article_id,),
                ).fetchall()
            ]
            citations = [
                {
                    "sense_ref": int(citation["sense_ref"]),
                    "order": int(citation["order"]),
                    "citation_text": str(citation["citation_text"]),
                    "parsed_bib_fields": _json_object(citation["parsed_bib_fields"]),
                }
                for citation in conn.execute(
                    """
                    SELECT sense_ref, "order", citation_text, parsed_bib_fields
                    FROM sum20_citations
                    WHERE article_id = ?
                    ORDER BY "order"
                    """,
                    (article_id,),
                ).fetchall()
            ]
            records.append(
                {
                    "source_id": SUM20_SOURCE_ID,
                    "source_role": "official",
                    "source_record_id": str(article["wordid"]),
                    "headword": str(article["headword"]),
                    "stressed_headword": str(article["stressed_headword"]),
                    "pos": str(article["pos"]),
                    "grammar": str(article["grammar"]),
                    "article_text": str(article["article_text"]),
                    "senses": senses,
                    "citations": citations,
                    "official_url": str(article["official_url"]),
                    "retrieved_at": str(article["fetched_at"]),
                    "content_sha256": str(article["content_sha256"]),
                    "parser_version": str(article["parser_version"] or SUM20_PARSER_VERSION),
                    "status": "ok",
                    "attribution_label": SUM20_ATTRIBUTION_LABEL,
                }
            )
        records.extend(_sum20_mirror_records(conn, db_path, normalized_lookup_key))
        return records
    finally:
        if getattr(conn, "generation_metadata", None) is None:
            conn.close()


def _sum20_mirror_records(official, db_path: str | Path | None, key: str) -> list[dict]:
    """Served mirror records, judged against the official rows ``official`` returned (sum20-mirror-rule-v1)."""
    from scripts.lexicon.sum20_store import open_sum20_mirror
    from scripts.wiki.sum20_mirror import mirror_records

    mirror = open_sum20_mirror(official, db_path, repository_root=PROJECT_ROOT, borrow_sources=_sum20_sources_reader)
    if mirror is None:
        return []
    if mirror is official:
        records = mirror_records(official, key)
    else:
        try:
            records = mirror_records(mirror, key, official)
        finally:
            if getattr(mirror, "generation_metadata", None) is None:
                mirror.close()
    for record in records:
        if "article_text" in record:
            record["article_text"] = slovnyk_me.clean_stored_entry_text(str(record.get("article_text") or ""))
        for sense in record.get("senses") or ():
            if isinstance(sense, dict) and "definition" in sense:
                sense["definition"] = slovnyk_me.clean_stored_entry_text(str(sense.get("definition") or ""))
    return records


def _heritage_text(hit: dict) -> str:
    return str(
        hit.get("definition")
        or hit.get("etymology_text")
        or hit.get("snippet")
        or hit.get("text")
        or ""
    )


def _heritage_match_tier(query: str, headword: str) -> int:
    """Return ranking tier for heritage matches (0=exact, 1=prefix, 2=contains, 3=body)."""
    q = _fold_dict_key(query)
    w = _fold_dict_key(headword)
    if not q or not w:
        return 0
    if w == q:
        return 0
    if w.startswith(q) or q.startswith(w):
        return 1
    if q in w or w in q:
        return 2
    return 3


@_one_generation_lookup
def search_heritage(
    query: str,
    limit: int = 10,
    *,
    include_live_slovnyk: bool = False,
    db_path: str | Path | None = None,
    outages: list[dict] | None = None,
) -> list[dict]:
    """Merge heritage-defense evidence for a Ukrainian headword.

    Sources are deliberately kept separate: this calls the existing
    Грінченко, ЕСУМ, slovnyk.me, and style-guide lookup functions rather
    than re-ingesting those dictionaries into a combined table.
    """
    limit = max(1, min(limit, 20))
    rows: list[dict] = []

    for hit in search_grinchenko_1907(query, limit=5, db_path=db_path):
        text = _heritage_text(hit)
        rows.append({
            "query": query,
            "source_family": "grinchenko",
            "source": hit.get("source", "Грінченко"),
            "word": hit.get("word", ""),
            "text": text,
            "explanation_language": "ru",
            "notice": GRINCHENKO_EXPLANATION_NOTICE,
            "classification": "pre_soviet_ukrainian_attestation",
            "is_authentic_ukrainian": True,
            "is_russianism": False,
            "is_modern": False,
            "is_dialect": "діал" in text.lower(),
            "sovietization_risk": 0,
            "evidence_tags": ["pre_soviet", "lexicographic"],
            "score": 96.0,
        })

    for hit in search_esum(query, limit=5, db_path=db_path):
        text = _heritage_text(hit)
        cognates = str(hit.get("cognates", ""))
        tags = ["etymology"]
        score = 92.0
        if "псл" in text.lower() or "псл" in cognates.lower():
            tags.append("proto_slavic")
            score += 5.0
        rows.append({
            "query": query,
            "source_family": "esum",
            "source": hit.get("source", "ЕСУМ"),
            "word": hit.get("lemma", ""),
            "text": text,
            "classification": "etymological_attestation",
            "is_authentic_ukrainian": True,
            "is_russianism": False,
            "is_modern": False,
            "is_dialect": False,
            "sovietization_risk": 0,
            "evidence_tags": tags,
            "score": score,
        })

    slovnyk_rows, slovnyk_outages = search_slovnyk_me_with_status(
        query,
        limit=limit,
        dictionaries=slovnyk_me.HERITAGE_SLOVNYK_ME_DICTS,
        live=include_live_slovnyk,
        db_path=db_path,
    )
    if outages is not None:
        # #9005: a live slovnyk.me failure is reported to the caller, never read as "no heritage evidence".
        outages.extend(slovnyk_outages)
    for hit in slovnyk_rows:
        is_russianism = bool(hit.get("is_russianism"))
        is_dialect = bool(hit.get("is_dialect"))
        is_modern = bool(hit.get("is_modern"))
        if is_russianism:
            classification = "potential_russianism_or_calque"
            score = 25.0
        elif is_dialect:
            classification = "regional_or_historical_ukrainian_attestation"
            score = 88.0
        elif is_modern:
            classification = "modern_ukrainian_attestation"
            score = 82.0
        else:
            classification = "dictionary_attestation"
            score = 72.0
        score -= 5.0 * int(hit.get("sovietization_risk") or 0)
        rows.append({
            "query": query,
            "source_family": "slovnyk_me",
            "source": hit.get("dictionary_label", "slovnyk.me"),
            "word": hit.get("word", ""),
            "text": _heritage_text(hit),
            "url": hit.get("source_url", ""),
            "classification": classification,
            "is_authentic_ukrainian": not is_russianism,
            "is_russianism": is_russianism,
            "is_modern": is_modern,
            "is_dialect": is_dialect,
            "sovietization_risk": int(hit.get("sovietization_risk") or 0),
            "sovietization_keywords": hit.get("sovietization_keywords", ""),
            "use_role": hit.get("use_role", slovnyk_me.DEFAULT_USE_ROLE),
            "evidence_tags": [tag for tag, present in {
                "modern": is_modern,
                "regional_or_historical": is_dialect,
                "possible_russianism": is_russianism,
                "slovnyk_me": True,
            }.items() if present],
            "score": score,
        })

    for hit in search_style_guide(query, limit=3, db_path=db_path):
        rows.append({
            "query": query,
            "source_family": "style_guide",
            "source": hit.get("source", "Антоненко-Давидович"),
            "word": hit.get("word", ""),
            "text": _heritage_text(hit),
            "classification": "potential_russianism_or_calque",
            "is_authentic_ukrainian": False,
            "is_russianism": True,
            "is_modern": False,
            "is_dialect": False,
            "sovietization_risk": 0,
            "evidence_tags": ["style_warning", "possible_russianism"],
            "score": 20.0,
        })

    rows.sort(
        key=lambda row: (
            _heritage_match_tier(query, row.get("word", "")),
            -float(row.get("score", 0.0)),
        )
    )
    return rows[:limit]


def lookup_by_url(url: str) -> dict | None:
    """Look up an external article by URL. Handles www/non-www variants."""
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return None

    normalized = url.replace("://www.", "://")
    row = conn.execute(
        "SELECT * FROM external_articles WHERE url = ? OR url_normalized = ? LIMIT 1",
        (url, normalized),
    ).fetchone()
    return dict(row) if row else None


CONTENT_TABLES = [
    "textbooks", "external_articles", "literary_texts",
    "sum11", "grinchenko", "balla_en_uk", "dmklinger_uk_en",
    "ukrajinet", "wiktionary", "frazeolohichnyi", "puls_cefr", "style_guide",
    "wikipedia", "esum_etymology", "ua_gec_errors", "sum20_articles", "slovnyk_me_entries",
]


def source_count(table: str | None = None) -> int:
    """Return entry count for a table, or total across all tables."""
    if not table:
        # Same tables, same missing-database 0, without a second copy of the scan.
        return sum(list_tables().values())
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return 0
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def list_tables() -> dict[str, int]:
    """Return {table_name: count} for all content tables."""
    try:
        conn = _get_conn()
    except FileNotFoundError:
        return {}

    existing = {
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type in ('table', 'view')"
        ).fetchall()
    }
    return {
        t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in CONTENT_TABLES
        if t in existing
    }


def _write_db_path() -> Path:
    """Resolve the writable store target, preserving a selector symlink for ``store_writer``."""
    from lu_machinery.common.repo_root import main_checkout_root
    from lu_machinery.storage.topology import (
        ENV_SOURCES_DB,
        STORE_FILES,
        ActiveDatabaseNetworkError,
        StoreRefusal,
        is_network_filesystem_path,
        resolve_store,
    )

    override = globals().get("SOURCES_DB_PATH")
    if override is not None and not isinstance(override, _CompatSourcesPath):
        override_path = Path(override)
        if not (
            override_path.name == STORE_FILES["sources"][0]
            and override_path.parent.name == "data"
            and override_path.parent.parent == PROJECT_ROOT
        ):
            return override_path

    resolved = resolve_store("sources", PROJECT_ROOT)
    if isinstance(resolved, StoreRefusal):
        if resolved.reason.startswith("locality_"):
            raise ActiveDatabaseNetworkError(
                "Active sources.db must remain on local storage; "
                f"refused network path ({resolved.reason}). Use repository store."
            )
        if resolved.reason == "store_missing":
            env_override = os.environ.get(ENV_SOURCES_DB)
            if env_override:
                candidate = Path(env_override).expanduser()
                if is_network_filesystem_path(candidate):
                    raise ActiveDatabaseNetworkError(
                        "Active sources.db must remain on local storage; "
                        f"refused network path ({candidate}). Use repository store."
                    )
                return candidate
        raise FileNotFoundError(f"Sources database unavailable ({resolved.reason})")
    if resolved.provenance == "primary_checkout":
        return main_checkout_root(PROJECT_ROOT).resolve() / "data" / STORE_FILES["sources"][0]
    if resolved.provenance == ENV_SOURCES_DB:
        env_override = os.environ.get(ENV_SOURCES_DB)
        if env_override:
            return Path(env_override).expanduser()
    return resolved.path


def main(argv: list[str] | None = None) -> int:
    """Explicit DictUA migration. Reads never call this."""
    import argparse

    parser = argparse.ArgumentParser(description="ULIF DictUA cache maintenance")
    parser.add_argument(
        "--migrate",
        action="store_true",
        help="Atomically rebuild ulif_dictua_entries onto the homonym-safe schema",
    )
    parser.add_argument("--db", type=Path, default=None, help="Path to sources.db")
    args = parser.parse_args(argv)
    if not args.migrate:
        parser.error("pass --migrate; this command does not change a database otherwise")
    path = args.db if args.db is not None else _write_db_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    with store_writer(path) as target:
        conn = _open_conn(target)
        try:
            changed = migrate_ulif_dictua_entries(conn)
        finally:
            conn.close()
    print("migrated" if changed else "already current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
