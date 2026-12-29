from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import threading
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from wiki import sources_db


class FakeTokenizer:
    def encode(self, text: str, **_kwargs) -> list[int]:
        return list(range(len(text.split())))


def _make_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE textbooks (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source_file TEXT NOT NULL DEFAULT '',
            grade TEXT DEFAULT '',
            author TEXT DEFAULT '',
            author_uk TEXT DEFAULT '',
            char_count INTEGER DEFAULT 0,
            parent_section_id INTEGER
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE textbooks_fts USING fts5(
            title, text, content='textbooks', content_rowid='id', tokenize='unicode61'
        )
        """
    )
    conn.execute(
        """
        CREATE TRIGGER textbooks_ai AFTER INSERT ON textbooks BEGIN
            INSERT INTO textbooks_fts(rowid, title, text) VALUES (new.id, new.title, new.text);
        END
        """
    )
    conn.execute(
        """
        CREATE TABLE textbook_sections (
            section_id INTEGER PRIMARY KEY,
            source_file TEXT NOT NULL,
            grade INTEGER NOT NULL,
            section_title TEXT NOT NULL,
            section_number TEXT,
            page_start INTEGER,
            page_end INTEGER,
            chunk_count INTEGER NOT NULL,
            full_text TEXT NOT NULL
        )
        """
    )
    return conn


def _seed_conn(conn: sqlite3.Connection) -> None:
    conn.executemany(
        """
        INSERT INTO textbook_sections (
            section_id, source_file, grade, section_title, section_number,
            page_start, page_end, chunk_count, full_text
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                101,
                "grade1-book",
                1,
                "Апостроф і наголос",
                "§ 1",
                1,
                2,
                2,
                "Апостроф і наголос. Чергування у-в і м'які приголосні.",
            ),
            (
                202,
                "grade5-book",
                5,
                "Гортань",
                "§ 2",
                3,
                4,
                2,
                "Гортань, голосові зв'язки та оглушення.",
            ),
        ],
    )
    conn.executemany(
        """
        INSERT INTO textbooks (
            id, chunk_id, title, text, source_file, grade, author, char_count, parent_section_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (1, "grade1-book_s0001", "Сторінка 1", "Апостроф і наголос у слові.", "grade1-book", "1", "tester", 40, 101),
            (2, "grade1-book_s0002", "Сторінка 2", "Чергування у-в і м'які приголосні.", "grade1-book", "1", "tester", 38, 101),
            (3, "grade5-book_s0001", "Сторінка 5", "Гортань і голосові зв'язки.", "grade5-book", "5", "tester", 34, 202),
            (4, "grade5-book_s0002", "Сторінка 6", "Оглушення в кінці слова.", "grade5-book", "5", "tester", 28, 202),
        ],
    )


def test_search_sections_fts5_groups_chunks_and_applies_fixed_weights(monkeypatch):
    conn = _make_conn()
    _seed_conn(conn)
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)

    results = sources_db._search_sections_fts5(
        ['"апостроф і наголос"'],
        {"апостроф", "наголос", "чергування"},
        track="a1",
        max_chunk_candidates=10,
        max_sections=10,
    )

    assert [row["section_id"] for row in results] == [101]
    assert results[0]["bucket_a_hits"] == 1
    assert results[0]["bucket_b_hits"] == 2
    assert results[0]["section_score"] == 5
    assert results[0]["chunk_id"] == "S101"
    assert results[0]["text"] == results[0]["full_text"]


def test_search_sources_ranks_unsectioned_chunks_with_sections(monkeypatch):
    conn = _make_conn()
    _seed_conn(conn)
    conn.executemany(
        """
        INSERT INTO textbooks (
            id, chunk_id, title, text, source_file, grade, author, char_count, parent_section_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (5, "section-hit", "uniquealpha", "section candidate", "grade1-book", "1", "tester", 24, 101),
            (6, "ulp-unsectioned-hit", "uniquebeta", "unsectioned candidate", "ulp-test", "", "tester", 29, None),
        ],
    )
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    monkeypatch.setattr(sources_db, "_CORPORA", ("textbook_sections",))
    monkeypatch.setattr(sources_db, "_get_tokenizer", lambda: FakeTokenizer())
    monkeypatch.setattr(
        sources_db,
        "rerank_candidates",
        lambda query, candidates, limit=10, **_kwargs: [
            {**candidate, "dense_score": 0.0, "ranking": "keyword_rrf"}
            for candidate in candidates[:limit]
        ],
    )

    results = sources_db.search_sources("uniquealpha uniquebeta", track="a1", limit=5)

    by_chunk = {row["chunk_id"]: row for row in results}
    assert "ulp-unsectioned-hit" in by_chunk
    assert by_chunk["ulp-unsectioned-hit"]["parent_section_id"] is None
    assert by_chunk["ulp-unsectioned-hit"]["text"] == "unsectioned candidate"
    assert by_chunk["ulp-unsectioned-hit"]["unit_key"] == "textbook_sections:ulp-unsectioned-hit"
    assert by_chunk["S101"]["section_id"] == 101
    assert {row["keyword_rank"] for row in results} == {1, 2}


