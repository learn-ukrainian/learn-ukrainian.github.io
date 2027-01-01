"""Defect classes of the A1 v9 word list, decisions, isolated build, SQLite indexes, and browse page."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.atlas.a1_v9 import __main__ as cli
from scripts.atlas.a1_v9 import build, decisions, dictionary, examples, preview, sources, words

_CYRILLIC_RE = re.compile(r"[А-ЯІЇЄҐа-яіїєґ]")
_VOID_TAGS = frozenset(
    {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
)
_BLOCK_TAGS = frozenset(
    {
        "article",
        "blockquote",
        "br",
        "button",
        "dd",
        "details",
        "div",
        "dl",
        "dt",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "li",
        "main",
        "ol",
        "option",
        "p",
        "section",
        "summary",
        "table",
        "td",
        "th",
        "tr",
        "ul",
    }
)


@dataclass
class _HtmlNode:
    tag: str
    attrs: dict[str, str | None] = field(default_factory=dict)
    children: list[_HtmlNode | str] = field(default_factory=list)
    order: int = 0

    @property
    def classes(self) -> frozenset[str]:
        return frozenset((self.attrs.get("class") or "").split())

    def visible_text(self, *, exclude_classes: frozenset[str] = frozenset()) -> str:
        parts: list[str] = []

        def _walk(node: _HtmlNode) -> None:
            if node.tag in ("script", "style"):
                return
            if exclude_classes and (node.classes & exclude_classes):
                return
            if node.tag in _BLOCK_TAGS:
                parts.append(" ")
            for child in node.children:
                if isinstance(child, str):
                    parts.append(child)
                else:
                    _walk(child)
            if node.tag in _BLOCK_TAGS:
                parts.append(" ")

        _walk(self)
        return " ".join("".join(parts).split())

    def find_all(
        self,
        *,
        tag: str | None = None,
        cls: str | None = None,
        elem_id: str | None = None,
        exclude_classes: frozenset[str] = frozenset(),
    ) -> list[_HtmlNode]:
        found: list[_HtmlNode] = []

        def _walk(node: _HtmlNode) -> None:
            if node is not self and exclude_classes and (node.classes & exclude_classes):
                return
            if (
                node.tag != "#root"
                and (tag is None or node.tag == tag)
                and (cls is None or cls in node.classes)
                and (elem_id is None or node.attrs.get("id") == elem_id)
            ):
                found.append(node)
            for child in node.children:
                if isinstance(child, _HtmlNode):
                    _walk(child)

        _walk(self)
        return found

    def find(
        self,
        *,
        tag: str | None = None,
        cls: str | None = None,
        elem_id: str | None = None,
        exclude_classes: frozenset[str] = frozenset(),
    ) -> _HtmlNode | None:
        matches = self.find_all(tag=tag, cls=cls, elem_id=elem_id, exclude_classes=exclude_classes)
        return matches[0] if matches else None


class _HtmlTreeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _HtmlNode("#root", order=0)
        self._stack: list[_HtmlNode] = [self.root]
        self._counter = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._counter += 1
        node = _HtmlNode(tag.lower(), {k.lower(): v for k, v in attrs}, order=self._counter)
        self._stack[-1].children.append(node)
        if node.tag not in _VOID_TAGS:
            self._stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._counter += 1
        node = _HtmlNode(tag.lower(), {k.lower(): v for k, v in attrs}, order=self._counter)
        self._stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        closing = tag.lower()
        for idx in range(len(self._stack) - 1, 0, -1):
            if self._stack[idx].tag == closing:
                del self._stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if data:
            self._stack[-1].children.append(data)


def _parse_html(markup: str) -> _HtmlNode:
    parser = _HtmlTreeParser()
    parser.feed(markup)
    parser.close()
    return parser.root


def _is_ukrainian_text(text: str) -> bool:
    return bool(text.strip()) and bool(_CYRILLIC_RE.search(text))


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


def _fake_link(
    entry_id: int,
    article: dict[str, Any],
    *,
    source: str = "sum20_articles",
    partition: str | None = "article",
    ulif: dict[str, Any] | None = None,
) -> str:
    return examples.meaning_form_link(
        {
            "vesum_entry_ids": [entry_id],
            "ulif": ulif or {"state": "unresolved:ulif_entry_missing", "decided_by": None, "candidates": []},
            "dictionary": {
                "source": source,
                "id": article["id"],
                "sha256": article["sha256"],
                "partition": partition,
            },
        }
    )


@pytest.fixture
def published_order(tmp_path: Path) -> None:
    """Standalone Atlas builds have a card index independent of the curriculum."""
    path = tmp_path / words.ORDER
    path.parent.mkdir(parents=True)
    path.write_text("{}")


def _committed_records() -> list[dict[str, Any]]:
    path = words.ROOT / "registry/atlas/a1-v9/records.jsonl"
    return [json.loads(line) for line in path.read_text().split("\n") if line]


def test_word_list_normalization_old_module_45_and_rerun_preserves_ids(tmp_path: Path) -> None:
    """Defect class: key normalization misses punctuation/stress/apostrophe variants, old module 45 or
    `learner: false` records leak into the word list, proper names/feasts lose capital letters,
    multi-entry keys silently pick one VESUM entry, or a rerun changes minted card IDs."""
    (tmp_path / "registry/atlas/a1").mkdir(parents=True)
    (tmp_path / "registry/atlas/a1-v9").mkdir(parents=True)
    (tmp_path / "registry/atlas/identity").mkdir(parents=True)
    (tmp_path / "curriculum/l2-uk-en/evidence/a1").mkdir(parents=True)
    (tmp_path / words.PLACEMENT).parent.mkdir(parents=True)

    curriculum = {"levels": {"a1-v1": {"modules": [*(f"mod-{i}" for i in range(1, 55)), "holidays"]}}}
    (tmp_path / "curriculum/l2-uk-en/curriculum.yaml").write_text(yaml.safe_dump(curriculum))

    (tmp_path / words.PLACEMENT).write_text(
        json.dumps({"modules": {1: [1], 2: [2], 55: [56]}, "first_use": {"кіт": 1}})
    )
    (tmp_path / words.ORDER).write_text("{}")

    inventory = {
        "normalization": {"context_pos": {"noun": "noun", "verb": "verb"}},
        "rows": [
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-1/vocabulary.yaml#/0",
                "key": "ім’я́!",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 100,
                    "pos": "noun",
                    "lemma": "ім'я",
                    "candidates": [100],
                },
                "source": {"word": "ім’я́!", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-2/vocabulary.yaml#/0",
                "key": "ім'я",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 100,
                    "pos": "noun",
                    "lemma": "ім'я",
                    "candidates": [100],
                },
                "source": {"word": "ім'я", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-2/vocabulary.yaml#/1",
                "key": "мука",
                "mapping": {
                    "kind": "ambiguous",
                    "resolution": "ambiguous",
                    "entry_id": None,
                    "pos": None,
                    "candidates": [10, 11],
                },
                "source": {"word": "мука", "pos": "noun"},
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
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-2/vocabulary.yaml#/2",
                "key": "Штати",
                "mapping": {
                    "kind": "name",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"lemma": "Штати", "pos": "proper noun plural"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/holidays/vocabulary.yaml#/0",
                "key": "Новий рік",
                "mapping": {
                    "kind": "phrase",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"word": "Новий рік", "pos": "noun phrase"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/holidays/vocabulary.yaml#/1",
                "key": "Великдень",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 37660,
                    "pos": "noun",
                    "lemma": "великдень",
                    "candidates": [37660],
                },
                "source": {"word": "Великдень", "pos": "noun"},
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
            },
            {
                "id": "W-040",
                "lemma": "передо",
                "pos": "prep",
                "entry": {"source": "vesum", "entry_id": 266787},
                "forms": [{"form": "передо", "learner": False, "tags": "prep:arch"}],
            },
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
    pilot_path = tmp_path / words.PILOT
    pilot_path.write_text(json.dumps({"homonym_cards": {}}))
    id_file = tmp_path / words.IDENTITY_DIR / "slice.json"
    id_file.write_text(json.dumps({"entries": []}))

    doc1 = words.write_word_list(tmp_path)
    by_word = {row["word"]: row for row in doc1["rows"]}
    assert set(by_word) == {"ім'я", "мука", "кіт", "Штати", "Новий рік", "Великдень"}
    assert "передо" not in by_word
    assert doc1["counts"]["left_out_old_module_45"] == 1
    assert doc1["left_out_old_module_45"] == ["відтоді"]
    assert by_word["кіт"]["card_id"] == "wc_000000000001"
    assert by_word["кіт"]["lesson"] == 1
    assert by_word["ім'я"]["lesson"] == 1
    assert by_word["мука"]["entry"] is None
    assert by_word["мука"]["reason"] == "several_dictionary_entries"
    assert by_word["Штати"]["kind"] == "name"
    assert by_word["Новий рік"]["kind"] == "phrase"
    assert by_word["Великдень"]["kind"] == "word" and by_word["Великдень"]["entry"] == 37660

    first_bytes = (tmp_path / words.WORDS_FILE).read_bytes()
    assert set(doc1["sources"]["plan_files"]) == {words.PLACEMENT, words.ORDER}
    assert "pilot_sha256" in doc1["sources"]
    assert set(doc1["sources"]["identity_files"]) == {f"{words.IDENTITY_DIR}/slice.json"}
    assert doc1["sources"] == words.input_digests(tmp_path)
    doc2 = words.write_word_list(tmp_path, check=True)
    assert doc2 == doc1
    assert (tmp_path / words.WORDS_FILE).read_bytes() == first_bytes

    # Point 3/4: committed-list check refuses hand-edited list when inputs match, detects drift on
    # card metadata, pilot.json, and registry/atlas/identity/, while `write_word_list(..., check=True)`
    # keeps refusing any drift.
    words_path = tmp_path / words.WORDS_FILE
    edited = copy.deepcopy(doc1)
    edited["rows"][0]["lesson"] = 99
    words_path.write_text(json.dumps(edited, ensure_ascii=False, indent=2) + "\n")
    with pytest.raises(sources.Refusal, match="words_list_drift"):
        words.check_committed_word_list(tmp_path)

    words_path.write_bytes(first_bytes)
    # The lasting meaning numbers are no input of the list: a new number leaves it current.
    senses_file = tmp_path / words.SENSES_FILE
    for numbers in ({}, {"cards": {"wc_000000000001": []}}):
        senses_file.write_text(json.dumps(numbers))
        assert words.check_committed_word_list(tmp_path)["inputs_match"] is True
    assert words.SENSES_FILE == build.sense_identity.REGISTRY

    original_order = (tmp_path / words.ORDER).read_bytes()
    orig_pilot = pilot_path.read_bytes()
    orig_id = id_file.read_bytes()

    (tmp_path / words.ORDER).write_text('{"2":[]}')
    assert words.check_committed_word_list(tmp_path)["inputs_match"] is False
    with pytest.raises(sources.Refusal, match="words_list_drift"):
        words.write_word_list(tmp_path, check=True)
    (tmp_path / words.ORDER).write_bytes(original_order)

    pilot_path.write_text(json.dumps({"homonym_cards": {"W-999": {"cards": [{"card_id": "wc_999999999999"}]}}}))
    assert words.check_committed_word_list(tmp_path)["inputs_match"] is False
    pilot_path.write_bytes(orig_pilot)

    id_file.write_text(json.dumps({"entries": [{"card_id": "wc_888888888888", "state": "retired"}]}))
    assert words.check_committed_word_list(tmp_path)["inputs_match"] is False
    id_file.write_bytes(orig_id)

    assert words.check_committed_word_list(tmp_path)["inputs_match"] is True


@pytest.mark.parametrize(
    ("stressed", "refused"),
    [(("о́рган", "орга́н"), False), ((None, None), True), (("о́рган", None), True), (("о́рган", "о́рган"), True)],
)
def test_one_vesum_entry_has_two_rows_only_for_two_words(
    tmp_path: Path, stressed: tuple[str | None, str | None], refused: bool
) -> None:
    """Defect class: one word gets two rows and two cards, because the list does not say what tells them apart."""
    doc = json.loads(words.read_repo_bytes(words.ROOT, words.WORDS_FILE))
    organ = [r for r in doc["rows"] if r.get("entry") == 255511]
    assert {r["stressed"] for r in organ} == {"о́рган", "орга́н"} and len({r["card_id"] for r in organ}) == 2
    for row, value in zip(organ, stressed, strict=True):
        row["stressed"] = value
    path = tmp_path / "words.json"
    path.write_text(json.dumps({**doc, "sources": {}}))
    if refused:
        with pytest.raises(sources.Refusal, match="words_list_entry_twice:орган:255511"):
            words.check_committed_word_list(words.ROOT, path)
    else:
        words.check_committed_word_list(words.ROOT, path)


def test_committed_words_json_matches_git_inputs_and_preserves_selection_ids() -> None:
    """Defect class: committed `registry/atlas/a1-v9/words.json` has malformed/duplicate IDs or
    inconsistent counts, drifts from unchanged Git inputs, includes withheld `learner: false` records,
    drops a non-withheld `selection.json` card ID, or collides with a non-A1 pilot homonym card ID."""
    checked = words.check_committed_word_list(words.ROOT)
    doc = checked["doc"]
    rows = doc["rows"]
    card_ids = [r["card_id"] for r in rows]
    assert len(card_ids) == len(set(card_ids))
    assert all(words.CARD_ID_RE.fullmatch(cid) for cid in card_ids)

    if checked["word_store_matches"]:
        store_raw = words.read_repo_bytes(words.ROOT, words.WORD_STORE).decode("utf-8")
        word_store = yaml.safe_load(store_raw)
        withheld_word_ids = {
            item["id"]
            for item in word_store["words"]
            if item.get("learner") is False
            or (bool(item.get("forms")) and all(f.get("learner") is False for f in item["forms"]))
        }
        assert withheld_word_ids
        assert not ({r.get("word_id") for r in rows} & withheld_word_ids)

        if checked["selection_matches"]:
            selection = json.loads(words.read_repo_bytes(words.ROOT, words.SELECTION).decode("utf-8"))
            selected_ids = {
                r["card_id"]
                for r in selection["records"]
                if r.get("card_id") and r.get("word_id") not in withheld_word_ids
            }
            withheld_card_ids = {
                r["card_id"] for r in selection["records"] if r.get("card_id") and r.get("word_id") in withheld_word_ids
            }
            assert selected_ids <= set(card_ids)
            assert not (withheld_card_ids & set(card_ids))

    pilot = json.loads((words.ROOT / words.PILOT).read_text())
    non_a1_homonyms = {
        c["card_id"]
        for group in (pilot.get("homonym_cards") or {}).values()
        for c in group["cards"]
        if not c["a1_view"]
    }
    assert not (non_a1_homonyms & set(card_ids))


def test_zamok_split_has_two_distinct_vesum_rows_and_preserves_castle_card_id() -> None:
    """Defect class: замок (за́мок castle vs замо́к lock) shares one ambiguous row instead of two
    VESUM-pinned noun rows, or loses the bound castle card ID wc_5vceavqz3pwa."""
    doc = json.loads((words.ROOT / words.WORDS_FILE).read_text())
    zamok_rows = [r for r in doc["rows"] if r["word"] == "замок"]
    by_entry = {r["entry"]: r for r in zamok_rows}
    assert set(by_entry) == {128973, 128972}
    assert by_entry[128973]["card_id"] == "wc_5vceavqz3pwa"
    assert by_entry[128972]["card_id"] != "wc_5vceavqz3pwa"
    assert words.CARD_ID_RE.fullmatch(by_entry[128972]["card_id"])
    for row in zamok_rows:
        assert row["pos"] == "noun"
        assert row["kind"] == "word"
        assert row["lesson"] == 3
        assert row["reason"] is None


class _RecordingConn:
    """Thin sqlite3 connection proxy that records every `(sql, params)` executed by production code."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self.queries: list[tuple[str, tuple[Any, ...]]] = []

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        self.queries.append((sql, tuple(params)))
        return self._conn.execute(sql, params)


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
        "content_sha256 TEXT, status TEXT, sense_gloss TEXT, normalized_query TEXT, homonym_checked INTEGER)"
    )
    conn.execute("CREATE INDEX idx_ulif_status_query ON ulif_dictua_entries(status, normalized_query)")
    conn.execute("INSERT INTO ulif_dictua_entries VALUES (10, 'ма́ма', 'іменник', 'h1', 'ok', '', 'мама', 1)")
    conn.execute("INSERT INTO ulif_dictua_entries VALUES (4, 'ма́ма', 'іменник', 'h2', 'parse_error', '', 'мама', 0)")

    recorder = _RecordingConn(conn)
    reader = sources.SourceReaders.__new__(sources.SourceReaders)
    reader.sources = recorder

    vts_rows = reader.vts("мама")
    assert [r["id"] for r in vts_rows] == [1]
    assert len(recorder.queries) == 1
    vts_sql, vts_params = recorder.queries[0]
    vts_plan = " ".join(str(r) for r in conn.execute(f"EXPLAIN QUERY PLAN {vts_sql}", vts_params))
    assert "USING INDEX idx_vts_word" in vts_plan

    recorder.queries.clear()
    ulif_rows = reader.ulif_entries("мама")
    assert [r["id"] for r in ulif_rows] == [4, 10]
    assert [r["homonym_checked"] for r in ulif_rows] == [False, True]
    assert len(recorder.queries) == 1
    ulif_sql, ulif_params = recorder.queries[0]
    ulif_plan = " ".join(str(r) for r in conn.execute(f"EXPLAIN QUERY PLAN {ulif_sql}", ulif_params))
    assert "USING INDEX idx_ulif_status_query" in ulif_plan


def test_decide_keeps_approved_rows_recomputes_digests_and_isolates_failures(tmp_path: Path) -> None:
    """Defect class: `decide` admits doubtful/same-family picks, skips verbatim store re-read, or lets
    one invalid row abort the rest of the batch."""
    chunk = "Ранок.\n\nМама готує сніданок.\n"
    sentence = "Мама готує сніданок."
    start = chunk.index(sentence)
    end = start + len(sentence)

    mama_art = _sum20_article(1, "МАМА", "МА́МА, и, ж. 1. Жінка стосовно її дітей.")
    tato_art = _sum20_article(2, "ТАТО", "ТА́ТО, а, ч. 1. Жінка стосовно її дітей.")
    sik_art = _sum20_article(3, "СІК", "СІК, со́ку, ч. 1. Жінка стосовно її дітей.")
    readers = _FakeReaders(
        passages={
            ("textbooks", 123): {
                "table": "textbooks",
                "id": 123,
                "chunk_id": "tb_123",
                "source_file": "1-klas-test",
                "text": chunk,
            },
            ("textbooks", 124): {
                "table": "textbooks",
                "id": 124,
                "chunk_id": "tb_124",
                "source_file": "1-klas-test",
                "text": chunk,
            },
        },
        forms_by_entry={},
        dict_articles={
            "мама": [mama_art],
            "тато": [tato_art],
            "сік": [sik_art],
        },
    )
    words_doc = {
        "rows": [
            {"card_id": "wc_000000000001", "word": "мама", "entry": 100, "pos": "noun", "kind": "word", "lesson": 1},
            {"card_id": "wc_000000000002", "word": "тато", "entry": 101, "pos": "noun", "kind": "word", "lesson": 1},
            {"card_id": "wc_000000000003", "word": "сік", "entry": 102, "pos": "noun", "kind": "word", "lesson": 1},
        ]
    }
    chunk_sha = sources.text_sha256(chunk)
    def_sha = sources.text_sha256("Жінка стосовно її дітей.")
    picks_doc = {
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "rows": [
            {
                "entry": 100,
                "word": "мама",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "meaning_form_link_sha256": _fake_link(100, mama_art),
                "examples": [
                    {"text": sentence, "at": f"textbooks:123 [{start}:{end}]", "chunk_sha256": chunk_sha, "tier": "a1"},
                    {"text": sentence, "at": f"textbooks:123 [{start}:{end}]", "chunk_sha256": chunk_sha, "tier": "a1"},
                    {
                        "text": "Неправильний текст.",
                        "at": f"textbooks:123 [{start}:{end}]",
                        "chunk_sha256": chunk_sha,
                        "tier": "a1",
                    },
                    {"text": sentence, "at": "textbooks:123 [0:6]", "chunk_sha256": chunk_sha, "tier": "a1"},
                    {"text": "Ранок.", "at": "textbooks:124 [0:6]", "chunk_sha256": chunk_sha, "tier": "a1"},
                ],
                "doubt": False,
            },
            {
                "entry": 101,
                "word": "тато",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "meaning_form_link_sha256": _fake_link(101, tato_art),
                "examples": [],
                "doubt": True,
            },
            {
                "entry": 102,
                "word": "сік",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "meaning_form_link_sha256": _fake_link(102, sik_art),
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
                    {"at": "textbooks:124 [0:6]", "verdict": "approve", "text": "Вечір."},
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
    picks_bytes = json.dumps(picks_doc, ensure_ascii=False).encode()
    picks_path.write_bytes(picks_bytes)
    review_path.write_text(json.dumps(review_doc, ensure_ascii=False))

    doc, skipped = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high"},
        approved_by_override={"model": "gpt-6.2-sol"},
        picks_sha256=hashlib.sha256(picks_bytes).hexdigest(),
    )
    assert doc["schema"] == "a1-v9-decisions.v1"
    assert set(doc["cards"]) == {"wc_000000000001"}
    card = doc["cards"]["wc_000000000001"]
    assert card["sense_id"] == "s1"
    assert len(card["examples"]) == 1
    assert card["examples"][0]["text"] == sentence
    assert card["examples"][0]["passage"]["chunk_sha256"] == sources.text_sha256(chunk)
    skipped_reasons = {item["reason"] for item in skipped}
    assert {
        "pick_doubt",
        "reviewer_model_mismatch",
        "text_not_verbatim",
        "example_not_approved",
        "duplicate_row",
        "review_example_text_mismatch",
    } <= skipped_reasons


@pytest.mark.usefixtures("published_order")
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
                "card_id": "wc_refpron00001",
                "word": "хто",
                "pos": "noun",
                "entry": 415172,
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
            {
                "card_id": "wc_caplemma0001",
                "word": "Великдень",
                "pos": "noun",
                "entry": 37660,
                "kind": "word",
                "lesson": 6,
                "word_id": None,
                "reason": None,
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
    fin_link = examples.meaning_form_link(rec_finished["identity"])
    stale_link = examples.meaning_form_link(rec_stale["identity"])
    val_sha = decisions.decision_example_digest(
        rec_finished["card_id"],
        rec_finished["identity"]["vesum_entry_ids"][0],
        chosen_sense["sense_id"],
        def_sha,
        ex_text,
        passage,
        fin_link,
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
                        "meaning_form_link_sha256": fin_link,
                        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
                        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
                        "examples": [{"text": ex_text, "passage": passage, "value_sha256": val_sha}],
                    },
                    rec_stale["card_id"]: {
                        "word": rec_stale["headword"],
                        "entry": rec_stale["identity"]["vesum_entry_ids"][0],
                        "sense_id": rec_stale["senses"][0]["sense_id"],
                        "definition_sha256": "0" * 64,
                        "meaning_form_link_sha256": stale_link,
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
        if cid in ("wc_refusal00001", "wc_refpron00001"):
            raise sources.Refusal("synthetic_refusal")
        if cid == "wc_crash0000001":
            raise RuntimeError("synthetic_boom")
        if cid == "wc_caplemma0001":
            if selection["text"] != "великдень":
                raise sources.Refusal("vesum_citation_form_missing")
            rec = copy.deepcopy(rec_no_dec)
            rec["card_id"] = cid
            rec["headword"] = selection["text"]
            rec["identity"]["vesum_entry_ids"] = [37660]
            return rec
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
            ],
            415172: [{"form": "хто", "tags": "noun:anim:m:v_naz:pron:int:rel"}],
            37660: [{"form": "великдень", "lemma": "великдень", "tags": "noun:inanim:m:v_naz"}],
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
    assert summary["total"] == 8
    assert summary["compiled"] == 4
    assert summary["finished"] == 1
    assert summary["waiting"] == 7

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
    assert waiting_out["wc_refusal00001"]["teaching_pos"] is None
    assert waiting_out["wc_refpron00001"]["teaching_pos"] == "pron"
    assert "error:RuntimeError:synthetic_boom" in waiting_out["wc_crash0000001"]["reasons"]
    assert waiting_out["wc_ambig0000001"]["reasons"] == ["several_dictionary_entries"]
    assert cards_by_id["wc_caplemma0001"]["headword"] == "Великдень"
    assert waiting_out["wc_caplemma0001"]["word"] == "Великдень"

    page = _parse_html((out_dir / "index.html").read_text())
    cap_article = page.find(tag="article", elem_id="wc_caplemma0001")
    assert cap_article is not None
    cap_head = cap_article.find(tag="h2")
    assert cap_head is not None and cap_head.visible_text() == "Великдень"
    pron_article = page.find(tag="article", elem_id="wc_refpron00001")
    assert pron_article is not None
    pron_facts = pron_article.find(tag="dl", cls="wc-facts")
    assert pron_facts is not None
    assert preview.POS_LABELS_UK["pron"] in pron_facts.visible_text()
    assert preview.POS_LABELS_UK["noun"] not in pron_facts.visible_text()
    unknown_article = page.find(tag="article", elem_id="wc_refusal00001")
    assert unknown_article is not None
    unknown_facts = unknown_article.find(tag="dl", cls="wc-facts")
    assert unknown_facts is not None
    assert preview.POS_LABELS_UK["noun"] not in unknown_facts.visible_text()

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
    other_card = next(
        r for r in committed if r["publication"]["status"] == "ready" and r["card_id"] != ready_two["card_id"]
    )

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

    doc = _parse_html(html)
    articles = doc.find_all(tag="article", cls="wc-entry")
    article_ids = [a.attrs.get("id") for a in articles]
    # Finished card (lesson 10) still renders ahead of waiting cards (lesson 1) by default.
    assert article_ids.index(finished_card["card_id"]) < article_ids.index(waiting_card["card_id"])
    finished_el = doc.find(tag="article", elem_id=finished_card["card_id"])
    assert finished_el is not None
    lesson_sense = finished_el.find(cls="wc-lesson-sense")
    other_senses = finished_el.find(cls="wc-other-senses")
    assert lesson_sense is not None and other_senses is not None
    assert lesson_sense.order < other_senses.order
    assert chosen["definition"] in lesson_sense.visible_text()
    visible_outside_audit = doc.visible_text(exclude_classes=frozenset({"wc-audit"}))
    visible_all = doc.visible_text()
    for raw_code in ("sense_not_chosen", "example_unavailable", "phrase_no_vesum_entry"):
        assert raw_code not in visible_outside_audit
        assert raw_code not in visible_all
    waiting_banners = doc.find_all(cls="wc-banner")
    assert len(waiting_banners) == 2
    assert all(_is_ukrainian_text(banner.visible_text()) for banner in waiting_banners)
    waiting_el = doc.find(tag="article", elem_id=waiting_card["card_id"])
    assert waiting_el is not None
    waiting_banner = waiting_el.find(cls="wc-banner")
    assert waiting_banner is not None
    waiting_banner_text = waiting_banner.visible_text().lower()
    assert "готова" not in waiting_banner_text and "публікації" not in waiting_banner_text
    assert "уліф" not in visible_all.lower()
    forms_blocks = doc.find_all(tag="details", cls="wc-forms")
    assert forms_blocks
    assert all("open" not in block.attrs for block in forms_blocks)
    assert "http://" not in html and "https://" not in html
    assert not doc.find_all(tag="audio")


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
    koli_art = _sum20_article(30, "КОЛИ", "КОЛИ́. 1. В який час.")
    picks_doc = {
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "rows": [
            {
                "entry": 170386,
                "word": "коли",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "meaning_form_link_sha256": _fake_link(170386, koli_art),
                "examples": [
                    {
                        "text": quote,
                        "at": f"sum20_articles:10 [{q_start}:{q_start + len(quote)}]",
                        "chunk_sha256": sources.text_sha256(article),
                    }
                ],
            },
            {
                "entry": 170387,
                "word": "коли",
                "sense_id": "s1",
                "definition_sha256": def_sha,
                "meaning_form_link_sha256": _fake_link(170387, koli_art),
                "examples": [
                    {
                        "text": lit_sent,
                        "at": f"literary_texts:20 [{l_start}:{len(lit_sent)}]",
                        "chunk_sha256": sources.text_sha256(lit_sent),
                    }
                ],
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
    picks_bytes = json.dumps(picks_doc, ensure_ascii=False).encode()
    picks_path.write_bytes(picks_bytes)
    picks_sha = hashlib.sha256(picks_bytes).hexdigest()
    review_path.write_text(json.dumps(review_doc, ensure_ascii=False))

    doc1, skipped1 = decisions.decide(
        picks_path,
        review_path,
        out_path,
        _MultiTableReaders(),
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high"},
        approved_by_override={"model": "gpt-6.2-sol"},
        picks_sha256=picks_sha,
    )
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
    doc2, _ = decisions.decide(
        picks_path,
        review_path,
        out_path,
        _MultiTableReaders(),
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high"},
        approved_by_override={"model": "gpt-6.2-sol"},
        picks_sha256=picks_sha,
    )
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
                "choice": "only",
                "meanings": [
                    {
                        "target": "кав'ярня",
                        "sense_number": 1,
                        "definition": "Невеликий заклад, де подають каву й чай.",
                        "source": "sum20_articles",
                        "source_label": "СУМ-20",
                        "id": 999,
                    }
                ],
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
    card_a["withheld"] = [
        {"plain": "кафею", "reason": "vesum_rare"},
        {"plain": "діти", "tags": "noun:anim:p:v_zna:rare", "reason": "vesum_rare"},
        {"plain": "бажаєм", "tags": "verb:imperf:pres:p:1:subst", "reason": "vesum_subst"},
    ]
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
            "cross_reference": {
                "status": "missing",
                "meanings": [],
                "not_shown": [{"target": "неіснуючеслово", "reason": "article_missing"}],
            },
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

    doc = _parse_html(html)

    # 1. Nothing technical in view; closed audit block and credits are non-empty Ukrainian.
    audit_blocks = doc.find_all(tag="details", cls="wc-audit")
    assert len(audit_blocks) == 5
    for audit in audit_blocks:
        assert "open" not in audit.attrs
        summary = audit.find(tag="summary")
        assert summary is not None
        summary_text = summary.visible_text()
        assert _is_ukrainian_text(summary_text)
        audit_full = audit.visible_text()
        assert audit_full.startswith(summary_text)
        audit_body = audit_full[len(summary_text) :].strip()
        assert _is_ukrainian_text(audit_body)
    visible_outside_audit = doc.visible_text(exclude_classes=frozenset({"wc-audit"}))
    visible_all = doc.visible_text()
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
        assert forbidden not in visible_outside_audit, f"Technical string leaked outside audit: {forbidden}"
        assert forbidden not in visible_all, f"Technical string leaked into visible text: {forbidden}"
        assert forbidden not in html, f"Technical string leaked into HTML: {forbidden}"
    assert "кафею" in visible_all
    assert "кафею" not in visible_outside_audit
    card_a_node = doc.find(tag="article", elem_id="wc_aaaaaaaaaaaa")
    assert card_a_node is not None
    card_a_audit_el = card_a_node.find(tag="details", cls="wc-audit")
    assert card_a_audit_el is not None
    withheld_lis = [li.visible_text() for li in card_a_audit_el.find_all(tag="li") if "діти" in li.visible_text()]
    assert len(withheld_lis) == 1
    assert "знахідний відмінок множини" in withheld_lis[0]
    assert "бажаєм" in withheld_lis[0] and "теперішній час" in withheld_lis[0] and "ми" in withheld_lis[0]
    credits_el = doc.find(cls="wc-credits")
    assert credits_el is not None
    credits_text = credits_el.visible_text()
    assert _is_ukrainian_text(credits_text)
    assert re.findall(r"\d+", credits_text) == ["2", "45"]

    # 2. Cross-reference resolved definition shown under it; missing target renders Ukrainian notice.
    card_a_el = doc.find(tag="article", elem_id="wc_aaaaaaaaaaaa")
    assert card_a_el is not None
    ref_def_el = card_a_el.find(cls="wc-ref-def")
    assert ref_def_el is not None
    assert "Невеликий заклад, де подають каву й чай." in ref_def_el.visible_text()
    card_b_el = doc.find(tag="article", elem_id="wc_bbbbbbbbbbbb")
    assert card_b_el is not None
    assert card_b_el.attrs.get("data-state") == "waiting"
    assert "Статтю для" not in card_b_el.visible_text(exclude_classes=frozenset({"wc-audit"}))
    card_b_audit = card_b_el.find(tag="details", cls="wc-audit")
    assert card_b_audit is not None
    missing_ref_lis = [
        li for li in card_b_audit.find_all(tag="li") if li.attrs.get("data-check") == "missing-cross-ref"
    ]
    assert len(missing_ref_lis) == 1
    assert _is_ukrainian_text(missing_ref_lis[0].visible_text())
    assert "неіснуючеслово" in missing_ref_lis[0].visible_text()

    # 3. Lesson meaning first and larger, other meanings in smaller print.
    lesson_sense = card_a_el.find(cls="wc-lesson-sense")
    other_senses = card_a_el.find(cls="wc-other-senses")
    assert lesson_sense is not None and other_senses is not None
    assert lesson_sense.order < other_senses.order

    # 4. Wrapped two-line example shown whole with one space.
    quote_el = card_a_el.find(tag="blockquote")
    assert quote_el is not None
    assert quote_el.visible_text() == "Ми п'ємо каву у новому кафе."

    # 5. Top summary shows finished/total, waiting, and top 3 waiting reasons in plain Ukrainian.
    meta_el = doc.find(cls="wc-page-meta")
    assert meta_el is not None
    meta_text = meta_el.visible_text()
    assert _is_ukrainian_text(meta_text)
    assert re.findall(r"\d+", meta_text) == ["2", "5", "3"]
    top_reasons_el = doc.find(cls="wc-top-reasons")
    assert top_reasons_el is not None
    top_reasons_text = top_reasons_el.visible_text()
    assert _is_ukrainian_text(top_reasons_text)
    assert re.findall(r"\((\d+)\)", top_reasons_text) == ["2", "1", "1"]

    # 6. Plan order within lesson (`тато` before `кафе`), Ukrainian alphabet for others (`ґанок` before `дерево`).
    articles = doc.find_all(tag="article", cls="wc-entry")
    article_ids = [a.attrs.get("id") for a in articles]
    assert article_ids.index("wc_cccccccccccc") < article_ids.index("wc_aaaaaaaaaaaa")
    assert article_ids.index("wc_bbbbbbbbbbbb") < article_ids.index("wc_dddddddddddd")

    # 7. Government list shows only governed frame (`чого`), never `перен.`.
    gov_lists = card_a_el.find_all(tag="ul", exclude_classes=frozenset({"wc-audit", "wc-forms"}))
    assert len(gov_lists) == 1
    gov_items = [li.visible_text() for li in gov_lists[0].find_all(tag="li")]
    assert any("1: чого" in item for item in gov_items)
    assert all("перен" not in item for item in gov_items)


def test_f1_decide_requires_cli_attestation_refuses_same_family_and_skips_disagreeing_rows(tmp_path: Path) -> None:
    """Defect class (F1): `decide` accepts an answer file without required CLI attestation
    (`--picked-by-model`, `--approved-by-model`, `--picks-sha256`), reads answer files before checking
    attestation, allows same-family picker/approver runs, or trusts model/family labels inside answer files."""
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
    missing_picks = tmp_path / "does_not_exist_picks.json"
    missing_review = tmp_path / "does_not_exist_review.json"
    out_path = tmp_path / "dec.json"
    dummy_sha = "a" * 64

    # 1. Missing any required attestation stops with a clear Refusal BEFORE reading answer files.
    with pytest.raises(sources.Refusal, match="missing_picked_by_model"):
        decisions.decide(
            missing_picks,
            missing_review,
            out_path,
            readers,
            words_doc,
            approved_by_override={"model": "gpt-6.2-sol"},
            picks_sha256=dummy_sha,
        )
    with pytest.raises(sources.Refusal, match="missing_approved_by_model"):
        decisions.decide(
            missing_picks,
            missing_review,
            out_path,
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high"},
            picks_sha256=dummy_sha,
        )
    with pytest.raises(sources.Refusal, match="missing_picks_sha256"):
        decisions.decide(
            missing_picks,
            missing_review,
            out_path,
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high"},
            approved_by_override={"model": "gpt-6.2-sol"},
        )

    # CLI also enforces all three required flags and same-family refusal before reading any files.
    base_argv = ["decide", "--picks", str(missing_picks), "--review", str(missing_review), "--out", str(out_path)]
    for partial_flags in (
        ["--approved-by-model", "gpt-6.2-sol", "--picks-sha256", dummy_sha],
        ["--picked-by-model", "gemini-4-neon-high", "--picks-sha256", dummy_sha],
        ["--picked-by-model", "gemini-4-neon-high", "--approved-by-model", "gpt-6.2-sol"],
    ):
        with pytest.raises(SystemExit) as exc_info:
            cli.main(base_argv + partial_flags)
        assert exc_info.value.code == 2
    assert (
        cli.main(
            [
                *base_argv,
                "--picked-by-model",
                "gemini-4-hydrogen-medium",
                "--approved-by-model",
                "gemini-4-neon-high",
                "--picks-sha256",
                dummy_sha,
            ]
        )
        == 2
    )

    # 2. Same-family picker and approver (derived from closed map) refuses the whole run before reading answers.
    with pytest.raises(sources.Refusal, match="same_family_review"):
        decisions.decide(
            missing_picks,
            missing_review,
            out_path,
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-hydrogen-medium"},
            approved_by_override={"model": "gemini-4-neon-high"},
            picks_sha256=dummy_sha,
        )

    # 3. Unknown picker or reviewer model refuses the whole run before reading answers.
    with pytest.raises(sources.Refusal, match="unknown_picker_model"):
        decisions.decide(
            missing_picks,
            missing_review,
            out_path,
            readers,
            words_doc,
            picked_by_override={"model": "unknown-llm-9"},
            approved_by_override={"model": "gpt-6.2-sol"},
            picks_sha256=dummy_sha,
        )
    with pytest.raises(sources.Refusal, match="unknown_reviewer_model"):
        decisions.decide(
            missing_picks,
            missing_review,
            out_path,
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high"},
            approved_by_override={"model": "unknown-rev-9"},
            picks_sha256=dummy_sha,
        )

    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"

    # 4. Identities inside answer files are checked for agreement only; disagreeing rows are skipped,
    # while agreeing/omitted rows take CLI model and closed-map family (ignoring any declared family label).
    tato_f1_link = _fake_link(101, readers.sum20_official("тато")[0])
    picks_bytes = json.dumps(
        {
            "picked_by": {"model": "gemini-4-neon-high", "family": "fake-family", "task": "pick-doc"},
            "rows": [
                {
                    "entry": 100,
                    "word": "мама",
                    "sense_id": "s1",
                    "definition_sha256": def_sha,
                    "meaning_form_link_sha256": _fake_link(100, readers.sum20_official("мама")[0]),
                    "picked_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "spoof"},
                    "examples": [],
                },
                {
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": def_sha,
                    "meaning_form_link_sha256": tato_f1_link,
                    "examples": [],
                },
                {
                    "entry": 102,
                    "word": "дім",
                    "sense_id": "s1",
                    "definition_sha256": def_sha,
                    "meaning_form_link_sha256": _fake_link(102, readers.sum20_official("дім")[0]),
                    "examples": [],
                },
            ],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(picks_bytes)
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
        picks_sha256=hashlib.sha256(picks_bytes).hexdigest(),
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

    # 5. Top-level answer-file model disagreeing with CLI attestation skips its rows with mismatch reason.
    bad_top_picks = json.dumps(
        {
            "picked_by": {"model": "gpt-6.2-sol", "task": "pick-doc"},
            "rows": [{"entry": 101, "word": "тато", "sense_id": "s1", "definition_sha256": def_sha, "examples": []}],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(bad_top_picks)
    doc3, skipped3 = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high", "task": "cli-pick"},
        approved_by_override={"model": "gpt-6.2-sol", "task": "cli-rev"},
        picks_sha256=hashlib.sha256(bad_top_picks).hexdigest(),
    )
    assert doc3["cards"] == {}
    assert [s["reason"] for s in skipped3] == ["picker_model_mismatch"]

    # 6. apply_decision also refuses same-family via fake declared family and unknown models.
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


def test_f2_approval_is_bound_to_picks_sha256_and_disagreeing_review_or_store_is_skipped(
    tmp_path: Path,
) -> None:
    """Defect class (F2): a review carrying `sense_id` bypasses `--picks-sha256` verification, a picks
    file with another digest is accepted, a disagreeing review `sense_id` or `definition_sha256` is
    accepted, or `decide` skips re-reading the live store definition."""
    def1 = "Жінка стосовно її дітей."
    def2 = "Звертання до матері."
    sha1 = sources.text_sha256(def1)
    mama_f2_art = _sum20_article(1, "МАМА", f"МА́МА, и, ж. 1. {def1} 2. {def2}")
    mama_f2_link = _fake_link(100, mama_f2_art)
    readers = _FakeReaders(
        passages={},
        forms_by_entry={},
        dict_articles={
            "мама": [mama_f2_art],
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
    cli_pick = {"model": "gemini-4-neon-high"}
    cli_rev = {"model": "gpt-6.2-sol"}

    picks_bytes = json.dumps(
        {
            "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
            "rows": [
                {
                    "entry": 100,
                    "word": "мама",
                    "sense_id": "s1",
                    "definition_sha256": sha1,
                    "meaning_form_link_sha256": mama_f2_link,
                    "examples": [],
                }
            ],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(picks_bytes)
    picks_sha = hashlib.sha256(picks_bytes).hexdigest()

    # 1. Review carrying sense_id can NO LONGER replace --picks-sha256: missing or mismatched digest stops the run.
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 100, "sense": "approve", "sense_id": "s1", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    with pytest.raises(sources.Refusal, match="missing_picks_sha256"):
        decisions.decide(
            picks_path,
            review_path,
            out_path,
            readers,
            words_doc,
            picked_by_override=cli_pick,
            approved_by_override=cli_rev,
        )
    with pytest.raises(sources.Refusal, match="picks_sha256_mismatch"):
        decisions.decide(
            picks_path,
            review_path,
            out_path,
            readers,
            words_doc,
            picked_by_override=cli_pick,
            approved_by_override=cli_rev,
            picks_sha256="0" * 64,
        )

    # 2. Exact --picks-sha256 binds the run and accepts review rows without sense_id (2026-12-16 answers).
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 100, "sense": "approve", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc_ok, sk_ok = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=picks_sha,
    )
    assert set(doc_ok["cards"]) == {"wc_000000000001"}
    assert sk_ok == []

    # 3. Review naming a different sense_id still skips the row even with matching --picks-sha256.
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 100, "sense": "approve", "sense_id": "s2", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc_mis, sk_mis = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=picks_sha,
    )
    assert doc_mis["cards"] == {}
    assert [s["reason"] for s in sk_mis] == ["review_sense_mismatch"]

    # 4. Review naming a different definition_sha256 still skips the row even with matching --picks-sha256.
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [
                    {
                        "entry": 100,
                        "sense": "approve",
                        "sense_id": "s1",
                        "definition_sha256": sources.text_sha256(def2),
                        "examples": [],
                    }
                ],
            },
            ensure_ascii=False,
        )
    )
    doc_def_mis, sk_def_mis = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=picks_sha,
    )
    assert doc_def_mis["cards"] == {}
    assert [s["reason"] for s in sk_def_mis] == ["review_definition_digest_mismatch"]

    # 5. Pick digest that disagrees with live store definition is skipped by decide.
    stale_picks_bytes = json.dumps(
        {
            "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
            "rows": [
                {
                    "entry": 100,
                    "word": "мама",
                    "sense_id": "s1",
                    "definition_sha256": sources.text_sha256("Застаріле значення."),
                    "meaning_form_link_sha256": mama_f2_link,
                    "examples": [],
                }
            ],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(stale_picks_bytes)
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 100, "sense": "approve", "sense_id": "s1", "examples": []}],
            },
            ensure_ascii=False,
        )
    )
    doc_stale, sk_stale = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(stale_picks_bytes).hexdigest(),
    )
    assert doc_stale["cards"] == {}
    assert [s["reason"] for s in sk_stale] == ["definition_digest_mismatch"]


def test_f3_cross_reference_target_requires_reviewed_locator_and_digest_and_is_verified_at_build(
    tmp_path: Path,
) -> None:
    """Defect class (F3): `decide` silently pins an unreviewed cross-reference target when the pick
    row carries no target, accepts a mismatched target digest in the pick or review, accepts a
    separate sidecar target flag, or a changed target article fails to put the card back on the
    waiting list at build time."""
    ref_def = "Те саме, що кав'я́рня."
    target_def = "Невеликий заклад, де подають каву й чай."
    target_article = f"КАВ'Я́РНЯ, і, ж. 1. {target_def}"
    target_start = target_article.index(target_def)
    target_locator = f"sum20_articles:20 [{target_start}:{target_start + len(target_def)}]"
    target_sha = sources.text_sha256(target_def)
    kafe_art = _sum20_article(10, "КАФЕ", f"КАФЕ́, невідм., с. 1. {ref_def}")
    kafe_link = _fake_link(200, kafe_art)
    readers = _FakeReaders(
        passages={},
        forms_by_entry={},
        dict_articles={
            "кафе": [kafe_art],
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
    cli_pick = {"model": "gemini-4-neon-high"}
    cli_rev = {"model": "gpt-6.2-sol"}

    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [{"entry": 200, "sense": "approve", "sense_id": "s1", "examples": []}],
            },
            ensure_ascii=False,
        )
    )

    # 1. Pick row carrying no cross_reference target -> skipped with cross_reference_target_not_reviewed.
    bare_picks_bytes = json.dumps(
        {
            "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
            "rows": [
                {
                    "entry": 200,
                    "word": "кафе",
                    "sense_id": "s1",
                    "definition_sha256": sources.text_sha256(ref_def),
                    "meaning_form_link_sha256": kafe_link,
                    "examples": [],
                }
            ],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(bare_picks_bytes)
    bare_sha = hashlib.sha256(bare_picks_bytes).hexdigest()

    doc_unreviewed, sk_unreviewed = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=bare_sha,
    )
    assert doc_unreviewed["cards"] == {}
    assert [s["reason"] for s in sk_unreviewed] == ["cross_reference_target_not_reviewed"]

    # CLI refuses the removed --reviewed-targets flag.
    with pytest.raises(SystemExit) as exc_info:
        cli.main(
            [
                "decide",
                "--picks",
                str(picks_path),
                "--review",
                str(review_path),
                "--out",
                str(out_path),
                "--picked-by-model",
                "gemini-4-neon-high",
                "--approved-by-model",
                "gpt-6.2-sol",
                "--picks-sha256",
                bare_sha,
                "--reviewed-targets",
                str(tmp_path / "targets.json"),
            ]
        )
    assert exc_info.value.code == 2

    # 2. Pick row carrying wrong target digest -> skipped with pick_cross_reference_mismatch.
    bad_picks_bytes = json.dumps(
        {
            "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
            "rows": [
                {
                    "entry": 200,
                    "word": "кафе",
                    "sense_id": "s1",
                    "definition_sha256": sources.text_sha256(ref_def),
                    "meaning_form_link_sha256": kafe_link,
                    "cross_reference": {"locator": target_locator, "definition_sha256": "0" * 64},
                    "examples": [],
                }
            ],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(bad_picks_bytes)
    doc_bad_target, sk_bad_target = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(bad_picks_bytes).hexdigest(),
    )
    assert doc_bad_target["cards"] == {}
    assert [s["reason"] for s in sk_bad_target] == ["pick_cross_reference_mismatch"]

    # 3. Pick row carrying matching cross_reference {locator, definition_sha256} -> accepted.
    target_picks_bytes = json.dumps(
        {
            "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
            "rows": [
                {
                    "entry": 200,
                    "word": "кафе",
                    "sense_id": "s1",
                    "definition_sha256": sources.text_sha256(ref_def),
                    "meaning_form_link_sha256": kafe_link,
                    "cross_reference": {"locator": target_locator, "definition_sha256": target_sha},
                    "examples": [],
                }
            ],
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(target_picks_bytes)
    target_picks_sha = hashlib.sha256(target_picks_bytes).hexdigest()

    # A disagreeing target in the review still skips the row.
    bad_review_path = tmp_path / "review_bad_ref.json"
    bad_review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
                "rows": [
                    {
                        "entry": 200,
                        "sense": "approve",
                        "sense_id": "s1",
                        "cross_reference": {"locator": "sum20_articles:99 [0:5]", "definition_sha256": "1" * 64},
                        "examples": [],
                    }
                ],
            },
            ensure_ascii=False,
        )
    )
    doc_rev_bad, sk_rev_bad = decisions.decide(
        picks_path,
        bad_review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=target_picks_sha,
    )
    assert doc_rev_bad["cards"] == {}
    assert [s["reason"] for s in sk_rev_bad] == ["review_cross_reference_mismatch"]

    doc, skipped = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=target_picks_sha,
    )
    assert skipped == []
    card_dec = doc["cards"]["wc_000000000010"]
    assert card_dec["cross_reference"]["source"] == "sum20_articles"
    assert card_dec["cross_reference"]["id"] == 20
    assert card_dec["cross_reference"]["sense_number"] == 1
    assert card_dec["cross_reference"]["locator"] == target_locator
    assert card_dec["cross_reference"]["definition_sha256"] == target_sha

    # At build time, apply_decision accepts the matching target, rejects an unbound decision, and rejects a changed target.
    base_rec = copy.deepcopy(next(r for r in _committed_records() if r["publication"]["status"] == "ready"))
    base_rec["card_id"] = "wc_000000000010"
    base_rec["headword"] = "кафе"
    base_rec["grammar"]["pos"] = "noun"
    base_rec["identity"]["vesum_entry_ids"] = [200]
    base_rec["senses"] = [{"sense_id": "s1", "number": 1, "definition": ref_def}]
    assert decisions.SHA256_RE.fullmatch(card_dec["meaning_form_link_sha256"])
    card_dec_aligned = {**card_dec, "meaning_form_link_sha256": examples.meaning_form_link(base_rec["identity"])}

    rec_ok = copy.deepcopy(base_rec)
    build.resolve_cross_references(rec_ok, readers)
    out_ok = decisions.apply_decision(rec_ok, card_dec_aligned, readers, {"кафе"})
    assert out_ok["sense_approved"] is True

    # Missing cross_reference in decision -> waiting (`decision_cross_reference_unbound`).
    rec_unbound = copy.deepcopy(base_rec)
    build.resolve_cross_references(rec_unbound, readers)
    dec_no_ref = {k: v for k, v in card_dec_aligned.items() if k != "cross_reference"}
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
    out_changed = decisions.apply_decision(rec_changed, card_dec_aligned, changed_readers, {"кафе"})
    assert out_changed["sense_approved"] is False
    assert out_changed["reasons"] == ["decision_cross_reference_changed"]


@pytest.mark.parametrize(
    ("definition", "named"),
    [
        ("Присл. до холо́дний 1–3, 9, 10.", [("холодний", None, [1, 2, 3, 9, 10])]),
        ("Зменш.-пестл. до магази́н 1 — 3.", [("магазин", None, [1, 2, 3])]),
        ("Те саме, що коли́1 (у 2 знач.).", [("коли", "1", [2])]),
        ("Те саме, що коли́1", [("коли", "1", None)]),
        ("Вищ. ст. до далеко 1), 3), 4).", [("далеко", None, [1, 3, 4])]),
        ("Пестл. до ба́ба 1 1, 2 .", [("баба", "1", [1, 2])]),
        ("Те саме, що коли́1 1.", [("коли", "1", [1])]),
        ("Те саме, що хто¹ 5.", [("хто", "¹", [5])]),
        ("Прикм. до захід I; прот. східний.", [("захід", "I", None)]),
        ("Присл. до близьки́й 6; вищ. ст. бли́жче.", [("близький", None, [6])]),
        ("Збірн. до два.", [("два", None, None)]),
        ("Те саме, що сіть 1; мережа (у 1 знач.).", [("сіть", None, [1]), ("мережа", None, [1])]),
        ("Прикм. до помара́нча і помара́нч.", [("помаранча", None, None), ("помаранч", None, None)]),
        ("Поїзд (у 1 знач.).", [("поїзд", None, [1])]),
        ("Місцевість (у 1 знач.), місце (у 2, 3 знач.).", [("місцевість", None, [1]), ("місце", None, [2, 3])]),
        ("Те саме, що кі́гті (див. кі́готь 2).", [("кіготь", None, [2])]),
        # No pointer: a whole phrase, and a definition that only mentions a numbered meaning.
        ("Те саме, що Так [би] мо́вити (див. мо́вити).", []),
        ("Пов'язаний з відчуттям холоду (у 1 знач.), з уявленням про холод.", []),
    ],
)
def test_a_pointer_names_every_word_and_number_that_it_prints(definition: str, named: list[Any]) -> None:
    """Defect class: of «1–3, 9, 10» only the first number is read, a homonym number counts as a meaning,
    or a second word is dropped."""
    words_named = build.named_references(definition, "noun")[0]
    assert [(w["target"], w["homonym"], w["numbers"]) for w in words_named] == named


_COLD = (
    "ХОЛО́ДНИЙ, а, е. 1. Який має низьку температуру. 2. Пов'язаний з відчуттям холоду. "
    "3. Який не випромінює тепла. 4. Який погано зберігає тепло."
)


class _PointerReaders(_FakeReaders):
    def __init__(self, **changed: str) -> None:
        articles = {
            "холодний": _COLD,
            "вітер": "ВІ́ТЕР, тру, ч. 1. Рух повітря. // Потік повітря. 2. Те саме, що проти́га.",
            "протяг": "ПРО́ТЯГ, у, ч. 1. Струмінь повітря. 2. Тривалість.",
            "протига": "ПРОТИ́ГА, и, ж. 1. Те саме, що про́тяг. 2. Те саме, що ві́тер.",
            **changed,
        }
        super().__init__(
            passages={},
            forms_by_entry={},
            dict_articles={
                key: [_sum20_article(20 + n, key.upper(), text)] for n, (key, text) in enumerate(articles.items())
            },
        )


def _pointer(definition: str, pos: str = "noun", **changed: str) -> dict[str, Any]:
    reference = build.resolve_cross_reference(definition, pos, "слово", _PointerReaders(**changed))
    assert reference is not None
    return reference


def test_a_pointer_carries_every_named_meaning_and_says_what_it_cannot_show() -> None:
    """Defect class: a pointer with several or no numbers shows meaning 1 in silence, or a gap has no reason."""

    def numbers(ref: dict[str, Any]) -> list[tuple[str, int]]:
        return [(m["target"], m["sense_number"]) for m in ref["meanings"]]

    some = _pointer("Присл. до холо́дний 1–3.", "adv")
    assert numbers(some) == [("холодний", 1), ("холодний", 2), ("холодний", 3)]
    assert some["choice"] == "not_chosen" and "not_shown" not in some
    for meaning in some["meanings"]:
        assert meaning["definition_sha256"] == sources.text_sha256(meaning["definition"])
        start, end = map(int, re.findall(r"\[(\d+):(\d+)\]", meaning["definition_locator"])[0])
        assert _COLD[start:end] == meaning["definition"]
    everything = _pointer("Присл. до холо́дний.", "adv")
    assert [number for _, number in numbers(everything)] == [1, 2, 3, 4]
    assert _pointer("Присл. до холо́дний 2.", "adv")["choice"] == "only"

    # A number that the article does not have shows nothing in place of it, not meaning 1.
    absent = _pointer("Присл. до холо́дний 1, 9.", "adv")
    assert absent["status"] == "missing" and absent["meanings"] == []
    assert absent["not_shown"] == [
        {"target": "холодний", "sense_number": 1, "reason": "another_number_missing"},
        {"target": "холодний", "sense_number": 9, "reason": "number_not_in_article"},
    ]

    # A meaning that only points on gives what it names, with the word between; a circle stops with a reason.
    draught = _pointer("Те саме, що проти́га.")
    assert [(m["via_number"], m["target"], m["sense_number"], m["shades"]) for m in draught["meanings"]] == [
        (1, "протяг", 1, 0),
        (1, "протяг", 2, 0),
        (2, "вітер", 1, 1),
    ]
    assert {m["via"] for m in draught["meanings"]} == {"протига"}
    assert [(item["target"], item["reason"]) for item in draught["not_shown"]] == [("протига", "points_back")]

    # «Про́тяг (у 2 знач.).» in the other article points on too, and is not shown as if it explained.
    onward = _pointer("Те саме, що ві́тер 1.", вітер="ВІ́ТЕР, тру, ч. 1. Про́тяг (у 2 знач.).")
    assert [(m["via"], m["target"], m["definition"]) for m in onward["meanings"]] == [
        ("вітер", "протяг", "Тривалість.")
    ]
    # «чотири» → «четвірка 2» → «чотири»: the word of the card never explains itself.
    circle = _pointer(
        "Те саме, що ві́тер 1.", вітер="ВІ́ТЕР, тру, ч. 1. Те саме, що сло́во.", слово="СЛО́ВО, а, с. 1. Мова."
    )
    assert circle["status"] == "missing" and circle["not_shown"][0]["reason"] == "points_back"

    # Words that have no number after «;» and words of a phrase are named with the reason.
    assert _pointer("Те саме, що про́тяг 2; часом.")["not_shown"] == [
        {"target": "часом", "reason": "explains_without_number"}
    ]
    phrase = _pointer("Те саме, що холо́дний ві́тер.")
    assert phrase["status"] == "missing" and phrase["not_shown"][0]["reason"] == "phrase_without_article"
    second = _pointer("Те саме, що про́тяг і холо́дний ві́тер.")
    assert numbers(second) == [("протяг", 1), ("протяг", 2)]
    assert second["not_shown"] == [{"target": "холодний", "reason": "phrase_without_article"}]
    # A word of another part of speech is not what the pointer names, even if it has the number.
    two = _PointerReaders()
    two._dict_articles["мати"] = [
        _sum20_article(70, "МАТИ", "МА́ТИ, тері, ж. 1. Жінка, яка має дітей."),
        _sum20_article(71, "МАТИ", "МА́ТИ, ма́ю, ма́єш, недок. 1. Володіти чимось. 2. Вважати за когось."),
    ]
    noun = build.resolve_cross_reference("Те саме, що ма́ти 2.", "noun", "слово", two)
    assert noun is not None and noun["meanings"] == []
    assert noun["not_shown"] == [{"target": "мати", "sense_number": 2, "reason": "number_not_in_article"}]
    verb = build.resolve_cross_reference("Те саме, що ма́ти 2.", "verb", "слово", two)
    assert verb is not None and [m["definition"] for m in verb["meanings"]] == ["Вважати за когось."]
    two._dict_articles["мати"].append(_sum20_article(72, "МАТИ", "МА́ТИ, тері, ж. 1. Матриця."))
    unnamed = build.resolve_cross_reference("Те саме, що ма́ти.", "noun", "слово", two)
    assert unnamed is not None and unnamed["meanings"] == []
    assert unnamed["not_shown"] == [{"target": "мати", "reason": "homonym_not_named"}]
    # A diminutive keeps the part of speech, so «старенький» finds the adjective.
    assert build.named_references("Пестл. до стари́й 1–3.", "adj")[0][0]["preferred_pos"] == "adj"
    # The article prints no homonym number: its meanings stay, each with the doubt.
    assert [m["homonym_not_printed"] for m in _pointer("Те саме, що про́тяг I.")["meanings"]] == ["I", "I"]


def test_an_aspect_verdict_needs_every_pointed_to_meaning() -> None:
    """Defect class: of several meanings behind «Док. до …» the first alone decides the aspect of the sense."""
    verdicts = {"Почати рух.": "perfective", "Рухатися.": "imperfective"}

    def aspect(*definitions: str) -> str:
        reference = {"status": "resolved", "meanings": [{"definition": d} for d in definitions]}
        sense = {"definition": "Док. до рушати 1, 2.", "cross_reference": reference}

        def analyses(word: str) -> list[dict[str, Any]]:
            known = {"почати": "perf", "рухатися": "imperf", "рушати": "imperf"}
            return [{"pos": "verb", "tags": f"verb:{known[word]}:inf"}] if word in known else []

        return dictionary.classify_perfective_sense(sense, analyses=analyses)

    for definition, verdict in verdicts.items():
        assert aspect(definition) == aspect(definition, definition) == verdict
    assert aspect("Почати рух.", "Рухатися.") == aspect("Рухатися.", "Почати рух.") == "unresolved"


def test_the_readers_choice_among_pointed_to_meanings_is_kept_and_checked() -> None:
    """Defect class: the program chooses a meaning, one reader's choice counts as two, or a choice outlives its list."""
    resolved = _pointer("Присл. до холо́дний 1–3.", "adv")
    second = resolved["meanings"][1]
    plain = {"locator": second["definition_locator"], "definition_sha256": second["definition_sha256"]}
    signed = {**plain, "meanings_sha256": resolved["meanings_sha256"]}
    review = decisions._reviewed_reference
    stored, reason = review(resolved, signed, signed)
    assert reason is None and stored is not None
    assert (stored["sense_number"], stored["meanings_sha256"]) == (2, resolved["meanings_sha256"])
    for pick, rev in ((plain, signed), (signed, plain), (signed, None), (plain, None)):
        one_sided, reason = review(resolved, pick, rev)
        assert reason is None and one_sided is not None and "meanings_sha256" not in one_sided
    # Blank text is no signature.
    blank = {**plain, "meanings_sha256": "  "}
    for pick, rev in ((signed, blank), (blank, signed), (blank, blank)):
        stored_blank, reason = review(resolved, pick, rev)
        assert reason is None and stored_blank is not None and "meanings_sha256" not in stored_blank
    third = resolved["meanings"][2]
    other = {"locator": third["definition_locator"], "definition_sha256": third["definition_sha256"]}
    assert review(resolved, signed, other) == (None, "review_cross_reference_mismatch")
    assert review(resolved, {**signed, "meanings_sha256": "0" * 64}, None) == (None, "pick_cross_reference_mismatch")

    def approve(reference: dict[str, Any] | None, definition: str, pos: str = "adv", **extra: Any) -> tuple[Any, Any]:
        record = copy.deepcopy(next(r for r in _committed_records() if r["publication"]["status"] == "ready"))
        record.update(headword="слово", senses=[{"sense_id": "s1", "number": 1, "definition": definition, **extra}])
        record["grammar"]["pos"] = pos
        readers = _PointerReaders()
        build.resolve_cross_references(record, readers)
        decision = {
            "entry": record["identity"]["vesum_entry_ids"][0],
            "sense_id": "s1",
            "definition_sha256": sources.text_sha256(definition),
            "meaning_form_link_sha256": examples.meaning_form_link(record["identity"]),
            "picked_by": {"model": "gemini-4-neon-high", "task": "p1"},
            "approved_by": {"model": "gpt-6.2-sol", "task": "r1"},
            "examples": [],
            **({"cross_reference": reference} if reference is not None else {}),
        }
        return decisions.apply_decision(record, decision, readers, {"слово"}), record["senses"][0]["cross_reference"]

    cold = "Присл. до холо́дний 1–3."
    verdict, reference = approve(stored, cold)
    assert verdict["sense_approved"] is True
    assert (reference["choice"], reference["chosen"]) == ("chosen", second["definition_locator"])
    # The sense is refused after all (no example for a borrowed sense): the choice does not stay on the card.
    verdict, reference = approve(stored, cold, candidate_only=True)
    assert verdict["sense_approved"] is False and reference["choice"] == "not_chosen" and "chosen" not in reference
    # A stored decision of before names one of the meanings: it stays, and the card shows all as not chosen.
    old = {key: value for key, value in stored.items() if key != "meanings_sha256"}
    verdict, reference = approve(old, cold)
    assert verdict["sense_approved"] is True and reference["choice"] == "not_chosen" and "chosen" not in reference
    # The list changed after the choice, or the named meaning is not among the meanings.
    assert approve(stored, "Присл. до холо́дний 1, 2.")[0]["reasons"] == ["decision_cross_reference_changed"]
    assert approve(old, "Присл. до холо́дний 1, 3.")[0]["reasons"] == ["decision_cross_reference_changed"]
    assert approve(old, "Присл. до холо́дний 2, 9.")[0]["reasons"] == ["sense_reference_missing"]
    # «Про́тяг (у 1 знач.).» is a meaning by itself: a decision of before without a reference stays valid.
    verdict, reference = approve(None, "Про́тяг (у 1 знач.).", "noun")
    assert verdict["sense_approved"] is True and reference["meanings"][0]["target"] == "протяг"
    assert approve(None, cold)[0]["reasons"] == ["decision_cross_reference_unbound"]


@pytest.mark.parametrize(
    ("number", "reason"),
    [(1, "cross_reference_target_not_reviewed"), (9, "cross_reference_target_missing")],
)
def test_a_new_decision_on_a_numbered_synonym_names_its_meaning(tmp_path: Path, number: int, reason: str) -> None:
    """Defect class: `decide` stores «Про́тяг (у N знач.).» without the meaning that the page will show, or although
    that meaning does not exist."""
    definition = f"Про́тяг (у {number} знач.)."
    article = _sum20_article(10, "КАФЕ", f"КАФЕ́, невідм., с. 1. {definition}")
    readers = _PointerReaders()
    readers._dict_articles["кафе"] = [article]
    row = {"card_id": "wc_000000000010", "word": "кафе", "entry": 200, "pos": "noun", "kind": "word", "lesson": 1}
    pick = {
        "entry": 200,
        "word": "кафе",
        "sense_id": "s1",
        "definition_sha256": sources.text_sha256(definition),
        "meaning_form_link_sha256": _fake_link(200, article),
        "examples": [],
    }
    picks, review = tmp_path / "picks.json", tmp_path / "review.json"
    picks.write_text(json.dumps({"picked_by": {"model": "gemini-4-neon-high", "task": "p1"}, "rows": [pick]}))
    approved = {"entry": 200, "sense": "approve", "sense_id": "s1", "examples": []}
    review.write_text(json.dumps({"approved_by": {"model": "gpt-6.2-sol", "task": "r1"}, "rows": [approved]}))
    doc, skipped = decisions.decide(
        picks,
        review,
        tmp_path / "out.json",
        readers,
        {"rows": [row]},
        picked_by_override={"model": "gemini-4-neon-high"},
        approved_by_override={"model": "gpt-6.2-sol"},
        picks_sha256=hashlib.sha256(picks.read_bytes()).hexdigest(),
    )
    assert doc["cards"] == {} and [s["reason"] for s in skipped] == [reason]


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
        "literature_example_limit",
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
        "decision_meaning_form_link_changed",
        "decision_duplicate_card",
        "decision_entry_mismatch",
        "decision_example_digest_mismatch",
        "decision_passage_changed",
        "decision_passage_malformed",
        "decision_passage_missing",
        "decision_review_not_independent",
        "decision_sense_aspect_mismatch",
        "decision_sense_missing",
        "decision_government_reopened",
        "decision_government_changed",
        "example_admission_failed",
        "example_card_not_ready",
        "example_unavailable",
        "held:aspect_pair_unreviewed",
        "held:perfective_sense_missing",
        "held:dictionary_definition_damaged",
        "held:dictionary_head_stress_mismatch",
        "held:redirect_chain",
        "held:redirect_dictionary_definition_damaged",
        "held:redirect_dictionary_entry_missing",
        "held:redirect_dictionary_head_stress_mismatch",
        "held:redirect_dictionary_homonym_unbound",
        "held:redirect_dictionary_partition_unresolved",
        "held:redirect_dictionary_pos_mismatch",
        "held:redirect_plural_headword_definition",
        "sense_not_chosen",
        "sense_reference_missing",
        "refusal:synthetic_refusal",
        "error:RuntimeError:boom",
    )
    all_codes = [
        *(c if c.startswith("example_") else f"example_{c}" for c in admit_codes),
        *decision_and_build_codes,
    ]
    unknown_fallback = preview.reason_text("brand_new_unmapped_reason")
    for code in all_codes:
        text = preview.reason_text(code)
        assert text != code, f"Code fell through unmapped: {code}"
        assert text != unknown_fallback, f"Code fell back to generic text: {code}"
        assert code.split(":")[0] not in text, f"Raw code leaked: {code} -> {text}"
        assert any("а" <= ch.lower() <= "я" or ch.lower() in "іїєґ" for ch in text), (code, text)

    # Every merged compiler/paradigm cell reason and noninfl POS label has explicit Ukrainian text.
    for cell_code in ("dictionary_stress_conflict", "cross_lemma_ulif_form", "abbreviation_stress_unmarked"):
        assert cell_code in preview.CELL_REASONS and _is_ukrainian_text(preview.CELL_REASONS[cell_code])
    assert "noninfl" in preview.POS_LABELS_UK and _is_ukrainian_text(preview.POS_LABELS_UK["noninfl"])

    # Even an unknown future code falls back to plain Ukrainian, never the raw English code.
    unknown_text = preview.reason_text("brand_new_unmapped_reason")
    assert unknown_text != "brand_new_unmapped_reason"
    assert "brand_new" not in unknown_text
    assert _is_ukrainian_text(unknown_text)

    # Unmapped cell reasons also fall back to Ukrainian in render_cell.
    cell_html = preview.render_cell(
        {"form_state": "unresolved:future_cell_reason", "obligation": "required", "forms": []}
    )
    cell_doc = _parse_html(cell_html)
    assert "future_cell_reason" not in cell_doc.visible_text()
    assert "future_cell_reason" not in cell_html
    small_el = cell_doc.find(tag="small")
    assert small_el is not None
    assert _is_ukrainian_text(small_el.visible_text())


@pytest.mark.usefixtures("published_order")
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


@pytest.mark.usefixtures("published_order")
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
                "word": "хотіти",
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
                "word": "ні",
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
            {
                "card_id": "wc_bindunkm0008",
                "word": "час",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 7,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
            {
                "card_id": "wc_bindmisu0009",
                "word": "вода",
                "pos": "noun",
                "entry": 63001,
                "kind": "word",
                "lesson": 7,
                "word_id": None,
                "reason": None,
            },
            {
                "card_id": "wc_bindpart0010",
                "word": "дім",
                "pos": "noun",
                "entry": 98001,
                "kind": "word",
                "lesson": 7,
                "word_id": None,
                "reason": None,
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
                        "entry": 236001,
                        "ulif": [],
                        "partition": "НІ¹",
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
                    "wc_bindunkm0008": {
                        "entry": 176043,
                        "ulif": [],
                        "partition": None,
                        "decided_by": [
                            {"model": "gpt-99-fake", "family": "anthropic", "task": "spoof-2"},
                            {"model": "gpt-6.2-sol", "family": "openai", "task": "task-2"},
                        ],
                    },
                    "wc_bindmisu0009": {
                        "entry": 63001,
                        "ulif": [{"ulif_entry_id": 999999, "sense_gloss": ""}],
                        "partition": None,
                        "decided_by": ["gemini-4-neon-high task-1", "gpt-6.2-sol task-2"],
                    },
                    "wc_bindpart0010": {
                        "entry": 98001,
                        "ulif": [],
                        "partition": "II",
                        "decided_by": ["gemini-4-neon-high task-1", "gpt-6.2-sol task-2"],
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
            236001: [{"form": "ні", "lemma": "ні", "tags": "part"}],
            98001: [{"form": "дім", "lemma": "дім", "tags": "noun:inanim:m:v_naz"}],
            63001: [{"form": "вода", "lemma": "вода", "tags": "noun:inanim:f:v_naz"}],
            176043: [{"form": "час", "lemma": "час", "tags": "noun:inanim:m:v_naz"}],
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
    assert summary["decisions"]["bindings"] == 10
    assert set(seen_calls) == {
        "wc_bindgood0001",
        "wc_bindpart0002",
        "wc_bindstul0006",
        "wc_bindmisu0009",
        "wc_bindpart0010",
    }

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
    assert "binding_review_not_independent" in waiting_out["wc_bindunkm0008"]["reasons"]
    assert "binding_partition_missing:НІ¹" in waiting_out["wc_bindbadp0004"]["reasons"]
    assert "binding_partition_missing:II" in waiting_out["wc_bindpart0010"]["reasons"]
    assert "binding_vesum_entry_missing" in waiting_out["wc_bindnove0005"]["reasons"]
    assert "binding_ulif_digest_mismatch" in waiting_out["wc_bindstul0006"]["reasons"]
    assert "binding_ulif_entry_missing" in waiting_out["wc_bindmisu0009"]["reasons"]
    assert "binding_dictionary_digest_mismatch" in waiting_out["wc_bindstdi0007"]["reasons"]
    assert not any(r.startswith("binding_") for r in waiting_out["wc_bindgood0001"]["reasons"])
    assert not any(r.startswith("binding_") for r in waiting_out["wc_bindpart0002"]["reasons"])

    # Every failing binding waits on the browse page with plain Ukrainian text and zero raw reason codes.
    doc = _parse_html((out_dir / "index.html").read_text())
    for cid in ("wc_bindbadp0004", "wc_bindpart0010", "wc_bindmisu0009", "wc_bindunkm0008"):
        card_node = doc.find(tag="article", elem_id=cid)
        assert card_node is not None
        assert card_node.attrs.get("data-state") == "waiting"
        banner = card_node.find(cls="wc-banner")
        assert banner is not None
        assert _is_ukrainian_text(banner.visible_text())
        card_visible = card_node.visible_text()
        assert "binding_partition_missing" not in card_visible
        assert "binding_ulif_entry_missing" not in card_visible
        assert "binding_review_not_independent" not in card_visible


def test_word_list_links_inflected_forms_adds_missing_headwords_and_resolves_vesum_entries(tmp_path: Path) -> None:
    """Defect class: inflected forms stay separate cards instead of `form_of`, missing headwords are not
    added with the earliest form's lesson, multi-headword forms or own-entry words are wrongly linked,
    or entryless words with one clean VESUM entry (with or without POS correction) stay unresolved."""
    (tmp_path / "registry/atlas/a1").mkdir(parents=True)
    (tmp_path / "registry/atlas/a1-v9").mkdir(parents=True)
    (tmp_path / "registry/atlas/identity").mkdir(parents=True)
    (tmp_path / "curriculum/l2-uk-en/evidence/a1").mkdir(parents=True)
    (tmp_path / words.PLACEMENT).parent.mkdir(parents=True)

    curriculum = {"levels": {"a1-v1": {"modules": [f"mod-{i}" for i in range(1, 56)]}}}
    (tmp_path / "curriculum/l2-uk-en/curriculum.yaml").write_text(yaml.safe_dump(curriculum))
    (tmp_path / words.PLACEMENT).write_text(json.dumps({"modules": {1: [1], 4: [4], 7: [7], 9: [9]}, "first_use": {}}))
    (tmp_path / words.ORDER).write_text("{}")
    (tmp_path / "curriculum/l2-uk-en/evidence/a1/_words.yaml").write_text(
        yaml.safe_dump(
            {
                "level": "a1",
                "words": [
                    {"id": "W-293", "text": "вибачте", "pos": "intj", "kind": "formula"},
                    {"id": "W-294", "text": "Бувай!", "pos": None, "kind": "formula"},
                    {
                        "id": "W-017",
                        "lemma": "той",
                        "pos": "adj",
                        "entry": {"source": "vesum", "entry_id": 387967},
                        "forms": [{"form": "той", "tags": "adj:m:v_naz:pron:dem"}],
                    },
                    {
                        "id": "W-052",
                        "lemma": "та",
                        "pos": "conj",
                        "entry": {"source": "vesum", "entry_id": 380642},
                        "forms": [{"form": "та", "tags": "conj:coord"}],
                    },
                ],
            },
            allow_unicode=True,
        )
    )
    (tmp_path / "registry/atlas/a1/selection.json").write_text(
        json.dumps(
            {
                "records": [
                    {
                        "word_id": "W-017",
                        "text": "той",
                        "pos": "adj",
                        "status": "selected",
                        "card_id": "wc_000000000017",
                        "entry": {"source": "vesum", "entry_id": 387967},
                    },
                    {
                        "word_id": "W-052",
                        "text": "та",
                        "pos": "conj",
                        "status": "selected",
                        "card_id": "wc_000000000052",
                        "entry": {"source": "vesum", "entry_id": 380642},
                    },
                ]
            }
        )
    )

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
            # Form with several headwords in VESUM (`лузі`: `луг` vs `луга`) -> stays unlinked with `form_several_headwords`
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-7/vocabulary.yaml#/2",
                "key": "лузі",
                "mapping": {
                    "kind": "ambiguous",
                    "resolution": "ambiguous",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [700010, 700011],
                },
                "source": {"word": "лузі", "pos": "noun"},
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
            # Single-word `phrase` rows: own VESUM word (`нормально`), slash pair (`в/у`), formula forms (`вибачте`, `Бувай!`)
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-1/vocabulary.yaml#/5",
                "key": "нормально",
                "mapping": {
                    "kind": "phrase",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"word": "нормально", "pos": None},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-1/vocabulary.yaml#/6",
                "key": "в/у",
                "mapping": {
                    "kind": "slash_alternatives",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"word": "в/у", "pos": "prep"},
            },
            # Decided row beating automatic own-lemma resolution (`п'ята` -> ordinal `п'ятий`, not noun heel).
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-9/vocabulary.yaml#/5",
                "key": "п'ята",
                "mapping": {
                    "kind": "phrase",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"word": "п'ята", "pos": None},
            },
            # Word with both its own decision (`другий`) and an added second-use row (`друг`), plus display rename keeping ID.
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-9/vocabulary.yaml#/6",
                "key": "друга",
                "mapping": {
                    "kind": "lemma",
                    "resolution": "resolved",
                    "entry_id": 105869,
                    "pos": "noun",
                    "lemma": "друг",
                    "candidates": [105869],
                },
                "source": {"word": "друга", "pos": "noun"},
            },
            {
                "id": "curriculum/l2-uk-en/a1-v1/mod-9/vocabulary.yaml#/7",
                "key": "з задоволенням",
                "mapping": {
                    "kind": "phrase",
                    "resolution": "unresolved",
                    "entry_id": None,
                    "pos": None,
                    "lemma": None,
                    "candidates": [],
                },
                "source": {"word": "з задоволенням", "pos": "phrase"},
            },
        ],
    }
    (tmp_path / "registry/atlas/a1-v1-inventory.json").write_text(json.dumps(inventory, ensure_ascii=False))
    (tmp_path / words.WORDS_FILE).write_text(
        json.dumps(
            {
                "schema": words.SCHEMA,
                "rows": [
                    {
                        "word": "з задоволенням",
                        "pos": None,
                        "entry": None,
                        "kind": "phrase",
                        "lesson": 9,
                        "word_id": None,
                        "reason": None,
                        "card_id": "wc_000000000099",
                    },
                    {
                        "word": "друга",
                        "pos": "noun",
                        "entry": 105869,
                        "kind": "word",
                        "lesson": 31,
                        "word_id": None,
                        "reason": None,
                        "card_id": "wc_026n2mjexcaz",
                    },
                    {
                        "word": "та",
                        "pos": "conj",
                        "entry": 380642,
                        "kind": "word",
                        "lesson": 1,
                        "word_id": "W-052",
                        "reason": None,
                        "card_id": "wc_000000000088",
                    },
                ],
            },
            ensure_ascii=False,
        )
    )

    readers = _FakeReaders(
        passages={},
        forms_by_entry={
            202885: [{"form": "мій", "lemma": "мій", "pos": "adj", "tags": "adj:m:v_naz:pron:pos"}],
            260373: [{"form": "палець", "lemma": "палець", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
            211829: [{"form": "наголос", "lemma": "наголос", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
            241640: [{"form": "нуль", "lemma": "нуль", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
            241137: [{"form": "нормально", "lemma": "нормально", "pos": "adv", "tags": "adv"}],
            40876: [{"form": "вибачте", "lemma": "вибачити", "pos": "verb", "tags": "verb:perf:impr:p:2"}],
            31043: [{"form": "бувай", "lemma": "бувати", "pos": "verb", "tags": "verb:imperf:impr:s:2"}],
            328660: [{"form": "п'ятий", "lemma": "п'ятий", "pos": "adj", "tags": "adj:m:v_naz:numr"}],
            387967: [{"form": "той", "lemma": "той", "pos": "adj", "tags": "adj:m:v_naz:pron:dem"}],
            105874: [{"form": "другий", "lemma": "другий", "pos": "adj", "tags": "adj:m:v_naz:numr"}],
            105869: [{"form": "друг", "lemma": "друг", "pos": "noun", "tags": "noun:anim:m:v_naz"}],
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
            "лузі": [
                {"entry_id": 700010, "form": "лузі", "lemma": "луг", "pos": "noun", "tags": "noun:inanim:m:v_mis"},
                {"entry_id": 700011, "form": "лузі", "lemma": "луга", "pos": "noun", "tags": "noun:inanim:f:v_dav"},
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
            "нормально": [{"entry_id": 241137, "form": "нормально", "lemma": "нормально", "pos": "adv", "tags": "adv"}],
            "вибачте": [
                {"entry_id": 40876, "form": "вибачте", "lemma": "вибачити", "pos": "verb", "tags": "verb:perf:impr:p:2"}
            ],
            "бувай": [
                {"entry_id": 31043, "form": "бувай", "lemma": "бувати", "pos": "verb", "tags": "verb:imperf:impr:s:2"}
            ],
            "п'ята": [
                {"entry_id": 328515, "form": "п'ята", "lemma": "п'ята", "pos": "noun", "tags": "noun:inanim:f:v_naz"},
                {"entry_id": 328660, "form": "п'ята", "lemma": "п'ятий", "pos": "adj", "tags": "adj:f:v_naz:numr"},
            ],
        },
    )

    doc = words.write_word_list(tmp_path, readers=readers)
    rows_by_word: dict[str, list[dict[str, Any]]] = {}
    for row in doc["rows"]:
        rows_by_word.setdefault(row["word"], []).append(row)
    by_word = {w: items[0] for w, items in rows_by_word.items() if len(items) == 1}

    assert by_word["моя"]["form_of"] == by_word["мій"]["card_id"]
    assert "палець" in by_word
    assert by_word["палець"]["lesson"] == 4
    assert by_word["палець"]["entry"] == 260373
    assert "form_of" not in by_word["палець"]
    assert by_word["пальці"]["form_of"] == by_word["палець"]["card_id"]
    assert by_word["пальця"]["form_of"] == by_word["палець"]["card_id"]

    assert "form_of" not in by_word["батьки"]
    assert by_word["батьки"]["reason"] == "several_dictionary_entries"
    assert "form_of" not in by_word["лузі"]
    assert by_word["лузі"]["reason"] == "form_several_headwords"

    assert by_word["наголос"]["entry"] == 211829 and by_word["наголос"]["pos"] == "noun"
    assert by_word["нуль"]["entry"] == 241640 and by_word["нуль"]["pos"] == "noun"
    assert by_word["канадієць"]["entry"] is None and by_word["канадієць"]["reason"] == "vesum_nonstandard_only"
    assert by_word["омонім"]["entry"] is None and by_word["омонім"]["reason"] == "several_dictionary_entries"
    # Single-word `phrase` rows promote to `word` or `form_of`, while slash pairs (`в/у`) and decided
    # farewells (`Бувай!`) stay waiting phrases.
    assert by_word["нормально"]["kind"] == "word" and by_word["нормально"]["entry"] == 241137
    assert by_word["вибачте"]["kind"] == "word" and by_word["вибачте"]["form_of"] == by_word["вибачити"]["card_id"]
    assert by_word["Бувай!"]["kind"] == "phrase" and by_word["Бувай!"]["entry"] is None
    assert "form_of" not in by_word["Бувай!"] and "бувати" not in rows_by_word
    assert by_word["в/у"]["kind"] == "phrase" and by_word["в/у"]["entry"] is None
    # Decided row beats automatic own-lemma choice (`п'ята` -> ordinal `п'ятий`, not noun `п'ята`).
    assert by_word["п'ята"]["entry"] == 328660 and by_word["п'ята"]["pos"] == "adj"
    assert by_word["п'ята"]["form_of"] == by_word["п'ятий"]["card_id"]
    # Second use of `та` adds a form row linked to `той` while preserving the conjunction's card ID.
    ta_rows = rows_by_word["та"]
    assert len(ta_rows) == 2
    ta_conj = next(r for r in ta_rows if r["pos"] == "conj")
    ta_dem = next(r for r in ta_rows if r["pos"] == "adj")
    assert ta_conj["card_id"] == "wc_000000000052" and "form_of" not in ta_conj
    assert ta_dem["card_id"] not in {ta_conj["card_id"], "wc_000000000088"} and ta_dem["form_of"] == "wc_000000000017"
    # Word with both its own decision (`другий`) and an added second-use row (`друг`):
    # exact-match passes keep the prior noun ID on the noun row and mint a fresh ID for the ordinal.
    druha_rows = rows_by_word["друга"]
    assert len(druha_rows) == 2
    druha_ord = next(r for r in druha_rows if r["pos"] == "adj")
    druha_noun = next(r for r in druha_rows if r["pos"] == "noun")
    assert druha_noun["card_id"] == "wc_026n2mjexcaz"
    assert druha_ord["card_id"] != druha_noun["card_id"]
    assert druha_ord["form_of"] == by_word["другий"]["card_id"]
    assert druha_noun["form_of"] == by_word["друг"]["card_id"]
    # Phrase display rename keeps the prior card ID.
    assert "з задоволенням" not in rows_by_word
    assert by_word["із задоволенням"]["card_id"] == "wc_000000000099"
    assert by_word["із задоволенням"]["kind"] == "phrase" and by_word["із задоволенням"]["entry"] is None
    assert doc["counts"]["linked_forms"] == 8
    assert doc["counts"]["headwords"] == doc["counts"]["total"] - 8

    # Offline check without readers stays byte-identical.
    doc_check = words.write_word_list(tmp_path, check=True)
    assert doc_check == doc


@pytest.mark.usefixtures("published_order")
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

    doc = _parse_html((out_dir / "index.html").read_text())
    articles = doc.find_all(tag="article", cls="wc-entry")
    assert len(articles) == 1
    art = articles[0]
    assert art.attrs.get("id") == "wc_c2wqq0y4tdf3"
    assert {"мій", "моя", "моє"} <= set((art.attrs.get("data-forms") or "").split("|"))
    data_search = art.attrs.get("data-search") or ""
    assert "моя" in data_search and "моє" in data_search
    anchor_ids = {n.attrs["id"] for n in art.find_all() if n.attrs.get("id") and n is not art}
    assert {"wc_formmoya0001", "wc_formmoye0002"} <= anchor_ids
    meta = doc.find(cls="wc-page-meta")
    assert meta is not None
    meta_text = meta.visible_text()
    assert _is_ukrainian_text(meta_text)
    assert re.findall(r"\d+", meta_text) == ["0", "1", "1", "2"]
    art_text = art.visible_text()
    assert "моя" in art_text and "моє" in art_text

    # Filtering by `--word моя` pulls in headword `мій` and counts only the selected form once.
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
    assert sub["linked_forms"] == 1
    assert sub["selected_rows"] == sub["finished"] + sub["linked_forms"] + sub["waiting"] == 2

    # Filtering by `--lessons 3` (whose forms have headword `мій` in lesson 2) pulls in `мій` and drops nothing.
    out_by_lesson = tmp_path / "out_by_lesson"
    compiled_ids.clear()
    sub_lesson = build.build_course(
        tmp_path,
        readers,
        out_by_lesson,
        lessons=build.parse_lesson_spec("3"),
        words_path=words_path,
        compile_fn=fake_compile,
    )
    assert compiled_ids == ["wc_c2wqq0y4tdf3"]
    assert sub_lesson["total"] == 1
    assert sub_lesson["linked_forms"] == 2
    assert sub_lesson["selected_rows"] == sub_lesson["finished"] + sub_lesson["linked_forms"] + sub_lesson["waiting"]
    assert sub_lesson["selected_rows"] == 3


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

    recorder = _RecordingConn(conn)
    reader = sources.SourceReaders.__new__(sources.SourceReaders)
    reader.vesum = recorder

    # Warm the one-time entry-range map, then inspect the exact SQL executed by `entry_forms(10)`.
    reader.entry_forms(20)
    recorder.queries.clear()
    rows_10 = reader.entry_forms(10)
    assert len(recorder.queries) == 1
    entry_sql, entry_params = recorder.queries[0]
    plan = " ".join(str(r) for r in conn.execute(f"EXPLAIN QUERY PLAN {entry_sql}", entry_params))
    assert "USING INTEGER PRIMARY KEY" in plan
    assert "SCAN forms_all" not in plan

    for eid in (10, 20, 30, 999):
        plain = [
            {"id": row[0], "entry_id": row[1], "form": row[2], "lemma": row[3], "pos": row[4], "tags": row[5]}
            for row in conn.execute(
                "SELECT id, entry_id, word_form, lemma, pos, tags FROM forms_all WHERE entry_id=? ORDER BY id",
                (eid,),
            )
        ]
        got = rows_10 if eid == 10 else reader.entry_forms(eid)
        assert got == plain


def test_preview_opens_on_finished_view_and_omits_homonym_number_from_heading() -> None:
    """Defect class: browse page opens on `Усі` instead of `Готові`, or prints the homonym number as
    part of the card `<h2>` heading for `стіл` (`wc_veegp1dr41hd`, `СТІЛ¹`)."""
    committed = _committed_records()
    stil = copy.deepcopy(next(r for r in committed if r["card_id"] == "wc_veegp1dr41hd"))
    other = copy.deepcopy(next(r for r in committed if r["card_id"] != "wc_veegp1dr41hd"))
    assert stil["homonym"] is not None and stil["homonym"]["label"] == "СТІЛ¹"

    html = preview.render_browse_page(
        [stil, other],
        [{"card_id": other["card_id"], "word": other["headword"], "lesson": 1, "reasons": ["sense_not_chosen"]}],
        {"pins": {"sources_generation": "test-gen"}},
        lessons={stil["card_id"]: 15, other["card_id"]: 1},
        finished_ids={stil["card_id"]},
    )

    doc = _parse_html(html)
    buttons = {
        b.attrs["data-filter"]: (b.attrs.get("aria-pressed") or "")
        for b in doc.find_all(tag="button")
        if b.attrs.get("data-filter")
    }
    assert buttons.get("finished") == "true"
    assert buttons.get("all") == "false"
    assert buttons.get("waiting") == "false"
    shown = doc.find(elem_id="wc-shown")
    assert shown is not None
    assert re.findall(r"\d+", shown.visible_text()) == ["1", "2"]

    stil_card = doc.find(tag="article", elem_id="wc_veegp1dr41hd")
    assert stil_card is not None
    h2 = stil_card.find(tag="h2")
    assert h2 is not None
    assert h2.visible_text() == "стіл"


@pytest.mark.usefixtures("published_order")
def test_binding_naming_another_rows_entry_links_like_form_of_or_waits_if_missing(tmp_path: Path) -> None:
    """Defect class: a binding on an inflected row (`хочеш`, `хочу`) naming another row's VESUM entry
    (`хотіти`) compiles duplicate `хотіти` cards instead of linking to `хотіти` like `form_of`, or
    compiles an orphan card instead of waiting when the bound entry's headword (`гривня`) is in no row."""
    committed = _committed_records()
    sample = copy.deepcopy(next(r for r in committed if r["publication"]["status"] == "ready"))

    words_path = tmp_path / "words.json"
    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": "wc_hotity000001",
                "word": "хотіти",
                "pos": "verb",
                "entry": 414329,
                "kind": "word",
                "lesson": 26,
                "word_id": None,
                "reason": None,
            },
            {
                "card_id": "wc_hochesh00002",
                "word": "хочеш",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 26,
                "word_id": None,
                "reason": "form_several_headwords",
            },
            {
                "card_id": "wc_hochu0000003",
                "word": "хочу",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 27,
                "word_id": None,
                "reason": "form_several_headwords",
            },
            {
                "card_id": "wc_hryvni000004",
                "word": "гривні",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 15,
                "word_id": None,
                "reason": "form_several_headwords",
            },
        ],
    }
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))

    readers = _FakeReaders(
        passages={},
        forms_by_entry={
            414329: [
                {"form": "хотіти", "lemma": "хотіти", "tags": "verb:imperf:inf"},
                {"form": "хочеш", "lemma": "хотіти", "tags": "verb:imperf:pres:s:2"},
                {"form": "хочу", "lemma": "хотіти", "tags": "verb:imperf:pres:s:1"},
            ],
            84000: [
                {"form": "гривня", "lemma": "гривня", "tags": "noun:inanim:f:v_naz"},
                {"form": "гривні", "lemma": "гривня", "tags": "noun:inanim:p:v_naz"},
            ],
        },
    )

    decisions_dir = tmp_path / "decisions"
    picks_path = tmp_path / "bind_picks.json"
    review_path = tmp_path / "bind_review.json"
    bind_rows = [
        {"card_id": "wc_hochesh00002", "binding": {"entry": 414329, "ulif": [], "partition": None}},
        {"card_id": "wc_hochu0000003", "binding": {"entry": 414329, "ulif": [], "partition": None}},
        {"card_id": "wc_hryvni000004", "binding": {"entry": 84000, "ulif": [], "partition": None}},
    ]
    picks_bytes = json.dumps({"rows": bind_rows}, ensure_ascii=False).encode()
    picks_path.write_bytes(picks_bytes)
    review_path.write_text(json.dumps({"rows": bind_rows}, ensure_ascii=False))
    dec_doc, dec_skipped = decisions.decide(
        picks_path,
        review_path,
        decisions_dir / "bindings.json",
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high", "task": "t1"},
        approved_by_override={"model": "gpt-6.2-sol", "task": "t2"},
        picks_sha256=hashlib.sha256(picks_bytes).hexdigest(),
    )
    assert dec_skipped == []
    assert set(dec_doc["bindings"]) == {"wc_hochesh00002", "wc_hochu0000003", "wc_hryvni000004"}

    compiled_ids: list[str] = []

    def fake_compile(selection: dict[str, Any], *_args: Any) -> dict[str, Any]:
        compiled_ids.append(selection["card_id"])
        rec = copy.deepcopy(sample)
        rec["card_id"] = selection["card_id"]
        rec["headword"] = selection["text"]
        rec["identity"]["vesum_entry_ids"] = [selection["entry"]["entry_id"]]
        return rec

    out_dir = tmp_path / "out_bound_forms"
    summary = build.build_course(
        tmp_path,
        readers,
        out_dir,
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
    )
    # Only one `хотіти` card compiled; `хочеш` and `хочу` are linked forms, `гривні` waits (no `гривня` row).
    assert compiled_ids == ["wc_hotity000001"]
    assert summary["total"] == 2
    assert summary["compiled"] == 1
    assert summary["linked_forms"] == 2
    assert summary["selected_rows"] == summary["finished"] + summary["linked_forms"] + summary["waiting"] == 4

    waiting_by_id = {
        row["card_id"]: row
        for row in (json.loads(line) for line in (out_dir / "waiting.jsonl").read_text().split("\n") if line)
    }
    assert "wc_hochesh00002" not in waiting_by_id
    assert "wc_hochu0000003" not in waiting_by_id
    assert waiting_by_id["wc_hryvni000004"]["reasons"] == ["binding_headword_missing"]

    doc = _parse_html((out_dir / "index.html").read_text())
    hotity = doc.find(tag="article", elem_id="wc_hotity000001")
    assert hotity is not None
    assert {"хотіти", "хочеш", "хочу"} <= set((hotity.attrs.get("data-forms") or "").split("|"))
    anchor_ids = {n.attrs["id"] for n in hotity.find_all() if n.attrs.get("id") and n is not hotity}
    assert {"wc_hochesh00002", "wc_hochu0000003"} <= anchor_ids

    hryvni = doc.find(tag="article", elem_id="wc_hryvni000004")
    assert hryvni is not None
    assert hryvni.attrs.get("data-state") == "waiting"
    banner = hryvni.find(cls="wc-banner")
    assert banner is not None
    assert _is_ukrainian_text(banner.visible_text())
    assert "binding_headword_missing" not in hryvni.visible_text()

    # Filtering by `--word хочеш` pulls in `хотіти` and counts only the selected linked form once.
    out_by_word = tmp_path / "out_by_bound_form"
    sub = build.build_course(
        tmp_path,
        readers,
        out_by_word,
        words=["хочеш"],
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
    )
    assert sub["total"] == 1
    assert sub["linked_forms"] == 1
    assert sub["selected_rows"] == sub["finished"] + sub["linked_forms"] + sub["waiting"] == 2

    # Filtering by `--lessons 27` (`хочу` bound to `хотіти` in lesson 26) pulls in `хотіти` too.
    out_by_lesson = tmp_path / "out_by_bound_lesson"
    compiled_ids.clear()
    sub_lesson = build.build_course(
        tmp_path,
        readers,
        out_by_lesson,
        lessons=build.parse_lesson_spec("27"),
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
    )
    assert compiled_ids == ["wc_hotity000001"]
    assert sub_lesson["total"] == 1
    assert sub_lesson["linked_forms"] == 1
    assert sub_lesson["selected_rows"] == sub_lesson["finished"] + sub_lesson["linked_forms"] + sub_lesson["waiting"]
    assert sub_lesson["selected_rows"] == 2


@pytest.mark.usefixtures("published_order")
@pytest.mark.parametrize(
    ("order", "bindings", "expected"),
    [
        (("first", "own"), {"first": 359284, "own": 359284}, {"own": ["first"]}),
        (("own", "first"), {"first": 359284, "own": 359284}, {"own": ["first"]}),
        (("first", "own"), {"first": 359284}, {"own": ["first"]}),
        # Each row bound to the entry of the other: both stay cards of their own.
        (("first", "own"), {"first": 359284, "own": 359285}, {"first": [], "own": []}),
        # No row has the entry as its own: the first bound row is its card.
        (("open_a", "open_b"), {"open_a": 359284, "open_b": 359284}, {"open_a": ["open_b"]}),
    ],
)
def test_bound_row_never_displaces_the_row_whose_own_entry_it_names(
    tmp_path: Path, order: tuple[str, ...], bindings: dict[str, int], expected: dict[str, list[str]]
) -> None:
    """Defect class: a row bound to another row's VESUM entry (`сім'я` 359285 -> 359284) stands earlier in the
    word list, takes the place of the row whose own entry it is, and the finished card of that row is lost."""
    sample = next(r for r in _committed_records() if r["publication"]["status"] == "ready")
    own_entries = {"first": 359285, "own": 359284, "open_a": None, "open_b": None}
    ids = {
        "first": "wc_8bkxfzzfcmjn",
        "own": "wc_jz7kgbr5tpbx",
        "open_a": "wc_simja0000003",
        "open_b": "wc_simja0000004",
    }
    names = {cid: name for name, cid in ids.items()}
    rows = [
        {"card_id": ids[n], "word": "сім'я", "pos": "noun", "entry": own_entries[n], "kind": "word", "lesson": 3}
        for n in order
    ]
    words_path = tmp_path / "words.json"
    words_path.write_text(json.dumps({"schema": "a1-v9-words.v1", "rows": rows}, ensure_ascii=False))
    decided_by = [
        {"model": "gemini-4-neon-high", "family": "google", "task": "t1"},
        {"model": "gpt-6.2-sol", "family": "openai", "task": "t2"},
    ]
    decisions_dir = tmp_path / "decisions"
    decisions_dir.mkdir()
    bound = {ids[n]: {"entry": e, "ulif": [], "partition": None, "decided_by": decided_by} for n, e in bindings.items()}
    (decisions_dir / "b.json").write_text(json.dumps({"schema": decisions.SCHEMA, "cards": {}, "bindings": bound}))
    forms = [{"form": "сім'я", "lemma": "сім'я", "tags": "noun:inanim:f:v_naz"}]
    compiled: dict[str, int] = {}

    def fake_compile(selection: dict[str, Any], *_args: Any) -> dict[str, Any]:
        compiled[names[selection["card_id"]]] = selection["entry"]["entry_id"]
        rec = copy.deepcopy(sample)
        rec.update(card_id=selection["card_id"], headword=selection["text"])
        rec["identity"]["vesum_entry_ids"] = [selection["entry"]["entry_id"]]
        return rec

    out_dir = tmp_path / "out"
    summary = build.build_course(
        tmp_path,
        _FakeReaders(passages={}, forms_by_entry={359284: forms, 359285: forms}),
        out_dir,
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
    )
    assert compiled == {n: bindings.get(n, own_entries[n]) for n in expected}
    assert summary["linked_forms"] == sum(len(linked) for linked in expected.values())
    page = _parse_html((out_dir / "index.html").read_text())
    for head, linked in expected.items():
        article = page.find(tag="article", elem_id=ids[head])
        assert article is not None
        assert {n.attrs.get("id") for n in article.find_all()} >= {ids[name] for name in linked}


ORGAN_ULIF = {
    "о́рган": {"id": 148982, "headword": "о́рган", "gloss": "(частина організму)", "sha256": "1" * 64, "status": "ok"},
    "орга́н": {"id": 148983, "headword": "орга́н", "gloss": "(музичний інструмент)", "sha256": "2" * 64, "status": "ok"},
}


@pytest.mark.usefixtures("published_order")
@pytest.mark.parametrize("order", [("о́рган", "орга́н"), ("орга́н", "о́рган")])
@pytest.mark.parametrize(
    ("bound", "ulif", "expected", "refused"),
    [
        ({}, ORGAN_ULIF, {"о́рган": 148982, "орга́н": 148983}, {}),
        ({"о́рган": "о́рган"}, ORGAN_ULIF, {"о́рган": 148982, "орга́н": 148983}, {}),
        ({"о́рган": "о́рган", "орга́н": "орга́н"}, ORGAN_ULIF, {"о́рган": 148982, "орга́н": 148983}, {}),
        # The binding names the entry of the other word, or ULIF does not have the word of the row.
        ({"орга́н": "о́рган"}, ORGAN_ULIF, {"о́рган": 148982}, {"орга́н": "row_stress_not_of_bound_ulif_entry"}),
        ({}, {"о́рган": ORGAN_ULIF["о́рган"]}, {"о́рган": 148982}, {"орга́н": "row_stress_not_in_ulif"}),
    ],
)
def test_two_words_with_one_vesum_entry_stay_two_cards(
    tmp_path: Path,
    order: tuple[str, ...],
    bound: dict[str, str],
    ulif: dict[str, dict[str, Any]],
    expected: dict[str, int],
    refused: dict[str, str],
) -> None:
    """Defect class: `о́рган` and `орга́н` have one VESUM entry (255511), so the second row becomes a form of the
    first, or a card takes the stress of the other word."""
    sample = next(r for r in _committed_records() if r["publication"]["status"] == "ready")
    ids = {"о́рган": "wc_fmhppmhr5c1t", "орга́н": "wc_10mgt14195re"}
    names = {cid: name for name, cid in ids.items()}
    row = {"word": "орган", "pos": "noun", "entry": 255511, "kind": "word", "lesson": 3}
    words_path = tmp_path / "words.json"
    words_path.write_text(json.dumps({"rows": [{**row, "card_id": ids[n], "stressed": n} for n in order]}))
    decided_by = [
        {"model": "gemini-4-neon-high", "family": "google", "task": "t1"},
        {"model": "gpt-6.2-sol", "family": "openai", "task": "t2"},
    ]
    decisions_dir = tmp_path / "decisions"
    decisions_dir.mkdir()
    bindings = {}
    for name, target in bound.items():
        entry = ORGAN_ULIF[target]
        pick = {"ulif_entry_id": entry["id"], "sense_gloss": entry["gloss"], "headword": target}
        bindings[ids[name]] = {"entry": 255511, "ulif": [pick], "partition": None, "decided_by": decided_by}
    (decisions_dir / "b.json").write_text(json.dumps({"schema": decisions.SCHEMA, "cards": {}, "bindings": bindings}))
    compiled: dict[str, int] = {}

    def fake_compile(selection: dict[str, Any], *args: Any) -> dict[str, Any]:
        compiled[names[selection["card_id"]]] = args[3][selection["word_id"]]["ulif_entry_id"]
        rec = copy.deepcopy(sample)
        rec.update(card_id=selection["card_id"], headword=selection["text"])
        return rec

    forms = [{"form": "орган", "lemma": "орган", "tags": "noun:inanim:m:v_naz:xp1"}]
    readers = _FakeReaders({}, {255511: forms}, ulif_by_lemma={"орган": list(ulif.values())})
    out_dir = tmp_path / "out"
    summary = build.build_course(
        tmp_path, readers, out_dir, words_path=words_path, decisions_dir=decisions_dir, compile_fn=fake_compile
    )
    assert compiled == expected
    assert summary["linked_forms"] == 0
    waiting = {w["card_id"]: w["reasons"] for w in map(json.loads, (out_dir / "waiting.jsonl").open())}
    assert {n: waiting[ids[n]] for n in refused} == {n: [f"refusal:{code}:{n}"] for n, code in refused.items()}


@pytest.mark.usefixtures("published_order")
def test_decide_writes_verified_bindings_and_build_compiles_bound_second_homonym(tmp_path: Path) -> None:
    """Defect class: `decide` never writes `bindings` or reads senses from the default unbound article,
    so a sense of a bound second homonym is refused, answer-file `decided_by` leaks into `bindings`,
    or a later sense-only `decide` run ignores an existing binding in the decisions directory."""
    zamok_article = "ЗА́МОК¹, мку, ч. 1. Укріплена будівля. ЗАМО́К², мка́, ч. 1. Пристрій для замикання дверей ключем."
    zamok2_def = "Пристрій для замикання дверей ключем."
    zamok2_sha = sources.text_sha256(zamok2_def)
    zamok_sha = sources.text_sha256(zamok_article)

    class _HomonymReaders(_FakeReaders):
        def lemma_entries(self, lemma: str, pos: str) -> list[int]:
            return [128973] if (lemma, pos) == ("замок", "noun") else []

        def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if entry_id == 76793:
                return [
                    {"id": 1, "form": "замок", "stressed": "замо́к", "tags": ["s", "v_naz"], "variant": 1},
                    {"id": 2, "form": "замка", "stressed": "замка́", "tags": ["s", "v_rod"], "variant": 1},
                    {"id": 3, "form": "замки", "stressed": "замки́", "tags": ["p", "v_naz"], "variant": 1},
                ]
            return []

        def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
            # Unbound `замок` is an ambiguous homograph (за́мок vs замо́к); bound ULIF 76793 supplies `замо́к`.
            if form == "замок":
                return {"state": "unresolved", "reason": "ambiguous_homograph", "readings": []}
            stressed = {"замка": "замка́", "замки": "замки́"}.get(form)
            if stressed is None:
                return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}
            return {
                "state": "marked",
                "reason": None,
                "readings": [{"reading": stressed, "evidence": ["ulif_forms:1"]}],
            }

    readers = _HomonymReaders(
        passages={},
        forms_by_entry={
            128973: [
                {
                    "id": 10,
                    "entry_id": 128973,
                    "form": "замок",
                    "lemma": "замок",
                    "pos": "noun",
                    "tags": "noun:inanim:m:v_naz",
                },
                {
                    "id": 11,
                    "entry_id": 128973,
                    "form": "замка",
                    "lemma": "замок",
                    "pos": "noun",
                    "tags": "noun:inanim:m:v_rod",
                },
                {
                    "id": 12,
                    "entry_id": 128973,
                    "form": "замки",
                    "lemma": "замок",
                    "pos": "noun",
                    "tags": "noun:inanim:p:v_naz",
                },
            ],
        },
        ulif_by_lemma={
            "замок": [
                {
                    "id": 76792,
                    "headword": "за́мок",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "a" * 64,
                    "gloss": "",
                },
                {
                    "id": 76793,
                    "headword": "замо́к",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "b" * 64,
                    "gloss": "",
                },
            ]
        },
        sum20_mirror_by_lemma={
            "замок": [
                {
                    "table": "sum20_mirror_articles",
                    "id": 44,
                    "headword": "ЗАМОК",
                    "article_text": zamok_article,
                    "sha256": zamok_sha,
                }
            ]
        },
    )
    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": "wc_zamok0000002",
                "word": "замок",
                "pos": "noun",
                "entry": 128973,
                "kind": "word",
                "lesson": 3,
                "word_id": None,
                "reason": None,
            }
        ],
    }
    words_path = tmp_path / "words.json"
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))

    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"
    cli_pick = {"model": "gemini-4-neon-high", "task": "cli-pick-42"}
    cli_rev = {"model": "gpt-6.2-sol", "task": "cli-rev-42"}
    zamok2_link = _fake_link(
        128973,
        {"id": 44, "sha256": zamok_sha},
        source="sum20_mirror_articles",
        partition="ЗАМО́К²",
        ulif={
            "decided_by": "ulif_dictua_entries:76793 headword замо́к (gemini-4-neon-high cli-pick-42, gpt-6.2-sol cli-rev-42)",
            "state": "bound",
            "ulif_entry_id": 76793,
            "ulif_entry_ids": [76793],
            "headword": "замо́к",
            "label": "іменник чоловічого роду",
            "sha256": "b" * 64,
        },
    )

    # 1. Without a binding, the second homonym's sense is refused by `decide`.
    no_bind_picks = json.dumps(
        {
            "rows": [
                {
                    "card_id": "wc_zamok0000002",
                    "entry": 128973,
                    "word": "замок",
                    "sense_id": "s1",
                    "definition_sha256": zamok2_sha,
                    "meaning_form_link_sha256": zamok2_link,
                    "examples": [],
                }
            ]
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(no_bind_picks)
    review_path.write_text(
        json.dumps({"rows": [{"card_id": "wc_zamok0000002", "sense": "approve", "sense_id": "s1"}]}, ensure_ascii=False)
    )
    doc_nobind, sk_nobind = decisions.decide(
        picks_path,
        review_path,
        tmp_path / "out_nobind.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(no_bind_picks).hexdigest(),
    )
    assert doc_nobind["cards"] == {}
    assert doc_nobind["bindings"] == {}
    assert [s["reason"] for s in sk_nobind] == ["store_sense_missing"]

    # 2. End-to-end: `decide` with two answers binding the second homonym (`ЗАМО́К²`), then `build` on its output.
    binding_spec = {
        "entry": 128973,
        "ulif": [{"ulif_entry_id": 76793, "sense_gloss": "", "headword": "замо́к"}],
        "partition": "ЗАМО́К²",
        "decided_by": ["spoof-model fake-task"],  # must be ignored in favor of CLI attestation
    }
    bind_picks = json.dumps(
        {
            "rows": [
                {
                    "card_id": "wc_zamok0000002",
                    "entry": 128973,
                    "word": "замок",
                    "binding": binding_spec,
                    "sense_id": "s1",
                    "definition_sha256": zamok2_sha,
                    "meaning_form_link_sha256": zamok2_link,
                    "examples": [],
                }
            ]
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(bind_picks)
    review_path.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_zamok0000002",
                        "binding": {
                            "entry": 128973,
                            "ulif": [{"ulif_entry_id": 76793, "sense_gloss": "", "headword": "замо́к"}],
                            "dictionary": {"table": "sum20_mirror_articles", "id": 44, "partition": "ЗАМО́К²"},
                        },
                        "sense": "approve",
                        "sense_id": "s1",
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    decisions_dir = tmp_path / "decisions_e2e"
    doc_e2e, sk_e2e = decisions.decide(
        picks_path,
        review_path,
        decisions_dir / "batch.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(bind_picks).hexdigest(),
    )
    assert sk_e2e == []
    assert set(doc_e2e["bindings"]) == {"wc_zamok0000002"}
    assert doc_e2e["bindings"]["wc_zamok0000002"]["decided_by"] == [
        {"model": "gemini-4-neon-high", "family": "google", "task": "cli-pick-42"},
        {"model": "gpt-6.2-sol", "family": "openai", "task": "cli-rev-42"},
    ]
    assert set(doc_e2e["cards"]) == {"wc_zamok0000002"}

    build_out = tmp_path / "build_e2e"
    build.build_course(tmp_path, readers, build_out, words_path=words_path, decisions_dir=decisions_dir)
    compiled = [json.loads(line) for line in (build_out / "cards.jsonl").read_text().split("\n") if line]
    assert len(compiled) == 1
    card = compiled[0]
    assert card["homonym"]["label"] == "ЗАМО́К²"
    assert card["views"]["a1"]["sense_id"] == "s1"
    assert card["senses"][0]["definition"] == zamok2_def
    assert card["meaning_form_link_sha256"] == examples.meaning_form_link(card["identity"])
    assert doc_e2e["cards"]["wc_zamok0000002"]["meaning_form_link_sha256"] == card["meaning_form_link_sha256"]

    # 3. Two-stage flow: binding-only decision first, then sense-only decision reading from `decisions_dir`.
    stage_dir = tmp_path / "decisions_staged"
    stage1_picks = json.dumps(
        {"rows": [{"card_id": "wc_zamok0000002", "binding": binding_spec}]},
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(stage1_picks)
    review_path.write_text(
        json.dumps({"rows": [{"card_id": "wc_zamok0000002", "binding": binding_spec}]}, ensure_ascii=False)
    )
    doc_s1, sk_s1 = decisions.decide(
        picks_path,
        review_path,
        stage_dir / "01-bindings.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(stage1_picks).hexdigest(),
    )
    assert sk_s1 == []
    assert doc_s1["cards"] == {}
    assert set(doc_s1["bindings"]) == {"wc_zamok0000002"}

    picks_path.write_bytes(no_bind_picks)
    review_path.write_text(
        json.dumps({"rows": [{"card_id": "wc_zamok0000002", "sense": "approve", "sense_id": "s1"}]}, ensure_ascii=False)
    )
    doc_s2, sk_s2 = decisions.decide(
        picks_path,
        review_path,
        stage_dir / "02-senses.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(no_bind_picks).hexdigest(),
        decisions_dir=stage_dir,
    )
    assert sk_s2 == []
    assert set(doc_s2["cards"]) == {"wc_zamok0000002"}
    assert doc_s2["cards"]["wc_zamok0000002"]["definition_sha256"] == zamok2_sha

    # 4. Disagreeing or failing bindings (and missing CLI tasks) are skipped with reasons without writing `bindings`.
    # 4a. Disagreeing partition between picker and reviewer.
    picks_path.write_bytes(stage1_picks)
    review_path.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_zamok0000002",
                        "binding": {**binding_spec, "partition": "ЗА́МОК¹"},
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    doc_mis, sk_mis = decisions.decide(
        picks_path,
        review_path,
        tmp_path / "out_mis.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(stage1_picks).hexdigest(),
    )
    assert doc_mis["bindings"] == {}
    assert [s["reason"] for s in sk_mis] == ["binding_mismatch"]

    # 4b. When no task is known for one side (CLI or answer file), `decide` skips with `binding_task_missing`.
    review_path.write_text(
        json.dumps(
            {
                "approved_by": {"model": "gpt-6.2-sol", "task": "answer-task-only"},
                "rows": [{"card_id": "wc_zamok0000002", "binding": binding_spec}],
            },
            ensure_ascii=False,
        )
    )
    doc_notask, sk_notask = decisions.decide(
        picks_path,
        review_path,
        tmp_path / "out_notask.json",
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high"},
        approved_by_override={"model": "gpt-6.2-sol"},
        picks_sha256=hashlib.sha256(stage1_picks).hexdigest(),
    )
    assert doc_notask["bindings"] == {}
    assert [s["reason"] for s in sk_notask] == ["binding_task_missing"]

    # 5. Agreed binding with a refused lesson meaning keeps the verified binding and drops only meaning/examples.
    rej_picks = json.dumps(
        {
            "rows": [
                {
                    "card_id": "wc_zamok0000002",
                    "entry": 128973,
                    "word": "замок",
                    "binding": binding_spec,
                    "sense_id": "s1",
                    "definition_sha256": zamok2_sha,
                    "examples": [{"at": "textbooks:123 [0:5]", "text": "Замок"}],
                }
            ]
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(rej_picks)
    review_path.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_zamok0000002",
                        "binding": binding_spec,
                        "sense": "reject",
                        "sense_id": "s1",
                        "examples": [{"at": "textbooks:123 [0:5]", "verdict": "approve"}],
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    doc_rej, sk_rej = decisions.decide(
        picks_path,
        review_path,
        tmp_path / "out_sense_rej.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(rej_picks).hexdigest(),
    )
    assert set(doc_rej["bindings"]) == {"wc_zamok0000002"}
    assert doc_rej["bindings"]["wc_zamok0000002"]["dictionary"]["sha256"] == zamok_sha
    assert doc_rej["cards"] == {}
    assert [s["reason"] for s in sk_rej] == ["sense_not_approved:reject"]


def _make_zamok_binding_fixture() -> tuple[_FakeReaders, dict[str, Any], str, str, str]:
    """Synthetic homonym fixture (`замок`: `ЗА́МОК¹` / `ЗАМО́К²`) with ULIF and mirror digests."""
    zamok_article = "ЗА́МОК¹, мку, ч. 1. Укріплена будівля. ЗАМО́К², мка́, ч. 1. Пристрій для замикання дверей ключем."
    zamok2_def = "Пристрій для замикання дверей ключем."
    zamok2_sha = sources.text_sha256(zamok2_def)
    zamok_sha = sources.text_sha256(zamok_article)
    readers = _FakeReaders(
        passages={},
        forms_by_entry={
            128973: [
                {
                    "id": 10,
                    "entry_id": 128973,
                    "form": "замок",
                    "lemma": "замок",
                    "pos": "noun",
                    "tags": "noun:inanim:m:v_naz",
                },
                {
                    "id": 11,
                    "entry_id": 128973,
                    "form": "замка",
                    "lemma": "замок",
                    "pos": "noun",
                    "tags": "noun:inanim:m:v_rod",
                },
            ],
        },
        ulif_by_lemma={
            "замок": [
                {
                    "id": 76792,
                    "headword": "за́мок",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "a" * 64,
                    "gloss": "",
                },
                {
                    "id": 76793,
                    "headword": "замо́к",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "b" * 64,
                    "gloss": "",
                },
            ]
        },
        sum20_mirror_by_lemma={
            "замок": [
                {
                    "table": "sum20_mirror_articles",
                    "id": 44,
                    "headword": "ЗАМОК",
                    "article_text": zamok_article,
                    "sha256": zamok_sha,
                }
            ]
        },
    )
    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": "wc_zamok0000002",
                "word": "замок",
                "pos": "noun",
                "entry": 128973,
                "kind": "word",
                "lesson": 3,
                "word_id": None,
                "reason": None,
            }
        ],
    }
    return readers, words_doc, zamok_sha, zamok2_sha, "b" * 64


def test_decide_review_with_card_id_never_approves_another_card_sharing_entry(tmp_path: Path) -> None:
    """Defect class (Finding 1): a review row naming card A also approves card B when both use or bind
    the same VESUM entry."""
    def_text = "Мати бажання."
    def_sha = sources.text_sha256(def_text)
    readers = _FakeReaders(
        passages={},
        forms_by_entry={
            414329: [
                {"form": "хотіти", "lemma": "хотіти", "pos": "verb", "tags": "verb:imperf:inf"},
                {"form": "хочеш", "lemma": "хотіти", "pos": "verb", "tags": "verb:imperf:pres:s:2"},
                {"form": "хочу", "lemma": "хотіти", "pos": "verb", "tags": "verb:imperf:pres:s:1"},
            ],
        },
        dict_articles={
            "хотіти": [_sum20_article(1, "ХОТІТИ", f"ХОТІ́ТИ, хо́чу, недок. 1. {def_text}")],
        },
    )
    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": "wc_hotity000001",
                "word": "хотіти",
                "pos": "verb",
                "entry": 414329,
                "kind": "word",
                "lesson": 26,
            },
            {"card_id": "wc_hochesh00002", "word": "хочеш", "pos": None, "entry": None, "kind": "word", "lesson": 26},
            {"card_id": "wc_hochu0000003", "word": "хочу", "pos": None, "entry": None, "kind": "word", "lesson": 27},
        ],
    }
    cli_pick = {"model": "gemini-4-neon-high", "task": "pick-f1"}
    cli_rev = {"model": "gpt-6.2-sol", "task": "rev-f1"}
    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"

    # Two form rows bind entry 414329, plus the headword row picks a sense for entry 414329;
    # the review file approves ONLY `wc_hochesh00002` by `card_id`.
    picks_bytes = json.dumps(
        {
            "rows": [
                {"card_id": "wc_hochesh00002", "binding": {"entry": 414329, "ulif": [], "partition": None}},
                {"card_id": "wc_hochu0000003", "binding": {"entry": 414329, "ulif": [], "partition": None}},
                {
                    "card_id": "wc_hotity000001",
                    "entry": 414329,
                    "word": "хотіти",
                    "sense_id": "s1",
                    "definition_sha256": def_sha,
                    "examples": [],
                },
            ]
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(picks_bytes)
    review_path.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_hochesh00002",
                        "entry": 414329,
                        "binding": {"entry": 414329, "ulif": [], "partition": None},
                        "sense": "approve",
                        "sense_id": "s1",
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    doc, skipped = decisions.decide(
        picks_path,
        review_path,
        tmp_path / "out.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(picks_bytes).hexdigest(),
        root=tmp_path,
    )
    assert set(doc["bindings"]) == {"wc_hochesh00002"}
    assert doc["cards"] == {}
    reasons_by_cid = {item["card_id"]: item["reason"] for item in skipped}
    assert reasons_by_cid == {
        "wc_hochu0000003": "review_missing",
        "wc_hotity000001": "review_missing",
    }


@pytest.mark.usefixtures("published_order")
def test_decide_checks_both_sides_binding_digests_and_writes_store_digests(tmp_path: Path) -> None:
    """Defect class (Finding 3): the picker's binding locator overwrites or discards a stale dictionary
    or ULIF digest supplied by the reviewer, or the output omits live store digests."""
    readers, words_doc, zamok_sha, _zamok2_sha, ulif_sha = _make_zamok_binding_fixture()
    cli_pick = {"model": "gemini-4-neon-high", "task": "pick-f3"}
    cli_rev = {"model": "gpt-6.2-sol", "task": "rev-f3"}
    picks_path = tmp_path / "picks.json"
    review_path = tmp_path / "review.json"
    stale_sha = "0" * 64

    base_dict = {"table": "sum20_mirror_articles", "id": 44, "partition": "ЗАМО́К²"}
    base_ulif = {"ulif_entry_id": 76793, "sense_gloss": "", "headword": "замо́к"}

    stale_cases = [
        (
            "reviewer_stale_dict_digest",
            {
                "entry": 128973,
                "ulif": [{**base_ulif, "sha256": ulif_sha}],
                "dictionary": {**base_dict, "sha256": zamok_sha},
            },
            {
                "entry": 128973,
                "ulif": [{**base_ulif, "sha256": ulif_sha}],
                "dictionary": {**base_dict, "sha256": stale_sha},
            },
        ),
        (
            "reviewer_stale_ulif_digest",
            {
                "entry": 128973,
                "ulif": [{**base_ulif, "sha256": ulif_sha}],
                "dictionary": {**base_dict, "sha256": zamok_sha},
            },
            {
                "entry": 128973,
                "ulif": [{**base_ulif, "sha256": stale_sha}],
                "dictionary": {**base_dict, "sha256": zamok_sha},
            },
        ),
        (
            "picker_stale_dict_digest",
            {"entry": 128973, "ulif": [base_ulif], "dictionary": {**base_dict, "sha256": stale_sha}},
            {"entry": 128973, "ulif": [base_ulif], "dictionary": base_dict},
        ),
        (
            "picker_stale_ulif_digest",
            {"entry": 128973, "ulif": [{**base_ulif, "sha256": stale_sha}], "partition": "ЗАМО́К²"},
            {
                "entry": 128973,
                "ulif": [{**base_ulif, "sha256": ulif_sha}],
                "dictionary": {**base_dict, "sha256": zamok_sha},
            },
        ),
    ]
    for label, pick_binding, rev_binding in stale_cases:
        picks_bytes = json.dumps(
            {"rows": [{"card_id": "wc_zamok0000002", "binding": pick_binding}]},
            ensure_ascii=False,
        ).encode()
        picks_path.write_bytes(picks_bytes)
        review_path.write_text(
            json.dumps({"rows": [{"card_id": "wc_zamok0000002", "binding": rev_binding}]}, ensure_ascii=False)
        )
        doc, skipped = decisions.decide(
            picks_path,
            review_path,
            tmp_path / f"{label}.json",
            readers,
            words_doc,
            picked_by_override=cli_pick,
            approved_by_override=cli_rev,
            picks_sha256=hashlib.sha256(picks_bytes).hexdigest(),
            root=tmp_path,
        )
        assert doc["bindings"] == {}, label
        assert [s["reason"] for s in skipped] == ["binding_store_changed"], label

    # Matching (or omitted) digests succeed and write the live store digests into output.
    ok_picks = json.dumps(
        {
            "rows": [
                {"card_id": "wc_zamok0000002", "binding": {"entry": 128973, "ulif": [base_ulif], "partition": "ЗАМО́К²"}}
            ]
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(ok_picks)
    review_path.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_zamok0000002",
                        "binding": {"entry": 128973, "ulif": [base_ulif], "dictionary": base_dict},
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    doc_ok, sk_ok = decisions.decide(
        picks_path,
        review_path,
        tmp_path / "ok.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=hashlib.sha256(ok_picks).hexdigest(),
        root=tmp_path,
    )
    assert sk_ok == []
    written = doc_ok["bindings"]["wc_zamok0000002"]
    assert written["dictionary"]["sha256"] == zamok_sha
    assert written["ulif"][0]["sha256"] == ulif_sha
    assert "vesum_build_sha256" not in written

    # When either side supplies `vesum_build_sha256` matching the store pin, the emitted binding keeps it
    # and `build` rejects the binding if the store pin later changes.
    store_build_sha = readers.pins()["vesum_build_sha256"]
    pin_decisions_dir = tmp_path / "pin_decisions"
    for pin_label, pick_b, rev_b, out_file in (
        (
            "picker_pin",
            {"entry": 128973, "ulif": [base_ulif], "partition": "ЗАМО́К²", "vesum_build_sha256": store_build_sha},
            {"entry": 128973, "ulif": [base_ulif], "dictionary": base_dict},
            pin_decisions_dir / "picker_pin.json",
        ),
        (
            "reviewer_pin",
            {"entry": 128973, "ulif": [base_ulif], "partition": "ЗАМО́К²"},
            {
                "entry": 128973,
                "ulif": [base_ulif],
                "dictionary": base_dict,
                "vesum_build_sha256": store_build_sha,
            },
            tmp_path / "reviewer_pin.json",
        ),
    ):
        pin_picks = json.dumps(
            {"rows": [{"card_id": "wc_zamok0000002", "binding": pick_b}]},
            ensure_ascii=False,
        ).encode()
        picks_path.write_bytes(pin_picks)
        review_path.write_text(
            json.dumps({"rows": [{"card_id": "wc_zamok0000002", "binding": rev_b}]}, ensure_ascii=False)
        )
        doc_pin, sk_pin = decisions.decide(
            picks_path,
            review_path,
            out_file,
            readers,
            words_doc,
            picked_by_override=cli_pick,
            approved_by_override=cli_rev,
            picks_sha256=hashlib.sha256(pin_picks).hexdigest(),
            root=tmp_path,
        )
        assert sk_pin == [], pin_label
        assert doc_pin["bindings"]["wc_zamok0000002"]["vesum_build_sha256"] == store_build_sha, pin_label

    class _ChangedPinReaders(_FakeReaders):
        def pins(self) -> dict[str, str]:
            return {**super().pins(), "vesum_build_sha256": "f" * 64}

    changed_readers = _ChangedPinReaders(
        passages={},
        forms_by_entry=readers._forms,
        ulif_by_lemma=readers._ulif,
        sum20_mirror_by_lemma=readers._sum20_mirror,
    )
    words_path = tmp_path / "words.json"
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))
    sample = copy.deepcopy(next(r for r in _committed_records() if r["publication"]["status"] == "ready"))

    def fake_compile(selection: dict[str, Any], *_args: Any) -> dict[str, Any]:
        rec = copy.deepcopy(sample)
        rec["card_id"] = selection["card_id"]
        rec["headword"] = selection["text"]
        rec["identity"]["vesum_entry_ids"] = [selection["entry"]["entry_id"]]
        return rec

    changed_out = tmp_path / "out_changed_pin"
    build.build_course(
        tmp_path,
        changed_readers,
        changed_out,
        words_path=words_path,
        decisions_dir=pin_decisions_dir,
        compile_fn=fake_compile,
    )
    waiting = {
        row["card_id"]: row
        for row in (json.loads(line) for line in (changed_out / "waiting.jsonl").read_text().split("\n") if line)
    }
    assert "binding_store_digest_mismatch" in waiting["wc_zamok0000002"]["reasons"]


def test_decide_reads_default_decisions_dir_never_output_dir_and_excludes_out_file(tmp_path: Path) -> None:
    """Defect class (Finding 5): `decide` scans the `--out` parent directory as a decisions directory,
    crashing on unrelated JSON or loading stray bindings from it, or fails to exclude `--out` itself
    when `--out` lies inside the default decisions directory."""
    readers, words_doc, zamok_sha, zamok2_sha, ulif_sha = _make_zamok_binding_fixture()
    cli_pick = {"model": "gemini-4-neon-high", "task": "pick-f5"}
    cli_rev = {"model": "gpt-6.2-sol", "task": "rev-f5"}

    fake_root = tmp_path / "repo"
    default_dir = fake_root / "registry/atlas/a1-v9/decisions"
    default_dir.mkdir(parents=True)
    binding_doc = {
        "schema": "a1-v9-decisions.v1",
        "picks_sha256": "1" * 64,
        "review_sha256": "2" * 64,
        "cards": {},
        "bindings": {
            "wc_zamok0000002": {
                "entry": 128973,
                "ulif": [{"ulif_entry_id": 76793, "sense_gloss": "", "headword": "замо́к", "sha256": ulif_sha}],
                "partition": "ЗАМО́К²",
                "dictionary": {
                    "table": "sum20_mirror_articles",
                    "id": 44,
                    "sha256": zamok_sha,
                    "partition": "ЗАМО́К²",
                },
                "decided_by": [
                    {"model": "gemini-4-neon-high", "family": "google", "task": "p0"},
                    {"model": "gpt-6.2-sol", "family": "openai", "task": "r0"},
                ],
            }
        },
    }

    answers_dir = tmp_path / "answers"
    answers_dir.mkdir()
    picks_path = answers_dir / "picks.json"
    review_path = answers_dir / "review.json"
    zamok2_f5_link = _fake_link(
        128973,
        {"id": 44, "sha256": zamok_sha},
        source="sum20_mirror_articles",
        partition="ЗАМО́К²",
        ulif={
            "decided_by": "ulif_dictua_entries:76793 headword замо́к (gemini-4-neon-high p0, gpt-6.2-sol r0)",
            "state": "bound",
            "ulif_entry_id": 76793,
            "ulif_entry_ids": [76793],
            "headword": "замо́к",
            "label": "іменник чоловічого роду",
            "sha256": ulif_sha,
        },
    )
    sense_picks = json.dumps(
        {
            "rows": [
                {
                    "card_id": "wc_zamok0000002",
                    "entry": 128973,
                    "word": "замок",
                    "sense_id": "s1",
                    "definition_sha256": zamok2_sha,
                    "meaning_form_link_sha256": zamok2_f5_link,
                    "examples": [],
                }
            ]
        },
        ensure_ascii=False,
    ).encode()
    picks_path.write_bytes(sense_picks)
    picks_sha = hashlib.sha256(sense_picks).hexdigest()
    review_path.write_text(
        json.dumps({"rows": [{"card_id": "wc_zamok0000002", "sense": "approve", "sense_id": "s1"}]}, ensure_ascii=False)
    )

    # 1. With no `--decisions-dir`, unrelated JSON in `--out`'s parent directory is NOT scanned,
    # while the binding in the declared default directory IS loaded.
    out_dir = tmp_path / "scratch_out"
    out_dir.mkdir()
    (out_dir / "unrelated.json").write_text(json.dumps({"not_decisions": True}))
    binding_file = default_dir / "01-bindings.json"
    binding_file.write_text(json.dumps(binding_doc, ensure_ascii=False))

    doc1, sk1 = decisions.decide(
        picks_path,
        review_path,
        out_dir / "senses.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=picks_sha,
        root=fake_root,
    )
    assert sk1 == []
    assert set(doc1["cards"]) == {"wc_zamok0000002"}

    # 2. A stray binding placed ONLY in `--out`'s parent directory is NOT loaded when default dir has none.
    binding_file.unlink()
    (out_dir / "stray-binding.json").write_text(json.dumps(binding_doc, ensure_ascii=False))
    doc2, sk2 = decisions.decide(
        picks_path,
        review_path,
        out_dir / "senses2.json",
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=picks_sha,
        root=fake_root,
    )
    assert doc2["cards"] == {}
    assert [s["reason"] for s in sk2] == ["store_sense_missing"]

    # 3. When `--out` itself lies in the default decisions directory, `--out` is excluded from existing bindings.
    self_out = default_dir / "batch.json"
    self_out.write_text(json.dumps(binding_doc, ensure_ascii=False))
    doc3, sk3 = decisions.decide(
        picks_path,
        review_path,
        self_out,
        readers,
        words_doc,
        picked_by_override=cli_pick,
        approved_by_override=cli_rev,
        picks_sha256=picks_sha,
        root=fake_root,
    )
    assert doc3["cards"] == {}
    assert [s["reason"] for s in sk3] == ["store_sense_missing"]


@pytest.mark.parametrize(
    ("case_name", "bad_picks", "bad_reviews", "expected_reason", "expect_bad_card_absent"),
    [
        (
            "binding_pick_missing_card_id",
            [{"entry": 128973, "word": "замок", "binding": {"entry": 128973, "ulif": [], "partition": None}}],
            [{"card_id": "wc_bad000000001", "binding": {"entry": 128973, "ulif": [], "partition": None}}],
            "binding_card_id_missing",
            True,
        ),
        (
            "binding_unknown_card_id",
            [{"card_id": "wc_unknown00001", "binding": {"entry": 128973, "ulif": [], "partition": None}}],
            [{"card_id": "wc_unknown00001", "binding": {"entry": 128973, "ulif": [], "partition": None}}],
            "unknown_word_entry",
            True,
        ),
        (
            "binding_review_missing_card_id",
            [{"card_id": "wc_bad000000001", "binding": {"entry": 128973, "ulif": [], "partition": None}}],
            [{"entry": 128973, "binding": {"entry": 128973, "ulif": [], "partition": None}}],
            "binding_card_id_missing",
            True,
        ),
        (
            "entry_review_ambiguous_two_picks",
            [
                {
                    "card_id": "wc_amb100000001",
                    "entry": 200,
                    "word": "мій",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                },
                {
                    "card_id": "wc_amb200000002",
                    "entry": 200,
                    "word": "моя",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                },
            ],
            [{"entry": 200, "sense": "approve", "sense_id": "s1"}],
            "review_ambiguous",
            True,
        ),
        (
            "card_id_wrong_type",
            [
                {
                    "card_id": 123,
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "card_id_malformed",
            True,
        ),
        (
            "entry_odd_digit",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": "128973²",
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "entry_bool_type",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": True,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "entry_negative",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": -1,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "entry_zero",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 0,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_mismatch",
            True,
        ),
        (
            "entry_null_without_card_id",
            [
                {
                    "entry": None,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "missing_entry_or_word",
            True,
        ),
        (
            "entry_oversized_digit_string",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": "9" * 5000,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "entry_19_digit_above_int64",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": str(2**63),
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "entry_above_sqlite_int64",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 2**63,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "word_wrong_type",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": ["тато"],
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "word_malformed",
            True,
        ),
        (
            "sense_id_wrong_type_in_review",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve", "sense_id": []}],
            "sense_id_malformed",
            True,
        ),
        (
            "definition_sha256_wrong_type_in_review",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve", "definition_sha256": 0}],
            "definition_sha256_malformed",
            True,
        ),
        (
            "cross_reference_wrong_type_on_plain_sense",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__BAD_LINK__",
                    "cross_reference": 123,
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "pick_cross_reference_mismatch",
            True,
        ),
        (
            "examples_wrong_type_not_list",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": 123,
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "examples_malformed",
            True,
        ),
        (
            "example_at_odd_digit",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__BAD_LINK__",
                    "examples": [{"at": "textbooks:123² [0:5]", "text": "Тато."}],
                }
            ],
            [
                {
                    "card_id": "wc_bad000000001",
                    "sense": "approve",
                    "examples": [{"at": "textbooks:123² [0:5]", "verdict": "approve"}],
                }
            ],
            "invalid_locator",
            False,
        ),
        (
            "example_text_wrong_type",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__BAD_LINK__",
                    "examples": [{"at": "textbooks:123 [0:5]", "text": 123}],
                }
            ],
            [
                {
                    "card_id": "wc_bad000000001",
                    "sense": "approve",
                    "examples": [{"at": "textbooks:123 [0:5]", "verdict": "approve"}],
                }
            ],
            "example_malformed",
            False,
        ),
        (
            "binding_entry_odd_digit",
            [{"card_id": "wc_bad000000001", "binding": {"entry": "128973²", "ulif": [], "partition": None}}],
            [{"card_id": "wc_bad000000001", "binding": {"entry": "128973²", "ulif": [], "partition": None}}],
            "binding_malformed",
            True,
        ),
        (
            "binding_ulif_id_odd_digit",
            [
                {
                    "card_id": "wc_bad000000001",
                    "binding": {"entry": 101, "ulif": [{"ulif_entry_id": "76793²", "sense_gloss": ""}]},
                }
            ],
            [
                {
                    "card_id": "wc_bad000000001",
                    "binding": {"entry": 101, "ulif": [{"ulif_entry_id": "76793²", "sense_gloss": ""}]},
                }
            ],
            "binding_malformed",
            True,
        ),
        (
            "binding_wrong_type_list",
            [{"card_id": "wc_bad000000001", "binding": ["not-an-object"]}],
            [{"card_id": "wc_bad000000001", "binding": ["not-an-object"]}],
            "binding_malformed",
            True,
        ),
        (
            "picked_by_wrong_type",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "picked_by": {"model": "gemini-4-neon-high", "task": 42},
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "picker_model_mismatch",
            True,
        ),
        (
            "approved_by_wrong_type",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve", "approved_by": ["gpt-6.2-sol"]}],
            "reviewer_model_mismatch",
            True,
        ),
        (
            "duplicate_pick_same_card",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                },
                {"entry": 101, "word": "тато", "sense_id": "s1", "definition_sha256": "__BAD_SHA__", "examples": []},
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "duplicate_row",
            True,
        ),
        (
            "duplicate_review_same_card",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [
                {"card_id": "wc_bad000000001", "sense": "approve"},
                {"card_id": "wc_bad000000001", "sense": "approve"},
            ],
            "duplicate_row",
            True,
        ),
        (
            "entry_huge_json_int_in_pick",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": "__RAW_HUGE_INT__",
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "entry_nan_in_review",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                }
            ],
            [{"entry": "__RAW_NAN__", "word": "тато", "sense": "approve"}],
            "entry_malformed",
            True,
        ),
        (
            "binding_entry_overflow_float_in_pick",
            [{"card_id": "wc_bad000000001", "binding": {"entry": "__RAW_INF_FLOAT__", "ulif": [], "partition": None}}],
            [{"card_id": "wc_bad000000001", "binding": {"entry": "__RAW_INF_FLOAT__", "ulif": [], "partition": None}}],
            "binding_malformed",
            True,
        ),
        (
            "meaning_form_link_missing_or_changed",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "f" * 64,
                    "examples": [],
                },
                {
                    "card_id": "wc_amb100000001",
                    "entry": 200,
                    "word": "мій",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "examples": [],
                },
                {
                    "card_id": "wc_amb200000002",
                    "entry": 200,
                    "word": "моя",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__MOYA_LINK__",
                    "examples": [],
                },
            ],
            [
                {"card_id": "wc_bad000000001", "sense": "approve", "sense_id": "s1"},
                {"card_id": "wc_amb100000001", "sense": "approve", "sense_id": "s1"},
                {
                    "card_id": "wc_amb200000002",
                    "sense": "approve",
                    "sense_id": "s1",
                    "meaning_form_link_sha256": "e" * 64,
                },
            ],
            ("meaning_form_link_mismatch", "meaning_form_link_missing", "review_meaning_form_link_mismatch"),
            True,
        ),
        (
            "aux_failure_and_compile_exception_isolated",
            [
                {
                    "entry": 999999,
                    "word": "коли",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "9" * 64,
                    "examples": [],
                },
                {
                    "card_id": "wc_verb10000001",
                    "entry": 301,
                    "word": "читати",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "1" * 64,
                    "examples": [],
                },
                {
                    "card_id": "wc_verb20000002",
                    "entry": 302,
                    "word": "писати",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "2" * 64,
                    "examples": [],
                },
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__BAD_LINK__",
                    "examples": [],
                },
            ],
            [
                {"card_id": "wc_verb10000001", "sense": "approve", "sense_id": "s1"},
                {"card_id": "wc_verb20000002", "sense": "approve", "sense_id": "s1"},
                {"card_id": "wc_bad000000001", "sense": "approve", "sense_id": "s1"},
            ],
            (
                "error:OSError:pass1_forms_boom",
                "refusal:aux_unavailable:RuntimeError:aux_db_down",
                "error:ValueError:word_compile_boom",
                "error:RuntimeError:passage_boom",
            ),
            True,
        ),
        (
            "aux_chosen_by_compiled_entry_pos",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 301,
                    "word": "читати",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "1" * 64,
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "sense": "approve", "sense_id": "s1"}],
            "refusal:aux_unavailable:RuntimeError:aux_db_down",
            True,
        ),
        (
            "bound_entry_differs_from_pick_entry",
            [
                {
                    "card_id": "wc_koli00000001",
                    "entry": 170387,
                    "word": "коли",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__KOLI_LINK__",
                    "examples": [],
                },
                {
                    "card_id": "wc_bad000000001",
                    "entry": 999,
                    "word": "тато",
                    "binding": {"entry": None, "ulif": [{"ulif_entry_id": 5001, "sense_gloss": ""}], "partition": None},
                },
            ],
            [
                {"card_id": "wc_koli00000001", "sense": "approve", "sense_id": "s1"},
                {
                    "card_id": "wc_bad000000001",
                    "binding": {"entry": None, "ulif": [{"ulif_entry_id": 5001, "sense_gloss": ""}], "partition": None},
                },
            ],
            ("entry_mismatch", "binding_entry_mismatch"),
            True,
        ),
        (
            "verified_binding_kept_on_link_mismatch",
            [
                {
                    "card_id": "wc_koli00000001",
                    "word": "коли",
                    "binding": {"entry": 170386, "ulif": [], "partition": None},
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "0" * 64,
                    "examples": [],
                }
            ],
            [
                {
                    "card_id": "wc_koli00000001",
                    "binding": {"entry": 170386, "ulif": [], "partition": None},
                    "sense": "approve",
                    "sense_id": "s1",
                }
            ],
            "meaning_form_link_mismatch",
            True,
        ),
        (
            "verified_binding_kept_on_compile_exception",
            [
                {
                    "card_id": "wc_bad000000001",
                    "word": "тато",
                    "binding": {"entry": 101, "ulif": [], "partition": None},
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__BAD_LINK__",
                    "examples": [],
                }
            ],
            [
                {
                    "card_id": "wc_bad000000001",
                    "binding": {"entry": 101, "ulif": [], "partition": None},
                    "sense": "approve",
                    "sense_id": "s1",
                }
            ],
            "error:ValueError:word_compile_boom",
            True,
        ),
        (
            "example_chunk_sha256_missing_or_mismatch",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__BAD_LINK__",
                    "examples": [
                        {"at": "__GOOD_AT__", "text": "Мама готує сніданок."},
                        {"at": "__GOOD_AT__", "text": "Мама готує сніданок.", "chunk_sha256": "f" * 64},
                    ],
                }
            ],
            [
                {
                    "card_id": "wc_bad000000001",
                    "sense": "approve",
                    "sense_id": "s1",
                    "examples": [{"at": "__GOOD_AT__", "verdict": "approve"}],
                }
            ],
            ("example_chunk_sha256_missing", "example_chunk_sha256_mismatch"),
            False,
        ),
        (
            "saved_binding_overrides_list_entry_in_both_passes",
            [
                {
                    "card_id": "wc_bad000000001",
                    "entry": 101,
                    "word": "тато",
                    "sense_id": "s1",
                    "definition_sha256": "__BAD_SHA__",
                    "meaning_form_link_sha256": "__BOUND_TATO_LINK__",
                    "examples": [],
                }
            ],
            [{"card_id": "wc_bad000000001", "entry": 102, "sense": "approve", "sense_id": "s1"}],
            "entry_mismatch",
            True,
        ),
        (
            "binding_uses_row_actor_tasks_or_skips_when_missing",
            [
                {
                    "card_id": "wc_bad000000001",
                    "word": "тато",
                    "binding": {"entry": 101, "ulif": [], "partition": None},
                },
                {
                    "card_id": "wc_koli00000001",
                    "word": "коли",
                    "picked_by": {"task": "pick-row-koli"},
                    "binding": {"entry": 170386, "ulif": [], "partition": None},
                },
            ],
            [
                {
                    "card_id": "wc_bad000000001",
                    "binding": {"entry": 101, "ulif": [], "partition": None},
                },
                {
                    "card_id": "wc_koli00000001",
                    "approved_by": {"task": "rev-row-koli"},
                    "binding": {"entry": 170386, "ulif": [], "partition": None},
                },
            ],
            "binding_task_missing",
            True,
        ),
    ],
)
@pytest.mark.usefixtures("published_order")
def test_decide_skips_malformed_and_mismatching_fields_and_decides_good_row(
    tmp_path: Path,
    case_name: str,
    bad_picks: list[dict[str, Any]],
    bad_reviews: list[dict[str, Any]],
    expected_reason: str | tuple[str, ...],
    expect_bad_card_absent: bool,
) -> None:
    """Defect class (Findings 2, 4, and semi-trusted answer hardening): malformed types, odd Unicode
    digits, missing binding `card_id`, ambiguous entry reviews, duplicate rows, stale/missing links,
    failing aux or per-word lookups, POS-mismatched aux selection, or bound-entry mismatches crash
    `decide` or leak approvals instead of skipping with a reason while deciding a valid row behind them."""
    good_def = "Жінка стосовно її дітей."
    bad_def = "Чоловік стосовно його дітей."
    good_sha = sources.text_sha256(good_def)
    bad_sha = sources.text_sha256(bad_def)
    chunk = "Ранок.\n\nМама готує сніданок.\n"
    sentence = "Мама готує сніданок."
    start = chunk.index(sentence)
    end = start + len(sentence)
    good_at = f"textbooks:123 [{start}:{end}]"

    mama_art = _sum20_article(1, "МАМА", f"МА́МА, и, ж. 1. {good_def}")
    tato_art = _sum20_article(2, "ТАТО", f"ТА́ТО, а, ч. 1. {bad_def}")
    miy_art = _sum20_article(3, "МІЙ", f"МІЙ, мого́, займ. 1. {bad_def}")
    moya_art = _sum20_article(4, "МОЯ", f"МОЯ́, моє́ї, займ. 1. {bad_def}")
    koli_art = _sum20_article(5, "КОЛИ", f"КОЛИ́. 1. {bad_def}")
    chytaty_art = _sum20_article(6, "ЧИТАТИ", f"ЧИТА́ТИ, а́ю, а́єш, недок. 1. {bad_def}")
    pysaty_art = _sum20_article(7, "ПИСАТИ", f"ПИСА́ТИ, пишу́, пи́шеш, недок. 1. {bad_def}")

    no_ulif = {"state": "unresolved:ulif_entry_missing", "candidates": []}
    good_link = _fake_link(100, mama_art, ulif=no_ulif)
    bad_link = _fake_link(101, tato_art, ulif=no_ulif)
    bound_tato_link = _fake_link(102, tato_art, ulif=no_ulif)
    moya_link = _fake_link(200, moya_art)
    koli_link = _fake_link(170386, koli_art, ulif=no_ulif)

    full_compile_case = case_name in (
        "aux_failure_and_compile_exception_isolated",
        "aux_chosen_by_compiled_entry_pos",
        "verified_binding_kept_on_compile_exception",
    )
    aux_attempts = 0

    class _FullCompileReaders(_FakeReaders):
        def lemma_entries(self, lemma: str, pos: str) -> list[int]:
            nonlocal aux_attempts
            if lemma == "бути":
                aux_attempts += 1
                raise RuntimeError("aux_db_down")
            return {
                ("мама", "noun"): [100],
                ("тато", "noun"): [101],
                ("читати", "verb"): [301],
                ("писати", "verb"): [302],
            }.get((lemma, pos), [])

        def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if entry_id == 1001:
                return [{"id": 1, "form": "мама", "stressed": "ма́ма", "tags": ["s", "v_naz"], "variant": 1}]
            return []

        def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
            if form == "мама":
                return {"state": "marked", "reason": None, "readings": [{"reading": "ма́ма", "evidence": ["ulif:1"]}]}
            return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}

        def anna_pairs(self, lemma: str) -> list[dict[str, Any]]:
            return []

        def sum20_official(self, key: str) -> list[dict[str, Any]]:
            if (
                case_name
                in ("aux_failure_and_compile_exception_isolated", "verified_binding_kept_on_compile_exception")
                and key == "тато"
            ):
                raise ValueError("word_compile_boom")
            return super().sum20_official(key)

        def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if case_name == "aux_failure_and_compile_exception_isolated" and entry_id == 999999:
                raise OSError("pass1_forms_boom")
            return super().entry_forms(entry_id)

        def read_passage(self, table: str, row_id: int) -> dict[str, Any] | None:
            if case_name == "aux_failure_and_compile_exception_isolated" and row_id == 999:
                raise RuntimeError("passage_boom")
            return super().read_passage(table, row_id)

    base_forms: dict[int, list[dict[str, Any]]] = {
        100: [{"id": 1, "entry_id": 100, "form": "мама", "lemma": "мама", "pos": "noun", "tags": "noun:anim:f:v_naz"}],
        101: [{"id": 2, "entry_id": 101, "form": "тато", "lemma": "тато", "pos": "noun", "tags": "noun:anim:m:v_naz"}],
        102: [{"id": 5, "entry_id": 102, "form": "тато", "lemma": "тато", "pos": "noun", "tags": "noun:anim:m:v_naz"}],
        128973: [{"form": "замок", "lemma": "замок", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
        170386: [{"form": "коли", "lemma": "коли", "pos": "adv", "tags": "adv:pron:int:rel"}],
        170387: [{"form": "коли", "lemma": "коли", "pos": "conj", "tags": "conj:subord"}],
        301: [
            {
                "id": 3,
                "entry_id": 301,
                "form": "читати",
                "lemma": "читати",
                "pos": "verb",
                "tags": "verb:imperf:inf",
            }
        ],
        302: [
            {
                "id": 4,
                "entry_id": 302,
                "form": "писати",
                "lemma": "писати",
                "pos": "verb",
                "tags": "verb:imperf:inf",
            }
        ],
    }
    reader_cls = _FullCompileReaders if full_compile_case else _FakeReaders
    readers = reader_cls(
        passages={
            ("textbooks", 123): {
                "table": "textbooks",
                "id": 123,
                "chunk_id": "tb_123",
                "source_file": "1-klas-test",
                "text": chunk,
            }
        },
        forms_by_entry=base_forms,
        dict_articles={
            "мама": [mama_art],
            "тато": [tato_art],
            "мій": [miy_art],
            "моя": [moya_art],
            "коли": [koli_art],
            "читати": [chytaty_art],
            "писати": [pysaty_art],
        },
        ulif_by_lemma={
            "тато": [
                {
                    "id": 5001,
                    "headword": "та́то",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "c" * 64,
                    "gloss": "",
                }
            ]
            if case_name == "bound_entry_differs_from_pick_entry"
            else []
        },
    )
    words_rows: list[dict[str, Any]] = [
        {
            "card_id": "wc_bad000000001",
            "word": "читати" if case_name == "aux_chosen_by_compiled_entry_pos" else "тато",
            "entry": None if case_name == "aux_chosen_by_compiled_entry_pos" else 101,
            "pos": "noun",
            "kind": "word",
            "lesson": 1,
        },
        {"card_id": "wc_amb100000001", "word": "мій", "entry": 200, "pos": "adj", "kind": "word", "lesson": 2},
        {"card_id": "wc_amb200000002", "word": "моя", "entry": 200, "pos": "adj", "kind": "word", "lesson": 2},
        {"card_id": "wc_verb10000001", "word": "читати", "entry": 301, "pos": "verb", "kind": "word", "lesson": 2},
        {"card_id": "wc_verb20000002", "word": "писати", "entry": 302, "pos": "verb", "kind": "word", "lesson": 2},
        {
            "card_id": "wc_koli00000001",
            "word": "коли",
            "entry": None,
            "pos": None,
            "kind": "word",
            "lesson": 3,
            "reason": "several_dictionary_entries",
        },
        {
            "card_id": "wc_good00000009",
            "word": "мама",
            "entry": 100,
            "pos": "verb" if case_name == "aux_chosen_by_compiled_entry_pos" else "noun",
            "kind": "word",
            "lesson": 1,
        },
    ]
    words_doc = {"schema": "a1-v9-words.v1", "rows": words_rows}

    case_decisions_dir: Path | None = None
    if case_name in (
        "bound_entry_differs_from_pick_entry",
        "aux_chosen_by_compiled_entry_pos",
        "saved_binding_overrides_list_entry_in_both_passes",
    ):
        case_decisions_dir = tmp_path / f"{case_name}_decisions"
        case_decisions_dir.mkdir()
        bind_card = "wc_koli00000001" if case_name == "bound_entry_differs_from_pick_entry" else "wc_bad000000001"
        bind_entry = (
            170386
            if case_name == "bound_entry_differs_from_pick_entry"
            else (102 if case_name == "saved_binding_overrides_list_entry_in_both_passes" else 301)
        )
        (case_decisions_dir / "01-bind.json").write_text(
            json.dumps(
                {
                    "schema": "a1-v9-decisions.v1",
                    "picks_sha256": "1" * 64,
                    "review_sha256": "2" * 64,
                    "cards": {},
                    "bindings": {
                        bind_card: {
                            "entry": bind_entry,
                            "ulif": [],
                            "partition": None,
                            "decided_by": [
                                {"model": "gemini-4-neon-high", "family": "google", "task": "b-p"},
                                {"model": "gpt-6.2-sol", "family": "openai", "task": "b-r"},
                            ],
                        }
                    },
                },
                ensure_ascii=False,
            )
        )

    def _subst(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = copy.deepcopy(rows)
        repl = {
            "__BAD_SHA__": bad_sha,
            "__BAD_LINK__": bad_link,
            "__BOUND_TATO_LINK__": bound_tato_link,
            "__MOYA_LINK__": moya_link,
            "__KOLI_LINK__": koli_link,
            "__GOOD_AT__": good_at,
        }

        def _walk(obj: Any) -> Any:
            if isinstance(obj, str):
                return repl.get(obj, obj)
            if isinstance(obj, list):
                return [_walk(x) for x in obj]
            if isinstance(obj, dict):
                return {k: _walk(v) for k, v in obj.items()}
            return obj

        return [_walk(row) for row in out]

    good_chunk_sha = sources.text_sha256(chunk)
    good_pick = {
        "card_id": "wc_good00000009",
        "entry": 100,
        "word": "мама",
        "sense_id": "s1",
        "definition_sha256": good_sha,
        "meaning_form_link_sha256": good_link,
        "examples": [
            {"at": good_at, "text": sentence, "chunk_sha256": good_chunk_sha},
            *(
                [{"at": "textbooks:999 [0:5]", "text": "Мама.", "chunk_sha256": "0" * 64}]
                if case_name == "aux_failure_and_compile_exception_isolated"
                else []
            ),
        ],
    }
    good_review = {
        "card_id": "wc_good00000009",
        "sense": "approve",
        "sense_id": "s1",
        "examples": [
            {"at": good_at, "verdict": "approve"},
            *(
                [{"at": "textbooks:999 [0:5]", "verdict": "approve"}]
                if case_name == "aux_failure_and_compile_exception_isolated"
                else []
            ),
        ],
    }

    if case_name == "binding_uses_row_actor_tasks_or_skips_when_missing":
        good_pick["picked_by"] = {"task": "pick-row-good"}
        good_review["approved_by"] = {"task": "rev-row-good"}

    def _raw_json(payload: dict[str, Any]) -> bytes:
        text = json.dumps(payload, ensure_ascii=False)
        text = text.replace('"__RAW_HUGE_INT__"', "9" * 5000)
        text = text.replace('"__RAW_NAN__"', "NaN")
        text = text.replace('"__RAW_INF_FLOAT__"', "1e500")
        return text.encode("utf-8")

    picks_path = tmp_path / f"{case_name}_picks.json"
    review_path = tmp_path / f"{case_name}_review.json"
    out_path = tmp_path / f"{case_name}_out.json"
    picks_bytes = _raw_json({"rows": [*_subst(bad_picks), good_pick]})
    picks_path.write_bytes(picks_bytes)
    review_path.write_bytes(_raw_json({"rows": [*_subst(bad_reviews), good_review]}))

    cli_picked = (
        {"model": "gemini-4-neon-high"}
        if case_name == "binding_uses_row_actor_tasks_or_skips_when_missing"
        else {"model": "gemini-4-neon-high", "task": "pick-tbl"}
    )
    cli_approved = (
        {"model": "gpt-6.2-sol"}
        if case_name == "binding_uses_row_actor_tasks_or_skips_when_missing"
        else {"model": "gpt-6.2-sol", "task": "rev-tbl"}
    )
    doc, skipped = decisions.decide(
        picks_path,
        review_path,
        out_path,
        readers,
        words_doc,
        picked_by_override=cli_picked,
        approved_by_override=cli_approved,
        picks_sha256=hashlib.sha256(picks_bytes).hexdigest(),
        decisions_dir=case_decisions_dir,
        root=tmp_path,
    )
    reasons = [item["reason"] for item in skipped]
    expected_tuple = expected_reason if isinstance(expected_reason, tuple) else (expected_reason,)
    for exp in expected_tuple:
        assert exp in reasons, (case_name, exp, skipped)
    assert "wc_good00000009" in doc["cards"], case_name
    assert doc["cards"]["wc_good00000009"]["meaning_form_link_sha256"] == good_link, case_name
    assert len(doc["cards"]["wc_good00000009"]["examples"]) == 1, case_name
    if case_name == "verified_binding_kept_on_link_mismatch":
        assert set(doc["bindings"]) == {"wc_koli00000001"}
        assert doc["bindings"]["wc_koli00000001"]["entry"] == 170386
        assert json.loads(out_path.read_text())["bindings"] == doc["bindings"]
    elif case_name == "verified_binding_kept_on_compile_exception":
        assert set(doc["bindings"]) == {"wc_bad000000001"}
        assert doc["bindings"]["wc_bad000000001"]["entry"] == 101
        assert json.loads(out_path.read_text())["bindings"] == doc["bindings"]
    elif case_name == "binding_uses_row_actor_tasks_or_skips_when_missing":
        assert set(doc["bindings"]) == {"wc_koli00000001"}
        assert doc["bindings"]["wc_koli00000001"]["decided_by"] == [
            {"model": "gemini-4-neon-high", "family": "google", "task": "pick-row-koli"},
            {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-row-koli"},
        ]
    else:
        assert doc["bindings"] == {}, case_name
    if expect_bad_card_absent:
        assert set(doc["cards"]) == {"wc_good00000009"}, case_name
    else:
        assert doc["cards"]["wc_bad000000001"]["examples"] == [], case_name
    if case_name == "example_chunk_sha256_missing_or_mismatch":
        assert doc["cards"]["wc_good00000009"]["examples"][0]["passage"]["chunk_sha256"] == good_chunk_sha

        class _CandReaders:
            def __init__(self) -> None:
                self.sources = self

            def execute(self, sql: str, params: tuple[Any, ...]) -> Any:
                class _Cur:
                    def fetchall(self_cur) -> list[tuple[Any, ...]]:
                        return [(123,)]

                    def fetchone(self_cur) -> tuple[Any, ...] | None:
                        if params == (123,):
                            return (123, "tb_123", "1-klas-test", "1", "Заг", "Автор", "Автор", chunk)
                        return None

                return _Cur()

            def analyses(self, word: str) -> list[dict[str, str]]:
                return [{"lemma": word, "tags": "noun:inanim:m:v_naz"}]

            def puls_level(self, lemma: str) -> str:
                return "A1"

        found_cands = examples.candidates(_CandReaders(), {"мама"}, limit=5)
        assert len(found_cands) == 1
        assert found_cands[0]["chunk_sha256"] == good_chunk_sha
        assert found_cands[0]["passage"]["chunk_sha256"] == good_chunk_sha
    if case_name == "saved_binding_overrides_list_entry_in_both_passes":
        # With the verified saved binding (entry 102 overriding list entry 101), a pick & review naming
        # entry 102 pass both passes, while a review naming the old list entry 101 is rejected.
        ok_picks_bytes = json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_bad000000001",
                        "entry": 102,
                        "word": "тато",
                        "sense_id": "s1",
                        "definition_sha256": bad_sha,
                        "meaning_form_link_sha256": bound_tato_link,
                        "examples": [],
                    }
                ]
            },
            ensure_ascii=False,
        ).encode()
        ok_p = tmp_path / "saved_bind_ok_picks.json"
        ok_r = tmp_path / "saved_bind_ok_rev.json"
        ok_p.write_bytes(ok_picks_bytes)
        ok_r.write_text(
            json.dumps(
                {"rows": [{"card_id": "wc_bad000000001", "entry": 102, "sense": "approve", "sense_id": "s1"}]},
                ensure_ascii=False,
            )
        )
        ok_doc, ok_sk = decisions.decide(
            ok_p,
            ok_r,
            tmp_path / "saved_bind_ok_out.json",
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high", "task": "pick-b"},
            approved_by_override={"model": "gpt-6.2-sol", "task": "rev-b"},
            picks_sha256=hashlib.sha256(ok_picks_bytes).hexdigest(),
            decisions_dir=case_decisions_dir,
            root=tmp_path,
        )
        assert ok_sk == []
        assert ok_doc["cards"]["wc_bad000000001"]["entry"] == 102

        bad_rev_r = tmp_path / "saved_bind_bad_rev.json"
        bad_rev_r.write_text(
            json.dumps(
                {"rows": [{"card_id": "wc_bad000000001", "entry": 101, "sense": "approve", "sense_id": "s1"}]},
                ensure_ascii=False,
            )
        )
        bad_rev_doc, bad_rev_sk = decisions.decide(
            ok_p,
            bad_rev_r,
            tmp_path / "saved_bind_bad_rev_out.json",
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high", "task": "pick-b"},
            approved_by_override={"model": "gpt-6.2-sol", "task": "rev-b"},
            picks_sha256=hashlib.sha256(ok_picks_bytes).hexdigest(),
            decisions_dir=case_decisions_dir,
            root=tmp_path,
        )
        assert bad_rev_doc["cards"] == {}
        assert [s["reason"] for s in bad_rev_sk] == ["review_entry_mismatch"]
    if case_name == "aux_failure_and_compile_exception_isolated":
        assert aux_attempts == 1
        assert reasons.count("refusal:aux_unavailable:RuntimeError:aux_db_down") == 2
    if case_name == "aux_chosen_by_compiled_entry_pos":
        w_path = tmp_path / "aux_pos_words.json"
        w_path.write_text(
            json.dumps(
                {
                    "schema": "a1-v9-words.v1",
                    "rows": [r for r in words_rows if r["card_id"] in ("wc_bad000000001", "wc_good00000009")],
                },
                ensure_ascii=False,
            )
        )
        b_out = tmp_path / "aux_pos_build"
        build.build_course(
            tmp_path,
            readers,
            b_out,
            words_path=w_path,
            decisions_dir=case_decisions_dir,
        )
        b_cards = [json.loads(line) for line in (b_out / "cards.jsonl").read_text().split("\n") if line]
        assert [c["card_id"] for c in b_cards] == ["wc_good00000009"]
        assert b_cards[0]["meaning_form_link_sha256"] == good_link
        b_wait = {
            w["card_id"]: w
            for w in (json.loads(line) for line in (b_out / "waiting.jsonl").read_text().split("\n") if line)
        }
        assert b_wait["wc_bad000000001"]["reasons"] == ["refusal:aux_unavailable:RuntimeError:aux_db_down"]


@pytest.mark.usefixtures("published_order")
def test_build_rejects_oversized_numeric_ids_from_decision_files(tmp_path: Path) -> None:
    """Defect class: `build` passes an unbounded digit string or `bool` from a decision file
    to `int()` or store lookups instead of rejecting the binding or extra-card entry cleanly."""
    zamok_article = "ЗА́МОК¹, мку, ч. 1. Укріплена будівля. ЗАМО́К², мка́, ч. 1. Пристрій для замикання."
    readers = _FakeReaders(
        passages={},
        forms_by_entry={
            100: [{"form": "мама", "lemma": "мама", "pos": "noun", "tags": "noun:anim:f:v_naz"}],
            128973: [{"form": "замок", "lemma": "замок", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
        },
        sum20_mirror_by_lemma={
            "замок": [
                {
                    "table": "sum20_mirror_articles",
                    "id": 1,
                    "headword": "ЗАМОК",
                    "article_text": zamok_article,
                    "sha256": sources.text_sha256(zamok_article),
                }
            ]
        },
    )
    two_family = ["gemini-4-neon-high t1", "gpt-6.2-sol t2"]
    words_path = tmp_path / "words.json"
    words_path.write_text(
        json.dumps(
            {
                "schema": "a1-v9-words.v1",
                "rows": [
                    {
                        "card_id": "wc_bigentry0001",
                        "word": "замок",
                        "pos": None,
                        "entry": None,
                        "kind": "word",
                        "lesson": 1,
                        "reason": "several_dictionary_entries",
                    },
                    {
                        "card_id": "wc_bigulif00002",
                        "word": "замок",
                        "pos": "noun",
                        "entry": 128973,
                        "kind": "word",
                        "lesson": 1,
                        "reason": None,
                    },
                    {
                        "card_id": "wc_booldict0003",
                        "word": "замок",
                        "pos": "noun",
                        "entry": 128973,
                        "kind": "word",
                        "lesson": 1,
                        "reason": None,
                    },
                    {
                        "card_id": "wc_goodmama0004",
                        "word": "мама",
                        "pos": "noun",
                        "entry": 100,
                        "kind": "word",
                        "lesson": 1,
                        "reason": None,
                    },
                ],
            },
            ensure_ascii=False,
        )
    )
    decisions_dir = tmp_path / "decisions"
    decisions_dir.mkdir()
    bad_json = json.dumps(
        {
            "schema": "a1-v9-decisions.v1",
            "cards": {
                "wc_extra_big001": {
                    "word": "замок",
                    "entry": "__RAW_HUGE_INT__",
                    "sense_id": "s1",
                    "definition_sha256": "0" * 64,
                    "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "t1"},
                    "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "t2"},
                    "examples": [],
                }
            },
            "bindings": {
                "wc_bigentry0001": {
                    "entry": "__RAW_HUGE_INT__",
                    "ulif": [],
                    "partition": None,
                    "decided_by": two_family,
                },
                "wc_bigulif00002": {
                    "entry": 128973,
                    "ulif": [{"ulif_entry_id": "__RAW_INF__", "sense_gloss": ""}],
                    "partition": None,
                    "decided_by": two_family,
                },
                "wc_booldict0003": {
                    "entry": 128973,
                    "ulif": [],
                    "dictionary": {"table": "sum20_mirror_articles", "id": True, "partition": "ЗА́МОК¹"},
                    "decided_by": two_family,
                },
            },
        },
        ensure_ascii=False,
    )
    bad_json = bad_json.replace('"__RAW_HUGE_INT__"', "9" * 5000).replace('"__RAW_INF__"', "Infinity")
    (decisions_dir / "bad_ids.json").write_text(bad_json)
    sample = copy.deepcopy(next(r for r in _committed_records() if r["publication"]["status"] == "ready"))

    def fake_compile(selection: dict[str, Any], *_args: Any) -> dict[str, Any]:
        rec = copy.deepcopy(sample)
        rec["card_id"] = selection["card_id"]
        rec["headword"] = selection["text"]
        rec["identity"]["vesum_entry_ids"] = [selection["entry"]["entry_id"]]
        return rec

    out_dir = tmp_path / "out"
    build.build_course(
        tmp_path,
        readers,
        out_dir,
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
    )
    waiting = {
        row["card_id"]: row
        for row in (json.loads(line) for line in (out_dir / "waiting.jsonl").read_text().split("\n") if line)
    }
    assert "binding_vesum_entry_missing" in waiting["wc_bigentry0001"]["reasons"]
    assert "binding_ulif_entry_missing" in waiting["wc_bigulif00002"]["reasons"]
    assert "binding_dictionary_entry_missing" in waiting["wc_booldict0003"]["reasons"]
    assert "wc_extra_big001" not in waiting
    assert "wc_goodmama0004" in waiting
    parsed_const = decisions.load_json_safe('{"nan": NaN, "inf": Infinity, "ovf": 1e500}')
    assert all(not isinstance(v, (int, float)) for v in parsed_const.values())


@pytest.mark.parametrize(
    ("case_name", "mutation", "expected_reason", "expect_sense_approved"),
    [
        ("binding_changed", "change_identity_ulif", "decision_meaning_form_link_changed", False),
        ("link_field_missing", "drop_link_field", "decision_meaning_form_link_changed", False),
        ("example_digest_stale_link", "stale_example_link", "decision_example_digest_mismatch", True),
        ("several_entries_waiting_candidates", "multi_entry_candidates", "several_dictionary_entries", False),
        ("stale_example_alongside_admitted_waits", "stale_example_with_good", "decision_passage_changed", True),
        ("binding_lookup_exception_isolated", "binding_lookup_boom", "error:RuntimeError:binding_store_boom", False),
        ("linked_forms_reattach_on_multi_entry_expand", "linked_forms_expand", "form_target_missing", False),
        ("extra_hard_literature_quotation_waits", "extra_hard_literature", "example_literature_example_limit", True),
        ("decide_stale_page_waits_without_storing_text", "decide_stale_page", "decision_passage_changed", True),
        ("expansion_keeps_saved_binding_beside_extras", "expand_keeps_binding", "binding_vesum_entry_missing", False),
    ],
)
@pytest.mark.usefixtures("published_order")
def test_build_invalidates_decision_when_meaning_form_link_changes_or_is_missing(
    tmp_path: Path,
    case_name: str,
    mutation: str,
    expected_reason: str,
    expect_sense_approved: bool,
) -> None:
    """Defect class: an approval recorded under an older meaning-form link (or without the link digest)
    survives a changed ULIF/dictionary binding at `build` time, or a `several_dictionary_entries`
    waiting row omits candidate links needed by `decide`."""
    if mutation == "multi_entry_candidates":
        koli_def = "В який час."
        koli_art = _sum20_article(30, "КОЛИ", f"КОЛИ́. 1. {koli_def}")

        class _MultiCandReaders(_FakeReaders):
            def lemma_entries(self, lemma: str, pos: str) -> list[int]:
                return {("коли", "adv"): [170386], ("коли", "conj"): [170387], ("коли", "part"): [170388]}.get(
                    (lemma, pos), []
                )

            def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
                if entry_id == 170387:
                    raise RuntimeError("cand_entry_boom")
                return super().entry_forms(entry_id)

            def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
                return []

            def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
                return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}

            def anna_pairs(self, lemma: str) -> list[dict[str, Any]]:
                return []

        cand_readers = _MultiCandReaders(
            passages={},
            forms_by_entry={
                170386: [{"id": 1, "entry_id": 170386, "form": "коли", "lemma": "коли", "pos": "adv", "tags": "adv"}],
                170388: [
                    {"id": 2, "entry_id": 170388, "form": "коли", "lemma": "коли", "pos": "part", "tags": "part:bad"}
                ],
            },
            dict_articles={"коли": [koli_art]},
            analyses_by_form={
                "коли": [
                    {"entry_id": 165656, "form": "коли", "lemma": "кіл", "pos": "noun", "tags": "noun:inanim:p:v_naz"},
                    {"entry_id": 170386, "form": "коли", "lemma": "коли", "pos": "adv", "tags": "adv:pron:int:rel"},
                    {"entry_id": 170387, "form": "коли", "lemma": "коли", "pos": "conj", "tags": "conj:subord"},
                    {"entry_id": 170388, "form": "коли", "lemma": "коли", "pos": "part", "tags": "part"},
                    {"entry_id": 170389, "form": "коли", "lemma": "коли", "pos": "adv", "tags": "adv:bad"},
                ]
            },
        )
        words_doc = {
            "schema": "a1-v9-words.v1",
            "rows": [
                {
                    "card_id": "wc_koli00000001",
                    "word": "коли",
                    "pos": None,
                    "entry": None,
                    "kind": "word",
                    "lesson": 3,
                    "word_id": None,
                    "reason": "several_dictionary_entries",
                }
            ],
        }
        w_path = tmp_path / "koli_words.json"
        w_path.write_text(json.dumps(words_doc, ensure_ascii=False))
        d_dir = tmp_path / "koli_decisions"
        d_dir.mkdir()
        out1 = tmp_path / "koli_out1"
        summary1 = build.build_course(tmp_path, cand_readers, out1, words_path=w_path, decisions_dir=d_dir)
        assert summary1["compiled"] == 0
        assert summary1["waiting"] == 1
        waiting1 = json.loads((out1 / "waiting.jsonl").read_text().strip())
        assert expected_reason in waiting1["reasons"]
        cands = waiting1["candidates"]
        assert [c["entry"] for c in cands] == [170386, 170387, 170388]
        assert cands[0]["pos"] == "adv"
        assert "reason" not in cands[0]
        assert len(cands[0]["meaning_form_link_sha256"]) == 64
        assert cands[1] == {"entry": 170387, "pos": "conj", "reason": "error:RuntimeError:cand_entry_boom"}
        assert cands[2] == {"entry": 170388, "pos": "part", "reason": "refusal:vesum_citation_form_missing"}

        picks_bytes = json.dumps(
            {
                "rows": [
                    {
                        "entry": 170386,
                        "word": "коли",
                        "sense_id": "s1",
                        "definition_sha256": sources.text_sha256(koli_def),
                        "meaning_form_link_sha256": cands[0]["meaning_form_link_sha256"],
                        "examples": [],
                    }
                ]
            },
            ensure_ascii=False,
        ).encode()
        picks_path = tmp_path / "koli_picks.json"
        review_path = tmp_path / "koli_review.json"
        picks_path.write_bytes(picks_bytes)
        review_path.write_text(
            json.dumps({"rows": [{"entry": 170386, "sense": "approve", "sense_id": "s1"}]}, ensure_ascii=False)
        )
        dec_doc, skipped = decisions.decide(
            picks_path,
            review_path,
            d_dir / "koli.json",
            cand_readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high", "task": "pick-koli"},
            approved_by_override={"model": "gpt-6.2-sol", "task": "rev-koli"},
            picks_sha256=hashlib.sha256(picks_bytes).hexdigest(),
            decisions_dir=d_dir,
            root=tmp_path,
        )
        assert skipped == []
        assert len(dec_doc["cards"]) == 1
        out2 = tmp_path / "koli_out2"
        summary2 = build.build_course(tmp_path, cand_readers, out2, words_path=w_path, decisions_dir=d_dir)
        assert summary2["compiled"] == 1
        card_out = json.loads((out2 / "cards.jsonl").read_text().strip())
        assert card_out["meaning_form_link_sha256"] == cands[0]["meaning_form_link_sha256"]
        assert card_out["views"]["a1"]["sense_id"] == "s1"
        return
    base_rec = copy.deepcopy(next(r for r in _committed_records() if r["publication"]["status"] == "ready"))
    if mutation == "binding_lookup_boom":

        class _BoomBindingReaders(_FakeReaders):
            def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
                if entry_id == 999111:
                    raise RuntimeError("binding_store_boom")
                return super().entry_forms(entry_id)

        boom_readers = _BoomBindingReaders(
            passages={},
            forms_by_entry={
                base_rec["identity"]["vesum_entry_ids"][0]: [
                    {
                        "form": base_rec["headword"],
                        "lemma": base_rec["headword"],
                        "pos": base_rec["grammar"]["pos"],
                        "tags": "noun:inanim:m:v_naz",
                    }
                ]
            },
        )
        w_path = tmp_path / "boom_words.json"
        w_path.write_text(
            json.dumps(
                {
                    "schema": "a1-v9-words.v1",
                    "rows": [
                        {
                            "card_id": "wc_boom00000001",
                            "word": "рік",
                            "pos": None,
                            "entry": None,
                            "kind": "word",
                            "lesson": 1,
                            "reason": "several_dictionary_entries",
                        },
                        {
                            "card_id": base_rec["card_id"],
                            "word": base_rec["headword"],
                            "pos": base_rec["grammar"]["pos"],
                            "entry": base_rec["identity"]["vesum_entry_ids"][0],
                            "kind": "word",
                            "lesson": 1,
                            "reason": None,
                        },
                    ],
                },
                ensure_ascii=False,
            )
        )
        d_dir = tmp_path / "boom_decisions"
        d_dir.mkdir()
        (d_dir / "bind.json").write_text(
            json.dumps(
                {
                    "schema": "a1-v9-decisions.v1",
                    "cards": {},
                    "bindings": {
                        "wc_boom00000001": {
                            "entry": 999111,
                            "ulif": [],
                            "partition": None,
                            "decided_by": [
                                {"model": "gemini-4-neon-high", "family": "google", "task": "b1"},
                                {"model": "gpt-6.2-sol", "family": "openai", "task": "b2"},
                            ],
                        }
                    },
                },
                ensure_ascii=False,
            )
        )
        out_b = tmp_path / "boom_out"
        summary_b = build.build_course(
            tmp_path,
            boom_readers,
            out_b,
            words_path=w_path,
            decisions_dir=d_dir,
            compile_fn=lambda *_args: copy.deepcopy(base_rec),
        )
        assert summary_b["compiled"] == 1
        assert summary_b["waiting"] == 2
        wait_map = {
            row["card_id"]: row
            for row in (json.loads(line) for line in (out_b / "waiting.jsonl").read_text().split("\n") if line)
        }
        assert expected_reason in wait_map["wc_boom00000001"]["reasons"]
        return

    if mutation == "linked_forms_expand":
        rik_rec = copy.deepcopy(base_rec)
        rik_rec["card_id"] = "wc_rik336719001"
        rik_rec["headword"] = "рік"
        rik_rec["identity"]["vesum_entry_ids"] = [336719]
        rik_link = examples.meaning_form_link(rik_rec["identity"])
        rik_sense = rik_rec["senses"][0]
        w_path = tmp_path / "rik_words.json"
        w_path.write_text(
            json.dumps(
                {
                    "schema": "a1-v9-words.v1",
                    "rows": [
                        {
                            "card_id": "wc_rikopen00001",
                            "word": "рік",
                            "pos": None,
                            "entry": None,
                            "kind": "word",
                            "lesson": 19,
                            "reason": "several_dictionary_entries",
                        },
                        {
                            "card_id": "wc_roky00000002",
                            "word": "роки",
                            "pos": "noun",
                            "entry": 336719,
                            "kind": "word",
                            "lesson": 19,
                            "form_of": "wc_rikopen00001",
                            "reason": None,
                        },
                        {
                            "card_id": "wc_rokiv0000003",
                            "word": "років",
                            "pos": "noun",
                            "entry": 336719,
                            "kind": "word",
                            "lesson": 19,
                            "form_of": "wc_rikopen00001",
                            "reason": None,
                        },
                        {
                            "card_id": "wc_rikother0004",
                            "word": "роком",
                            "pos": "noun",
                            "entry": 999999,
                            "kind": "word",
                            "lesson": 19,
                            "form_of": "wc_rikopen00001",
                            "reason": None,
                        },
                    ],
                },
                ensure_ascii=False,
            )
        )
        d_dir = tmp_path / "rik_decisions"
        d_dir.mkdir()
        (d_dir / "rik.json").write_text(
            json.dumps(
                {
                    "schema": "a1-v9-decisions.v1",
                    "cards": {
                        "wc_rik336719001": {
                            "word": "рік",
                            "entry": 336719,
                            "pos": "noun",
                            "sense_id": rik_sense["sense_id"],
                            "definition_sha256": sources.text_sha256(rik_sense["definition"]),
                            "meaning_form_link_sha256": rik_link,
                            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "p1"},
                            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "r1"},
                            "examples": [],
                        }
                    },
                },
                ensure_ascii=False,
            )
        )
        rik_readers = _FakeReaders(
            passages={},
            forms_by_entry={336719: [{"form": "рік", "lemma": "рік", "pos": "noun", "tags": "noun:inanim:m:v_naz"}]},
        )
        out_r = tmp_path / "rik_out"
        summary_r = build.build_course(
            tmp_path,
            rik_readers,
            out_r,
            words_path=w_path,
            decisions_dir=d_dir,
            compile_fn=lambda *_args: copy.deepcopy(rik_rec),
        )
        assert summary_r["linked_forms"] == 2
        wait_r = {
            row["card_id"]: row
            for row in (json.loads(line) for line in (out_r / "waiting.jsonl").read_text().split("\n") if line)
        }
        assert expected_reason in wait_r["wc_rikother0004"]["reasons"]
        doc_r = _parse_html((out_r / "index.html").read_text())
        rik_art = doc_r.find(tag="article", elem_id="wc_rik336719001")
        assert rik_art is not None
        assert {"рік", "роки", "років"} <= set((rik_art.attrs.get("data-forms") or "").split("|"))
        anchor_ids = {n.attrs["id"] for n in rik_art.find_all() if n.attrs.get("id") and n is not rik_art}
        assert anchor_ids == {"wc_roky00000002", "wc_rokiv0000003"}
        meta_r = doc_r.find(cls="wc-page-meta")
        assert meta_r is not None
        assert re.findall(r"\d+", meta_r.visible_text())[-1] == str(summary_r["linked_forms"])
        return

    if mutation == "expand_keeps_binding":
        koli_186 = copy.deepcopy(base_rec)
        koli_186["card_id"] = "wc_koli17038601"
        koli_186["headword"] = "коли"
        koli_186["identity"]["vesum_entry_ids"] = [170386]
        koli_187 = copy.deepcopy(base_rec)
        koli_187["card_id"] = "wc_koli_orig001"
        koli_187["headword"] = "коли"
        koli_187["identity"]["vesum_entry_ids"] = [170387]
        koli_sense = koli_186["senses"][0]
        koli_w = tmp_path / "koli_bind_words.json"
        koli_w.write_text(
            json.dumps(
                {
                    "schema": "a1-v9-words.v1",
                    "rows": [
                        {
                            "card_id": "wc_koli_orig001",
                            "word": "коли",
                            "pos": None,
                            "entry": None,
                            "kind": "word",
                            "lesson": 3,
                            "reason": "several_dictionary_entries",
                        },
                        {
                            "card_id": "wc_koli_f187001",
                            "word": "колись",
                            "pos": "conj",
                            "entry": 170387,
                            "kind": "word",
                            "lesson": 3,
                            "form_of": "wc_koli_orig001",
                            "reason": None,
                        },
                        {
                            "card_id": "wc_koli_f186002",
                            "word": "колишній",
                            "pos": "adv",
                            "entry": 170386,
                            "kind": "word",
                            "lesson": 3,
                            "form_of": "wc_koli_orig001",
                            "reason": None,
                        },
                    ],
                },
                ensure_ascii=False,
            )
        )
        koli_dec_dir = tmp_path / "koli_bind_decisions"
        koli_dec_dir.mkdir()
        (koli_dec_dir / "batch.json").write_text(
            json.dumps(
                {
                    "schema": "a1-v9-decisions.v1",
                    "cards": {
                        "wc_koli17038601": {
                            "word": "коли",
                            "entry": 170386,
                            "pos": "adv",
                            "sense_id": koli_sense["sense_id"],
                            "definition_sha256": sources.text_sha256(koli_sense["definition"]),
                            "meaning_form_link_sha256": examples.meaning_form_link(koli_186["identity"]),
                            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "p1"},
                            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "r1"},
                            "examples": [],
                        },
                        "wc_koli170387dp": {
                            "word": "коли",
                            "entry": 170387,
                            "pos": "conj",
                            "sense_id": koli_sense["sense_id"],
                            "definition_sha256": sources.text_sha256(koli_sense["definition"]),
                            "meaning_form_link_sha256": examples.meaning_form_link(koli_187["identity"]),
                            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "p1"},
                            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "r1"},
                            "examples": [],
                        },
                    },
                    "bindings": {
                        "wc_koli_orig001": {
                            "entry": 170387,
                            "ulif": [],
                            "partition": None,
                            "decided_by": [
                                {"model": "gemini-4-neon-high", "family": "google", "task": "b1"},
                                {"model": "gpt-6.2-sol", "family": "openai", "task": "b2"},
                            ],
                        }
                    },
                },
                ensure_ascii=False,
            )
        )
        koli_readers = _FakeReaders(
            passages={},
            forms_by_entry={
                170386: [{"form": "коли", "lemma": "коли", "pos": "adv", "tags": "adv"}],
                170387: [{"form": "коли", "lemma": "коли", "pos": "conj", "tags": "conj:subord"}],
            },
        )

        def _compile_koli(sel: dict[str, Any], *_rest: Any) -> dict[str, Any]:
            eid = int(sel["entry"]["entry_id"])
            return copy.deepcopy(koli_187 if eid == 170387 else koli_186)

        koli_out = tmp_path / "koli_bind_out"
        koli_sum = build.build_course(
            tmp_path,
            koli_readers,
            koli_out,
            words_path=koli_w,
            decisions_dir=koli_dec_dir,
            compile_fn=_compile_koli,
        )
        cards_out = [json.loads(line) for line in (koli_out / "cards.jsonl").read_text().split("\n") if line]
        assert [c["card_id"] for c in cards_out] == ["wc_koli_orig001", "wc_koli17038601"]
        assert {c["identity"]["vesum_entry_ids"][0] for c in cards_out} == {170386, 170387}
        assert koli_sum["linked_forms"] == 2
        doc_k = _parse_html((koli_out / "index.html").read_text())
        art_187 = doc_k.find(tag="article", elem_id="wc_koli_orig001")
        art_186 = doc_k.find(tag="article", elem_id="wc_koli17038601")
        assert art_187 is not None and "wc_koli_f187001" in (art_187.attrs.get("data-form-ids") or "")
        assert art_186 is not None and "wc_koli_f186002" in (art_186.attrs.get("data-form-ids") or "")

        # Broken saved binding on the original card keeps its place and waits with its binding reason beside extras.
        (koli_dec_dir / "batch.json").write_text(
            json.dumps(
                {
                    "schema": "a1-v9-decisions.v1",
                    "cards": {
                        "wc_koli17038601": {
                            "word": "коли",
                            "entry": 170386,
                            "pos": "adv",
                            "sense_id": koli_sense["sense_id"],
                            "definition_sha256": sources.text_sha256(koli_sense["definition"]),
                            "meaning_form_link_sha256": examples.meaning_form_link(koli_186["identity"]),
                            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "p1"},
                            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "r1"},
                            "examples": [],
                        }
                    },
                    "bindings": {
                        "wc_koli_orig001": {
                            "entry": 999999,
                            "ulif": [],
                            "partition": None,
                            "decided_by": [
                                {"model": "gemini-4-neon-high", "family": "google", "task": "b1"},
                                {"model": "gpt-6.2-sol", "family": "openai", "task": "b2"},
                            ],
                        }
                    },
                },
                ensure_ascii=False,
            )
        )
        koli_out_bad = tmp_path / "koli_bind_bad_out"
        build.build_course(
            tmp_path,
            koli_readers,
            koli_out_bad,
            words_path=koli_w,
            decisions_dir=koli_dec_dir,
            compile_fn=_compile_koli,
        )
        bad_cards = [json.loads(line) for line in (koli_out_bad / "cards.jsonl").read_text().split("\n") if line]
        assert [c["card_id"] for c in bad_cards] == ["wc_koli17038601"]
        bad_wait = {
            w["card_id"]: w
            for w in (json.loads(line) for line in (koli_out_bad / "waiting.jsonl").read_text().split("\n") if line)
        }
        assert expected_reason in bad_wait["wc_koli_orig001"]["reasons"]
        return

    chosen_sense = base_rec["senses"][0]
    card_id = base_rec["card_id"]
    entry_id = base_rec["identity"]["vesum_entry_ids"][0]
    ex_text = f"Ось {base_rec['headword']} тут."
    chunk = f"Урок.\n\n{ex_text}\n"
    start = chunk.index(ex_text)
    end = start + len(ex_text)
    passage = {"table": "textbooks", "id": 77, "span": [start, end], "chunk_sha256": sources.text_sha256(chunk)}
    def_sha = sources.text_sha256(chosen_sense["definition"])
    orig_link = examples.meaning_form_link(base_rec["identity"])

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
            entry_id: [
                {
                    "form": base_rec["headword"],
                    "lemma": base_rec["headword"],
                    "pos": base_rec["grammar"]["pos"],
                    "tags": "noun:inanim:m:v_naz",
                }
            ]
        },
    )
    words_path = tmp_path / f"{case_name}_words.json"
    words_path.write_text(
        json.dumps(
            {
                "schema": "a1-v9-words.v1",
                "rows": [
                    {
                        "card_id": card_id,
                        "word": base_rec["headword"],
                        "pos": base_rec["grammar"]["pos"],
                        "entry": entry_id,
                        "kind": "word",
                        "lesson": 1,
                        "word_id": base_rec.get("word_id"),
                        "reason": None,
                    }
                ],
            },
            ensure_ascii=False,
        )
    )

    ex_link = "f" * 64 if mutation == "stale_example_link" else orig_link
    val_sha = decisions.decision_example_digest(
        card_id, entry_id, chosen_sense["sense_id"], def_sha, ex_text, passage, ex_link
    )
    if mutation == "stale_example_with_good":
        stale_chunk = f"Урок.\n\nІнше {base_rec['headword']} тут.\n"
        stale_passage = {
            "table": "textbooks",
            "id": 78,
            "span": [7, 7 + len(ex_text)],
            "chunk_sha256": sources.text_sha256(stale_chunk),
        }
        readers._passages[("textbooks", 78)] = {
            "table": "textbooks",
            "id": 78,
            "chunk_id": "tb_78",
            "source_file": "1-klas-test",
            "text": stale_chunk + "ЗМІНА",
        }
        stale_val = decisions.decision_example_digest(
            card_id, entry_id, chosen_sense["sense_id"], def_sha, ex_text, stale_passage, orig_link
        )
        dec_examples = [
            {"text": ex_text, "passage": passage, "value_sha256": val_sha},
            {"text": ex_text, "passage": stale_passage, "value_sha256": stale_val},
        ]
    elif mutation == "extra_hard_literature":
        lit1_text = f"Перша складна цитата про {base_rec['headword']}."
        lit2_text = f"Друга складна цитата про {base_rec['headword']}."
        lit1_passage = {
            "table": "literary_texts",
            "id": 81,
            "span": [0, len(lit1_text)],
            "chunk_sha256": sources.text_sha256(lit1_text),
        }
        lit2_passage = {
            "table": "literary_texts",
            "id": 82,
            "span": [0, len(lit2_text)],
            "chunk_sha256": sources.text_sha256(lit2_text),
        }
        readers._passages[("literary_texts", 81)] = {
            "table": "literary_texts",
            "id": 81,
            "chunk_id": "lit_81",
            "source_file": "ukrlib-test",
            "text": lit1_text,
        }
        readers._passages[("literary_texts", 82)] = {
            "table": "literary_texts",
            "id": 82,
            "chunk_id": "lit_82",
            "source_file": "ukrlib-test",
            "text": lit2_text,
        }
        lit1_val = decisions.decision_example_digest(
            card_id, entry_id, chosen_sense["sense_id"], def_sha, lit1_text, lit1_passage, orig_link
        )
        lit2_val = decisions.decision_example_digest(
            card_id, entry_id, chosen_sense["sense_id"], def_sha, lit2_text, lit2_passage, orig_link
        )
        # Put both harder quotations before the readable one to exercise deferral and second-place placement.
        dec_examples = [
            {"text": lit1_text, "passage": lit1_passage, "value_sha256": lit1_val},
            {"text": lit2_text, "passage": lit2_passage, "value_sha256": lit2_val},
            {"text": ex_text, "passage": passage, "value_sha256": val_sha},
        ]
    else:
        dec_examples = [{"text": ex_text, "passage": passage, "value_sha256": val_sha}]
    card_dec: dict[str, Any] = {
        "word": base_rec["headword"],
        "entry": entry_id,
        "sense_id": chosen_sense["sense_id"],
        "definition_sha256": def_sha,
        "meaning_form_link_sha256": orig_link,
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-link"},
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-link"},
        "examples": dec_examples,
    }
    if mutation == "drop_link_field":
        del card_dec["meaning_form_link_sha256"]

    decisions_dir = tmp_path / f"{case_name}_decisions"
    decisions_dir.mkdir()
    (decisions_dir / "batch.json").write_text(
        json.dumps(
            {
                "schema": "a1-v9-decisions.v1",
                "picks_sha256": "1" * 64,
                "review_sha256": "2" * 64,
                "cards": {card_id: card_dec},
            },
            ensure_ascii=False,
        )
    )

    compiled_rec = copy.deepcopy(base_rec)
    if mutation == "change_identity_ulif":
        compiled_rec["identity"]["ulif"] = {**compiled_rec["identity"]["ulif"], "ulif_entry_id": 999999999}

    def fake_compile(*_args: Any) -> dict[str, Any]:
        return copy.deepcopy(compiled_rec)

    def fake_admit(
        _readers: Any,
        payload: dict[str, Any],
        cid: str,
        senses: list[dict[str, Any]],
        _forms: set[str],
        link: str,
        *,
        has_readable_first: bool = False,
    ) -> dict[str, Any]:
        sense = next(s for s in senses if s["sense_id"] == payload["sense_id"])
        expected = examples.review_value(cid, payload["text"], payload["passage"], sense, link)
        assert payload["review"]["value_sha256"] == expected
        if payload["passage"]["table"] == "literary_texts":
            if not has_readable_first:
                return {
                    "text": payload["text"],
                    "passage": payload["passage"],
                    "sense_id": payload["sense_id"],
                    "contributor": payload["contributor"],
                    "state": "pending_admission",
                    "reason": "literature_example_requires_readable_first",
                    "excluded_scope": [],
                }
            return {
                "text": payload["text"],
                "passage": payload["passage"],
                "sense_id": payload["sense_id"],
                "contributor": payload["contributor"],
                "state": "admitted",
                "reason": None,
                "excluded_scope": [],
                "attribution": "І. Франко, «Твір»",
                "meaning_form_link_sha256": link,
                "value_sha256": expected,
                "review": payload["review"],
                "label": "literature",
            }
        return {
            "text": payload["text"],
            "passage": payload["passage"],
            "sense_id": payload["sense_id"],
            "contributor": payload["contributor"],
            "state": "admitted",
            "reason": None,
            "excluded_scope": [],
            "attribution": "Буквар",
            "meaning_form_link_sha256": link,
            "value_sha256": expected,
            "review": payload["review"],
        }

    if mutation == "decide_stale_page":
        stale_secret_text = f"Старе {base_rec['headword']} зникло."
        stale_chunk_orig = f"Урок.\n\n{stale_secret_text}\n"
        stale_start = stale_chunk_orig.index(stale_secret_text)
        stale_end = stale_start + len(stale_secret_text)
        stale_at = f"textbooks:78 [{stale_start}:{stale_end}]"
        good_at = f"textbooks:77 [{start}:{end}]"
        missing_at = "textbooks:79 [0:5]"
        unadmitted_at = "other_table:99 [0:5]"

        base_def = chosen_sense["definition"]
        dec_art = _sum20_article(77, base_rec["headword"].upper(), f"{base_rec['headword'].upper()}. 1. {base_def}")
        dec_words_doc = json.loads(words_path.read_text())
        dec_readers = _FakeReaders(
            passages={
                ("textbooks", 77): {
                    "table": "textbooks",
                    "id": 77,
                    "chunk_id": "tb_77",
                    "source_file": "1-klas-test",
                    "text": chunk,
                },
                ("textbooks", 78): {
                    "table": "textbooks",
                    "id": 78,
                    "chunk_id": "tb_78",
                    "source_file": "1-klas-test",
                    "text": stale_chunk_orig + "ЗМІНА",
                },
            },
            forms_by_entry={
                entry_id: [
                    {
                        "form": base_rec["headword"],
                        "lemma": base_rec["headword"],
                        "pos": base_rec["grammar"]["pos"],
                        "tags": "noun:inanim:m:v_naz",
                    }
                ]
            },
            dict_articles={base_rec["headword"]: [dec_art]},
        )
        live_link = _fake_link(entry_id, dec_art, ulif={"state": "unresolved:ulif_entry_missing", "candidates": []})
        compiled_rec["identity"]["ulif"] = {"state": "unresolved:ulif_entry_missing", "candidates": []}
        compiled_rec["identity"]["dictionary"] = {
            "source": "sum20_articles",
            "id": dec_art["id"],
            "sha256": dec_art["sha256"],
            "partition": "article",
        }

        def _run_decide_and_build(
            tag: str,
            pick_examples: list[dict[str, Any]],
            rev_examples: list[dict[str, Any]],
        ) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any], Path, Path]:
            p_bytes = json.dumps(
                {
                    "rows": [
                        {
                            "card_id": card_id,
                            "entry": entry_id,
                            "word": base_rec["headword"],
                            "sense_id": chosen_sense["sense_id"],
                            "definition_sha256": def_sha,
                            "meaning_form_link_sha256": live_link,
                            "examples": pick_examples,
                        }
                    ]
                },
                ensure_ascii=False,
            ).encode()
            p_path = tmp_path / f"{tag}_picks.json"
            r_path = tmp_path / f"{tag}_rev.json"
            d_sub = tmp_path / f"{tag}_decs"
            d_sub.mkdir()
            d_file = d_sub / "batch.json"
            p_path.write_bytes(p_bytes)
            r_path.write_text(
                json.dumps(
                    {
                        "rows": [
                            {
                                "card_id": card_id,
                                "sense": "approve",
                                "sense_id": chosen_sense["sense_id"],
                                "examples": rev_examples,
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
            )
            dec_doc, sk = decisions.decide(
                p_path,
                r_path,
                d_file,
                dec_readers,
                dec_words_doc,
                picked_by_override={"model": "gemini-4-neon-high", "task": "pick-s"},
                approved_by_override={"model": "gpt-6.2-sol", "task": "rev-s"},
                picks_sha256=hashlib.sha256(p_bytes).hexdigest(),
                decisions_dir=d_sub,
                root=tmp_path,
            )
            b_out = tmp_path / f"{tag}_out"
            b_sum = build.build_course(
                tmp_path,
                dec_readers,
                b_out,
                words_path=words_path,
                decisions_dir=d_sub,
                compile_fn=fake_compile,
                admit_fn=fake_admit,
            )
            return dec_doc, sk, b_sum, d_file, b_out

        # Changed page on admitted table beside a valid example -> waits with decision_passage_changed, stale text absent.
        dec_chg, sk_chg, sum_chg, file_chg, out_chg = _run_decide_and_build(
            "stale_chg",
            [
                {"at": good_at, "text": ex_text, "chunk_sha256": sources.text_sha256(chunk)},
                {"at": stale_at, "text": stale_secret_text, "chunk_sha256": sources.text_sha256(stale_chunk_orig)},
            ],
            [
                {"at": good_at, "verdict": "approve"},
                {"at": stale_at, "verdict": "approve"},
            ],
        )
        assert [s["reason"] for s in sk_chg] == ["example_chunk_sha256_mismatch"]
        assert len(dec_chg["cards"][card_id]["examples"]) == 1
        assert stale_secret_text not in file_chg.read_text()
        assert sum_chg["finished"] == 0 and sum_chg["waiting"] == 1
        wait_chg = json.loads((out_chg / "waiting.jsonl").read_text().strip())
        assert expected_reason in wait_chg["reasons"]

        # Missing page on admitted table -> waits with decision_passage_missing.
        dec_miss, sk_miss, sum_miss, _file_miss, out_miss = _run_decide_and_build(
            "stale_miss",
            [
                {"at": good_at, "text": ex_text, "chunk_sha256": sources.text_sha256(chunk)},
                {"at": missing_at, "text": "Зниклий текст.", "chunk_sha256": "a" * 64},
            ],
            [
                {"at": good_at, "verdict": "approve"},
                {"at": missing_at, "verdict": "approve"},
            ],
        )
        assert [s["reason"] for s in sk_miss] == ["passage_missing"]
        assert dec_miss["cards"][card_id]["waiting_reasons"] == ["decision_passage_missing"]
        assert sum_miss["finished"] == 0 and sum_miss["waiting"] == 1
        wait_miss = json.loads((out_miss / "waiting.jsonl").read_text().strip())
        assert "decision_passage_missing" in wait_miss["reasons"]

        # Negative control: missing digest or unadmitted table is skipped only, so card still finishes.
        dec_ctrl, sk_ctrl, sum_ctrl, _file_ctrl, _out_ctrl = _run_decide_and_build(
            "stale_ctrl",
            [
                {"at": good_at, "text": ex_text, "chunk_sha256": sources.text_sha256(chunk)},
                {"at": stale_at, "text": stale_secret_text},
                {"at": unadmitted_at, "text": "Інший текст.", "chunk_sha256": "b" * 64},
            ],
            [
                {"at": good_at, "verdict": "approve"},
                {"at": stale_at, "verdict": "approve"},
                {"at": unadmitted_at, "verdict": "approve"},
            ],
        )
        assert {s["reason"] for s in sk_ctrl} == {"example_chunk_sha256_missing", "passage_missing"}
        assert "waiting_reasons" not in dec_ctrl["cards"][card_id]
        assert sum_ctrl["finished"] == 1 and sum_ctrl["waiting"] == 0
        return

    out_dir = tmp_path / f"{case_name}_out"
    summary = build.build_course(
        tmp_path,
        readers,
        out_dir,
        words_path=words_path,
        decisions_dir=decisions_dir,
        compile_fn=fake_compile,
        admit_fn=fake_admit,
    )
    if mutation == "extra_hard_literature":
        assert summary["finished"] == 1
        assert summary["waiting"] == 0
        card_out = json.loads((out_dir / "cards.jsonl").read_text().strip())
        admitted = [ex for ex in card_out["examples"] if ex.get("state") == "admitted"]
        pending = [ex for ex in card_out["examples"] if ex.get("state") == "pending_admission"]
        assert len(admitted) == 2
        assert admitted[0]["text"] == ex_text
        assert admitted[1]["label"] == "literature"
        assert len(pending) == 1
        assert pending[0]["reason"] == "literature_example_limit"
        return
    if mutation == "stale_example_with_good":
        assert summary["finished"] == 0
        assert summary["waiting"] == 1
        waiting = json.loads((out_dir / "waiting.jsonl").read_text().strip())
        assert expected_reason in waiting["reasons"]
        # Negative control: a non-stale gate refusal (level/length/scope) alongside an admitted example still finishes.
        readers._passages[("textbooks", 78)]["text"] = stale_chunk

        def admit_refuse_78(
            _r: Any,
            payload: dict[str, Any],
            cid: str,
            senses: list[dict[str, Any]],
            forms: set[str],
            link: str,
            *,
            has_readable_first: bool = False,
        ) -> dict[str, Any]:
            if payload["passage"]["id"] == 78:
                return {
                    "text": payload["text"],
                    "passage": payload["passage"],
                    "sense_id": payload["sense_id"],
                    "contributor": payload["contributor"],
                    "state": "pending_admission",
                    "reason": "sentence_not_a1_readable",
                    "excluded_scope": [],
                }
            return fake_admit(_r, payload, cid, senses, forms, link, has_readable_first=has_readable_first)

        summary_ctrl = build.build_course(
            tmp_path,
            readers,
            tmp_path / f"{case_name}_ctrl_out",
            words_path=words_path,
            decisions_dir=decisions_dir,
            compile_fn=fake_compile,
            admit_fn=admit_refuse_78,
        )
        assert summary_ctrl["finished"] == 1
        assert summary_ctrl["waiting"] == 0
        return
    assert summary["finished"] == 0
    assert summary["waiting"] == 1
    waiting = json.loads((out_dir / "waiting.jsonl").read_text().strip())
    assert expected_reason in waiting["reasons"]
    card_out = json.loads((out_dir / "cards.jsonl").read_text().strip())
    assert card_out["meaning_form_link_sha256"] == examples.meaning_form_link(card_out["identity"])
    assert bool(card_out["views"]["a1"].get("sense_id")) is expect_sense_approved
    assert not any(ex.get("state") == "admitted" for ex in card_out.get("examples") or [])
    if expected_reason == "decision_meaning_form_link_changed":
        assert preview.reason_text(expected_reason) in _parse_html((out_dir / "index.html").read_text()).visible_text()


@pytest.mark.usefixtures("published_order")
def test_binding_takeover_preserves_valid_entry_decision_and_rejects_stale_or_unrelated(tmp_path: Path) -> None:
    """Defect class: a saved binding on a multi-entry row silently drops a valid pre-binding
    entry-specific meaning and example decision, fails to isolate another row's crash, or
    wrongly adopts a stale, tampered, conflicting, or unrelated approval."""
    base_rec = next(r for r in _committed_records() if r["publication"]["status"] == "ready" and r.get("senses"))
    sense_def = "В який час."
    koli_art = _sum20_article(42729, "КОЛИ", f"КОЛИ́. 1. {sense_def}")
    other_art = _sum20_article(42730, "ІНШЕ", f"І́НШЕ. 1. {sense_def}")
    no_ulif = {"state": "unresolved:ulif_entry_missing", "candidates": []}

    def _make_record(card_id: str, entry_id: int, *, ulif_state: dict[str, Any] | None = None) -> dict[str, Any]:
        rec = copy.deepcopy(base_rec)
        rec["card_id"] = card_id
        rec["word_id"] = card_id
        rec["headword"] = "коли"
        rec["grammar"]["pos"] = "adv" if entry_id == 170386 else "conj"
        rec["senses"] = [
            {
                "sense_id": "s1",
                "number": 1,
                "definition": sense_def,
                "definition_locator": "sum20_articles:42729 [8:19]",
                "qualifier": "",
                "government": [],
                "singular_only": [],
                "plural_only": [],
                "illustrations": [],
            }
        ]
        rec["identity"]["vesum_entry_ids"] = [entry_id]
        rec["identity"]["ulif"] = copy.deepcopy(ulif_state if ulif_state is not None else no_ulif)
        rec["identity"]["dictionary"] = {
            "source": "sum20_articles",
            "id": koli_art["id"],
            "sha256": koli_art["sha256"],
            "partition": "article",
        }
        rec["examples"] = []
        rec["views"] = {"a1": {"sense_id": None}}
        return rec

    orig_cid = "wc_f3awgyz6stdk"
    ex_text = "Її пісні гріють душу, коли мені сумно."
    chunk = f"Урок.\n\n{ex_text}\n"
    start = chunk.index(ex_text)
    end = start + len(ex_text)
    at_loc = f"textbooks:52922 [{start}:{end}]"
    chunk_sha = sources.text_sha256(chunk)
    def_sha = sources.text_sha256(sense_def)
    link_186 = _fake_link(170386, koli_art, ulif=no_ulif)
    link_187 = _fake_link(170387, koli_art, ulif=no_ulif)

    readers = _FakeReaders(
        passages={
            ("textbooks", 52922): {
                "table": "textbooks",
                "id": 52922,
                "chunk_id": "tb_52922",
                "source_file": "1-klas-test",
                "text": chunk,
            }
        },
        forms_by_entry={
            170386: [{"form": "коли", "lemma": "коли", "pos": "adv", "tags": "adv:pron:int:rel"}],
            170387: [{"form": "коли", "lemma": "коли", "pos": "conj", "tags": "conj:subord"}],
        },
        dict_articles={"коли": [koli_art], "інше": [other_art]},
    )

    words_doc = {
        "schema": "a1-v9-words.v1",
        "rows": [
            {
                "card_id": orig_cid,
                "word": "коли",
                "pos": None,
                "entry": None,
                "kind": "word",
                "lesson": 3,
                "word_id": None,
                "reason": "several_dictionary_entries",
            },
            {
                "card_id": "wc_koli_form01",
                "word": "коли-небудь",
                "pos": "adv",
                "entry": 170386,
                "kind": "word",
                "lesson": 3,
                "form_of": orig_cid,
                "reason": None,
            },
            {
                "card_id": "wc_crash_row01",
                "word": "злам",
                "pos": "noun",
                "entry": 999888,
                "kind": "word",
                "lesson": 4,
                "word_id": None,
                "reason": None,
            },
        ],
    }
    words_path = tmp_path / "words.json"
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))

    ulif_override: dict[str, Any] = {}

    def _compile_koli(sel: dict[str, Any], *_rest: Any) -> dict[str, Any]:
        eid = int(sel["entry"]["entry_id"])
        if eid == 999888:
            raise RuntimeError("isolated_other_row_boom")
        return _make_record(sel["card_id"], eid, ulif_state=ulif_override.get("state"))

    def _admit_koli(
        _readers: Any,
        payload: dict[str, Any],
        cid: str,
        senses: list[dict[str, Any]],
        _forms: set[str],
        link: str,
        *,
        has_readable_first: bool = False,
    ) -> dict[str, Any]:
        sense = next(s for s in senses if s["sense_id"] == payload["sense_id"])
        expected = examples.review_value(cid, payload["text"], payload["passage"], sense, link)
        assert payload["review"]["value_sha256"] == expected
        return {
            "text": payload["text"],
            "passage": payload["passage"],
            "sense_id": payload["sense_id"],
            "contributor": payload["contributor"],
            "state": "admitted",
            "reason": None,
            "excluded_scope": [],
            "attribution": "Буквар",
            "meaning_form_link_sha256": link,
            "value_sha256": expected,
            "review": payload["review"],
        }

    dec_dir = tmp_path / "decisions"
    dec_dir.mkdir()

    # Batch 1: entry-specific meaning + example decision for коли 170386 via decide().
    p1_bytes = json.dumps(
        {
            "rows": [
                {
                    "entry": 170386,
                    "word": "коли",
                    "sense_id": "s1",
                    "definition_sha256": def_sha,
                    "meaning_form_link_sha256": link_186,
                    "examples": [{"text": ex_text, "at": at_loc, "chunk_sha256": chunk_sha}],
                }
            ]
        },
        ensure_ascii=False,
    ).encode()
    p1_path = tmp_path / "p1.json"
    r1_path = tmp_path / "r1.json"
    p1_path.write_bytes(p1_bytes)
    r1_path.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "entry": 170386,
                        "sense": "approve",
                        "sense_id": "s1",
                        "definition_sha256": def_sha,
                        "meaning_form_link_sha256": link_186,
                        "examples": [{"at": at_loc, "verdict": "approve", "text": ex_text, "chunk_sha256": chunk_sha}],
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    doc1, sk1 = decisions.decide(
        p1_path,
        r1_path,
        dec_dir / "batch1.json",
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high", "task": "pick-b1"},
        approved_by_override={"model": "gpt-6.2-sol", "task": "rev-b1"},
        picks_sha256=hashlib.sha256(p1_bytes).hexdigest(),
        decisions_dir=dec_dir,
        root=tmp_path,
    )
    assert sk1 == []
    assert len(doc1["cards"]) == 1
    gen_cid = next(iter(doc1["cards"]))
    assert gen_cid != orig_cid

    # Build 1 (before binding): finishes 1 card under generated ID, with linked form attached.
    out1 = tmp_path / "out1"
    sum1 = build.build_course(
        tmp_path,
        readers,
        out1,
        words=["коли", "коли-небудь"],
        words_path=words_path,
        decisions_dir=dec_dir,
        compile_fn=_compile_koli,
        admit_fn=_admit_koli,
    )
    assert sum1["compiled"] == 1 and sum1["finished"] == 1 and sum1["waiting"] == 0 and sum1["linked_forms"] == 1
    cards1 = [json.loads(line) for line in (out1 / "cards.jsonl").read_text().splitlines() if line]
    assert [c["card_id"] for c in cards1] == [gen_cid]

    # Batch 2: valid binding for original word-list ID -> same entry 170386 via decide().
    p2_bytes = json.dumps(
        {
            "rows": [
                {
                    "card_id": orig_cid,
                    "word": "коли",
                    "binding": {"entry": 170386, "ulif": [], "partition": None},
                }
            ]
        },
        ensure_ascii=False,
    ).encode()
    p2_path = tmp_path / "p2.json"
    r2_path = tmp_path / "r2.json"
    p2_path.write_bytes(p2_bytes)
    r2_path.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": orig_cid,
                        "word": "коли",
                        "binding": {"entry": 170386, "ulif": [], "partition": None},
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    doc2, sk2 = decisions.decide(
        p2_path,
        r2_path,
        dec_dir / "batch2.json",
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high", "task": "pick-b2"},
        approved_by_override={"model": "gpt-6.2-sol", "task": "rev-b2"},
        picks_sha256=hashlib.sha256(p2_bytes).hexdigest(),
        decisions_dir=dec_dir,
        root=tmp_path,
    )
    assert sk2 == []
    assert list(doc2["bindings"]) == [orig_cid]

    # Build 2 (after binding, including an unrelated crashing row): finishes 1 card under stable orig_cid.
    out2 = tmp_path / "out2"
    sum2 = build.build_course(
        tmp_path,
        readers,
        out2,
        words_path=words_path,
        decisions_dir=dec_dir,
        compile_fn=_compile_koli,
        admit_fn=_admit_koli,
    )
    assert sum2["compiled"] == 1 and sum2["finished"] == 1 and sum2["waiting"] == 1 and sum2["linked_forms"] == 1
    cards2 = [json.loads(line) for line in (out2 / "cards.jsonl").read_text().splitlines() if line]
    assert [c["card_id"] for c in cards2] == [orig_cid]
    assert cards2[0]["views"]["a1"]["sense_id"] == "s1"
    assert [ex["text"] for ex in cards2[0]["examples"] if ex.get("state") == "admitted"] == [ex_text]
    wait2 = [json.loads(line) for line in (out2 / "waiting.jsonl").read_text().splitlines() if line]
    assert [w["card_id"] for w in wait2] == ["wc_crash_row01"]
    assert wait2[0]["reasons"] == ["error:RuntimeError:isolated_other_row_boom"]
    art_orig = _parse_html((out2 / "index.html").read_text()).find(tag="article", elem_id=orig_cid)
    assert art_orig is not None and "wc_koli_form01" in (art_orig.attrs.get("data-form-ids") or "")

    # Negative control 1: binding changes meaning-to-forms link -> stale pre-binding approval rejected.
    ulif_override["state"] = {"state": "bound", "ulif_entry_id": 555555, "decided_by": "test", "candidates": []}
    out_link = tmp_path / "out_stale_link"
    sum_link = build.build_course(
        tmp_path,
        readers,
        out_link,
        words=["коли"],
        words_path=words_path,
        decisions_dir=dec_dir,
        compile_fn=_compile_koli,
        admit_fn=_admit_koli,
    )
    ulif_override.clear()
    assert sum_link["finished"] == 0 and sum_link["waiting"] == 1
    wait_link = json.loads((out_link / "waiting.jsonl").read_text().strip())
    assert "decision_meaning_form_link_changed" in wait_link["reasons"]

    # Negative control 2: unrelated word / unrelated entry never finish the bound 170386 card.
    dec_unrel = tmp_path / "dec_unrel"
    dec_unrel.mkdir()
    (dec_unrel / "batch2.json").write_text((dec_dir / "batch2.json").read_text())
    unrel_card = copy.deepcopy(doc1["cards"][gen_cid])
    unrel_word_card = {**unrel_card, "word": "інше"}
    unrel_entry_card = {
        **unrel_card,
        "entry": 170387,
        "meaning_form_link_sha256": link_187,
        "examples": [
            {
                **unrel_card["examples"][0],
                "value_sha256": decisions.decision_example_digest(
                    "wc_unrel187001", 170387, "s1", def_sha, ex_text, unrel_card["examples"][0]["passage"], link_187
                ),
            }
        ],
    }
    (dec_unrel / "batch1.json").write_text(
        json.dumps(
            {
                "schema": "a1-v9-decisions.v1",
                "cards": {"wc_unrelword01": unrel_word_card, "wc_unrel187001": unrel_entry_card},
            },
            ensure_ascii=False,
        )
    )
    out_unrel = tmp_path / "out_unrel"
    sum_unrel = build.build_course(
        tmp_path,
        readers,
        out_unrel,
        words=["коли"],
        words_path=words_path,
        decisions_dir=dec_unrel,
        compile_fn=_compile_koli,
        admit_fn=_admit_koli,
    )
    wait_unrel = {
        w["card_id"]: w
        for w in (json.loads(line) for line in (out_unrel / "waiting.jsonl").read_text().splitlines() if line)
    }
    assert sum_unrel["finished"] == 1 and orig_cid in wait_unrel
    assert {"sense_not_chosen", "example_unavailable"} <= set(wait_unrel[orig_cid]["reasons"])

    # Negative control 3: tampered example digest (wrong card_id in value_sha256) never admits example.
    dec_tamper = tmp_path / "dec_tamper"
    dec_tamper.mkdir()
    (dec_tamper / "batch2.json").write_text((dec_dir / "batch2.json").read_text())
    tampered_doc = copy.deepcopy(doc1)
    tampered_doc["cards"][gen_cid]["examples"][0]["value_sha256"] = decisions.decision_example_digest(
        "wc_othercard99", 170386, "s1", def_sha, ex_text, doc1["cards"][gen_cid]["examples"][0]["passage"], link_186
    )
    (dec_tamper / "batch1.json").write_text(json.dumps(tampered_doc, ensure_ascii=False))
    out_tamper = tmp_path / "out_tamper"
    sum_tamper = build.build_course(
        tmp_path,
        readers,
        out_tamper,
        words=["коли"],
        words_path=words_path,
        decisions_dir=dec_tamper,
        compile_fn=_compile_koli,
        admit_fn=_admit_koli,
    )
    assert sum_tamper["finished"] == 0 and sum_tamper["waiting"] == 1
    wait_tamper = json.loads((out_tamper / "waiting.jsonl").read_text().strip())
    assert "decision_example_digest_mismatch" in wait_tamper["reasons"]

    # Negative control 4: duplicate extra decisions for the same (word, bound_entry) conflict and wait.
    dec_dup = tmp_path / "dec_dup"
    dec_dup.mkdir()
    (dec_dup / "batch2.json").write_text((dec_dir / "batch2.json").read_text())
    dup_doc = copy.deepcopy(doc1)
    dup_doc["cards"]["wc_secondgen01"] = copy.deepcopy(doc1["cards"][gen_cid])
    (dec_dup / "batch1.json").write_text(json.dumps(dup_doc, ensure_ascii=False))
    out_dup = tmp_path / "out_dup"
    sum_dup = build.build_course(
        tmp_path,
        readers,
        out_dup,
        words=["коли"],
        words_path=words_path,
        decisions_dir=dec_dup,
        compile_fn=_compile_koli,
        admit_fn=_admit_koli,
    )
    assert sum_dup["finished"] == 0 and sum_dup["waiting"] == 1
    wait_dup = json.loads((out_dup / "waiting.jsonl").read_text().strip())
    assert "decision_duplicate_card" in wait_dup["reasons"]

    # Negative control 5: a stale direct decision on orig_cid is not bypassed by falling back to gen_cid.
    dec_direct = tmp_path / "dec_direct"
    dec_direct.mkdir()
    (dec_direct / "batch1.json").write_text((dec_dir / "batch1.json").read_text())
    b2_with_stale = copy.deepcopy(doc2)
    b2_with_stale["cards"][orig_cid] = {**copy.deepcopy(doc1["cards"][gen_cid]), "definition_sha256": "0" * 64}
    (dec_direct / "batch2.json").write_text(json.dumps(b2_with_stale, ensure_ascii=False))
    out_direct = tmp_path / "out_direct"
    sum_direct = build.build_course(
        tmp_path,
        readers,
        out_direct,
        words=["коли"],
        words_path=words_path,
        decisions_dir=dec_direct,
        compile_fn=_compile_koli,
        admit_fn=_admit_koli,
    )
    assert sum_direct["finished"] == 0 and sum_direct["waiting"] == 1
    wait_direct = json.loads((out_direct / "waiting.jsonl").read_text().strip())
    assert "decision_definition_digest_mismatch" in wait_direct["reasons"]


@pytest.mark.usefixtures("published_order")
def test_preview_renders_singular_only_and_literary_verse_line_break_notices(tmp_path: Path) -> None:
    """Defect class: zero-marked or partially marked singular-only nouns lose the stable
    `noun_number_restriction_unreviewed` waiting state or its mapped preview notice, or a literary
    passage rejected for `dictionary_verse_line_break` loses its waiting/unresolved example notice
    state, falls back to the generic waiting notice, or leaks raw reason codes."""
    orig_reason_text = preview.reason_text
    orig_unknown = " ".join(orig_reason_text("brand_new_unmapped_reason").split())

    def _assert_mapped_reason(code: str) -> str:
        mapped = " ".join(orig_reason_text(code).split())
        assert mapped and code not in mapped
        assert mapped.casefold() != orig_unknown.casefold()
        assert _is_ukrainian_text(mapped)
        return mapped

    sg_real = _assert_mapped_reason("noun_number_restriction_unreviewed")
    lit_real = _assert_mapped_reason("example_dictionary_verse_line_break")
    assert sg_real.casefold() != lit_real.casefold()

    sg_label = "test-sg-number-notice"
    lit_label = "test-verse-break-notice"
    other_label = "test-other-reason-notice"
    fallback_label = "test-fallback-notice"
    label_by_code = {
        "noun_number_restriction_unreviewed": sg_label,
        "example_dictionary_verse_line_break": lit_label,
    }

    def _label_reason(code: str) -> str:
        if code in label_by_code:
            return label_by_code[code]
        mapped = " ".join(orig_reason_text(code).split())
        if not mapped or mapped.casefold() == orig_unknown.casefold():
            return fallback_label
        return other_label

    cases = ("v_naz", "v_rod", "v_dav", "v_zna", "v_oru", "v_mis", "v_kly")
    stress_by_form: dict[tuple[str, bool], str] = {}

    def _noun_forms(
        eid: int, lemma: str, gender: str, sg: list[str], pl: tuple[str, ...] | list[str] = ()
    ) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for is_pl, group in ((False, sg), (True, pl)):
            for idx, marked in enumerate(group, start=1):
                form = marked.replace(sources.ACUTE, "")
                tags = f"noun:inanim:{'p' if is_pl else gender}:{cases[idx - 1]}"
                rows.append(
                    {
                        "id": eid * 100 + 20 * is_pl + idx,
                        "entry_id": eid,
                        "form": form,
                        "lemma": lemma,
                        "pos": "noun",
                        "tags": tags,
                    }
                )
                stress_by_form[(form, is_pl)] = marked
        return rows

    def _ulif(uid: int, head: str, gender_uk: str) -> dict[str, Any]:
        return {
            "id": uid,
            "headword": head,
            "label": f"іменник {gender_uk} роду",
            "status": "ok",
            "sha256": f"u{uid}",
            "gloss": "",
        }

    # Case 1a (zero senses marked singular-only), Case 1b (partial singular-only mark),
    # and Case 2 (ready noun with literary fable verse line break).
    forms_by_entry = {
        101: _noun_forms(101, "жито", "n", ["жи́то", "жи́та", "жи́ту", "жи́то", "жи́том", "жи́ті", "жи́то"]),
        102: _noun_forms(102, "пшоно", "n", ["пшоно́", "пшона́", "пшону́", "пшоно́", "пшоно́м", "пшоні́", "пшоно́"]),
        103: _noun_forms(
            103,
            "казка",
            "f",
            ["ка́зка", "ка́зки", "ка́зці", "ка́зку", "ка́зкою", "ка́зці", "ка́зко"],
            ["казки́", "казо́к", "казка́м", "казки́", "казка́ми", "казка́х", "казки́"],
        ),
    }
    kazka_art = _sum20_article(103, "КАЗКА", "КА́ЗКА, и, ж. 1. Розповідний народно-поетичний твір про вигадані події.")
    dict_articles = {
        "жито": [
            _sum20_article(
                101,
                "ЖИТО",
                "ЖИ́ТО, а, с. 1. Зернова культура. 2. Зерно цієї рослини. 3. тільки мн. Посіви цієї рослини.",
            )
        ],
        "пшоно": [
            _sum20_article(
                102,
                "ПШОНО",
                "ПШОНО́, а́, с. 1. тільки одн. Очищені зерна проса. 2. Крупа із цих зерен. 3. тільки мн. Посіви проса.",
            )
        ],
        "казка": [kazka_art],
    }
    kazka_ulif = _ulif(103, "ка́зка", "жіночого")
    ulif_by_lemma = {
        "жито": [_ulif(101, "жи́то", "середнього")],
        "пшоно": [_ulif(102, "пшоно́", "середнього")],
        "казка": [kazka_ulif],
    }
    lit_text = "В торбині у казки літо, Зима в тій торбині та осінь."
    lit_base = {"table": "literary_texts", "id": 40917, "chunk_id": "lit_40917", "source_file": "fable"}
    lit_ref = {**lit_base, "span": [0, len(lit_text)], "chunk_sha256": sources.text_sha256(lit_text)}
    lit_cols = ("id", "chunk_id", "source_file", "author", "work", "genre", "language_period", "text")
    lit_row = (40917, "lit_40917", "fable", "Олена Пчілка", "Байка", "fable", "modern", lit_text)
    lit_passage = {"table": "literary_texts", **dict(zip(lit_cols, lit_row, strict=True))}

    class _NoticeBuildReaders(_FakeReaders):
        def __init__(self, sources_conn: sqlite3.Connection, **kwargs: Any) -> None:
            super().__init__(**kwargs)
            self.sources = sources_conn

        def lemma_entries(self, lemma: str, pos: str) -> list[int]:
            return sorted(
                eid for eid, rows in self._forms.items() if any(r["lemma"] == lemma and r["pos"] == pos for r in rows)
            )

        def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
            return []

        def ulif_paradigm_page(self, entry_id: int) -> tuple[None, None]:
            return None, None

        def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
            reading = stress_by_form.get((form, ":p:" in (tags or "")))
            if reading is not None:
                return {"state": "marked", "reason": None, "readings": [{"reading": reading, "evidence": ["ulif:1"]}]}
            return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}

    words_path = tmp_path / "words.json"
    word_rows = [
        {"card_id": cid, "word": word, "entry": eid, "pos": "noun", "kind": "word", "lesson": 1}
        for cid, word, eid in (
            ("wc_zhytozero001", "жито", 101),
            ("wc_zhytopart001", "пшоно", 102),
            ("wc_litverse0001", "казка", 103),
        )
    ]
    words_path.write_text(json.dumps({"schema": "a1-v9-words.v1", "rows": word_rows}, ensure_ascii=False))
    lit_bound = {
        "decided_by": None,
        "state": "bound",
        "ulif_entry_id": 103,
        **{k: kazka_ulif[k] for k in ("headword", "label", "sha256")},
    }
    lit_link = _fake_link(103, kazka_art, ulif=lit_bound)
    lit_def_sha = sources.text_sha256("Розповідний народно-поетичний твір про вигадані події.")
    dec_dir = tmp_path / "decisions"
    dec_dir.mkdir()
    lit_dec = {
        "word": "казка",
        "entry": 103,
        "sense_id": "s1",
        "definition_sha256": lit_def_sha,
        "meaning_form_link_sha256": lit_link,
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-lit"},
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-lit"},
        "examples": [
            {
                "text": lit_text,
                "passage": lit_ref,
                "value_sha256": decisions.decision_example_digest(
                    "wc_litverse0001", 103, "s1", lit_def_sha, lit_text, lit_ref, lit_link
                ),
            }
        ],
    }
    (dec_dir / "batch.json").write_text(
        json.dumps({"schema": "a1-v9-decisions.v1", "cards": {"wc_litverse0001": lit_dec}}, ensure_ascii=False)
    )

    lit_conn = sqlite3.connect(":memory:")
    try:
        lit_conn.execute(
            "CREATE TABLE literary_texts (id INTEGER PRIMARY KEY, chunk_id TEXT, source_file TEXT, "
            "author TEXT, work TEXT, genre TEXT, language_period TEXT, text TEXT)"
        )
        lit_conn.execute("INSERT INTO literary_texts VALUES (?, ?, ?, ?, ?, ?, ?, ?)", lit_row)
        readers = _NoticeBuildReaders(
            lit_conn,
            passages={("literary_texts", 40917): lit_passage},
            forms_by_entry=forms_by_entry,
            dict_articles=dict_articles,
            ulif_by_lemma=ulif_by_lemma,
            analyses_by_form={"зима": [{"lemma": "зима", "pos": "noun", "tags": "noun:inanim:f:v_naz"}]},
        )
        out_dir = tmp_path / "out"
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(preview, "reason_text", _label_reason)
            summary = build.build_course(tmp_path, readers, out_dir, words_path=words_path, decisions_dir=dec_dir)
    finally:
        lit_conn.close()

    assert summary["compiled"] == 3 and summary["finished"] == 0 and summary["waiting"] == 3
    compiled_cards = [json.loads(line) for line in (out_dir / "cards.jsonl").read_text().splitlines() if line]
    cards_by_id = {c["card_id"]: c for c in compiled_cards}
    waiting_by_id = {
        w["card_id"]: w
        for w in (json.loads(line) for line in (out_dir / "waiting.jsonl").read_text().splitlines() if line)
    }

    # Zero-marked and partially marked singular-only states remain distinct yet both block with the stable reason.
    zero_card, partial_card, lit_card = (
        cards_by_id["wc_zhytozero001"],
        cards_by_id["wc_zhytopart001"],
        cards_by_id["wc_litverse0001"],
    )
    assert zero_card["senses"] and not any(s["singular_only"] for s in zero_card["senses"])
    assert not zero_card["restrictions"]
    partial_sg = {s["sense_id"] for s in partial_card["senses"] if s["singular_only"]}
    assert partial_sg and len(partial_sg) < len(partial_card["senses"])
    assert {r["sense_id"] for r in partial_card["restrictions"]} == partial_sg
    for cid in ("wc_zhytozero001", "wc_zhytopart001"):
        assert cards_by_id[cid]["publication"]["status"] == "blocked"
        assert cards_by_id[cid]["publication"]["blockers"] == ["noun_number_restriction_unreviewed"]
        assert "noun_number_restriction_unreviewed" in waiting_by_id[cid]["reasons"]
    assert lit_card["publication"]["status"] == "ready"
    assert "example_dictionary_verse_line_break" in lit_card["publication"]["notices"]
    assert waiting_by_id["wc_litverse0001"]["reasons"] == ["example_dictionary_verse_line_break"]

    # Verify rendered waiting notices on both the build output page and preview.render_page.
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(preview, "reason_text", _label_reason)
        rendered_pages = ((out_dir / "index.html").read_text(), preview.render_page(compiled_cards, {}))

    expected_by_card = (
        ("wc_zhytozero001", "noun_number_restriction_unreviewed", sg_label, lit_label),
        ("wc_zhytopart001", "noun_number_restriction_unreviewed", sg_label, lit_label),
        ("wc_litverse0001", "example_dictionary_verse_line_break", lit_label, sg_label),
    )
    for html in rendered_pages:
        doc = _parse_html(html)
        assert fallback_label.casefold() not in html.casefold()
        assert "dictionary_verse_line_break" not in html
        for cid, code, expected_label, other_card_label in expected_by_card:
            article = doc.find(tag="article", elem_id=cid)
            assert article is not None
            assert article.attrs.get("data-state") == "waiting"
            card_text = article.visible_text().casefold()
            assert expected_label.casefold() in card_text
            assert other_card_label.casefold() not in card_text
            assert code not in html


def test_headword_stress_display_single_dual_absent_and_phrases_keep_stable_anchors_and_search():
    """Defect class: paired-verb single reading drops from heading, dual/absent/ambiguous headings gain marks, or search/IDs drift."""
    from scripts.atlas.a1_v9 import paradigm

    records = [
        json.loads(line)
        for line in (words.ROOT / "registry/atlas/a1-v9/records.jsonl").read_text().splitlines()
        if line
    ]
    base_verb = copy.deepcopy(next(r for r in records if r["card_id"] == "wc_mksarbeeytde"))
    assert base_verb["headword"] == "писати"
    assert [r["reading"] for r in base_verb["stress"]["readings"]] == ["писа́ти"]
    assert any(p["state"] == "bound" for p in base_verb["aspect_partners"])

    dual_card = copy.deepcopy(base_verb)
    dual_card["card_id"] = "wc_dualhead0001"
    dual_card["headword"] = "також"
    dual_card["stress"] = {
        "state": "marked",
        "readings": [
            {"reading": "та́кож", "evidence": ["ulif_forms:4060136"]},
            {"reading": "тако́ж", "evidence": ["ulif_forms:4060136"]},
        ],
    }

    absent_card = copy.deepcopy(base_verb)
    absent_card["card_id"] = "wc_absenthead01"
    absent_card["headword"] = "бариста"
    absent_card["stress"] = {"state": "unresolved:ulif_entry_missing", "readings": []}

    class _PhraseReaders:
        def ulif_entries(self, lemma: str) -> list[dict[str, Any]]:
            if lemma == "будь ласка":
                return [
                    {
                        "id": 29489,
                        "headword": "будь ла́ска",
                        "label": "сполука",
                        "sha256": "c" * 64,
                        "status": "ok",
                        "gloss": "",
                    }
                ]
            return []

        def ulif_stressed_forms(self, form: str, *, allow_capitalized_head: bool = False) -> list[dict[str, Any]]:
            table = {
                "добре": [
                    {
                        "id": 989485,
                        "entry_id": 62126,
                        "headword": "до́бре",
                        "label": "прислівник",
                        "form": "добре",
                        "stressed": "до́бре",
                    }
                ],
                "вечір": [
                    {
                        "id": 449720,
                        "entry_id": 33722,
                        "headword": "ве́чір",
                        "label": "іменник",
                        "form": "вечір",
                        "stressed": "ве́чір",
                    }
                ],
                "добрий": [
                    {
                        "id": 131,
                        "entry_id": 10,
                        "headword": "до́брий",
                        "label": "прикметник",
                        "form": "добрий",
                        "stressed": "до́брий",
                    },
                    {
                        "id": 990161,
                        "entry_id": 62171,
                        "headword": "добри́ти",
                        "label": "дієслово",
                        "form": "добрий",
                        "stressed": "добри́й",
                    },
                ],
            }
            return table.get(form, [])

    pr = _PhraseReaders()
    exact_phrase = paradigm.resolve_phrase_stress(pr, "будь ласка")
    comp_phrase = paradigm.resolve_phrase_stress(pr, "на все добре")
    partial_phrase = paradigm.resolve_phrase_stress(pr, "добрий вечір")
    unres_phrase = paradigm.resolve_phrase_stress(pr, "добрий день")

    assert exact_phrase["state"] == "marked" and exact_phrase["mode"] == "exact_ulif_phrase"
    assert exact_phrase["readings"] == [{"reading": "будь ла́ска", "evidence": ["ulif_dictua_entries:29489"]}]
    assert comp_phrase["state"] == "marked" and comp_phrase["mode"] == "components"
    assert comp_phrase["readings"] == [{"reading": "на все до́бре", "evidence": ["ulif_forms:989485"]}]
    assert partial_phrase["state"] == "partial" and partial_phrase["display_reading"] == "добрий ве́чір"
    assert [c["token"] for c in partial_phrase["unresolved_components"]] == ["добрий"]
    assert unres_phrase["state"] == "unresolved:component_stress_unresolved"
    assert unres_phrase["display_reading"] == "добрий день"
    assert [c["token"] for c in unres_phrase["unresolved_components"]] == ["добрий"]

    waiting_rows = [
        {
            "card_id": "wc_pqvxdvae1sa2",
            "word": "будь ласка",
            "kind": "phrase",
            "lesson": 3,
            "reasons": ["phrase_no_vesum_entry"],
            "stress": exact_phrase,
        },
        {
            "card_id": "wc_ek639ayrzphc",
            "word": "на все добре",
            "kind": "phrase",
            "lesson": 1,
            "reasons": ["phrase_no_vesum_entry"],
            "stress": comp_phrase,
        },
        {
            "card_id": "wc_jq3e77hy75dc",
            "word": "добрий вечір",
            "kind": "phrase",
            "lesson": 1,
            "reasons": ["phrase_no_vesum_entry"],
            "stress": partial_phrase,
        },
        {
            "card_id": "wc_4s5z4pgnda9y",
            "word": "добрий день",
            "kind": "phrase",
            "lesson": 1,
            "reasons": ["phrase_no_vesum_entry"],
            "stress": unres_phrase,
        },
    ]
    html = preview.render_browse_page(
        [base_verb, dual_card, absent_card],
        waiting_rows,
        {"pins": {}},
        lessons={"wc_mksarbeeytde": 2, "wc_dualhead0001": 9, "wc_absenthead01": 10},
        finished_ids={"wc_mksarbeeytde"},
    )
    doc = _parse_html(html)

    # Single reading on paired verb displays marked heading while keeping plain ID, data-forms, and data-search.
    verb_el = doc.find(tag="article", elem_id="wc_mksarbeeytde")
    assert verb_el is not None
    verb_h2 = verb_el.find(tag="h2")
    assert verb_h2 is not None and verb_h2.visible_text() == "писа́ти"
    assert verb_el.attrs.get("data-forms") == "писати"
    assert "писати" in (verb_el.attrs.get("data-search") or "")
    assert "\u0301" not in (verb_el.attrs.get("data-search") or "")

    # Dual reading and absent reading leave heading unmarked and record a visible audit note in closed wc-audit.
    for cid, plain_hw, expected_audit_fragment in (
        ("wc_dualhead0001", "також", "кілька варіантів"),
        ("wc_absenthead01", "бариста", "Заголовок без знака наголосу:"),
    ):
        el = doc.find(tag="article", elem_id=cid)
        assert el is not None
        h2 = el.find(tag="h2")
        assert h2 is not None and h2.visible_text() == plain_hw
        audit = el.find(tag="details", cls="wc-audit")
        assert audit is not None and "open" not in audit.attrs
        assert expected_audit_fragment in audit.visible_text()

    # Phrases: exact ULIF, unambiguous components, partial, and unresolved keep plain anchors/search and visible audit notes.
    for cid, expected_h2, plain_search, expected_audit_fragment in (
        ("wc_pqvxdvae1sa2", "будь ла́ска", "будь ласка", "Наголос:"),
        ("wc_ek639ayrzphc", "на все до́бре", "на все добре", "Наголос:"),
        ("wc_jq3e77hy75dc", "добрий ве́чір", "добрий вечір", "Наголос вислову потребує перевірки:"),
        ("wc_4s5z4pgnda9y", "добрий день", "добрий день", "Наголос вислову потребує перевірки:"),
    ):
        el = doc.find(tag="article", elem_id=cid)
        assert el is not None
        h2 = el.find(tag="h2")
        assert h2 is not None and h2.visible_text() == expected_h2
        assert plain_search in (el.attrs.get("data-search") or "")
        assert "\u0301" not in (el.attrs.get("data-search") or "")
        audit = el.find(tag="details", cls="wc-audit")
        assert audit is not None and "open" not in audit.attrs
        assert expected_audit_fragment in audit.visible_text()
    assert "ulif_dictua_entries:" not in html
    assert "ulif_forms:" not in html


def test_selected_div_redirect_puts_explanation_first_holds_unresolved_and_preserves_intra_article():
    """Defect class: selected «Див.» lead hides sourced explanation behind redirect, skips hold on missing target, or alters self-reference."""
    records = [
        json.loads(line)
        for line in (words.ROOT / "registry/atlas/a1-v9/records.jsonl").read_text().splitlines()
        if line
    ]
    base_card = copy.deepcopy(records[0])
    base_card["publication"] = {"status": "ready", "blockers": [], "blocked_cells": [], "holds": [], "notices": []}
    base_card["identity"]["dictionary"] = {
        "source": "sum20_mirror_articles",
        "id": 39871,
        "sha256": "a" * 64,
        "partition": "article",
        "redirect": None,
    }
    admitted_ex = [
        {
            "state": "admitted",
            "text": "Вона канадка.",
            "sense_id": "s1",
            "attribution": "Підручник",
            "passage": {"table": "textbooks", "id": 1, "span": [0, 13], "source_file": "1-klas-ukrmova-2023"},
            "review": {"id": "rev-1", "reviewer_model": "gpt-6.2-sol"},
        }
    ]

    # 1. Resolved external «Див.» lead: explanation renders before redirect, both citations preserved in wc-audit.
    orig_def = "Див. кана́дці."
    target_def = "Населення Канади."
    resolved_card = copy.deepcopy(base_card)
    resolved_card["card_id"] = "wc_e4z1pzzscypr"
    resolved_card["headword"] = "канадка"
    resolved_card["stress"] = {"state": "marked", "readings": [{"reading": "кана́дка", "evidence": ["ulif_forms:1"]}]}
    resolved_card["senses"] = [
        {
            "sense_id": "s1",
            "number": 1,
            "definition": orig_def,
            "qualifier": "",
            "government": [],
            "cross_reference": {
                "status": "resolved",
                "choice": "only",
                "meanings": [
                    {
                        "target": "канадці",
                        "sense_number": 1,
                        "definition": target_def,
                        "definition_locator": "slovnyk_me_entries:195607 [70:87]",
                        "source": "slovnyk_me_entries",
                        "source_label": "ВТС (slovnyk.me)",
                        "id": 195607,
                    }
                ],
            },
        }
    ]
    resolved_card["views"] = {"a1": {"sense_id": "s1", "lesson": 8}}
    resolved_card["examples"] = admitted_ex
    fin_ok, reasons_ok = build.evaluate_card(
        resolved_card, {"sense_approved": True, "admitted_examples": 1, "reasons": []}
    )
    assert fin_ok is True and reasons_ok == []

    # 2. Unresolved external «Див.» lead (even when cross_reference is absent): held with sense_reference_missing.
    unresolved_card = copy.deepcopy(resolved_card)
    unresolved_card["card_id"] = "wc_divmissing01"
    unresolved_card["senses"][0].pop("cross_reference")
    fin_miss, reasons_miss = build.evaluate_card(
        unresolved_card, {"sense_approved": True, "admitted_examples": 1, "reasons": []}
    )
    assert fin_miss is False and "sense_reference_missing" in reasons_miss

    # 3. Intra-article «Див.» (self headword and `у 1 знач.`): no external redirect attached, not held, existing layout preserved.
    assert build.parse_cross_reference("Див. у 1 знач.", "noun") is None
    # Defect class: a pointer in another wording counts as an explanation, and the card shows only «Вищ. ст. до …».
    for wording, target in (
        ("Вищ. ст. до дешевий.", "дешевий"),
        ("Найвищ. ст. до добрий.", "добрий"),
        ("Прикм. до схід¹; протилежне західний.", "схід"),
        ("Підсил. до цей; ось цей.", "цей"),
    ):
        parsed = build.parse_cross_reference(wording, "adj")
        assert parsed is not None and parsed[0] == target
    self_card = copy.deepcopy(base_card)
    self_card["card_id"] = "wc_divself00001"
    self_card["headword"] = "канадка"
    self_card["senses"] = [
        {"sense_id": "s1", "number": 1, "definition": "Див. канадка 2.", "qualifier": "", "government": []},
        {"sense_id": "s2", "number": 2, "definition": "Тепла куртка.", "qualifier": "", "government": []},
    ]
    self_card["views"] = {"a1": {"sense_id": "s1", "lesson": 8}}
    self_card["examples"] = admitted_ex
    fin_self, reasons_self = build.evaluate_card(
        self_card, {"sense_approved": True, "admitted_examples": 1, "reasons": []}
    )
    assert fin_self is True and reasons_self == []

    html = preview.render_browse_page(
        [resolved_card, unresolved_card, self_card],
        [{"card_id": unresolved_card["card_id"], "word": "канадка", "lesson": 8, "reasons": reasons_miss}],
        {"pins": {}},
        lessons={resolved_card["card_id"]: 8, unresolved_card["card_id"]: 8, self_card["card_id"]: 8},
        finished_ids={resolved_card["card_id"], self_card["card_id"]},
    )
    doc = _parse_html(html)
    assert "slovnyk_me_entries" not in html and "sum20_mirror_articles" not in html

    res_el = doc.find(tag="article", elem_id="wc_e4z1pzzscypr")
    assert res_el is not None and res_el.attrs.get("data-state") == "finished"
    lead = res_el.find(tag="div", cls="wc-lesson-sense")
    assert lead is not None
    def_p = lead.find(tag="p", cls="wc-lesson-def")
    ref_p = lead.find(tag="p", cls="wc-ref-def")
    assert def_p is not None and ref_p is not None and def_p.order < ref_p.order
    assert def_p.visible_text() == target_def
    assert orig_def in ref_p.visible_text()
    audit = res_el.find(tag="details", cls="wc-audit")
    assert audit is not None and "open" not in audit.attrs
    audit_text = audit.visible_text()
    assert orig_def in audit_text
    assert "СУМ-20 (дзеркало)" in audit_text
    assert "Великий тлумачний словник (ВТС)" in audit_text

    unres_el = doc.find(tag="article", elem_id="wc_divmissing01")
    assert unres_el is not None and unres_el.attrs.get("data-state") == "waiting"
    unres_lead = unres_el.find(tag="div", cls="wc-lesson-sense")
    assert unres_lead is not None
    assert unres_lead.find(tag="p", cls="wc-lesson-def") is None
    assert orig_def in unres_lead.visible_text()

    # Also verify standalone render_card holds an unresolved external «Див.» card without caller overrides.
    standalone_doc = _parse_html(preview.render_card(unresolved_card))
    standalone_art = standalone_doc.find(tag="article", elem_id="wc_divmissing01")
    assert standalone_art is not None and standalone_art.attrs.get("data-state") == "waiting"

    self_el = doc.find(tag="article", elem_id="wc_divself00001")
    assert self_el is not None and self_el.attrs.get("data-state") == "finished"
    self_lead = self_el.find(tag="div", cls="wc-lesson-sense")
    assert self_lead is not None
    assert "Див. канадка 2." in self_lead.visible_text()
    assert self_lead.find(tag="p", cls="wc-ref-def") is None


@pytest.mark.usefixtures("published_order")
def test_damaged_mirror_conjunction_decide_and_build_replay_binds_vts_and_rejects_stale_mirror(tmp_path: Path):
    """Defect class: decide/build fails to bind VTS fallback for a damaged mirror conjunction or still accepts stale mirror digests."""
    mirror_text = (
        "проте ПРОТЕ́. 1. спол. протиставний. Виражає протиставний зв'язок між сурядними частинами "
        "складного реченнями або однорідними членами речення; але, та, однак. "
        "2. присл., у знач. вставн. сл. Незважаючи на це, все ж, все-таки. "
        "Джерело: Словник української мови (СУМ-20) на Slovnyk.me"
    )
    vts_text = (
        "проте проте́ 1》 спол., також у сполуч. зі спол. а, та. Виражає протиставний зв'язок між "
        "сурядними реченнями або однорідними членами речення; але, та, однак. "
        "2》 присл., у знач. вставн. сл. Незважаючи на це, все ж, все-таки. "
        "Джерело: Великий тлумачний словник сучасної української мови на Slovnyk.me"
    )
    vts_def = "Виражає протиставний зв'язок між сурядними реченнями або однорідними членами речення; але, та, однак."
    stale_mirror_def = "Виражає протиставний зв'язок між сурядними частинами складного реченнями або однорідними членами речення; але, та, однак."

    class _ProteBuildReaders:
        def pins(self) -> dict[str, str]:
            return {"sources_generation": "test", "vesum_build_sha256": "0" * 64, "stress_oracle_sha256": "0" * 64}

        def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if entry_id == 323467:
                return [
                    {
                        "id": 1,
                        "entry_id": 323467,
                        "form": "проте",
                        "lemma": "проте",
                        "pos": "conj",
                        "tags": "conj:coord",
                    }
                ]
            if entry_id == 323466:
                return [
                    {"id": 2, "entry_id": 323466, "form": "проте", "lemma": "проте", "pos": "adv", "tags": "adv:insert"}
                ]
            return []

        def lemma_entries(self, lemma: str, pos: str) -> list[int]:
            if lemma == "проте" and pos == "conj":
                return [323467]
            if lemma == "проте" and pos == "adv":
                return [323466]
            return []

        def analyses(self, form: str) -> list[dict[str, Any]]:
            return {
                "складного": [
                    {
                        "id": 10,
                        "entry_id": 10,
                        "form": "складного",
                        "lemma": "складний",
                        "pos": "adj",
                        "tags": "adj:n:v_rod",
                    }
                ],
                "реченнями": [
                    {
                        "id": 11,
                        "entry_id": 11,
                        "form": "реченнями",
                        "lemma": "речення",
                        "pos": "noun",
                        "tags": "noun:inanim:p:v_oru",
                    }
                ],
                "сурядними": [
                    {
                        "id": 12,
                        "entry_id": 12,
                        "form": "сурядними",
                        "lemma": "сурядний",
                        "pos": "adj",
                        "tags": "adj:p:v_oru",
                    }
                ],
            }.get(form, [])

        def ulif_entries(self, lemma: str) -> list[dict[str, Any]]:
            if lemma != "проте":
                return []
            return [
                {
                    "id": 188240,
                    "headword": "проте́",
                    "label": "сполучник",
                    "sha256": "u" * 64,
                    "status": "ok",
                    "gloss": "",
                },
                {
                    "id": 188241,
                    "headword": "проте́",
                    "label": "прислівник",
                    "sha256": "v" * 64,
                    "status": "ok",
                    "gloss": "",
                },
            ]

        def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if entry_id == 188240:
                return [{"id": 3282000, "form": "проте", "stressed": "проте́", "tags": [], "variant": 1}]
            if entry_id == 188241:
                return [{"id": 3282001, "form": "проте", "stressed": "проте́", "tags": ["adv"], "variant": 1}]
            return []

        def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
            return {
                "state": "marked",
                "reason": None,
                "readings": [{"reading": "проте́", "evidence": ["ulif_forms:3282000"]}],
            }

        def sum20_official(self, key: str) -> list[dict[str, Any]]:
            return []

        def sum20_mirror(self, key: str) -> list[dict[str, Any]]:
            if key != "проте":
                return []
            return [
                {
                    "table": "sum20_mirror_articles",
                    "id": 106735,
                    "headword": "проте",
                    "article_text": mirror_text,
                    "sha256": sources.text_sha256(mirror_text),
                }
            ]

        def vts(self, key: str) -> list[dict[str, Any]]:
            if key != "проте":
                return []
            return [
                {
                    "table": "slovnyk_me_entries",
                    "id": 9669,
                    "article_text": vts_text,
                    "sha256": sources.text_sha256(vts_text),
                }
            ]

    readers = _ProteBuildReaders()
    words_doc = {
        "rows": [
            {
                "card_id": "wc_zrpwz8c4j8t8",
                "word": "проте",
                "pos": "conj",
                "entry": 323467,
                "kind": "word",
                "lesson": 54,
            },
            {
                "card_id": "wc_proteadv0001",
                "word": "проте",
                "pos": "adv",
                "entry": 323466,
                "kind": "word",
                "lesson": 54,
            },
        ]
    }
    words_path = tmp_path / "words.json"
    words_path.write_text(json.dumps(words_doc, ensure_ascii=False))

    compiled_conj = build.compile_word_card(readers, words_doc["rows"][0], None, {}, {})
    assert compiled_conj is not None
    assert compiled_conj["identity"]["dictionary"]["source"] == "slovnyk_me_entries"
    assert compiled_conj["identity"]["dictionary"]["id"] == 9669
    assert compiled_conj["identity"]["dictionary"]["partition"] == "s1"
    link_sha = examples.meaning_form_link(compiled_conj["identity"])

    # 1. Stale mirror digest is rejected by normal `decide`.
    stale_picks = tmp_path / "stale_picks.json"
    stale_review = tmp_path / "stale_review.json"
    stale_payload = {
        "rows": [
            {
                "card_id": "wc_zrpwz8c4j8t8",
                "word": "проте",
                "entry": 323467,
                "sense_id": "s1",
                "definition_sha256": sources.text_sha256(stale_mirror_def),
                "meaning_form_link_sha256": link_sha,
                "examples": [],
            }
        ]
    }
    stale_bytes = json.dumps(stale_payload, ensure_ascii=False).encode()
    stale_picks.write_bytes(stale_bytes)
    stale_review.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_zrpwz8c4j8t8",
                        "word": "проте",
                        "entry": 323467,
                        "sense": "approve",
                        "sense_id": "s1",
                        "definition_sha256": sources.text_sha256(stale_mirror_def),
                        "meaning_form_link_sha256": link_sha,
                        "examples": [],
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    _, skipped_stale = decisions.decide(
        stale_picks,
        stale_review,
        tmp_path / "stale_out.json",
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high", "task": "pick-1"},
        approved_by_override={"model": "gpt-6.2-sol", "task": "rev-1"},
        picks_sha256=hashlib.sha256(stale_bytes).hexdigest(),
        decisions_dir=tmp_path / "empty_dec",
        root=tmp_path,
    )
    assert [s["reason"] for s in skipped_stale] == ["definition_digest_mismatch"]

    # 2. Exact VTS sense passes normal `decide` and replays cleanly in `build_course`, while separate adv stays mirror s2.
    good_picks = tmp_path / "good_picks.json"
    good_review = tmp_path / "good_review.json"
    dec_dir = tmp_path / "decisions"
    dec_dir.mkdir()
    good_payload = {
        "rows": [
            {
                "card_id": "wc_zrpwz8c4j8t8",
                "word": "проте",
                "entry": 323467,
                "sense_id": "s1",
                "definition_sha256": sources.text_sha256(vts_def),
                "meaning_form_link_sha256": link_sha,
                "examples": [],
            }
        ]
    }
    good_bytes = json.dumps(good_payload, ensure_ascii=False).encode()
    good_picks.write_bytes(good_bytes)
    good_review.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "card_id": "wc_zrpwz8c4j8t8",
                        "word": "проте",
                        "entry": 323467,
                        "sense": "approve",
                        "sense_id": "s1",
                        "definition_sha256": sources.text_sha256(vts_def),
                        "meaning_form_link_sha256": link_sha,
                        "examples": [],
                    }
                ]
            },
            ensure_ascii=False,
        )
    )
    doc, skipped = decisions.decide(
        good_picks,
        good_review,
        dec_dir / "batch.json",
        readers,
        words_doc,
        picked_by_override={"model": "gemini-4-neon-high", "task": "pick-1"},
        approved_by_override={"model": "gpt-6.2-sol", "task": "rev-1"},
        picks_sha256=hashlib.sha256(good_bytes).hexdigest(),
        decisions_dir=dec_dir,
        root=tmp_path,
    )
    assert skipped == [] and "wc_zrpwz8c4j8t8" in doc["cards"]

    out_dir = tmp_path / "out"
    build.build_course(tmp_path, readers, out_dir, words_path=words_path, decisions_dir=dec_dir)
    built = {
        c["card_id"]: c
        for c in (json.loads(line) for line in (out_dir / "cards.jsonl").read_text().splitlines() if line)
    }
    assert built["wc_zrpwz8c4j8t8"]["views"]["a1"]["sense_id"] == "s1"
    assert built["wc_zrpwz8c4j8t8"]["identity"]["dictionary"]["source"] == "slovnyk_me_entries"
    assert built["wc_zrpwz8c4j8t8"]["identity"]["dictionary"]["id"] == 9669
    assert built["wc_proteadv0001"]["identity"]["dictionary"]["source"] == "sum20_mirror_articles"
    assert built["wc_proteadv0001"]["identity"]["dictionary"]["partition"] == "s2"


def test_defect1_and_2_build_and_decisions_refuse_imperfective_lead_and_reopen_wrong_government(tmp_path: Path) -> None:
    """Defect class (Points 1 & 2): stale imperfective sense accepted on perfective verb, or card with repaired inflection-as-government stays finished without re-verification."""
    from scripts.atlas.a1_v9 import paradigm

    podzvonyty_mirror = (
        "подзвонити ПОДЗВОНИ́ТИ, ню́, ниш, док. 1. без прям. дод. Док. до дзвони́ти. "
        "2. кого. Ви́кликати дзвінком. Джерело: СУМ-20"
    )
    shcho_mirror = "що ЩО¹, чого́, дав. чому́, займ. пит. і віднос. 1. Питання про неістоту. Джерело: СУМ-20"
    velykyi_mirror = (
        "великий ВЕЛИ́КИЙ, а, е. 1. Значний за розмірами. "
        "// у знач. ім. вели́ке, кого, с. Щось значуще, величне. Джерело: СУМ-20"
    )
    liubyty_mirror = "любити ЛЮБИ́ТИ, люблю́, лю́биш, недок., кого, що. 1. Почувати глибоку відданість. Джерело: СУМ-20"

    class _Def12Readers:
        def pins(self) -> dict[str, str]:
            return {"sources_generation": "test", "vesum_build_sha256": "0" * 64, "stress_oracle_sha256": "0" * 64}

        def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
            return {
                101: [
                    {
                        "id": 1,
                        "entry_id": 101,
                        "form": "подзвонити",
                        "lemma": "подзвонити",
                        "pos": "verb",
                        "tags": "verb:perf:inf",
                    },
                    {
                        "id": 2,
                        "entry_id": 101,
                        "form": "подзвоню",
                        "lemma": "подзвонити",
                        "pos": "verb",
                        "tags": "verb:perf:futr:s:1",
                    },
                    {
                        "id": 3,
                        "entry_id": 101,
                        "form": "подзвонив",
                        "lemma": "подзвонити",
                        "pos": "verb",
                        "tags": "verb:perf:past:m",
                    },
                    {
                        "id": 4,
                        "entry_id": 101,
                        "form": "подзвони",
                        "lemma": "подзвонити",
                        "pos": "verb",
                        "tags": "verb:perf:impr:s:2",
                    },
                ],
                102: [
                    {
                        "id": 10,
                        "entry_id": 102,
                        "form": "що",
                        "lemma": "що",
                        "pos": "pron",
                        "tags": "noun:inanim:n:v_naz:pron:int:rel",
                    },
                    {
                        "id": 11,
                        "entry_id": 102,
                        "form": "чого",
                        "lemma": "що",
                        "pos": "pron",
                        "tags": "noun:inanim:n:v_rod:pron:int:rel",
                    },
                ],
                103: [
                    {
                        "id": 20,
                        "entry_id": 103,
                        "form": "великий",
                        "lemma": "великий",
                        "pos": "adj",
                        "tags": "adj:m:v_naz:compb",
                    },
                    {
                        "id": 21,
                        "entry_id": 103,
                        "form": "великого",
                        "lemma": "великий",
                        "pos": "adj",
                        "tags": "adj:m:v_rod:compb",
                    },
                ],
                104: [
                    {
                        "id": 30,
                        "entry_id": 104,
                        "form": "любити",
                        "lemma": "любити",
                        "pos": "verb",
                        "tags": "verb:imperf:inf",
                    },
                    {
                        "id": 31,
                        "entry_id": 104,
                        "form": "люблю",
                        "lemma": "любити",
                        "pos": "verb",
                        "tags": "verb:imperf:pres:s:1",
                    },
                    {
                        "id": 32,
                        "entry_id": 104,
                        "form": "любив",
                        "lemma": "любити",
                        "pos": "verb",
                        "tags": "verb:imperf:past:m",
                    },
                    {
                        "id": 33,
                        "entry_id": 104,
                        "form": "люби",
                        "lemma": "любити",
                        "pos": "verb",
                        "tags": "verb:imperf:impr:s:2",
                    },
                ],
            }.get(entry_id, [])

        def lemma_entries(self, lemma: str, pos: str) -> list[int]:
            return {
                ("подзвонити", "verb"): [101],
                ("що", "pron"): [102],
                ("великий", "adj"): [103],
                ("любити", "verb"): [104],
            }.get((lemma, pos), [])

        def analyses(self, form: str) -> list[dict[str, Any]]:
            return {
                "дзвонити": [
                    {
                        "id": 901,
                        "entry_id": 901,
                        "form": "дзвонити",
                        "lemma": "дзвонити",
                        "pos": "verb",
                        "tags": "verb:imperf:inf",
                    }
                ],
                "викликати": [
                    {
                        "id": 902,
                        "entry_id": 902,
                        "form": "викликати",
                        "lemma": "викликати",
                        "pos": "verb",
                        "tags": "verb:perf:inf",
                    }
                ],
            }.get(form, [])

        def ulif_entries(self, lemma: str) -> list[dict[str, Any]]:
            return {
                "подзвонити": [
                    {
                        "id": 1010,
                        "headword": "подзвони́ти",
                        "label": "дієслово доконаного виду",
                        "sha256": "a" * 64,
                        "status": "ok",
                        "gloss": "",
                    }
                ],
                "що": [
                    {
                        "id": 1020,
                        "headword": "що",
                        "label": "займенник",
                        "sha256": "b" * 64,
                        "status": "ok",
                        "gloss": "",
                    }
                ],
                "великий": [
                    {
                        "id": 1030,
                        "headword": "вели́кий",
                        "label": "прикметник",
                        "sha256": "c" * 64,
                        "status": "ok",
                        "gloss": "",
                    }
                ],
                "любити": [
                    {
                        "id": 1040,
                        "headword": "люби́ти",
                        "label": "дієслово недоконаного виду",
                        "sha256": "d" * 64,
                        "status": "ok",
                        "gloss": "",
                    }
                ],
                "викликати": [
                    {
                        "id": 1050,
                        "headword": "ви́кликати",
                        "label": "дієслово доконаного виду",
                        "sha256": "e" * 64,
                        "status": "ok",
                        "gloss": "",
                    }
                ],
            }.get(lemma, [])

        def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
            stressed = {
                "подзвонити": "подзвони́ти",
                "подзвоню": "подзвоню́",
                "подзвонив": "подзвони́в",
                "подзвони": "подзвони́",
                "чого": "чого́",
                "великий": "вели́кий",
                "великого": "вели́кого",
                "любити": "люби́ти",
                "люблю": "люблю́",
                "любив": "люби́в",
                "люби": "люби́",
            }
            eid_map = {1010: 101, 1020: 102, 1030: 103, 1040: 104}
            if entry_id not in eid_map:
                return []
            return [
                {
                    "id": r["id"],
                    "form": r["form"],
                    "stressed": stressed.get(r["form"], r["form"]),
                    "tags": r["tags"].split(":")[2:],
                    "variant": 1,
                }
                for r in self.entry_forms(eid_map[entry_id])
            ]

        def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
            if paradigm.syllables(form) <= 1:
                return {"state": "none", "reason": None, "readings": []}
            stressed = {
                "подзвонити": "подзвони́ти",
                "подзвоню": "подзвоню́",
                "подзвонив": "подзвони́в",
                "подзвони": "подзвони́",
                "чого": "чого́",
                "великий": "вели́кий",
                "великого": "вели́кого",
                "любити": "люби́ти",
                "люблю": "люблю́",
                "любив": "люби́в",
                "люби": "люби́",
            }
            reading = stressed.get(form, form + "́")
            return {"state": "marked", "reason": None, "readings": [{"reading": reading, "evidence": ["ulif_forms:1"]}]}

        def sum20_official(self, key: str) -> list[dict[str, Any]]:
            return []

        def sum20_mirror(self, key: str) -> list[dict[str, Any]]:
            data = {
                "подзвонити": (88890, podzvonyty_mirror),
                "що": (161890, shcho_mirror),
                "великий": (13054, velykyi_mirror),
                "любити": (50393, liubyty_mirror),
            }
            if key not in data:
                return []
            aid, text = data[key]
            return [
                {
                    "table": "sum20_mirror_articles",
                    "id": aid,
                    "headword": key,
                    "article_text": text,
                    "sha256": sources.text_sha256(text),
                }
            ]

        def anna_pairs(self) -> dict[str, Any]:
            return {}

        def verb_derivatives(self, lemma: str) -> dict[str, list[dict[str, Any]]]:
            return {"adjp": [], "advp": []}

        def vts(self, key: str) -> list[dict[str, Any]]:
            if key == "дзвонити":
                text = (
                    "дзвонити дзвони́ти дзвоню, дзвониш, недок. "
                    "1》 Викликати звуки, ударяючи в дзвін. "
                    "2》 Викликати до телефону дзвінком телефонного апарата; говорити по телефону. Джерело: ВТС"
                )
                return [
                    {
                        "table": "slovnyk_me_entries",
                        "id": 2050,
                        "headword": "дзвонити",
                        "article_text": text,
                        "sha256": sources.text_sha256(text),
                    }
                ]
            return []

    class _Def12Aux:
        class _AuxStress:
            def helper(self, form: str, tags: str | None, lemma: str | None = None) -> dict[str, Any]:
                if paradigm.syllables(form) <= 1:
                    return {"state": "none", "readings": []}
                return {"state": "marked", "readings": [{"reading": form + "́", "evidence": ["ulif_forms:1"]}]}

        def __init__(self) -> None:
            self.stress = self._AuxStress()
            self.forms = {
                ("futr", "s:1"): "буду",
                ("futr", "s:2"): "будеш",
                ("futr", "s:3"): "буде",
                ("futr", "p:1"): "будемо",
                ("futr", "p:2"): "будете",
                ("futr", "p:3"): "будуть",
                ("past", "m"): "був",
                ("past", "f"): "була",
                ("past", "n"): "було",
                ("past", "p"): "були",
            }

        def form(self, key: tuple[str, str]) -> dict[str, str] | None:
            return {"form": self.forms[key], "tags": "verb:imperf"} if key in self.forms else None

    readers = _Def12Readers()
    aux = _Def12Aux()
    rows = [
        {"card_id": "wc_podzv0000101", "word": "подзвонити", "pos": "verb", "entry": 101, "kind": "word", "lesson": 10},
        {"card_id": "wc_shcho0000102", "word": "що", "pos": "pron", "entry": 102, "kind": "word", "lesson": 1},
        {"card_id": "wc_velyk0000103", "word": "великий", "pos": "adj", "entry": 103, "kind": "word", "lesson": 3},
        {"card_id": "wc_liuby0000104", "word": "любити", "pos": "verb", "entry": 104, "kind": "word", "lesson": 5},
    ]
    compiled = {r["word"]: build.compile_word_card(readers, r, None, {}, {}, get_aux=lambda: aux) for r in rows}
    assert all(compiled.values())

    # 1. «Док. до X» imports partner senses as candidate_only (hidden on unapproved cards/browse pages).
    # Acceptance requires an admitted example containing the perfective verb itself:
    # - подзвонити hides unapproved дзвонити candidates while showing own s2 («кого. Ви́кликати дзвінком.»),
    #   refuses telephone s1:s2 without a perfective example, and accepts s1:s2 WITH an admitted perfective example
    #   (rendering the shared-pair line and both source citations); own s2 passes without a shared-pair line.
    # - написати refuses «can write» (s1.5) and «is a writer» (s4) without a perfective example (or with an
    #   imperfective-only example), and accepts «to put down in writing» (s1) WITH an admitted perfective example.
    podz_card = copy.deepcopy(compiled["подзвонити"])
    assert podz_card is not None
    assert "held:perfective_sense_missing" not in podz_card["publication"]["holds"]
    assert [s["sense_id"] for s in podz_card["senses"]] == ["s1:s1", "s1:s2", "s2"]
    podz_tel = next(s for s in podz_card["senses"] if s["sense_id"] == "s1:s2")
    podz_s2 = next(s for s in podz_card["senses"] if s["sense_id"] == "s2")
    assert podz_tel.get("candidate_only") is True and podz_s2.get("candidate_only") is None
    podz_link = examples.meaning_form_link(podz_card["identity"])
    # Before lesson approval, unapproved candidate_only senses of дзвонити are hidden on the rendered card,
    # own s2 stays visible, and the card waits with «значення для уроку ще не вибрано».
    podz_wait_html = preview.render_card(podz_card, lesson=64, finished=False, waiting_reasons=["sense_not_chosen"])
    podz_wait_el = _parse_html(podz_wait_html)
    assert podz_wait_el.find(tag="p", cls="wc-shared-sense") is None
    assert "телефону" not in podz_wait_html
    assert "Ви́кликати дзвінком." in podz_wait_html

    # Without an admitted perfective example, candidate_only telephone sense s1:s2 is REFUSED.
    tel_dec_no_ex = {
        "word": "подзвонити",
        "entry": 101,
        "sense_id": "s1:s2",
        "definition_sha256": sources.text_sha256(podz_tel["definition"]),
        "meaning_form_link_sha256": podz_link,
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
        "examples": [],
    }
    podz_no_ex_copy = copy.deepcopy(podz_card)
    res_tel_no_ex = decisions.apply_decision(
        podz_no_ex_copy, tel_dec_no_ex, readers, {"подзвонити", "подзвоню", "подзвонив", "подзвони"}
    )
    assert res_tel_no_ex["sense_approved"] is False
    assert "decision_partner_sense_requires_perfective_example" in res_tel_no_ex["reasons"]
    assert podz_no_ex_copy["views"]["a1"].get("sense_id") is None

    # With an admitted example containing the perfective verb itself, telephone s1:s2 is ACCEPTED and renders
    # the shared-pair line and both source citations.
    podz_ex_text = "Він подзвонив мамі додому."
    podz_ex_sha = sources.text_sha256(podz_ex_text)
    podz_passage = {"table": "textbooks", "id": 99911, "span": [0, len(podz_ex_text)], "chunk_sha256": podz_ex_sha}

    class _DokExReaders:
        def __init__(self, text_map: dict[int, str], analysis_map: dict[str, list[dict[str, Any]]]) -> None:
            self._texts = text_map
            self._analyses = analysis_map
            self.sources = self

        def execute(self, _sql: str, params: tuple[Any, ...]) -> Any:
            pid = int(params[0])
            text = self._texts.get(pid)

            class _Cur:
                def fetchone(self) -> tuple[Any, ...] | None:
                    if text is None:
                        return None
                    return (pid, f"tb-{pid}", "grade-3-ukrainian", "3", "Читанка", "Автор", "Автор", text)

            return _Cur()

        def analyses(self, word: str) -> list[dict[str, Any]]:
            return self._analyses.get(word, [])

        def puls_level(self, lemma: str) -> str | None:
            return "A1"

    podz_ex_readers = _DokExReaders(
        {99911: podz_ex_text},
        {
            "він": [{"lemma": "він", "pos": "pron", "tags": "noun:anim:m:v_naz:pron:pers:3"}],
            "подзвонив": [{"lemma": "подзвонити", "pos": "verb", "tags": "verb:perf:past:m"}],
            "мамі": [{"lemma": "мама", "pos": "noun", "tags": "noun:anim:f:v_dav"}],
            "додому": [{"lemma": "додому", "pos": "adv", "tags": "adv"}],
        },
    )
    podz_ready_copy = copy.deepcopy(podz_card)
    podz_ready_copy["publication"]["status"] = "ready"
    podz_ready_copy["publication"]["blockers"] = []
    tel_dec_with_ex = {
        **tel_dec_no_ex,
        "_file_sha256": "b" * 64,
        "examples": [
            {
                "text": podz_ex_text,
                "passage": podz_passage,
                "value_sha256": decisions.decision_example_digest(
                    podz_ready_copy["card_id"],
                    101,
                    "s1:s2",
                    tel_dec_no_ex["definition_sha256"],
                    podz_ex_text,
                    podz_passage,
                    podz_link,
                ),
            }
        ],
    }
    res_tel = decisions.apply_decision(
        podz_ready_copy, tel_dec_with_ex, podz_ex_readers, {"подзвонити", "подзвоню", "подзвонив", "подзвони"}
    )
    assert res_tel["sense_approved"] is True and res_tel["admitted_examples"] == 1
    tel_html = preview.render_card(podz_ready_copy, lesson=64, finished=True, waiting_reasons=[])
    tel_el = _parse_html(tel_html)
    tel_shared_p = tel_el.find(tag="p", cls="wc-shared-sense")
    assert tel_shared_p is not None
    assert "дзвонити (недок.)" in tel_shared_p.visible_text() and "подзвонити (док.)" in tel_shared_p.visible_text()
    tel_audit_ref = next(
        (li for li in tel_el.find_all(tag="li") if li.attrs.get("data-check") == "shared-partner-ref"),
        None,
    )
    assert tel_audit_ref is not None and tel_audit_ref.attrs.get("data-citations") == "2"

    # написати: «can write» (s1.5) and «is a writer» (s4) are refused without a perfective example (or with
    # an imperfective-only sentence «Він писав книжки.»), while «to put down in writing» (s1) is accepted
    # together with an admitted perfective example «Він написав листа.».
    napys_card: dict[str, Any] = {
        "card_id": "wc_napys00001",
        "headword": "написати",
        "grammar": {"pos": "verb", "pos_label": "дієслово", "aspect": "perf", "aspect_label": "доконаний вид"},
        "identity": {
            "vesum_entry_ids": [201],
            "ulif": {"state": "bound", "ulif_entry_id": 2010},
            "dictionary": {"source": "sum20_mirror_articles", "id": 60956, "sha256": "c" * 64, "partition": "article"},
        },
        "dictionary_header": {
            "text": "НАПИСА́ТИ, ишу́, и́шеш, кого, що.",
            "government": [],
            "labels": [],
            "shared_aspect_pair": {
                "imperf": "писати",
                "perf": "написати",
                "locator": "sum20_mirror_articles:60956 [43:59]",
            },
        },
        "senses": [
            {
                "sense_id": "s1",
                "number": 1,
                "qualifier": "",
                "definition": "Зображувати рукою на папері графічні знаки.",
                "government": [],
                "aspect_scope": "shared_pair",
                "candidate_only": True,
                "partner_ref": {
                    "target": "писати",
                    "from_sense_id": "s1",
                    "from_definition": "Док. до писа́ти.",
                    "from_locator": "sum20_mirror_articles:60956 [43:59]",
                    "target_source": "sum20_mirror_articles",
                    "target_id": 85858,
                    "target_partition": "article",
                    "target_sense_id": "s1",
                    "target_locator": "sum20_mirror_articles:85858 [55:100]",
                    "target_sha256": "d" * 64,
                },
            },
            {
                "sense_id": "s1.5",
                "number": 1,
                "qualifier": "",
                "definition": "Володіти письмом якої-небудь мови.",
                "government": [],
                "aspect_scope": "shared_pair",
                "candidate_only": True,
                "partner_ref": {
                    "target": "писати",
                    "from_sense_id": "s1",
                    "from_definition": "Док. до писа́ти.",
                    "from_locator": "sum20_mirror_articles:60956 [43:59]",
                    "target_source": "sum20_mirror_articles",
                    "target_id": 85858,
                    "target_partition": "article",
                    "target_sense_id": "s1.5",
                    "target_locator": "sum20_mirror_articles:85858 [1316:1355]",
                    "target_sha256": "d" * 64,
                },
            },
            {
                "sense_id": "s4",
                "number": 4,
                "qualifier": "",
                "definition": "Займатися літературною діяльністю, бути письменником.",
                "government": [],
                "aspect_scope": "shared_pair",
                "candidate_only": True,
                "partner_ref": {
                    "target": "писати",
                    "from_sense_id": "s1",
                    "from_definition": "Док. до писа́ти.",
                    "from_locator": "sum20_mirror_articles:60956 [43:59]",
                    "target_source": "sum20_mirror_articles",
                    "target_id": 85858,
                    "target_partition": "article",
                    "target_sense_id": "s4",
                    "target_locator": "sum20_mirror_articles:85858 [2600:2660]",
                    "target_sha256": "d" * 64,
                },
            },
        ],
        "aspect_partners": [{"lemma": "писати", "aspect": "imperf", "state": "bound", "card_id": "wc_pysaty001"}],
        "stress": {"state": "marked", "readings": [{"reading": "написа́ти"}]},
        "paradigm": {
            "profile": "invariable",
            "label": "дієслово",
            "cells": [
                {
                    "form_state": "attested",
                    "forms": [
                        {
                            "form": "написати",
                            "stress": {"state": "marked", "readings": [{"reading": "написа́ти"}]},
                        }
                    ],
                }
            ],
        },
        "examples": [],
        "publication": {"status": "ready", "blockers": [], "holds": [], "notices": ["example_unavailable"]},
        "views": {"a1": {"sense_id": None}},
    }
    napys_link = examples.meaning_form_link(napys_card["identity"])
    napys_own_forms = {"написати", "напишу", "написав", "написала"}
    napys_imp_ex = "Він писав книжки."
    napys_perf_ex = "Він написав листа."
    napys_ex_readers = _DokExReaders(
        {99921: napys_imp_ex, 99922: napys_perf_ex},
        {
            "він": [{"lemma": "він", "pos": "pron", "tags": "noun:anim:m:v_naz:pron:pers:3"}],
            "писав": [{"lemma": "писати", "pos": "verb", "tags": "verb:imperf:past:m"}],
            "написав": [{"lemma": "написати", "pos": "verb", "tags": "verb:perf:past:m"}],
            "книжки": [{"lemma": "книжка", "pos": "noun", "tags": "noun:inanim:p:v_zna"}],
            "листа": [{"lemma": "лист", "pos": "noun", "tags": "noun:inanim:m:v_rod"}],
        },
    )
    # Unapproved написати hides all candidate_only senses (neither literacy nor writer nor writing is shown).
    napys_unapproved_html = preview.render_card(
        napys_card, lesson=57, finished=False, waiting_reasons=["sense_not_chosen"]
    )
    assert "письмом" not in napys_unapproved_html and "письменником" not in napys_unapproved_html
    assert "Значення не прив'язано" not in napys_unapproved_html
    # Refused: «can write» (s1.5) with no example and «is a writer» (s4) with imperfective-only sentence.
    s15_def = napys_card["senses"][1]["definition"]
    res_can_write = decisions.apply_decision(
        copy.deepcopy(napys_card),
        {
            "word": "написати",
            "entry": 201,
            "sense_id": "s1.5",
            "definition_sha256": sources.text_sha256(s15_def),
            "meaning_form_link_sha256": napys_link,
            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
            "examples": [],
        },
        napys_ex_readers,
        napys_own_forms,
    )
    assert res_can_write["sense_approved"] is False
    assert "decision_partner_sense_requires_perfective_example" in res_can_write["reasons"]

    s4_def = napys_card["senses"][2]["definition"]
    s4_imp_passage = {
        "table": "textbooks",
        "id": 99921,
        "span": [0, len(napys_imp_ex)],
        "chunk_sha256": sources.text_sha256(napys_imp_ex),
    }
    res_writer = decisions.apply_decision(
        copy.deepcopy(napys_card),
        {
            "word": "написати",
            "entry": 201,
            "sense_id": "s4",
            "definition_sha256": sources.text_sha256(s4_def),
            "meaning_form_link_sha256": napys_link,
            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
            "_file_sha256": "e" * 64,
            "examples": [
                {
                    "text": napys_imp_ex,
                    "passage": s4_imp_passage,
                    "value_sha256": decisions.decision_example_digest(
                        "wc_napys00001",
                        201,
                        "s4",
                        sources.text_sha256(s4_def),
                        napys_imp_ex,
                        s4_imp_passage,
                        napys_link,
                    ),
                }
            ],
        },
        napys_ex_readers,
        napys_own_forms,
    )
    assert res_writer["sense_approved"] is False
    assert "decision_partner_sense_requires_perfective_example" in res_writer["reasons"]

    # Accepted: «to put down in writing» (s1) with an admitted perfective example «Він написав листа.».
    s1_def = napys_card["senses"][0]["definition"]
    s1_perf_passage = {
        "table": "textbooks",
        "id": 99922,
        "span": [0, len(napys_perf_ex)],
        "chunk_sha256": sources.text_sha256(napys_perf_ex),
    }
    napys_accepted = copy.deepcopy(napys_card)
    res_writing = decisions.apply_decision(
        napys_accepted,
        {
            "word": "написати",
            "entry": 201,
            "sense_id": "s1",
            "definition_sha256": sources.text_sha256(s1_def),
            "meaning_form_link_sha256": napys_link,
            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
            "_file_sha256": "f" * 64,
            "examples": [
                {
                    "text": napys_perf_ex,
                    "passage": s1_perf_passage,
                    "value_sha256": decisions.decision_example_digest(
                        "wc_napys00001",
                        201,
                        "s1",
                        sources.text_sha256(s1_def),
                        napys_perf_ex,
                        s1_perf_passage,
                        napys_link,
                    ),
                }
            ],
        },
        napys_ex_readers,
        napys_own_forms,
    )
    assert res_writing["sense_approved"] is True and res_writing["admitted_examples"] == 1
    napys_done_html = preview.render_card(napys_accepted, lesson=57, finished=True, waiting_reasons=[])
    assert "графічні знаки" in napys_done_html
    assert "письмом" not in napys_done_html and "письменником" not in napys_done_html
    assert "wc-shared-sense" in napys_done_html

    # Approved own bell sense s2 passes replay without a shared-pair banner.
    good_perf_dec = {
        **tel_dec_no_ex,
        "sense_id": "s2",
        "definition_sha256": sources.text_sha256(podz_s2["definition"]),
    }
    podz_bell_copy = copy.deepcopy(podz_card)
    res_good_perf = decisions.apply_decision(podz_bell_copy, good_perf_dec, readers, set())
    assert res_good_perf["sense_approved"] is True
    assert "decision_sense_aspect_mismatch" not in res_good_perf["reasons"]
    assert "wc-shared-sense" not in preview.render_card(
        podz_bell_copy, lesson=64, finished=False, waiting_reasons=["example_unavailable"]
    )

    # An unexpanded raw «Док. до ...» sense (e.g. if target failed to resolve) is still rejected in decision replay.
    raw_dok_card = copy.deepcopy(podz_card)
    raw_dok_card["senses"] = [
        {"sense_id": "s1", "number": 1, "qualifier": "", "definition": "Док. до дзвони́ти.", "government": []}
    ]
    stale_perf_dec = {
        **tel_dec_no_ex,
        "sense_id": "s1",
        "definition_sha256": sources.text_sha256("Док. до дзвони́ти."),
    }
    res_bad_perf = decisions.apply_decision(raw_dok_card, stale_perf_dec, readers, set())
    assert res_bad_perf["sense_approved"] is False
    assert "decision_sense_aspect_mismatch" in res_bad_perf["reasons"]

    # Shared paired sense on a certified perfective verb (`прилетіти` in paired ПРИЛІТА́ТИ ... недок., ПРИЛЕТІ́ТИ ... док.)
    # compiles as ready, passes decision replay, renders the top-of-card shared notice, and waits when approved examples are missing.
    pryletity_rec = copy.deepcopy(next(r for r in _committed_records() if r["headword"] == "прилетіти"))
    assert pryletity_rec["publication"]["status"] == "ready"
    assert pryletity_rec["publication"]["holds"] == []
    assert pryletity_rec["senses"][0].get("aspect_scope") == "shared_pair"
    assert pryletity_rec["dictionary_header"]["shared_aspect_pair"]["imperf"] == "прилітати"
    pryletity_dec = {
        "word": pryletity_rec["headword"],
        "entry": pryletity_rec["identity"]["vesum_entry_ids"][0],
        "sense_id": pryletity_rec["senses"][0]["sense_id"],
        "definition_sha256": sources.text_sha256(pryletity_rec["senses"][0]["definition"]),
        "meaning_form_link_sha256": examples.meaning_form_link(pryletity_rec["identity"]),
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
        "examples": [],
    }
    res_pryl = decisions.apply_decision(pryletity_rec, pryletity_dec, readers, set())
    assert res_pryl["sense_approved"] is True
    assert "decision_sense_aspect_mismatch" not in res_pryl["reasons"]
    # Without approved examples, the shared-sense perfective card stays waiting for an example.
    pryl_finished, pryl_reasons = build.evaluate_card(pryletity_rec, res_pryl)
    assert pryl_finished is False
    assert "example_unavailable" in pryl_reasons
    # Rendered browse page built through preview.render_browse_page shows the shared-meaning notice above the
    # meaning: plain partner name when the partner card is absent from the page, and a live link when the
    # compiled pair (partner + perfective) are both built onto the page.
    pryl_page_html = preview.render_browse_page(
        [pryletity_rec],
        [{"card_id": pryletity_rec["card_id"], "word": "прилетіти", "lesson": 37, "reasons": pryl_reasons}],
        {"pins": {}},
        lessons={pryletity_rec["card_id"]: 37},
        finished_ids=set(),
    )
    pryl_el = _parse_html(pryl_page_html).find(tag="article", elem_id=pryletity_rec["card_id"])
    assert pryl_el is not None
    unlinked_p = pryl_el.find(tag="p", cls="wc-shared-sense")
    assert unlinked_p is not None
    unlinked_txt = unlinked_p.visible_text()
    assert "прилітати (недок.)" in unlinked_txt and "прилетіти (док.)" in unlinked_txt
    assert unlinked_p.find(tag="a") is None
    pryl_main = pryl_page_html.split("<main", 1)[1]
    assert pryl_main.index("wc-shared-sense") < pryl_main.index("wc-lesson-sense")

    # Build a paired browse page through compiler.compile_card + preview.render_browse_page so the partner
    # card_id is resolved by the real pipeline rather than hand-assigned.
    from scripts.atlas.a1_v9 import compiler

    class _PairBuildReaders:
        def __init__(self) -> None:
            self._forms = {
                901: [
                    {
                        "id": 1,
                        "entry_id": 901,
                        "form": "давати",
                        "lemma": "давати",
                        "pos": "verb",
                        "tags": "verb:imperf:inf",
                    },
                    {
                        "id": 2,
                        "entry_id": 901,
                        "form": "даю",
                        "lemma": "давати",
                        "pos": "verb",
                        "tags": "verb:imperf:pres:s:1",
                    },
                    {
                        "id": 3,
                        "entry_id": 901,
                        "form": "давав",
                        "lemma": "давати",
                        "pos": "verb",
                        "tags": "verb:imperf:past:m",
                    },
                ],
                902: [
                    {"id": 4, "entry_id": 902, "form": "дати", "lemma": "дати", "pos": "verb", "tags": "verb:perf:inf"},
                    {
                        "id": 5,
                        "entry_id": 902,
                        "form": "дам",
                        "lemma": "дати",
                        "pos": "verb",
                        "tags": "verb:perf:futr:s:1",
                    },
                    {
                        "id": 6,
                        "entry_id": 902,
                        "form": "дав",
                        "lemma": "дати",
                        "pos": "verb",
                        "tags": "verb:perf:past:m",
                    },
                ],
            }
            self._vts_text = (
                "давати дава́ти даю́, дає́ш, недок., да́ти, дам, даси́, дасть, дамо́, дасте́, даду́ть, док., перех. "
                "1》 Передавати від однієї особи до іншої. Джерело: ВТС"
            )

        def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
            return self._forms[entry_id]

        def lemma_entries(self, lemma: str, _pos: str) -> list[int]:
            return {"давати": [901], "дати": [902]}.get(lemma, [])

        def ulif_entries(self, lemma: str) -> list[dict[str, Any]]:
            return {
                "давати": [
                    {
                        "id": 801,
                        "headword": "дава́ти",
                        "label": "дієслово недоконаного виду",
                        "status": "ok",
                        "sha256": "1" * 64,
                    }
                ],
                "дати": [
                    {
                        "id": 802,
                        "headword": "да́ти",
                        "label": "дієслово доконаного виду",
                        "status": "ok",
                        "sha256": "2" * 64,
                    }
                ],
            }.get(lemma, [])

        def ulif_forms(self, entry_id: int) -> list[dict[str, Any]]:
            return {
                801: [
                    {"id": 1, "form": "давати", "stressed": "дава́ти", "tags": ["verb", "imperf", "inf"], "variant": 1},
                    {
                        "id": 2,
                        "form": "даю",
                        "stressed": "даю́",
                        "tags": ["verb", "imperf", "pres", "s", "1"],
                        "variant": 1,
                    },
                    {
                        "id": 3,
                        "form": "давав",
                        "stressed": "дава́в",
                        "tags": ["verb", "imperf", "past", "m"],
                        "variant": 1,
                    },
                ],
                802: [
                    {"id": 4, "form": "дати", "stressed": "да́ти", "tags": ["verb", "perf", "inf"], "variant": 1},
                    {
                        "id": 5,
                        "form": "дам",
                        "stressed": "дам",
                        "tags": ["verb", "perf", "futr", "s", "1"],
                        "variant": 1,
                    },
                    {"id": 6, "form": "дав", "stressed": "дав", "tags": ["verb", "perf", "past", "m"], "variant": 1},
                ],
            }.get(entry_id, [])

        def ulif_paradigm_page(self, _entry_id: int) -> tuple[dict[str, Any] | None, str | None]:
            return None, None

        def stress(self, form: str, _tags: str | None, _lemma: str | None) -> dict[str, Any]:
            if paradigm.syllables(form) <= 1:
                return {"state": "none", "reason": None, "readings": []}
            return {
                "state": "marked",
                "reason": None,
                "readings": [{"reading": form + "́", "evidence": ["ulif_forms:1"]}],
            }

        def sum20_official(self, _lemma: str) -> list[dict[str, Any]]:
            return []

        def sum20_mirror(self, _lemma: str) -> list[dict[str, Any]]:
            return []

        def vts(self, lemma: str) -> list[dict[str, Any]]:
            if lemma == "давати":
                return [
                    {
                        "table": "slovnyk_me_entries",
                        "id": 1796,
                        "headword": "давати",
                        "article_text": self._vts_text,
                        "sha256": "3" * 64,
                    }
                ]
            if lemma == "дати":
                return [
                    {
                        "table": "slovnyk_me_entries",
                        "id": 1844,
                        "headword": "дати",
                        "article_text": "дати див. давати. Джерело: ВТС",
                        "sha256": "4" * 64,
                    }
                ]
            return []

        def anna_pairs(self) -> dict[str, Any]:
            return {}

        def verb_derivatives(self, _lemma: str) -> dict[str, list[dict[str, Any]]]:
            return {"adjp": [], "advp": []}

        def analyses(self, word: str) -> list[dict[str, Any]]:
            if word == "передавати":
                return [{"lemma": "передавати", "pos": "verb", "tags": "verb:imperf:inf"}]
            return []

    pair_readers = _PairBuildReaders()
    pair_ids = {"давати": "wc_davaty_real1", "дати": "wc_daty_real002"}
    davaty_card = compiler.compile_card(
        {"word_id": "W-901", "card_id": pair_ids["давати"], "text": "давати", "entry": {"entry_id": 901}},
        pair_readers,
        aux,
        pair_ids,
    )
    daty_card = compiler.compile_card(
        {"word_id": "W-902", "card_id": pair_ids["дати"], "text": "дати", "entry": {"entry_id": 902}},
        pair_readers,
        aux,
        pair_ids,
    )
    daty_card["views"] = {"a1": {"sense_id": daty_card["senses"][0]["sense_id"], "lesson": 15}}
    linked_page_html = preview.render_browse_page(
        [davaty_card, daty_card],
        [],
        {"pins": {}},
        lessons={davaty_card["card_id"]: 15, daty_card["card_id"]: 15},
        finished_ids={davaty_card["card_id"], daty_card["card_id"]},
    )
    daty_el = _parse_html(linked_page_html).find(tag="article", elem_id=daty_card["card_id"])
    assert daty_el is not None
    shared_p = daty_el.find(tag="p", cls="wc-shared-sense")
    assert shared_p is not None
    shared_txt = shared_p.visible_text()
    assert "давати (недок.)" in shared_txt and "дати (док.)" in shared_txt
    partner_link = shared_p.find(tag="a", cls="wc-partner-link")
    assert partner_link is not None and partner_link.attrs.get("href") == f"#{davaty_card['card_id']}"
    linked_main = linked_page_html.split("<main", 1)[1]
    assert linked_main.index("wc-shared-sense") < linked_main.index("wc-lesson-sense")

    # First example on a ready perfective card must use the perfective form, never only its imperfective partner.
    imperf_ex_text = "Птах прилітав до саду."
    perf_ex_text = "Птах прилетів до саду."
    ex_chunk = f"{imperf_ex_text} {perf_ex_text}"
    ex_chunk_sha = sources.text_sha256(ex_chunk)

    class _PerfExReaders:
        def __init__(self) -> None:
            self.sources = _StubRowSources(ex_chunk)

        def analyses(self, word: str) -> list[dict[str, Any]]:
            return {
                "птах": [{"lemma": "птах", "pos": "noun", "tags": "noun:anim:m:v_naz"}],
                "прилітав": [{"lemma": "прилітати", "pos": "verb", "tags": "verb:imperf:past:m"}],
                "прилетів": [{"lemma": "прилетіти", "pos": "verb", "tags": "verb:perf:past:m"}],
                "до": [{"lemma": "до", "pos": "prep", "tags": "prep"}],
                "саду": [{"lemma": "сад", "pos": "noun", "tags": "noun:inanim:m:v_rod"}],
            }.get(word, [])

        def puls_level(self, lemma: str) -> str | None:
            return "A1" if lemma in ("птах", "сад", "прилітати", "прилетіти") else None

    class _StubRowSources:
        def __init__(self, text: str) -> None:
            self._text = text

        def execute(self, _sql: str, _params: tuple[Any, ...]) -> Any:
            text = self._text

            class _Cur:
                def fetchone(self) -> tuple[Any, ...]:
                    return (99901, "tb-chunk-1", "grade-3-ukrainian", "3", "Читанка", "Автор", "Автор", text)

            return _Cur()

    ex_readers = _PerfExReaders()
    pryl_own_forms = {"прилетіти", "прилетів", "прилетіла", "прилетіли"}
    for text, expect_finished in ((imperf_ex_text, False), (perf_ex_text, True)):
        span = [ex_chunk.index(text), ex_chunk.index(text) + len(text)]
        passage = {"table": "textbooks", "id": 99901, "span": span, "chunk_sha256": ex_chunk_sha}
        rec_copy = copy.deepcopy(pryletity_rec)
        rec_copy["examples"] = []
        rec_copy.setdefault("views", {})["a1"] = {"sense_id": None}
        dec_with_ex = {
            **pryletity_dec,
            "_file_sha256": "a" * 64,
            "examples": [
                {
                    "text": text,
                    "passage": passage,
                    "value_sha256": decisions.decision_example_digest(
                        rec_copy["card_id"],
                        pryletity_dec["entry"],
                        pryletity_dec["sense_id"],
                        pryletity_dec["definition_sha256"],
                        text,
                        passage,
                        pryletity_dec["meaning_form_link_sha256"],
                    ),
                }
            ],
        }
        out_ex = decisions.apply_decision(rec_copy, dec_with_ex, ex_readers, pryl_own_forms)
        fin_ex, reasons_ex = build.evaluate_card(rec_copy, out_ex)
        assert fin_ex is expect_finished, (text, out_ex, reasons_ex)
        if not expect_finished:
            assert "example_sentence_without_lexeme_form" in reasons_ex

    # Explicitly tagged «тільки недок.» sense inside a paired article is still rejected in decision replay.
    imperf_only_rec = copy.deepcopy(pryletity_rec)
    imperf_only_rec["senses"][0] = {**imperf_only_rec["senses"][0], "qualifier": "тільки недок."}
    res_imp_only = decisions.apply_decision(imperf_only_rec, pryletity_dec, readers, set())
    assert res_imp_only["sense_approved"] is False
    assert "decision_sense_aspect_mismatch" in res_imp_only["reasons"]

    # 2. Pre-repair decisions on що (header «ЩО¹, чого́») and великий s1.1 («вели́ке, кого, с.») without
    # `core_government_sha256` reopen to waiting (`decision_government_reopened`), while genuine control `любити` stays approved!
    for word, sid in (("що", "s1"), ("великий", "s1.1")):
        card = copy.deepcopy(compiled[word])
        assert card is not None
        sense = next(s for s in card["senses"] if s["sense_id"] == sid)
        pre_repair = {
            "word": word,
            "entry": card["identity"]["vesum_entry_ids"][0],
            "sense_id": sid,
            "definition_sha256": sources.text_sha256(sense["definition"]),
            "meaning_form_link_sha256": examples.meaning_form_link(card["identity"]),
            "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
            "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
            "examples": [],
        }
        reopened = decisions.apply_decision(card, pre_repair, readers, set())
        assert reopened["sense_approved"] is False
        assert "decision_government_reopened" in reopened["reasons"]

        # Once re-verified with the repaired `government_sha256`, the decision is accepted.
        repaired_dec = {
            **pre_repair,
            "government_sha256": decisions._core_government_digest(card["dictionary_header"], sense),
        }
        accepted = decisions.apply_decision(card, repaired_dec, readers, set())
        assert accepted["sense_approved"] is True

    # Genuine control «любити» (header government `кого, що` untouched) stays approved even on pre-repair decision.
    liub_card = copy.deepcopy(compiled["любити"])
    assert liub_card is not None
    assert [g["frame"] for g in liub_card["dictionary_header"]["government"]] == ["кого, що"]
    liub_dec = {
        "word": "любити",
        "entry": 104,
        "sense_id": "s1",
        "definition_sha256": sources.text_sha256(liub_card["senses"][0]["definition"]),
        "meaning_form_link_sha256": examples.meaning_form_link(liub_card["identity"]),
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
        "examples": [],
    }
    liub_res = decisions.apply_decision(liub_card, liub_dec, readers, set())
    assert liub_res["sense_approved"] is True

    # Control «дякувати» (header «кому, чому, без додатка і з спол. що» unchanged by the repair) keeps its legacy approval.
    diak_card = copy.deepcopy(next(r for r in _committed_records() if r["headword"] == "дякувати"))
    diak_dec = {
        "word": diak_card["headword"],
        "entry": diak_card["identity"]["vesum_entry_ids"][0],
        "sense_id": diak_card["senses"][0]["sense_id"],
        "definition_sha256": sources.text_sha256(diak_card["senses"][0]["definition"]),
        "meaning_form_link_sha256": examples.meaning_form_link(diak_card["identity"]),
        "picked_by": {"model": "gemini-4-neon-high", "family": "google", "task": "pick-1"},
        "approved_by": {"model": "gpt-6.2-sol", "family": "openai", "task": "rev-1"},
        "examples": [],
    }
    diak_res = decisions.apply_decision(diak_card, diak_dec, readers, set())
    assert diak_res["sense_approved"] is True

    # Replaying an old pre-repair pick+review on «добре» s3.1 without `government_sha256` through `decide`
    # must stay reopened (`decision_government_reopened`), while a fresh pick+review reading `government_sha256`
    # exposed by `build_course` in `cards.jsonl` passes both `decide` and `apply_decision`.
    dobre_card = copy.deepcopy(next(r for r in _committed_records() if r["headword"] == "добре"))
    dobre_words_doc = {
        "rows": [
            {
                "card_id": dobre_card["card_id"],
                "word": dobre_card["headword"],
                "pos": "adv",
                "entry": dobre_card["identity"]["vesum_entry_ids"][0],
                "kind": "word",
                "lesson": 1,
            }
        ]
    }
    dobre_words_path = tmp_path / "dobre-words.json"
    dobre_words_path.write_text(json.dumps(dobre_words_doc, ensure_ascii=False))
    dobre_build_out = tmp_path / "dobre-build"

    class _DobreBuildReaders(_Def12Readers):
        def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
            if entry_id == dobre_card["identity"]["vesum_entry_ids"][0]:
                return [{"id": 1, "form": "добре", "tags": "adv"}]
            return super().entry_forms(entry_id)

    build.build_course(
        words.ROOT,
        _DobreBuildReaders(),
        dobre_build_out,
        words_path=dobre_words_path,
        decisions_dir=tmp_path / "no-decisions",
        compile_fn=lambda *_a, **_kw: copy.deepcopy(dobre_card),
    )
    built_dobre = json.loads((dobre_build_out / "cards.jsonl").read_text().strip())
    dobre_s31 = next(s for s in built_dobre["senses"] if s["sense_id"] == "s3.1")
    dobre_link = built_dobre["meaning_form_link_sha256"]
    dobre_gov_sha = dobre_s31["government_sha256"]
    assert isinstance(dobre_gov_sha, str) and len(dobre_gov_sha) == 64

    class _DobreStoreReaders(_Def12Readers):
        pass

    orig_read_store = decisions._read_store_sense
    try:
        decisions._read_store_sense = lambda *_a, **_kw: (
            dobre_s31,
            "adv",
            dobre_link,
            list(dobre_card["identity"]["vesum_entry_ids"]),
            {
                "header": dobre_card["dictionary_header"],
                "grammar": dobre_card["grammar"],
                "dictionary": dobre_card["identity"]["dictionary"],
            },
        )
        old_pick_path = tmp_path / "dobre-old-picks.json"
        old_rev_path = tmp_path / "dobre-old-review.json"
        old_out_path = tmp_path / "dobre-old-out.json"
        old_pick_bytes = json.dumps(
            {
                "picks": [
                    {
                        "card_id": dobre_card["card_id"],
                        "word": dobre_card["headword"],
                        "entry": dobre_card["identity"]["vesum_entry_ids"][0],
                        "sense_id": "s3.1",
                        "definition_sha256": sources.text_sha256(dobre_s31["definition"]),
                        "meaning_form_link_sha256": dobre_link,
                        "examples": [],
                    }
                ]
            }
        ).encode("utf-8")
        old_pick_path.write_bytes(old_pick_bytes)
        old_pick_sha = hashlib.sha256(old_pick_bytes).hexdigest()
        old_rev_path.write_text(
            json.dumps(
                {
                    "picks_sha256": old_pick_sha,
                    "reviews": [
                        {
                            "card_id": dobre_card["card_id"],
                            "word": dobre_card["headword"],
                            "entry": dobre_card["identity"]["vesum_entry_ids"][0],
                            "sense": "approve",
                            "examples": [],
                        }
                    ],
                }
            )
        )
        old_doc, old_skipped = decisions.decide(
            old_pick_path,
            old_rev_path,
            old_out_path,
            _DobreStoreReaders(),
            dobre_words_doc,
            picked_by_override={"model": "gemini-4-neon-high", "task": "pick-old"},
            approved_by_override={"model": "gpt-6.2-sol", "task": "rev-old"},
            picks_sha256=old_pick_sha,
        )
        assert dobre_card["card_id"] not in old_doc["cards"]
        assert any(s["reason"] == "decision_government_reopened" for s in old_skipped)

        fresh_pick_path = tmp_path / "dobre-fresh-picks.json"
        fresh_rev_path = tmp_path / "dobre-fresh-review.json"
        fresh_out_path = tmp_path / "dobre-fresh-out.json"
        fresh_pick_bytes = json.dumps(
            {
                "picks": [
                    {
                        "card_id": dobre_card["card_id"],
                        "word": dobre_card["headword"],
                        "entry": dobre_card["identity"]["vesum_entry_ids"][0],
                        "sense_id": "s3.1",
                        "definition_sha256": sources.text_sha256(dobre_s31["definition"]),
                        "meaning_form_link_sha256": dobre_link,
                        "government_sha256": dobre_gov_sha,
                        "examples": [],
                    }
                ]
            }
        ).encode("utf-8")
        fresh_pick_path.write_bytes(fresh_pick_bytes)
        fresh_pick_sha = hashlib.sha256(fresh_pick_bytes).hexdigest()
        fresh_rev_path.write_text(
            json.dumps(
                {
                    "picks_sha256": fresh_pick_sha,
                    "reviews": [
                        {
                            "card_id": dobre_card["card_id"],
                            "word": dobre_card["headword"],
                            "entry": dobre_card["identity"]["vesum_entry_ids"][0],
                            "sense": "approve",
                            "government_sha256": dobre_gov_sha,
                            "examples": [],
                        }
                    ],
                }
            )
        )
        fresh_doc, fresh_skipped = decisions.decide(
            fresh_pick_path,
            fresh_rev_path,
            fresh_out_path,
            _DobreStoreReaders(),
            dobre_words_doc,
            picked_by_override={"model": "gemini-4-neon-high", "task": "pick-fresh"},
            approved_by_override={"model": "gpt-6.2-sol", "task": "rev-fresh"},
            picks_sha256=fresh_pick_sha,
        )
        assert not fresh_skipped
        assert fresh_doc["cards"][dobre_card["card_id"]]["government_sha256"] == dobre_gov_sha
        fresh_res = decisions.apply_decision(
            dobre_card, fresh_doc["cards"][dobre_card["card_id"]], _DobreStoreReaders(), set()
        )
        assert fresh_res["sense_approved"] is True
    finally:
        decisions._read_store_sense = orig_read_store


def test_defect3_5_and_6_cross_ref_foto_no_debug_text_front_partner_and_foldable_disclosure() -> None:
    """Defect class (Points 3, 5 & 6): фото resolves unrelated sense 1, debug text leaks outside audit, aspect partner hidden, or advanced/rare blocks stay unfolded or alter eligibility."""

    # 1. Cross-reference resolution: «фото» («Те саме, що фотогра́фія 2.») resolves sense 2 (picture), never unrelated sense 1 (method).
    class _FotoReaders:
        def sum20_official(self, key: str) -> list[dict[str, Any]]:
            return []

        def sum20_mirror(self, key: str) -> list[dict[str, Any]]:
            if key == "фотографія":
                text = (
                    "фотографія ФОТОГРА́ФІЯ, ї, ж. "
                    "1. Спосіб одержання зображення на світлочутливому матеріалі. "
                    "2. Знімок, зроблений таким способом; фотознімок. Джерело: СУМ-20"
                )
                return [
                    {
                        "table": "sum20_mirror_articles",
                        "id": 149984,
                        "headword": key,
                        "article_text": text,
                        "sha256": "a" * 64,
                    }
                ]
            if key == "обробляти":
                text = (
                    "обробляти ОБРОБЛЯ́ТИ¹, я́ю, я́єш, недок. 1. Піддавати обробці. 2. Упорядковувати дані. "
                    "ОБРОБЛЯ́ТИ², я́ю, я́єш, недок. 1. Інший омонім. Джерело: СУМ-20"
                )
                return [
                    {
                        "table": "sum20_mirror_articles",
                        "id": 71793,
                        "headword": key,
                        "article_text": text,
                        "sha256": "b" * 64,
                    }
                ]
            return []

        def vts(self, key: str) -> list[dict[str, Any]]:
            return []

    foto_rec: dict[str, Any] = {
        "headword": "фото",
        "grammar": {"pos": "noun"},
        "senses": [{"sense_id": "s1", "number": 1, "definition": "Те саме, що фотогра́фія 2.", "qualifier": ""}],
    }
    build.resolve_cross_references(foto_rec, _FotoReaders())
    ref = foto_rec["senses"][0]["cross_reference"]
    assert ref["status"] == "resolved"
    assert ref["choice"] == "only"
    (meaning,) = ref["meanings"]
    assert meaning["sense_number"] == 2
    assert "Знімок" in meaning["definition"] and "Спосіб" not in meaning["definition"]
    assert "via" not in meaning

    # A pointer to a pointer keeps the word that the dictionary prints on this card.
    class _ChainReaders(_FotoReaders):
        def sum20_mirror(self, key: str) -> list[dict[str, Any]]:
            text = "світлина СВІТЛИ́НА, и, ж. Те саме, що фотогра́фія 2. Джерело: СУМ-20"
            row = {"table": "sum20_mirror_articles", "id": 7, "headword": key, "article_text": text, "sha256": "c" * 64}
            return [row] if key == "світлина" else super().sum20_mirror(key)

    foto_rec["senses"][0]["definition"] = "Те саме, що світли́на."
    build.resolve_cross_references(foto_rec, _ChainReaders())
    (meaning,) = foto_rec["senses"][0]["cross_reference"]["meanings"]
    assert (meaning["via"], meaning["target"], meaning["sense_number"]) == ("світлина", "фотографія", 2)
    assert "світлина → фотографія" in preview._cross_ref_html(foto_rec["senses"][0])

    sup_rec: dict[str, Any] = {
        "headword": "ходити",
        "grammar": {"pos": "verb"},
        "senses": [{"sense_id": "s1", "number": 1, "definition": "Те саме, що обробля́ти¹ 2.", "qualifier": ""}],
    }
    build.resolve_cross_references(sup_rec, _FotoReaders())
    assert sup_rec["senses"][0]["cross_reference"]["status"] == "resolved"
    assert ["Упорядковувати" in m["definition"] for m in sup_rec["senses"][0]["cross_reference"]["meanings"]] == [True]

    # 2. Front aspect partner, folded advanced forms & rare senses, zero debug text, eligibility kept independent of disclosure.
    committed = _committed_records()
    verb_card = copy.deepcopy(
        next(r for r in committed if r["card_id"] == "wc_mksarbeeytde")
    )  # писати (paired with написати)
    verb_card["senses"] = [
        {"sense_id": "s1", "number": 1, "definition": "Зображати графічні знаки.", "qualifier": "", "government": []},
        {"sense_id": "s2", "number": 2, "definition": "Створювати текст.", "qualifier": "", "government": []},
        {"sense_id": "s3", "number": 3, "definition": "Застаріле значення.", "qualifier": "заст.", "government": []},
    ]
    verb_card["views"] = {"a1": {"sense_id": "s1", "lesson": 2}}
    verb_card["examples"] = [
        {
            "state": "admitted",
            "text": "Я пишу лист.",
            "sense_id": "s1",
            "attribution": "Підручник",
            "passage": {"table": "textbooks", "id": 1, "span": [0, 12], "source_file": "1-klas-ukrmova-2023"},
            "review": {"id": "rev-1", "reviewer_model": "gpt-6.2-sol"},
        }
    ]
    # Required unfinished card with unresolved cell stress must stay waiting AND hide raw debug text from learner view.
    blocked_card = copy.deepcopy(verb_card)
    blocked_card["card_id"] = "wc_blockstress1"
    blocked_card["headword"] = "настати"
    blocked_card["publication"] = {
        "status": "blocked",
        "blockers": ["required_stress_unresolved"],
        "blocked_cells": ["past:m"],
        "holds": [],
        "notices": [],
    }
    blocked_card["paradigm"]["own_columns"][0]["sections"]["past"][0]["stress_state"] = "unresolved:ulif_slot_omitted"
    blocked_card["paradigm"]["own_columns"][0]["sections"]["past"][0]["forms"][0]["stress"] = {
        "state": "unresolved:ulif_slot_omitted",
        "readings": [],
    }
    fin_ok, reasons_ok = build.evaluate_card(verb_card, {"sense_approved": True, "admitted_examples": 1, "reasons": []})
    fin_blk, reasons_blk = build.evaluate_card(
        blocked_card, {"sense_approved": True, "admitted_examples": 1, "reasons": []}
    )
    assert fin_ok is True and reasons_ok == []
    assert fin_blk is False and "required_stress_unresolved" in reasons_blk

    html = preview.render_browse_page(
        [verb_card, blocked_card],
        [{"card_id": blocked_card["card_id"], "word": "настати", "lesson": 2, "reasons": reasons_blk}],
        {"pins": {}},
        lessons={verb_card["card_id"]: 2, blocked_card["card_id"]: 2},
        finished_ids={verb_card["card_id"]},
    )
    doc = _parse_html(html)
    assert "наголос не підтверджено" not in html
    assert "Статтю для" not in html

    v_el = doc.find(tag="article", elem_id=verb_card["card_id"])
    assert v_el is not None and v_el.attrs.get("data-state") == "finished"
    # Aspect partner appears prominently on the front outside collapsed details.
    # When a course-wide partner card_id (`wc_g8ft669hekw7` for написати) is NOT present in a filtered browse page,
    # render plain text without a broken `#wc_g8ft669hekw7` link; when it IS present on the page, render the link.
    partner_cid = "wc_g8ft669hekw7"
    filtered_verb = copy.deepcopy(verb_card)
    filtered_verb["aspect_partners"][0]["card_id"] = partner_cid
    filtered_html = preview.render_browse_page(
        [filtered_verb],
        [],
        {"pins": {}},
        lessons={filtered_verb["card_id"]: 2},
        finished_ids={filtered_verb["card_id"]},
    )
    filtered_v_el = _parse_html(filtered_html).find(tag="article", elem_id=filtered_verb["card_id"])
    assert filtered_v_el is not None
    partner_front = filtered_v_el.find(tag="p", cls="wc-partner-front")
    assert partner_front is not None and "написа́ти" in partner_front.visible_text()
    assert partner_front.find(tag="a", cls="wc-partner-link") is None

    partner_card = copy.deepcopy(verb_card)
    partner_card["card_id"] = partner_cid
    partner_card["headword"] = "написати"
    linked_html = preview.render_browse_page(
        [filtered_verb, partner_card],
        [],
        {"pins": {}},
        lessons={filtered_verb["card_id"]: 2, partner_cid: 2},
        finished_ids={filtered_verb["card_id"], partner_cid},
    )
    linked_v_el = _parse_html(linked_html).find(tag="article", elem_id=filtered_verb["card_id"])
    assert linked_v_el is not None
    linked_partner = linked_v_el.find(tag="a", cls="wc-partner-link")
    assert linked_partner is not None and linked_partner.attrs.get("href") == f"#{partner_cid}"
    # Advanced verb forms & rare/historical senses are folded in closed <details>, keeping valid content reachable.
    adv_details = v_el.find(tag="details", cls="wc-advanced-forms")
    assert adv_details is not None and "open" not in adv_details.attrs
    assert "Умовний спосіб" in adv_details.visible_text()
    rare_details = v_el.find(tag="details", cls="wc-rare-senses")
    assert rare_details is not None and "open" not in rare_details.attrs
    assert "Застаріле значення." in rare_details.visible_text()

    # An independently chosen valid rare sense/form remains directly reachable as the lesson sense (never hidden).
    rare_chosen_card = copy.deepcopy(verb_card)
    rare_chosen_card["card_id"] = "wc_rarechosen1"
    rare_chosen_card["views"] = {"a1": {"sense_id": "s3", "lesson": 2}}
    rare_chosen_card["examples"][0]["sense_id"] = "s3"
    rare_html = preview.render_browse_page(
        [rare_chosen_card],
        [],
        {"pins": {}},
        lessons={rare_chosen_card["card_id"]: 2},
        finished_ids={rare_chosen_card["card_id"]},
    )
    rare_doc = _parse_html(rare_html)
    rc_el = rare_doc.find(tag="article", elem_id="wc_rarechosen1")
    assert rc_el is not None
    rc_lesson = rc_el.find(tag="div", cls="wc-lesson-sense")
    assert rc_lesson is not None and "Застаріле значення." in rc_lesson.visible_text()

    b_el = doc.find(tag="article", elem_id="wc_blockstress1")
    assert b_el is not None and b_el.attrs.get("data-state") == "waiting"
    b_audit = b_el.find(tag="details", cls="wc-audit")
    assert b_audit is not None
    assert any(li.attrs.get("data-check") == "form-stress" for li in b_audit.find_all(tag="li"))


def test_decide_candidate_only_strips_combining_stress_and_refuses_imperfective_only(tmp_path: Path) -> None:
    """Defect class (F1 / Ukrainian F2): combining acute U+0301 splits perfective verb tokens in decide(), refusing valid stressed textbook quotes like написа́ла/напиші́ть/познайо́мити, or failing to refuse imperfective-only quotes."""
    card_id = "wc_napys00001"
    entry_id = 201
    sense_def = "Зображувати рукою на папері графічні знаки."
    def_sha = sources.text_sha256(sense_def)
    link_sha = "1" * 64
    store_sense = {
        "sense_id": "s1",
        "number": 1,
        "qualifier": "",
        "definition": sense_def,
        "government": [],
        "aspect_scope": "shared_pair",
        "candidate_only": True,
        "partner_ref": {
            "target": "писати",
            "from_sense_id": "s1",
            "from_definition": "Док. до писа́ти.",
            "from_locator": "sum20_mirror_articles:60956 [43:59]",
            "target_source": "sum20_mirror_articles",
            "target_id": 85858,
            "target_partition": "article",
            "target_sense_id": "s1",
            "target_locator": "sum20_mirror_articles:85858 [55:100]",
            "target_sha256": "d" * 64,
        },
    }
    store_block = {
        "state": "bound",
        "grammar": {"pos": "verb", "aspect": "perf"},
        "header": {"text": "НАПИСА́ТИ, ишу́, и́шеш, кого, що.", "government": []},
        "dictionary": {"source": "sum20_mirror_articles", "id": 60956},
        "meaning_form_link_sha256": link_sha,
        "vesum_entry_ids": [entry_id],
        "senses": [store_sense],
    }
    stressed_past = "Вона́ написа́ла листа́ ма́мі."
    stressed_imp = "Напиші́ть, будь ла́ска, листа́."
    unmarked_past = "Вона написала листа мамі."
    imperf_only = "Вона́ писа́ла листи́ ма́мі."

    passages = {
        99001: stressed_past,
        99002: stressed_imp,
        99003: unmarked_past,
        99004: imperf_only,
    }
    analyses_map = {
        "вона": [{"lemma": "вона", "pos": "pron", "tags": "noun:anim:f:v_naz:pron:pers:3"}],
        "написала": [{"lemma": "написати", "pos": "verb", "tags": "verb:perf:past:f"}],
        "напишіть": [{"lemma": "написати", "pos": "verb", "tags": "verb:perf:impr:p:2"}],
        "писала": [{"lemma": "писати", "pos": "verb", "tags": "verb:imperf:past:f"}],
        "листа": [{"lemma": "лист", "pos": "noun", "tags": "noun:inanim:m:v_rod"}],
        "листи": [{"lemma": "лист", "pos": "noun", "tags": "noun:inanim:p:v_zna"}],
        "мамі": [{"lemma": "мама", "pos": "noun", "tags": "noun:anim:f:v_dav"}],
        "будь": [{"lemma": "бути", "pos": "verb", "tags": "verb:imperf:impr:s:2"}],
        "ласка": [{"lemma": "ласка", "pos": "noun", "tags": "noun:inanim:f:v_naz"}],
    }

    class _StressReaders:
        def __init__(self) -> None:
            self.sources = self

        def execute(self, _sql: str, params: tuple[Any, ...]) -> Any:
            pid = int(params[0])
            text = passages.get(pid)

            class _Cur:
                def fetchone(self) -> tuple[Any, ...] | None:
                    if text is None:
                        return None
                    return (pid, f"tb-{pid}", "ulp-3-00-lesson-notes", "", "Урок", "Автор", "Автор", text)

            return _Cur()

        def entry_forms(self, eid: int) -> list[dict[str, Any]]:
            if eid != entry_id:
                return []
            return [
                {
                    "id": 1,
                    "entry_id": entry_id,
                    "form": "написати",
                    "lemma": "написати",
                    "pos": "verb",
                    "tags": "verb:perf:inf",
                },
                # Include a combining acute on one VESUM form to verify both sentence and form strip U+0301.
                {
                    "id": 2,
                    "entry_id": entry_id,
                    "form": "написа́ла",
                    "lemma": "написати",
                    "pos": "verb",
                    "tags": "verb:perf:past:f",
                },
                {
                    "id": 3,
                    "entry_id": entry_id,
                    "form": "напишіть",
                    "lemma": "написати",
                    "pos": "verb",
                    "tags": "verb:perf:impr:p:2",
                },
            ]

        def analyses(self, word: str) -> list[dict[str, Any]]:
            return analyses_map.get(word, [])

        def puls_level(self, _lemma: str) -> str | None:
            return "A1"

    words_doc = {"rows": [{"card_id": card_id, "word": "написати", "pos": "verb", "entry": entry_id, "lesson": 57}]}
    readers = _StressReaders()

    def _run_decide(case_name: str, row_id: int, quote: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        chunk_sha = sources.text_sha256(quote)
        at = f"textbooks:{row_id} [0:{len(quote)}]"
        picks_payload = {
            "picked_by": {"model": "gemini-4-neon-high", "task": f"pick-{case_name}"},
            "rows": [
                {
                    "card_id": card_id,
                    "word": "написати",
                    "entry": entry_id,
                    "sense_id": "s1",
                    "definition_sha256": def_sha,
                    "meaning_form_link_sha256": link_sha,
                    "examples": [{"at": at, "text": quote, "chunk_sha256": chunk_sha}],
                }
            ],
        }
        review_payload = {
            "approved_by": {"model": "gpt-6.2-sol", "task": f"rev-{case_name}"},
            "rows": [
                {
                    "card_id": card_id,
                    "word": "написати",
                    "entry": entry_id,
                    "sense": "approve",
                    "sense_id": "s1",
                    "definition_sha256": def_sha,
                    "meaning_form_link_sha256": link_sha,
                    "examples": [{"at": at, "text": quote, "chunk_sha256": chunk_sha, "verdict": "approve"}],
                }
            ],
        }
        p_path = tmp_path / f"{case_name}_picks.json"
        r_path = tmp_path / f"{case_name}_review.json"
        o_path = tmp_path / f"{case_name}_out.json"
        p_bytes = json.dumps(picks_payload, ensure_ascii=False).encode("utf-8")
        p_path.write_bytes(p_bytes)
        r_path.write_text(json.dumps(review_payload, ensure_ascii=False))
        return decisions.decide(
            p_path,
            r_path,
            o_path,
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high", "task": f"pick-{case_name}"},
            approved_by_override={"model": "gpt-6.2-sol", "task": f"rev-{case_name}"},
            picks_sha256=hashlib.sha256(p_bytes).hexdigest(),
            decisions_dir=tmp_path / "empty_decisions",
        )

    orig_read_store = decisions._read_store_sense
    decisions._read_store_sense = lambda *_args, **_kwargs: (
        store_sense,
        "verb",
        link_sha,
        [entry_id],
        store_block,
    )
    try:
        # 1. Valid stressed perfective quotes (`написа́ла`, `напиші́ть`) are accepted and keep exact quote + digest.
        for name, rid, quote in (
            ("stressed_past", 99001, stressed_past),
            ("stressed_imp", 99002, stressed_imp),
            ("unmarked_past", 99003, unmarked_past),
        ):
            doc, skipped = _run_decide(name, rid, quote)
            assert not skipped
            assert card_id in doc["cards"]
            saved_ex = doc["cards"][card_id]["examples"][0]
            assert saved_ex["text"] == quote
            expected_passage = {
                "table": "textbooks",
                "id": rid,
                "span": [0, len(quote)],
                "chunk_sha256": sources.text_sha256(quote),
            }
            assert saved_ex["value_sha256"] == decisions.decision_example_digest(
                card_id, entry_id, "s1", def_sha, quote, expected_passage, link_sha
            )

            # Replay through apply_decision + examples.admit succeeds with original quote provenance intact.
            card_rec: dict[str, Any] = {
                "card_id": card_id,
                "headword": "написати",
                "grammar": {"pos": "verb", "aspect": "perf"},
                "identity": {
                    "vesum_entry_ids": [entry_id],
                    "ulif": {"state": "bound", "ulif_entry_id": 2010},
                    "dictionary": {
                        "source": "sum20_mirror_articles",
                        "id": 60956,
                        "sha256": "c" * 64,
                        "partition": "article",
                    },
                },
                "dictionary_header": store_block["header"],
                "senses": [copy.deepcopy(store_sense)],
                "examples": [],
                "publication": {"status": "ready", "blockers": [], "holds": [], "notices": ["example_unavailable"]},
                "views": {"a1": {"sense_id": None}},
            }
            real_link = examples.meaning_form_link(card_rec["identity"])
            replay_dec = copy.deepcopy(doc["cards"][card_id])
            replay_dec["_file_sha256"] = "a" * 64
            replay_dec["meaning_form_link_sha256"] = real_link
            replay_dec["examples"][0]["value_sha256"] = decisions.decision_example_digest(
                card_id, entry_id, "s1", def_sha, quote, expected_passage, real_link
            )
            res = decisions.apply_decision(card_rec, replay_dec, readers, {"написати", "написала", "напишіть"})
            assert res["sense_approved"] is True
            assert res["admitted_examples"] == 1
            assert card_rec["examples"][0]["text"] == quote

        # 2. Imperfective-only negative control (`писа́ла`) is refused at decide().
        imp_doc, imp_skipped = _run_decide("imperf_only", 99004, imperf_only)
        assert card_id not in imp_doc["cards"]
        assert any(s["reason"] == "decision_partner_sense_requires_perfective_example" for s in imp_skipped)
    finally:
        decisions._read_store_sense = orig_read_store


def test_tatoeba_decide_replay_rejects_reused_review_and_book_wins_in_either_order(tmp_path: Path):
    """The fallback cannot replace a prior or concurrent book, or survive a stale sense or source."""
    cid = "wc_taa4wktn255b"
    word = {"card_id": cid, "word": "під", "entry": 277007, "pos": "prep", "kind": "word"}
    article = _sum20_article(1, "ПІД", "ПІД, прийм., із знах. і оруд. в. 1. Нижче якого спрямована дія.")

    class Readers(_FakeReaders):
        def puls_level(self, lemma):
            return "A1"

        def analyses(self, form):
            return [{"lemma": form, "pos": "noun", "tags": "noun:inanim:m:v_naz"}]

    readers = Readers({}, {}, {"під": [article]})
    readers.tatoeba = sources.load_tatoeba(words.ROOT / sources.TATOEBA_FILE)
    readers.sources = sqlite3.connect(":memory:")
    readers.sources.execute("CREATE TABLE textbooks(id,chunk_id,source_file,grade,title,author,author_uk,text)")
    book = "Кіт побіг під стіл."
    readers.sources.execute("INSERT INTO textbooks VALUES(1,'first','1-klas-test','1','Книга','','',?)", (book,))
    block, _ = build.resolve_bound_sense_block(readers, word, 277007)
    sense = block["senses"][0]
    link = block["meaning_form_link_sha256"]
    source = readers.tatoeba[11105487]
    ex = {"at": "tatoeba:11105487 [0:19]", "text": source["text"], "chunk_sha256": source["chunk_sha256"]}
    printed = {**ex, "at": "textbooks:1 [0:19]"}
    base = {
        "card_id": cid,
        "word": "під",
        "entry": 277007,
        "sense_id": "s1",
        "definition_sha256": sources.text_sha256(sense["definition"]),
        "meaning_form_link_sha256": link,
    }
    decision_dir = tmp_path / "decisions"
    pick_path, review_path = tmp_path / "picks.json", tmp_path / "review.json"

    def replay(items, *, review_change=None, example_change=None):
        pick_path.write_bytes(sources.canonical({"rows": [{**base, "examples": items}]}))
        review = {
            **base,
            "sense": "approve",
            "examples": [{**e, "verdict": "approve", **(example_change or {})} for e in items],
            **(review_change or {}),
        }
        review_path.write_bytes(sources.canonical({"rows": [review]}))
        doc, skipped = decisions.decide(
            pick_path,
            review_path,
            decision_dir / "trial.json",
            readers,
            {"rows": [word]},
            picked_by_override={"model": "gpt-6.3-astra", "task": "test-picker"},
            approved_by_override={"model": "gemini-4-neon-high", "task": "test-reviewer"},
            picks_sha256=hashlib.sha256(pick_path.read_bytes()).hexdigest(),
            root=tmp_path,
        )
        return doc["cards"].get(cid), [item["reason"] for item in skipped]

    def apply(previous=None):
        loaded, _ = decisions.load_decisions(decision_dir)
        record = {
            "card_id": cid,
            "headword": "під",
            "identity": {
                "vesum_entry_ids": [277007],
                "ulif": {"state": "unresolved:ulif_entry_missing", "decided_by": None, "candidates": []},
                "dictionary": block,
            },
            "senses": [sense],
            "publication": {"status": "ready", "notices": []},
            "examples": previous or [],
        }
        outcome = decisions.apply_decision(record, loaded[cid], readers, {"під"})
        return [e for e in record["examples"] if e["state"] == "admitted"], outcome["reasons"]

    for order in ([ex, printed], [printed, ex]):
        assert replay(order)[1] == []
        earlier, reasons = apply()
        assert [e["passage"]["table"] for e in earlier] == ["textbooks"]
        assert "example_tatoeba_not_needed_approved_book" in reasons
    assert replay([ex])[1] == []
    assert apply(earlier)[0] == earlier
    admitted, reasons = apply()
    assert not reasons and admitted[0]["passage"]["table"] == "tatoeba"
    assert admitted[0]["review"]["value_sha256"] == examples.review_value(
        cid, book, admitted[0]["passage"], sense, link
    )
    # One marked word above A1: after a readable book, before Tatoeba, and only as both readers named it.
    hard, gloss = "Джмі́ль побіг під стіл.", "(комаха)"
    readers.sources.execute("INSERT INTO textbooks VALUES(2,'second','1-klas-test','1','Книга','','',?)", (hard,))
    readers.puls_level = lambda lemma: "B1" if lemma == "джміль" else "A1"
    readers.ulif_entries = lambda lemma: [{"id": 5, "status": "ok", "gloss": gloss}] if lemma == "джміль" else []
    meaning = {
        "lemma": "джміль",
        "locator": "ulif_dictua_entries:5 sense_gloss",
        "definition_sha256": sources.text_sha256(gloss),
    }
    flag = {"word": "джміль", "recognisable": False, "meaning": meaning}
    marked = {"at": "textbooks:2 [0:23]", "text": hard, "chunk_sha256": sources.text_sha256(hard), "above_level": flag}
    for order, winner, refused in (
        ([marked, printed], 1, "example_above_level_not_needed"),
        ([printed, marked], 1, "example_above_level_not_needed"),
        ([marked, ex], 2, "example_tatoeba_not_needed_approved_book"),
        ([ex, marked], 2, "example_tatoeba_not_needed_approved_book"),
    ):
        assert replay(order)[1] == []
        admitted, reasons = apply()
        assert [e["passage"]["id"] for e in admitted] == [winner] and reasons == [refused]
    shown = preview._example_text_html(admitted[0]["text"], admitted[0]["above_level"])
    assert "<mark>Джмі́ль</mark> побіг" in shown and "джміль — (комаха) (Словники України" in shown
    for apostrophe in "'’ʼ":  # Defect class: the page explains a word with another apostrophe and does not mark it.
        shown = preview._example_text_html(
            f"У під{apostrophe}ї́зді темно.", {"word": "під'їзді", "gloss": admitted[0]["above_level"]["gloss"]}
        )
        assert "<mark>під" in shown and "ї́зді</mark> темно" in shown
    note = {"text": "див. чміль", "source": "sum20_articles", "target": "чміль", "locator": "x"}
    pointed = {**admitted[0]["above_level"]["gloss"], "pointer": note}
    shown = preview._example_text_html(admitted[0]["text"], {"word": "джміль", "gloss": pointed})
    assert "джміль — див. чміль (СУМ-20" in shown and ") чміль — (комаха) (Словники України" in shown
    # A marked sentence is not the readable one that would exclude a second marked sentence.
    readers.sources.execute("INSERT INTO textbooks VALUES(3,'third','1-klas-test','1','Книга','','',?)", (hard,))
    assert replay([marked, {**marked, "at": "textbooks:3 [0:23]"}])[1] == []
    assert [e["passage"]["id"] for e in apply()[0]] == [2, 3]
    for other in (None, {**flag, "recognisable": True}, {**flag, "meaning": {**meaning, "locator": "x"}}):
        card, skipped = replay([marked], example_change={"above_level": other})
        assert skipped == ["example_above_level_not_approved"] and not card["examples"]
    readers.puls_level = lambda lemma: "A1"
    assert replay([ex])[1] == []
    source["text"] += " "
    assert apply() == ([], ["decision_passage_changed"])
    source["text"] = book
    for change in (
        {"sense_id": "s2"},
        {"meaning_form_link_sha256": "0" * 64},
        {"definition_sha256": "1" * 64},
        {"doubt": True},
    ):
        assert replay([ex], review_change=change)[0] is None
    for change in ({"text": None}, {"chunk_sha256": None}, {"verdict": "reject"}, {"doubt": True}, {"pair": True}):
        card, skipped = replay([ex], example_change=change)
        assert skipped and not card["examples"]
    partial = {**ex, "text": book[:-1], "at": "tatoeba:11105487 [0:18]"}
    assert replay([partial])[1] == ["tatoeba_whole_sentence_required"]
    readers.sources.close()


def test_explicit_article_replays_only_the_reviewed_row_and_definition(tmp_path: Path, monkeypatch) -> None:
    """An unnumbered VTS binding must neither fall back to the mirror nor lose the exact source pin."""
    readers, words_doc, *_ = _make_zamok_binding_fixture()
    row = words_doc["rows"][0]
    cid = row["card_id"]
    text = "замок замо́к -мка́, ч. Пристрій для замикання дверей ключем. Джерело: ВТС"
    src = {"table": "slovnyk_me_entries", "id": 45, "sha256": sources.text_sha256(text)}
    forms = [
        {"id": 1, "form": "замок", "stressed": "замо́к", "tags": ["s", "v_naz"], "variant": 1},
        {"id": 2, "form": "замка", "stressed": "замка́", "tags": ["s", "v_rod"], "variant": 1},
    ]
    monkeypatch.setattr(readers, "ulif_forms", lambda uid: forms if uid == 76793 else [], raising=False)
    readers._vts["замок"] = [{**src, "article_text": text}]
    target = {**src, "partition": "article"}
    binding = {
        "entry": 128973,
        "ulif": [{"ulif_entry_id": 76793, "sense_gloss": "", "headword": "замо́к"}],
        "dictionary": target,
    }

    def decide(pick, review):
        picks = tmp_path / "picks.json"
        reviews = tmp_path / "reviews.json"
        picks.write_text(json.dumps({"rows": [{"card_id": cid, "binding": pick}]}))
        reviews.write_text(json.dumps({"rows": [{"card_id": cid, "binding": review}]}))
        return decisions.decide(
            picks,
            reviews,
            tmp_path / "out.json",
            readers,
            words_doc,
            picked_by_override={"model": "gemini-4-neon-high", "task": "pick"},
            approved_by_override={"model": "gpt-6.2-sol", "task": "review"},
            picks_sha256=hashlib.sha256(picks.read_bytes()).hexdigest(),
            root=tmp_path,
        )

    doc, skipped = decide(binding, binding)
    assert not skipped
    saved = doc["bindings"][cid]
    assert saved["dictionary"] == target

    def resolve(candidate):
        return build._resolve_verified_binding(candidate, cid, cid, row["word"], row["entry"], readers)

    resolved, reason = resolve(saved)
    assert resolved is not None and reason is None
    card = build.compile_word_card(readers, row, resolved, {}, {})
    assert card is not None
    identity = card["identity"]["dictionary"]
    assert identity["source"] == src["table"]
    assert identity["source_label"] == "ВТС (slovnyk.me)"
    assert identity["id"] == 45 and identity["sha256"] == src["sha256"]
    assert identity["partition"] == "article"
    [sense] = card["senses"]
    assert sense["definition"] == text[23:60]
    assert sense["definition_locator"] == "slovnyk_me_entries:45 [23:60]"

    unpinned = {k: v for k, v in target.items() if k != "sha256"}
    for bad in (None, {**binding, "dictionary": unpinned}, {**binding, "dictionary": {**target, "sha256": "0" * 64}}):
        for pair in ((bad, binding), (binding, bad)):
            rejected, reasons = decide(*pair)
            assert not rejected["bindings"] and reasons

    for bad_target, error in (
        (None, "binding_dictionary_entry_missing"),
        ({**target, "id": 46}, "binding_dictionary_entry_missing"),
        ({**target, "table": "sum20_articles"}, "binding_dictionary_entry_missing"),
        (unpinned, "binding_dictionary_digest_mismatch"),
        ({**target, "sha256": "0" * 64}, "binding_dictionary_digest_mismatch"),
        ({**target, "partition": "IX"}, "binding_malformed"),
    ):
        assert resolve({**saved, "dictionary": bad_target}) == (None, error)
    assert resolve({**saved, "dictionary_sha256": "0" * 64}) == (None, "binding_dictionary_digest_mismatch")
    assert resolve({**saved, "partition": "IX", "dictionary": {**target, "partition": "IX"}}) == (
        None,
        "binding_partition_missing:IX",
    )
    assert resolve({**saved, "decided_by": saved["decided_by"][:1]}) == (None, "binding_review_not_independent")
