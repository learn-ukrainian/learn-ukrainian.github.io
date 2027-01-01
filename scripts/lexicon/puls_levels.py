"""Shared PULS CEFR lookup over ``sources.db:puls_cefr``.

The stored ``puls_cefr`` table preserves the verbatim text from
``data/puls/entries.jsonl``. This module interprets those stored spellings once
for every consumer:

- HTML entities are decoded (``п&#39;ять`` → ``п'ять``).
- Cyrillic words with a stray Latin lookalike letter (``Cпасибі!``) normalize
  to Cyrillic without touching pure-Latin entries (``OK!``).
- Trailing sentence punctuation (``!``, ``?``, ``.``, ``…``) is stripped:
  single-word exclamations/commands (``Привіт!``, ``Cпасибі!``, ``Вкажіть..!``)
  index as own rows of the lowercase word; multi-word phrases
  (``На здоров'я!``, ``Як справи?``, ``камера схову``, ``перед тим, як``)
  match only as whole phrases.
- Single-word comma variants (``вже, уже``; ``іти, йти``) index as shared rows
  for each variant.
- A word's own rows shadow shared rows. When several own rows belong to a word,
  rows matching the caller's ``pos`` count when the caller supplies a word
  class and a matching row exists; otherwise the lowest CEFR level wins
  (A1 < A2 < B1 < B2 < C1 < C2).
- Queries accept straight ``'``, right single quote ``’`` (U+2019), and modifier
  letter apostrophe ``ʼ`` (U+02BC), and ignore combining stress marks.
"""

from __future__ import annotations

import html
import os
import re
import sqlite3
import threading
from collections import OrderedDict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from lu_machinery.lib.readonly_sqlite import open_readonly

CEFR_ORDER: dict[str, int] = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5, "C2": 6}
PULS_COLUMNS: tuple[str, ...] = ("id", "word", "guideword", "level", "pos", "type", "text", "source")

_LATIN_LOOKALIKES = frozenset("ABCEHIKMOPTXaceiopx")
_LATIN_TO_CYRILLIC = str.maketrans("ABCEHIKMOPTXaceiopx", "АВСЕНІКМОРТХасеіорх")
_APOSTROPHES = str.maketrans({"’": "'", "ʼ": "'"})
_TRAILING_PUNCT_RE = re.compile(r"[!?.…]+$")

_POS_ALIASES: dict[str, str] = {
    "іменник": "noun",
    "noun": "noun",
    "прикметник": "adj",
    "adj": "adj",
    "adjective": "adj",
    "дієслово": "verb",
    "verb": "verb",
    "прислівник": "adv",
    "adv": "adv",
    "adverb": "adv",
    "числівник": "numr",
    "numr": "numr",
    "num": "numr",
    "numeral": "numr",
    "вигук": "intj",
    "intj": "intj",
    "interj": "intj",
    "interjection": "intj",
    "займенник": "pron",
    "pron": "pron",
    "pronoun": "pron",
    "частка": "part",
    "part": "part",
    "particle": "part",
    "прийменник": "prep",
    "prep": "prep",
    "preposition": "prep",
    "сполучник": "conj",
    "conj": "conj",
    "conjunction": "conj",
    "незмінюване слово": "uninflected",
}

_CACHE_LOCK = threading.Lock()
_INDEX_CACHE: OrderedDict[tuple[Any, ...], PulsIndex] = OrderedDict()
_INDEX_CACHE_MAX = 8


def normalize_puls_query(word: str) -> str:
    """Normalize apostrophes, combining stress marks, and outer whitespace for lookup."""
    cleaned = str(word or "").replace("\u0301", "").replace("\u0300", "").strip()
    return cleaned.translate(_APOSTROPHES)


def normalize_puls_pos(pos: str | None) -> str | None:
    """Map Ukrainian PULS POS labels or English/VESUM POS tags to a canonical word class."""
    raw = str(pos or "").strip().lower()
    if not raw:
        return None
    base = raw.split("(", 1)[0].strip()
    return _POS_ALIASES.get(raw) or _POS_ALIASES.get(base)