def test_search_sources_uses_query_builder_and_dense_rerank(monkeypatch, tmp_path):
    conn = _make_conn()
    _seed_conn(conn)
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    monkeypatch.setattr(sources_db, "_CORPORA", ("textbook_sections",))
    monkeypatch.setattr(sources_db, "_get_tokenizer", lambda: FakeTokenizer())
    monkeypatch.setattr(
        sources_db,
        "build_query_buckets",
        lambda query, track: (['"апостроф і наголос"'], {"апостроф", "наголос"}),
    )
    monkeypatch.setattr(
        sources_db,
        "rerank_candidates",
        lambda query, sections, corpus, limit=10, **kwargs: sorted(
            sections,
            key=lambda row: -row["section_score"],
        )[:limit],
    )

    discovery_path = tmp_path / "demo.yaml"
    discovery_path.write_text("query_keywords: []\n", encoding="utf-8")

    results = sources_db.search_sources(discovery_path, track="a1", limit=5)

    assert len(results) == 1
    assert results[0]["grade"] == 1
    assert results[0]["section_title"] == "Апостроф і наголос"


def test_search_sources_uses_track_weighted_rrf_without_dense_index(monkeypatch):
    monkeypatch.setattr(sources_db, "_CORPORA", ("textbook_sections", "modern_literary"))
    monkeypatch.setattr(
        sources_db,
        "_prepare_query",
        lambda query, track: ([], {"відмінок"}, "відмінок"),
    )
    textbook = {
        "corpus": "textbook_sections",
        "unit_key": "textbook_sections:1",
        "section_id": 1,
        "text": "Textbook section",
        "full_text": "Textbook section",
        "fts_score": -1.0,
    }
    literary = {
        "corpus": "modern_literary",
        "unit_key": "modern_literary:1",
        "chunk_id": "literary-1",
        "text": "Literary passage",
        "full_text": "Literary passage",
        "fts_score": -100.0,
    }
    monkeypatch.setattr(sources_db, "_search_sections_fts5", lambda *args, **kwargs: [textbook])
    monkeypatch.setattr(sources_db, "_expand_to_chunk_candidates", lambda rows, **kwargs: rows)
    monkeypatch.setattr(sources_db, "_search_literary_candidates", lambda *args, **kwargs: [literary])
    monkeypatch.setattr(
        sources_db,
        "rerank_candidates",
        lambda query, candidates, **kwargs: [
            {**candidate, "dense_score": 0.0, "ranking": "keyword_rrf"}
            for candidate in candidates
        ],
    )
    monkeypatch.setattr(sources_db, "_expand_neighbor_context", lambda hit: hit)

    results = sources_db.search_sources("відмінок", track="a1", limit=2)

    assert [hit["corpus"] for hit in results] == ["textbook_sections", "modern_literary"]
    assert all(hit["ranking"] == "keyword_rrf" for hit in results)
    for hit in results:
        assert hit["keyword_rank"] == 1
        assert hit["keyword_score"] == pytest.approx(1 / (sources_db.RRF_K + 1))
        assert hit["final_score"] == pytest.approx(
            hit["keyword_score"] * sources_db._corpus_prior("a1", hit["corpus"])
        )
    assert results[0]["fts_score"] > results[1]["fts_score"]

    monkeypatch.setattr(sources_db, "_corpus_prior", lambda track, corpus: 1.0)
    # The corpus enumeration puts textbook first, so this proves the documented
    # corpus tie-break wins over stable input order.
    monkeypatch.setattr(sources_db, "_CORPORA", ("textbook_sections", "modern_literary"))
    tied_results = sources_db.search_sources("відмінок", track="a1", limit=2)
    assert [(hit["corpus"], hit["unit_key"]) for hit in tied_results] == [
        ("modern_literary", "modern_literary:1"),
        ("textbook_sections", "textbook_sections:1"),
    ]


