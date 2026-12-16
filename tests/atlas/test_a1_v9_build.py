"""Defect classes of the A1 v9 word list, decisions, isolated build, SQLite indexes, and browse page."""

from __future__ import annotations

import copy
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.atlas.a1_v9 import build, decisions, examples, preview, sources, words


class _FakeReaders:
    """Minimal in-memory reader stand-in for `decide` and `build_course` tests (no store access)."""

    def __init__(
        self,
        passages: dict[tuple[str, int], dict[str, Any]],
        forms_by_entry: dict[int, list[dict[str, Any]]],
        dict_articles: dict[str, list[dict[str, Any]]] | None = None,
        *,
        ulif_by_lemma: dict[str, list[dict[str, Any]]] | None = None,
        sum20_mirror_by_lemma: dict[str, list[dict[str, Any]]] | None = None,
        vts_by_lemma: dict[str, list[dict[str, Any]]] | None = None,
        analyses_by_form: dict[str, list[dict[str, Any]]] | None = None,
    ) -> None:
        self._passages = passages
        self._forms = forms_by_entry
        self._dict_articles = dict_articles or {}
        self._ulif = ulif_by_lemma or {}
        self._sum20_mirror = sum20_mirror_by_lemma or {}
        self._vts = vts_by_lemma or {}
        self._analyses = analyses_by_form or {}

    def pins(self) -> dict[str, str]:
        return {
            "sources_generation": "test-gen",
            "vesum_build_sha256": "a" * 64,
            "stress_oracle_sha256": "b" * 64,
        }

    def read_passage(self, table: str, row_id: int) -> dict[str, Any] | None:
        return self._passages.get((table, row_id))

    def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
        return self._forms.get(entry_id, [])

    def analyses(self, form: str) -> list[dict[str, Any]]:
        return self._analyses.get(form, [])

    def lemma_entries(self, lemma: str, pos: str) -> list[int]:
        return []

    def ulif_entries(self, lemma: str) -> list[dict[str, Any]]:
        return self._ulif.get(lemma, [])

    def sum20_official(self, key: str) -> list[dict[str, Any]]:
        return list(self._dict_articles.get(key, []))

    def sum20_mirror(self, key: str) -> list[dict[str, Any]]:
        return self._sum20_mirror.get(key, [])

    def vts(self, key: str) -> list[dict[str, Any]]:
        return self._vts.get(key, [])


def _sum20_article(row_id: int, headword: str, text: str) -> dict[str, Any]:
    return {
        "table": "sum20_articles",
        "id": row_id,
        "headword": headword,
        "article_text": text,
        "sha256": sources.text_sha256(text),
    }


def _committed_records() -> list[dict[str, Any]]:
    path = words.ROOT / "registry/atlas/a1-v9/records.jsonl"
    return [json.loads(line) for line in path.read_text().split("\n") if line]


def test_word_list_normalization_old_module_45_and_rerun_preserves_ids(tmp_path: Path) -> None:
    """Defect class: key normalization misses punctuation/stress/apostrophe variants, old module 45 leaks
    into the word list, multi-entry keys silently pick one VESUM entry, or a rerun changes minted card IDs."""
    (tmp_path / "registry/atlas/a1").mkdir(parents=True)
    (tmp_path / "registry/atlas/a1-v9").mkdir(parents=True)
    (tmp_path / "registry/atlas/identity").mkdir(parents=True)
    (tmp_path / "curriculum/l2-uk-en/evidence/a1").mkdir(parents=True)
    (tmp_path / "plans").mkdir(parents=True)

    curriculum = {"levels": {"a1-v1": {"modules": [f"mod-{i}" for i in range(1, 56)]}}}
    (tmp_path / "curriculum/l2-uk-en/curriculum.yaml").write_text(yaml.safe_dump(curriculum))

    plan = (
        "## Sections and lessons\n"
        "| # | Lesson | Goal | Exchange | old | OHO |\n"
        "|---|---|---|---|---|---|\n"
        "| 1 | L1 | g | e | 1 | 01 |\n"
        "| 2 | L2 | g | e | 2 | 02 |\n"
        "## Section 1 in detail\n"
        "### Lesson 1. Перші літери\n"
        "- **Words to read:** кіт.\n"
        "## Open items\n"
    )
    (tmp_path / "plans/a1-plan-v4.md").write_text(plan)

    inventory = {
        "normalization": {"context_pos": {"noun": "noun", "verb": "verb"}},
        "rows": [
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-1/vocabulary.yaml#/0",
                "key": "сім’я́!",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 100,
                    "pos": "noun",
                    "lemma": "сім'я",
                    "candidates": [100],
                },
                "source": {"word": "сім’я́!", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-2/vocabulary.yaml#/0",
                "key": "сім'я",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 100,
                    "pos": "noun",
                    "lemma": "сім'я",
                    "candidates": [100],
                },
                "source": {"word": "сім'я", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-2/vocabulary.yaml#/1",
                "key": "замок",
                "mapping": {
                    "kind": "ambiguous",
                    "resolution": "ambiguous",
                    "entry_id": None,
                    "pos": None,
                    "candidates": [10, 11],
                },
                "source": {"word": "замок", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-45/vocabulary.yaml#/0",
                "key": "відтоді",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 999,
                    "pos": "adv",
                    "lemma": "відтоді",
                    "candidates": [999],
                },
                "source": {"word": "відтоді", "pos": "adv"},
            },
        ],
    }
    (tmp_path / "registry/atlas/a1-v1-inventory.json").write_text(json.dumps(inventory))

    word_store = {
        "level": "a1",
        "words": [
            {
                "id": "W-001",
                "lemma": "кіт",
                "pos": "noun",
                "entry": {"source": "vesum", "entry_id": 200},
                "forms": [{"form": "кіт", "tags": "noun:anim:m:v_naz"}],
            }
        ],
    }
    (tmp_path / "curriculum/l2-uk-en/evidence/a1/_words.yaml").write_text(yaml.safe_dump(word_store))

    selection = {
        "records": [
            {
                "word_id": "W-001",
                "text": "кіт",
                "pos": "noun",
                "status": "selected",
                "card_id": "wc_000000000001",
                "entry": {"source": "vesum", "entry_id": 200},
            }
        ]
    }
    (tmp_path / "registry/atlas/a1/selection.json").write_text(json.dumps(selection))

    doc1 = words.write_word_list(tmp_path)
    by_word = {row["word"]: row for row in doc1["rows"]}
    assert set(by_word) == {"сім'я", "замок", "кіт"}
    assert doc1["counts"]["left_out_old_module_45"] == 1
    assert doc1["left_out_old_module_45"] == ["відтоді"]
    assert by_word["кіт"]["card_id"] == "wc_000000000001"
    assert by_word["кіт"]["lesson"] == 1
    assert by_word["сім'я"]["lesson"] == 1
    assert by_word["замок"]["entry"] is None
    assert by_word["замок"]["reason"] == "several_dictionary_entries"

    first_bytes = (tmp_path / words.WORDS_FILE).read_bytes()
    doc2 = words.write_word_list(tmp_path, check=True)
    assert doc2 == doc1
    assert (tmp_path / words.WORDS_FILE).read_bytes() == first_bytes


def test_committed_words_json_matches_git_inputs_and_preserves_selection_ids() -> None:
    """Defect class: committed `registry/atlas/a1-v9/words.json` drifts from Git inputs, drops an
    existing `selection.json` card ID, or collides with a non-A1 pilot homonym card ID."""
    doc = words.write_word_list(words.ROOT, check=True)
    rows = doc["rows"]
    card_ids = [r["card_id"] for r in rows]
    assert len(card_ids) == len(set(card_ids))
    assert all(words.CARD_ID_RE.fullmatch(cid) for cid in card_ids)

    selection = json.loads((words.ROOT / words.SELECTION).read_text())
    selected_ids = {r["card_id"] for r in selection["records"] if r.get("card_id")}
    assert selected_ids <= set(card_ids)

    pilot = json.loads((words.ROOT / words.PILOT).read_text())
    non_a1_homonyms = {
        c["card_id"]
        for group in (pilot.get("homonym_cards") or {}).values()
        for c in group["cards"]
        if not c["a1_view"]
    }
    assert not (non_a1_homonyms & set(card_ids))
    assert doc["counts"]["multiword"] == 184
    assert doc["counts"]["left_out_old_module_45"] == 12


