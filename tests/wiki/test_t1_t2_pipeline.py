from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.reads_content

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from wiki import sources_db


def _keyword_unit(corpus: str, index: int, fts_score: float) -> dict:
    return {
        "corpus": corpus,
        "unit_key": f"{corpus}:{index}",
        "full_text": f"{corpus} unit {index}",
        "fts_score": fts_score,
        "dense_score": 0.0,
        "final_score": 0.0,
    }


@pytest.mark.parametrize("textbook_rank", [0, 7, 12, 40])
def test_modern_dense_section_returns_a_textbook_section_within_limit(monkeypatch, textbook_rank):
    # Keyword-only search scores every unit 0.0, so a textbook section can sort
    # behind `limit` other units; the returned slice must still carry one.
    units = [_keyword_unit("ukrainian_wiki", index, float(index)) for index in range(40)]
    units.insert(textbook_rank, _keyword_unit("textbook_sections", 0, float(textbook_rank) - 0.5))

    def dispatch(corpus: str, **_kwargs) -> list[dict]:
        return [unit for unit in units if unit["corpus"] == corpus]

    monkeypatch.setattr(sources_db, "_prepare_query", lambda query, track: (["q"], {"q"}, "q"))
    monkeypatch.setattr(sources_db, "_dispatch_corpus_search", dispatch)
    monkeypatch.setattr(sources_db, "_expand_neighbor_context", lambda match: match)

    results = sources_db.search_sources("q", track="a1", strategy="modern_dense_section", limit=10)

    assert len(results) == 10
    assert [unit["unit_key"] for unit in results].count("textbook_sections:0") == 1
    ranked = sorted(units, key=lambda unit: unit["fts_score"])
    if textbook_rank < 10:
        assert [unit["unit_key"] for unit in results] == [unit["unit_key"] for unit in ranked[:10]]
    else:
        assert results[0]["unit_key"] == "textbook_sections:0"
        assert [unit["unit_key"] for unit in results[1:]] == [unit["unit_key"] for unit in ranked[:9]]