def test_textbook_section_guarantee_accepts_unsectioned_candidate(monkeypatch):
    unsectioned = {
        "corpus": "textbook_sections",
        "unit_key": "textbook_sections:ulp-chunk",
        "chunk_id": "ulp-chunk",
        "parent_section_id": None,
        "keyword_rank": 1,
        "final_score": 1 / (sources_db.RRF_K + 1),
    }
    weak_section = {
        "corpus": "textbook_sections",
        "unit_key": "textbook_sections:14539",
        "chunk_id": "S14539",
        "section_id": 14539,
        "parent_section_id": 14539,
        "keyword_rank": 17,
        "final_score": 1 / (sources_db.RRF_K + 17),
    }
    monkeypatch.setattr(sources_db, "_CORPORA", ("textbook_sections",))
    monkeypatch.setattr(sources_db, "_prepare_query", lambda query, track: ([], {"basic"}, "basic"))
    monkeypatch.setattr(
        sources_db,
        "_dispatch_corpus_search",
        lambda *args, **kwargs: [unsectioned, weak_section],
    )
    monkeypatch.setattr(sources_db, "_expand_neighbor_context", lambda hit: hit)
    monkeypatch.setattr(sources_db, "_apply_context_cap", lambda track, rows: rows)

    results = sources_db.search_sources(
        "basic informal Hi Ukrainian",
        track="a1",
        strategy="modern_dense_section",
        limit=1,
    )

    assert results == [unsectioned]
    assert results[0]["parent_section_id"] is None
    assert results[0]["keyword_rank"] < weak_section["keyword_rank"]


def test_is_textbook_section_accepts_unsectioned_textbook_chunk():
    assert sources_db._is_textbook_section(
        {"corpus": "textbook_sections", "parent_section_id": None}
    )
    assert sources_db._is_textbook_section({"corpus": "textbook_sections"})
    assert not sources_db._is_textbook_section({"corpus": "modern_literary"})


def test_textbook_section_guarantee_swaps_in_section_when_none_is_returned(monkeypatch):
    better_non_textbook_hit = {
        "corpus": "modern_literary",
        "unit_key": "modern_literary:hit",
        "keyword_rank": 1,
        "final_score": 0.02,
    }
    section = {
        "corpus": "textbook_sections",
        "unit_key": "textbook_sections:7",
        "section_id": 7,
        "keyword_rank": 2,
        "final_score": 0.01,
    }
    monkeypatch.setattr(sources_db, "_CORPORA", ("modern_literary", "textbook_sections"))
    monkeypatch.setattr(sources_db, "_prepare_query", lambda query, track: ([], {"basic"}, "basic"))
    monkeypatch.setattr(
        sources_db,
        "_dispatch_corpus_search",
        lambda corpus, **kwargs: [section] if corpus == "textbook_sections" else [better_non_textbook_hit],
    )
    monkeypatch.setattr(sources_db, "_expand_neighbor_context", lambda hit: hit)
    monkeypatch.setattr(sources_db, "_apply_context_cap", lambda track, rows: rows)

    results = sources_db.search_sources(
        "query",
        track="a1",
        strategy="modern_dense_section",
        limit=1,
    )

    assert results == [section]