def expand_stored_word(stored: str) -> tuple[bool, list[str]]:
    """Expand one stored ``puls_cefr.word`` into ``(is_own, lookup_keys)``."""
    word = html.unescape(stored)
    mixed_latin = any("\u0400" <= c <= "\u04ff" for c in word) and any(c in _LATIN_LOOKALIKES for c in word)
    if mixed_latin:
        word = word.translate(_LATIN_TO_CYRILLIC)
    word = word.translate(_APOSTROPHES)
    stripped_punct = _TRAILING_PUNCT_RE.sub("", word)

    if " " not in word.replace(", ", ","):
        if ", " in word:
            return False, [part.strip() for part in word.split(", ") if part.strip()]
        if stripped_punct and stripped_punct != word:
            return True, [stripped_punct.lower()]
        return True, [word]

    spellings = [word]
    if stripped_punct and stripped_punct != word:
        spellings.append(stripped_punct)
    return True, spellings


def _is_missing_table_error(exc: sqlite3.OperationalError) -> bool:
    return "no such table" in str(exc).lower()


def _row_sort_key(item: tuple[int, dict[str, Any]]) -> tuple[int, int]:
    idx, row = item
    level = str(row.get("level") or "").strip().upper()
    return (CEFR_ORDER.get(level, 99), idx)


class PulsIndex:
    """In-memory index over ``puls_cefr`` rows with deterministic word-class and lowest-level resolution."""

    def __init__(self, rows: Iterable[dict[str, Any]]) -> None:
        own: dict[str, list[tuple[int, dict[str, Any]]]] = {}
        shared: dict[str, list[tuple[int, dict[str, Any]]]] = {}
        for idx, raw in enumerate(rows):
            stored = str(raw.get("word") or "")
            level = str(raw.get("level") or "").strip().upper()
            if not stored or level not in CEFR_ORDER:
                continue
            row = dict(raw)
            row["level"] = level
            is_own, spellings = expand_stored_word(stored)
            bucket = own if is_own else shared
            for spelling in spellings:
                bucket.setdefault(spelling, []).append((idx, row))

        self._own: dict[str, list[dict[str, Any]]] = {
            key: [row for _, row in sorted(items, key=_row_sort_key)] for key, items in own.items()
        }
        self._shared: dict[str, list[dict[str, Any]]] = {
            key: [row for _, row in sorted(items, key=_row_sort_key)] for key, items in shared.items()
        }
        self._levels: dict[str, str] = {
            **{key: str(items[0]["level"]) for key, items in self._shared.items()},
            **{key: str(items[0]["level"]) for key, items in self._own.items()},
        }

    @classmethod
    def from_connection(cls, conn: Any) -> PulsIndex:
        """Load every non-empty-level row from ``puls_cefr`` on ``conn``."""
        try:
            col_rows = conn.execute("PRAGMA table_info(puls_cefr)").fetchall()
        except sqlite3.OperationalError as exc:
            if _is_missing_table_error(exc):
                return cls(())
            raise
        if not col_rows:
            return cls(())
        present = {str(r[1]) for r in col_rows}
        selected = [col for col in PULS_COLUMNS if col in present]
        if "word" not in selected or "level" not in selected:
            return cls(())
        order_col = "id" if "id" in present else "rowid"
        sql = f"SELECT {', '.join(selected)} FROM puls_cefr WHERE level != '' ORDER BY {order_col}"
        try:
            fetched = conn.execute(sql).fetchall()
        except sqlite3.OperationalError as exc:
            if _is_missing_table_error(exc):
                return cls(())
            raise
        dicts = [{col: row[i] for i, col in enumerate(selected)} for row in fetched]
        return cls(dicts)

    def rows_for(self, word: str, *, pos: str | None = None) -> list[dict[str, Any]]:
        """Return matching rows ordered lowest CEFR level first; own rows shadow shared rows.

        When ``pos`` is supplied and at least one matching row shares that word class,
        only rows of that class are returned; otherwise all matching rows are returned.
        """
        key = normalize_puls_query(word)
        if not key:
            return []
        matches = self._own.get(key)
        if matches is None:
            matches = self._shared.get(key)
        if not matches:
            return []
        target_pos = normalize_puls_pos(pos)
        if target_pos is not None:
            by_pos = [row for row in matches if normalize_puls_pos(row.get("pos")) == target_pos]
            if by_pos:
                return [dict(row) for row in by_pos]
        return [dict(row) for row in matches]

    def best_row(self, word: str, *, pos: str | None = None) -> dict[str, Any] | None:
        """Return the lowest-level matching row for ``word`` (preferring ``pos`` when given), or ``None``."""
        rows = self.rows_for(word, pos=pos)
        return rows[0] if rows else None

    def level_for(self, word: str, *, pos: str | None = None) -> str | None:
        """Return the lowest PULS CEFR level for ``word`` (respecting ``pos`` when given), or ``None``."""
        if pos is not None:
            row = self.best_row(word, pos=pos)
            return str(row["level"]) if row else None
        key = normalize_puls_query(word)
        if not key:
            return None
        return self._levels.get(key)

    def levels_map(self) -> dict[str, str]:
        """Return a copy of the resolved ``spelling -> lowest level`` mapping."""
        return dict(self._levels)


