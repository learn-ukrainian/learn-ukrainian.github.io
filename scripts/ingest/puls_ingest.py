#!/usr/bin/env python3
"""Ingest and verify ``puls_cefr`` from ``data/puls/entries.jsonl``.

Preserves every stored field from ``data/puls/entries.jsonl`` verbatim without
HTML-unescaping, transliterating, splitting variants, or dropping rows.
Live store updates follow ``storage-topology.md`` via ``store_writer`` /
``lu_machinery.storage write`` and never run ``VACUUM``.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

try:
    import scripts  # binds the product roots for the installed release
except ModuleNotFoundError:  # run by path: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import scripts  # noqa: F401  (binds the product roots for the installed release)

from lu_machinery.lib.readonly_sqlite import open_readonly, refuse_writable_corpus_database
from lu_machinery.storage.generations import GenerationError, store_writer
from lu_machinery.storage.topology import (
    ExplicitStoreWriteTarget,
    StoreRefusal,
    _prepare_store_write_target,
    main_checkout_root,
    resolve_store,
    resolve_store_for_write,
)

from scripts.lexicon.puls_levels import CEFR_ORDER

REPO = Path(__file__).resolve().parents[2]
STORED_COLUMNS: tuple[str, ...] = ("word", "guideword", "level", "pos", "type", "text", "source")
PulsRow = tuple[str, str, str, str, str, str, str]

PULS_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS puls_cefr (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    guideword TEXT DEFAULT '',
    level TEXT DEFAULT '',
    pos TEXT DEFAULT '',
    type TEXT DEFAULT '',
    text TEXT NOT NULL DEFAULT '',
    source TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_puls_word ON puls_cefr(word COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_puls_level ON puls_cefr(level);
"""


def default_jsonl_path(repo_root: Path = REPO) -> Path:
    """Resolve ``data/puls/entries.jsonl`` from the primary checkout when in a worktree."""
    local = repo_root / "data" / "puls" / "entries.jsonl"
    if local.is_file():
        return local
    primary = main_checkout_root(repo_root)
    if primary is not None:
        return primary / "data" / "puls" / "entries.jsonl"
    return local


def load_puls_jsonl(jsonl_path: Path) -> list[PulsRow]:
    """Read every non-empty row from ``jsonl_path`` keeping every stored string verbatim."""
    if not jsonl_path.is_file():
        raise FileNotFoundError(f"PULS JSONL not found: {jsonl_path}")
    rows: list[tuple[str, str, str, str, str, str, str]] = []
    with jsonl_path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, 1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{jsonl_path}:{line_no}: malformed JSON: {exc}") from exc
            if not isinstance(entry, dict):
                raise ValueError(f"{jsonl_path}:{line_no}: expected JSON object")
            for required in ("word", "level", "text"):
                if required not in entry or not isinstance(entry[required], str):
                    raise ValueError(f"{jsonl_path}:{line_no}: missing or non-string {required!r}")
            level = entry["level"]
            if level not in CEFR_ORDER:
                raise ValueError(f"{jsonl_path}:{line_no}: invalid CEFR level {level!r}")
            values: list[str] = []
            for col in STORED_COLUMNS:
                val = entry.get(col, "")
                if val is None:
                    val = ""
                if not isinstance(val, str):
                    raise ValueError(f"{jsonl_path}:{line_no}: non-string value for {col!r}")
                values.append(val)
            rows.append((values[0], values[1], values[2], values[3], values[4], values[5], values[6]))
    if not rows:
        raise ValueError(f"{jsonl_path}: file contains no PULS entries")
    return rows