def test_dispatch_corpus_search_sends_unsectioned_textbook_to_dense_reranker(monkeypatch):
    candidate = {
        "chunk_id": "ulp-chunk",
        "parent_section_id": None,
        "unit_key": "textbook_sections:ulp-chunk",
        "text": "A short unsectioned textbook chunk.",
        "full_text": "A short unsectioned textbook chunk.",
        "fts_score": -2.0,
        "corpus": "textbook_sections",
    }
    captured = {}
    expansion_calls = []
    monkeypatch.setattr(sources_db, "_search_sections_fts5", lambda *args, **kwargs: [candidate])
    expand = sources_db._expand_to_chunk_candidates

    def capture_expansion(rows, **kwargs):
        expansion_calls.append(kwargs)
        return expand(rows, **kwargs)

    monkeypatch.setattr(sources_db, "_expand_to_chunk_candidates", capture_expansion)

    def dense_rerank(query, candidates, *, corpus, limit):
        captured.update(query=query, candidates=candidates, corpus=corpus, limit=limit)
        return [{**candidates[0], "dense_score": 0.91, "ranking": "dense"}]

    monkeypatch.setattr(sources_db, "rerank_candidates", dense_rerank)

    results = sources_db._dispatch_corpus_search(
        "textbook_sections",
        bucket_a_phrases=[],
        bucket_b_keywords={"basic"},
        dense_query="basic",
        track="a1",
        candidate_k_per_corpus=1,
    )

    assert expansion_calls == [{"corpus": "textbook_sections", "parent_id_field": "chunk_id"}]
    assert captured["candidates"][0]["unit_key"] == "textbook_sections:ulp-chunk"
    assert captured["candidates"][0]["parent_unit_key"] == "textbook_sections:ulp-chunk"
    assert captured["corpus"] == "textbook_sections"
    assert results[0]["chunk_id"] == "ulp-chunk"
    assert results[0]["dense_score"] == pytest.approx(0.91)
    assert results[0]["ranking"] == "dense"