def _connection_cache_key(conn: Any) -> tuple[Any, ...] | None:
    """Return a file-identity + mutation cache key for file-backed connections, or ``None``."""
    try:
        dbs = conn.execute("PRAGMA database_list").fetchall()
        main_file = ""
        for row in dbs:
            if str(row[1]) == "main":
                main_file = str(row[2] or "")
                break
        if not main_file:
            return None
        st = os.stat(main_file)
        data_version = conn.execute("PRAGMA data_version").fetchone()[0]
        total_changes = getattr(conn, "total_changes", None)
        return (main_file, st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size, data_version, total_changes)
    except OSError, sqlite3.Error:
        return None


def puls_index_for_connection(conn: Any) -> PulsIndex:
    """Return a cached :class:`PulsIndex` for ``conn`` (uncached for in-memory DBs)."""
    cache_key = _connection_cache_key(conn)
    if cache_key is None:
        return PulsIndex.from_connection(conn)
    with _CACHE_LOCK:
        cached = _INDEX_CACHE.get(cache_key)
        if cached is not None:
            _INDEX_CACHE.move_to_end(cache_key)
            return cached
    built = PulsIndex.from_connection(conn)
    with _CACHE_LOCK:
        _INDEX_CACHE[cache_key] = built
        _INDEX_CACHE.move_to_end(cache_key)
        while len(_INDEX_CACHE) > _INDEX_CACHE_MAX:
            _INDEX_CACHE.popitem(last=False)
    return built


def puls_index_for_db(db_path: Path) -> PulsIndex:
    """Open ``db_path`` read-only and return a cached :class:`PulsIndex`."""
    resolved = db_path.expanduser().resolve()
    st = os.stat(resolved)
    cache_key = ("path", str(resolved), st.st_dev, st.st_ino, st.st_mtime_ns, st.st_size)
    with _CACHE_LOCK:
        cached = _INDEX_CACHE.get(cache_key)
        if cached is not None:
            _INDEX_CACHE.move_to_end(cache_key)
            return cached
    conn = open_readonly(resolved)
    try:
        built = PulsIndex.from_connection(conn)
    finally:
        conn.close()
    with _CACHE_LOCK:
        _INDEX_CACHE[cache_key] = built
        _INDEX_CACHE.move_to_end(cache_key)
        while len(_INDEX_CACHE) > _INDEX_CACHE_MAX:
            _INDEX_CACHE.popitem(last=False)
    return built


def clear_puls_index_cache() -> None:
    """Clear cached :class:`PulsIndex` instances (intended for tests)."""
    with _CACHE_LOCK:
        _INDEX_CACHE.clear()