def summarize_rows(rows: Sequence[tuple[str, ...]]) -> dict[str, Any]:
    """Return total rows, row counts by level, unique raw words, and unique words by lowest level."""
    by_level: Counter[str] = Counter()
    word_levels: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        word, level = row[0], row[2]
        by_level[level] += 1
        word_levels[word].add(level)
    words_by_level: Counter[str] = Counter()
    for levels in word_levels.values():
        words_by_level[min(levels, key=lambda lv: CEFR_ORDER.get(lv, 99))] += 1
    ordered_levels = sorted(by_level, key=lambda lv: (CEFR_ORDER.get(lv, 99), lv))
    ordered_word_levels = sorted(words_by_level, key=lambda lv: (CEFR_ORDER.get(lv, 99), lv))
    return {
        "rows": len(rows),
        "rows_by_level": {lv: by_level[lv] for lv in ordered_levels},
        "unique_words": len(word_levels),
        "words_by_level": {lv: words_by_level[lv] for lv in ordered_word_levels},
    }


def check_connection(
    conn: Any,
    file_rows: Sequence[PulsRow],
) -> dict[str, Any]:
    """Compare ``puls_cefr`` on ``conn`` against ``file_rows`` by count, level, and exact row multiset."""
    has_table = conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'puls_cefr'").fetchone()
    if has_table is None:
        file_summary = summarize_rows(file_rows)
        return {
            "ok": False,
            "reason": "puls_cefr_table_missing",
            "file": file_summary,
            "table": {"rows": 0, "rows_by_level": {}, "unique_words": 0, "words_by_level": {}},
            "missing_from_table_count": len(file_rows),
            "extra_in_table_count": 0,
            "sample_missing": [list(r[:4]) for r in file_rows[:10]],
            "sample_extra": [],
        }

    cols_sql = ", ".join(STORED_COLUMNS)
    table_rows: list[PulsRow] = [
        (
            "" if row[0] is None else str(row[0]),
            "" if row[1] is None else str(row[1]),
            "" if row[2] is None else str(row[2]),
            "" if row[3] is None else str(row[3]),
            "" if row[4] is None else str(row[4]),
            "" if row[5] is None else str(row[5]),
            "" if row[6] is None else str(row[6]),
        )
        for row in conn.execute(f"SELECT {cols_sql} FROM puls_cefr ORDER BY id").fetchall()
    ]
    file_summary = summarize_rows(file_rows)
    table_summary = summarize_rows(table_rows)

    file_counter = Counter(file_rows)
    table_counter = Counter(table_rows)
    missing = file_counter - table_counter
    extra = table_counter - file_counter

    missing_count = sum(missing.values())
    extra_count = sum(extra.values())
    ok = (
        len(file_rows) == len(table_rows)
        and file_summary["rows_by_level"] == table_summary["rows_by_level"]
        and missing_count == 0
        and extra_count == 0
    )
    reason = "ok" if ok else "puls_cefr_mismatch"
    return {
        "ok": ok,
        "reason": reason,
        "file": file_summary,
        "table": table_summary,
        "missing_from_table_count": missing_count,
        "extra_in_table_count": extra_count,
        "sample_missing": [list(row[:4]) for row in sorted(missing)[:10]],
        "sample_extra": [list(row[:4]) for row in sorted(extra)[:10]],
    }


def check_puls(jsonl_path: Path, db: Path | None = None) -> dict[str, Any]:
    """Read-only check comparing ``jsonl_path`` against ``puls_cefr`` in ``db`` (or live sources store)."""
    file_rows = load_puls_jsonl(jsonl_path)
    if db is None:
        binding = resolve_store("sources", REPO)
        if isinstance(binding, StoreRefusal):
            raise ValueError(f"sources_store_unavailable:{binding.reason}")
        db_path = binding.path
    else:
        db_path = db.expanduser().resolve()
    conn = open_readonly(db_path)
    try:
        report = check_connection(conn, file_rows)
    finally:
        conn.close()
    return report