def test_dispatch_expands_overlength_unsectioned_chunks_for_dense_join(monkeypatch):
    from wiki import dense_rerank

    good_text = " ".join(["relevant"] * 500)
    candidates = [
        {
            "chunk_id": "unsectioned-good",
            "parent_section_id": None,
            "unit_key": "textbook_sections:unsectioned-good",
            "text": good_text,
            "full_text": good_text,
            "fts_score": -20.0,
            "corpus": "textbook_sections",
        },
        {
            "chunk_id": "unsectioned-weak",
            "parent_section_id": None,
            "unit_key": "textbook_sections:unsectioned-weak",
            "text": "weak candidate",
            "full_text": "weak candidate",
            "fts_score": -1.0,
            "corpus": "textbook_sections",
        },
    ]
    monkeypatch.setattr(sources_db, "_search_sections_fts5", lambda *args, **kwargs: candidates)
    class StubTokenizer(FakeTokenizer):
        def decode(self, token_ids, **_kwargs):
            return " ".join(["relevant"] * len(token_ids))

    monkeypatch.setattr(sources_db, "_candidate_tokenizer", lambda corpus: StubTokenizer())
    expand = sources_db._expand_to_chunk_candidates
    expanded_keys = []

    def capture_expansion(rows, **kwargs):
        result = expand(rows, **kwargs)
        expanded_keys.extend(row["unit_key"] for row in result)
        return result

    monkeypatch.setattr(sources_db, "_expand_to_chunk_candidates", capture_expansion)

    vectors = np.zeros((3, dense_rerank.EMBEDDING_DIMS), dtype=np.float32)
    vectors[0, 0] = 1.0
    vectors[1, 0] = 1.0
    vectors[2, 1] = 1.0
    unit_rows = {
        "textbook_sections:unsectioned-good:chunk_0": (0, 0),
        "textbook_sections:unsectioned-good:chunk_1": (0, 1),
        "textbook_sections:unsectioned-weak": (0, 2),
    }
    index = dense_rerank.CorpusEmbeddingIndex(
        corpus="textbook_sections",
        shards={0: vectors},
        unit_rows=unit_rows,
    )
    monkeypatch.setattr(dense_rerank, "load_corpus_index", lambda *args, **kwargs: index)
    monkeypatch.setattr(dense_rerank, "_QUERY_CACHE", {})

    class StubEncoder:
        def encode(self, texts, batch_size=1, max_length=512):
            vector = np.zeros((1, dense_rerank.EMBEDDING_DIMS), dtype=np.float32)
            vector[0, 0] = 1.0
            return vector

    monkeypatch.setattr(
        sources_db,
        "rerank_candidates",
        lambda query, rows, *, corpus, limit=10: dense_rerank.rerank_candidates(
            query,
            rows,
            corpus=corpus,
            limit=limit,
            encoder=StubEncoder(),
        ),
    )

    results = sources_db._dispatch_corpus_search(
        "textbook_sections",
        bucket_a_phrases=[],
        bucket_b_keywords={"relevant"},
        dense_query="relevant",
        track="a1",
        candidate_k_per_corpus=1,
    )

    assert expanded_keys == [
        "textbook_sections:unsectioned-good:chunk_0",
        "textbook_sections:unsectioned-good:chunk_1",
        "textbook_sections:unsectioned-weak",
    ]
    assert results[0]["unit_key"] == "textbook_sections:unsectioned-good:chunk_0"
    assert results[0]["dense_score"] == pytest.approx(1.0)
    assert results[0]["ranking"] == "dense"


def test_search_sources_archaic_strategy_is_reserved(tmp_path):
    discovery_path = tmp_path / "demo.yaml"
    discovery_path.write_text("query_keywords: []\n", encoding="utf-8")

    result = {
        "corpus": "archaic_literary",
        "chunk_id": "lit-1",
        "full_text": "Архаїчний уривок.",
        "text": "Архаїчний уривок.",
    }
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sources_db, "_search_archaic_metadata", lambda *args, **kwargs: [result])
        results = sources_db.search_sources(discovery_path, track="ruth", strategy="archaic_metadata")

    assert results == [result]


