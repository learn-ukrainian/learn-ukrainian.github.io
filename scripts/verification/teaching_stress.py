"""Read-only first-listed Pohribnyi dictionary choices, never ULIF's heuristic.

The ingested 1992 pronunciation booklet is prose, not a variant table. Only
explicitly attributed orthoepic dictionary entries with machine-readable
accented headwords can supply a teaching choice. Missing entries stay pending.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from typing import Any


def _dictionary_rows_from(conn: Any) -> list[dict] | None:
    try:
        return [
            dict(row)
            for row in conn.execute(
                "SELECT id,word,normalized_word,dictionary_label,title,text,source_url "
                "FROM slovnyk_me_entries WHERE dictionary_slug='orthoepy' ORDER BY id"
            )
        ]
    except (sqlite3.Error, OSError):
        return None


def dictionary_rows() -> list[dict] | None:
    """Return corpus entries; None denotes an unavailable dictionary mirror."""
    from scripts.wiki.sources_db import _get_conn

    try:
        conn = _get_conn()
    except (sqlite3.Error, OSError):
        return None
    return _dictionary_rows_from(conn)


_DEFAULT_DICTIONARY_ROWS = dictionary_rows


def _compute_source_info(rows: list[dict] | None) -> dict:
    return {
        "dictionary": "Pohribnyi orthoepic dictionary, first-listed variant",
        "available": rows is not None,
        "rows": len(rows or []),
        "digest": hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
    }


def _source_info_on(conn: Any) -> dict:
    """Compute or return cached teaching source_info for bound *conn*.

    Caches only successful reads so a transient SELECT failure returns degraded
    metadata for the current call without poisoning *conn*'s cache.
    """
    from scripts.wiki.sources_db import reader_cache_get, reader_cache_set, reader_cache_version

    version = reader_cache_version(conn)
    if version is not None:
        cached = reader_cache_get(conn, "teaching_source_info", version)
        if cached is not None:
            return dict(cached)
    rows = _dictionary_rows_from(conn)
    info = _compute_source_info(rows)
    if rows is not None and version is not None and reader_cache_version(conn) == version:
        reader_cache_set(conn, "teaching_source_info", version, dict(info))
    return info


def source_info() -> dict:
    """Hash the exact teaching-source corpus independently of ULIF and trie."""
    if dictionary_rows is _DEFAULT_DICTIONARY_ROWS:
        from scripts.wiki.sources_db import _get_conn

        try:
            conn = _get_conn()
        except (sqlite3.Error, OSError):
            return _compute_source_info(None)
        return _source_info_on(conn)
    return _compute_source_info(dictionary_rows())


_DEFAULT_SOURCE_INFO = source_info


def using_default_source() -> bool:
    """Return True when neither ``dictionary_rows`` nor ``source_info`` is monkeypatched."""
    return dictionary_rows is _DEFAULT_DICTIONARY_ROWS and source_info is _DEFAULT_SOURCE_INFO


def sourced_teaching_choice(form: str, allowed: list[int]) -> dict | None:
    """Choose only an exact-form first variant in an explicitly attributed entry."""
    from scripts.verification.stress import _stress_positions_in_marked_string, _strip_stress, transfer_stress_marks
    from scripts.wiki.sources_db import normalize_ulif_dictua_query, orthoepy_rows

    normalized_form = normalize_ulif_dictua_query(form)
    rows = orthoepy_rows(normalized_form) if dictionary_rows is _DEFAULT_DICTIONARY_ROWS else dictionary_rows()
    choices = {}
    for row in rows or []:
        attribution = f"{row['dictionary_label']} {row['title']}".casefold()
        if "погрібн" not in attribution and "pohribn" not in attribution:
            continue
        if normalize_ulif_dictua_query(row["word"]) != normalized_form:
            continue
        # Reject OCR with lost accents and embedded prose rather than inferring
        # stress from spacing, capitals, transcription or a different inflection.
        token = re.match(r"\s*([А-Яа-яЄєІіЇїҐґ'’ʼ\u0301\u0300-]+)", row["text"])
        if not token:
            continue
        marked = token.group(1)
        bare, indices = _stress_positions_in_marked_string(marked)
        if normalize_ulif_dictua_query(_strip_stress(bare)) != normalized_form:
            continue
        if len(indices) != 1 or indices[0] not in allowed:
            continue
        choice = transfer_stress_marks(marked, form)
        choices.setdefault(choice, []).append(
            {
                "dictionary": "Pohribnyi orthoepic dictionary",
                "row_id": row["id"],
                "url": row["source_url"],
                "text_sha256": hashlib.sha256(row["text"].encode()).hexdigest(),
            }
        )
    if len(choices) != 1:
        return None
    choice, evidence = next(iter(choices.items()))
    return {"pedagogical_stressed_form": choice, "pedagogical_source": evidence}