def test_sources_vts_and_ulif_queries_use_sqlite_indexes_and_preserve_order() -> None:
    """Defect class: `SourceReaders.vts` or `SourceReaders.ulif_entries` falls back to a full-table scan
    on `sources.db`, drops exact case-sensitive VTS matching, or loses deterministic `ORDER BY id`."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE slovnyk_me_entries ("
        "id INTEGER PRIMARY KEY, dictionary_slug TEXT, use_role TEXT, "
        "sovietization_risk INTEGER, normalized_word TEXT, text TEXT)"
    )
    conn.execute("CREATE INDEX idx_vts_word ON slovnyk_me_entries(normalized_word COLLATE NOCASE)")
    conn.execute("INSERT INTO slovnyk_me_entries VALUES (2, 'vts', 'reference', 0, 'Мама', 'UPPER')")
    conn.execute("INSERT INTO slovnyk_me_entries VALUES (1, 'vts', 'reference', 0, 'мама', 'LOWER')")

    conn.execute(
        "CREATE TABLE ulif_dictua_entries ("
        "id INTEGER PRIMARY KEY, canonical_headword TEXT, grammatical_label TEXT, "
        "content_sha256 TEXT, status TEXT, sense_gloss TEXT, normalized_query TEXT)"
    )
    conn.execute("CREATE INDEX idx_ulif_status_query ON ulif_dictua_entries(status, normalized_query)")
    conn.execute("INSERT INTO ulif_dictua_entries VALUES (10, 'ма́ма', 'іменник', 'h1', 'ok', '', 'мама')")
    conn.execute("INSERT INTO ulif_dictua_entries VALUES (4, 'ма́ма', 'іменник', 'h2', 'parse_error', '', 'мама')")

    vts_plan = " ".join(
        str(r)
        for r in conn.execute(
            "EXPLAIN QUERY PLAN SELECT id, text FROM slovnyk_me_entries "
            "WHERE dictionary_slug='vts' AND use_role='reference' AND sovietization_risk=0 "
            "AND normalized_word=? COLLATE NOCASE AND normalized_word=? ORDER BY id",
            ("мама", "мама"),
        )
    )
    ulif_plan = " ".join(
        str(r)
        for r in conn.execute(
            "EXPLAIN QUERY PLAN SELECT id, canonical_headword, grammatical_label, content_sha256, status, sense_gloss "
            "FROM ulif_dictua_entries "
            "WHERE status IN ('ok', 'not_found', 'transient_error', 'parse_error') AND normalized_query=? ORDER BY id",
            ("мама",),
        )
    )
    assert "USING INDEX idx_vts_word" in vts_plan
    assert "USING INDEX idx_ulif_status_query" in ulif_plan

    reader = sources.SourceReaders.__new__(sources.SourceReaders)
    reader.sources = conn
    vts_rows = reader.vts("мама")
    assert [r["id"] for r in vts_rows] == [1]
    ulif_rows = reader.ulif_entries("мама")
    assert [r["id"] for r in ulif_rows] == [4, 10]


def test_decide_keeps_approved_rows_recomputes_digests_and_isolates_failures(tmp_path: Path) -> None:
    """Defect class: `decide` admits doubtful/same-family picks, skips verbatim store re-read, or lets
    one invalid row abort the rest of the batch."""
    chunk = "Ранок.\n\nМама готує сніданок.\n"
    sentence = "Мама готує сніданок."
    start = chunk.index(sentence)
    end = start + len(sentence)

    readers = _FakeReaders(
        passages={
            ("textbooks", 123): {
                "table": "textbooks",
                "id": 123,
                "chunk_id": "tb_123",
                "source_file": "1-klas-test",
                "text": chunk,
            }
        },
        forms_by_entry={},
        dict_articles={
            "мама": [_sum20_article(1, "МАМА", "МА́МА, и, ж. 1. Жінка стосовно її дітей.")],
            "тато": [_sum20_article(2, "ТАТО", "ТА́ТО, а, ч. 1. Жінка стосовно її дітей.")],
            "сік": [_sum20_article(3, "СІК", "СІК, со́ку, ч. 1. Жінка стосовно її дітей.")],
        },
    )
    words_doc = {
        "rows": [
            {"card_id": "wc_000000000001", "word": "мама", "entry": 100, "pos": "noun", "kind": "word", "lesson": 1},
            {"card_id": "wc_000000000002", "word": "тато", "entry": 101, "pos": "noun", "kind": "word", "lesson": 1},
            {"card_id": "wc_000000000003", "word": "сік", "entry": 102, "pos": "noun", "kind": "word", "lesson": 1},
        ]
    }
    def_sha = sources.text_sha256("Жінка стосовно її дітей.")
    picks_doc = {
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "rows": [
            {
                "entry": 100,
                "word": "мама",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "examples": [
                    {"text": sentence, "at": f"textbooks:123 [{start}:{end}]", "tier": "a1"},
                    {"text": "Неправильний текст.", "at": f"textbooks:123 [{start}:{end}]", "tier": "a1"},
                    {"text": sentence, "at": "textbooks:123 [0:6]", "tier": "a1"},
                ],
                "doubt": False,
            },
            {
                "entry": 101,
                "word": "тато",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "examples": [],
                "doubt": True,
            },
            {
                "entry": 102,
                "word": "сік",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "examples": [],
                "doubt": False,
            },
        ],
    }
    review_doc = {
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
        "rows": [
            {
                "entry": 100,
                "sense": "approve",
                "sense_id": "s1",
                "examples": [
                    {"at": f"textbooks:123 [{start}:{end}]", "verdict": "approve"},
                    {"at": "textbooks:123 [0:6]", "verdict": "doubt"},
                ],
                "reason": "",
            },
            {
                "entry": 102,
                "sense": "approve",
                "sense_id": "s1",
                "approved_by": {"model": "gemini-4-neon-high", "family": "google", "task": "self-rev"},
                "examples": [],
                "reason": "",
            },
        ],
    }
    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"
    out_path = tmp_path / "decisions/batch.json"
    picks_path.write_text(json.dumps(picks_doc, ensure_ascii=False))
    review_path.write_text(json.dumps(review_doc, ensure_ascii=False))

    doc, skipped = decisions.decide(picks_path, review_path, out_path, readers, words_doc)
    assert doc["schema"] == "a1-v9-decisions.v1"
    assert set(doc["cards"]) == {"wc_000000000001"}
    card = doc["cards"]["wc_000000000001"]
    assert card["sense_id"] == "s1"
    assert len(card["examples"]) == 1
    assert card["examples"][0]["text"] == sentence
    assert card["examples"][0]["passage"]["chunk_sha256"] == sources.text_sha256(chunk)
    skipped_reasons = {item["reason"] for item in skipped}
    assert {"pick_doubt", "review_not_independent", "text_not_verbatim", "example_not_approved"} <= skipped_reasons


def test_build_isolates_refusal_and_exception_and_applies_finished_gate(tmp_path: Path) -> None:
    """Defect class: one word's Refusal or unexpected exception stops the build, a ready card without an
    approved sense and admitted example is marked finished, or a stale decision digest still applies."""
    committed = [r for r in _committed_records() if r["publication"]["status"] == "ready" and len(r["senses"]) >= 2]
    rec_finished = copy.deepcopy(committed[0])
    rec_stale = copy.deepcopy(committed[1])
    rec_no_dec = copy.deepcopy(committed[2])

    chosen_sense = rec_finished["senses"][1]
    chunk = f"Ранок.\n\n{rec_finished['headword'].capitalize()}.\n"
    ex_text = f"{rec_finished['headword'].capitalize()}."
    start = chunk.index(ex_text)
    end = start + len(ex_text)

    words_path = tmp_path / "words.json"
    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": rec_finished["card_id"],
                "word": rec_finished["headword"],
                "pos": rec_finished["grammar"]["pos"],
                "entry": rec_finished["identity"]["vesum_entry_ids"][0],
                "kind": "word",
                "lesson": 1,
                "word_id": rec_finished["word_id"],
                "reason": None,
            },
            {
                "card_id": rec_stale["card_id"],
                "word": rec_stale["headword"],
                "pos": rec_stale["grammar"]["pos"],
                "entry": rec_stale["identity"]["vesum_entry_ids"][0],
                "kind": "word",
                "lesson": 2,
                "word_id": rec_stale["word_id"],
                "reason": None,
            },
            {
                "card_id": rec_no_dec["card_id"],
                "word": rec_no_dec["headword"],
                "pos": rec_no_dec["grammar"]["pos"],
                "entry": rec_no_dec["identity"]["vesum_entry_ids"][0],
                "kind": "word",
                "lesson": 3,
                "word_id": rec_no_dec["word_id"],
                "reason": None,
            },
            {
                "card_id": "wc_refusal00001",
                "word": "зламане",
                "pos": "noun",
                "entry": 999001,
                "kind": "word",
                "lesson": 4,
                "word_id": None,
                "reason": None,
            },
            {
                "card_id": "wc_crash0000001",
                "word": "виняток",
                "pos": "noun",
                "entry": 999002,
                "kind": "word",
                "lesson": 5,
                "word_id": None,
                "reason": None,
            },
            {
                "card_id": "wc_ambig0000001",
                "word": "замок",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 6,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
        ],
    }
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))

    passage = {
        "table": "textbooks",
        "id": 77,
        "span": [start, end],
        "chunk_sha256": sources.text_sha256(chunk),
    }
    def_sha = sources.text_sha256(chosen_sense["definition"])
    val_sha = decisions.decision_example_digest(
        rec_finished["card_id"],
        rec_finished["identity"]["vesum_entry_ids"][0],
        chosen_sense["sense_id"],
        def_sha,
        ex_text,
        passage,
    )
    decisions_dir = tmp_path / "decisions"
    decisions_dir.mkdir()
    (decisions_dir / "batch.json").write_text(
        json.dumps(
            {
                "schema": "a1-v9-decisions.v1",
                "picks_sha256": "1" * 64,
                "review_sha256": "2" * 64,
                "cards": {
                    rec_finished["card_id"]: {
                        "word": rec_finished["headword"],
                        "entry": rec_finished["identity"]["vesum_entry_ids"][0],
                        "sense_id": chosen_sense["sense_id"],
                        "definition_sha256": def_sha,
                        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
                        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
                        "examples": [{"text": ex_text, "passage": passage, "value_sha256": val_sha}],
                    },
                    rec_stale["card_id"]: {
                        "word": rec_stale["headword"],
                        "entry": rec_stale["identity"]["vesum_entry_ids"][0],
                        "sense_id": rec_stale["senses"][0]["sense_id"],
                        "definition_sha256": "0" * 64,
                        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
                        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
                        "examples": [],
                    },
                },
            },
            ensure_ascii=False,
        )
    )

    records_by_id = {
        rec_finished["card_id"]: rec_finished,
        rec_stale["card_id"]: rec_stale,
        rec_no_dec["card_id"]: rec_no_dec,
    }

    def fake_compile(selection: dict[str, Any], *_args: Any) -> dict[str, Any]:
        cid = selection["card_id"]
        if cid == "wc_refusal00001":
            raise sources.Refusal("synthetic_refusal")
        if cid == "wc_crash0000001":
            raise RuntimeError("synthetic_boom")
        return copy.deepcopy(records_by_id[cid])

    def fake_admit(_readers: Any, admission: dict[str, Any], _card_id: str, *_args: Any) -> dict[str, Any]:
        return {
            "text": admission["text"],
            "passage": admission["passage"],
            "sense_id": admission["sense_id"],
            "contributor": admission["contributor"],
            "state": "admitted",
            "reason": None,
            "excluded_scope": [],
            "attribution": "Підручник · 1 клас",
            "value_sha256": admission["review"]["value_sha256"],
            "review": admission["review"],
        }

    readers = _FakeReaders(
        passages={
            ("textbooks", 77): {
                "table": "textbooks",
                "id": 77,
                "chunk_id": "tb_77",
                "source_file": "1-klas-test",
                "text": chunk,
            }
        },
        forms_by_entry={
            rec_finished["identity"]["vesum_entry_ids"][0]: [
                {"form": rec_finished["headword"], "tags": "verb:imperf:inf"}
            ]
        },
    )

    out_dir = tmp_path / "out"
    summary = build.build_course(
        tmp_path,
        readers,
        out_dir,
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
        admit_fn=fake_admit,
    )
    assert summary["total"] == 6
    assert summary["compiled"] == 3
    assert summary["finished"] == 1
    assert summary["waiting"] == 5

    cards_out = [json.loads(line) for line in (out_dir / "cards.jsonl").read_text().split("\n") if line]
    waiting_out = {
        row["card_id"]: row
        for row in (json.loads(line) for line in (out_dir / "waiting.jsonl").read_text().split("\n") if line)
    }
    cards_by_id = {c["card_id"]: c for c in cards_out}

    assert cards_by_id[rec_finished["card_id"]]["views"]["a1"]["sense_id"] == chosen_sense["sense_id"]
    assert rec_finished["card_id"] not in waiting_out
    assert cards_by_id[rec_stale["card_id"]]["views"]["a1"]["sense_id"] is None
    assert "decision_definition_digest_mismatch" in waiting_out[rec_stale["card_id"]]["reasons"]
    assert "sense_not_chosen" in waiting_out[rec_no_dec["card_id"]]["reasons"]
    assert "refusal:synthetic_refusal" in waiting_out["wc_refusal00001"]["reasons"]
    assert "error:RuntimeError:synthetic_boom" in waiting_out["wc_crash0000001"]["reasons"]
    assert waiting_out["wc_ambig0000001"]["reasons"] == ["several_dictionary_entries"]

    # Verify --lessons and --word filters limit the build cleanly.
    out_filtered = tmp_path / "out_l1_2"
    sub_summary = build.build_course(
        tmp_path,
        readers,
        out_filtered,
        lessons=build.parse_lesson_spec("1-2"),
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
        admit_fn=fake_admit,
    )
    assert sub_summary["total"] == 2
    assert sub_summary["finished"] == 1


def test_preview_page_orders_finished_first_lesson_sense_first_and_waiting_reasons_in_ukrainian() -> None:
    """Defect class: browse page fails to put finished cards first, fails to show the chosen lesson sense
    before other dictionary senses, omits plain Ukrainian waiting reasons or collapsible tables, or adds
    network dependencies."""
    committed = _committed_records()
    ready_two = next(r for r in committed if r["publication"]["status"] == "ready" and len(r["senses"]) >= 2)
    other_card = next(r for r in committed if r["card_id"] != ready_two["card_id"])

    finished_card = copy.deepcopy(ready_two)
    chosen = finished_card["senses"][1]
    finished_card["views"]["a1"]["sense_id"] = chosen["sense_id"]
    finished_card["examples"] = [
        {
            "state": "admitted",
            "text": "Приклад речення.",
            "sense_id": chosen["sense_id"],
            "attribution": "Підручник · 1 клас",
            "passage": {"table": "textbooks", "id": 1, "span": [0, 16]},
            "review": {"id": "rev-1", "reviewer_model": "gpt-6.2-sol"},
        }
    ]
    waiting_card = copy.deepcopy(other_card)
    uncompiled = {
        "card_id": "wc_phrase000001",
        "word": "добрий день",
        "pos": None,
        "kind": "phrase",
        "lesson": 1,
        "entry": None,
        "status": "uncompiled",
        "reasons": ["phrase_no_vesum_entry"],
    }

    waiting_rows = [
        {
            "card_id": waiting_card["card_id"],
            "word": waiting_card["headword"],
            "pos": waiting_card["grammar"]["pos"],
            "kind": "word",
            "lesson": 1,
            "entry": None,
            "status": waiting_card["publication"]["status"],
            "reasons": ["sense_not_chosen", "example_unavailable"],
        },
        uncompiled,
    ]
    html = preview.render_browse_page(
        [waiting_card, finished_card],
        waiting_rows,
        {"pins": {"sources_generation": "test-gen"}},
        lessons={finished_card["card_id"]: 10, waiting_card["card_id"]: 1, "wc_phrase000001": 1},
        finished_ids={finished_card["card_id"]},
    )

    # Finished card (lesson 10) still renders ahead of waiting cards (lesson 1) by default.
    assert html.index(f"id='{finished_card['card_id']}'") < html.index(f"id='{waiting_card['card_id']}'")
    assert html.index("Значення для уроку") < html.index("Інші значення словника")
    assert chosen["definition"] in html
    assert "не вибрано значення для уроку" in html
    assert "це словосполучення або вираз без окремої словникової статті ВЕСУМ" in html
    assert "<details class='wc-forms'>" in html
    assert "http://" not in html and "https://" not in html
    assert "<audio" not in html


def test_decide_reads_dictionary_and_literary_tables_and_creates_multi_entry_cards(tmp_path: Path) -> None:
    """Defect class: `decide` drops approved dictionary/literary quotations as `passage_missing` (Fault 1)
    or drops picks for `several_dictionary_entries` words like `коли` as `unknown_word_entry` (Fault 2)."""
    quote = "Чиста вода тече в річці"
    article = f"ВОДА́, и́, ж. 1. Рідина. {quote} (О. Гончар)."
    lit_sent = "Коли сонце сідає, стає тихо."
    q_start = article.index(quote)
    l_start = 0

    class _TableCursor:
        def __init__(self, row: tuple[Any, ...] | None) -> None:
            self._row = row

        def fetchone(self) -> tuple[Any, ...] | None:
            return self._row

    class _MultiTableReaders:
        def __init__(self) -> None:
            self.sources = self
            self._rows = {
                ("sum20_articles", 10): (10, "вода", article, ""),
                ("literary_texts", 20): (
                    20,
                    "lit_20",
                    "ukrlib-test",
                    "М. Коцюбинський",
                    "Твір",
                    "prose",
                    "modern",
                    lit_sent,
                ),
            }

        def execute(self, sql: str, params: tuple[Any, ...]) -> _TableCursor:
            for tbl in ("sum20_articles", "literary_texts"):
                if f"FROM {tbl} " in sql:
                    return _TableCursor(self._rows.get((tbl, params[0])))
            return _TableCursor(None)

        def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if entry_id == 170386:
                return [{"form": "коли", "pos": "adv", "tags": "adv:pron:int:rel"}]
            if entry_id == 170387:
                return [{"form": "коли", "pos": "conj", "tags": "conj:subord"}]
            return []

        def sum20_official(self, key: str) -> list[dict[str, Any]]:
            if key == "коли":
                return [_sum20_article(30, "КОЛИ", "КОЛИ́. 1. В який час.")]
            return []

        def sum20_mirror(self, key: str) -> list[dict[str, Any]]:
            return []

        def vts(self, key: str) -> list[dict[str, Any]]:
            return []

    words_doc = {
        "rows": [
            {
                "card_id": "wc_f3awgyz6stdk",
                "word": "коли",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 3,
                "reason": "several_dictionary_entries",
            }
        ]
    }
    def_sha = sources.text_sha256("В який час.")
    picks_doc = {
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "rows": [
            {
                "entry": 170386,
                "word": "коли",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "examples": [{"text": quote, "at": f"sum20_articles:10 [{q_start}:{q_start + len(quote)}]"}],
            },
            {
                "entry": 170387,
                "word": "коли",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "examples": [{"text": lit_sent, "at": f"literary_texts:20 [{l_start}:{len(lit_sent)}]"}],
            },
        ],
    }
    review_doc = {
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
        "rows": [
            {
                "entry": 170386,
                "sense": "approve",
                "sense_id": "s1",
                "examples": [{"at": f"sum20_articles:10 [{q_start}:{q_start + len(quote)}]", "verdict": "approve"}],
            },
            {
                "entry": 170387,
                "sense": "approve",
                "sense_id": "s1",
                "examples": [{"at": f"literary_texts:20 [{l_start}:{len(lit_sent)}]", "verdict": "approve"}],
            },
        ],
    }
    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"
    out_path = tmp_path / "dec.json"
    picks_path.write_text(json.dumps(picks_doc, ensure_ascii=False))
    review_path.write_text(json.dumps(review_doc, ensure_ascii=False))

    doc1, skipped1 = decisions.decide(picks_path, review_path, out_path, _MultiTableReaders(), words_doc)
    assert skipped1 == []
    assert len(doc1["cards"]) == 2
    entries_out = {c["entry"]: (cid, c) for cid, c in doc1["cards"].items()}
    assert set(entries_out) == {170386, 170387}
    assert entries_out[170386][0] != entries_out[170387][0]
    assert entries_out[170386][1]["pos"] == "adv"
    assert entries_out[170387][1]["pos"] == "conj"
    assert entries_out[170386][1]["examples"][0]["passage"]["table"] == "sum20_articles"
    assert entries_out[170387][1]["examples"][0]["passage"]["table"] == "literary_texts"

    # Re-running decide produces deterministic identical card IDs.
    doc2, _ = decisions.decide(picks_path, review_path, out_path, _MultiTableReaders(), words_doc)
    assert list(doc2["cards"]) == list(doc1["cards"])


def test_page_hides_technical_internals_resolves_cross_ref_filters_gov_and_orders_within_lesson() -> None:
    """Defect class: browse page leaks store names/row numbers/spans/task names/state codes/vesum_rare,
    fails to resolve or gate cross-reference senses, prints `перен.` in Керування, omits top 3 waiting
    reasons, or ignores within-lesson plan order / Ukrainian alphabet."""
    committed = _committed_records()
    base_card = copy.deepcopy(
        next(r for r in committed if r["publication"]["status"] == "ready" and len(r["senses"]) >= 2)
    )

    # Card A: finished card with cross-reference lesson sense, government with `перен.`, wrapped example, vesum_rare
    card_a = copy.deepcopy(base_card)
    card_a["card_id"] = "wc_aaaaaaaaaaaa"
    card_a["headword"] = "кафе"
    card_a["senses"] = [
        {
            "sense_id": "s1",
            "number": 1,
            "definition": "Те саме, що кав'я́рня.",
            "qualifier": "чого, перен.",
            "government": [{"frame": "чого", "reading": None, "locator": "sum20_mirror_articles:40462 [1:5]"}],
            "cross_reference": {
                "status": "resolved",
                "target": "кав'ярня",
                "sense_number": 1,
                "definition": "Невеликий заклад, де подають каву й чай.",
                "source": "sum20_articles",
                "source_label": "СУМ-20",
                "id": 999,
            },
        },
        {"sense_id": "s2", "number": 2, "definition": "Друге значення.", "qualifier": "", "government": []},
    ]
    card_a["views"]["a1"] = {
        "sense_id": "s1",
        "lesson": 1,
        "decision": {
            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-99"},
            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-99"},
        },
    }
    card_a["withheld"] = [{"plain": "кафею", "reason": "vesum_rare"}]
    card_a["examples"] = [
        {
            "state": "admitted",
            "text": "Ми п'ємо каву\nу новому кафе.",
            "sense_id": "s1",
            "attribution": "ulp-2-00-lesson-notes",
            "passage": {
                "table": "textbooks",
                "id": 51880,
                "span": [10, 38],
                "chunk_id": "ulp-2-00-lesson-notes_l0045_w001",
                "source_file": "ulp-2-00-lesson-notes",
            },
            "review": {"id": "rev-task-secret", "reviewer_model": "gpt-6.2-sol"},
        }
    ]

    # Card B: lesson sense has missing cross-reference -> evaluate_card must mark it waiting!
    card_b = copy.deepcopy(base_card)
    card_b["card_id"] = "wc_bbbbbbbbbbbb"
    card_b["headword"] = "ґанок"
    card_b["senses"] = [
        {
            "sense_id": "s1",
            "number": 1,
            "definition": "Те саме, що неіснуючеслово.",
            "qualifier": "",
            "government": [],
            "cross_reference": {"status": "missing", "target": "неіснуючеслово"},
        }
    ]
    card_b["views"]["a1"] = {"sense_id": "s1", "lesson": 1}
    card_b["examples"] = [
        {
            "state": "admitted",
            "text": "Діти сидять на ґанку.",
            "sense_id": "s1",
            "attribution": "Підручник",
            "passage": {"table": "textbooks", "id": 1, "span": [0, 21], "source_file": "1-klas-ukrmova-2023"},
            "review": {"id": "rev-2", "reviewer_model": "gpt-6.2-sol"},
        }
    ]
    is_fin_b, reasons_b = build.evaluate_card(card_b, {"sense_approved": True, "admitted_examples": 1, "reasons": []})
    assert is_fin_b is False
    assert "sense_reference_missing" in reasons_b

    # Card C: finished card in lesson 1 listed BEFORE card_a in plan_order -> must sort ahead of card_a!
    card_c = copy.deepcopy(card_a)
    card_c["card_id"] = "wc_cccccccccccc"
    card_c["headword"] = "тато"

    # Card D: waiting card in lesson 1 (`дерево`) vs `ґанок` -> Ukrainian alphabet puts `ґ` before `д`!
    card_d = copy.deepcopy(card_b)
    card_d["card_id"] = "wc_dddddddddddd"
    card_d["headword"] = "дерево"

    waiting_rows = [
        {"card_id": card_b["card_id"], "word": "ґанок", "lesson": 1, "reasons": ["sense_reference_missing"]},
        {
            "card_id": card_d["card_id"],
            "word": "дерево",
            "lesson": 1,
            "reasons": ["sense_not_chosen", "example_unavailable"],
        },
        {"card_id": "wc_eeeeeeeeeeee", "word": "єнот", "lesson": 1, "kind": "word", "reasons": ["sense_not_chosen"]},
    ]
    html = preview.render_browse_page(
        [card_a, card_b, card_c, card_d],
        waiting_rows,
        {"pins": {"sources_generation": "sources-secret-gen"}},
        lessons={
            card_a["card_id"]: 1,
            card_b["card_id"]: 1,
            card_c["card_id"]: 1,
            card_d["card_id"]: 1,
            "wc_eeeeeeeeeeee": 1,
        },
        finished_ids={card_a["card_id"], card_c["card_id"]},
        plan_order={1: {"тато": 0, "кафе": 1}},
    )

    # 1. Nothing technical in view; closed `Перевірка` line in plain Ukrainian.
    assert "<summary>Перевірка</summary>" in html
    assert "перевірив другий читач" in html
    for forbidden in (
        "sum20_mirror_articles",
        "sum20_articles",
        "slovnyk_me_entries",
        "textbooks:51880",
        "[10:38]",
        "rev-task-secret",
        "pick-99",
        "vesum_rare",
        "sense_reference_missing",
        "sense_not_chosen",
        "sources-secret-gen",
        "ulp-2-00-lesson-notes",
        "#40462",
    ):
        assert forbidden not in html, f"Technical string leaked into HTML: {forbidden}"
    assert "рідковживаний" in html
    assert "Ukrainian Lessons Podcast, сезон 2, урок 45" in html

    # 2. Cross-reference resolved definition shown under it with source.
    assert "Невеликий заклад, де подають каву й чай." in html
    assert "Статтю для «неіснуючеслово» не знайдено." in html

    # 3. Lesson meaning first and larger, other meanings in smaller print.
    assert "wc-lesson-sense" in html and "wc-other-senses" in html

    # 4. Wrapped two-line example shown whole with one space.
    assert "Ми п&#x27;ємо каву у новому кафе." in html

    # 5. Top summary shows finished/total, waiting, and top 3 waiting reasons in plain Ukrainian.
    assert "Готових карток: 2 із 5 · очікують: 3." in html
    assert "Найчастіші причини очікування:" in html

    # 6. Plan order within lesson (`тато` before `кафе`), Ukrainian alphabet for others (`ґанок` before `дерево`).
    assert html.index("id='wc_cccccccccccc'") < html.index("id='wc_aaaaaaaaaaaa'")
    assert html.index("id='wc_bbbbbbbbbbbb'") < html.index("id='wc_dddddddddddd'")

    # 7. Керування shows only governed frame (`чого`), never `перен.`.
    gov_section = html.split("<h3>Керування</h3>", 1)[1].split("</ul>", 1)[0]
    assert "1: чого" in gov_section
    assert "перен" not in gov_section


def test_f1_same_family_via_declared_label_unknown_model_or_row_override_is_refused(tmp_path: Path) -> None:
    """Defect class (F1): same-family approval slips through via a declared-family label in answer files,
    an unknown model name, or a per-row actor override that contradicts CLI attestation."""
    def_text = "Жінка стосовно її дітей."
    def_sha = sources.text_sha256(def_text)
    readers = _FakeReaders(
        passages={},
        forms_by_entry={},
        dict_articles={
            "мама": [_sum20_article(1, "МАМА", f"МА́МА, и, ж. 1. {def_text}")],
            "тато": [_sum20_article(2, "ТАТО", f"ТА́ТО, а, ч. 1. {def_text}")],
            "дім": [_sum20_article(3, "ДІМ", f"ДІМ, до́му, ч. 1. {def_text}")],
        },
    )
    words_doc = {
        "rows": [
            {"card_id": "wc_000000000001", "word": "мама", "entry": 100, "pos": "noun", "kind": "word", "lesson": 1},
            {"card_id": "wc_000000000002", "word": "тато", "entry": 101, "pos": "noun", "kind": "word", "lesson": 1},
            {"card_id": "wc_000000000003", "word": "дім", "entry": 102, "pos": "noun", "kind": "word", "lesson": 1},
        ]
    }
    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"
    out_path = tmp_path / "dec.json"

    # Case 1: hydrogen declares family "gemini" and neon (google) reviews -> MUST be refused as same-family.
    picks_path.write_text(
        json.dumps(
            {
                "picked_by": {"model": "gemini-4-hydrogen-medium", "family": "gemini", "task": "pick-h"},
                "rows": [
                    {"entry": 100, "word": "мама", "sense_id": "s1", "definition_sha256": def_sha, "examples": []},
                ],
            },
            ensure_ascii=False,
        )
    )
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gemini-4-neon-high", "family": "google", "task": "rev-n"},
                "rows": [{"entry": 100, "sense": "approve", "sense_id": "s1", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc1, skipped1 = decisions.decide(picks_path, review_path, out_path, readers, words_doc)
    assert doc1["cards"] == {}
    assert [s["reason"] for s in skipped1] == ["review_not_independent"]

    # Case 2: CLI attests neon as picker; row 100 claims gpt-6.2-sol -> skipped as picker_model_mismatch;
    # row 101 omits row picked_by and is approved by Sol -> accepted with neon/google;
    # row 102 has review override naming claude-opus-5-5 when CLI attests Sol -> skipped as reviewer_model_mismatch.
    picks_path.write_text(
        json.dumps(
            {
                "picked_by": {"model": "gpt-6.2-sol", "family": "fake", "task": "pick-doc"},
                "rows": [
                    {
                        "entry": 100,
                        "word": "мама",
                        "sense_id": "s1",
                        "definition_sha256": def_sha,
                        "picked_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "spoof"},
                        "examples": [],
                    },
                    {"entry": 101, "word": "тато", "sense_id": "s1", "definition_sha256": def_sha, "examples": []},
                    {"entry": 102, "word": "дім", "sense_id": "s1", "definition_sha256": def_sha, "examples": []},
                ],
            },
            ensure_ascii=False,
        )
    )
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "family": "wrong-label", "task": "rev-doc"},
                "rows": [
                    {"entry": 100, "sense": "approve", "sense_id": "s1", "examples": []},
                    {"entry": 101, "sense": "approve", "sense_id": "s1", "examples": []},
                    {
                        "entry": 102,
                        "sense": "approve",
                        "sense_id": "s1",
                        "approved_by": {"model": "claude-opus-5-5", "family": "anthropic", "task": "spoof-rev"},
                        "examples": [],
                    },
                ],
            },
            ensure_ascii=False,
        )
    )
    doc2, skipped2 = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high", "task": "cli-pick"},
        approved_by_override={"model": "gpt-6.2-sol", "task": "cli-rev"},
    )
    assert set(doc2["cards"]) == {"wc_000000000002"}
    assert doc2["cards"]["wc_000000000002"]["picked_by"] == {
        "model": "gemini-4-neon-high",
        "family": "google",
        "task": "cli-pick",
    }
    assert doc2["cards"]["wc_000000000002"]["approved_by"] == {
        "model": "gpt-6.2-sol",
        "family": "openai",
        "task": "cli-rev",
    }
    assert {s["reason"] for s in skipped2} == {"picker_model_mismatch", "reviewer_model_mismatch"}

    # Case 3: unknown model refused in CLI override, answer file, and apply_decision.
    with pytest.raises(sources.Refusal, match="unknown_picker_model"):
        decisions.decide(
            picks_path,
            review_path,
            out_path,
            readers,
            words_doc,
            picked_by_override={"model": "unknown-llm-9", "task": "t1"},
        )
    committed = next(r for r in _committed_records() if r["publication"]["status"] == "ready")
    rec = copy.deepcopy(committed)
    sense = rec["senses"][0]
    for bad_picked in (
        {"model": "gemini-4-hydrogen-medium", "family": "gemini", "task": "p1"},
        {"model": "unknown-llm-9", "family": "other", "task": "p1"},
    ):
        outcome = decisions.apply_decision(
            rec,
            {
                "entry": rec["identity"]["vesum_entry_ids"][0],
                "sense_id": sense["sense_id"],
                "definition_sha256": sources.text_sha256(sense["definition"]),
                "picked_by": bad_picked,
                "approved_by": {"model": "gemini-4-neon-high", "family": "google", "task": "r1"},
                "examples": [],
            },
            readers,
            {rec["headword"]},
        )
        assert outcome["sense_approved"] is False
        assert outcome["reasons"] == ["decision_review_not_independent"]


def test_f2_sense_approval_requires_bound_sense_id_or_matching_picks_sha256_and_live_store_digest(
    tmp_path: Path,
) -> None:
    """Defect class (F2): a review approval without sense_id silently binds to a changed picks file,
    a review naming a different sense_id is accepted, or decide skips re-reading the live store definition."""
    def1 = "Жінка стосовно її дітей."
    def2 = "Звертання до матері."
    sha1 = sources.text_sha256(def1)
    readers = _FakeReaders(
        passages={},
        forms_by_entry={},
        dict_articles={
            "мама": [_sum20_article(1, "МАМА", f"МА́МА, и, ж. 1. {def1} 2. {def2}")],
        },
    )
    words_doc = {
        "rows": [
            {"card_id": "wc_000000000001", "word": "мама", "entry": 100, "pos": "noun", "kind": "word", "lesson": 1}
        ]
    }
    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"
    out_path = tmp_path / "dec.json"

    picks_bytes = json.dumps(
        {
            "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
            "rows": [{"entry": 100, "word": "мама", "sense_id": "s1", "definition_sha256": sha1, "examples": []}],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(picks_bytes)
    picks_sha = hashlib.sha256(picks_bytes).hexdigest()

    # 1. Review without sense_id is skipped when --picks-sha256 is not supplied.
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 100, "sense": "approve", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc_no_sha, sk_no_sha = decisions.decide(picks_path, review_path, out_path, readers, words_doc)
    assert doc_no_sha["cards"] == {}
    assert [s["reason"] for s in sk_no_sha] == ["review_sense_id_missing"]

    # 2. Wrong --picks-sha256 raises Refusal.
    with pytest.raises(sources.Refusal, match="picks_sha256_mismatch"):
        decisions.decide(picks_path, review_path, out_path, readers, words_doc, picks_sha256="0" * 64)

    # 3. Exact --picks-sha256 allows legacy review rows without sense_id.
    doc_ok, sk_ok = decisions.decide(picks_path, review_path, out_path, readers, words_doc, picks_sha256=picks_sha)
    assert set(doc_ok["cards"]) == {"wc_000000000001"}
    assert sk_ok == []

    # 4. Review naming a different sense_id is skipped even with matching --picks-sha256.
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 100, "sense": "approve", "sense_id": "s2", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc_mis, sk_mis = decisions.decide(picks_path, review_path, out_path, readers, words_doc, picks_sha256=picks_sha)
    assert doc_mis["cards"] == {}
    assert [s["reason"] for s in sk_mis] == ["review_sense_mismatch"]

    # 5. Pick digest that disagrees with live store definition is skipped by decide.
    picks_path.write_text(
        json.dumps(
            {
                "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
                "rows": [
                    {
                        "entry": 100,
                        "word": "мама",
                        "sense_id": "s1",
                        "definition_sha256": sources.text_sha256("Застаріле значення."),
                        "examples": [],
                    }
                ],
            },
            ensure_ascii=False,
        )
    )
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 100, "sense": "approve", "sense_id": "s1", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc_stale, sk_stale = decisions.decide(picks_path, review_path, out_path, readers, words_doc)
    assert doc_stale["cards"] == {}
    assert [s["reason"] for s in sk_stale] == ["definition_digest_mismatch"]


def test_f3_cross_reference_target_locator_and_digest_pinned_in_decision_and_verified_at_build(
    tmp_path: Path,
) -> None:
    """Defect class (F3): a cross-reference target definition is shown without a recorded locator/digest
    in the decision, or a changed target article fails to put the card back on the waiting list."""
    ref_def = "Те саме, що кав'я́рня."
    target_def = "Невеликий заклад, де подають каву й чай."
    target_article = f"КАВ'Я́РНЯ, і, ж. 1. {target_def}"
    readers = _FakeReaders(
        passages={},
        forms_by_entry={},
        dict_articles={
            "кафе": [_sum20_article(10, "КАФЕ", f"КАФЕ́, невідм., с. 1. {ref_def}")],
            "кав'ярня": [_sum20_article(20, "КАВ'ЯРНЯ", target_article)],
        },
    )
    words_doc = {
        "rows": [
            {"card_id": "wc_000000000010", "word": "кафе", "entry": 200, "pos": "noun", "kind": "word", "lesson": 1}
        ]
    }
    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"
    out_path = tmp_path / "dec.json"
    picks_path.write_text(
        json.dumps(
            {
                "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
                "rows": [
                    {
                        "entry": 200,
                        "word": "кафе",
                        "sense_id": "s1",
                        "definition_sha256": sources.text_sha256(ref_def),
                        "examples": [],
                    }
                ],
            },
            ensure_ascii=False,
        )
    )
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 200, "sense": "approve", "sense_id": "s1", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc, skipped = decisions.decide(picks_path, review_path, out_path, readers, words_doc)
    assert skipped == []
    card_dec = doc["cards"]["wc_000000000010"]
    assert card_dec["cross_reference"]["source"] == "sum20_articles"
    assert card_dec["cross_reference"]["id"] == 20
    assert card_dec["cross_reference"]["sense_number"] == 1
    assert card_dec["cross_reference"]["locator"].startswith("sum20_articles:20 [")
    assert card_dec["cross_reference"]["definition_sha256"] == sources.text_sha256(target_def)

    # At build time, apply_decision accepts the matching target, rejects an unbound decision, and rejects a changed target.
    base_rec = copy.deepcopy(next(r for r in _committed_records() if r["publication"]["status"] == "ready"))
    base_rec["card_id"] = "wc_000000000010"
    base_rec["headword"] = "кафе"
    base_rec["grammar"]["pos"] = "noun"
    base_rec["identity"]["vesum_entry_ids"] = [200]
    base_rec["senses"] = [{"sense_id": "s1", "number": 1, "definition": ref_def}]

    rec_ok = copy.deepcopy(base_rec)
    build.resolve_cross_references(rec_ok, readers)
    out_ok = decisions.apply_decision(rec_ok, card_dec, readers, {"кафе"})
    assert out_ok["sense_approved"] is True

    # Missing cross_reference in decision -> waiting (`decision_cross_reference_unbound`).
    rec_unbound = copy.deepcopy(base_rec)
    build.resolve_cross_references(rec_unbound, readers)
    dec_no_ref = {k: v for k, v in card_dec.items() if k != "cross_reference"}
    out_unbound = decisions.apply_decision(rec_unbound, dec_no_ref, readers, {"кафе"})
    assert out_unbound["sense_approved"] is False
    assert out_unbound["reasons"] == ["decision_cross_reference_unbound"]

    # Changed target article -> waiting (`decision_cross_reference_changed`).
    changed_readers = _FakeReaders(
        passages={},
        forms_by_entry={},
        dict_articles={
            "кав'ярня": [_sum20_article(20, "КАВ'ЯРНЯ", "КАВ'Я́РНЯ, і, ж. 1. Інше тлумачення кав'ярні.")],
        },
    )
    rec_changed = copy.deepcopy(base_rec)
    build.resolve_cross_references(rec_changed, changed_readers)
    out_changed = decisions.apply_decision(rec_changed, card_dec, changed_readers, {"кафе"})
    assert out_changed["sense_approved"] is False
    assert out_changed["reasons"] == ["decision_cross_reference_changed"]


def test_f4_reason_text_maps_every_emitted_admit_and_decision_code_to_ukrainian() -> None:
    """Defect class (F4): unmapped example/decision/compiler reason codes leak as raw English IDs
    outside the closed Перевірка block."""
    admit_codes = (
        "admission_passage_changed",
        "admission_passage_missing",
        "admission_passage_table_unsupported",
        "admission_review_missing",
        "admission_review_not_independent",
        "admission_review_rejected",
        "admission_review_reopened",
        "admission_sense_missing",
        "admission_text_not_verbatim",
        "dictionary_anonymous_source",
        "dictionary_archaic_or_dialect",
        "dictionary_author_missing",
        "dictionary_excluded_marker",
        "dictionary_russian_or_soviet_author",
        "dictionary_russian_translation",
        "dictionary_verse_line_break",
        "example_in_excluded_scope:error_correction",
        "example_outside_corpus",
        "literature_example_requires_readable_first",
        "pupil_prompt",
        "sentence_fragment",
        "sentence_incomplete",
        "sentence_mixed_or_gapped",
        "sentence_not_a1_readable",
        "sentence_not_standard_ukrainian",
        "sentence_too_long",
        "sentence_too_short",
        "sentence_unknown_vesum_word",
        "sentence_without_lexeme_form",
    )
    decision_and_build_codes = (
        "decision_cross_reference_changed",
        "decision_cross_reference_unbound",
        "decision_definition_digest_mismatch",
        "decision_duplicate_card",
        "decision_entry_mismatch",
        "decision_example_digest_mismatch",
        "decision_passage_changed",
        "decision_passage_malformed",
        "decision_passage_missing",
        "decision_review_not_independent",
        "decision_sense_missing",
        "example_admission_failed",
        "example_card_not_ready",
        "example_unavailable",
        "held:aspect_pair_unreviewed",
        "held:redirect_chain",
        "held:redirect_dictionary_entry_missing",
        "held:redirect_dictionary_homonym_unbound",
        "held:redirect_dictionary_partition_unresolved",
        "held:redirect_dictionary_pos_mismatch",
        "sense_not_chosen",
        "sense_reference_missing",
        "refusal:synthetic_refusal",
        "error:RuntimeError:boom",
    )
    all_codes = [
        *(c if c.startswith("example_") else f"example_{c}" for c in admit_codes),
        *decision_and_build_codes,
    ]
    for code in all_codes:
        text = preview.reason_text(code)
        assert text != code, f"Code fell through unmapped: {code}"
        assert code.split(":")[0] not in text, f"Raw code leaked: {code} -> {text}"
        assert any("а" <= ch.lower() <= "я" or ch.lower() in "іїєґ" for ch in text), (code, text)

    # Even an unknown future code falls back to plain Ukrainian, never the raw English code.
    unknown_text = preview.reason_text("brand_new_unmapped_reason")
    assert unknown_text != "brand_new_unmapped_reason"
    assert "brand_new" not in unknown_text

    # Unmapped cell reasons also fall back to Ukrainian in render_cell.
    cell_html = preview.render_cell(
        {"form_state": "unresolved:future_cell_reason", "obligation": "required", "forms": []}
    )
    assert "future_cell_reason" not in cell_html
    assert "потребує перевірки" in cell_html


def test_f6_build_isolates_post_compile_cross_ref_and_decision_exceptions(tmp_path: Path) -> None:
    """Defect class (F6): an unexpected exception in entry_forms, resolve_cross_references, or
    apply_decision after compile stops the entire build instead of isolating that word."""
    committed = [r for r in _committed_records() if r["publication"]["status"] == "ready"]
    rec_boom = copy.deepcopy(committed[0])
    rec_ok = copy.deepcopy(committed[1])

    words_path = tmp_path / "words.json"
    words_path.write_text(
        json.dumps(
            {
                "schema": "a1-v9-words.v1",
                "rows": [
                    {
                        "card_id": rec_boom["card_id"],
                        "word": rec_boom["headword"],
                        "pos": rec_boom["grammar"]["pos"],
                        "entry": rec_boom["identity"]["vesum_entry_ids"][0],
                        "kind": "word",
                        "lesson": 1,
                        "word_id": rec_boom["word_id"],
                        "reason": None,
                    },
                    {
                        "card_id": rec_ok["card_id"],
                        "word": rec_ok["headword"],
                        "pos": rec_ok["grammar"]["pos"],
                        "entry": rec_ok["identity"]["vesum_entry_ids"][0],
                        "kind": "word",
                        "lesson": 1,
                        "word_id": rec_ok["word_id"],
                        "reason": None,
                    },
                ],
            },
            ensure_ascii=False,
        )
    )

    class _ExplodingPostCompileReaders(_FakeReaders):
        def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if entry_id == rec_boom["identity"]["vesum_entry_ids"][0]:
                raise RuntimeError("post_compile_boom")
            return []

    records_by_id = {rec_boom["card_id"]: rec_boom, rec_ok["card_id"]: rec_ok}

    def fake_compile(selection: dict[str, Any], *_args: Any) -> dict[str, Any]:
        return copy.deepcopy(records_by_id[selection["card_id"]])

    out_dir = tmp_path / "out"
    summary = build.build_course(
        tmp_path,
        _ExplodingPostCompileReaders({}, {}),
        out_dir,
        words_path=words_path,
        decisions_dir=tmp_path / "no_decisions",
        compile_fn=fake_compile,
    )
    assert summary["total"] == 2
    assert summary["compiled"] == 1
    assert summary["waiting"] == 2
    waiting_out = {
        row["card_id"]: row
        for row in (json.loads(line) for line in (out_dir / "waiting.jsonl").read_text().split("\n") if line)
    }
    assert waiting_out[rec_boom["card_id"]]["status"] == "error"
    assert waiting_out[rec_boom["card_id"]]["reasons"] == ["error:RuntimeError:post_compile_boom"]
    assert rec_ok["card_id"] in waiting_out


def test_examples_admit_f1_ignores_declared_family_and_refuses_unknown_contributor() -> None:
    """Defect class (F1 in examples.admit): declared contributor family bypasses same-family refusal
    for gemini-4-hydrogen-medium or allows an unknown contributor model."""
    chunk = "Ранок.\n\nМама готує сніданок.\n"
    sent = "Мама готує сніданок."
    start = chunk.index(sent)
    sense = {"sense_id": "s1", "definition": "Жінка стосовно її дітей."}
    passage = {
        "table": "textbooks",
        "id": 10,
        "chunk_id": "tb_10",
        "source_file": "1-klas-test",
        "chunk_sha256": sources.text_sha256(chunk),
        "span": [start, start + len(sent)],
    }

    class _MinReaders:
        def __init__(self) -> None:
            self.sources = self

        def execute(self, sql: str, params: tuple[Any, ...]) -> Any:
            class _C:
                def fetchone(self_inner) -> tuple[Any, ...]:
                    return (10, "tb_10", "1-klas-test", "1", "Буквар", "", "Автор", chunk)

            return _C()

        def analyses(self, word: str) -> list[dict[str, str]]:
            return [{"lemma": word, "tags": "noun:inanim:m:v_naz"}]

        def puls_level(self, lemma: str) -> str:
            return "A1"

    link = "1" * 64
    val_sha = examples.review_value("wc_000000000001", sent, passage, sense, link)
    for bad_contrib, rev_model in (
        ({"model": "gemini-4-hydrogen-medium", "family": "gemini"}, "gemini-4-neon-high"),
        ({"model": "unknown-model", "family": "other"}, "gpt-6.2-sol"),
    ):
        res = examples.admit(
            _MinReaders(),
            {
                "text": sent,
                "passage": passage,
                "sense_id": "s1",
                "contributor": bad_contrib,
                "review": {
                    "id": "rev-1",
                    "reviewer_model": rev_model,
                    "verdict": "APPROVE",
                    "value_sha256": val_sha,
                    "pinned_head": "a" * 40,
                    "recorded_at": "",
                },
            },
            "wc_000000000001",
            [sense],
            {"мама"},
            link,
        )
        assert res["state"] == "pending_admission"
        assert res["reason"] == "admission_review_not_independent"


def test_build_bindings_sets_entry_ulif_partition_checks_two_families_and_ignores_stale_store(tmp_path: Path) -> None:
    """Defect class: `bindings` in decisions/*.json fails to bind `several_dictionary_entries` words,
    accepts same-family or spoofed-family `decided_by`, omits `homonym_key`, or applies a binding whose
    store entry or digest no longer matches instead of ignoring it with a waiting reason."""
    committed = _committed_records()
    sample = copy.deepcopy(next(r for r in committed if r["publication"]["status"] == "ready"))

    words_path = tmp_path / "words.json"
    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": "wc_bindgood0001",
                "word": "хочеш",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 26,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
            {
                "card_id": "wc_bindpart0002",
                "word": "замок",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 3,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
            {
                "card_id": "wc_bindsame0003",
                "word": "кіно",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 36,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
            {
                "card_id": "wc_bindbadp0004",
                "word": "коса",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 4,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
            {
                "card_id": "wc_bindnove0005",
                "word": "лис",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 5,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
            {
                "card_id": "wc_bindstul0006",
                "word": "тінь",
                "pos": "noun",
                "entry": 555001,
                "kind": "word",
                "lesson": 6,
                "word_id": None,
                "reason": None,
            },
            {
                "card_id": "wc_bindstdi0007",
                "word": "стіл",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 7,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
        ],
    }
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))

    zamok_article = "ЗА́МОК¹, мку, ч. 1. Укріплена будівля. ЗАМО́К², мка́, ч. 1. Пристрій для замикання."
    zamok_sha = sources.text_sha256(zamok_article)
    stil_article = "СТІЛ¹, стола́, ч. 1. Меблі. СТІЛ², сто́лу, ч. 1. Престол."

    decisions_dir = tmp_path / "decisions"
    decisions_dir.mkdir()
    (decisions_dir / "bindings.json").write_text(
        json.dumps(
            {
                "schema": "a1-v9-decisions.v1",
                "bindings": {
                    "wc_bindgood0001": {
                        "entry": 414329,
                        "ulif": [{"ulif_entry_id": 244000, "sense_gloss": "", "headword": "хоті́ти"}],
                        "partition": None,
                        "decided_by": ["gemini-4-neon-high task-1", "gpt-6.2-sol task-2"],
                    },
                    "wc_bindpart0002": {
                        "entry": 128972,
                        "ulif": [{"ulif_entry_id": 76792, "sense_gloss": "", "headword": "за́мок", "sha256": "u" * 64}],
                        "partition": "ЗА́МОК¹",
                        "dictionary_sha256": zamok_sha,
                        "decided_by": ["claude-opus-5-5 task-1", "gpt-6.2-sol task-2"],
                    },
                    "wc_bindsame0003": {
                        "entry": 165000,
                        "ulif": [],
                        "partition": None,
                        "decided_by": [
                            {"model": "gpt-6.2-sol", "family": "google", "task": "spoof-1"},
                            {"model": "gpt-6.3-astra", "family": "openai", "task": "task-2"},
                        ],
                    },
                    "wc_bindbadp0004": {
                        "entry": 176043,
                        "ulif": [],
                        "partition": "IX",
                        "decided_by": ["claude-opus-5-5 task-1", "gpt-6.2-sol task-2"],
                    },
                    "wc_bindnove0005": {
                        "entry": 999999,
                        "ulif": [],
                        "partition": None,
                        "decided_by": ["claude-opus-5-5 task-1", "gpt-6.2-sol task-2"],
                    },
                    "wc_bindstul0006": {
                        "entry": 555001,
                        "ulif": [{"ulif_entry_id": 88801, "sense_gloss": "", "headword": "тінь", "sha256": "0" * 64}],
                        "partition": None,
                        "decided_by": ["claude-opus-5-5 task-1", "gpt-6.2-sol task-2"],
                    },
                    "wc_bindstdi0007": {
                        "entry": 179748,
                        "ulif": [],
                        "partition": "СТІЛ¹",
                        "dictionary_sha256": "f" * 64,
                        "decided_by": ["claude-opus-5-5 task-1", "gpt-6.2-sol task-2"],
                    },
                },
            },
            ensure_ascii=False,
        )
    )

    seen_calls: dict[str, tuple[dict[str, Any], Any, Any]] = {}

    def fake_compile(
        selection: dict[str, Any], _r: Any, _a: Any, _ids: Any, h_dec: Any, hom: Any, _adm: Any
    ) -> dict[str, Any]:
        seen_calls[selection["card_id"]] = (selection, h_dec, hom)
        rec = copy.deepcopy(sample)
        rec["card_id"] = selection["card_id"]
        rec["headword"] = selection["text"]
        rec["identity"]["vesum_entry_ids"] = [selection["entry"]["entry_id"]]
        return rec

    readers = _FakeReaders(
        passages={},
        forms_by_entry={
            414329: [
                {"form": "хотіти", "lemma": "хотіти", "tags": "verb:imperf:inf"},
                {"form": "хочеш", "lemma": "хотіти", "tags": "verb:imperf:pres:s:2"},
            ],
            128972: [{"form": "замок", "lemma": "замок", "tags": "noun:inanim:m:v_naz"}],
            176043: [{"form": "коса", "lemma": "коса", "tags": "noun:inanim:f:v_naz"}],
            555001: [{"form": "тінь", "lemma": "тінь", "tags": "noun:inanim:f:v_naz"}],
            179748: [{"form": "стіл", "lemma": "стіл", "tags": "noun:inanim:m:v_naz"}],
        },
        ulif_by_lemma={
            "хотіти": [
                {
                    "id": 244000,
                    "headword": "хоті́ти",
                    "label": "дієслово недоконаного виду",
                    "status": "ok",
                    "sha256": "x" * 64,
                    "gloss": "",
                }
            ],
            "замок": [
                {
                    "id": 76792,
                    "headword": "за́мок",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "u" * 64,
                    "gloss": "",
                }
            ],
            "тінь": [
                {
                    "id": 88801,
                    "headword": "тінь",
                    "label": "іменник жіночого роду",
                    "status": "ok",
                    "sha256": "1" * 64,
                    "gloss": "",
                }
            ],
        },
        sum20_mirror_by_lemma={
            "замок": [
                {
                    "table": "sum20_mirror_articles",
                    "id": 10,
                    "headword": "ЗАМОК",
                    "article_text": zamok_article,
                    "sha256": zamok_sha,
                }
            ],
            "стіл": [
                {
                    "table": "sum20_mirror_articles",
                    "id": 11,
                    "headword": "СТІЛ",
                    "article_text": stil_article,
                    "sha256": sources.text_sha256(stil_article),
                }
            ],
        },
    )
    out_dir = tmp_path / "out_bindings"
    summary = build.build_course(
        tmp_path,
        readers,
        out_dir,
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
    )
    assert summary["decisions"]["bindings"] == 7
    assert set(seen_calls) == {"wc_bindgood0001", "wc_bindpart0002", "wc_bindstul0006"}

    sel1, h_dec1, hom1 = seen_calls["wc_bindgood0001"]
    assert sel1["text"] == "хотіти"
    assert sel1["entry"]["entry_id"] == 414329
    assert isinstance(sel1["entry"]["decided_by"], list)
    assert h_dec1["wc_bindgood0001"]["ulif_entry_id"] == 244000
    assert hom1 is None

    sel2, h_dec2, hom2 = seen_calls["wc_bindpart0002"]
    assert sel2["entry"]["entry_id"] == 128972
    assert h_dec2 is None
    assert hom2 is not None
    assert hom2["homonym_key"] == "1"
    assert hom2["dictionary"]["partition"] == "ЗА́МОК¹"

    # Stale ULIF digest on a row that already had a VESUM entry: binding ignored, card waits with reason.
    sel6, h_dec6, hom6 = seen_calls["wc_bindstul0006"]
    assert "decided_by" not in sel6["entry"]
    assert h_dec6 is None and hom6 is None

    waiting_out = {
        row["card_id"]: row
        for row in (json.loads(line) for line in (out_dir / "waiting.jsonl").read_text().split("\n") if line)
    }
    assert "binding_review_not_independent" in waiting_out["wc_bindsame0003"]["reasons"]
    assert any("binding_partition_missing:IX" in r for r in waiting_out["wc_bindbadp0004"]["reasons"])
    assert "binding_vesum_entry_missing" in waiting_out["wc_bindnove0005"]["reasons"]
    assert "binding_ulif_digest_mismatch" in waiting_out["wc_bindstul0006"]["reasons"]
    assert "binding_dictionary_digest_mismatch" in waiting_out["wc_bindstdi0007"]["reasons"]


def test_word_list_links_inflected_forms_adds_missing_headwords_and_resolves_vesum_entries(tmp_path: Path) -> None:
    """Defect class: inflected forms stay separate cards instead of `form_of`, missing headwords are not
    added with the earliest form's lesson, multi-headword forms or own-entry words are wrongly linked,
    or entryless words with one clean VESUM entry (with or without POS correction) stay unresolved."""
    (tmp_path / "registry/atlas/a1").mkdir(parents=True)
    (tmp_path / "registry/atlas/a1-v9").mkdir(parents=True)
    (tmp_path / "registry/atlas/identity").mkdir(parents=True)
    (tmp_path / "curriculum/l2-uk-en/evidence/a1").mkdir(parents=True)
    (tmp_path / "plans").mkdir(parents=True)

    curriculum = {"levels": {"a1-v1": {"modules": [f"mod-{i}" for i in range(1, 56)]}}}
    (tmp_path / "curriculum/l2-uk-en/curriculum.yaml").write_text(yaml.safe_dump(curriculum))
    plan = (
        "## Sections and lessons\n"
        "| # | Lesson | Goal | Exchange | old | OHO |\n"
        "|---|---|---|---|---|---|\n"
        "| 1 | L1 | g | e | 1 | 01 |\n"
        "| 4 | L4 | g | e | 4 | 04 |\n"
        "| 7 | L7 | g | e | 7 | 07 |\n"
        "| 9 | L9 | g | e | 9 | 09 |\n"
        "## Open items\n"
    )
    (tmp_path / "plans/a1-plan-v4.md").write_text(plan)
    (tmp_path / "curriculum/l2-uk-en/evidence/a1/_words.yaml").write_text(yaml.safe_dump({"level": "a1", "words": []}))
    (tmp_path / "registry/atlas/a1/selection.json").write_text(json.dumps({"records": []}))

    inventory = {
        "normalization": {"context_pos": {"noun": "noun", "adj": "adj", "numr": "numr", "verb": "verb"}},
        "rows": [
            # Existing headword `мій` + inflected form `моя`
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-1/vocabulary.yaml#/0",
                "key": "мій",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 202885,
                    "pos": "adj",
                    "lemma": "мій",
                    "candidates": [202885],
                },
                "source": {"word": "мій", "pos": "adj"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-4/vocabulary.yaml#/0",
                "key": "моя",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 202885,
                    "pos": "adj",
                    "lemma": "мій",
                    "candidates": [202885],
                },
                "source": {"word": "моя", "pos": "adj"},
            },
            # Inflected forms `пальці` (lesson 4) and `пальця` (lesson 7) whose headword `палець` is NOT in inventory -> must add `палець` at lesson 4!
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-4/vocabulary.yaml#/1",
                "key": "пальці",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 260373,
                    "pos": "noun",
                    "lemma": "палець",
                    "candidates": [260373],
                },
                "source": {"word": "пальці", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-7/vocabulary.yaml#/1",
                "key": "пальця",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 260373,
                    "pos": "noun",
                    "lemma": "палець",
                    "candidates": [260373],
                },
                "source": {"word": "пальця", "pos": "noun"},
            },
            # Plural treated as own headword in VESUM (`батьки` own entry 18171 + `батько` 18184) -> must NOT link to `батько`
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-4/vocabulary.yaml#/2",
                "key": "батьки",
                "mapping": {
                    "kind": "ambiguous",
                    "resolution": "ambiguous",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [18171, 18184],
                },
                "source": {"word": "батьки", "pos": "noun"},
            },
            # Form with several headwords in VESUM (`друзі`: `друг` vs `друза`) -> stays unlinked with `form_several_headwords`
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-7/vocabulary.yaml#/2",
                "key": "друзі",
                "mapping": {
                    "kind": "ambiguous",
                    "resolution": "ambiguous",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [105869, 105967],
                },
                "source": {"word": "друзі", "pos": "noun"},
            },
            # Item 3 cases: `наголос` (1 clean noun + 1 arch adv), `нуль` (wrong pos numr -> noun), `канадієць` (:alt only), `омонім` (2 clean own entries)
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-1/vocabulary.yaml#/3",
                "key": "наголос",
                "mapping": {
                    "kind": "unresolved",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [211829],
                },
                "source": {"word": "наголос", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-7/vocabulary.yaml#/3",
                "key": "нуль",
                "mapping": {
                    "kind": "unresolved",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"word": "нуль", "pos": "numr"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-9/vocabulary.yaml#/3",
                "key": "канадієць",
                "mapping": {
                    "kind": "unresolved",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [159692],
                },
                "source": {"word": "канадієць", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-9/vocabulary.yaml#/4",
                "key": "омонім",
                "mapping": {
                    "kind": "unresolved",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"word": "омонім", "pos": "noun"},
            },
        ],
    }
    (tmp_path / "registry/atlas/a1-v1-inventory.json").write_text(json.dumps(inventory, ensure_ascii=False))

    readers = _FakeReaders(
        passages={},
        forms_by_entry={
            202885: [{"form": "мій", "lemma": "мій", "pos": "adj", "tags": "adj:m:v_naz:pron:pos"}],
            260373: [{"form": "палець", "lemma": "палець", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
            211829: [{"form": "наголос", "lemma": "наголос", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
            241640: [{"form": "нуль", "lemma": "нуль", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
        },
        analyses_by_form={
            "моя": [{"entry_id": 202885, "form": "моя", "lemma": "мій", "pos": "adj", "tags": "adj:f:v_naz:pron:pos"}],
            "пальці": [
                {"entry_id": 260373, "form": "пальці", "lemma": "палець", "pos": "noun", "tags": "noun:inanim:p:v_naz"}
            ],
            "пальця": [
                {"entry_id": 260373, "form": "пальця", "lemma": "палець", "pos": "noun", "tags": "noun:inanim:m:v_rod"}
            ],
            "батьки": [
                {"entry_id": 18171, "form": "батьки", "lemma": "батьки", "pos": "noun", "tags": "noun:anim:p:v_naz:ns"},
                {"entry_id": 18184, "form": "батьки", "lemma": "батько", "pos": "noun", "tags": "noun:anim:p:v_naz"},
            ],
            "друзі": [
                {"entry_id": 105869, "form": "друзі", "lemma": "друг", "pos": "noun", "tags": "noun:anim:p:v_naz"},
                {"entry_id": 105967, "form": "друзі", "lemma": "друза", "pos": "noun", "tags": "noun:inanim:f:v_dav"},
            ],
            "наголос": [
                {"entry_id": 211828, "form": "наголос", "lemma": "наголос", "pos": "adv", "tags": "adv:arch"},
                {
                    "entry_id": 211829,
                    "form": "наголос",
                    "lemma": "наголос",
                    "pos": "noun",
                    "tags": "noun:inanim:m:v_naz",
                },
            ],
            "нуль": [
                {"entry_id": 241640, "form": "нуль", "lemma": "нуль", "pos": "noun", "tags": "noun:inanim:m:v_naz"}
            ],
            "канадієць": [
                {
                    "entry_id": 159692,
                    "form": "канадієць",
                    "lemma": "канадієць",
                    "pos": "noun",
                    "tags": "noun:anim:m:v_naz:alt",
                }
            ],
            "омонім": [
                {
                    "entry_id": 700001,
                    "form": "омонім",
                    "lemma": "омонім",
                    "pos": "noun",
                    "tags": "noun:inanim:m:v_naz:xp1",
                },
                {
                    "entry_id": 700002,
                    "form": "омонім",
                    "lemma": "омонім",
                    "pos": "noun",
                    "tags": "noun:inanim:m:v_naz:xp2",
                },
            ],
        },
    )

    doc = words.write_word_list(tmp_path, readers=readers)
    by_word = {row["word"]: row for row in doc["rows"]}

    assert by_word["моя"]["form_of"] == by_word["мій"]["card_id"]
    assert "палець" in by_word
    assert by_word["палець"]["lesson"] == 4
    assert by_word["палець"]["entry"] == 260373
    assert "form_of" not in by_word["палець"]
    assert by_word["пальці"]["form_of"] == by_word["палець"]["card_id"]
    assert by_word["пальця"]["form_of"] == by_word["палець"]["card_id"]

    assert "form_of" not in by_word["батьки"]
    assert by_word["батьки"]["reason"] == "several_dictionary_entries"
    assert "form_of" not in by_word["друзі"]
    assert by_word["друзі"]["reason"] == "form_several_headwords"

    assert by_word["наголос"]["entry"] == 211829 and by_word["наголос"]["pos"] == "noun"
    assert by_word["нуль"]["entry"] == 241640 and by_word["нуль"]["pos"] == "noun"
    assert by_word["канадієць"]["entry"] is None and by_word["канадієць"]["reason"] == "vesum_nonstandard_only"
    assert by_word["омонім"]["entry"] is None and by_word["омонім"]["reason"] == "several_dictionary_entries"
    assert doc["counts"]["linked_forms"] == 3
    assert doc["counts"]["headwords"] == doc["counts"]["total"] - 3

    # Offline check without readers stays byte-identical.
    doc_check = words.write_word_list(tmp_path, check=True)
    assert doc_check == doc


def test_build_and_page_route_linked_forms_to_headword_and_count_them_separately(tmp_path: Path) -> None:
    """Defect class: `build_course` compiles `form_of` rows as separate cards, top summary mixes linked
    forms into headword counts, or searching/linking a form (`моя`) fails to land on its headword (`мій`)."""
    committed = _committed_records()
    sample = copy.deepcopy(next(r for r in committed if r["publication"]["status"] == "ready"))

    words_path = tmp_path / "words.json"
    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": "wc_c2wqq0y4tdf3",
                "word": "мій",
                "pos": "adj",
                "entry": 202885,
                "kind": "word",
                "lesson": 2,
                "word_id": "W-001",
                "reason": None,
            },
            {
                "card_id": "wc_formmoya0001",
                "word": "моя",
                "pos": "adj",
                "entry": 202885,
                "kind": "word",
                "lesson": 3,
                "word_id": None,
                "reason": None,
                "form_of": "wc_c2wqq0y4tdf3",
            },
            {
                "card_id": "wc_formmoye0002",
                "word": "моє",
                "pos": "adj",
                "entry": 202885,
                "kind": "word",
                "lesson": 3,
                "word_id": None,
                "reason": None,
                "form_of": "wc_c2wqq0y4tdf3",
            },
        ],
    }
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))

    compiled_ids: list[str] = []

    def fake_compile(selection: dict[str, Any], *_args: Any) -> dict[str, Any]:
        compiled_ids.append(selection["card_id"])
        rec = copy.deepcopy(sample)
        rec["card_id"] = selection["card_id"]
        rec["headword"] = selection["text"]
        rec["identity"]["vesum_entry_ids"] = [selection["entry"]["entry_id"]]
        return rec

    readers = _FakeReaders(
        passages={},
        forms_by_entry={202885: [{"form": "мій", "lemma": "мій", "tags": "adj:m:v_naz:pron:pos"}]},
    )
    out_dir = tmp_path / "out_forms"
    summary = build.build_course(
        tmp_path,
        readers,
        out_dir,
        words_path=words_path,
        compile_fn=fake_compile,
    )
    assert compiled_ids == ["wc_c2wqq0y4tdf3"]
    assert summary["total"] == 1
    assert summary["compiled"] == 1
    assert summary["linked_forms"] == 2

    from html.parser import HTMLParser

    class _BrowseParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.articles: list[dict[str, str]] = []
            self.anchor_ids: set[str] = set()
            self.meta_text = ""
            self._in_meta = False
            self._in_article = False

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr_map = {k: (v or "") for k, v in attrs}
            if tag == "article" and "wc-entry" in attr_map.get("class", "").split():
                self.articles.append(attr_map)
                self._in_article = True
            elif tag == "span" and self._in_article and attr_map.get("id"):
                self.anchor_ids.add(attr_map["id"])
            elif tag == "p" and "wc-page-meta" in attr_map.get("class", "").split():
                self._in_meta = True

        def handle_endtag(self, tag: str) -> None:
            if tag == "p":
                self._in_meta = False
            elif tag == "article":
                self._in_article = False

        def handle_data(self, data: str) -> None:
            if self._in_meta:
                self.meta_text += data

    html = (out_dir / "index.html").read_text()
    parsed = _BrowseParser()
    parsed.feed(html)
    assert len(parsed.articles) == 1
    art = parsed.articles[0]
    assert art["id"] == "wc_c2wqq0y4tdf3"
    assert {"мій", "моя", "моє"} <= set(art["data-forms"].split("|"))
    assert "моя" in art["data-search"] and "моє" in art["data-search"]
    assert {"wc_formmoya0001", "wc_formmoye0002"} <= parsed.anchor_ids
    assert "0 із 1" in parsed.meta_text
    assert "пов'язаних форм: 2" in parsed.meta_text
    assert "моя, моє" in html
    assert "followHash" in html

    # Filtering by `--word моя` pulls in headword `мій` and keeps the linked forms attached.
    out_by_form = tmp_path / "out_by_form"
    sub = build.build_course(
        tmp_path,
        readers,
        out_by_form,
        words=["моя"],
        words_path=words_path,
        compile_fn=fake_compile,
    )
    assert sub["total"] == 1
    assert sub["linked_forms"] == 2


def test_sources_entry_forms_index_range_matches_plain_query_with_interleaved_ids() -> None:
    """Defect class: `SourceReaders.entry_forms` range-bounded query drops interleaved rows, leaks rows
    from another `entry_id`, loses `ORDER BY id`, or scans all rows instead of searching the primary key."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE forms_all (id INTEGER PRIMARY KEY, entry_id INTEGER, word_form TEXT, lemma TEXT, pos TEXT, tags TEXT)"
    )
    # Interleave row ids across three entries so each entry's [min(id), max(id)] spans other entries' rows.
    seed = [
        (1, 10, "кіт", "кіт", "noun", "noun:anim:m:v_naz"),
        (2, 20, "стіл", "стіл", "noun", "noun:inanim:m:v_naz"),
        (3, 30, "дім", "дім", "noun", "noun:inanim:m:v_naz"),
        (4, 20, "стола", "стіл", "noun", "noun:inanim:m:v_rod"),
        (5, 10, "кота", "кіт", "noun", "noun:anim:m:v_rod"),
        (6, 30, "дому", "дім", "noun", "noun:inanim:m:v_rod"),
        (7, 30, "домом", "дім", "noun", "noun:inanim:m:v_oru"),
        (8, 20, "столи", "стіл", "noun", "noun:inanim:p:v_naz"),
        (9, 10, "коти", "кіт", "noun", "noun:anim:p:v_naz"),
    ]
    conn.executemany("INSERT INTO forms_all VALUES (?, ?, ?, ?, ?, ?)", seed)

    plan = " ".join(
        str(r)
        for r in conn.execute(
            "EXPLAIN QUERY PLAN SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all "
            "WHERE id BETWEEN ? AND ? AND +entry_id=? ORDER BY id",
            (1, 9, 10),
        )
    )
    assert "USING INTEGER PRIMARY KEY" in plan

    reader = sources.SourceReaders.__new__(sources.SourceReaders)
    reader.vesum = conn

    for eid in (10, 20, 30, 999):
        plain = [
            sources.SourceReaders._form(row)
            for row in conn.execute(
                "SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all WHERE entry_id=? ORDER BY id",
                (eid,),
            )
        ]
        assert reader.entry_forms(eid) == plain


def test_preview_opens_on_finished_view_and_omits_homonym_number_from_heading() -> None:
    """Defect class: browse page opens on `Усі` instead of `Готові`, or prints the homonym number as
    part of the card `<h2>` heading for `стіл` (`wc_veegp1dr41hd`, `СТІЛ¹`)."""
    from html.parser import HTMLParser

    committed = _committed_records()
    stil = copy.deepcopy(next(r for r in committed if r["card_id"] == "wc_veegp1dr41hd"))
    assert stil["homonym"] is not None and stil["homonym"]["label"] == "СТІЛ¹"

    html = preview.render_browse_page(
        [stil],
        [],
        {"pins": {"sources_generation": "test-gen"}},
        lessons={stil["card_id"]: 15},
        finished_ids={stil["card_id"]},
    )

    class _HeadAndFilterParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.buttons: dict[str, str] = {}
            self.h2_text = ""
            self.h2_has_sup = False
            self._in_h2 = False

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr_map = {k: (v or "") for k, v in attrs}
            if tag == "button" and attr_map.get("data-filter"):
                self.buttons[attr_map["data-filter"]] = attr_map.get("aria-pressed", "")
            elif tag == "h2":
                self._in_h2 = True
            elif tag == "sup" and self._in_h2:
                self.h2_has_sup = True

        def handle_endtag(self, tag: str) -> None:
            if tag == "h2":
                self._in_h2 = False

        def handle_data(self, data: str) -> None:
            if self._in_h2:
                self.h2_text += data

    parsed = _HeadAndFilterParser()
    parsed.feed(html)
    assert parsed.buttons.get("finished") == "true"
    assert parsed.buttons.get("all") == "false"
    assert parsed.buttons.get("waiting") == "false"
    assert "var activeFilter = 'finished';" in html
    assert parsed.h2_text == "стіл"
    assert not parsed.h2_has_sup


def test_words_single_word_phrase_rows_promote_or_link_and_keep_slash_pairs() -> None:
    """Defect class: single-word rows marked `phrase` in `words.json` stay uncompiled phrases instead of
    becoming ordinary word rows (when VESUM has an own entry) or `form_of` links (when they are inflected
    forms, including formula rows like `вибачте` / `Бувай!`), or slash pairs (`в/у`) get corrupted."""
    draft_rows: list[dict[str, Any]] = [
        {"word": "мама", "pos": "noun", "entry": 195009, "kind": "word", "lesson": 3, "word_id": None, "reason": None},
        {"word": "мамо", "pos": None, "entry": None, "kind": "phrase", "lesson": 52, "word_id": None, "reason": None},
        {
            "word": "вибачте",
            "pos": "intj",
            "entry": None,
            "kind": "phrase",
            "lesson": 2,
            "word_id": "W-293",
            "reason": None,
        },
        {
            "word": "Бувай!",
            "pos": None,
            "entry": None,
            "kind": "phrase",
            "lesson": None,
            "word_id": "W-294",
            "reason": None,
        },
        {
            "word": "нормально",
            "pos": None,
            "entry": None,
            "kind": "phrase",
            "lesson": 1,
            "word_id": None,
            "reason": None,
        },
        {"word": "шкода", "pos": None, "entry": None, "kind": "phrase", "lesson": 26, "word_id": None, "reason": None},
        {"word": "сьома", "pos": None, "entry": None, "kind": "phrase", "lesson": 31, "word_id": None, "reason": None},
        {"word": "в/у", "pos": "prep", "entry": None, "kind": "phrase", "lesson": 38, "word_id": None, "reason": None},
    ]

    class _PhraseReaders:
        def __init__(self) -> None:
            self._analyses: dict[str, list[dict[str, Any]]] = {
                "мамо": [{"entry_id": 195009, "lemma": "мама", "pos": "noun", "tags": "noun:anim:f:v_kly"}],
                "вибачте": [{"entry_id": 40876, "lemma": "вибачити", "pos": "verb", "tags": "verb:perf:impr:p:2"}],
                "бувай": [{"entry_id": 31043, "lemma": "бувати", "pos": "verb", "tags": "verb:imperf:impr:s:2"}],
                "нормально": [{"entry_id": 241137, "lemma": "нормально", "pos": "adv", "tags": "adv"}],
                "шкода": [
                    {"entry_id": 425788, "lemma": "шкода", "pos": "noninfl", "tags": "noninfl:predic"},
                    {"entry_id": 425789, "lemma": "шкода", "pos": "noun", "tags": "noun:inanim:f:v_naz"},
                ],
                "сьома": [
                    {"entry_id": 359158, "lemma": "сім", "pos": "numr", "tags": "numr:p:v_oru"},
                    {"entry_id": 380434, "lemma": "сьомий", "pos": "adj", "tags": "adj:f:v_naz:numr"},
                ],
            }
            self._forms: dict[int, list[dict[str, Any]]] = {
                195009: [{"lemma": "мама", "form": "мамо", "tags": "noun:anim:f:v_kly"}],
                40876: [{"lemma": "вибачити", "form": "вибачте", "tags": "verb:perf:impr:p:2"}],
                31043: [{"lemma": "бувати", "form": "бувай", "tags": "verb:imperf:impr:s:2"}],
                241137: [{"lemma": "нормально", "form": "нормально", "tags": "adv"}],
            }

        def analyses(self, key: str) -> list[dict[str, Any]]:
            return list(self._analyses.get(key, []))

        def entry_forms(self, eid: int) -> list[dict[str, Any]]:
            return list(self._forms.get(eid, []))

    targets = words._apply_form_and_vesum_rules(draft_rows, readers=_PhraseReaders())
    by_word = {r["word"]: (i, r) for i, r in enumerate(draft_rows)}

    # Own VESUM entries become ordinary word rows
    assert by_word["нормально"][1]["kind"] == "word"
    assert by_word["нормально"][1]["entry"] == 241137
    assert by_word["нормально"][1]["pos"] == "adv"
    assert by_word["нормально"][0] not in targets

    assert by_word["шкода"][1]["kind"] == "word"
    assert by_word["шкода"][1]["entry"] is None
    assert by_word["шкода"][1]["reason"] == "several_dictionary_entries"

    # Single-headword forms link to their headword (including formula rows with word_id / trailing '!')
    for form, expected_lemma, expected_eid in (
        ("мамо", "мама", 195009),
        ("вибачте", "вибачити", 40876),
        ("Бувай!", "бувати", 31043),
    ):
        idx, row = by_word[form]
        assert row["kind"] == "word"
        assert idx in targets
        assert targets[idx][0] == expected_lemma
        assert targets[idx][2] == expected_eid

    # Multi-headword form stays unlinked with form_several_headwords
    assert by_word["сьома"][1]["kind"] == "word"
    assert by_word["сьома"][1]["entry"] is None
    assert by_word["сьома"][1]["reason"] == "form_several_headwords"

    # Slash letter pair stays untouched as phrase
    assert by_word["в/у"][1]["kind"] == "phrase"
    assert by_word["в/у"][1]["entry"] is None
    assert by_word["в/у"][1]["reason"] is None
