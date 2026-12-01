"""Cohort lemmas that differ only by case must not share ULIF rows.

Defect class: two cohort lemmas differing only by case silently share ULIF rows.
"""

from __future__ import annotations

import sqlite3

import pytest

from scripts.projects.open_model_data.build_source_baseline import (
    DuplicateCasefoldedLemmaError,
    rebuild_cohort_123,
)


def _stores(rows: list[tuple[str, str]]) -> tuple[sqlite3.Connection, sqlite3.Connection, sqlite3.Connection]:
    """In-memory VESUM, Atlas and ULIF stores. ULIF is empty, so every public lemma is a cohort row."""
    sources = sqlite3.connect(":memory:")
    sources.execute(
        """
        CREATE TABLE ulif_dictua_entries (
            id INTEGER,
            normalized_query TEXT,
            homonym_index INTEGER,
            canonical_headword TEXT,
            status TEXT,
            register_position TEXT,
            raw_response_ref TEXT,
            response_sha256 TEXT,
            retrieved_at TEXT,
            homonym_checked INTEGER
        )
        """
    )
    vesum = sqlite3.connect(":memory:")
    vesum.execute("CREATE TABLE forms_all (lemma TEXT)")
    atlas = sqlite3.connect(":memory:")
    atlas.execute(
        """
        CREATE TABLE articles (
            slug TEXT,
            lemma TEXT,
            entry_type TEXT,
            pos TEXT,
            cefr TEXT,
            review_state TEXT,
            visibility TEXT
        )
        """
    )
    for slug, lemma in rows:
        vesum.execute("INSERT INTO forms_all (lemma) VALUES (?)", (lemma,))
        atlas.execute(
            "INSERT INTO articles (slug, lemma, entry_type, pos, cefr, review_state, visibility) "
            "VALUES (?, ?, 'lexeme', 'noun', NULL, 'published', 'public')",
            (slug, lemma),
        )
    return sources, vesum, atlas


def test_two_cohort_lemmas_differing_only_by_case_do_not_share_ulif_rows() -> None:
    """A two-lemma fixture that differs only by case fails with DuplicateCasefoldedLemmaError."""
    sources, vesum, atlas = _stores([("upper", "Альфа"), ("lower", "альфа")])
    try:
        with pytest.raises(DuplicateCasefoldedLemmaError, match="differ only by case") as raised:
            rebuild_cohort_123(sources, vesum, atlas, set(), {})
    finally:
        sources.close()
        vesum.close()
        atlas.close()
    message = str(raised.value)
    assert "Альфа" in message
    assert "альфа" in message


def test_same_lemma_on_two_atlas_slugs_is_not_a_casefold_collision() -> None:
    """The same spelling on two slugs may share rows; the historical count check still applies."""
    sources, vesum, atlas = _stores([("one", "альфа"), ("two", "альфа")])
    try:
        with pytest.raises(RuntimeError, match=r"Expected 123 rebuilt legacy cohort rows, got 2"):
            rebuild_cohort_123(sources, vesum, atlas, set(), {})
    finally:
        sources.close()
        vesum.close()
        atlas.close()