@pytest.mark.parametrize("env", [{"SOURCES_MCP_NO_DENSE": "1"}, {}])
def test_search_sources_keyword_path_needs_no_model_assets(monkeypatch, tmp_path, env):
    from wiki import dense_rerank

    conn = _make_conn()
    _seed_conn(conn)
    monkeypatch.setattr(sources_db, "_get_conn", lambda: conn)
    monkeypatch.setattr(sources_db, "_CORPORA", ("textbook_sections",))
    monkeypatch.delenv(dense_rerank.NO_DENSE_ENV, raising=False)
    monkeypatch.delenv(dense_rerank.CPU_DENSE_ENV, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    # No env → the CPU-host default, where dense rerank is opt-in.
    monkeypatch.setattr(dense_rerank, "_accelerator_available", lambda: False)
    monkeypatch.setattr(
        dense_rerank,
        "load_corpus_index",
        lambda corpus, **_kwargs: dense_rerank.CorpusEmbeddingIndex(
            corpus=corpus,
            shards={0: np.zeros((1, dense_rerank.EMBEDDING_DIMS), dtype=np.float16)},
            unit_rows={"textbook_sections:101": (0, 0)},
        ),
    )

    def missing_assets(*_args, **_kwargs):
        raise OSError("Can't load tokenizer for 'BAAI/bge-m3'")

    monkeypatch.setattr(sources_db, "_get_tokenizer", missing_assets)
    monkeypatch.setattr(dense_rerank, "_get_tokenizer", missing_assets)
    monkeypatch.setattr(dense_rerank, "_get_encoder", missing_assets)
    monkeypatch.setattr(
        sources_db,
        "build_query_buckets",
        lambda query, track: (['"апостроф і наголос"'], {"апостроф", "наголос"}),
    )
    discovery_path = tmp_path / "demo.yaml"
    discovery_path.write_text("query_keywords: []\n", encoding="utf-8")

    results = sources_db.search_sources(discovery_path, track="a1", limit=5)

    assert [row["unit_key"] for row in results] == ["textbook_sections:101"]
    assert results[0]["section_title"] == "Апостроф і наголос"
    assert results[0]["dense_score"] == 0.0


_NO_INDEX_SEARCH = """
import functools, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from wiki import dense_rerank, sources_db

db_path, manifest_db = Path(sys.argv[2]), Path(sys.argv[3])
conn = sources_db._open_conn(db_path, read_only=True)
sources_db._get_conn = lambda: conn
sources_db._CORPORA = ("textbook_sections",)
sources_db.dense_rerank_enabled = functools.partial(dense_rerank.dense_rerank_enabled, manifest_db=manifest_db)
sources_db.rerank_candidates = functools.partial(dense_rerank.rerank_candidates, manifest_db=manifest_db)
results = sources_db.search_sources("апостроф і наголос", track="a1", limit=5)
assert results and results[0]["unit_key"] == "textbook_sections:101", results
loaded = sorted(name for name in ("torch", "transformers") if name in sys.modules)
assert not loaded, f"keyword-only search imported {loaded}"
"""


@pytest.mark.parametrize("no_dense", [True, False], ids=["no-dense-switch", "cpu-default"])
def test_no_index_search_never_imports_torch_or_transformers(tmp_path, no_dense):
    from wiki import dense_rerank

    db_path = tmp_path / "sources.db"
    seeded = _make_conn()
    _seed_conn(seeded)
    seeded.commit()
    with sqlite3.connect(db_path) as target:
        seeded.backup(target)
    env = {
        name: value
        for name, value in os.environ.items()
        if name not in {dense_rerank.NO_DENSE_ENV, dense_rerank.CPU_DENSE_ENV}
    }
    if no_dense:
        env[dense_rerank.NO_DENSE_ENV] = "1"

    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            _NO_INDEX_SEARCH,
            str(Path(sources_db.__file__).resolve().parents[1]),
            str(db_path),
            str(tmp_path / "embeddings" / "manifest.db"),
        ],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr


def test_candidate_pieces_keep_whole_unit_without_tokenizer():
    pieces = sources_db._candidate_pieces("Ціла стаття.", corpus="wikipedia", tokenizer=None)

    assert [(piece.chunk_index, piece.text, piece.extra_metadata) for piece in pieces] == [(0, "Ціла стаття.", {})]
    assert sources_db._candidate_pieces("", corpus="wikipedia", tokenizer=None) == []


_NEW_LOOKUP_INDEXES = ("idx_literary_source_file", "idx_literary_chunk_id", "idx_textbooks_chunk_id")


