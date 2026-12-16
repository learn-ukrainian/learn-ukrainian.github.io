"""Defect classes of the A1 v9 word list, decisions, isolated build, SQLite indexes, and browse page."""

from __future__ import annotations

import copy
import json
import sqlite3
from pathlib import Path
from typing import Any

import yaml

from scripts.atlas.a1_v9 import build, decisions, preview, sources, words


class _FakeReaders:
    """Minimal in-memory reader stand-in for `decide` and `build_course` tests (no store access)."""

    def __init__(
        self, passages: dict[tuple[str, int], dict[str, Any]], forms_by_entry: dict[int, list[dict[str, Any]]]
    ) -> None:
        self._passages = passages
        self._forms = forms_by_entry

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

    def lemma_entries(self, lemma: str, pos: str) -> list[int]:
        return []

    def ulif_entries(self, lemma: str) -> list[dict[str, Any]]:
        return []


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
                "examples": [
                    {"at": f"textbooks:123 [{start}:{end}]", "verdict": "approve"},
                    {"at": "textbooks:123 [0:6]", "verdict": "doubt"},
                ],
                "reason": "",
            },
            {
                "entry": 102,
                "sense": "approve",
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
                "examples": [{"at": f"sum20_articles:10 [{q_start}:{q_start + len(quote)}]", "verdict": "approve"}],
            },
            {
                "entry": 170387,
                "sense": "approve",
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
