"""Honest local Ukrainian text-corpus frequency signal for ordering word idioms (#14568).

Computes exact phrase document frequency across the authentic Ukrainian text-corpus
FTS5 tables in ``data/sources.db``:
- ``literary_fts`` (Ukrainian literature corpus)
- ``textbooks_fts`` (Ukrainian school textbooks)
- ``ukrainian_wiki_fts`` (curated Ukrainian reference articles)
- ``external_fts`` (Ukrainian educational/editorial articles)
- ``wikipedia_fts`` (Ukrainian Wikipedia cache)

No Russian-language sources, no СУМ-11, and no legacy Atlas articles are queried.
Every idiom receives both its total ``corpus_chunks`` count and a per-subcorpus
breakdown so words with hundreds of idioms (e.g. ``рука``, ``око``) have a
deterministic, reproducible, evidence-backed display order.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lu_machinery.lib.readonly_sqlite import open_readonly

from scripts.atlas.ulif_idioms.clean import ACUTE

CORPUS_SIGNAL_NAME = "local_uk_text_corpus_fts5_exact_chunks_v1"
CORPUS_FTS_TABLES: tuple[tuple[str, str], ...] = (
    ("literary", "literary_fts"),
    ("textbooks", "textbooks_fts"),
    ("ukrainian_wiki", "ukrainian_wiki_fts"),
    ("external", "external_fts"),
    ("wikipedia", "wikipedia_fts"),
)

_TOKEN_RE = re.compile(r"[а-яіїєґА-ЯІЇЄҐ0-9]+")


@dataclass(frozen=True)
class CorpusFrequency:
    total_chunks: int
    breakdown: dict[str, int]

    def to_dict(self) -> dict[str, Any]:
        return {
            "corpus_chunks": self.total_chunks,
            "breakdown": dict(self.breakdown),
        }


def build_fts5_phrase_query(idiom_name: str) -> str:
    """Build a safe FTS5 quoted phrase query from an idiom name."""
    plain = idiom_name.replace(ACUTE, "").replace("’", "'").replace("ʼ", "'").lower()
    tokens = _TOKEN_RE.findall(plain)
    if not tokens:
        return ""
    return '"' + " ".join(tokens) + '"'


def score_idioms_in_corpus(
    idiom_names: dict[str, str] | Iterable[tuple[str, str]],
    *,
    sources_db: Path,
    tables: tuple[tuple[str, str], ...] = CORPUS_FTS_TABLES,
) -> dict[str, CorpusFrequency]:
    """Count exact-phrase chunk hits in ``sources.db`` for each ``(idiom_key, display_name)``.

    Only FTS5 tables that actually exist in *sources_db* are queried (so isolated
    test fixtures with a subset of tables work without modification).
    """
    items = list(idiom_names.items()) if isinstance(idiom_names, dict) else list(idiom_names)
    conn = open_readonly(sources_db)
    try:
        present_tables = {
            str(row[0])
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        active_tables = [(label, tbl) for label, tbl in tables if tbl in present_tables]

        results: dict[str, CorpusFrequency] = {}
        for idiom_key, display_name in items:
            query = build_fts5_phrase_query(display_name)
            breakdown: dict[str, int] = {}
            total = 0
            if query:
                for label, tbl in active_tables:
                    cnt = int(
                        conn.execute(
                            f"SELECT COUNT(*) FROM {tbl} WHERE {tbl} MATCH ?",
                            (query,),
                        ).fetchone()[0]
                    )
                    breakdown[label] = cnt
                    total += cnt
            else:
                for label, _tbl in active_tables:
                    breakdown[label] = 0
            results[idiom_key] = CorpusFrequency(total_chunks=total, breakdown=breakdown)
    finally:
        conn.close()
    return results