def _published_literary_store(tmp_path: Path, monkeypatch, *, without: tuple[str, ...] = ()) -> None:
    """Publish a store with the builder's schema, minus the indexes an older store lacks."""
    from wiki.build_sources_db import SCHEMA

    path = tmp_path / sources_db.GENERATIONS_DIRNAME / "literary.db"
    path.parent.mkdir()
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    for index in without:
        conn.execute(f"DROP INDEX IF EXISTS {index}")
    rows = [
        # (chunk, source file, work): "shared" is a work of one file and the name of another file.
        *[(f"a{n}", "book-a", "work_a") for n in range(4)],
        ("s0", "book-s", "shared"),
        *[(f"b{n}", "book-b", "work_b") for n in range(3)],
        ("s1", "shared", "work_c"),
        ("s2", "book-s", "shared"),
    ]
    conn.executemany(
        "INSERT INTO literary_texts (chunk_id, text, source_file, work_id, language_period) VALUES (?, ?, ?, ?, 'modern')",
        [(chunk, f"text {chunk}", source, work) for chunk, source, work in rows],
    )
    conn.commit()
    conn.close()
    path.chmod(0o444)
    monkeypatch.setattr(sources_db, "SOURCES_DB_PATH", path)
    monkeypatch.setattr(sources_db, "_conn", None)
    monkeypatch.setattr(sources_db, "_thread_readers", threading.local())


def _neighbour_keys(parent_key: str, chunk_id: str) -> list[str]:
    hit = {"corpus": "modern_literary", "parent_key": parent_key, "chunk_id": chunk_id, "full_text": ""}
    return [key.removeprefix("modern_literary:") for key in sources_db._expand_literary_neighbors(hit)["context_unit_keys"]]


def _table_scans(conn: sqlite3.Connection, statements: list[str]) -> list[str]:
    return [
        statement
        for statement in statements
        if statement.lstrip().startswith("SELECT")
        for step in conn.execute(f"EXPLAIN QUERY PLAN {statement}").fetchall()
        if step[3] == "SCAN literary_texts"
    ]


def test_literary_hits_do_not_each_scan_a_store_without_the_source_file_index(tmp_path, monkeypatch):
    """Defect: every literary hit read the whole table, because source_file has no index."""
    _published_literary_store(tmp_path, monkeypatch, without=_NEW_LOOKUP_INDEXES)
    conn = sources_db._get_conn()
    statements: list[str] = []
    conn.set_trace_callback(statements.append)
    try:
        found = [_neighbour_keys("work_a", "a1"), _neighbour_keys("work_b", "b0"), _neighbour_keys("work_a", "a3")]
    finally:
        conn.set_trace_callback(None)

    assert found == [["a0", "a1", "a2"], ["b0", "b1"], ["a2", "a3"]]
    # One listing of the source file names per generation, whatever the number of hits.
    assert len(_table_scans(conn, statements)) == 1


@pytest.mark.parametrize("without", [(), _NEW_LOOKUP_INDEXES], ids=["new store", "older store"])
def test_neighbours_of_a_key_that_is_a_work_and_a_source_file_come_from_both(tmp_path, monkeypatch, without):
    """Defect: a lookup by work_id alone loses the rows whose source_file is the key."""
    _published_literary_store(tmp_path, monkeypatch, without=without)

    assert _neighbour_keys("shared", "s1") == ["s0", "s1", "s2"]


@pytest.mark.parametrize("maker", ["build", "restore"])
def test_a_new_store_answers_source_file_and_chunk_lookups_from_an_index(maker):
    """Defect: a rebuilt or restored store lacks an index and scans the table for each lookup."""
    from wiki import build_sources_db, restore_literary_metadata

    conn = sqlite3.connect(":memory:")
    conn.executescript(build_sources_db.SCHEMA)
    tables = ["literary_texts", "textbooks"]
    if maker == "restore":
        tables = ["literary_texts"]
        for name, in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'index' AND tbl_name = 'literary_texts'"
        ).fetchall():
            conn.execute(f"DROP INDEX {name}")
        restore_literary_metadata._ensure_columns_and_indexes(conn)

    lookups = [f"SELECT * FROM {table} WHERE chunk_id = 'x'" for table in tables]
    lookups.append("SELECT id FROM literary_texts WHERE (work_id = 'x' OR source_file = 'x') ORDER BY id")
    plans = {sql: [row[3] for row in conn.execute(f"EXPLAIN QUERY PLAN {sql}")] for sql in lookups}
    assert [sql for sql, plan in plans.items() if any(step.startswith("SCAN") for step in plan)] == []