def ingest_puls(
    jsonl_path: Path,
    db: Path | None = None,
    *,
    db_role: Literal["active", "staging"] = "active",
    create: bool = False,
) -> dict[str, Any]:
    """Replace ``puls_cefr`` from ``jsonl_path`` verbatim and verify exact parity before returning."""
    if db is None and db_role != "active":
        raise ValueError(f"refusing to write the Sources store: --db-role {db_role} requires explicit --db")
    file_rows = load_puls_jsonl(jsonl_path)
    request = _prepare_store_write_target(
        "sources",
        REPO,
        intent="create" if create else "update",
        target=None if db is None else ExplicitStoreWriteTarget(db, db_role),
    )
    if isinstance(request, StoreRefusal):
        raise ValueError(request.reason) from None

    with store_writer(request.location):
        binding = resolve_store_for_write(
            "sources",
            REPO,
            intent="create" if create else "update",
            target=request,
        )
        if isinstance(binding, StoreRefusal):
            raise ValueError(binding.reason) from None
        if binding.sqlite_uri is None:
            raise ValueError("sources_write_binding_missing_uri")
        refuse_writable_corpus_database(str(binding.path))
        conn = sqlite3.connect(binding.sqlite_uri, uri=True)
        try:
            with conn:
                for stmt in PULS_SCHEMA_SQL.strip().split(";"):
                    if stmt.strip():
                        conn.execute(stmt)
                conn.execute("DELETE FROM puls_cefr")
                conn.executemany(
                    "INSERT INTO puls_cefr (word, guideword, level, pos, type, text, source) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    file_rows,
                )
            report = check_connection(conn, file_rows)
            if not report["ok"]:
                raise RuntimeError(f"post-ingest verification failed: {report['reason']}")
            return report
        finally:
            conn.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.ingest.puls_ingest",
        description=(
            "Ingest data/puls/entries.jsonl verbatim into puls_cefr and verify file-to-table parity.\n"
            "Use 'check' to verify counts and exact rows read-only; use 'ingest' (with --db-role staging\n"
            "on a scratch DB, or under 'lu_machinery.storage write' for the live Sources store)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.ingest.puls_ingest check\n"
            '  .venv/bin/python -m scripts.ingest.puls_ingest ingest --db "$TMPDIR/puls.db" --db-role staging --create\n'
            "  .venv/bin/python -m lu_machinery.storage write -- .venv/bin/python -m scripts.ingest.puls_ingest ingest\n"
            "\n"
            "Outputs:\n"
            "  JSON summary (file/table row and word counts by level, missing/extra counts, ok).\n"
            "\n"
            "Exit codes:\n"
            "  0 on success/parity; 1 on parity mismatch or operational failure; 2 on CLI usage error.\n"
            "\n"
            "Related:\n"
            "  GitHub issue #15303; scripts/lexicon/puls_levels.py; storage-topology.md.\n"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for name, help_text in (
        ("check", "Verify that puls_cefr matches entries.jsonl by count, level, and exact rows (read-only)."),
        ("ingest", "Replace puls_cefr verbatim from entries.jsonl and verify parity."),
    ):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument(
            "--jsonl",
            type=Path,
            default=None,
            help="Path to PULS entries.jsonl (default: primary checkout data/puls/entries.jsonl).",
        )
        cmd.add_argument(
            "--db",
            type=Path,
            default=None,
            help="SQLite database path (default: live Sources store via topology).",
        )
        if name == "ingest":
            cmd.add_argument(
                "--db-role",
                choices=("active", "staging"),
                default="active",
                help="Write target role: 'active' (default) or 'staging' for a scratch DB.",
            )
            cmd.add_argument(
                "--create",
                action="store_true",
                help="Create a new staging DB if absent (requires --db and --db-role staging).",
            )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    jsonl_path = args.jsonl if args.jsonl is not None else default_jsonl_path()
    try:
        if args.command == "check":
            report = check_puls(jsonl_path, args.db)
        else:
            report = ingest_puls(jsonl_path, args.db, db_role=args.db_role, create=args.create)
    except (OSError, ValueError, RuntimeError, sqlite3.Error, GenerationError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
