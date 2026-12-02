#!/usr/bin/env python3
"""Load processed ЕСУМ JSONL into the sources.db FTS5 store."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

try:
    import scripts  # binds the product roots for the installed release
except ModuleNotFoundError:  # run by path: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import scripts  # noqa: F401  (binds the product roots for the installed release)
from lu_machinery.lib.readonly_sqlite import refuse_writable_corpus_database

REPO = Path(__file__).resolve().parents[2]
DEFAULT_JSONL = REPO / "data" / "processed" / "esum_vol1.jsonl"
DEFAULT_DB = None  # Selected by the connection owner at call time.
MIGRATION = REPO / "migrations" / "add_esum_table.sql"



from lu_machinery.storage.generations import GenerationError, store_writer
from lu_machinery.storage.topology import (
    ExplicitStoreWriteTarget,
    StoreRefusal,
    _prepare_store_write_target,
    resolve_store_for_write,
)


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            for key in ("lemma", "vol", "page", "etymology_text"):
                if key not in row:
                    raise ValueError(f"{path}:{line_no}: missing required key {key!r}")
            rows.append(row)
    return rows


def _apply_migration(conn: sqlite3.Connection) -> None:
    conn.executescript(MIGRATION.read_text(encoding="utf-8"))


def _ensure_meta_schema(conn: sqlite3.Connection) -> None:
    columns = {
        row[1] for row in conn.execute("PRAGMA table_info(esum_etymology_meta)")
    }
    if "entry_hash" in columns:
        return
    conn.execute("DROP TABLE IF EXISTS esum_etymology_meta")
    conn.execute("DROP TABLE IF EXISTS esum_etymology")
    _apply_migration(conn)


def _entry_hash(row: dict[str, Any]) -> str:
    text = str(row["etymology_text"]).encode("utf-8")
    return hashlib.sha1(text).hexdigest()


def load_esum(jsonl: Path, db: Path, *, db_role: str = "active", create: bool = False) -> int:
    if db is None and db_role != "active":
        raise ValueError(f"refusing to write the Sources store: --db-role {db_role} requires explicit --db")
    request = _prepare_store_write_target(
        "sources", Path(__file__).resolve().parents[2], intent="create" if create else "update",
        target=None if db is None else ExplicitStoreWriteTarget(db, db_role),
    )
    if isinstance(request, StoreRefusal):
        raise ValueError(request.reason) from None
    db = Path(request.location)
    rows = _load_jsonl(jsonl)
    with store_writer(request.location):
        binding = resolve_store_for_write(
            "sources", Path(__file__).resolve().parents[2], intent="create" if create else "update", target=request,
        )
        if isinstance(binding, StoreRefusal):
            raise ValueError(binding.reason) from None
        db = binding.path
        refuse_writable_corpus_database(str(db))
        conn = sqlite3.connect(binding.sqlite_uri, uri=True)
        try:
            _apply_migration(conn)
            _ensure_meta_schema(conn)
            with conn:
                volumes = sorted({int(row["vol"]) for row in rows})
                placeholders = ",".join("?" for _ in volumes)
                conn.execute(
                    f"DELETE FROM esum_etymology_meta WHERE vol IN ({placeholders})",
                    volumes,
                )
                conn.executemany(
                    """
                    INSERT INTO esum_etymology_meta
                        (lemma, vol, page, entry_hash, etymology_text, cognates, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(lemma, vol, page, entry_hash) DO UPDATE SET
                        etymology_text = excluded.etymology_text,
                        cognates = excluded.cognates,
                        source = excluded.source
                    """,
                    [
                        (
                            str(row["lemma"]),
                            int(row["vol"]),
                            int(row["page"]),
                            _entry_hash(row),
                            str(row["etymology_text"]),
                            json.dumps(row.get("cognates", []), ensure_ascii=False),
                            "ЕСУМ vol. 1",
                        )
                        for row in rows
                    ],
                )
                conn.execute("DELETE FROM esum_etymology")
                conn.execute(
                    """
                    INSERT INTO esum_etymology(rowid, lemma, etymology_text, cognates, vol, page)
                    SELECT id, lemma, etymology_text, cognates, vol, page
                    FROM esum_etymology_meta
                    ORDER BY vol, page, lemma
                    """
                )
            return len(rows)
        finally:
            conn.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Load processed ЕСУМ JSONL into data/sources.db FTS5 tables.\n"
            "Use after scripts/ingest/esum_ingest.py; do not run against unrelated JSONL schemas."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Examples:
  .venv/bin/python scripts/ingest/esum_load.py --jsonl data/processed/esum_vol1.jsonl
  .venv/bin/python scripts/ingest/esum_load.py --jsonl {DEFAULT_JSONL} --db {DEFAULT_DB}

Outputs:
  Applies migrations/add_esum_table.sql and updates esum_etymology_meta plus esum_etymology FTS rows.

Exit codes:
  0 on successful load; >=1 on missing input, invalid JSONL, missing DB, or SQLite failure.

Related:
  GitHub issue #1662; query loaded data through search_esum.
""",
    )
    parser.add_argument(
        "--jsonl",
        type=Path,
        default=DEFAULT_JSONL,
        help=f"Processed ЕСУМ JSONL to load. Default: {DEFAULT_JSONL}",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help=f"SQLite sources.db path to update. Default: {DEFAULT_DB}",
    )
    parser.add_argument("--db-role", choices=("active", "staging", "shadow"), default="active", help="Target role (default: active); staging and shadow require an explicit --db.")
    parser.add_argument("--create-db", action="store_true", help="Permit creation of a staging/shadow database (default: update only)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.jsonl.exists():
        print(f"JSONL file not found: {args.jsonl}", file=sys.stderr)
        return 1
    if args.db is not None and not args.db.exists():  # an omitted --db is selected (or refused) by load_esum
        print(f"SQLite DB not found: {args.db}", file=sys.stderr)
        return 1
    if not MIGRATION.exists():
        print(f"Migration file not found: {MIGRATION}", file=sys.stderr)
        return 1
    loaded = load_esum(args.jsonl, args.db, db_role=getattr(args, "db_role", "active"), create=getattr(args, "create_db", False))
    print(f"Loaded {loaded:,} ЕСУМ entries into {args.db}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (GenerationError, ValueError) as error:
        print(getattr(error, "reason", str(error)), file=sys.stderr)
        raise SystemExit(1) from None
