"""ULIF idiom corpus assembly for the new Word Atlas word cards (#14568).

Joins ULIF's phraseology list (saved DictUA ``phras_lb`` options and first-entry
``div.p_cl`` bodies) with the official 2003 «Словник фразеологізмів української
мови» (Наукова думка, co-author ULIF; ``sources.db:frazeolohichnyi``), proves
textual identity on 200 dual-attested idioms before using 2003 text, expands
headword variants before fetching, disambiguates homonyms, attaches local
Ukrainian text-corpus frequency counts, and provides a careful resumable ULIF
fetcher built on ``scripts.lexicon.runner.fetch_ulif_homonyms.PoliteClient``.
"""

from __future__ import annotations

from scripts.atlas.ulif_idioms.clean import (
    FRAZ_2003_CITATION,
    FRAZ_2003_SOURCE_ID,
    ULIF_CITATION,
    ULIF_SOURCE_ID,
    ParsedIdiomArticle,
    ParsedSense,
    clean_frazeolohichnyi_definition,
    clean_frazeolohichnyi_headwords,
    clean_ulif_pcl_html,
    parse_idiom_article,
    validate_no_forbidden_sources,
)

__all__ = [
    "FRAZ_2003_CITATION",
    "FRAZ_2003_SOURCE_ID",
    "ULIF_CITATION",
    "ULIF_SOURCE_ID",
    "ParsedIdiomArticle",
    "ParsedSense",
    "clean_frazeolohichnyi_definition",
    "clean_frazeolohichnyi_headwords",
    "clean_ulif_pcl_html",
    "parse_idiom_article",
    "validate_no_forbidden_sources",
]
