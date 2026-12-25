import json
import sqlite3
import typing
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import pytest
import requests_mock as requests_mock_lib

from scripts.lexicon import enrich_manifest as enrich_manifest_module
from scripts.lexicon import load_relation_candidates as relation_loader
from scripts.lexicon import manifest_io
from scripts.lexicon.enrich_manifest import (
    _BALLA_REVERSE_SOURCE,
    _DROP_ANTONYM_LEMMAS,
    _SLOVNYK_UKRENG_SOURCE,
    _STYLE_MARKER_LABELS,
    _WRONG_ANTONYMS,
    _WRONG_SENSE_SYNONYMS,
    KAIKKI_SOURCE,
    _antonyms_wiktionary,
    _base_lemma,
    _build_paradigm,
    _cefr,
    _corpus_relation_pairs_by_headword,
    _curated_calque,
    _definition_antonym_relations,
    _definition_antonym_relations_by_headword,
    _definition_antonym_targets,
    _definition_cards,
    _definition_pointer_relations,
    _definition_pointer_relations_by_headword,
    _definition_synonym_targets,
    _dmklinger_key,
    _entry_has_learner_english_anchor,
    _etymology,
    _etymology_lookup_variants,
    _fill_learner_english_anchor_from_slovnyk_cache,
    _form_note_item_from_row,
    _form_notes_slovnyk,
    _grinchenko_definition_card,
    _homonym_relations,
    _homonym_relations_by_headword,
    _idioms,
    _idioms_frazeolohichnyi,
    _idioms_slovnyk,
    _kaikki_meaning,
    _kaikki_pronunciation,
    _kaikki_stress,
    _literary_attestation,
    _literary_excerpt,
    _meaning,
    _merge_antonym_relations,
    _merge_homonym_relations,
    _merge_paronym_relations,
    _merge_slovnyk_warning,
    _merge_synonym_relations,
    _morphology,
    _normalize_manifest_entries,
    _numbered_homonym_members,
    _paronym_pair_members,
    _paronym_relations,
    _paronym_relations_by_headword,
    _parse_translations,
    _prepare_cefr_estimates,
    _proper_noun_wikipedia_meaning,
    _proverbs_slovnyk,
    _resolve_definition_xref,
    _sense_correct_synonyms,
    _slovnyk_cache,
    _SlovnykTransientError,
    _split_usage_note_title,
    _strip_leading_headword_once,
    _style_markers_in_tag,
    _surface_gloss_hints,
    _translation,
    _usage_notes_slovnyk,
    _verb_aspect,
    _vts_definition_card,
    _warning_slovnyk,
    _xref_provenance_prefix,
    _xref_target_lemmas,
    clean_gloss,
    clean_html_entities,
)
from scripts.lexicon.source_attribution import (
    DAVYDOV_LABEL,
    E2U_LABEL,
    GOROH_LABEL,
    HOLOSKEVYCH_LABEL,
    KHRESHCHATYK_LABEL,
    LINGUISTIC_NORM_LABEL,
    MIYKLAS_LABEL,
    ORTHOEPY_LABEL,
    ORTHOGRAPHY_LABEL,
    PROVERBS_LABEL,
    SHTEPA_LABEL,
    VOLOSHCHAK_LABEL,
    WIKIDATA_LABEL,
    join_academic_source_labels,
)
from tests._host_path_guard import assert_no_checkout_paths


def _patch_vesum_analyses(monkeypatch, pos_by_word: dict[str, str]) -> None:
    def fake_analyses(word: str) -> tuple[tuple[str, str], ...]:
        pos = pos_by_word.get(word)
        return ((word, pos),) if pos else ()

    monkeypatch.setattr(enrich_manifest_module, "_vesum_word_analyses", fake_analyses)
    monkeypatch.setattr(
        enrich_manifest_module,
        "verify_word",
        lambda word: [{"lemma": word, "pos": pos_by_word[word]}] if word in pos_by_word else [],
    )


def _patch_grinchenko_vesum(monkeypatch, *headwords: str) -> None:
    """VESUM-verify the Грінченко card's fixed template prose plus ``headwords``
    (#6510 P1 fix gate); everything else stays unverified. Call with no
    ``headwords`` to verify the template only, e.g. to exercise the
    headword-rejected fail-closed path."""
    verified = {word.casefold() for word in enrich_manifest_module._GRINCHENKO_TEMPLATE_WORDS}
    verified.update(word.casefold() for word in headwords)

    def fake_analyses(word: str) -> tuple[tuple[str, str], ...]:
        return (("x", "noun"),) if word.casefold() in verified else ()

    monkeypatch.setattr(enrich_manifest_module, "_vesum_word_analyses", fake_analyses)


@pytest.fixture(autouse=True)
def isolated_canonical_sum20(monkeypatch):
    # These consumer unit tests supply canonical rows explicitly when needed.
    # Store-boundary behavior is exercised in test_sum20_lookup.py.
    monkeypatch.setattr(enrich_manifest_module, "_sum20_official_rows", lambda _word: ())
    monkeypatch.setattr(enrich_manifest_module, "_vts_store_rows", lambda _word: ())


def _canonical_sum20_row(monkeypatch, text: str, url: str = "https://example.invalid/sum20") -> None:
    monkeypatch.setattr(enrich_manifest_module, "_sum20_official_rows", lambda _word: ({
        "definition": text, "senses": [{"definition": text}], "url": url,
    },))


def _canonical_sum20_cache_rows(monkeypatch, cache_for) -> None:
    def rows(word):
        row = cache_for(word).get("lookups", {}).get("newsum")
        return ({"definition": row["text"], "url": row.get("source_url", "")},) if row else ()
    monkeypatch.setattr(enrich_manifest_module, "_sum20_official_rows", rows)


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE wiktionary (
            word TEXT NOT NULL,
            definitions TEXT DEFAULT '',
            synonyms TEXT DEFAULT ''
        );
        CREATE TABLE balla_en_uk (
            word TEXT NOT NULL,
            definition TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE sum11 (
            word TEXT NOT NULL,
            definition TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            sovietization_risk INTEGER NOT NULL DEFAULT 0,
            sovietization_keywords TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE grinchenko (
            word TEXT NOT NULL,
            definition TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE puls_cefr (
            word TEXT NOT NULL,
            guideword TEXT DEFAULT '',
            level TEXT DEFAULT '',
            pos TEXT DEFAULT '',
            type TEXT DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        );
        CREATE TABLE literary_texts (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source_file TEXT NOT NULL DEFAULT '',
            source_url TEXT DEFAULT '',
            author TEXT DEFAULT '',
            work TEXT DEFAULT '',
            work_id TEXT DEFAULT '',
            year INTEGER,
            genre TEXT DEFAULT '',
            language_period TEXT DEFAULT '',
            char_count INTEGER DEFAULT 0
        );
        CREATE VIRTUAL TABLE literary_fts USING fts5(
            title,
            text,
            content='literary_texts',
            content_rowid='id',
            tokenize='unicode61'
        );
        CREATE TABLE zno_documents (
            id INTEGER PRIMARY KEY,
            url TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE zno_tasks (
            id INTEGER PRIMARY KEY,
            document_id INTEGER,
            year INTEGER NOT NULL,
            task_no INTEGER NOT NULL,
            task_subtype TEXT NOT NULL DEFAULT '',
            paronym_pair TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE paronyms_cache (
            id INTEGER PRIMARY KEY,
            word_a TEXT NOT NULL,
            word_b TEXT NOT NULL,
            definition TEXT NOT NULL
        );
        CREATE TABLE relation_pairs (
            id INTEGER PRIMARY KEY,
            relation TEXT NOT NULL,
            word_a TEXT NOT NULL,
            word_b TEXT NOT NULL,
            gloss_a TEXT DEFAULT '',
            gloss_b TEXT DEFAULT '',
            source TEXT NOT NULL,
            source_url TEXT DEFAULT '',
            confidence TEXT DEFAULT 'medium',
            review_status TEXT DEFAULT 'candidate',
            added_at TEXT
        );
        """
    )
    return conn


def _url_hostname(url: str) -> str | None:
    return urlparse(url).hostname


def test_cleanup_helpers_strip_chunk_and_decode_entities() -> None:
    assert clean_gloss("Good morning — chunk, unstressed `[о]` stays clean") == "Good morning"
    assert clean_html_entities("20&amp;nbsp;Гц &amp;lt;br&amp;gt;") == "20 Гц <br>"


def test_base_lemma_splits_pairs_without_lowercasing_non_pairs() -> None:
    non_pair = " Київ "

    assert _base_lemma("варити / зварити") == "варити"
    assert _base_lemma("Київ") == "Київ"
    assert _base_lemma(non_pair) == non_pair


def test_normalize_manifest_entries_strips_acute_and_merges_duplicates() -> None:
    manifest = {
        "entries": [
            {
                "lemma": "авантю\u0301рний",
                "url_slug": "авантю-рний",
                "gloss": "adventurous",
                "course_usage": [{"track": "a1", "module_num": 1, "slug": "m1", "context": "built_vocabulary"}],
            },
            {
                "lemma": "авантюрний",
                "url_slug": "авантюрний",
                "pos": "adj",
                "course_usage": [{"track": "a1", "module_num": 2, "slug": "m2", "context": "built_vocabulary"}],
            },
            {"lemma": "їжак", "url_slug": "їжак"},
        ]
    }

    assert _normalize_manifest_entries(manifest) > 0

    entries = {entry["lemma"]: entry for entry in manifest["entries"]}
    assert set(entries) == {"авантюрний", "їжак"}
    assert entries["авантюрний"]["url_slug"] == "авантюрний"
    assert entries["авантюрний"]["pos"] == "adj"
    assert [usage["slug"] for usage in entries["авантюрний"]["course_usage"]] == ["m1", "m2"]
    assert "\u0301" not in entries["авантюрний"]["lemma"]
    assert entries["їжак"]["lemma"] == "їжак"


def test_build_noun_paradigm_groups_cases_by_number() -> None:
    forms = [
        {"form": "вікну", "label": "сер., давальний"},
        {"form": "вікно", "label": "сер., кличний"},
        {"form": "вікні", "label": "сер., місцевий"},
        {"form": "вікну", "label": "сер., місцевий"},
        {"form": "вікно", "label": "сер., називний"},
        {"form": "вікном", "label": "сер., орудний"},
        {"form": "вікна", "label": "сер., родовий"},
        {"form": "вікно", "label": "сер., знахідний"},
        {"form": "вікнам", "label": "множина, давальний"},
        {"form": "вікна", "label": "множина, кличний"},
        {"form": "вікнах", "label": "множина, місцевий"},
        {"form": "вікна", "label": "множина, називний"},
        {"form": "вікнами", "label": "множина, орудний"},
        {"form": "вікон", "label": "множина, родовий"},
        {"form": "вікна", "label": "множина, знахідний"},
    ]

    paradigm = _build_paradigm("noun", forms)

    assert paradigm is not None
    assert paradigm["kind"] == "noun"
    cases = paradigm["cases"]
    assert list(cases) == [
        "називний",
        "родовий",
        "давальний",
        "знахідний",
        "орудний",
        "місцевий",
        "кличний",
    ]
    assert cases["називний"] == {"singular": "вікно", "plural": "вікна"}
    assert cases["родовий"] == {"singular": "вікна", "plural": "вікон"}
    assert cases["давальний"] == {"singular": "вікну", "plural": "вікнам"}
    assert cases["знахідний"] == {"singular": "вікно", "plural": "вікна"}
    assert cases["орудний"] == {"singular": "вікном", "plural": "вікнами"}
    assert cases["місцевий"] == {"singular": "вікні / вікну", "plural": "вікнах"}
    assert cases["кличний"] == {"singular": "вікно", "plural": "вікна"}


def test_build_verb_paradigm_collapses_variants() -> None:
    forms = [
        {"form": "навчатимемось", "label": "майбутній, множина, 1 ос."},
        {"form": "навчатимемося", "label": "майбутній, множина, 1 ос."},
        {"form": "навчатимемся", "label": "майбутній, множина, 1 ос."},
        {"form": "навчатиметесь", "label": "майбутній, множина, 2 ос."},
        {"form": "навчатиметеся", "label": "майбутній, множина, 2 ос."},
        {"form": "навчатимуться", "label": "майбутній, множина, 3 ос."},
        {"form": "навчатимусь", "label": "майбутній, однина, 1 ос."},
        {"form": "навчатимуся", "label": "майбутній, однина, 1 ос."},
        {"form": "навчатимешся", "label": "майбутній, однина, 2 ос."},
        {"form": "навчатиметься", "label": "майбутній, однина, 3 ос."},
        {"form": "навчаймось", "label": "наказовий, множина, 1 ос."},
        {"form": "навчаймося", "label": "наказовий, множина, 1 ос."},
        {"form": "навчайтесь", "label": "наказовий, множина, 2 ос."},
        {"form": "навчайтеся", "label": "наказовий, множина, 2 ос."},
        {"form": "навчайсь", "label": "наказовий, однина, 2 ос."},
        {"form": "навчайся", "label": "наказовий, однина, 2 ос."},
        {"form": "навчатися", "label": "інфінітив"},
        {"form": "навчатись", "label": "інфінітив"},
        {"form": "навчаться", "label": "інфінітив"},
        {"form": "навчалась", "label": "минулий, жін."},
        {"form": "навчалася", "label": "минулий, жін."},
        {"form": "навчавсь", "label": "минулий, чол."},
        {"form": "навчався", "label": "минулий, чол."},
        {"form": "навчалось", "label": "минулий, сер."},
        {"form": "навчалося", "label": "минулий, сер."},
        {"form": "навчались", "label": "минулий, множина"},
        {"form": "навчалися", "label": "минулий, множина"},
        {"form": "навчаємось", "label": "теперішній, множина, 1 ос."},
        {"form": "навчаємося", "label": "теперішній, множина, 1 ос."},
        {"form": "навчаємся", "label": "теперішній, множина, 1 ос."},
        {"form": "навчаєтесь", "label": "теперішній, множина, 2 ос."},
        {"form": "навчаєтеся", "label": "теперішній, множина, 2 ос."},
        {"form": "навчаються", "label": "теперішній, множина, 3 ос."},
        {"form": "навчаюсь", "label": "теперішній, однина, 1 ос."},
        {"form": "навчаюся", "label": "теперішній, однина, 1 ос."},
        {"form": "навчаєшся", "label": "теперішній, однина, 2 ос."},
        {"form": "навчається", "label": "теперішній, однина, 3 ос."},
    ]

    paradigm = _build_paradigm("verb", forms)

    assert paradigm is not None
    assert paradigm["kind"] == "verb"
    assert paradigm["infinitive"] == "навчатися / навчатись"
    assert "навчаться" not in paradigm["infinitive"]
    assert paradigm["tenses"]["майбутній"]["множина"]["1"] == "навчатимемось / навчатимемося / навчатимемся"
    assert paradigm["tenses"]["теперішній"]["множина"]["1"] == "навчаємось / навчаємося / навчаємся"
    assert paradigm["tenses"]["теперішній"]["однина"]["3"] == "навчається"
    assert paradigm["imperative"]["множина"]["1"] == "навчаймось / навчаймося"
    assert paradigm["imperative"]["однина"]["2"] == "навчайсь / навчайся"
    assert paradigm["past"]["чол."] == "навчавсь / навчався"
    assert paradigm["past"]["жін."] == "навчалась / навчалася"
    assert paradigm["past"]["сер."] == "навчалось / навчалося"
    assert paradigm["past"]["множина"] == "навчались / навчалися"


def test_build_verb_paradigm_maps_impers_to_first_class_field() -> None:
    """VESUM ``verb:imperf:impers`` (читано) decodes to the label "безособова
    форма" (dict_uk tagset doc: "impers    безособова форма") and must land in
    its own paradigm field rather than being dropped as an unmatched cell (#7611)."""
    forms = [
        {"form": "читати", "label": "інфінітив"},
        {"form": "читаю", "label": "теперішній, однина, 1 ос."},
        {"form": "читано", "label": "безособова форма"},
    ]

    paradigm = _build_paradigm("verb", forms)

    assert paradigm is not None
    assert paradigm["impersonal"] == "читано"
    assert paradigm["tenses"]["теперішній"]["однина"]["1"] == "читаю"


def test_build_verb_paradigm_empty_label_quarantines_row_not_whole_paradigm() -> None:
    """A row whose VESUM tag decoded to an empty label (the pre-fix impers bug,
    or any future unmapped tag token) used to wipe the entire paradigm. It must
    now be dropped on its own, keeping every other cell intact (#7611)."""
    forms = [
        {"form": "читати", "label": "інфінітив"},
        {"form": "читаю", "label": "теперішній, однина, 1 ос."},
        {"form": "читав", "label": "минулий, чол."},
        {"form": "щось-незрозуміле", "label": ""},
    ]

    paradigm = _build_paradigm("verb", forms)

    assert paradigm is not None
    assert paradigm["tenses"]["теперішній"]["однина"]["1"] == "читаю"
    assert paradigm["past"]["чол."] == "читав"
    assert "щось-незрозуміле" not in _collect_paradigm_forms(paradigm)


def test_build_verb_paradigm_unknown_nonempty_label_is_dropped_not_guessed() -> None:
    """An unrecognized non-empty label must stay diagnostic: dropped from the
    paradigm rather than silently folded into some other field (#7611)."""
    forms = [
        {"form": "читати", "label": "інфінітив"},
        {"form": "читаю", "label": "теперішній, однина, 1 ос."},
        {"form": "щосьновітаговічне", "label": "геть незнана мітка"},
    ]

    paradigm = _build_paradigm("verb", forms)

    assert paradigm is not None
    assert paradigm["tenses"]["теперішній"]["однина"]["1"] == "читаю"
    assert "щосьновітаговічне" not in _collect_paradigm_forms(paradigm)


def test_build_verb_paradigm_unrecognized_tense_cell_quarantines_row_only() -> None:
    """An unparseable person/number cell under a known tense head (e.g. a
    person token outside 1/2/3) must not wipe the tense — only that cell (#7611)."""
    forms = [
        {"form": "читати", "label": "інфінітив"},
        {"form": "читаю", "label": "теперішній, однина, 1 ос."},
        {"form": "щось", "label": "теперішній, однина, 9 ос."},
    ]

    paradigm = _build_paradigm("verb", forms)

    assert paradigm is not None
    assert paradigm["tenses"]["теперішній"]["однина"] == {"1": "читаю"}


def test_build_verb_paradigm_partial_tense_keeps_only_attested_cells() -> None:
    """Previously an incompletely-attested tense (missing persons) wiped the
    whole paradigm. Now the tense reports only the cells that are attested (#7611)."""
    forms = [
        {"form": "читати", "label": "інфінітив"},
        {"form": "читаю", "label": "теперішній, однина, 1 ос."},
    ]

    paradigm = _build_paradigm("verb", forms)

    assert paradigm is not None
    assert paradigm["tenses"]["теперішній"]["однина"] == {"1": "читаю"}
    assert paradigm["tenses"]["теперішній"]["множина"] == {}


def test_build_verb_paradigm_partial_past_keeps_only_attested_cells() -> None:
    """Previously an incompletely-attested past (missing gender/number cells)
    wiped the whole paradigm. Now ``past`` reports only attested cells (#7611)."""
    forms = [
        {"form": "читати", "label": "інфінітив"},
        {"form": "читав", "label": "минулий, чол."},
    ]

    paradigm = _build_paradigm("verb", forms)

    assert paradigm is not None
    assert paradigm["past"] == {"чол.": "читав"}


def _collect_paradigm_forms(paradigm: dict) -> set[str]:
    """Flatten every form string a verb paradigm reports, for negative assertions."""
    out: set[str] = set()

    def _walk(value: object) -> None:
        if isinstance(value, str):
            out.update(part.strip() for part in value.split(" / "))
        elif isinstance(value, dict):
            for item in value.values():
                _walk(item)

    _walk(paradigm)
    return out


def test_morphology_verb_paradigm_includes_present_past_imperative_and_impersonal(
    monkeypatch,
) -> None:
    """VESUM-backed fixture (data/vesum.db, ``lemma='читати' AND pos='verb'``):
    real word forms and real tags, trimmed to the unmarked forms. Regression
    test for #7611 — the impers row (читано) used to decode to an empty label
    and wipe the whole paradigm; it must now survive as its own field alongside
    present, past, and imperative."""

    def fake_verify_lemma(lemma: str) -> list[dict[str, str]]:
        assert lemma == "читати"
        return [
            {"word_form": "читати", "tags": "verb:imperf:inf", "pos": "verb"},
            {"word_form": "читано", "tags": "verb:imperf:impers", "pos": "verb"},
            {"word_form": "читаю", "tags": "verb:imperf:pres:s:1", "pos": "verb"},
            {"word_form": "читаєш", "tags": "verb:imperf:pres:s:2", "pos": "verb"},
            {"word_form": "читає", "tags": "verb:imperf:pres:s:3", "pos": "verb"},
            {"word_form": "читаємо", "tags": "verb:imperf:pres:p:1", "pos": "verb"},
            {"word_form": "читаєте", "tags": "verb:imperf:pres:p:2", "pos": "verb"},
            {"word_form": "читають", "tags": "verb:imperf:pres:p:3", "pos": "verb"},
            {"word_form": "читав", "tags": "verb:imperf:past:m", "pos": "verb"},
            {"word_form": "читала", "tags": "verb:imperf:past:f", "pos": "verb"},
            {"word_form": "читало", "tags": "verb:imperf:past:n", "pos": "verb"},
            {"word_form": "читали", "tags": "verb:imperf:past:p", "pos": "verb"},
            {"word_form": "читай", "tags": "verb:imperf:impr:s:2", "pos": "verb"},
            {"word_form": "читаймо", "tags": "verb:imperf:impr:p:1", "pos": "verb"},
            {"word_form": "читайте", "tags": "verb:imperf:impr:p:2", "pos": "verb"},
        ]

    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", fake_verify_lemma)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("читати")

    assert morphology is not None
    paradigm = morphology["paradigm"]
    assert paradigm["kind"] == "verb"
    assert paradigm["infinitive"] == "читати"
    assert paradigm["impersonal"] == "читано"
    assert paradigm["tenses"]["теперішній"]["однина"] == {"1": "читаю", "2": "читаєш", "3": "читає"}
    assert paradigm["tenses"]["теперішній"]["множина"] == {"1": "читаємо", "2": "читаєте", "3": "читають"}
    assert paradigm["past"] == {"чол.": "читав", "жін.": "читала", "сер.": "читало", "множина": "читали"}
    assert paradigm["imperative"]["однина"]["2"] == "читай"
    assert paradigm["imperative"]["множина"] == {"1": "читаймо", "2": "читайте"}


def test_build_paradigm_omits_unstructured_pos() -> None:
    assert _build_paradigm("adv", [{"form": "добре", "label": ""}]) is None


def test_morphology_can_use_base_form_from_pair_lemma(monkeypatch) -> None:
    calls: list[str] = []

    def fake_verify_lemma(lemma: str) -> list[dict[str, str]]:
        calls.append(lemma)
        if lemma != "варити":
            return []
        return [
            {"word_form": "варити", "tags": "verb:inf", "pos": "verb"},
            {"word_form": "варю", "tags": "verb:pres:s:1", "pos": "verb"},
        ]

    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", fake_verify_lemma)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology(_base_lemma("варити / зварити"))

    assert calls == ["варити"]
    assert morphology is not None
    assert morphology["pos"] == "дієслово"
    assert morphology["forms"][0] == {"form": "варити", "label": "інфінітив", "tags": "verb:inf"}


def test_vesum_passive_participle_gets_presentation_and_verified_parent(monkeypatch) -> None:
    """Regression fixture for «прийнятий» (adjp:pasv:perf, #5918)."""
    rows = [
        {"word_form": "прийнятий", "tags": "adj:m:v_naz:adjp:pasv:perf", "pos": "adj"},
        {"word_form": "прийнята", "tags": "adj:f:v_naz:adjp:pasv:perf", "pos": "adj"},
    ]
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: rows)
    monkeypatch.setattr(
        enrich_manifest_module,
        "verify_word",
        lambda word: (
            [{"lemma": "прийняти", "pos": "verb", "tags": "verb:perf:inf"}]
            if word == "прийняти"
            else [{"lemma": "прийнятий", "pos": "adj", "tags": "adj:m:v_naz:adjp:pasv:perf"}]
        ),
    )
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    entry: dict[str, object] = {
        "lemma": "прийнятий",
        "gloss": "accepted; admitted; adopted",
        "enrichment": {"meaning": {"definitions": ["Дієпр. пас. мин. ч. до прийня́ти."], "source": "fixture"}},
    }

    assert enrich_manifest_module.apply_participle_presentation(
        entry,
        available_lemmas={"прийняти", "прийнятий"},
    )
    paradigm = entry["enrichment"]["morphology"]["paradigm"]
    assert paradigm == {
        "kind": "participle",
        "voice": "passive",
        "aspect": "perfective",
        "verb": "прийняти",
        "verb_url_slug": "прийняти",
    }
    assert enrich_manifest_module.promotion_entry_gate_violations([entry]) == []


def test_participle_gate_rejects_bare_adjective_and_cyrillic_gloss(monkeypatch) -> None:
    monkeypatch.setattr(
        enrich_manifest_module,
        "verify_word",
        lambda word: [{"lemma": word, "pos": "adj", "tags": "adj:m:v_naz:adjp:pasv:perf"}],
    )

    violations = enrich_manifest_module.promotion_entry_gate_violations(
        [{"lemma": "прийнятий", "gloss": "Дієпр. пас. мин. ч. до прийняти."}]
    )

    assert any("Cyrillic-only" in violation for violation in violations)
    assert any("requires participle presentation" in violation for violation in violations)


# --- #4891: style-marked forms segregated out of the modern paradigm ---


def _korysnyi_vesum_rows() -> list[dict[str, str]]:
    """Minimal VESUM fixture for корисний: the modern paradigm plus the :long
    (нестягнені) forms that must be segregated. Mirrors data/vesum.db shape."""
    return [
        {"word_form": "корисний", "tags": "adj:m:v_naz:compb", "pos": "adj"},
        {"word_form": "корисна", "tags": "adj:f:v_naz:compb", "pos": "adj"},
        {"word_form": "корисне", "tags": "adj:n:v_naz:compb", "pos": "adj"},
        {"word_form": "корисні", "tags": "adj:p:v_naz:compb", "pos": "adj"},
        {"word_form": "корисная", "tags": "adj:f:v_naz:compb:long", "pos": "adj"},
        {"word_form": "кориснеє", "tags": "adj:n:v_naz:compb:long", "pos": "adj"},
        {"word_form": "кориснії", "tags": "adj:p:v_naz:compb:long", "pos": "adj"},
    ]


def test_style_markers_match_whole_tokens_only() -> None:
    # A raw :long adjective tag surfaces the long marker …
    assert _style_markers_in_tag("adj:f:v_naz:compb:long") == ["long"]
    # … a plain modern-paradigm tag surfaces nothing …
    assert _style_markers_in_tag("adj:f:v_naz:compb") == []
    # … `subst` (nonstandard forms) is a style marker, not a grammatical sub-tag (#5092).
    assert _style_markers_in_tag("noun:anim:m:v_dav:prop:lname:subst") == ["subst"]
    assert _STYLE_MARKER_LABELS["subst"] == "нестандартна форма"
    # … `ns` (pluralia tantum) is grammatical, NOT a style marker, so двері is clean.
    assert _style_markers_in_tag("noun:inanim:p:v_naz:ns") == []
    assert "ns" not in _STYLE_MARKER_LABELS


def test_morphology_segregates_marked_forms_into_marked_group(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: _korysnyi_vesum_rows())
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("корисний")

    assert morphology is not None
    # The modern paradigm carries only the 4 unmarked rows; the count matches.
    modern_forms = {row["form"] for row in morphology["forms"]}
    assert modern_forms == {"корисний", "корисна", "корисне", "корисні"}
    assert morphology["form_count"] == 4
    assert {"корисная", "кориснеє", "кориснії"}.isdisjoint(modern_forms)
    # The :long forms are segregated with the doc-verified нестягнена label.
    assert morphology["marked_form_count"] == 3
    marked = morphology["marked_forms"]
    assert [row["form"] for row in marked] == ["корисная", "кориснеє", "кориснії"]
    assert all(row["marker"] == "long" for row in marked)
    assert all(row["marker_label"] == "нестягнена форма" for row in marked)
    # The grammatical label is preserved alongside the style label.
    assert marked[0]["label"] == "жін., називний"


def test_morphology_marked_form_stress_applies_like_modern_rows(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: _korysnyi_vesum_rows())
    monkeypatch.setattr(
        enrich_manifest_module,
        "resolve_paradigm_stress",
        lambda lemma, form, tags, pos: {"form": f"{form}́", "source": "fixture"} if form == "корисная" else None,
    )

    morphology = _morphology("корисний")

    assert morphology is not None
    marked_by_form = {row["form"]: row for row in morphology["marked_forms"]}
    assert marked_by_form["корисная"]["stress"] == "корисная́"
    assert "stress" not in marked_by_form["кориснеє"]


def test_unknown_grammatical_token_stays_in_modern_paradigm(monkeypatch) -> None:
    # A token that is NOT a style marker (grammatical/unknown) must never be
    # segregated — it stays inline, unchanged. `arch` IS a style marker, so it goes.
    rows = [
        {"word_form": "сад", "tags": "noun:inanim:m:v_naz", "pos": "noun"},
        {"word_form": "садку", "tags": "noun:inanim:m:v_dav:xp1", "pos": "noun"},
        {"word_form": "садовий", "tags": "noun:inanim:m:v_naz:arch", "pos": "noun"},
    ]
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: rows)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("сад")

    assert morphology is not None
    modern_forms = {row["form"] for row in morphology["forms"]}
    assert "садку" in modern_forms  # grammatical xp1 token → unchanged, stays modern
    assert "садовий" not in modern_forms  # arch → segregated
    assert [row["marker_label"] for row in morphology["marked_forms"]] == ["застаріла форма"]


def test_segregated_but_unlabelled_marker_gets_generic_label(monkeypatch) -> None:
    # If a future VESUM style flag is added to the segregation set before its Ukrainian
    # label is authored, the form is still segregated but carries the honest generic
    # label «інша маркована форма» — never a guessed description (#M-4).
    monkeypatch.setattr(enrich_manifest_module, "_STYLE_MARKERS", frozenset({"long", "newmk"}))
    rows = [
        {"word_form": "новий", "tags": "adj:m:v_naz", "pos": "adj"},
        {"word_form": "новомк", "tags": "adj:m:v_naz:newmk", "pos": "adj"},
    ]
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: rows)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("новий")

    assert morphology is not None
    assert {row["form"] for row in morphology["forms"]} == {"новий"}
    marked = morphology["marked_forms"]
    assert marked[0]["marker"] == "newmk"
    assert marked[0]["marker_label"] == enrich_manifest_module._GENERIC_STYLE_MARKER_LABEL
    assert marked[0]["marker_label"] == "інша маркована форма"


def test_morphology_pluralia_tantum_ns_stays_in_modern_paradigm(monkeypatch) -> None:
    # двері carries :ns on every form; that is a grammatical class (pluralia tantum),
    # not a style marker — the whole paradigm must remain modern, else A1 words empty out.
    rows = [
        {"word_form": "двері", "tags": "noun:inanim:p:v_naz:ns", "pos": "noun"},
        {"word_form": "дверей", "tags": "noun:inanim:p:v_rod:ns", "pos": "noun"},
        {"word_form": "дверям", "tags": "noun:inanim:p:v_dav:ns", "pos": "noun"},
    ]
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: rows)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("двері")

    assert morphology is not None
    assert morphology["form_count"] == 3
    assert "marked_forms" not in morphology
    assert "marked_form_count" not in morphology


def test_morphology_unmarked_lemma_omits_marked_keys(monkeypatch) -> None:
    # A fully unmarked lemma produces the pre-#4891 shape: no marked_forms /
    # marked_form_count keys, and form_count == len(forms).
    rows = [
        {"word_form": "робота", "tags": "noun:inanim:f:v_naz", "pos": "noun"},
        {"word_form": "роботи", "tags": "noun:inanim:f:v_rod", "pos": "noun"},
    ]
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: rows)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("робота")

    assert morphology is not None
    assert set(morphology) == {"pos", "form_count", "forms", "source"}
    assert morphology["form_count"] == len(morphology["forms"]) == 2


def test_morphology_form_count_matches_rendered_rows_after_cap(monkeypatch) -> None:
    # form_count is reported AFTER the cap so it never disagrees with the rows shown
    # (pre-#4891: «41 форм» beside 40 rows). 45 distinct unmarked rows → capped to 40.
    rows = [{"word_form": f"форма{i}", "tags": "noun:inanim:f:v_naz", "pos": "noun"} for i in range(45)]
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: rows)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("форма")

    assert morphology is not None
    assert len(morphology["forms"]) == enrich_manifest_module._MORPHOLOGY_FORM_CAP
    assert morphology["form_count"] == len(morphology["forms"])


def test_legacy_synonym_sources_drop_wordnet_noise() -> None:
    conn = _conn()
    conn.execute(
        "INSERT INTO wiktionary VALUES (?, ?, ?)",
        ("кава", "[]", json.dumps(["кавове зерно", "кофе", "галка"], ensure_ascii=False)),
    )
    conn.executemany(
        "INSERT INTO balla_en_uk VALUES (?, ?, ?)",
        [
            ("mother", "мати, мама, матуся", "mother: мати, мама, матуся"),
            ("chair", "стілець; крісло", "chair: стілець; крісло"),
            ("house", "будинок, дім; хата; домівка", "house: будинок, дім; хата; домівка"),
            ("fine", "прекрасно", "fine: прекрасно"),
        ],
    )
    conn.execute(
        "INSERT INTO sum11 (word, definition) VALUES (?, ?)",
        ("чудово", "Уживається як вияв похвали; прекрасно, чудесно."),
    )

    assert _sense_correct_synonyms(conn, "кава") == []
    assert _sense_correct_synonyms(conn, "мама") == ["мати", "матуся"]
    assert _sense_correct_synonyms(conn, "стілець") == ["крісло"]
    assert _sense_correct_synonyms(conn, "дім") == ["будинок", "хата", "домівка"]
    # "чудесно" was only reachable by reading the СУМ-11 definition above; with the
    # Soviet dictionary no longer consulted (2026-06-26) it is correctly dropped.
    assert _sense_correct_synonyms(conn, "чудово") == ["прекрасно"]

    all_synonyms = [
        synonym
        for lemma in ("кава", "мама", "стілець", "дім", "чудово")
        for synonym in _sense_correct_synonyms(conn, lemma)
    ]
    assert not any(any("A" <= char <= "Z" or "a" <= char <= "z" for char in synonym) for synonym in all_synonyms)
    assert "жахливо" not in all_synonyms
    assert "блискуче" not in all_synonyms


def test_wrong_sense_synonyms_are_authentic_not_russianisms() -> None:
    # Contract guard: every excluded term is per-lemma sense-scoped, never a
    # blanket entry. Keys are base lemmas; the excluded words must NOT leak into
    # the global _BLOCKED_SYNONYMS stoplist (they are valid Ukrainian).
    blocked = enrich_manifest_module._BLOCKED_SYNONYMS
    for lemma, excluded in _WRONG_SENSE_SYNONYMS.items():
        assert lemma == lemma.casefold(), f"key {lemma!r} must be casefolded"
        assert excluded, f"{lemma} must list at least one excluded term"
        for term in excluded:
            assert term not in blocked, f"{term} is valid Ukrainian — must not be globally blocked"


def test_slovnyk_idioms_extract_known_phrase_card() -> None:
    cache = {
        "lookups": {
            "phraseology": {
                "dictionary_slug": "phraseology",
                "dictionary_label": "Фразеологічний словник української мови",
                "source_url": "https://slovnyk.me/dict/phraseology/яблуко",
                "word": "яблуко",
                "text": (
                    "яблуко я́блуко ро́збрату (чвар), книжн. "
                    "Причина ворожнечі, суперечок, незгод між ким-небудь. Джерело: тест"
                ),
            }
        }
    }

    section = _idioms_slovnyk("яблуко", cache)

    assert section is not None
    # #6459: multi-idiom nests keep the acute stress on the idiom head so learners
    # see stress placement per idiom, matching _parse_phraseology_items intent.
    assert section["items"][0]["text"] == "я́блуко ро́збрату (чвар), книжн"
    assert section["items"][0]["phrase"] == "я́блуко ро́збрату (чвар), книжн"
    assert "Причина ворожнечі" in section["items"][0]["definition"]


def test_slovnyk_article_parser_captures_bold_saying_paragraph_structure() -> None:
    """#6462: slovnyk.me's proverbs page bolds each saying in its own <p> and
    leaves the following plain-text gloss <p> unbolded. Verified against the
    live page https://slovnyk.me/dict/proverbs/свіжий (2026-08-09): two
    bold/plain pairs, no other markup around them."""
    html = (
        "<html><head><title>свіжий — Приповідки або українсько-народня філософія</title>"
        '<link rel="canonical" href="https://slovnyk.me/dict/proverbs/свіжий"></head>'
        '<body><section id="dictionary-acticle"><article><h1>свіжий</h1>'
        "<p><span><strong>На свіжий цвіт і бджола сідає, а зів’ялий обминає.</strong></span></p>"
        "<p><span>Молоде і гарне має більшу привабливість, ніж старе.</span></p>"
        "<p><span><strong>Свіжий, як сироїжка.</strong></span></p>"
        "<p><span>Має свіжий вигляд.</span></p>"
        '<div class="row"><div class="col"><small class="source">'
        "<span>Джерело: </span><span>Приповідки або українсько-народня філософія</span>"
        "</small></div></div>"
        "</article></section></body></html>"
    )

    row = enrich_manifest_module._parse_slovnyk_entry(
        html, lemma="свіжий", lookup_word="свіжий", slug="proverbs", url="https://slovnyk.me/dict/proverbs/свіжий"
    )

    assert row is not None
    assert row["paragraphs"] == [
        {"text": "На свіжий цвіт і бджола сідає, а зів’ялий обминає.", "strong": True},
        {"text": "Молоде і гарне має більшу привабливість, ніж старе.", "strong": False},
        {"text": "Свіжий, як сироїжка.", "strong": True},
        {"text": "Має свіжий вигляд.", "strong": False},
    ]
    # The Джерело citation sits in a <small>, never a <p>, so it never becomes
    # a spurious "gloss" paragraph.
    assert not any("Джерело" in p["text"] for p in row["paragraphs"])


def test_parse_slovnyk_entry_keeps_requested_https_url_when_canonical_scheme_drifts() -> None:
    """Canonical scheme drift: a real article whose ``rel=canonical`` is
    ``http://slovnyk.me/...`` must still validate.

    ``_parse_slovnyk_entry`` used to store that canonical link as
    ``source_url``. ``_valid_slovnyk_positive`` admits only ``https``, so every
    such page became ``parse_error`` / ``unusable_article`` and five in a row
    stopped the crawl. The retained locator is the https URL the caller
    requested. The validator still rejects an http locator.
    """
    lookup = "постелити"
    requested = f"https://slovnyk.me/dict/vts/{quote(lookup, safe='')}"
    html = (
        "<html><head><title>постелити</title>"
        '<link rel="canonical" href="http://slovnyk.me/dict/vts/постелити">'
        "</head><body>"
        '<section id="dictionary-article"><article><h1>постелити</h1>'
        "<p>синтетична стаття</p>"
        "</article></section></body></html>"
    )

    row = enrich_manifest_module._parse_slovnyk_entry(html, lemma=lookup, lookup_word=lookup, slug="vts", url=requested)

    assert row is not None
    assert "синтетична стаття" in row["text"]
    assert row["source_url"] == requested
    assert enrich_manifest_module._valid_slovnyk_positive(row, "vts", lookup)
    rejected = dict(row)
    rejected["source_url"] = "http://slovnyk.me/dict/vts/постелити"
    assert enrich_manifest_module._valid_slovnyk_positive(rejected, "vts", lookup) is False


def test_parse_proverb_items_pairs_bold_saying_with_plain_gloss() -> None:
    from scripts.lexicon.enrich_manifest import _parse_proverb_items

    paragraphs = [
        {"text": "На свіжий цвіт і бджола сідає, а зів’ялий обминає.", "strong": True},
        {"text": "Молоде і гарне має більшу привабливість, ніж старе.", "strong": False},
        {"text": "Свіжий, як сироїжка.", "strong": True},
        {"text": "Має свіжий вигляд.", "strong": False},
    ]

    items = _parse_proverb_items(paragraphs, "свіжий")

    assert [item["text"] for item in items] == [
        "На свіжий цвіт і бджола сідає, а зів’ялий обминає",
        "Свіжий, як сироїжка",
    ]
    assert items[0]["gloss"] == "Молоде і гарне має більшу привабливість, ніж старе."
    assert items[1]["gloss"] == "Має свіжий вигляд."
    assert all(item["source"] == "Приповідки або українсько-народня філософія" for item in items)


def test_parse_proverb_items_keeps_multi_sentence_gloss_as_one_item() -> None:
    """Verified against https://slovnyk.me/dict/proverbs/робота (2026-08-09): the
    gloss for "До роботи не силуйте..." is TWO sentences in one <p>. Pairing on
    the <p> boundary (not sentence-ending periods) must keep it one gloss, not
    split it into a phantom second proverb."""
    from scripts.lexicon.enrich_manifest import _parse_proverb_items

    paragraphs = [
        {"text": "До роботи не силуйте, а до їди таки бийте.", "strong": True},
        {"text": "Значіння, як і сказано. Байдуже про роботу, аби голоден не був.", "strong": False},
        {"text": "Набрав роботи, як бик на роги.", "strong": True},
        {"text": "Набрав обов'язків понад силу.", "strong": False},
    ]

    items = _parse_proverb_items(paragraphs, "робота")

    assert len(items) == 2
    assert items[0]["text"] == "До роботи не силуйте, а до їди таки бийте"
    assert items[0]["gloss"] == "Значіння, як і сказано. Байдуже про роботу, аби голоден не був."


def test_parse_proverb_items_drops_bold_paragraph_with_no_gloss_but_keeps_saying() -> None:
    from scripts.lexicon.enrich_manifest import _parse_proverb_items

    # A trailing bold saying with nothing after it (end of article) still yields
    # an item; a saying is never dropped just because it has no gloss (gloss is
    # optional per the design schema, #6462).
    paragraphs = [{"text": "Тоді маю, як в руці тримаю.", "strong": True}]

    items = _parse_proverb_items(paragraphs, "мати")

    assert items == [{"text": "Тоді маю, як в руці тримаю", "source": PROVERBS_LABEL}]


def test_parse_proverb_items_deduplicates_repeated_saying() -> None:
    from scripts.lexicon.enrich_manifest import _parse_proverb_items

    paragraphs = [
        {"text": "Свіжий, як сироїжка.", "strong": True},
        {"text": "Має свіжий вигляд.", "strong": False},
        {"text": "Свіжий, як сироїжка.", "strong": True},
        {"text": "Дубль.", "strong": False},
    ]

    items = _parse_proverb_items(paragraphs, "свіжий")

    assert len(items) == 1


def test_proverbs_slovnyk_attaches_mirror_only_attribution() -> None:
    cache = {
        "lookups": {
            "proverbs": {
                "dictionary_slug": "proverbs",
                "dictionary_label": "Приповідки або українсько-народня філософія",
                "source_url": "https://slovnyk.me/dict/proverbs/свіжий",
                "word": "свіжий",
                "text": (
                    "свіжий На свіжий цвіт і бджола сідає, а зів’ялий обминає. "
                    "Молоде і гарне має більшу привабливість, ніж старе. "
                    "Свіжий, як сироїжка. Має свіжий вигляд."
                ),
                "paragraphs": [
                    {"text": "На свіжий цвіт і бджола сідає, а зів’ялий обминає.", "strong": True},
                    {"text": "Молоде і гарне має більшу привабливість, ніж старе.", "strong": False},
                    {"text": "Свіжий, як сироїжка.", "strong": True},
                    {"text": "Має свіжий вигляд.", "strong": False},
                ],
            }
        }
    }

    section = _proverbs_slovnyk("свіжий", cache)

    assert section is not None
    assert len(section["items"]) == 2
    assert section["source"] == PROVERBS_LABEL
    # No official electronic edition is known for this dictionary (unlike
    # newsum/vts → ULIF), so the mirror URL stays internal-only, never learner-facing
    # (#5163/#5234): no "source_url" on the block or its items, no "source_urls".
    assert "source_urls" not in section
    assert section["mirror_source_urls"] == ["https://slovnyk.me/dict/proverbs/свіжий"]
    assert all("source_url" not in item for item in section["items"])


def test_proverbs_slovnyk_returns_none_without_paragraph_structure() -> None:
    """A stale cache row fetched before #6462 (schema without ``paragraphs``)
    must not crash or fabricate proverb items from the flattened ``text``."""
    cache = {
        "lookups": {
            "proverbs": {
                "dictionary_slug": "proverbs",
                "word": "свіжий",
                "source_url": "https://slovnyk.me/dict/proverbs/свіжий",
                "text": "свіжий На свіжий цвіт і бджола сідає. Молоде і гарне.",
            }
        }
    }

    assert _proverbs_slovnyk("свіжий", cache) is None


def test_strip_leading_headword_once_does_not_eat_title_capital() -> None:
    """Proof lemma що: after stripping the lookup headword, the essay title still
    starts with capital «Що» (must not re-eat the capitalised form)."""
    raw = (
        "що Що, який, котрий, которий У багатьох людей, що вивчили українську "
        "мову не в колисці з уст матері, а з книжок, часом виникає питання."
    )
    body = _strip_leading_headword_once(raw, "що", "що")
    assert body.startswith("Що, який, котрий, которий")
    # A second naive casefold strip would leave "який, котрий…" — forbidden.
    assert not body.startswith("який")


def test_split_usage_note_title_for_sho_essay() -> None:
    body = (
        "Що, який, котрий, которий У багатьох людей, що вивчили українську "
        "мову не в колисці з уст матері, а з книжок, часом виникає питання."
    )
    title, essay = _split_usage_note_title(body)
    assert title == "Що, який, котрий, которий"
    assert essay.startswith("У багатьох людей")


def test_split_usage_note_title_for_hovoryty_essay() -> None:
    body = (
        "Говорити й казати Чи дієслова говорити й казати є абсолютні синоніми, "
        "як багато хто гадає, чи між ними є якась різниця?"
    )
    title, essay = _split_usage_note_title(body)
    assert title == "Говорити й казати"
    assert essay.startswith("Чи дієслова говорити")


def test_usage_notes_slovnyk_proof_lemma_sho_mirror_only_attribution() -> None:
    """#6463 proof lemma що — full essay section, book attribution, mirror URL only."""
    essay = (
        "що Що, який, котрий, которий У багатьох людей, що вивчили українську "
        "мову не в колисці з уст матері, а з книжок, часом виникає питання, "
        "коли саме слід ставити той чи той займенник із цих трьох — що, який, "
        "котрий. Дехто вважає, ніби відповідно до російського слова который "
        "треба скрізь на початку підрядного речення ставити тільки займенник "
        "що. Усі ці здогади не мають під собою реального ґрунту. "
        "Джерело: «Як ми говоримо» Антоненка-Давидовича на Slovnyk.me"
    )
    cache = {
        "lookups": {
            "davydov": {
                "dictionary_slug": "davydov",
                "dictionary_label": DAVYDOV_LABEL,
                "word": "що",
                "source_url": "https://slovnyk.me/dict/davydov/%D1%89%D0%BE",
                "text": essay,
            }
        }
    }

    section = _usage_notes_slovnyk("що", cache)

    assert section is not None
    assert section["source"] == DAVYDOV_LABEL
    assert len(section["items"]) == 1
    item = section["items"][0]
    assert item["title"] == "Що, який, котрий, которий"
    assert item["text"].startswith("У багатьох людей")
    assert "Джерело:" not in item["text"]
    assert "Slovnyk.me" not in item["text"]
    assert item["source"] == DAVYDOV_LABEL
    # No official electronic edition URL for davydov — mirror stays internal.
    assert "source_urls" not in section
    assert section["mirror_source_urls"] == ["https://slovnyk.me/dict/davydov/%D1%89%D0%BE"]
    assert "source_url" not in item
    assert item.get("mirror_source_url") == "https://slovnyk.me/dict/davydov/%D1%89%D0%BE"


def test_usage_notes_slovnyk_returns_none_without_davydov_row() -> None:
    cache = {"lookups": {"davydov": None, "vts": {"text": "irrelevant", "dictionary_slug": "vts"}}}
    assert _usage_notes_slovnyk("вода", cache) is None


def test_usage_notes_slovnyk_returns_none_without_any_family_row() -> None:
    cache = {
        "lookups": {
            "davydov": None,
            "linguistic_norm": None,
            "khreshchatyk": None,
            "vts": {"text": "irrelevant", "dictionary_slug": "vts"},
        }
    }
    assert _usage_notes_slovnyk("вода", cache) is None


def test_usage_notes_slovnyk_returns_none_for_too_short_stub() -> None:
    cache = {
        "lookups": {
            "davydov": {
                "dictionary_slug": "davydov",
                "word": "х",
                "source_url": "https://slovnyk.me/dict/davydov/х",
                "text": "х коротко",
            }
        }
    }
    assert _usage_notes_slovnyk("х", cache) is None


def test_usage_notes_slovnyk_linguistic_norm_cache_row() -> None:
    """#6460: linguistic_norm shares the usage_notes family. Fixture is a
    cache-shaped row (no live slovnyk.me fetch, no invented catalog entry)."""
    cache = {
        "lookups": {
            "linguistic_norm": {
                "dictionary_slug": "linguistic_norm",
                "dictionary_label": LINGUISTIC_NORM_LABEL,
                "word": "включати",
                "source_url": "https://slovnyk.me/dict/linguistic_norm/включати",
                "text": (
                    "включати Умикати, а не включати світло. У цьому кеш-рядку "
                    "перевіряється лише витяг секції usage_notes для "
                    "linguistic_norm, не словникова стаття каталогу."
                ),
            }
        }
    }

    section = _usage_notes_slovnyk("включати", cache)

    assert section is not None
    assert section["source"] == LINGUISTIC_NORM_LABEL
    assert len(section["items"]) == 1
    item = section["items"][0]
    assert item["source"] == LINGUISTIC_NORM_LABEL
    assert "умикати" in item["text"].casefold() or "Умикати" in (item.get("title") or "")
    assert "source_urls" not in section
    assert section["mirror_source_urls"] == ["https://slovnyk.me/dict/linguistic_norm/включати"]
    assert "source_url" not in item
    assert item.get("mirror_source_url") == "https://slovnyk.me/dict/linguistic_norm/включати"


def test_usage_notes_slovnyk_khreshchatyk_cache_row() -> None:
    """#6460: khreshchatyk shares the usage_notes family. Fixture is a
    cache-shaped row (no live slovnyk.me fetch, no invented catalog entry)."""
    cache = {
        "lookups": {
            "khreshchatyk": {
                "dictionary_slug": "khreshchatyk",
                "dictionary_label": KHRESHCHATYK_LABEL,
                "word": "казати",
                "source_url": "https://slovnyk.me/dict/khreshchatyk/казати",
                "text": (
                    "казати Говорити й казати не завжди взаємозамінні. У цьому "
                    "кеш-рядку перевіряється лише витяг секції usage_notes для "
                    "khreshchatyk, не словникова стаття каталогу."
                ),
            }
        }
    }

    section = _usage_notes_slovnyk("казати", cache)

    assert section is not None
    assert section["source"] == KHRESHCHATYK_LABEL
    assert len(section["items"]) == 1
    item = section["items"][0]
    assert item["source"] == KHRESHCHATYK_LABEL
    assert "взаємозамінні" in item["text"] or "Говорити й казати" in (item.get("title") or "")
    assert "source_urls" not in section
    assert section["mirror_source_urls"] == ["https://slovnyk.me/dict/khreshchatyk/казати"]
    assert "source_url" not in item
    assert item.get("mirror_source_url") == "https://slovnyk.me/dict/khreshchatyk/казати"


def test_usage_notes_slovnyk_merges_davydov_family_without_inventing_rows() -> None:
    """All three P0 usage-essay slugs become items; missing slugs stay absent."""
    davydov_essay = (
        "що Що, який, котрий, которий У багатьох людей, що вивчили українську "
        "мову не в колисці з уст матері, а з книжок, часом виникає питання, "
        "коли саме слід ставити той чи той займенник із цих трьох."
    )
    cache = {
        "lookups": {
            "davydov": {
                "dictionary_slug": "davydov",
                "dictionary_label": DAVYDOV_LABEL,
                "word": "що",
                "source_url": "https://slovnyk.me/dict/davydov/%D1%89%D0%BE",
                "text": davydov_essay,
            },
            "linguistic_norm": {
                "dictionary_slug": "linguistic_norm",
                "dictionary_label": LINGUISTIC_NORM_LABEL,
                "word": "що",
                "source_url": "https://slovnyk.me/dict/linguistic_norm/%D1%89%D0%BE",
                "text": (
                    "що Займенник що в підрядному реченні. У цьому кеш-рядку "
                    "перевіряється злиття кількох джерел usage_notes без "
                    "вигадування словникових статей."
                ),
            },
            "khreshchatyk": None,
        }
    }

    section = _usage_notes_slovnyk("що", cache)

    assert section is not None
    assert len(section["items"]) == 2
    sources = [item["source"] for item in section["items"]]
    assert sources == [DAVYDOV_LABEL, LINGUISTIC_NORM_LABEL]
    assert section["source"] == join_academic_source_labels([DAVYDOV_LABEL, LINGUISTIC_NORM_LABEL])
    assert "source_urls" not in section
    assert set(section["mirror_source_urls"]) == {
        "https://slovnyk.me/dict/davydov/%D1%89%D0%BE",
        "https://slovnyk.me/dict/linguistic_norm/%D1%89%D0%BE",
    }


def test_usage_notes_and_warning_chips_coexist_without_essay_duplication() -> None:
    """Corrective cues still yield warning alternatives; the full essay is only
    in usage_notes (no second full-text dump on the warning path)."""
    essay = (
        "включати Включати, умикати, виключати, вимикати, поставити, унести, "
        "пустити «Треба включити електрику»; «Виключи струм», — кажуть "
        "неправильно, забуваючи, що українською кажуть умикати / вимикати "
        "струм. Джерело: «Як ми говоримо» Антоненка-Давидовича на Slovnyk.me"
    )
    cache = {
        "lookups": {
            "davydov": {
                "dictionary_slug": "davydov",
                "dictionary_label": DAVYDOV_LABEL,
                "word": "включати",
                "source_url": "https://slovnyk.me/dict/davydov/включати",
                "text": essay,
            }
        }
    }

    section = _usage_notes_slovnyk("включати", cache)
    warning = _warning_slovnyk("включати", cache)

    assert section is not None
    assert len(section["items"]) == 1
    assert "умикати" in section["items"][0]["text"] or section["items"][0].get("title")
    # Warning path may or may not extract clean alternatives from long essays;
    # when it does, those are short chips — never the full essay body.
    if warning is not None:
        for alt in warning["alternatives"]:
            assert len(alt.split()) <= 3
            assert len(alt) < 80
        for row in warning.get("evidence", []):
            detail = str(row.get("detail") or "")
            # Evidence is truncated (#warning path) and is not the learner section.
            assert detail != section["items"][0]["text"]


def test_usage_notes_slovnyk_voloschak_corrective_full_note() -> None:
    """#6460: voloschak full note joins usage_notes when corrective (hub §6).
    Fixture mirrors the attested «Наслідуючи приклад → Беручи за приклад»
    entry shape; it is a cache-shaped row, not an invented catalog article."""
    cache = {
        "lookups": {
            "voloschak": {
                "dictionary_slug": "voloschak",
                "dictionary_label": VOLOSHCHAK_LABEL,
                "word": "Наслідуючи приклад",
                "source_url": "https://slovnyk.me/dict/voloschak/Наслідуючи_приклад",
                "text": "Наслідуючи приклад Беручи за приклад",
            }
        }
    }

    section = _usage_notes_slovnyk("Наслідуючи приклад", cache)
    warning = _warning_slovnyk("Наслідуючи приклад", cache)

    assert section is not None
    assert section["source"] == VOLOSHCHAK_LABEL
    assert len(section["items"]) == 1
    item = section["items"][0]
    assert item["source"] == VOLOSHCHAK_LABEL
    assert item["text"] == "Беручи за приклад"
    # Telegraphic correction notes carry no invented essay title.
    assert "title" not in item
    assert "source_urls" not in section
    assert section["mirror_source_urls"] == ["https://slovnyk.me/dict/voloschak/Наслідуючи_приклад"]
    assert item.get("mirror_source_url") == "https://slovnyk.me/dict/voloschak/Наслідуючи_приклад"
    # Chips keep flowing on the warning path for the same row.
    assert warning is not None
    assert "беручи за приклад" in warning["alternatives"]


def test_usage_notes_slovnyk_foreign_shtepa_corrective_full_note() -> None:
    """#6460: Штепа чужослів full note joins usage_notes when corrective.
    Fixture mirrors the attested «конекція → Лучба, сполука, зв'язок» entry."""
    cache = {
        "lookups": {
            "foreign_shtepa": {
                "dictionary_slug": "foreign_shtepa",
                "dictionary_label": SHTEPA_LABEL,
                "word": "конекція",
                "source_url": "https://slovnyk.me/dict/foreign_shtepa/конекція",
                "text": "конекція Лучба, сполука, зв'язок.",
            }
        }
    }

    section = _usage_notes_slovnyk("конекція", cache)

    assert section is not None
    assert section["source"] == SHTEPA_LABEL
    assert len(section["items"]) == 1
    item = section["items"][0]
    assert item["source"] == SHTEPA_LABEL
    assert item["text"] == "Лучба, сполука, зв'язок."
    assert "title" not in item
    assert "source_urls" not in section
    assert section["mirror_source_urls"] == ["https://slovnyk.me/dict/foreign_shtepa/конекція"]


def test_usage_notes_slovnyk_corrective_row_without_replacement_stays_out() -> None:
    """#6460: a cross-reference-only voloschak row is NOT a corrective note —
    nothing joins usage_notes, and no plain gloss dump inflates the section."""
    cache = {
        "lookups": {
            "voloschak": {
                "dictionary_slug": "voloschak",
                "dictionary_label": VOLOSHCHAK_LABEL,
                "word": "відщепенець",
                "source_url": "https://slovnyk.me/dict/voloschak/відщепенець",
                "text": "відщепенець див. відступник",
            }
        }
    }

    assert _usage_notes_slovnyk("відщепенець", cache) is None


def test_usage_notes_slovnyk_corrective_notes_merge_after_family_essays() -> None:
    """P0 essays come first, then corrective notes; missing slugs stay absent."""
    davydov_essay = (
        "що Що, який, котрий, которий У багатьох людей, що вивчили українську "
        "мову не в колисці з уст матері, а з книжок, часом виникає питання, "
        "коли саме слід ставити той чи той займенник із цих трьох."
    )
    cache = {
        "lookups": {
            "davydov": {
                "dictionary_slug": "davydov",
                "dictionary_label": DAVYDOV_LABEL,
                "word": "що",
                "source_url": "https://slovnyk.me/dict/davydov/%D1%89%D0%BE",
                "text": davydov_essay,
            },
            "linguistic_norm": None,
            "khreshchatyk": None,
            "voloschak": {
                "dictionary_slug": "voloschak",
                "dictionary_label": VOLOSHCHAK_LABEL,
                "word": "Наслідуючи приклад",
                "source_url": "https://slovnyk.me/dict/voloschak/Наслідуючи_приклад",
                "text": "Наслідуючи приклад Беручи за приклад",
            },
            "foreign_shtepa": {
                "dictionary_slug": "foreign_shtepa",
                "dictionary_label": SHTEPA_LABEL,
                "word": "конекція",
                "source_url": "https://slovnyk.me/dict/foreign_shtepa/конекція",
                "text": "конекція Лучба, сполука, зв'язок.",
            },
        }
    }

    section = _usage_notes_slovnyk("що", cache)

    assert section is not None
    assert len(section["items"]) == 3
    sources = [item["source"] for item in section["items"]]
    assert sources == [DAVYDOV_LABEL, VOLOSHCHAK_LABEL, SHTEPA_LABEL]
    assert section["source"] == join_academic_source_labels([DAVYDOV_LABEL, VOLOSHCHAK_LABEL, SHTEPA_LABEL])
    assert "source_urls" not in section
    assert set(section["mirror_source_urls"]) == {
        "https://slovnyk.me/dict/davydov/%D1%89%D0%BE",
        "https://slovnyk.me/dict/voloschak/Наслідуючи_приклад",
        "https://slovnyk.me/dict/foreign_shtepa/конекція",
    }


def test_parse_slovnyk_entry_reconstructs_inline_markup_word_through_form_notes() -> None:
    """Regression for PR #6524's P1: the flattened ``article_text`` path in
    ``_parse_slovnyk_entry`` must survive slovnyk.me's letter-level inline markup
    (orthoepy wraps individual sounds in ``<u>``/``<sup>``, splitting a word across
    several ``handle_data`` calls) without corrupting it, AND separate ``<p>`` prose
    blocks must keep the space between them. Exercised end to end through the real
    learner-facing consumer (``_form_notes_slovnyk``), not just the parser return
    value -- a regression to the old ``" ".join(...)`` would turn "книга" into
    "кн и га" here and would be invisible to a parser-only assertion if the consumer
    happened to re-glue tokens some other way."""
    html = (
        "<html><head><title>книга — Орфоепічний словник української мови</title>"
        '<link rel="canonical" href="https://slovnyk.me/dict/orthoepy/книга"></head>'
        '<body><section id="dictionary-acticle"><article><h1>книга</h1>'
        "<p><span>кн<u>и</u>га</span></p>"
        "<p><span>[кн<sup>и</sup>га] -гие, д. і м. -из'і</span></p>"
        "</article></section></body></html>"
    )

    row = enrich_manifest_module._parse_slovnyk_entry(
        html, lemma="книга", lookup_word="книга", slug="orthoepy", url="https://slovnyk.me/dict/orthoepy/книга"
    )

    assert row is not None
    # Inline <u>/<sup> tags split "книга" across three handle_data() calls each
    # time it appears; the empty-string join must reconstruct the whole word.
    assert "кн и га" not in row["text"]
    # h1 headword duplicate + first <p> line + bracketed second <p> line.
    assert row["text"].count("книга") == 3
    # The two separate <p> blocks keep the space between them (block boundary),
    # they must not glue into "книга[кни..." with zero separating whitespace.
    assert "книга [книга]" in row["text"]
    assert "книга[книга]" not in row["text"]

    section = _form_notes_slovnyk("книга", {"lookups": {"orthoepy": row}})

    assert section is not None
    item = section["items"][0]
    assert "кн и га" not in item["text"]
    assert item["text"].startswith("книга")
    assert "-гие, д. і м. -из'і" in item["text"]


def test_form_note_item_from_row_builds_item_with_dictionary_and_source() -> None:
    row = {
        "dictionary_slug": "orthography",
        "dictionary_label": ORTHOGRAPHY_LABEL,
        "word": "книга",
        "source_url": "https://slovnyk.me/dict/orthography/книга",
        "text": "кни́га іменник жіночого роду",
    }
    item = _form_note_item_from_row(row, "orthography")

    assert item is not None
    assert item["dictionary"] == "orthography"
    assert item["text"] == "кни́га іменник жіночого роду"
    assert item["source"] == ORTHOGRAPHY_LABEL
    assert "source_url" not in item
    assert item["mirror_source_url"] == "https://slovnyk.me/dict/orthography/книга"


def test_form_note_item_from_row_strips_source_tail_and_entities() -> None:
    row = {
        "dictionary_slug": "holoskevych",
        "word": "серце",
        "source_url": "https://slovnyk.me/dict/holoskevych/серце",
        "text": "Се́рце, се́рця &amp; се́рцю   Джерело: Голоскевич на Slovnyk.me",
    }
    item = _form_note_item_from_row(row, "holoskevych")

    assert item is not None
    assert item["text"] == "Се́рце, се́рця & се́рцю"
    assert "Джерело" not in item["text"]


def test_form_note_item_from_row_returns_none_for_empty_text() -> None:
    row = {"dictionary_slug": "orthoepy", "word": "х", "text": "   "}
    assert _form_note_item_from_row(row, "orthoepy") is None


def test_form_notes_slovnyk_proof_lemma_sho_all_three_dictionaries() -> None:
    """#6465 proof lemma що — all three form-strip dictionaries present, mirror-only
    attribution (no official electronic edition for these slugs)."""
    cache = {
        "lookups": {
            "holoskevych": {
                "dictionary_slug": "holoskevych",
                "dictionary_label": HOLOSKEVYCH_LABEL,
                "word": "що",
                "source_url": "https://slovnyk.me/dict/holoskevych/що",
                "text": "Що, чого́, чому́, чим, на чо́му́ і на чім; до чо́го; що б, що ж, що то, займ. що, сп., що ж",
            },
            "orthography": {
                "dictionary_slug": "orthography",
                "dictionary_label": ORTHOGRAPHY_LABEL,
                "word": "що",
                "source_url": "https://slovnyk.me/dict/orthography/що",
                "text": "що 1 займенник форма 'віщо' вживається з прийменниками за, через, про та ін.",
            },
            "orthoepy": {
                "dictionary_slug": "orthoepy",
                "dictionary_label": ORTHOEPY_LABEL,
                "word": "що",
                "source_url": "https://slovnyk.me/dict/orthoepy/що",
                "text": "[шчо] чого, чоуму, чим, м. (на) чому/ч'ім",
            },
        }
    }

    section = _form_notes_slovnyk("що", cache)

    assert section is not None
    assert len(section["items"]) == 3
    by_dict = {item["dictionary"]: item for item in section["items"]}
    # The leading bare "Що" headword duplicate is stripped, same as usage_notes.
    assert by_dict["holoskevych"]["text"].startswith("чого́, чому́")
    assert by_dict["orthography"]["source"] == ORTHOGRAPHY_LABEL
    assert by_dict["orthoepy"]["text"].startswith("[шчо]")
    assert section["source"] == join_academic_source_labels([ORTHOGRAPHY_LABEL, HOLOSKEVYCH_LABEL, ORTHOEPY_LABEL])
    # No known official electronic edition for these three slugs — mirror only.
    assert "source_urls" not in section
    assert set(section["mirror_source_urls"]) == {
        "https://slovnyk.me/dict/holoskevych/що",
        "https://slovnyk.me/dict/orthography/що",
        "https://slovnyk.me/dict/orthoepy/що",
    }


def test_form_notes_slovnyk_partial_coverage_when_one_dictionary_missing() -> None:
    cache = {
        "lookups": {
            "orthography": {
                "dictionary_slug": "orthography",
                "dictionary_label": ORTHOGRAPHY_LABEL,
                "word": "серце",
                "source_url": "https://slovnyk.me/dict/orthography/серце",
                "text": "се́рце іменник середнього роду",
            },
            "holoskevych": None,
        }
    }

    section = _form_notes_slovnyk("серце", cache)

    assert section is not None
    assert len(section["items"]) == 1
    assert section["items"][0]["dictionary"] == "orthography"


def test_form_notes_slovnyk_returns_none_without_any_rows() -> None:
    cache = {"lookups": {"vts": {"text": "irrelevant", "dictionary_slug": "vts"}}}
    assert _form_notes_slovnyk("вода", cache) is None


def test_wiktionary_antonyms_use_explicit_antonym_column(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE wiktionary (
            word TEXT NOT NULL,
            definitions TEXT DEFAULT '',
            synonyms TEXT DEFAULT '',
            antonyms TEXT DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        )
        """
    )
    conn.executemany(
        "INSERT INTO wiktionary (word, antonyms) VALUES (?, ?)",
        [
            ("ніч", json.dumps(["день", "night"], ensure_ascii=False)),
            ("день", json.dumps(["ніч"], ensure_ascii=False)),
        ],
    )
    _patch_vesum_analyses(monkeypatch, {"ніч": "noun", "день": "noun"})

    section = _antonyms_wiktionary(conn, "ніч", entry_pos="noun")

    assert section == {
        "items": ["день"],
        "source": "Вікісловник: explicit antonym list",
        "source_urls": ["https://uk.wiktionary.org/wiki/%D0%BD%D1%96%D1%87"],
    }


def test_wiktionary_antonyms_drop_noise_only_lemma_returns_none(monkeypatch) -> None:
    # #3197 — lemmas whose ENTIRE Вікісловник antonym set is noise yield no section:
    # а→зет (alphabet), брат→ворог (no lexical antonym), не→да (Russian).
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE wiktionary (
            word TEXT NOT NULL,
            antonyms TEXT DEFAULT ''
        )
        """
    )
    conn.executemany(
        "INSERT INTO wiktionary (word, antonyms) VALUES (?, ?)",
        [
            ("а", json.dumps(["зет"], ensure_ascii=False)),
            ("брат", json.dumps(["ворог"], ensure_ascii=False)),
            ("не", json.dumps(["да"], ensure_ascii=False)),
        ],
    )
    _patch_vesum_analyses(monkeypatch, {"зет": "noun", "ворог": "noun", "да": "noun"})

    assert _antonyms_wiktionary(conn, "а", entry_pos="noun") is None
    assert _antonyms_wiktionary(conn, "брат", entry_pos="noun") is None
    assert _antonyms_wiktionary(conn, "не", entry_pos="part") is None


def test_wiktionary_antonyms_filter_wrong_terms_keep_valid(monkeypatch) -> None:
    # #3197 — дочка keeps the real opposite (син) and drops the co-hyponym noise
    # (мати-variants + матка = uterus/queen bee, СУМ-11), not a global stoplist.
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE wiktionary (
            word TEXT NOT NULL,
            antonyms TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        "INSERT INTO wiktionary (word, antonyms) VALUES (?, ?)",
        ("дочка", json.dumps(["син", "мати", "матка", "матуся"], ensure_ascii=False)),
    )
    _patch_vesum_analyses(
        monkeypatch,
        {"дочка": "noun", "син": "noun", "мати": "noun", "матка": "noun", "матуся": "noun"},
    )

    section = _antonyms_wiktionary(conn, "дочка", entry_pos="noun")

    assert section is not None
    assert section["items"] == ["син"]


def test_antonym_filters_are_curated_per_lemma_and_disjoint() -> None:
    # #3197 — a lemma is either whole-dropped OR per-term-filtered, never both;
    # and every per-term filter retains at least one intended valid opposite.
    assert not (_DROP_ANTONYM_LEMMAS & set(_WRONG_ANTONYMS))
    assert all(terms for terms in _WRONG_ANTONYMS.values())


def test_frazeolohichnyi_idioms_keep_phrase_hits_and_drop_definition_noise(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE frazeolohichnyi (
            id INTEGER PRIMARY KEY,
            word TEXT NOT NULL,
            definition TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        )
        """
    )
    conn.executemany(
        "INSERT INTO frazeolohichnyi (word, definition, text, source) VALUES (?, ?, ?, ?)",
        [
            (
                "яблуко розбрату {{</fras>}}",
                "[']я[/']блуко р[']о[/']збрату (чвар), книжн. Причина ворожнечі, суперечок.",
                "яблуко розбрату: Причина ворожнечі.",
                "Фразеологічний словник",
            ),
            (
                "брати верх {{</fras>}}",
                "бр[']а[/']ти верх над ким--чим. Вода була така сильна, що брала верх.",
                "брати верх: Вода була така сильна.",
                "Фразеологічний словник",
            ),
            (
                "яблукові ніде впасти {{</fras>}}",
                "г[']о[/']лці ([']я[/']блуку, [']я[/']блукові) н[']і[/']де вп[']а[/']сти. Дуже людно.",
                "яблукові ніде впасти: Дуже людно.",
                "Фразеологічний словник",
            ),
        ],
    )
    monkeypatch.setattr(
        enrich_manifest_module,
        "_vesum_word_analyses",
        lambda word: (("яблуко", "noun"),) if word in {"яблуку", "яблукові"} else (),
    )

    apple = _idioms_frazeolohichnyi(conn, "яблуко")
    water = _idioms_frazeolohichnyi(conn, "вода")

    assert apple is not None
    assert [item["phrase"] for item in apple["items"]] == [
        "яблуко розбрату (чвар), книжн",
        "голці (яблуку, яблукові) ніде впасти",
    ]
    assert "Причина ворожнечі" in apple["items"][0]["definition"]
    assert water is None


def test_idioms_merge_slovnyk_cache_and_frazeolohichnyi_fallback(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE frazeolohichnyi (
            id INTEGER PRIMARY KEY,
            word TEXT NOT NULL,
            definition TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        "INSERT INTO frazeolohichnyi (word, definition, text, source) VALUES (?, ?, ?, ?)",
        (
            "яблукові ніде впасти {{</fras>}}",
            "г[']о[/']лці ([']я[/']блуку, [']я[/']блукові) н[']і[/']де вп[']а[/']сти. Дуже людно.",
            "яблукові ніде впасти: Дуже людно.",
            "Фразеологічний словник",
        ),
    )
    cache = {
        "lookups": {
            "phraseology": {
                "dictionary_slug": "phraseology",
                "dictionary_label": "Фразеологічний словник української мови",
                "source_url": "https://slovnyk.me/dict/phraseology/яблуко",
                "word": "яблуко",
                "text": "яблуко я́блуко ро́збрату (чвар), книжн. Причина ворожнечі. Джерело: тест",
            }
        }
    }
    monkeypatch.setattr(
        enrich_manifest_module,
        "_vesum_word_analyses",
        lambda word: (("яблуко", "noun"),) if word in {"яблуку", "яблукові"} else (),
    )

    section = _idioms(conn, "яблуко", cache)

    assert section is not None
    # #6459: the slovnyk.me phraseology head keeps its acute stress (see stress note
    # above); the frazeolohichnyi fallback item has no stress marks in its source row.
    assert [item["phrase"] for item in section["items"]] == [
        "я́блуко ро́збрату (чвар), книжн",
        "голці (яблуку, яблукові) ніде впасти",
    ]


def test_slovnyk_warning_merges_known_russianism_alternative() -> None:
    cache = {
        "lookups": {
            "davydov": {
                "dictionary_slug": "davydov",
                "dictionary_label": "«Як ми говоримо» Антоненка-Давидовича",
                "source_url": "https://slovnyk.me/dict/davydov/міроприємство",
                "word": "міроприємство",
                "text": (
                    "міроприємство Міроприємство — захід, заходи "
                    "Такого слова не було й нема в українській мові. Джерело: тест"
                ),
            }
        }
    }

    warning = _warning_slovnyk("міроприємство", cache)
    status = _merge_slovnyk_warning(
        {
            "classification": "unknown",
            "attestations": [],
            "is_russianism": False,
            "russian_shadow": False,
            "sovietization_risk": 0,
            "calque_warning": None,
        },
        warning,
    )

    assert warning is not None
    assert warning["alternatives"] == ["захід", "заходи"]
    assert status["classification"] == "russianism"
    assert status["is_russianism"] is True
    assert any(
        attestation["source"] == "standard_alternative" and attestation["ref"] == "захід"
        for attestation in status["attestations"]
    )


def test_curated_calque_matches_participle_entry() -> None:
    card = _curated_calque("діючий", "діючий")

    assert card is not None
    assert card["kind"] == "participle"
    # sense-split (#3098 review): діючий закон → чинний; діючий вулкан → активний (Avramenko Grade-7)
    assert card["corrections"] == ["чинний", "активний"]
    assert card["note"] == (
        "sense-split: діючий закон → чинний закон; діючий вулкан → активний вулкан (рос. действующий)"
    )
    assert "glazova-11" in card["source"]
    assert any("чинний" in item for item in card["evidence"])
    assert any("активний" in item for item in card["evidence"])
    assert "search_heritage" in card["heritage_guard"]


def test_curated_calque_matches_sense_restricted_entry_with_both_senses() -> None:
    card = _curated_calque("виглядати", "виглядати")

    assert card is not None
    assert card["kind"] == "sense_restricted"
    assert card["corrections"] == ["здаватися", "видаватися"]
    assert card["calque_sense"] == "to seem / appear that (рос. выглядит = 'it seems')"
    assert card["authentic_sense"] == "to look (well/ill); to peer out (гарно виглядати; виглядати у вікно)"
    assert "calque only when" in card["note"]
    assert card["source"] == ["grinchenko", "sum-20", "grok-3098"]


def test_curated_calque_matches_phrasal_entry() -> None:
    card = _curated_calque("точка зору", "точка")

    assert card is not None
    assert card["kind"] == "phrasal"
    assert card["corrections"] == ["погляд"]
    assert card["note"] == "рос. точка зрения; цієї точки зору → цього погляду"
    assert card["source"] == ["ua-gec", "grok-3098"]


def test_curated_calque_matches_collocation_slice2_phrasal_entries() -> None:
    expected = {
        "при допомозі": "за допомогою",
        "співпадати": "збігатися",
        "в кінці кінців": "врешті-решт",
    }
    for phrase, correction in expected.items():
        card = _curated_calque(phrase, phrase)
        assert card is not None
        assert card["kind"] == "phrasal"
        assert correction in card["corrections"]
        assert card["evidence"]
        assert "search_heritage" in card["heritage_guard"]


def test_curated_calque_matches_collocation_slice2_sense_restricted_entries() -> None:
    expected = {
        "на протязі": "протягом",
        "являтися": "бути",
        "дякуючи": "завдяки",
        "так як": "оскільки",
        "біля": "близько",
        "на рахунок": "щодо",
    }
    for phrase, correction in expected.items():
        card = _curated_calque(phrase, phrase)
        assert card is not None
        assert card["kind"] == "sense_restricted"
        assert correction in card["corrections"]
        assert card["calque_sense"] != card["authentic_sense"]
        assert card["evidence"]
        assert "search_heritage" in card["heritage_guard"]


def test_curated_calque_matches_single_word_lexical_slice3_entries() -> None:
    expected = {
        "слідуючий": ("lexical", "наступний"),
        "багаточисельний": ("lexical", "численний"),
        "міроприємство": ("lexical", "захід"),
        "учбовий": ("lexical", "навчальний"),
        "любий": ("sense_restricted", "будь-який"),
        "неділя": ("sense_restricted", "тиждень"),
    }
    for headword, (kind, correction) in expected.items():
        card = _curated_calque(headword, headword)
        assert card is not None
        assert card["kind"] == kind
        assert correction in card["corrections"]
        assert card["evidence"]
        assert "search_heritage" in card["heritage_guard"]


def test_collocation_slice2_authentic_phrases_are_not_exact_flagged() -> None:
    assert _curated_calque("біля школи", "біля школи") is None
    assert _curated_calque("на рахунок у банку", "на рахунок у банку") is None


def test_single_word_lexical_slice3_authentic_phrases_are_not_exact_flagged() -> None:
    assert _curated_calque("любий друже", "любий друже") is None
    assert _curated_calque("у неділю", "у неділю") is None
    assert _curated_calque("яблуко", "яблуко") is None


def test_curated_calque_unknown_lemma_returns_none() -> None:
    assert _curated_calque("яблуко", "яблуко") is None


def test_curated_calque_lexicalised_safe_lemma_returns_none() -> None:
    assert _curated_calque("блискучий", "блискучий") is None


@pytest.mark.parametrize("status_code", [200, 403])
def test_fetch_slovnyk_entry_sends_public_contact(monkeypatch, status_code) -> None:
    class FakeResponse:
        text = '<section id="dictionary-acticle"><article><h1>sample</h1><p>Dictionary fixture.</p></article></section>'

    response = FakeResponse()
    response.status_code = status_code
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return response

    monkeypatch.setenv("LEXICON_SLOVNYK_OFFLINE", "0")
    monkeypatch.setattr(enrich_manifest_module, "_polite_slovnyk_delay", lambda: None)
    monkeypatch.setattr(enrich_manifest_module.requests, "get", fake_get)

    if status_code == 403:
        with pytest.raises(_SlovnykTransientError):
            enrich_manifest_module._fetch_slovnyk_entry("sample", "sample", "vts")
    else:
        row = enrich_manifest_module._fetch_slovnyk_entry("sample", "sample", "vts")
        assert row["word"] == "sample"
        assert "Dictionary fixture." in row["text"]
        assert row["source_url"] == "https://slovnyk.me/dict/vts/sample"

    assert calls == [("https://slovnyk.me/dict/vts/sample", {
        "timeout": 20,
        "headers": {"User-Agent": "learn-ukrainian-word-atlas/1.0 (noncommercial educational per-lemma lookup; issue #2985; +https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)"},
        "allow_redirects": False,
    })]


@pytest.mark.parametrize("status_code", [200, 403])
def test_fetch_grac_frequency_batch_sends_public_contact(monkeypatch, status_code) -> None:
    class FakeResponse:
        def raise_for_status(self):
            if status_code == 403:
                raise enrich_manifest_module.requests.HTTPError("403 Forbidden")

        def json(self):
            return {"Items": [{"str": "sample", "frq": 12, "relfreq": 0.5}]}

    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse()

    monkeypatch.setenv("LEXICON_SLOVNYK_OFFLINE", "0")
    monkeypatch.setattr(enrich_manifest_module.requests, "get", fake_get)
    result = enrich_manifest_module._fetch_grac_frequency_batch(["sample"])
    assert result == {"sample": None if status_code == 403 else {"word": "sample", "freq": 12, "rel_freq": 0.5}}
    assert len(calls) == 1
    assert calls[0][0] == enrich_manifest_module._GRAC_WORDLIST_URL
    assert calls[0][1]["headers"] == {
        "User-Agent": "learn-ukrainian-word-atlas/1.0 (noncommercial educational per-lemma lookup; issue #2985; +https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)"
    }
    assert calls[0][1]["timeout"] == 30


def test_fetch_slovnyk_entry_raises_transient_for_5xx(monkeypatch) -> None:
    class FakeResponse:
        status_code = 503
        text = ""
        headers: typing.ClassVar[dict] = {}

        def raise_for_status(self) -> None:
            raise AssertionError("5xx should be classified before raise_for_status")

    monkeypatch.setattr(enrich_manifest_module, "_polite_slovnyk_delay", lambda: None)
    monkeypatch.setattr(enrich_manifest_module.time, "sleep", lambda *_: None)
    monkeypatch.setattr(enrich_manifest_module.requests, "get", lambda *args, **kwargs: FakeResponse())

    # 5xx now retries with backoff, then raises transient after exhausting retries (#3097).
    with pytest.raises(_SlovnykTransientError):
        enrich_manifest_module._fetch_slovnyk_entry("тест", "тест", "newsum")


def test_fetch_slovnyk_entry_raises_transient_for_connection_error(monkeypatch) -> None:
    def fake_get(*args, **kwargs):
        raise enrich_manifest_module.requests.ConnectionError("connection timed out")

    monkeypatch.setattr(enrich_manifest_module, "_polite_slovnyk_delay", lambda: None)
    monkeypatch.setattr(enrich_manifest_module.time, "sleep", lambda *_: None)
    monkeypatch.setattr(enrich_manifest_module.requests, "get", fake_get)

    with pytest.raises(_SlovnykTransientError):
        enrich_manifest_module._fetch_slovnyk_entry("тест", "тест", "newsum")


def test_slovnyk_cache_keeps_transient_slug_absent_and_refetches(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_SLOVNYK_LOOKUP_SLUGS", ("newsum", "synonyms"))

    calls: list[str] = []

    def fake_fetch(lemma: str, lookup_word: str, slug: str) -> dict[str, str]:
        calls.append(slug)
        if slug == "synonyms" and calls.count("synonyms") == 1:
            raise _SlovnykTransientError("timeout")
        return {"dictionary_slug": slug, "text": f"{lookup_word}:{slug}"}

    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", fake_fetch)

    first = _slovnyk_cache("тест")
    cache_path = enrich_manifest_module._slovnyk_cache_path("тест")
    persisted = json.loads(cache_path.read_text(encoding="utf-8"))

    assert first["lookups"]["newsum"]["text"] == "тест:newsum"
    assert "synonyms" not in first["lookups"]
    assert "synonyms" not in persisted["lookups"]

    second = _slovnyk_cache("тест")

    assert calls == ["newsum", "synonyms", "synonyms"]
    assert second["lookups"]["synonyms"]["text"] == "тест:synonyms"


def test_slovnyk_cache_persists_genuine_none_miss_without_refetch(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_SLOVNYK_LOOKUP_SLUGS", ("newsum",))

    calls: list[str] = []

    def fake_fetch(lemma: str, lookup_word: str, slug: str) -> None:
        calls.append(slug)
        return None

    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", fake_fetch)

    first = _slovnyk_cache("немає")
    persisted = json.loads(enrich_manifest_module._slovnyk_cache_path("немає").read_text(encoding="utf-8"))

    assert first["lookups"]["newsum"] is None
    assert persisted["lookups"]["newsum"] is None

    _slovnyk_cache("немає")

    assert calls == ["newsum"]


def test_slovnyk_cache_migrates_v1_none_misses_to_retryable_absences(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_SLOVNYK_LOOKUP_SLUGS", ("newsum", "synonyms", "phraseology"))

    cache_path = enrich_manifest_module._slovnyk_cache_path("слово")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "lemma": "слово",
                "lookup_word": "слово",
                "fetched_at": "2026-01-01T00:00:00+00:00",
                "lookups": {
                    "newsum": {"dictionary_slug": "newsum", "text": "kept hit"},
                    "synonyms": None,
                    "phraseology": None,
                },
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    calls: list[str] = []

    def fake_fetch(lemma: str, lookup_word: str, slug: str) -> dict[str, str]:
        calls.append(slug)
        return {"dictionary_slug": slug, "text": f"refetched {slug}"}

    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", fake_fetch)

    cache = _slovnyk_cache("слово")
    persisted = json.loads(cache_path.read_text(encoding="utf-8"))

    assert calls == ["synonyms", "phraseology"]
    assert cache["schema_version"] == enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION
    assert cache["lookups"]["newsum"]["text"] == "kept hit"
    assert cache["lookups"]["synonyms"]["text"] == "refetched synonyms"
    assert persisted["schema_version"] == enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION
    assert persisted["lookups"]["phraseology"]["text"] == "refetched phraseology"


def test_slovnyk_cache_discards_v2_rows_built_with_the_corrupted_join(monkeypatch, tmp_path) -> None:
    """#6524 P1: schema_version==2 predates the article_text join fix (#6465), so a
    v2 row can carry the "кн и га"-style corruption from the old ``" ".join(...)``.
    Bumping ``_SLOVNYK_CACHE_SCHEMA_VERSION`` must discard every v2 row wholesale
    (not selectively -- the corrupted rows carry no marker distinguishing them from
    clean ones) and force a refetch, same as the existing v1 migration."""
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_SLOVNYK_LOOKUP_SLUGS", ("orthoepy",))

    cache_path = enrich_manifest_module._slovnyk_cache_path("книга")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "lemma": "книга",
                "lookup_word": "книга",
                "fetched_at": "2026-01-01T00:00:00+00:00",
                "lookups": {
                    "orthoepy": {"dictionary_slug": "orthoepy", "text": "кн и га [кн и га] -гие"},
                },
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    def fake_fetch(lemma: str, lookup_word: str, slug: str) -> dict[str, str]:
        return {"dictionary_slug": slug, "text": "книга [книга] -гие"}

    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", fake_fetch)

    cache = _slovnyk_cache("книга")
    persisted = json.loads(cache_path.read_text(encoding="utf-8"))

    assert cache["schema_version"] == enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION
    assert "кн и га" not in cache["lookups"]["orthoepy"]["text"]
    assert persisted["schema_version"] == enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION
    assert "кн и га" not in persisted["lookups"]["orthoepy"]["text"]


def test_slovnyk_cache_discards_v3_ukreng_null_known_misses(monkeypatch, tmp_path) -> None:
    """#6809: the v3->v4 bump exists because Aug 14-15 cached ``ukreng: null`` rows
    are contradicted by a live slovnyk.me lookup for ~57% of a 40-slug sample --
    there is no TTL/re-attest path for a cached miss, so a v3 row must be treated
    as stale (same as the v1/v2 precedents) and refetched, not read as a confirmed
    absence."""
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_SLOVNYK_LOOKUP_SLUGS", ("ukreng",))

    cache_path = enrich_manifest_module._slovnyk_cache_path("аршин")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {
                "schema_version": 3,
                "lemma": "аршин",
                "lookup_word": "аршин",
                "fetched_at": "2026-08-15T00:00:00+00:00",
                "lookups": {"ukreng": None},
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    def fake_fetch(lemma: str, lookup_word: str, slug: str) -> dict[str, str]:
        return {"dictionary_slug": slug, "text": "arshine (= 71,1 cm or 28 inches)"}

    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", fake_fetch)

    cache = _slovnyk_cache("аршин")
    persisted = json.loads(cache_path.read_text(encoding="utf-8"))

    assert cache["schema_version"] == enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION
    assert cache["lookups"]["ukreng"]["text"] == "arshine (= 71,1 cm or 28 inches)"
    assert persisted["schema_version"] == enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION
    assert persisted["lookups"]["ukreng"]["text"] == "arshine (= 71,1 cm or 28 inches)"


def test_read_cached_slovnyk_rows_rejects_stale_schema(monkeypatch, tmp_path) -> None:
    """#6524 P2 (codex re-verdict): ``_read_cached_slovnyk_rows`` feeds definition and
    homonym generation directly and read the cache file unconditionally, so a v2 row
    (carrying the #6465 corrupted-join text) still reached output even after the v3
    schema bump. It must now go through the same version gate as ``_slovnyk_cache()``
    -- a stale row reads as a cache miss, not as data."""
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)

    cache_path = enrich_manifest_module._slovnyk_cache_path("книга")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "lemma": "книга",
                "lookup_word": "книга",
                "lookups": {"orthoepy": {"dictionary_slug": "orthoepy", "text": "кн и га [кн и га] -гие"}},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    assert enrich_manifest_module._read_cached_slovnyk_rows("книга") == {}


def test_load_current_slovnyk_cache_file_gate(monkeypatch, tmp_path) -> None:
    """The single version-gated accessor every read-only cache consumer must use
    (#6524 P2): returns ``None`` for a missing file or a stale ``schema_version``,
    and the parsed dict only when the row is current."""
    path = tmp_path / "cache.json"
    assert enrich_manifest_module._load_current_slovnyk_cache_file(path) is None

    path.write_text(json.dumps({"schema_version": 2, "lookups": {}}), encoding="utf-8")
    assert enrich_manifest_module._load_current_slovnyk_cache_file(path) is None

    path.write_text(
        json.dumps({"schema_version": enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION, "lookups": {}}),
        encoding="utf-8",
    )
    assert enrich_manifest_module._load_current_slovnyk_cache_file(path) == {
        "schema_version": enrich_manifest_module._SLOVNYK_CACHE_SCHEMA_VERSION,
        "lookups": {},
    }


def test_sum11_is_never_used_as_meaning_source() -> None:
    """СУМ-11 (Soviet-era dictionary) must NEVER surface as a meaning, even when it
    is the only source for a word (decolonization decision 2026-06-26)."""
    conn = _conn()
    conn.execute(
        """
        INSERT INTO sum11
            (word, definition, text, sovietization_risk, sovietization_keywords)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            "ленінізм",
            "Учення В. І. Леніна, що являє собою розвиток марксизму.",
            "",
            2,
            "ленін,маркс",
        ),
    )

    meaning = _meaning(conn, "ленінізм")

    # No Вікісловник/kaikki entry exists, so СУМ-11 used to fill this. It must not now.
    assert meaning is None


def test_definition_cards_exclude_sum11(monkeypatch) -> None:
    """Only modern Ukrainian-grounded sources (СУМ-20) emit definition cards;
    СУМ-11 (Soviet-era dictionary) is never emitted, regardless of risk
    (decolonization decision 2026-06-26)."""
    conn = _conn()
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        ("прапор", "Прапоръ, -ра, м. Знамя.", "Грінченко"),
    )
    conn.execute(
        """
        INSERT INTO sum11
            (word, definition, text, sovietization_risk, sovietization_keywords)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            "прапор",
            "ПРАПОР, а, ч. Символ держави. Прапор Леніна.",
            "",
            2,
            "ленін,партійн",
        ),
    )
    monkeypatch.setattr(
        enrich_manifest_module,
        "_sum20_definition_card",
        lambda lemma, cache=None: {
            "id": "sum20",
            "source": "СУМ-20",
            "source_pill": "СУМ-20",
            "note": "сучасний тлумачний словник",
            "definitions": ["ПРАПОР, а, ч. Офіційний символ."],
        },
    )
    # Isolate from the live VTS lookup — this test asserts СУМ-11 exclusion, not coverage.
    monkeypatch.setattr(enrich_manifest_module, "_vts_definition_card", lambda lemma, cache=None: None)
    _patch_grinchenko_vesum(monkeypatch, "прапор")

    cards = _definition_cards(conn, "прапор")

    # СУМ-11 card (even a flagged one) must be absent — only СУМ-20 and the
    # Грінченко heritage attestation (#6464) survive, in that order.
    assert [card["id"] for card in cards] == ["sum20", "grinchenko"]
    assert all("СУМ-11" not in (card.get("source") or "") for card in cards)
    assert all(card["id"] not in ("sum11", "sum11-flagged") for card in cards)
    # Грінченко glosses Ukrainian headwords in Russian (pre-Soviet Ukrainian-Russian
    # dictionary) — the card must never leak that raw Russian text to learners.
    grinchenko_card = cards[-1]
    assert "Знамя" not in grinchenko_card["definitions"][0]


def test_grinchenko_definition_card_is_attestation_only_never_the_raw_gloss(monkeypatch) -> None:
    """#6464: the Грінченко (1907) heritage card proves pre-Soviet attestation but
    never reproduces the raw ``definition`` column — that column glosses Ukrainian
    headwords in Russian (a Ukrainian-Russian dictionary compiled under the Ems-era
    restrictions), which would put Russian text in front of learners."""
    conn = _conn()
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        ("хата", "Хата, -ти, ж. Дом, изба, хижина. Моя хата з краю.", "Грінченко"),
    )
    _patch_grinchenko_vesum(monkeypatch, "хата")

    card = _grinchenko_definition_card(conn, "хата")

    assert card is not None
    assert card["id"] == "grinchenko"
    assert card["source"] == "Словарь української мови Б. Грінченка (1907–1909)"
    assert card["source_pill"] == "Грінченко (1907)"
    assert "«хата»" in card["definitions"][0]
    for russian_only in ("Дом", "изба", "хижина"):
        assert russian_only not in card["definitions"][0]


def test_grinchenko_definition_card_absent_when_not_attested() -> None:
    conn = _conn()

    assert _grinchenko_definition_card(conn, "гаджет") is None


def test_grinchenko_definition_card_drops_when_headword_not_vesum_verified(monkeypatch) -> None:
    """#6510 P1 fix: fail-closed VESUM gate. codex flagged that the interpolated
    headword was never morphologically verified. A headword attested in
    Грінченко (1907) but absent from VESUM must drop the card — never emit
    unverified Ukrainian to a learner — even though it is genuinely in the
    (fixture) 1907 registry."""
    conn = _conn()
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        ("хата", "Хата, -ти, ж. Дом, изба, хижина.", "Грінченко"),
    )
    # Template prose verifies; the headword itself deliberately does not.
    _patch_grinchenko_vesum(monkeypatch)

    assert _grinchenko_definition_card(conn, "хата") is None


def test_grinchenko_definition_card_drops_when_template_not_vesum_verified(monkeypatch) -> None:
    """The gate also protects the hand-authored template prose: if VESUM has no
    record of it (e.g. a future edit introduces a typo or an unattested word),
    the card must fail closed rather than ship regardless of the headword."""
    conn = _conn()
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        ("хата", "Хата, -ти, ж. Дом, изба, хижина.", "Грінченко"),
    )
    monkeypatch.setattr(enrich_manifest_module, "_vesum_word_analyses", lambda word: ())

    assert _grinchenko_definition_card(conn, "хата") is None


def test_grinchenko_definition_card_present_when_headword_and_template_verified(monkeypatch) -> None:
    """The positive path of the #6510 gate: a headword AND the fixed template
    prose both verifying against VESUM is what actually lets the card through."""
    conn = _conn()
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        ("хата", "Хата, -ти, ж. Дом, изба, хижина.", "Грінченко"),
    )
    _patch_grinchenko_vesum(monkeypatch, "хата")

    card = _grinchenko_definition_card(conn, "хата")

    assert card is not None
    assert card["id"] == "grinchenko"


def test_grinchenko_definition_card_resolves_inflected_form_to_base_lemma(monkeypatch) -> None:
    """Грінченко only carries dictionary (base) headwords, so an inflected form
    (e.g. водою) must resolve through VESUM's base lemma, same as VTS/СУМ-20."""
    conn = _conn()
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        ("вода", "ВодА, -дИ, ж. Вода.", "Грінченко"),
    )
    monkeypatch.setattr(
        enrich_manifest_module,
        "_vesum_base_lemma",
        lambda word: "вода" if word == "водою" else None,
    )
    _patch_grinchenko_vesum(monkeypatch, "вода")

    card = _grinchenko_definition_card(conn, "водою")

    assert card is not None
    assert "«вода»" in card["definitions"][0]


def test_definition_cards_grinchenko_always_last_and_optional(monkeypatch) -> None:
    """Грінченко is additive/optional and always sorts after VTS + СУМ-20 (design doc:
    'VTS primary; optional SUM-20 examples; optional Грінченко heritage card')."""
    conn = _conn()
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        ("вода", "ВодА, -дИ, ж. Вода.", "Грінченко"),
    )
    monkeypatch.setattr(enrich_manifest_module, "_vts_definition_card", lambda lemma, cache=None: None)
    monkeypatch.setattr(enrich_manifest_module, "_sum20_definition_card", lambda lemma, cache=None: None)
    _patch_grinchenko_vesum(monkeypatch, "вода")

    cards = _definition_cards(conn, "вода")

    assert [card["id"] for card in cards] == ["grinchenko"]


def test_vts_fills_definition_when_sum20_missing(monkeypatch) -> None:
    """When СУМ-20 has no entry, VTS (Великий тлумачний словник — modern, non-Soviet)
    fills the definition card. This is the clean replacement for the removed СУМ-11
    fallback (decolonization decision 2026-06-26)."""
    conn = _conn()
    # No СУМ-20 coverage for this word.
    monkeypatch.setattr(enrich_manifest_module, "_sum20_definition_card", lambda lemma, cache=None: None)
    monkeypatch.setattr(
        enrich_manifest_module,
        "_fetch_slovnyk_entry",
        lambda lemma, lookup_word, slug: (
            {"word": "вишиванка", "text": "вишива́нка -и, ж. розм. Вишита сорочка.", "source_url": ""}
            if slug == "vts"
            else None
        ),
    )

    cards = _definition_cards(conn, "вишиванка")

    assert [card["id"] for card in cards] == ["vts"]
    assert cards[0]["source"] == "Великий тлумачний словник сучасної української мови"
    assert "Вишита сорочка" in cards[0]["definitions"][0]
    # СУМ-20 also present → BOTH cards show, VTS on top and СУМ-20 below.
    monkeypatch.setattr(
        enrich_manifest_module,
        "_sum20_definition_card",
        lambda lemma, cache=None: {"id": "sum20", "source": "СУМ-20", "definitions": ["x"]},
    )
    assert [c["id"] for c in _definition_cards(conn, "вишиванка")] == ["vts", "sum20"]


def test_definition_card_resolves_inflected_form_to_base_lemma(monkeypatch) -> None:
    """An inflected-form entry (моєму) resolves to its base lemma (мій) so a clean
    dictionary still covers it — closing the apparent coverage gap from removing
    СУМ-11 without ever touching the Soviet source (2026-06-26)."""
    conn = _conn()
    monkeypatch.setattr(enrich_manifest_module, "_sum20_definition_card", lambda lemma, cache=None: None)
    monkeypatch.setattr(
        enrich_manifest_module,
        "_vesum_base_lemma",
        lambda word: "мій" if word == "моєму" else None,
    )
    enrich_manifest_module._slovnyk_base_row.cache_clear()
    monkeypatch.setattr(
        enrich_manifest_module,
        "_fetch_slovnyk_entry",
        lambda lemma, lookup_word, slug: (
            {"word": "мій", "text": "МІЙ, моя́, моє́. Займ. присв. до я.", "source_url": ""}
            if (slug == "vts" and lemma == "мій")
            else None
        ),
    )

    cards = _definition_cards(conn, "моєму")

    # Card built from the base lemma's VTS entry (leading headword "МІЙ" is stripped
    # by _definition_body, so assert on the surviving definition text).
    assert [c["id"] for c in cards] == ["vts"]
    assert "присв" in cards[0]["definitions"][0]
    enrich_manifest_module._slovnyk_base_row.cache_clear()


def test_pos_matched_base_lookup_rejects_wrong_pos_homograph(monkeypatch) -> None:
    def fake_analyses(word: str) -> tuple[tuple[str, str], ...]:
        if word == "бачу":
            return (("бачити", "verb"),)
        if word == "добре":
            return (("добрий", "adj"),)
        return ()

    monkeypatch.setattr(enrich_manifest_module, "_vesum_word_analyses", fake_analyses)

    assert enrich_manifest_module._base_lookup_for_entry("бачу", "verb") == "бачити"
    assert enrich_manifest_module._base_lookup_for_entry("добре", "adverb") is None


def test_enrich_entry_uses_pos_matched_base_translation_fallback(monkeypatch) -> None:
    def none(*args, **kwargs):
        return None

    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: {})
    monkeypatch.setattr(enrich_manifest_module, "_definition_cards", lambda *args, **kwargs: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "classify_lemma",
        lambda lemma: {
            "classification": "standard",
            "is_russianism": False,
            "russian_shadow": False,
            "calque_warning": None,
            "attestations": [],
        },
    )
    monkeypatch.setattr(enrich_manifest_module, "_warning_slovnyk", none)
    monkeypatch.setattr(enrich_manifest_module, "_curated_calque", none)
    monkeypatch.setattr(enrich_manifest_module, "_reverse_calques", none)
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_pronunciation", none)
    monkeypatch.setattr(enrich_manifest_module, "_synonyms_mphdict", none)
    monkeypatch.setattr(enrich_manifest_module, "_antonyms_wiktionary", none)
    monkeypatch.setattr(enrich_manifest_module, "_idioms", none)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda *args, **kwargs: "")
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_stress", none)
    monkeypatch.setattr(enrich_manifest_module, "_cefr", none)
    monkeypatch.setattr(enrich_manifest_module, "_morphology", none)
    monkeypatch.setattr(enrich_manifest_module, "_meaning", none)
    monkeypatch.setattr(enrich_manifest_module, "_etymology", none)
    monkeypatch.setattr(enrich_manifest_module, "_literary_attestation", none)
    monkeypatch.setattr(enrich_manifest_module, "_wiki_reference", none)
    monkeypatch.setattr(enrich_manifest_module, "_base_lookup_for_entry", lambda lemma, pos: "бачити")

    def fake_translation(conn, lemma: str, kaikki_lookup, **kwargs):
        if lemma == "бачити":
            return {"en": ["to see"], "source": "fixture"}
        return None

    monkeypatch.setattr(enrich_manifest_module, "_translation", fake_translation)

    entry = {"lemma": "бачу", "pos": "verb"}
    attached = enrich_manifest_module.enrich_entry(
        entry,
        sqlite3.connect(":memory:"),
        {},
    )

    assert attached is True
    assert entry["enrichment"]["translation"] == {
        "en": ["to see"],
        "source": "fixture (base form бачити)",
    }


def test_cefr_lookup_uses_exact_puls_row() -> None:
    conn = _conn()
    conn.execute(
        "INSERT INTO puls_cefr (word, level, pos, text) VALUES (?, ?, ?, ?)",
        ("вікно", "A1", "іменник", "вікно (A1, іменник)"),
    )

    cefr = _cefr(conn, "вікно")

    assert cefr == {
        "level": "A1",
        "source": "PULS CEFR",
        "pos": "іменник",
        "text": "вікно (A1, іменник)",
    }


def test_cefr_estimate_is_labelled_from_grac_cache(monkeypatch, tmp_path) -> None:
    conn = _conn()
    cache_path = tmp_path / "grac_frequency.json"
    cache_path.write_text(
        json.dumps(
            {
                "абетка": {"word": "абетка", "freq": 200, "rel_freq": 4.0},
                "бариста": {"word": "бариста", "freq": 20, "rel_freq": 0.4},
                "вдома": {"word": "вдома", "freq": 9000, "rel_freq": 45.0},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(enrich_manifest_module, "GRAC_FREQUENCY_CACHE", cache_path)
    monkeypatch.setattr(enrich_manifest_module, "_GRAC_FREQUENCY_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_GRAC_FREQUENCY_CACHE_DIRTY", False)

    _prepare_cefr_estimates(
        conn,
        {"entries": [{"lemma": "вдома"}, {"lemma": "абетка"}, {"lemma": "бариста"}]},
    )

    assert _cefr(conn, "вдома") == {
        "level": "A1",
        "source": "estimated (GRAC frequency)",
        "text": "A1 (орієнтовно / estimated; GRAC 45.00/million, rank 1/3)",
    }


def test_cefr_puls_row_wins_over_grac_estimate(monkeypatch, tmp_path) -> None:
    conn = _conn()
    conn.execute(
        "INSERT INTO puls_cefr (word, level, pos, text) VALUES (?, ?, ?, ?)",
        ("вдома", "A2", "прислівник", "вдома (A2, прислівник)"),
    )
    cache_path = tmp_path / "grac_frequency.json"
    cache_path.write_text(
        json.dumps({"вдома": {"word": "вдома", "freq": 9000, "rel_freq": 45.0}}, ensure_ascii=False),
        encoding="utf-8",
    )
    monkeypatch.setattr(enrich_manifest_module, "GRAC_FREQUENCY_CACHE", cache_path)
    monkeypatch.setattr(enrich_manifest_module, "_GRAC_FREQUENCY_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_GRAC_FREQUENCY_CACHE_DIRTY", False)

    _prepare_cefr_estimates(conn, {"entries": [{"lemma": "вдома"}]})

    assert _cefr(conn, "вдома") == {
        "level": "A2",
        "source": "PULS CEFR",
        "pos": "прислівник",
        "text": "вдома (A2, прислівник)",
    }


def test_literary_attestation_requires_exact_form_hit() -> None:
    conn = _conn()
    conn.execute(
        """
        INSERT INTO literary_texts
            (id, chunk_id, title, text, source_file, author, work, year)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            1,
            "chunk-1",
            "",
            "Крізь вікно видно сад і ранкове світло.",
            "fixture.jsonl",
            "Автор",
            "Твір",
            1900,
        ),
    )
    conn.execute("INSERT INTO literary_fts(literary_fts) VALUES('rebuild')")

    attestation = _literary_attestation(conn, "вікно")

    assert attestation is not None
    assert attestation["source"] == "literary_fts"
    assert attestation["source_label"] == "Автор · Твір · 1900"
    assert "вікно" in attestation["text"]


def test_literary_excerpt_indexes_stripped_text_with_source_stress_marks() -> None:
    excerpt = _literary_excerpt("Далека доро́га вела до вікно і саду.", "вікно", radius=8)

    # Short chunks return the full stress-stripped passage (#6437).
    assert excerpt == "Далека дорога вела до вікно і саду."
    assert "вікно" in excerpt


def test_kaikki_pronunciation_uses_stress_stripped_lookup() -> None:
    lookup = {"автобус": {"ipa": ["[ɐu̯ˈtɔbʊs]"], "etymology_text": "", "pos": ["noun"]}}

    pronunciation = _kaikki_pronunciation(lookup, "авто́бус")

    assert pronunciation == {"ipa": "[ɐu̯ˈtɔbʊs]", "source": KAIKKI_SOURCE}


def test_kaikki_stress_maps_ipa_primary_stress_to_lemma_vowel() -> None:
    lookup = {
        "україна": {
            "ipa": ["[ʊkrɐˈjinɐ]"],
            "etymology_text": "",
            "pos": ["name"],
            "glosses": [],
        }
    }

    stress = _kaikki_stress(lookup, "Україна")

    assert stress == {"form": "Украї́на", "source": KAIKKI_SOURCE, "ipa": "[ʊkrɐˈjinɐ]"}


def test_kaikki_stress_rejects_syllable_count_mismatch() -> None:
    lookup = {"тестовий": {"ipa": ["[ˈtɛst]"], "etymology_text": "", "pos": ["adj"], "glosses": []}}

    assert _kaikki_stress(lookup, "тестовий") is None


def test_kaikki_stress_marks_unambiguous_one_vowel_lemma() -> None:
    lookup = {
        "львів": {
            "ipa": ["[lʲʋʲiu̯]"],
            "etymology_text": "",
            "pos": ["name"],
            "glosses": [],
        }
    }

    assert _kaikki_stress(lookup, "Львів") == {"form": "Льві́в", "source": KAIKKI_SOURCE, "ipa": "[lʲʋʲiu̯]"}


def test_kaikki_meaning_uses_direct_glosses() -> None:
    lookup = {
        "абетка": {
            "ipa": [],
            "etymology_text": "",
            "pos": ["noun"],
            "glosses": ["alphabet", "alphabet"],
        }
    }

    assert _kaikki_meaning(lookup, "абетка") == {
        "definitions": ["alphabet"],
        "source": KAIKKI_SOURCE,
        "note": "English Wiktionary gloss fallback; direct per-lemma row.",
    }


def test_etymology_falls_back_to_marked_kaikki_when_mphdict_has_no_root(monkeypatch) -> None:
    # Option C (#5263): on an mphdict miss, a clean/decolonized Kaikki etymology is surfaced,
    # source-marked non-authoritative (upgradeable) — no longer suppressed.
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()
    lookup = {
        "місто": {
            "ipa": [],
            "etymology_text": "From Old East Slavic мѣсто.",
            "pos": ["noun"],
        }
    }

    result = _etymology(conn, "місто", lookup)
    assert result is not None
    assert result["source"] == KAIKKI_SOURCE
    assert "Old East Slavic" in result["text"]
    assert "Russian" not in result["text"]


def test_etymology_does_not_fall_back_to_derived_base_forms(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()
    conn.execute(
        """
        CREATE TABLE goroh_etymology (
            requested_lemma TEXT NOT NULL,
            headword TEXT NOT NULL,
            etymology_text TEXT NOT NULL,
            source_url TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO goroh_etymology VALUES (?, ?, ?, ?)",
        ("добрий", "добрий", "Fixture etymology for добрий.", "https://goroh.example/добрий"),
    )

    assert _etymology(conn, "добре", {}) is None


def test_etymology_lookup_variants_include_normalised_apostrophe_and_v_u_alternates() -> None:
    variants = _etymology_lookup_variants("Ув’язнення")

    assert "ув'язнення" in variants
    assert "вв'язнення" in variants


def test_etymology_does_not_read_the_legacy_esum_table(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()
    conn.execute(
        """
        CREATE TABLE esum_etymology (
            lemma TEXT NOT NULL,
            etymology_text TEXT NOT NULL,
            cognates TEXT DEFAULT '',
            vol TEXT DEFAULT '',
            page TEXT DEFAULT ''
        )
        """
    )
    conn.execute(
        "INSERT INTO esum_etymology VALUES (?, ?, ?, ?, ?)",
        ("ув'язнення", "Fixture ЕСУМ etymology for ув'язнення.", "[]", "1", "42"),
    )

    assert _etymology(conn, "Ув’язнення", {}) is None


def test_compositional_greeting_phrases_have_no_etymology_fallback() -> None:
    conn = _conn()
    conn.execute(
        """
        CREATE TABLE goroh_etymology (
            requested_lemma TEXT NOT NULL,
            headword TEXT NOT NULL,
            etymology_text TEXT NOT NULL,
            source_url TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO goroh_etymology VALUES (?, ?, ?, ?)",
        ("До побачення!", "до побачення", "Fixture phrase etymology.", "https://goroh.example/phrase"),
    )

    assert _etymology(conn, "До побачення!", {}) is None


def test_etymology_has_no_kaikki_cognate_fallback(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()
    lookup = {
        "базовий": {
            "ipa": [],
            "etymology_text": "From ба́за. Compare Russian ба́зовый (bázovyj), Belarusian ба́завы.",
            "pos": ["adjective"],
        }
    }

    # Option C (#5263): rejected now by the DECOLONIZATION guard (Russian/Belarusian comparison),
    # not by "no fallback". A cognate-comparison etymology must never be surfaced (#M-13).
    assert _etymology(conn, "базовий", lookup) is None


def test_kaikki_etymology_decolonization_guard(monkeypatch) -> None:
    # The Kaikki fallback surfaces clean/decolonized etymologies but rejects Russian/Belarusian
    # framing — English adjective/noun/plural AND embedded Cyrillic (#M-13 / ukrainian-linguistics.md
    # §1,§6). Regression cases from the #5264 cross-family review (agy: base names/plurals leaked;
    # codex: Cyrillic leaked) plus the false-positives that a naive broadening would introduce.
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()

    def ety(text: str):
        return _etymology(conn, "проба", {"проба": {"ipa": [], "etymology_text": text, "pos": ["noun"]}})

    # REJECTED — imperial framing (English adjective/noun/plural + embedded Cyrillic) → uncovered:
    for imperial in [
        "Compare Russian дом (dom).",
        "cf. Belarusian ба́завы.",
        "Named after the emperor Paul I of Russia.",  # base country name (was leaking)
        "See орк for the usage referring to Russians.",  # plural (was leaking)
        "Initialism of Російська Федерація.",  # Cyrillic (was leaking)
        "Coined during the war with Росією.",  # Cyrillic instrumental case (paradigm gap)
        "From Росі́я (Rosíja) + -ський.",  # stress-marked Cyrillic (combining acute)
        "Back-formation from Малоро́сія (little Russia).",
    ]:
        assert ety(imperial) is None, imperial

    # PASSED — clean/decolonized etymologies surface, source-marked non-authoritative:
    for clean in [
        "From Proto-Slavic *domъ.",
        "From Old East Slavic мѣсто.",
        "From Амвросій (Amvrosij, male given name) + -ївка.",  # NOT imperial (Ambrose ≠ Russia)
        "Inherited from Old Ruthenian москва.",  # Moscow-referent word, honest etymology
    ]:
        r = ety(clean)
        assert r is not None and r["source"] == KAIKKI_SOURCE, clean

    # Stress marks are stripped ONLY for the imperial-comparison match; the STORED etymology text
    # must preserve them (word stress is pedagogically load-bearing).
    accented = ety("From Old East Slavic мѣ́сто.")
    assert accented is not None
    assert "́" in accented["text"]  # combining acute retained in the saved value


def test_etymology_ignores_garbled_legacy_tree_text(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()
    lookup = {
        "японія": {
            "ipa": [],
            "etymology_text": "Etymology tree Hokkien 日本 bor. Ukrainian Японія.",
            "pos": ["name"],
        }
    }

    assert _etymology(conn, "Японія", lookup) is None


def test_etymology_falls_back_to_marked_wiktionary_via_kaikki(monkeypatch) -> None:
    # Option C (#5263): a clean Wiktionary-derived (Kaikki) etymology IS surfaced when mphdict has no
    # root, source-marked non-authoritative. (The legacy wiktionary_etymology DB TABLE stays unused.)
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()
    lookup = {
        "робота": {
            "ipa": [],
            "etymology_text": "Old East Slavic робота (robota, “labor, work”), itself from Proto-Slavic *orbota.",
            "pos": ["noun"],
        }
    }

    result = _etymology(conn, "робота", lookup)
    assert result is not None
    assert result["source"] == KAIKKI_SOURCE
    assert "Proto-Slavic" in result["text"]


def test_etymology_has_no_goroh_mirror_fallback(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "mphdict_etymology", lambda lemma: None)
    conn = _conn()
    conn.execute(
        """
        CREATE TABLE goroh_etymology (
            requested_lemma TEXT NOT NULL,
            headword TEXT NOT NULL,
            etymology_text TEXT NOT NULL,
            source_url TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO goroh_etymology VALUES (?, ?, ?, ?)",
        ("книга", "книга", "Goroh etymology text.", "https://goroh.pp.ua/Етимологія/книга"),
    )
    lookup = {
        "книга": {
            "ipa": [],
            "etymology_text": "Kaikki fallback etymology for книга.",
            "pos": ["noun"],
        }
    }

    # Option C (#5263): the Горох MIRROR still never wins; the decolonized Kaikki fallback does, marked.
    result = _etymology(conn, "книга", lookup)
    assert result is not None
    assert result["source"] == KAIKKI_SOURCE
    assert "Goroh" not in result["text"]


def test_enrich_runner_mode_raises_on_runner_refusal(monkeypatch, tmp_path) -> None:
    """#9331: a runner refusal (including the stress gate) fails ``enrich()`` instead of a KeyError."""
    calls: list[dict[str, Any]] = []

    def refused(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        return {"error": "paradigm_stress_disagreement", "detail": "2 disagreements / 7 rows; first: []"}

    monkeypatch.setenv("LEXICON_USE_RUNNER", "1")
    monkeypatch.setattr("scripts.lexicon.runner.offline_engine.enrich_offline_slice", refused)
    monkeypatch.setattr(enrich_manifest_module, "_load_grac_frequency_cache", lambda: {})
    monkeypatch.setattr(enrich_manifest_module, "artifact_path", lambda group, rel: tmp_path / "kaikki.json")
    manifest_path = tmp_path / "manifest.json"

    with pytest.raises(ValueError, match="offline runner refused: paradigm_stress_disagreement: 2 disagreements"):
        enrich_manifest_module.enrich(manifest_path, fingerprint_path=tmp_path / "fingerprint.json")
    assert [call["output_path"] for call in calls] == [manifest_path]
    assert not (tmp_path / "fingerprint.json").exists()


def test_enrich_uses_base_form_for_pair_single_form_sections(monkeypatch, tmp_path) -> None:
    manifest_path = tmp_path / "manifest.json"
    db_path = tmp_path / "sources.sqlite"
    manifest_path.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "lemma": "робота / працювати",
                        "gloss": "work",
                        "pos": "noun",
                    }
                ]
            },
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE goroh_etymology (
            requested_lemma TEXT NOT NULL,
            headword TEXT NOT NULL,
            etymology_text TEXT NOT NULL,
            source_url TEXT
        )
        """
    )
    conn.execute(
        "INSERT INTO goroh_etymology VALUES (?, ?, ?, ?)",
        ("робота", "робота", "Goroh etymology for робота.", "https://goroh.pp.ua/Етимологія/робота"),
    )
    conn.commit()
    conn.close()

    verify_calls: list[str] = []

    def fake_verify_lemma(lemma: str) -> list[dict[str, str]]:
        verify_calls.append(lemma)
        if lemma != "робота":
            return []
        return [{"word_form": "робота", "tags": "noun:s:f:v_naz", "pos": "noun"}]

    _patch_vesum_analyses(monkeypatch, {"робота": "noun", "праця": "noun"})
    monkeypatch.setattr(enrich_manifest_module, "MANIFEST", manifest_path)
    monkeypatch.setattr(enrich_manifest_module, "SOURCES_DB", db_path)
    kaikki_path = tmp_path / "kaikki.json"
    kaikki_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(enrich_manifest_module, "artifact_path", lambda group, rel: kaikki_path)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: {"lookups": {}})
    monkeypatch.setattr(
        enrich_manifest_module,
        "mphdict_synonyms",
        lambda lemma: {
            "lemma": lemma,
            "synsets": [
                {
                    "id": 1,
                    "members": [
                        {"lemma": "робота", "stressed": "робо́та"},
                        {"lemma": "праця", "stressed": "пра́ця"},
                    ],
                }
            ],
        },
    )
    monkeypatch.setattr(enrich_manifest_module, "mphdict_synonyms_available", lambda: True)
    monkeypatch.setattr(
        enrich_manifest_module,
        "_etymology",
        lambda *args, **kwargs: {"text": "Fixture mphdict etymology for робота.", "source": "ЕСУМ fixture"},
    )
    monkeypatch.setattr(
        enrich_manifest_module,
        "classify_lemma",
        lambda lemma: {
            "classification": "unknown",
            "attestations": [],
            "is_russianism": False,
            "russian_shadow": False,
            "sovietization_risk": 0,
            "calque_warning": None,
        },
    )
    monkeypatch.setattr(enrich_manifest_module, "_definition_cards", lambda *args, **kwargs: [])
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_pronunciation", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_idioms_slovnyk", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)
    monkeypatch.setattr(enrich_manifest_module, "_prepare_cefr_estimates", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_cefr", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_meaning", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_literary_attestation", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_translation", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_ensure_grac_frequency_cache", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", fake_verify_lemma)

    assert enrich_manifest_module.enrich(fingerprint_path=tmp_path / "fingerprint.json") == (1, 1)

    enriched = json.loads(manifest_path.read_text(encoding="utf-8"))["entries"][0]
    assert enriched["lemma"] == "робота / працювати"
    assert enriched["sections"]["synonyms"]["items"] == ["праця"]
    assert enriched["enrichment"]["etymology"]["text"] == "Fixture mphdict etymology for робота."
    assert enriched["enrichment"]["morphology"]["forms"] == [
        {"form": "робота", "label": "однина, жін., називний", "tags": "noun:s:f:v_naz"}
    ]
    # Enrichment and the paradigm stress gate both read the base form's paradigm.
    assert verify_calls == ["робота", "робота"]


def test_enrich_populates_antonyms_phraseology_and_variant_etymology(monkeypatch, tmp_path) -> None:
    manifest_path = tmp_path / "manifest.json"
    db_path = tmp_path / "sources.sqlite"
    before = {
        "entries": [
            {
                "lemma": "Ув’язнення",
                "gloss": "imprisonment",
                "pos": "noun",
            }
        ]
    }
    manifest_path.write_text(json.dumps(before, ensure_ascii=False) + "\n", encoding="utf-8")
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE esum_etymology (
            lemma TEXT NOT NULL,
            etymology_text TEXT NOT NULL,
            cognates TEXT DEFAULT '',
            vol TEXT DEFAULT '',
            page TEXT DEFAULT ''
        );
        CREATE TABLE wiktionary (
            word TEXT NOT NULL,
            definitions TEXT DEFAULT '',
            synonyms TEXT DEFAULT '',
            antonyms TEXT DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        );
        CREATE TABLE frazeolohichnyi (
            id INTEGER PRIMARY KEY,
            word TEXT NOT NULL,
            definition TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        );
        """
    )
    conn.execute(
        "INSERT INTO esum_etymology VALUES (?, ?, ?, ?, ?)",
        ("ув'язнення", "Fixture ЕСУМ etymology for ув'язнення.", "[]", "1", "42"),
    )
    conn.execute(
        "INSERT INTO wiktionary (word, antonyms) VALUES (?, ?)",
        ("Ув’язнення", json.dumps(["воля", "detention"], ensure_ascii=False)),
    )
    conn.execute(
        "INSERT INTO frazeolohichnyi (word, definition, text, source) VALUES (?, ?, ?, ?)",
        (
            "ув'язнення духу {{</fras>}}",
            "ув'язнення духу. Обмеження внутрішньої свободи.",
            "ув'язнення духу: Обмеження внутрішньої свободи.",
            "Фразеологічний словник",
        ),
    )
    conn.commit()
    conn.close()

    monkeypatch.setattr(enrich_manifest_module, "MANIFEST", manifest_path)
    monkeypatch.setattr(enrich_manifest_module, "SOURCES_DB", db_path)
    kaikki_path = tmp_path / "kaikki.json"
    kaikki_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(enrich_manifest_module, "artifact_path", lambda group, rel: kaikki_path)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: {"lookups": {}})
    monkeypatch.setattr(enrich_manifest_module, "mphdict_synonyms_available", lambda: True)
    monkeypatch.setattr(enrich_manifest_module, "mphdict_synonyms", lambda lemma: {"lemma": lemma, "synsets": []})
    monkeypatch.setattr(
        enrich_manifest_module,
        "_etymology",
        lambda *args, **kwargs: {"text": "Fixture mphdict etymology for ув'язнення.", "source": "ЕСУМ fixture"},
    )
    monkeypatch.setattr(
        enrich_manifest_module,
        "classify_lemma",
        lambda lemma: {
            "classification": "unknown",
            "attestations": [],
            "is_russianism": False,
            "russian_shadow": False,
            "sovietization_risk": 0,
            "calque_warning": None,
        },
    )
    monkeypatch.setattr(enrich_manifest_module, "_definition_cards", lambda *args, **kwargs: [])
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_pronunciation", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_idioms_slovnyk", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)
    monkeypatch.setattr(enrich_manifest_module, "_prepare_cefr_estimates", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_cefr", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_morphology", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_meaning", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_literary_attestation", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_translation", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_ensure_grac_frequency_cache", lambda *args, **kwargs: None)
    _patch_vesum_analyses(monkeypatch, {"воля": "noun", "ув'язнення": "noun"})

    assert enrich_manifest_module.enrich(fingerprint_path=tmp_path / "fingerprint.json") == (1, 1)

    enriched = json.loads(manifest_path.read_text(encoding="utf-8"))["entries"][0]
    print("UNIT SAMPLE before sections:", before["entries"][0].get("sections"))
    print("UNIT SAMPLE after sections:", json.dumps(enriched.get("sections"), ensure_ascii=False, sort_keys=True))
    print("UNIT SAMPLE after etymology:", json.dumps(enriched["enrichment"]["etymology"], ensure_ascii=False))

    assert enriched["sections"]["antonyms"]["items"] == ["воля"]
    assert enriched["sections"]["idioms"]["items"][0]["phrase"] == "ув'язнення духу"
    assert enriched["enrichment"]["etymology"] == {
        "text": "Fixture mphdict etymology for ув'язнення.",
        "source": "ЕСУМ fixture",
    }


def test_dmklinger_key_strips_stress_and_casefolds() -> None:
    # dmklinger stores STRESSED headwords; manifest lemmas are unstressed.
    # The key must reduce both sides to the same stress-free, casefolded form,
    # otherwise exact matching misses ~93% of common words.
    assert _dmklinger_key("робо́та") == _dmklinger_key("робота") == "робота"
    assert _dmklinger_key("Украї́на") == "україна"
    assert _dmklinger_key("  бу́ти ") == "бути"


def test_translation_matches_stress_stripped_dmklinger_headword(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    conn.execute(
        "INSERT INTO dmklinger_uk_en (word, pos, translations) VALUES (?, ?, ?)",
        ("робо́та", "noun", json.dumps(["work (labour)", "job", "work (labour)"])),
    )
    # Reset the module-level dmklinger index cache so it reloads from this DB.
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)

    block = _translation(conn, "робота")  # unstressed manifest lemma

    assert block == {
        "en": ["work (labour)", "job"],  # deduped, order preserved
        "source": "dmklinger",
        "pos": "noun",
    }


def test_parse_translations_cleans_dmklinger_meta_glosses() -> None:
    raw = json.dumps(
        [
            "Alternative form of кабачо́к: zucchini",
            "plain translation",
            "common misspelling of Строго́нівка (Strohónivka)",
        ]
    )

    assert _parse_translations(raw) == ["zucchini", "plain translation"]


def test_translation_returns_none_when_lemma_absent(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])

    assert _translation(conn, "неіснуючеслово") is None


def test_translation_uses_unambiguous_reverse_balla_after_source_misses(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    conn.execute("CREATE TABLE balla_en_uk (word TEXT, definition TEXT, text TEXT)")
    conn.execute(
        "INSERT INTO balla_en_uk (word, definition, text) VALUES (?, ?, ?)",
        ("stir", "v 1) мішати, помішувати, розмішувати; збовтувати", ""),
    )
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    _patch_vesum_analyses(monkeypatch, {"помішувати": "verb"})

    assert _translation(conn, "помішувати", {}, entry_pos="verb") is None
    assert _translation(conn, "помішувати", {}, entry_pos="verb", gloss_hints={"stir"}) == {
        "en": ["stir"],
        "source": _BALLA_REVERSE_SOURCE,
        "note": (
            "Reverse lookup from an exact Ukrainian token in Балла EN→UK, "
            "validated by the source learner gloss; skipped when ambiguous."
        ),
    }


def test_translation_skips_ambiguous_reverse_balla(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    conn.execute("CREATE TABLE balla_en_uk (word TEXT, definition TEXT, text TEXT)")
    conn.executemany(
        "INSERT INTO balla_en_uk (word, definition, text) VALUES (?, ?, ?)",
        [
            ("mix", "v змішувати, помішувати", ""),
            ("stir", "v мішати, помішувати", ""),
        ],
    )
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    _patch_vesum_analyses(monkeypatch, {"помішувати": "verb"})

    assert _translation(conn, "помішувати", {}, entry_pos="verb", gloss_hints={"mix", "stir"}) is None


def test_translation_prefers_kaikki_over_reverse_balla(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    conn.execute("CREATE TABLE balla_en_uk (word TEXT, definition TEXT, text TEXT)")
    conn.execute(
        "INSERT INTO balla_en_uk (word, definition, text) VALUES (?, ?, ?)",
        ("stir", "v помішувати", ""),
    )
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    _patch_vesum_analyses(monkeypatch, {"помішувати": "verb"})

    assert _translation(conn, "помішувати", {"помішувати": {"glosses": ["to stir"]}}) == {
        "en": ["to stir"],
        "source": KAIKKI_SOURCE,
    }


def test_translation_reverse_balla_ignores_example_sentences(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    conn.execute("CREATE TABLE balla_en_uk (word TEXT, definition TEXT, text TEXT)")
    conn.execute(
        "INSERT INTO balla_en_uk (word, definition, text) VALUES (?, ?, ?)",
        ("dash", "v he ~ed the book on the floor — він шпурнув книгу додолу", ""),
    )
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    _patch_vesum_analyses(monkeypatch, {"книга": "noun"})

    assert _translation(conn, "книга", {}, entry_pos="noun", gloss_hints={"dash"}) is None


def test_translation_reverse_balla_requires_single_token_segment(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    conn.execute("CREATE TABLE balla_en_uk (word TEXT, definition TEXT, text TEXT)")
    conn.execute(
        "INSERT INTO balla_en_uk (word, definition, text) VALUES (?, ?, ?)",
        ("home", "n 1) дім 2) порт базування", ""),
    )
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    _patch_vesum_analyses(monkeypatch, {"базування": "noun", "дім": "noun"})

    assert _translation(conn, "базування", {}, entry_pos="noun", gloss_hints={"home"}) is None
    assert _translation(conn, "дім", {}, entry_pos="noun", gloss_hints={"home"}) == {
        "en": ["home"],
        "source": _BALLA_REVERSE_SOURCE,
        "note": (
            "Reverse lookup from an exact Ukrainian token in Балла EN→UK, "
            "validated by the source learner gloss; skipped when ambiguous."
        ),
    }


def test_surface_gloss_hints_skip_noun_normalization() -> None:
    entry = {
        "lemma": "вершок",
        "atlas_normalizations": [
            {
                "reason": (
                    "VESUM: inflected surface «вершки» (surface gloss='cream', "
                    "pos='noun:pl') folded into a NEWLY-CREATED lemma page «вершок»."
                )
            }
        ],
    }

    assert _surface_gloss_hints(entry) == set()


def test_translation_uses_curated_learner_gloss_after_source_misses(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])

    assert _translation(conn, "ого", {}) == {
        "en": ["wow", "whoa"],
        "source": "curated learner gloss",
    }


def test_translation_uses_slovnyk_ukreng_after_source_misses(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    cache = {
        "lookups": {
            "ukreng": {
                "dictionary_slug": "ukreng",
                "dictionary_label": "Українсько-англійський словник",
                "word": "наголос",
                "source_url": "https://slovnyk.me/dict/ukreng/наголос",
                "text": (
                    "наголос 1) лінгв. accent, stress; (перен. тж.) emphasis "
                    "наголос падає на другий склад — stress on the second syllable. "
                    "Джерело: Українсько-англійський словник на Slovnyk.me"
                ),
            }
        }
    }

    assert _translation(conn, "наголос", {}, slovnyk_cache=cache) == {
        "en": ["accent", "stress", "emphasis"],
        "source": _SLOVNYK_UKRENG_SOURCE,
        "mirror_source_url": "https://slovnyk.me/dict/ukreng/наголос",
    }


def test_translation_parses_slovnyk_ukreng_plural_label(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    cache = {
        "lookups": {
            "ukreng": {
                "dictionary_slug": "ukreng",
                "dictionary_label": "Українсько-англійський словник",
                "word": "бризки",
                "source_url": "https://slovnyk.me/dict/ukreng/бризки",
                "text": (
                    "бризки мн. splashes ( pl. ), spray ( sg. ); "
                    "( розплавленого металу ) sparks ( pl. ); "
                    "( дощу ) fine drops of rain "
                    "Джерело: Українсько-англійський словник на Slovnyk.me"
                ),
            }
        }
    }

    assert _translation(conn, "бризки", {}, slovnyk_cache=cache) == {
        "en": ["splashes", "spray", "sparks", "fine drops of rain"],
        "source": _SLOVNYK_UKRENG_SOURCE,
        "mirror_source_url": "https://slovnyk.me/dict/ukreng/бризки",
    }


def test_slovnyk_ukreng_glosses_accept_missing_domain_labels() -> None:
    """#6809: attested label abbreviations must not mask extractable glosses.

    Each row quotes a cached slovnyk.me ukreng article from the 6323-slug
    missing-translation residual whose gloss extraction returned [] only
    because the leading label abbreviation was absent from
    ``_SLOVNYK_UKRENG_PREFIX_LABELS``.
    """
    attested = [
        ("анчоус", "анчоус іхт. anchovy Джерело: Українсько-англійський словник на Slovnyk.me", ["anchovy"]),
        ("аршин", "аршин заст. arshine (= 71,1 cm or 28 inches)", ["arshine"]),
        ("ай", "ай! виг. oh! Джерело: Українсько-англійський словник на Slovnyk.me", ["oh"]),
        ("дрохва", "дрохва орн. bustard", ["bustard"]),
        ("алібі", "алібі невідм. юр. alibi встановити чиєсь алібі — to establish smb's alibi", ["alibi"]),
        ("інтерферон", "інтерферон біохім. interferon", ["interferon"]),
        ("сфінкс", "сфінкс міф., перен. sphinx", ["sphinx"]),
        ("бурлеск", "бурлеск літ. burlesque", ["burlesque"]),
        ("готика", "готика архт. Gothic", ["Gothic"]),
        (
            "антракт",
            "антракт 1) театр. intermission; брит. interval 2) муз. entr'acte, interlude "
            "Джерело: Українсько-англійський словник на Slovnyk.me",
            ["intermission", "interval"],
        ),
        ("ампір", "ампір мист. (стиль) Empire style", ["Empire style"]),
        ("спатоньки", "спатоньки дит. hushaby", ["hushaby"]),
        ("нетто", "нетто ком. net нетто-вага — net weight", ["net"]),
        ("анапест", "анапест вірш. anapaest", ["anapaest"]),
        ("задньоязиковий", "задньоязиковий фон. velar, back", ["velar", "back"]),
        ("нуклон", "нуклон яд. фіз. nucleon", ["nucleon"]),
        ("еліксир", "еліксир фарм. elixir", ["elixir"]),
        ("вібріон", "вібріон бакт. vibrio", ["vibrio"]),
        ("мариніст", "мариніст жив. painter of seascapes, marine painter", ["painter of seascapes", "marine painter"]),
        ("бонна", "бонна заст. nursery governess", ["nursery governess"]),
    ]
    for lemma, text, expected in attested:
        row = {
            "dictionary_slug": "ukreng",
            "word": lemma,
            "text": text,
        }
        assert enrich_manifest_module._slovnyk_ukreng_glosses(row, lemma) == expected, lemma


def test_slovnyk_ukreng_glosses_strip_trailing_sense_number() -> None:
    """A gloss must not carry the next sense's number («ambrosia 2»)."""
    row = {
        "dictionary_slug": "ukreng",
        "word": "амброзія",
        "text": "амброзія міф. ambrosia 2) бот. ragweed Джерело: Українсько-англійський словник на Slovnyk.me",
    }
    assert enrich_manifest_module._slovnyk_ukreng_glosses(row, "амброзія") == ["ambrosia"]

    automatics = {
        "dictionary_slug": "ukreng",
        "word": "автоматика",
        "text": (
            "автоматика 1) (галузь науки і техніки) automatics; "
            "2) (обладнання) automatic machinery, automatic equipment, automation "
            "Джерело: Українсько-англійський словник на Slovnyk.me"
        ),
    }
    assert enrich_manifest_module._slovnyk_ukreng_glosses(automatics, "автоматика") == [
        "automatics",
        "automatic machinery",
        "automatic equipment",
        "automation",
    ]


def test_fill_learner_english_anchor_from_cached_ukreng() -> None:
    cache = {
        "lookups": {
            "ukreng": {
                "dictionary_slug": "ukreng",
                "text": "перезавантаження комп. rebooting Джерело: Українсько-англійський словник на Slovnyk.me",
                "source_url": "https://slovnyk.me/dict/ukreng/перезавантаження",
            }
        }
    }
    entry: dict[str, object] = {
        "lemma": "перезавантаження",
        "enrichment": {"cefr": {"level": "C1", "source": "estimated (GRAC frequency)"}},
    }

    assert _fill_learner_english_anchor_from_slovnyk_cache(entry, "перезавантаження", cache) is True
    assert _entry_has_learner_english_anchor(entry)
    enrichment = entry["enrichment"]
    assert isinstance(enrichment, dict)
    translation = enrichment["translation"]
    assert isinstance(translation, dict)
    assert translation["en"] == ["rebooting"]
    assert translation["source"] == _SLOVNYK_UKRENG_SOURCE


def test_fill_learner_english_anchor_leaves_entry_without_cached_ukreng() -> None:
    entry: dict[str, object] = {
        "lemma": "бажане",
        "enrichment": {"cefr": {"level": "B1", "source": "estimated (GRAC frequency)"}},
    }
    cache = {"lookups": {"ukreng": None}}

    assert _fill_learner_english_anchor_from_slovnyk_cache(entry, "бажане", cache) is False
    assert not _entry_has_learner_english_anchor(entry)
    enrichment = entry["enrichment"]
    assert isinstance(enrichment, dict)
    assert "translation" not in enrichment


def test_translation_prefers_kaikki_over_curated_learner_gloss(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])

    assert _translation(conn, "ого", {"ого": {"glosses": ["oh wow"]}}) == {
        "en": ["oh wow"],
        "source": KAIKKI_SOURCE,
    }


def test_translation_uses_goroh_after_source_misses(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_goroh_translate",
        lambda lemma: ["Albanian", "Albanians"] if lemma == "албанці" else [],
    )

    translation = _translation(conn, "албанці", {})
    assert translation == {
        "en": ["Albanian", "Albanians"],
        "source": GOROH_LABEL,
        "mirror_source_url": "https://goroh.pp.ua/Переклад/%D0%B0%D0%BB%D0%B1%D0%B0%D0%BD%D1%86%D1%96",
    }
    assert "source_url" not in translation
    assert translation["source"] == "Горох (переклад)"


def test_translation_precedence_order_dmklinger_kaikki_balla_slovnyk_goroh_e2u_wikidata(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    conn.execute("CREATE TABLE balla_en_uk (word TEXT, definition TEXT, text TEXT)")
    conn.execute(
        "INSERT INTO balla_en_uk (word, definition, text) VALUES (?, ?, ?)",
        ("basilica", "n базиліка", ""),
    )
    _patch_vesum_analyses(monkeypatch, {"базиліка": "noun"})
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})

    goroh_calls: list[str] = []
    e2u_calls: list[str] = []
    wikidata_calls: list[str] = []

    def mock_goroh(lemma: str) -> list[str]:
        goroh_calls.append(lemma)
        return ["basilica", "basilicas"]

    def mock_e2u(lemma: str) -> list[dict[str, str]]:
        e2u_calls.append(lemma)
        return [{"headword": "базиліка", "translation": "arch. basilica"}]

    def mock_wikidata(lemma: str) -> list[dict[str, Any]]:
        wikidata_calls.append(lemma)
        return [
            {
                "id": "Q163687",
                "labels": {"uk": {"value": "базиліка"}, "en": {"value": "basilica"}},
                "descriptions": {"uk": {"value": "тип споруди"}, "en": {"value": "type of building"}},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Базиліка"}},
            }
        ]

    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", mock_goroh)
    monkeypatch.setattr(enrich_manifest_module, "query_e2u_uk_en", mock_e2u)
    monkeypatch.setattr(enrich_manifest_module, "query_wikidata_uk_en", mock_wikidata)

    # 1. dmklinger wins over everything
    conn.execute(
        "INSERT INTO dmklinger_uk_en (word, pos, translations) VALUES (?, ?, ?)",
        ("базиліка", "noun", '["basilica"]'),
    )
    enrich_manifest_module._DMKLINGER_INDEX = None
    res_dmklinger = _translation(conn, "базиліка", {"базиліка": {"glosses": ["wikt-basilica"]}})
    assert res_dmklinger is not None
    assert res_dmklinger["source"] == enrich_manifest_module._TRANSLATION_SOURCE
    assert not goroh_calls
    assert not e2u_calls
    assert not wikidata_calls

    # 2. Kaikki wins when dmklinger misses
    conn.execute("DELETE FROM dmklinger_uk_en")
    enrich_manifest_module._DMKLINGER_INDEX = None
    res_kaikki = _translation(conn, "базиліка", {"базиліка": {"glosses": ["wikt-basilica"]}})
    assert res_kaikki is not None
    assert res_kaikki["source"] == KAIKKI_SOURCE
    assert not goroh_calls
    assert not e2u_calls
    assert not wikidata_calls

    # 3. Balla reverse wins when dmklinger and Kaikki miss
    res_balla = _translation(conn, "базиліка", {}, entry_pos="noun", gloss_hints={"basilica"})
    assert res_balla is not None
    assert res_balla["source"] == _BALLA_REVERSE_SOURCE
    assert not goroh_calls
    assert not e2u_calls
    assert not wikidata_calls

    # 4. Slovnyk ukreng wins when Balla reverse misses
    slovnyk_cache = {
        "lookups": {
            "ukreng": {
                "dictionary_slug": "ukreng",
                "text": "базиліка базиліка arch. basilica",
                "source_url": "https://slovnyk.me/dict/ukreng/базиліка",
            }
        }
    }
    res_slovnyk = _translation(conn, "базиліка", {}, slovnyk_cache=slovnyk_cache)
    assert res_slovnyk is not None
    assert res_slovnyk["source"] == _SLOVNYK_UKRENG_SOURCE
    assert not goroh_calls
    assert not e2u_calls
    assert not wikidata_calls

    # 5. Goroh wins when all previous miss (e2u and wikidata not called)
    empty_cache = {"lookups": {"ukreng": None}}
    res_goroh = _translation(conn, "базиліка", {}, slovnyk_cache=empty_cache)
    assert res_goroh is not None
    assert res_goroh["source"] == GOROH_LABEL
    assert res_goroh["en"] == ["basilica", "basilicas"]
    assert goroh_calls == ["базиліка"]
    assert not e2u_calls
    assert not wikidata_calls

    # 6. e2u wins when Goroh misses (wikidata not called)
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    res_e2u = _translation(conn, "базиліка", {}, slovnyk_cache=empty_cache)
    assert res_e2u is not None
    assert res_e2u["source"] == E2U_LABEL
    assert res_e2u["en"] == ["basilica"]
    assert "source_url" in res_e2u
    assert "e2u.org.ua" in res_e2u["source_url"]
    assert e2u_calls == ["базиліка"]
    assert not wikidata_calls

    # 7. Wikidata wins when e2u misses
    monkeypatch.setattr(enrich_manifest_module, "query_e2u_uk_en", lambda lemma: [])
    res_wikidata = _translation(conn, "базиліка", {}, slovnyk_cache=empty_cache)
    assert res_wikidata is not None
    assert res_wikidata["source"] == WIKIDATA_LABEL
    assert res_wikidata["en"] == ["basilica"]
    assert res_wikidata["source_url"] == "https://www.wikidata.org/wiki/Q163687"
    assert wikidata_calls == ["базиліка"]


def test_goroh_translation_filters_non_english_and_caps_at_6(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_goroh_translate",
        lambda lemma: [
            "one",
            "two",
            "три (тільки кирилиця)",
            "three",
            "four",
            "five",
            "six",
            "seven",
        ],
    )
    translation = _translation(conn, "багатослів", {})
    assert translation is not None
    assert translation["en"] == ["one", "two", "three", "four", "five", "six"]
    assert translation["source"] == GOROH_LABEL


def test_e2u_translation_ampir_uk_headword_exact(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: (
            [
                {"headword": "стил||ь", "translation": "style"},
                {"headword": "ампір", "translation": "мист. ( стиль ) Empire style."},
            ]
            if lemma == "ампір"
            else []
        ),
    )

    translation = _translation(conn, "ампір", {})
    assert translation is not None
    assert translation["en"] == ["Empire style"]
    assert translation["source"] == E2U_LABEL
    assert translation["source_url"] == "https://e2u.org.ua/s?w=%D0%B0%D0%BC%D0%BF%D1%96%D1%80&dicts=all"


def test_e2u_translation_shkola_expands_stem_ending_never_council(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: (
            [
                {"headword": "council", "translation": "рада (при міській школі)"},
                {"headword": "школ||а", "translation": "ж. school, schoolhouse."},
            ]
            if lemma == "школа"
            else []
        ),
    )

    translation = _translation(conn, "школа", {})
    assert translation is not None
    assert "school" in translation["en"]
    assert "council" not in translation["en"]
    assert translation["source"] == E2U_LABEL


def test_e2u_translation_stil_uk_headword_never_bench(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: (
            [
                {"headword": "bench", "translation": "лавка, лава, стіл суддів"},
                {"headword": "стіл", "translation": "ч. table, desk."},
            ]
            if lemma == "стіл"
            else []
        ),
    )

    translation = _translation(conn, "стіл", {})
    assert translation is not None
    assert "table" in translation["en"]
    assert "bench" not in translation["en"]
    assert translation["source"] == E2U_LABEL


def test_e2u_translation_vikno_expands_stem_ending_never_grille(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: (
            [
                {"headword": "grille", "translation": "грати, вікно каси"},
                {"headword": "вікн||о", "translation": "с. window, casement."},
            ]
            if lemma == "вікно"
            else []
        ),
    )

    translation = _translation(conn, "вікно", {})
    assert translation is not None
    assert "window" in translation["en"]
    assert "grille" not in translation["en"]
    assert translation["source"] == E2U_LABEL


def test_e2u_translation_knyha_multiple_en_reverse_returns_none(monkeypatch) -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE dmklinger_uk_en (word TEXT, pos TEXT, translations TEXT)")
    monkeypatch.setattr(enrich_manifest_module, "_DMKLINGER_INDEX", None)
    monkeypatch.setattr(enrich_manifest_module, "_BALLA_REVERSE_INDEX", {})
    monkeypatch.setattr(enrich_manifest_module, "query_goroh_translate", lambda lemma: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: (
            [
                {"headword": "bankbook", "translation": "банківська книга"},
                {"headword": "codebook", "translation": "шифрувальна книга"},
            ]
            if lemma == "книга"
            else []
        ),
    )

    translation = _translation(conn, "книга", {})
    # Should fall back to None or curated if not present in curated
    # 'книга' might be in curated translations or None
    # Let's test _e2u_translation directly as well
    e2u_res = enrich_manifest_module._e2u_translation("книга")
    assert e2u_res is None


def test_e2u_translation_ambiguous_reverse_returns_none(monkeypatch) -> None:
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: [
            {"headword": "headword1", "translation": "приклад термін"},
            {"headword": "headword2", "translation": "інший термін"},
        ],
    )
    assert enrich_manifest_module._e2u_translation("термін") is None


def test_e2u_translation_unique_reverse_returns_single_headword(monkeypatch) -> None:
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: [
            {"headword": "uniqueheadword", "translation": "опис рідкіснийтермін у словнику"},
        ],
    )
    res = enrich_manifest_module._e2u_translation("рідкіснийтермін")
    assert res is not None
    assert res["en"] == ["uniqueheadword"]
    assert res["source"] == E2U_LABEL
    assert (
        res["source_url"]
        == "https://e2u.org.ua/s?w=%D1%80%D1%96%D0%B4%D0%BA%D1%96%D1%81%D0%BD%D0%B8%D0%B9%D1%82%D0%B5%D1%80%D0%BC%D1%96%D0%BD&dicts=all"
    )


def test_e2u_translation_pos_filtering(monkeypatch) -> None:
    # Test POS filter on reverse: drops noun when looking for verb, keeps verb
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: [
            {"headword": "nounword", "translation": "n. перевіркадія"},
            {"headword": "verbword", "translation": "v. перевіркадія"},
        ],
    )
    # With entry_pos="verb", nounword is filtered out, verbword remains as unique match
    res = enrich_manifest_module._e2u_translation("перевіркадія", entry_pos="verb")
    assert res is not None
    assert res["en"] == ["verbword"]

    # Fails open when row has no POS tag
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: [
            {"headword": "untaggedword", "translation": "перевіркадія без мітки"},
        ],
    )
    res_untagged = enrich_manifest_module._e2u_translation("перевіркадія", entry_pos="verb")
    assert res_untagged is not None
    assert res_untagged["en"] == ["untaggedword"]


def test_e2u_translation_article_a_in_translation_not_treated_as_adjective(monkeypatch) -> None:
    # Unique EN reverse whose translation contains ordinary article "a " (e.g. "a piece of furniture")
    # with entry_pos="noun" still returns that unique headword, never treated as adj.
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: (
            [
                {"headword": "furniturepiece", "translation": "a piece of furniture: перевіркамеблі"},
            ]
            if lemma == "перевіркамеблі"
            else []
        ),
    )
    res = enrich_manifest_module._e2u_translation("перевіркамеблі", entry_pos="noun")
    assert res is not None
    assert res["en"] == ["furniturepiece"]
    assert res["source"] == E2U_LABEL


def test_e2u_translation_decode_html_entities(monkeypatch) -> None:
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_e2u_uk_en",
        lambda lemma: [
            {"headword": "тест", "translation": "<i>n.</i>&nbsp;first&amp;second,&nbsp;third"},
        ],
    )
    res = enrich_manifest_module._e2u_translation("тест")
    assert res is not None
    assert res["en"] == ["first&second", "third"]


@pytest.mark.parametrize("status_code", [200, 403])
def test_query_e2u_sends_public_contact(monkeypatch, requests_mock, status_code) -> None:
    requests_mock.get(requests_mock_lib.ANY, status_code=status_code, text='<td class="result_row"><b>entry</b> fixture</td>')
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: False)
    monkeypatch.setattr(enrich_manifest_module, "_polite_e2u_delay", lambda: None)
    enrich_manifest_module.query_e2u_uk_en.cache_clear()
    try:
        result = enrich_manifest_module.query_e2u_uk_en("sample")
    finally:
        enrich_manifest_module.query_e2u_uk_en.cache_clear()

    assert result == ([] if status_code == 403 else [{"headword": "entry", "translation": "entry fixture"}])
    calls = [(r.url, r.headers["User-Agent"], r.timeout) for r in requests_mock.request_history]
    assert calls == [(
        "https://e2u.org.ua/s?w=sample&dicts=all",
        "learn-ukrainian-word-atlas/1.0 (noncommercial educational per-lemma lookup; +https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)",
        20,
    )]


def test_e2u_translation_offline_mode(monkeypatch) -> None:
    called = False

    def fake_e2u(lemma: str, **kwargs) -> list[dict[str, str]]:
        nonlocal called
        called = True
        return [{"headword": "тест", "translation": "test"}]

    monkeypatch.setattr("scripts.rag.source_query.e2u_translate", fake_e2u)
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: True)
    enrich_manifest_module.query_e2u_uk_en.cache_clear()
    res = enrich_manifest_module.query_e2u_uk_en("тест_offline_unique")
    assert res == []
    assert not called


def test_goroh_translate_mock_html_parsing(monkeypatch) -> None:
    from scripts.rag.source_query import goroh_translate

    sample_html = """
    <!DOCTYPE html>
    <html>
    <body>
      <div class="def">
        <h3>Англійська</h3>
        <p>
          <a href="/Переклад/артикул">article</a>,
          <a href="/Переклад/артикул">clause</a>,
          <a href="/Переклад/артикул">item</a>
        </p>
      </div>
    </body>
    </html>
    """

    class FakeResponse:
        status_code = 200
        text = sample_html

    monkeypatch.setattr("scripts.rag.source_query._get", lambda url, **kwargs: FakeResponse())
    assert goroh_translate("артикул") == ["article", "clause", "item"]


def test_wiki_reference_success(monkeypatch, tmp_path) -> None:
    fake_wiki_data = {
        "title": "Україна",
        "description": "держава в Східній Європі",
        "extract": "Україна — держава в Східній Європі.",
        "url": "https://uk.wikipedia.org/wiki/Україна",
    }

    def mock_query(title: str) -> dict | None:
        if title == "Україна":
            return fake_wiki_data
        return None

    monkeypatch.setattr(enrich_manifest_module, "WIKI_REFERENCE_CACHE", tmp_path / "wiki_reference.json")
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DIRTY", False)
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", mock_query)

    # test without literary attestation
    ref = enrich_manifest_module._wiki_reference("Україна")
    assert ref is not None
    assert ref["wikipedia"]["title"] == "Україна"
    assert ref["wikipedia"]["summary"] == "Україна — держава в Східній Європі."
    assert ref["wikipedia"]["url"] == "https://uk.wikipedia.org/wiki/Україна"
    assert _url_hostname(ref["wiktionary_url"]) == "uk.wiktionary.org"
    assert _url_hostname("https://uk.wiktionary.org.attacker.example/wiki/Україна") != "uk.wiktionary.org"
    assert ref["wikisource_url"] is None

    # test with literary attestation
    ref_with_lit = enrich_manifest_module._wiki_reference("Україна", {"text": "some excerpt"})
    assert ref_with_lit is not None
    assert ref_with_lit["wikisource_url"] is not None
    assert _url_hostname(ref_with_lit["wikisource_url"]) == "uk.wikisource.org"


def test_proper_noun_wikipedia_meaning_uses_one_line_cached_gloss(monkeypatch, tmp_path) -> None:
    fake_wiki_data = {
        "title": "Штати",
        "extract": "Сполучені Штати Америки — держава в Північній Америці. Друге речення не входить.",
        "url": "https://uk.wikipedia.org/wiki/Сполучені_Штати_Америки",
    }

    def mock_query(title: str) -> dict | None:
        if title == "Штати":
            return fake_wiki_data
        return None

    monkeypatch.setattr(enrich_manifest_module, "WIKI_REFERENCE_CACHE", tmp_path / "wiki_reference.json")
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DIRTY", False)
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", mock_query)

    assert _proper_noun_wikipedia_meaning("Штати") == {
        "definitions": ["Сполучені Штати Америки — держава в Північній Америці."],
        "source": "Вікіпедія",
    }


def test_wiki_reference_drops_berehynia_rusalka_kin_intro(monkeypatch, tmp_path) -> None:
    """#7379: exact-title Берегиня still must not attach the rusalka-kin lead."""
    live_extract = (
        "Береги́ня — істота східнослов’янської міфології, нижчий дух, "
        "споріднений із русалками. Ім'я духа пов'язують з берегами."
    )

    def mock_query(title: str) -> dict | None:
        if title.casefold() == "берегиня":
            return {
                "title": "Берегиня",
                "description": "істота слов'янської міфології",
                "extract": live_extract,
                "url": "https://uk.wikipedia.org/wiki/%D0%91%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
            }
        return None

    monkeypatch.setattr(enrich_manifest_module, "WIKI_REFERENCE_CACHE", tmp_path / "wiki_reference.json")
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DIRTY", False)
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", mock_query)

    ref = enrich_manifest_module._wiki_reference("берегиня")
    assert ref is not None
    assert "wikipedia" not in ref
    assert _url_hostname(ref["wiktionary_url"]) == "uk.wiktionary.org"
    assert _proper_noun_wikipedia_meaning("берегиня") is None


def test_wiki_reference_keeps_berehynia_goddess_excerpt(monkeypatch, tmp_path) -> None:
    def mock_query(title: str) -> dict | None:
        if title.casefold() == "берегиня":
            return {
                "title": "Берегиня",
                "extract": (
                    "Берегиня — за давньослов'янськими релігійними уявленнями, "
                    "мати всього живого, первісне божество – захисниця людини."
                ),
                "url": "https://uk.wikipedia.org/wiki/%D0%91%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
            }
        return None

    monkeypatch.setattr(enrich_manifest_module, "WIKI_REFERENCE_CACHE", tmp_path / "wiki_reference.json")
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DIRTY", False)
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", mock_query)

    ref = enrich_manifest_module._wiki_reference("берегиня")
    assert ref is not None
    assert ref["wikipedia"]["title"] == "Берегиня"
    assert "захисниця" in ref["wikipedia"]["summary"]
    assert "русалк" not in ref["wikipedia"]["summary"].casefold()


def test_wiki_reference_missing(monkeypatch, tmp_path) -> None:
    def mock_query(title: str) -> dict | None:
        return None

    monkeypatch.setattr(enrich_manifest_module, "WIKI_REFERENCE_CACHE", tmp_path / "wiki_reference.json")
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DIRTY", False)
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", mock_query)

    ref = enrich_manifest_module._wiki_reference("варити")
    assert ref is None


def test_wiki_reference_uses_disk_cache(monkeypatch, tmp_path) -> None:
    cache_path = tmp_path / "wiki_reference.json"
    fake_wiki_data = {
        "title": "Україна",
        "extract": "Україна — держава в Східній Європі.",
        "url": "https://uk.wikipedia.org/wiki/Україна",
    }
    calls: list[str] = []

    def mock_query(title: str) -> dict | None:
        calls.append(title)
        return fake_wiki_data

    monkeypatch.setattr(enrich_manifest_module, "WIKI_REFERENCE_CACHE", cache_path)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DIRTY", False)
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", mock_query)

    first = enrich_manifest_module._wiki_reference("Україна")

    assert first is not None
    assert calls == ["Україна"]
    assert json.loads(cache_path.read_text(encoding="utf-8")) == {"Україна": fake_wiki_data}

    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)

    def fail_query(title: str) -> dict | None:
        raise AssertionError(f"live query should not run for cached title: {title}")

    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", fail_query)

    second = enrich_manifest_module._wiki_reference("Україна")

    assert second == first


def test_wiki_reference_caches_missing_results(monkeypatch, tmp_path) -> None:
    cache_path = tmp_path / "wiki_reference.json"
    calls: list[str] = []

    def mock_query(title: str) -> dict | None:
        calls.append(title)
        return None

    monkeypatch.setattr(enrich_manifest_module, "WIKI_REFERENCE_CACHE", cache_path)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)
    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DIRTY", False)
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", mock_query)

    assert enrich_manifest_module._wiki_reference("варити") is None
    assert calls == ["варити"]
    assert json.loads(cache_path.read_text(encoding="utf-8")) == {"варити": None}

    monkeypatch.setattr(enrich_manifest_module, "_WIKI_REFERENCE_CACHE_DATA", None)

    def fail_query(title: str) -> dict | None:
        raise AssertionError(f"live query should not run for cached miss: {title}")

    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", fail_query)

    assert enrich_manifest_module._wiki_reference("варити") is None


# --- «див.» cross-reference resolution (issue #4220) ------------------------


def _vts_xref_card(rows: dict[str, str], lemma: str, *, resolve_xref: bool = True) -> dict[str, Any] | None:
    """Build a ВТС-shaped card from {word: definition} and resolve its «див.»
    through the same source — deterministic, no network."""

    def card_for(word: str) -> dict[str, Any] | None:
        body = rows.get(word)
        return {"id": "vts", "source": "ВТС", "definitions": [body]} if body else None

    card = card_for(lemma)
    if card is None or not resolve_xref:
        return card
    return _resolve_definition_xref(card, lemma, card_for) or card


def test_xref_target_lemmas_detects_cross_reference_only() -> None:
    # Bare «див. X» (with a stressed headword echo) → the target lemma, destressed.
    assert _xref_target_lemmas("захова́ти див. заховувати .", "заховати") == ["заховувати"]
    # Uppercase headword echo + stressed target (СУМ-20 shape).
    assert _xref_target_lemmas("ВБЛАГА́ТИ див. ублага́ти .", "вблагати") == ["ублагати"]
    # No headword echo at all.
    assert _xref_target_lemmas("див. святий .", "свят") == ["святий"]
    # Multiple comma-separated targets, in order.
    assert _xref_target_lemmas("x див. заховувати, ховати .", "x") == ["заховувати", "ховати"]


def test_xref_target_lemmas_fail_closed_on_real_definitions() -> None:
    # A genuine definition that merely starts with the headword is NOT a xref.
    assert _xref_target_lemmas("ХОВА́ТИ 1. Класти що-небудь у таємному місці.", "ховати") == []
    # «пор.» (compare) is a different marker — not a definition substitute.
    assert _xref_target_lemmas("порівняй заховувати", "заховати") == []
    # A sentence trailing «див.» exceeds the target cap → left alone (fail-closed).
    assert _xref_target_lemmas("див. класти що-небудь у певне таємне місце", "x") == []
    # Real text BEFORE «див.» (unexpected token in the pre-region) → not xref-only.
    assert _xref_target_lemmas("щось інше зовсім див. заховувати", "заховати") == []
    assert _xref_target_lemmas("", "заховати") == []


def _patch_synonym_vesum(monkeypatch, valid_terms: set[str], stems: dict[str, str] | None = None) -> None:
    """Fixture VESUM boundary for synonym candidates and definition stems."""
    stems = stems or {}

    def fake_verify(word: str) -> list[dict[str, str]]:
        if word not in valid_terms:
            return []
        return [{"lemma": stems.get(word, word), "pos": "noun", "tags": "noun:inanim"}]

    monkeypatch.setattr(enrich_manifest_module, "verify_word", fake_verify)
    monkeypatch.setattr(
        enrich_manifest_module,
        "_vesum_word_analyses",
        lambda word: [(stems.get(word, word), "noun")] if word in valid_terms else [],
    )


def test_definition_antonym_targets_extract_strict_sum_and_vts_pointers() -> None:
    assert _definition_antonym_targets("ВЕЛИ́КИЙ, а, е. Значний розмірами; протилежне малий.") == [
        ("малий", "протилежне")
    ]
    assert _definition_antonym_targets("висо́кий -а, -е. Значний за висотою; прот. низький.") == [("низький", "прот.")]
    assert _definition_antonym_targets("СИ́ЛЬНИЙ, а, е. Міцний; протилежне слабкий, слабий.") == [
        ("слабкий", "протилежне"),
        ("слабий", "протилежне"),
    ]
    # Ordinary prose and a grammatical continuation are not dictionary pointers.
    assert _definition_antonym_targets("Слова з протилежним значенням називають антонімами.") == []
    assert _definition_antonym_targets("Напрям, протилежне до руху.") == []


def test_definition_antonym_relations_keep_dictionary_provenance_and_vesum_gate(monkeypatch) -> None:
    _patch_synonym_vesum(monkeypatch, {"великий", "малий"})
    conn = _conn()
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        ("великий", "ВЕЛИ́КИЙ, а, е. Значний за розмірами; протилежне малий."),
    )
    cache = {
        "lookups": {
            "newsum": {
                "word": "великий",
                "text": "великий ВЕЛИ́КИЙ, а, е. Значний за розмірами; протилежне малий.",
                "source_url": "https://example.invalid/sum20/velykyi",
            },
            "vts": {
                "word": "великий",
                "text": "великий вели́кий -а, -е. Значний за розмірами; прот. малий.",
                "source_url": "https://example.invalid/vts/velykyi",
            },
        }
    }

    _canonical_sum20_cache_rows(monkeypatch, lambda _word: cache)
    relations = _definition_antonym_relations(conn, "великий", cache=cache)

    assert [(row["item"], row["source"], row["pattern"]) for row in relations] == [
        ("малий", "СУМ-20", "протилежне"),
        ("малий", "ВТС", "прот."),
    ]
    assert all(row["gate"] == {"vesum": "both valid"} for row in relations)
    assert [row.get("source_url") for row in relations] == [
        "https://example.invalid/sum20/velykyi",
        "https://example.invalid/vts/velykyi",
    ]

    _patch_synonym_vesum(monkeypatch, {"малий"})
    assert _definition_antonym_relations(conn, "великий", cache=cache) == []

    monkeypatch.setattr(
        enrich_manifest_module,
        "verify_word",
        lambda word: (
            [{"lemma": "великий", "pos": "adj"}]
            if word == "великий"
            else [{"lemma": "малий", "pos": "adj"}]
            if word == "малого"
            else []
        ),
    )
    inflected_cache = {
        "lookups": {
            "newsum": {
                "word": "великий",
                "text": "великий ВЕЛИ́КИЙ, а, е. Значний за розмірами; протилежне малого.",
            }
        }
    }
    _canonical_sum20_cache_rows(monkeypatch, lambda _word: inflected_cache)
    assert _definition_antonym_relations(conn, "великий", cache=inflected_cache) == []


def test_definition_antonym_relations_are_reciprocal_for_manifest_headwords(monkeypatch) -> None:
    _patch_synonym_vesum(monkeypatch, {"великий", "малий"})
    monkeypatch.setattr(
        enrich_manifest_module,
        "_read_cached_slovnyk_rows",
        lambda lemma: (
            {"lookups": {"newsum": {"word": lemma, "text": "ВЕЛИ́КИЙ, а, е. протилежне малий."}}}
            if lemma == "великий"
            else {}
        ),
    )
    conn = _conn()
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        ("великий", "ВЕЛИ́КИЙ, а, е. Значний за розмірами; протилежне малий."),
    )
    manifest = {"entries": [{"lemma": "великий"}, {"lemma": "малий"}]}

    _canonical_sum20_cache_rows(monkeypatch, enrich_manifest_module._read_cached_slovnyk_rows)
    relations = _definition_antonym_relations_by_headword(conn, manifest)

    assert relations["великий"][0]["item"] == "малий"
    assert relations["малий"][0]["item"] == "великий"
    assert relations["малий"][0]["direction"] == "reciprocal"


def test_antonym_relation_merge_preserves_rendered_schema_and_source_urls() -> None:
    existing = {
        "items": ["малий"],
        "source": "Вікісловник: explicit antonym list",
        "source_urls": ["https://example.invalid/wiktionary/velykyi"],
    }
    relations = [
        {
            "item": "малий",
            "source": "СУМ-20",
            "pattern": "протилежне",
            "vein": 1,
            "gate": {"vesum": "both valid"},
            "source_url": "https://example.invalid/sum20/velykyi",
        },
        {
            "item": "низький",
            "source": "ВТС",
            "pattern": "прот.",
            "vein": 1,
            "gate": {"vesum": "both valid"},
            "source_url": "https://example.invalid/vts/velykyi",
        },
    ]

    merged = _merge_antonym_relations(existing, relations)

    assert merged == {
        "items": ["малий", "низький"],
        "source": (
            "Вікісловник: explicit antonym list + "
            "Словник української мови у 20 томах (УМІФ НАН України, Ін-т мовознавства ім. О. О. Потебні): "
            "протилежне → малий + "
            "Великий тлумачний словник сучасної української мови: прот. → низький"
        ),
        "source_urls": [
            "https://example.invalid/wiktionary/velykyi",
            "https://example.invalid/sum20/velykyi",
            "https://example.invalid/vts/velykyi",
        ],
    }


def test_antonym_fixture_samples_expand_from_zero(monkeypatch) -> None:
    pairs = {
        "великий": "малий",
        "день": "ніч",
        "білий": "чорний",
        "високий": "низький",
    }
    _patch_synonym_vesum(monkeypatch, set(pairs) | set(pairs.values()))
    conn = _conn()
    conn.executemany(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        [(lemma, f"{lemma.upper()}. Тестова дефініція; протилежне {antonym}.") for lemma, antonym in pairs.items()],
    )
    assert all(_definition_antonym_relations(conn, lemma, cache={}) == [] for lemma in pairs)

    _canonical_sum20_cache_rows(monkeypatch, lambda word: {
        "lookups": {"newsum": {"text": f"Тестова дефініція; протилежне {pairs[word]}."}}
    })
    before_counts = {lemma: 0 for lemma in pairs}
    after_items = {
        lemma: [
            relation["item"]
            for relation in _definition_antonym_relations(
                conn,
                lemma,
                cache={
                    "lookups": {"newsum": {"word": lemma, "text": f"Тестова дефініція; протилежне {pairs[lemma]}."}}
                },
            )
        ]
        for lemma in pairs
    }

    assert before_counts == {lemma: 0 for lemma in pairs}
    assert after_items == {lemma: [antonym] for lemma, antonym in pairs.items()}


def test_numbered_homonym_members_extract_same_surface_glosses_and_pos() -> None:
    members = _numbered_homonym_members(
        "КОСА́¹, и, ж. Заплетене волосся. КОСА́², и, ж. Сільськогосподарське знаряддя для косіння трави.",
        "коса",
    )

    assert members == [
        {
            "word": "коса",
            "homonym_no": 1,
            "gloss": "Заплетене волосся.",
            "pos": "іменник, жін. р.",
        },
        {
            "word": "коса",
            "homonym_no": 2,
            "gloss": "Сільськогосподарське знаряддя для косіння трави.",
            "pos": "іменник, жін. р.",
        },
    ]
    spaced = _numbered_homonym_members(
        "ЛИСТ ¹ , ч. 1 . Орган рослини. ЛИСТ ² , а, ч. 1 . Шматок паперу.",
        "лист",
    )
    assert [member["gloss"] for member in spaced] == ["Орган рослини.", "Шматок паперу."]
    apostrophized = _numbered_homonym_members(
        "В'ЯЗ¹, а, ч. В'язальний вузол. В'ЯЗ², а, ч. Низка дерев.",
        "в'яз",
    )
    assert [member["word"] for member in apostrophized] == ["в'яз", "в'яз"]
    plural_only = _numbered_homonym_members(
        "НОЖИЦІ¹, мн. Інструмент для різання. НОЖИЦІ², мн. Форма орнаменту.",
        "ножиці",
    )
    assert [member["pos"] for member in plural_only] == ["іменник, множина", "іменник, множина"]


def test_homonym_relations_require_numbering_and_an_exact_vesum_lemma(monkeypatch) -> None:
    conn = _conn()
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        (
            "коса",
            "КОСА́¹, и, ж. Заплетене волосся. КОСА́², и, ж. Сільськогосподарське знаряддя для косіння трави.",
        ),
    )
    _patch_synonym_vesum(monkeypatch, {"коса"})
    cache = {
        "lookups": {
            "newsum": {
                "text": "КОСА́¹, и, ж. Заплетене волосся. КОСА́², и, ж. Сільськогосподарське знаряддя для косіння трави."
            }
        }
    }

    assert _homonym_relations(conn, "коса", cache={}) == []  # СУМ-11 alone cannot verify a relation.
    _canonical_sum20_row(monkeypatch, cache["lookups"]["newsum"]["text"], "https://services.ulif.org.ua/expl/#/word/fixture")
    relations = _homonym_relations(conn, "коса", cache=cache)

    assert [{key: value for key, value in relation.items() if key != "source_url"} for relation in relations] == [
        {
            "word": "коса",
            "homonym_no": 2,
            "gloss": "Сільськогосподарське знаряддя для косіння трави.",
            "pos": "іменник, жін. р.",
            "source": "СУМ-20",
            "pattern": "numbered homonym headword",
            "vein": 1,
            "gate": {"vesum": "valid lemma"},
        }
    ]
    assert relations[0]["source_url"].startswith("https://services.ulif.org.ua/expl/#/word/")

    _patch_synonym_vesum(monkeypatch, set())
    assert _homonym_relations(conn, "коса", cache=cache) == []

    _patch_synonym_vesum(monkeypatch, {"коса"})
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        ("коса", "КОСА́¹, и, ж. Заплетене волосся."),
    )
    # A malformed source row must not supplement a complete, dictionary-numbered set.
    assert _homonym_relations(conn, "коса", cache=cache) == relations


def test_homonym_relations_precompute_by_manifest_headword(monkeypatch) -> None:
    _patch_synonym_vesum(monkeypatch, {"коса"})
    monkeypatch.setattr(
        enrich_manifest_module,
        "_read_cached_slovnyk_rows",
        lambda lemma: (
            {
                "lookups": {
                    "newsum": {
                        "text": "КОСА́¹, и, ж. Заплетене волосся. КОСА́², и, ж. Сільськогосподарське знаряддя для косіння трави."
                    }
                }
            }
            if lemma == "коса"
            else {}
        ),
    )
    conn = _conn()
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        (
            "коса",
            "КОСА́¹, и, ж. Заплетене волосся. КОСА́², и, ж. Сільськогосподарське знаряддя для косіння трави.",
        ),
    )

    text = enrich_manifest_module._read_cached_slovnyk_rows("коса")["lookups"]["newsum"]["text"]
    _canonical_sum20_row(monkeypatch, text)
    relations = _homonym_relations_by_headword(conn, {"entries": [{"lemma": "коса"}]})

    assert [(item["word"], item["homonym_no"]) for item in relations["коса"]] == [("коса", 2)]


def test_homonym_relations_choose_the_most_complete_numbered_source(monkeypatch) -> None:
    _patch_synonym_vesum(monkeypatch, {"коса"})
    conn = _conn()
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        (
            "коса",
            "КОСА́¹, и, ж. Заплетене волосся. КОСА́², и, ж. Знаряддя для косіння. КОСА́³, и, ж. Намивна смуга суходолу.",
        ),
    )
    cache = {
        "lookups": {
            "newsum": {
                "text": "КОСА́ ¹, и, ж. Заплетене волосся. КОСА́ ², и, ж. Знаряддя для косіння.",
                "source_url": "https://example.invalid/sum20/kosa",
            }
        }
    }

    _canonical_sum20_row(monkeypatch, cache["lookups"]["newsum"]["text"])
    relations = _homonym_relations(conn, "коса", cache=cache)

    assert [(item["source"], item["homonym_no"]) for item in relations] == [("СУМ-20", 2)]


def test_homonym_relation_merge_preserves_gloss_schema_and_source_urls() -> None:
    relations = [
        {
            "word": "коса",
            "homonym_no": 2,
            "gloss": "Знаряддя для косіння.",
            "pos": "іменник, жін. р.",
            "source": "СУМ-20",
            "pattern": "numbered homonym headword",
            "vein": 1,
            "source_url": "https://example.invalid/sum20/kosa",
        },
        {
            "word": "коса",
            "homonym_no": 3,
            "gloss": "Намивна смуга суходолу.",
            "pos": "іменник, жін. р.",
            "source": "СУМ-20",
            "pattern": "numbered homonym headword",
            "vein": 1,
            "source_url": "https://example.invalid/sum20/kosa",
        },
    ]

    merged = _merge_homonym_relations(None, relations)

    assert merged == {
        "items": [
            {
                "word": "коса",
                "homonym_no": 2,
                "gloss": "Знаряддя для косіння.",
                "pos": "іменник, жін. р.",
            },
            {
                "word": "коса",
                "homonym_no": 3,
                "gloss": "Намивна смуга суходолу.",
                "pos": "іменник, жін. р.",
            },
        ],
        "source": "СУМ-20: numbered homonym headwords",
        "source_urls": ["https://example.invalid/sum20/kosa"],
    }


def test_corpus_relation_pairs_render_only_approved_rows(monkeypatch) -> None:
    conn = _conn()
    conn.executemany(
        """
        INSERT INTO relation_pairs(
            relation, word_a, word_b, gloss_a, gloss_b, source, source_url, review_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            ("synonym", "гарний", "вродливий", "", "", "miyklas.com.ua", "https://example.invalid/syn", "candidate"),
            ("synonym", "гарний", "чудовий", "", "", "miyklas.com.ua", "", "approved"),
            ("antonym", "гарний", "поганий", "", "", "uk.wikipedia", "", "approved"),
            ("paronym", "адрес", "адреса", "привітальний лист", "місце проживання", "ukr-mova.in.ua", "", "approved"),
            ("homonym", "ключ", "ключ", "знаряддя для замикання", "джерело води", "uk.wikipedia", "", "approved"),
            ("synonym", "гарний", "вигадка", "", "", "miyklas.com.ua", "", "rejected"),
        ],
    )
    _patch_synonym_vesum(monkeypatch, {"гарний", "вродливий", "чудовий", "поганий", "адрес", "адреса", "ключ"})

    relations = _corpus_relation_pairs_by_headword(
        conn,
        {"entries": [{"lemma": "гарний"}, {"lemma": "адрес"}, {"lemma": "ключ"}]},
    )

    assert relations["гарний"]["synonym"] == [
        {
            "item": "чудовий",
            "source": "relation_pairs/miyklas.com.ua",
            "pattern": "corpus relation pair",
            "vein": 3,
            "gate": {"vesum": "both valid"},
        }
    ]
    assert "вродливий" not in [item["item"] for item in relations["гарний"]["synonym"]]
    assert relations["гарний"]["antonym"][0]["item"] == "поганий"
    assert relations["адрес"]["paronym"][0]["distinction"] == "місце проживання"
    assert [item["gloss"] for item in relations["ключ"]["homonym"]] == [
        "знаряддя для замикання",
        "джерело води",
    ]
    merged = _merge_homonym_relations(None, relations["ключ"]["homonym"])
    assert merged is not None
    assert merged["items"] == [
        {"word": "ключ", "gloss": "джерело води", "source": "relation_pairs/uk.wikipedia"},
        {"word": "ключ", "gloss": "знаряддя для замикання", "source": "relation_pairs/uk.wikipedia"},
    ]


def test_corpus_homonym_renders_fixture(monkeypatch) -> None:
    conn = _conn()
    conn.executemany(
        """
        INSERT INTO relation_pairs(
            relation, word_a, word_b, gloss_a, gloss_b, source, source_url, review_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "homonym",
                "атлас",
                "атлас",
                "атлас - satin fabric",
                "атлас - map-book",
                "miyklas.com.ua",
                "https://example.invalid/atlas",
                "approved",
            ),
        ],
    )
    _patch_synonym_vesum(monkeypatch, {"атлас"})

    relations = _corpus_relation_pairs_by_headword(
        conn,
        {"entries": [{"lemma": "атлас"}]},
    )

    assert relations["атлас"]["homonym"] == [
        {
            "word": "атлас",
            "gloss": "атлас - satin fabric",
            "source": "relation_pairs/miyklas.com.ua",
            "pattern": "corpus relation pair",
            "vein": 3,
            "gate": {"vesum": "both valid"},
            "source_url": "https://example.invalid/atlas",
        },
        {
            "word": "атлас",
            "gloss": "атлас - map-book",
            "source": "relation_pairs/miyklas.com.ua",
            "pattern": "corpus relation pair",
            "vein": 3,
            "gate": {"vesum": "both valid"},
            "source_url": "https://example.invalid/atlas",
        },
    ]

    merged = _merge_homonym_relations(None, relations["атлас"]["homonym"])
    assert merged is not None
    assert merged["items"] == [
        {"word": "атлас", "gloss": "атлас - map-book", "source": MIYKLAS_LABEL},
        {"word": "атлас", "gloss": "атлас - satin fabric", "source": MIYKLAS_LABEL},
    ]
    assert merged["source"] == f"{MIYKLAS_LABEL}: corpus relation pair → атлас"
    assert merged["source_urls"] == ["https://example.invalid/atlas"]


def test_corpus_homonym_deduplication(monkeypatch) -> None:
    existing_relations = [
        {
            "word": "атлас",
            "homonym_no": 2,
            "gloss": "Збірник географічних карт.",
            "pos": "іменник, чол. р.",
            "source": "СУМ-11",
            "pattern": "numbered homonym headword",
            "vein": 1,
            "source_url": "https://example.invalid/sum11/atlas",
        }
    ]

    corpus_relations = [
        {
            "word": "атлас",
            "gloss": "Збірник географічних карт",
            "source": "relation_pairs/dropped_source.org",
            "pattern": "corpus relation pair",
            "vein": 3,
            "source_url": "https://example.invalid/dropped_url",
        },
        {
            "word": "атлас",
            "gloss": "атлас - satin fabric",
            "source": "relation_pairs/miyklas.com.ua",
            "pattern": "corpus relation pair",
            "vein": 3,
            "source_url": "https://example.invalid/atlas",
        },
    ]

    merged = _merge_homonym_relations(None, existing_relations + corpus_relations)

    assert merged is not None
    assert merged["items"] == [
        {
            "word": "атлас",
            "homonym_no": 2,
            "gloss": "Збірник географічних карт.",
            "pos": "іменник, чол. р.",
        },
        {
            "word": "атлас",
            "gloss": "атлас - satin fabric",
            "source": MIYKLAS_LABEL,
        },
    ]
    assert "СУМ-11: numbered homonym headwords" in merged["source"]
    assert f"{MIYKLAS_LABEL}: corpus relation pair → атлас" in merged["source"]
    assert "dropped_source.org" not in merged["source"]
    assert "https://example.invalid/dropped_url" not in merged["source_urls"]
    assert sorted(merged["source_urls"]) == [
        "https://example.invalid/atlas",
        "https://example.invalid/sum11/atlas",
    ]


def test_homonym_fixes_delta_regression(monkeypatch) -> None:
    # 1. Regression test: adversarial gloss pairs must NOT merge
    from scripts.lexicon.enrich_manifest import _are_glosses_similar

    assert not _are_glosses_similar("рослина сімейства бобових", "тварина сімейства псових")
    assert not _are_glosses_similar("частина тіла людини", "частина машини")

    # Actual duplicate or restatement must merge
    assert _are_glosses_similar("мапа світу у книжковій формі", "мапа світу у книжковій формі")
    assert _are_glosses_similar("мапа світу у книжковій формі", "карта світу у книжковій формі")

    # 2. Deterministic output order: build the section twice from rows inserted in different orders -> identical items list
    conn = _conn()

    # Setup test entries
    # Order A:
    conn.execute("DELETE FROM relation_pairs")
    conn.executemany(
        """
        INSERT INTO relation_pairs(
            relation, word_a, word_b, gloss_a, gloss_b, source, source_url, review_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "homonym",
                "атлас",
                "атлас",
                "атлас - satin fabric",
                "атлас - satin fabric",
                "source_a",
                "https://example.invalid/a",
                "approved",
            ),
            (
                "homonym",
                "атлас",
                "атлас",
                "атлас - map-book",
                "атлас - map-book",
                "source_b",
                "https://example.invalid/b",
                "approved",
            ),
        ],
    )
    _patch_synonym_vesum(monkeypatch, {"атлас"})
    relations_order_a = _corpus_relation_pairs_by_headword(conn, {"entries": [{"lemma": "атлас"}]})
    merged_a = _merge_homonym_relations(None, relations_order_a["атлас"]["homonym"])

    # Order B (opposite insertion order):
    conn.execute("DELETE FROM relation_pairs")
    conn.executemany(
        """
        INSERT INTO relation_pairs(
            relation, word_a, word_b, gloss_a, gloss_b, source, source_url, review_status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "homonym",
                "атлас",
                "атлас",
                "атлас - map-book",
                "атлас - map-book",
                "source_b",
                "https://example.invalid/b",
                "approved",
            ),
            (
                "homonym",
                "атлас",
                "атлас",
                "атлас - satin fabric",
                "атлас - satin fabric",
                "source_a",
                "https://example.invalid/a",
                "approved",
            ),
        ],
    )
    relations_order_b = _corpus_relation_pairs_by_headword(conn, {"entries": [{"lemma": "атлас"}]})
    merged_b = _merge_homonym_relations(None, relations_order_b["атлас"]["homonym"])

    assert merged_a is not None
    assert merged_b is not None
    assert merged_a["items"] == merged_b["items"]


def test_approved_cafe_verdict_renders_on_both_lemmas_and_resolves_form_aliases(tmp_path, monkeypatch) -> None:
    verdicts_path = tmp_path / "synonym_pair_verdicts.yaml"
    verdicts_path.write_text(
        """approved:
- a: кафе
  b: кав'ярня
  polarity: synonym
- a: кав'ярня
  b: кафе
  polarity: synonym
- a: крамниці
  b: магазин
  polarity: synonym
- a: кафе
  b: кафе
  polarity: synonym
rejected:
- a: кафе
  b: ресторан
  polarity: synonym
""",
        encoding="utf-8",
    )
    db_path = tmp_path / "sources.db"
    monkeypatch.setattr(relation_loader, "is_exact_vesum_lemma", lambda word: True)

    summary = relation_loader.load_approved_synonym_verdicts(db_path, verdicts_path)

    assert summary.accepted == 2
    assert summary.inserted == 2
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT relation, word_a, word_b, source, review_status FROM relation_pairs ORDER BY word_a"
    ).fetchall()
    assert {
        (relation, frozenset((word_a, word_b)), source, review_status)
        for relation, word_a, word_b, source, review_status in rows
    } == {
        ("synonym", frozenset(("кафе", "кав'ярня")), "synonym_verdicts", "approved"),
        ("synonym", frozenset(("крамниці", "магазин")), "synonym_verdicts", "approved"),
    }
    _patch_synonym_vesum(monkeypatch, {"кафе", "кав'ярня", "крамниці", "крамниця", "магазин"})
    manifest = {
        "entries": [
            {"lemma": "кафе", "url_slug": "cafe"},
            {"lemma": "кав'ярня", "url_slug": "coffeehouse"},
            {"lemma": "крамниця", "url_slug": "store"},
            {"lemma": "магазин", "url_slug": "shop"},
            {
                "lemma": "крамниці",
                "url_slug": "stores",
                "form_of": {"lemma": "крамниця", "url_slug": "store"},
            },
        ]
    }

    try:
        relations = _corpus_relation_pairs_by_headword(conn, manifest)
    finally:
        conn.close()

    cafe = _merge_synonym_relations(None, relations["кафе"]["synonym"])
    coffeehouse = _merge_synonym_relations(None, relations["кав'ярня"]["synonym"])
    assert cafe is not None and cafe["items"] == ["кав'ярня"]
    assert coffeehouse is not None and coffeehouse["items"] == ["кафе"]
    assert cafe["source"] == "relation_pairs/synonym_verdicts: corpus relation pair → кав'ярня"
    assert coffeehouse["source"] == "relation_pairs/synonym_verdicts: corpus relation pair → кафе"
    from scripts.lexicon.source_attribution import learner_facing_unmapped_source_violations

    assert learner_facing_unmapped_source_violations({"lemma": "кафе", "sections": {"synonyms": cafe}}) == [
        'кафе: sections.synonyms.source="relation_pairs/synonym_verdicts: corpus relation pair → кав\'ярня"',
    ]
    assert relations["крамниця"]["synonym"][0]["item"] == "магазин"
    assert "крамниці" not in relations


def test_homonym_fixture_samples_expand_from_zero(monkeypatch) -> None:
    fixtures = {
        "коса": (
            "КОСА́¹, и, ж. Заплетене волосся. КОСА́², и, ж. Сільськогосподарське знаряддя для косіння трави.",
            [2],
        ),
        "ключ": (
            "КЛЮЧ¹, а, ч. Знаряддя для замикання. КЛЮЧ², а, ч. Джерело води.",
            [2],
        ),
        "лист": (
            "ЛИСТ¹, ч. Орган рослини. ЛИСТ², а, ч. Шматок паперу або металу.",
            [2],
        ),
        "стан": (
            "СТАН¹, у, ч. Тулуб людини. СТАН², у, ч. Тимчасовий табір. СТАН³, у, ч. Обставини існування.",
            [2, 3],
        ),
    }
    _patch_synonym_vesum(monkeypatch, set(fixtures))
    conn = _conn()
    conn.executemany(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        [(lemma, definition) for lemma, (definition, _numbers) in fixtures.items()],
    )

    monkeypatch.setattr(enrich_manifest_module, "_sum20_official_rows", lambda word: ({
        "definition": fixtures[word][0], "url": "https://example.invalid/sum20",
    },))
    before_counts = {lemma: 0 for lemma in fixtures}
    after_numbers = {
        lemma: [
            relation["homonym_no"]
            for relation in _homonym_relations(conn, lemma, cache={"lookups": {"newsum": {"text": definition}}})
        ]
        for lemma, (definition, _numbers) in fixtures.items()
    }

    assert before_counts == {lemma: 0 for lemma in fixtures}
    assert after_numbers == {lemma: expected_numbers for lemma, (_definition, expected_numbers) in fixtures.items()}


def test_paronym_pair_members_accepts_only_semicolon_delimited_pairs() -> None:
    assert _paronym_pair_members("адрес/адреса; ефективний/ефектний") == [
        ("адрес", "адреса"),
        ("ефективний", "ефектний"),
    ]
    assert _paronym_pair_members("адрес/адреса/адресант; не пара") == []


def test_paronym_relations_require_both_vesum_lemmas_and_keep_exam_then_cache(monkeypatch) -> None:
    conn = _conn()
    conn.execute("INSERT INTO zno_documents(id, url) VALUES (?, ?)", (1, "https://example.invalid/zno-2021.pdf"))
    conn.execute(
        """
        INSERT INTO zno_tasks(document_id, year, task_no, task_subtype, paronym_pair)
        VALUES (?, ?, ?, ?, ?)
        """,
        (1, 2021, 35, "paronym", "ефективний/ефектний"),
    )
    conn.execute(
        "INSERT INTO paronyms_cache(word_a, word_b, definition) VALUES (?, ?, ?)",
        (
            "ефективний",
            "ефектний",
            "Ефективний — який дає потрібний результат, дієвий. Ефектний — який справляє сильне враження, яскравий.",
        ),
    )
    _patch_synonym_vesum(monkeypatch, {"ефективний", "ефектний"})

    relations = _paronym_relations(conn, "ефективний")

    assert relations == [
        {
            "word": "ефектний",
            "source": "ЗНО",
            "pattern": "exam-tested paronym pair",
            "vein": 1,
            "exam_provenance": "ЗНО 2021, завдання №35",
            "gate": {"vesum": "both valid"},
            "source_url": "https://example.invalid/zno-2021.pdf",
        },
        {
            "word": "ефектний",
            "distinction": "який справляє сильне враження, яскравий.",
            "source": "paronyms_cache",
            "pattern": "cached paronym distinction",
            "vein": 2,
            "gate": {"vesum": "both valid"},
        },
    ]

    _patch_synonym_vesum(monkeypatch, {"ефективний"})
    assert _paronym_relations(conn, "ефективний") == []


def test_paronym_relations_precompute_reciprocal_manifest_headwords(monkeypatch) -> None:
    conn = _conn()
    conn.execute(
        "INSERT INTO paronyms_cache(word_a, word_b, definition) VALUES (?, ?, ?)",
        (
            "адрес",
            "адреса",
            "Адрес — урочисте письмове привітання. Адреса — місце проживання чи розташування.",
        ),
    )
    _patch_synonym_vesum(monkeypatch, {"адрес", "адреса"})

    relations = _paronym_relations_by_headword(
        conn,
        {"entries": [{"lemma": "адрес"}, {"lemma": "адреса"}]},
    )

    assert [item["word"] for item in relations["адрес"]] == ["адреса"]
    assert [item["word"] for item in relations["адреса"]] == ["адрес"]


def test_paronym_relation_merge_keeps_distinctions_and_exam_metadata_separate() -> None:
    relations = [
        {
            "word": "змістовний",
            "source": "ЗНО",
            "pattern": "exam-tested paronym pair",
            "vein": 1,
            "exam_provenance": "ЗНО 2020, завдання №2",
            "source_url": "https://example.invalid/zno-2020.pdf",
        },
        {
            "word": "ефектний",
            "distinction": "який справляє сильне враження, яскравий.",
            "source": "paronyms_cache",
            "pattern": "cached paronym distinction",
            "vein": 2,
        },
        {
            "word": "змістовний",
            "distinction": "який має багато змісту.",
            "source": "paronyms_cache",
            "pattern": "cached paronym distinction",
            "vein": 2,
        },
    ]

    merged = _merge_paronym_relations(None, relations)

    assert merged == {
        "items": [
            {
                "word": "змістовний",
                "distinction": "який має багато змісту.",
                "exam_provenance": ["ЗНО 2020, завдання №2"],
            },
            {
                "word": "ефектний",
                "distinction": "який справляє сильне враження, яскравий.",
            },
        ],
        "source": "ЗНО 2020, завдання №2 + paronyms_cache: cached paronym distinction",
        "source_urls": ["https://example.invalid/zno-2020.pdf"],
    }


def test_paronym_fixture_samples_expand_from_zero(monkeypatch) -> None:
    fixtures = {
        "адрес": ("адреса", "Адрес — урочисте письмове привітання. Адреса — місце проживання."),
        "ефективний": (
            "ефектний",
            "Ефективний — який дає потрібний результат. Ефектний — який справляє сильне враження.",
        ),
    }
    _patch_synonym_vesum(
        monkeypatch,
        set(fixtures) | {target for target, _definition in fixtures.values()},
    )
    conn = _conn()
    conn.executemany(
        "INSERT INTO paronyms_cache(word_a, word_b, definition) VALUES (?, ?, ?)",
        [(lemma, other, definition) for lemma, (other, definition) in fixtures.items()],
    )

    before_counts = {lemma: 0 for lemma in fixtures}
    after_items = {lemma: [relation["word"] for relation in _paronym_relations(conn, lemma)] for lemma in fixtures}

    assert before_counts == {lemma: 0 for lemma in fixtures}
    assert after_items == {lemma: [other] for lemma, (other, _definition) in fixtures.items()}


def test_definition_synonym_targets_extracts_stressed_same_as_target() -> None:
    assert _definition_synonym_targets("КАФЕ́, невідм., с. Те саме, що кав'я́рня. Приклад уживання.", "кафе") == [
        ("кав'ярня", "Те саме, що")
    ]


def test_definition_synonym_targets_reuses_bare_div_parser() -> None:
    assert _definition_synonym_targets("кафе див. кав'я́рня .", "кафе") == [("кав'ярня", "див.")]
    assert _definition_synonym_targets("КАФЕ́, невідм., с. див. кав'ярня.", "кафе") == [("кав'ярня", "див.")]


def test_definition_pointer_relations_keep_each_dictionary_provenance(monkeypatch) -> None:
    _patch_synonym_vesum(monkeypatch, {"кав'ярня"})
    cache = {
        "lookups": {
            "newsum": {
                "word": "кафе",
                "text": "кафе Те саме, що кав'я́рня.",
                "source_url": "https://example.invalid/sum20/cafe",
            },
            "vts": {
                "word": "кафе",
                "text": "кафе Те саме, що кав'ярня.",
                "source_url": "https://example.invalid/vts/cafe",
            },
        }
    }

    _canonical_sum20_cache_rows(monkeypatch, lambda _word: cache)
    relations = _definition_pointer_relations(_conn(), "кафе", cache=cache)

    assert [(row["item"], row["source"], row["pattern"]) for row in relations] == [
        ("кав'ярня", "СУМ-20", "Те саме, що"),
        ("кав'ярня", "ВТС", "Те саме, що"),
    ]


def test_definition_pointer_relations_emit_reciprocal_manifest_headword(monkeypatch) -> None:
    _patch_synonym_vesum(monkeypatch, {"кафе", "кав'ярня"})
    monkeypatch.setattr(
        enrich_manifest_module,
        "_read_cached_slovnyk_rows",
        lambda lemma: (
            {"lookups": {"newsum": {"word": "кафе", "text": "КАФЕ́, невідм., с. Те саме, що кав'ярня."}}}
            if lemma == "кафе"
            else {}
        ),
    )
    conn = _conn()
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        ("кафе", "КАФЕ́, невідм., с. Те саме, що кав'ярня."),
    )
    manifest = {"entries": [{"lemma": "кафе"}, {"lemma": "кав'ярня"}]}

    assert _definition_pointer_relations(conn, "кафе", cache={}) == []

    _canonical_sum20_cache_rows(monkeypatch, enrich_manifest_module._read_cached_slovnyk_rows)
    relations = _definition_pointer_relations_by_headword(conn, manifest)

    assert relations["кафе"][0]["item"] == "кав'ярня"
    assert relations["кав'ярня"][0]["item"] == "кафе"
    assert relations["кав'ярня"][0]["direction"] == "reciprocal"


def test_ключ_does_not_read_ukrajinet_and_uses_mphdict_synonyms(monkeypatch) -> None:
    """The enrichment route never reads the retired auto-translation table."""
    _patch_synonym_vesum(monkeypatch, {"ключ", "джерело", "живець", "відмикач"})
    conn = _conn()
    conn.execute("CREATE TABLE ukrajinet (words TEXT NOT NULL, text TEXT NOT NULL)")
    conn.execute(
        "INSERT INTO ukrajinet(words, text) VALUES (?, ?)",
        ('["ключ", "джерело", "живець"]', "fixture for removed relation vein"),
    )
    conn.execute(
        "INSERT INTO sum11(word, definition) VALUES (?, ?)",
        ("ключ", "Знаряддя; джерело води; живець."),
    )
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: {})
    monkeypatch.setattr(enrich_manifest_module, "_definition_cards", lambda *args, **kwargs: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "classify_lemma",
        lambda lemma: {"classification": "standard", "is_russianism": False, "attestations": []},
    )
    monkeypatch.setattr(enrich_manifest_module, "_warning_slovnyk", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_curated_calque", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_reverse_calques", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_pronunciation", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        enrich_manifest_module,
        "_synonyms_mphdict",
        lambda *args, **kwargs: {
            "items": ["відмикач"],
            "synsets": [],
            "source": "mphdict fixture",
        },
    )
    monkeypatch.setattr(enrich_manifest_module, "mphdict_synonyms_available", lambda: True)
    monkeypatch.setattr(enrich_manifest_module, "_antonyms_wiktionary", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_idioms", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda *args, **kwargs: "")
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_stress", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_cefr", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_morphology", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_meaning", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_etymology", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_literary_attestation", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_wiki_reference", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_base_lookup_for_entry", lambda *args, **kwargs: None)
    monkeypatch.setattr(enrich_manifest_module, "_translation", lambda *args, **kwargs: None)

    entry = {"lemma": "ключ", "pos": "noun"}
    assert enrich_manifest_module.enrich_entry(
        entry,
        conn,
        {},
        pointer_synonym_relations=[],
        pointer_antonym_relations=[],
        pointer_homonym_relations=[],
        pointer_paronym_relations=[],
    )

    items = entry["sections"]["synonyms"]["items"]
    assert "джерело" not in items
    assert "живець" not in items
    assert items == ["відмикач"]


def test_synonym_relation_merge_preserves_rendered_schema_deduplicates_and_caps() -> None:
    existing = {
        "items": ["база (рідше)"],
        "source": "existing source",
        "source_urls": ["https://example.invalid/existing"],
    }
    lower_priority_relation = {
        "item": "дев'ятий",
        "source": "relation_pairs/synonym_verdicts",
        "pattern": "corpus relation pair",
        "vein": 3,
    }
    pointer_items = ["перший", "другий", "третій", "четвертий", "п'ятий", "шостий", "сьомий", "восьмий", "десятий"]
    vein_one = [
        {"item": "база", "source": "СУМ-20", "pattern": "Те саме, що", "vein": 1},
        *[{"item": item, "source": "ВТС", "pattern": "див.", "vein": 1} for item in pointer_items],
    ]

    merged = _merge_synonym_relations(existing, [lower_priority_relation, *vein_one])

    assert merged is not None
    assert set(merged) == {"items", "source", "source_urls"}
    assert merged["items"] == ["база (рідше)", *pointer_items[:8]]
    assert (
        "Словник української мови у 20 томах (УМІФ НАН України, Ін-т мовознавства ім. О. О. Потебні): "
        "Те саме, що → база"
    ) in merged["source"]
    assert "relation_pairs/synonym_verdicts" not in merged["source"]


# Fixture-backed VESUM stubs for the xref tests. CI has no data/vesum.db (data/
# is machine-local), so tests must never hit the real dictionary — the first CI
# run of PR #4903 failed exactly here while local runs (with the DB symlinked)
# were green. Patch the two module boundaries: verify_word (aspect reads) and
# _vesum_word_analyses (inflected-form → base-lemma resolution).
_FAKE_VESUM_ROWS: dict[str, list[dict[str, str]]] = {
    "заховати": [{"word_form": "заховати", "lemma": "заховати", "pos": "verb", "tags": "verb:inf:perf"}],
    "заховувати": [{"word_form": "заховувати", "lemma": "заховувати", "pos": "verb", "tags": "verb:inf:imperf"}],
    "підбігти": [{"word_form": "підбігти", "lemma": "підбігти", "pos": "verb", "tags": "verb:inf:perf"}],
    "підбігати": [{"word_form": "підбігати", "lemma": "підбігати", "pos": "verb", "tags": "verb:inf:imperf"}],
    "святий": [{"word_form": "святий", "lemma": "святий", "pos": "adj", "tags": "adj:m:v_naz:compb"}],
    "ховаєш": [{"word_form": "ховаєш", "lemma": "ховати", "pos": "verb", "tags": "verb:imperf:pres:s:2"}],
    "ховати": [{"word_form": "ховати", "lemma": "ховати", "pos": "verb", "tags": "verb:inf:imperf"}],
}


def _patch_fake_vesum(monkeypatch) -> None:
    monkeypatch.setattr(enrich_manifest_module, "verify_word", lambda word: _FAKE_VESUM_ROWS.get(word, []))
    monkeypatch.setattr(
        enrich_manifest_module,
        "_vesum_word_analyses",
        lambda surface: [(row["lemma"], row["pos"]) for row in _FAKE_VESUM_ROWS.get(surface, [])],
    )


def test_verb_aspect_reads_vesum_tags(monkeypatch) -> None:
    # Fixture-backed (CI has no data/vesum.db): perfective vs imperfective infinitives.
    _patch_fake_vesum(monkeypatch)
    assert _verb_aspect("заховати") == "perf"
    assert _verb_aspect("заховувати") == "imperf"
    assert _verb_aspect("підбігти") == "perf"
    assert _verb_aspect("підбігати") == "imperf"
    # Non-verb / unknown → None (no aspect claim).
    assert _verb_aspect("святий") is None
    assert _verb_aspect("щqz-not-a-word") is None


def test_xref_provenance_prefix_renders_aspect_pair(monkeypatch) -> None:
    _patch_fake_vesum(monkeypatch)
    # Perfective lemma glossed by its imperfective → standard «докон. до X» form.
    assert _xref_provenance_prefix("заховати", "заховувати") == "(докон. до заховувати / див. заховувати) "
    # Imperfective → perfective would render «недок. до X».
    assert _xref_provenance_prefix("заховувати", "заховати") == "(недок. до заховати / див. заховати) "
    # No aspect pair (non-verb cross-ref) → keep only the visible cross-reference.
    assert _xref_provenance_prefix("свят", "святий") == "(див. святий) "


def test_definition_xref_resolves_cross_reference_one_level(monkeypatch) -> None:
    _patch_fake_vesum(monkeypatch)
    target_def = "Класти що-небудь у таємному місці, щоб ніхто не міг знайти."
    card = _vts_xref_card({"заховати": "заховати див. заховувати", "заховувати": target_def}, "заховати")
    assert card is not None
    # Verbatim target body, prefixed with the honest aspect+cross-ref provenance note.
    assert card["definitions"] == [f"(докон. до заховувати / див. заховувати) {target_def}"]
    assert card["cross_reference"] == {"raw": "заховати див. заховувати", "target": "заховувати"}


def test_definition_xref_resolves_inflected_target(monkeypatch) -> None:
    _patch_fake_vesum(monkeypatch)
    # Cross-ref points at an inflected form (ховаєш) → VESUM-lemmatize to ховати.
    target_def = "Класти що-небудь у таємному місці."
    card = _vts_xref_card({"назахову": "назахову див. ховаєш", "ховати": target_def}, "назахову")
    assert card is not None
    assert card["cross_reference"]["target"] == "ховати"
    assert card["definitions"][0].endswith(target_def)


def test_definition_xref_refuses_cross_reference_chain() -> None:
    # target ужалити is ITSELF a «див.» → one level only, refuse the chain.
    card = _vts_xref_card({"вжалити": "вжалити див. ужалити", "ужалити": "ужалити див. жалити"}, "вжалити")
    assert card is not None
    assert card["definitions"] == ["вжалити див. ужалити"]
    assert "cross_reference" not in card


def test_definition_xref_leaves_absent_target_unresolved() -> None:
    # Target ублагати not in the source → fail-closed, no invented gloss.
    card = _vts_xref_card({"вблагати": "вблагати див. ублагати"}, "вблагати")
    assert card is not None
    assert card["definitions"] == ["вблагати див. ублагати"]
    assert "cross_reference" not in card


def test_definition_xref_ordinary_lemma_byte_identical() -> None:
    # Regression: a normal, non-«див.» card is untouched — resolve on/off identical.
    rows = {"ховати": "Класти що-небудь у таємному місці."}
    resolved = _vts_xref_card(rows, "ховати")
    plain = _vts_xref_card(rows, "ховати", resolve_xref=False)
    assert resolved == plain
    assert "cross_reference" not in resolved


def test_resolve_definition_xref_uses_same_source_fetcher() -> None:
    # The fetcher must be called with the (lemmatized) target and only once here.
    calls: list[str] = []

    def fetch_target(target: str):
        calls.append(target)
        return {"source": "ВТС", "definitions": ["Реальне тлумачення слова."]}

    card = {"source": "ВТС", "definitions": ["захова́ти див. заховувати ."]}
    resolved = _resolve_definition_xref(card, "заховати", fetch_target)
    assert calls == ["заховувати"]
    assert resolved is not None
    assert resolved["definitions"][0].endswith("Реальне тлумачення слова.")
    # A non-cross-reference card yields None and never calls the fetcher.
    calls.clear()
    assert (
        _resolve_definition_xref({"source": "ВТС", "definitions": ["1. Справжнє тлумачення."]}, "х", fetch_target)
        is None
    )
    assert calls == []


def test_vts_definition_card_resolves_cross_reference_live_shape(monkeypatch) -> None:
    # Exercise the real shipping path (_vts_definition_card) with a stubbed
    # slovnyk fetch: source card is «див. X», target card is a real definition.
    rows = {
        "заховати": {
            "word": "заховати",
            "text": "заховати захова́ти див. заховувати . Джерело: Великий тлумачний словник",
            "source_url": "https://slovnyk.me/dict/vts/заховати",
        },
        "заховувати": {
            "word": "заховувати",
            "text": "заховувати захо́вувати -ую, -уєш, недок. Класти що-небудь у невідоме місце.",
            "source_url": "https://slovnyk.me/dict/vts/заховувати",
        },
    }

    def fake_fetch(lemma: str, lookup_word: str, slug: str):
        assert slug == "vts"
        return rows.get(lemma)

    _patch_fake_vesum(monkeypatch)
    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", fake_fetch)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_base_row", lambda base, slug: None)

    card = _vts_definition_card("заховати")
    assert card is not None
    assert card["source"] == "Великий тлумачний словник сучасної української мови"
    assert card["definitions"][0].startswith("(докон. до заховувати / див. заховувати) ")
    assert card["definitions"][0].endswith("Класти що-небудь у невідоме місце.")
    assert card["cross_reference"]["target"] == "заховувати"


# --- #5077 preserve-vs-retract section gate semantics ------------------------------
# enrich_entry recomputes gated sections each run. When the authoritative source
# cannot run, it must preserve the previously-confirmed section rather than
# silently overwrite it with an empty recomputation.
from scripts.lexicon.manifest_io import (
    GATE_ANNOTATIONS_CARRIED,
    GATE_REJECTED,
    GATE_SKIPPED_OFFLINE,
)


def _stub_section_producers(monkeypatch) -> None:
    """Neutralize every enrich_entry producer except the synonyms gate so the
    preserve-vs-retract contract can be exercised in isolation."""

    def none(*args, **kwargs):
        return None

    monkeypatch.setattr(enrich_manifest_module, "_definition_cards", lambda *a, **k: [])
    monkeypatch.setattr(
        enrich_manifest_module,
        "classify_lemma",
        lambda lemma: {
            "classification": "standard",
            "is_russianism": False,
            "russian_shadow": False,
            "calque_warning": None,
            "attestations": [],
        },
    )
    monkeypatch.setattr(enrich_manifest_module, "_warning_slovnyk", none)
    monkeypatch.setattr(enrich_manifest_module, "_curated_calque", none)
    monkeypatch.setattr(enrich_manifest_module, "_reverse_calques", none)
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_pronunciation", none)
    monkeypatch.setattr(enrich_manifest_module, "_antonyms_wiktionary", none)
    monkeypatch.setattr(enrich_manifest_module, "_merge_antonym_relations", lambda existing, rel: None)
    monkeypatch.setattr(enrich_manifest_module, "_merge_homonym_relations", lambda existing, rel: None)
    monkeypatch.setattr(enrich_manifest_module, "_merge_paronym_relations", lambda existing, rel: None)
    monkeypatch.setattr(enrich_manifest_module, "_idioms", none)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda *a, **k: "")
    monkeypatch.setattr(enrich_manifest_module, "_kaikki_stress", none)
    monkeypatch.setattr(enrich_manifest_module, "_cefr", none)
    monkeypatch.setattr(enrich_manifest_module, "_morphology", none)
    monkeypatch.setattr(enrich_manifest_module, "_meaning", none)
    monkeypatch.setattr(enrich_manifest_module, "_etymology", none)
    monkeypatch.setattr(enrich_manifest_module, "_literary_attestation", none)
    monkeypatch.setattr(enrich_manifest_module, "_translation", none)
    monkeypatch.setattr(enrich_manifest_module, "_wiki_reference", none)
    monkeypatch.setattr(enrich_manifest_module, "_base_lookup_for_entry", lambda lemma, pos: None)


def _run_synonyms_gate(monkeypatch, *, offline, cache, new_synonyms, existing_synonyms):
    _stub_section_producers(monkeypatch)
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: offline)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: cache)
    monkeypatch.setattr(enrich_manifest_module, "_synonyms_mphdict", lambda *a, **k: new_synonyms)
    monkeypatch.setattr(
        enrich_manifest_module,
        "mphdict_synonyms_available",
        lambda: not offline or "synonyms" in cache.get("lookups", {}),
    )

    entry = {"lemma": "ключ", "pos": "noun", "sections": {"synonyms": existing_synonyms}}
    enrich_manifest_module.enrich_entry(
        entry,
        sqlite3.connect(":memory:"),
        {},
        pointer_synonym_relations=[],
        pointer_antonym_relations=[],
        pointer_homonym_relations=[],
        pointer_paronym_relations=[],
    )
    return entry


def test_offline_gate_did_not_run_preserves_section_byte_identical(monkeypatch) -> None:
    existing = {"items": ["джерело", "живець"], "source": "slovnyk.me: Словник синонімів"}
    baseline = json.loads(json.dumps(existing, ensure_ascii=False))  # pristine reference
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {}},  # schema-reset / never-fetched offline -> gate did not run
        new_synonyms=None,  # offline recompute yields nothing
        existing_synonyms=existing,
    )
    assert entry["sections"]["synonyms"] == baseline
    # byte-identical serialization is the #5077 "must PRESERVE" contract
    assert json.dumps(entry["sections"]["synonyms"], ensure_ascii=False) == json.dumps(baseline, ensure_ascii=False)
    assert entry["gate_provenance"]["synonyms"] == GATE_SKIPPED_OFFLINE


def test_offline_gate_never_preserves_soviet_cited_section(monkeypatch) -> None:
    """#8990: a published section citing СУМ-11 is not a preserve baseline; its
    unconfirmed items are retracted but the replacement gate remains unverified."""
    existing = {"items": ["джерело", "живець"], "source": "СУМ-11: Те саме, що → живець"}
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {}},  # gate could not run: an ordinary section would be preserved
        new_synonyms=None,
        existing_synonyms=existing,
    )
    assert "synonyms" not in entry.get("sections", {})
    assert entry["gate_provenance"]["synonyms"] == manifest_io.SOURCE_WITHDRAWN_UNVERIFIED


def test_new_enrichment_fails_closed_on_unflagged_soviet_citation(monkeypatch) -> None:
    with pytest.raises(ValueError, match=r"newly enriched entry.*unflagged СУМ-11"):
        _run_synonyms_gate(
            monkeypatch,
            offline=False,
            cache={"lookups": {"synonyms": {"text": "x"}}},
            new_synonyms={"items": ["джерело"], "source": "СУМ-11"},
            existing_synonyms={},
        )


def test_cites_soviet_dictionary_detects_label_variants() -> None:
    from scripts.lexicon.source_attribution import cites_soviet_dictionary

    assert cites_soviet_dictionary({"source": "Вікісловник + СУМ-11: протилежне → малий"})
    assert cites_soviet_dictionary({"items": [{"source": "sum11"}]})
    assert cites_soviet_dictionary("SUM 11")
    assert not cites_soviet_dictionary({"source": "СУМ-20: протилежне → малий"})


def test_online_gate_ran_and_rejected_retracts_with_provenance(monkeypatch) -> None:
    existing = {"items": ["джерело", "живець"], "source": "slovnyk.me: WordNet"}
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=False,  # online -> gate ran
        cache={"lookups": {"synonyms": {"text": "x"}}},
        new_synonyms=None,  # ran and rejected everything (auto-translation junk)
        existing_synonyms=existing,
    )
    assert "synonyms" not in entry.get("sections", {})
    assert entry["gate_provenance"]["synonyms"] == GATE_REJECTED


def test_online_gate_partial_retraction_keeps_survivors_marks_rejected(monkeypatch) -> None:
    existing = {"items": ["замок", "джерело", "живець"], "source": "s"}
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=False,
        cache={"lookups": {"synonyms": {"text": "x"}}},
        new_synonyms={"items": ["замок"], "source": "s"},  # dropped 2 junk senses
        existing_synonyms=existing,
    )
    assert entry["sections"]["synonyms"]["items"] == ["замок"]
    assert entry["gate_provenance"]["synonyms"] == GATE_REJECTED


def test_online_gate_confirmed_addition_records_no_provenance(monkeypatch) -> None:
    existing = {"items": ["замок"], "source": "s"}
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=False,
        cache={"lookups": {"synonyms": {"text": "x"}}},
        new_synonyms={"items": ["замок", "шифр"], "source": "s"},
        existing_synonyms=existing,
    )
    assert entry["sections"]["synonyms"]["items"] == ["замок", "шифр"]
    assert "gate_provenance" not in entry  # minimal diff — confirmed outcome is default


def test_offline_with_cached_lookups_counts_as_gate_ran(monkeypatch) -> None:
    # Offline is NOT the signal — a populated cache means the gate consulted its data,
    # so an offline run over cached lemmas still applies authoritative retractions.
    existing = {"items": ["джерело", "живець"], "source": "s"}
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {"synonyms": {"text": "x"}}},  # cache present -> gate ran
        new_synonyms=None,
        existing_synonyms=existing,
    )
    assert "synonyms" not in entry.get("sections", {})
    assert entry["gate_provenance"]["synonyms"] == GATE_REJECTED


def test_offline_partial_cache_without_synonym_slugs_preserves(monkeypatch) -> None:
    # #5077 review finding 1: a cache holding only NON-synonym slugs (the davydov /
    # voloschak warning slugs) must NOT read as "the synonym gate ran". The old
    # bool(lookups) signal retracted a section whose source was never consulted; the
    # per-slug signal now preserves it byte-for-byte and marks skipped-offline.
    existing = {"items": ["джерело", "живець"], "source": "s"}
    baseline = json.loads(json.dumps(existing, ensure_ascii=False))
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {"davydov": {"text": "x"}, "voloschak": {"text": "y"}}},
        new_synonyms=None,  # synonym slugs absent -> recompute yields nothing
        existing_synonyms=existing,
    )
    assert entry["sections"]["synonyms"] == baseline
    assert json.dumps(entry["sections"]["synonyms"], ensure_ascii=False) == json.dumps(baseline, ensure_ascii=False)
    assert entry["gate_provenance"]["synonyms"] == GATE_SKIPPED_OFFLINE


def _run_enrich_entry(monkeypatch, entry, *, offline, cache):
    """Drive enrich_entry with every producer neutralized except the ones a caller
    overrides afterward — the #5077 gate harness for direct-entry assertions."""
    _stub_section_producers(monkeypatch)
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: offline)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: cache)
    monkeypatch.setattr(enrich_manifest_module, "_synonyms_mphdict", lambda *a, **k: None)
    monkeypatch.setattr(
        enrich_manifest_module,
        "mphdict_synonyms_available",
        lambda: not offline or "synonyms" in cache.get("lookups", {}),
    )
    return entry


def _drive_enrich_entry(entry) -> None:
    enrich_manifest_module.enrich_entry(
        entry,
        sqlite3.connect(":memory:"),
        {},
        pointer_synonym_relations=[],
        pointer_antonym_relations=[],
        pointer_homonym_relations=[],
        pointer_paronym_relations=[],
    )


def test_preexisting_provenance_replaced_by_current_run(monkeypatch) -> None:
    # #5077 review finding 4: gate_provenance is a current-run snapshot. A prior
    # 'rejected' from an online run is replaced by this offline run's 'skipped-offline'
    # (not merged, not kept as history) — the shrink gate reads only the current status.
    entry = _run_enrich_entry(
        monkeypatch,
        {
            "lemma": "ключ",
            "pos": "noun",
            "sections": {"synonyms": {"items": ["джерело"], "source": "s"}},
            "gate_provenance": {"synonyms": GATE_REJECTED},
        },
        offline=True,
        cache={"lookups": {}},  # gate did not run
    )
    _drive_enrich_entry(entry)
    assert entry["sections"]["synonyms"]["items"] == ["джерело"]  # preserved
    assert entry["gate_provenance"]["synonyms"] == GATE_SKIPPED_OFFLINE  # replaced, not merged


def test_offline_empty_cache_updates_local_sections(monkeypatch) -> None:
    # #5077 review finding 2: homonyms/antonyms are local db/pointer sections. Offline
    # with an EMPTY slovnyk cache they still update from local data and are never frozen
    # as skipped-offline — only synonyms/idioms are slovnyk-gated.
    entry = _run_enrich_entry(
        monkeypatch,
        {"lemma": "ключ", "pos": "noun", "sections": {"antonyms": {"items": [], "source": "old"}}},
        offline=True,
        cache={"lookups": {}},
    )
    new_antonyms = {"items": ["день"], "source": "Вікісловник"}
    new_homonyms = {"items": [{"word": "ключ", "gloss": "spring"}], "source": "СУМ"}
    monkeypatch.setattr(enrich_manifest_module, "_antonyms_wiktionary", lambda *a, **k: new_antonyms)
    monkeypatch.setattr(enrich_manifest_module, "_merge_antonym_relations", lambda ex, rel: new_antonyms)
    monkeypatch.setattr(enrich_manifest_module, "_merge_homonym_relations", lambda ex, rel: new_homonyms)
    _drive_enrich_entry(entry)
    assert entry["sections"]["antonyms"] == new_antonyms  # updated from local, not preserved
    assert entry["sections"]["homonyms"] == new_homonyms  # added from local
    # Local gates ran (additions) -> no skipped-offline provenance for them.
    assert "gate_provenance" not in entry


def test_pure_preserve_run_serializes_sections_byte_identical(monkeypatch) -> None:
    # #5077 review finding 3: a run that preserves every section must serialize the
    # sections map byte-identical to the baseline — including its ORIGINAL key order,
    # not the recompute's fixed apply order (synonyms, antonyms, ..., idioms).
    baseline_sections = {
        "idioms": {"items": [{"phrase": "p", "definition": "d"}], "source": "s"},
        "synonyms": {"items": ["джерело"], "source": "s"},
    }
    baseline_bytes = json.dumps(baseline_sections, ensure_ascii=False)
    entry = _run_enrich_entry(
        monkeypatch,
        {"lemma": "ключ", "pos": "noun", "sections": json.loads(baseline_bytes)},
        offline=True,
        cache={"lookups": {}},  # gate did not run -> synonyms + idioms both preserved
    )
    _drive_enrich_entry(entry)
    assert list(entry["sections"]) == ["idioms", "synonyms"]  # baseline order, not apply order
    assert json.dumps(entry["sections"], ensure_ascii=False) == baseline_bytes


def test_offline_gate_did_not_run_records_skipped_even_without_loss(monkeypatch) -> None:
    # #5077 review finding 4: skipped-offline is recorded WHENEVER the gate did not run,
    # not only when items would be lost. Mirrors a mixed section (e.g. idioms) whose local
    # source grows the section offline while its slovnyk source stayed unconsulted.
    existing = {"items": ["джерело"], "source": "s"}
    entry = _run_synonyms_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {}},  # gate did not run
        new_synonyms={"items": ["джерело", "живець"], "source": "s"},  # grew, no confirmed loss
        existing_synonyms=existing,
    )
    assert entry["sections"]["synonyms"]["items"] == ["джерело", "живець"]  # took new (no loss)
    assert entry["gate_provenance"]["synonyms"] == GATE_SKIPPED_OFFLINE  # still recorded


# --- #5121 antonym pointer-annotation carry-over ---------------------------------------


def _run_antonym_annotation_gate(monkeypatch, *, offline, cache, new_antonyms, baseline):
    """Drive enrich_entry with a controllable local-compute antonym section over a
    published baseline, exercising the #5121 annotation carry-over in isolation."""
    entry = _run_enrich_entry(
        monkeypatch,
        {"lemma": "великий", "pos": "adj", "sections": {"antonyms": baseline}},
        offline=offline,
        cache=cache,
    )
    monkeypatch.setattr(enrich_manifest_module, "_antonyms_wiktionary", lambda *a, **k: new_antonyms)
    monkeypatch.setattr(enrich_manifest_module, "_merge_antonym_relations", lambda ex, rel: new_antonyms)
    _drive_enrich_entry(entry)
    return entry


def test_offline_cold_cache_carries_antonym_annotations_from_baseline(monkeypatch) -> None:
    # #5121 (a): offline + cold cache. The СУМ-20/ВТС pointer annotation source could not
    # be consulted (no newsum/vts slug), so item MEMBERSHIP is exactly what local sources
    # computed, but the published annotation pointers are carried forward per-item instead
    # of silently degrading to the bare Вікісловник label.
    new_antonyms = {
        "items": ["малий"],  # local (Вікісловник) compute — no annotation offline
        "source": "Вікісловник: explicit antonym list",
        "source_urls": ["https://example.invalid/wiktionary/velykyi"],
    }
    baseline = {
        "items": ["малий"],
        "source": "Вікісловник: explicit antonym list + СУМ-20: протилежне → малий",
        "source_urls": [
            "https://example.invalid/wiktionary/velykyi",
            "https://example.invalid/sum20/velykyi",
        ],
    }
    entry = _run_antonym_annotation_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {}},  # no newsum/vts -> annotation source not consultable
        new_antonyms=new_antonyms,
        baseline=baseline,
    )
    section = entry["sections"]["antonyms"]
    assert section["items"] == ["малий"]  # membership identical to local compute
    assert section["source"] == ("Вікісловник: explicit antonym list + СУМ-20: протилежне → малий")
    assert section["source_urls"] == [
        "https://example.invalid/wiktionary/velykyi",
        "https://example.invalid/sum20/velykyi",
    ]
    assert entry["gate_provenance"]["antonyms_annotations"] == GATE_ANNOTATIONS_CARRIED
    assert "antonyms" not in entry["gate_provenance"]  # membership gate: confirmed, unrecorded


def test_cache_present_fresh_antonym_annotations_win_no_carry(monkeypatch) -> None:
    # #5121 (b): the annotation source WAS consultable (newsum cached), so the fresh
    # recompute is authoritative — a stale baseline annotation is NOT merged back in and
    # no carry-over provenance is recorded.
    new_antonyms = {
        "items": ["малий"],
        "source": "Вікісловник: explicit antonym list + СУМ-20: протилежне → малий",
        "source_urls": [
            "https://example.invalid/wiktionary/velykyi",
            "https://example.invalid/sum20/velykyi",
        ],
    }
    baseline = {
        "items": ["малий"],
        "source": "Вікісловник: explicit antonym list + ВТС: прот. → малий",  # stale
        "source_urls": [
            "https://example.invalid/wiktionary/velykyi",
            "https://example.invalid/vts/velykyi",  # stale — must NOT be carried
        ],
    }
    entry = _run_antonym_annotation_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {"newsum": {"text": "x"}}},  # annotation gate ran
        new_antonyms=new_antonyms,
        baseline=baseline,
    )
    assert entry["sections"]["antonyms"] == new_antonyms  # fresh wins, verbatim
    assert "https://example.invalid/vts/velykyi" not in entry["sections"]["antonyms"]["source_urls"]
    assert "antonyms_annotations" not in entry.get("gate_provenance", {})


def test_offline_carry_over_skips_items_absent_from_baseline(monkeypatch) -> None:
    # #5121 (c): a local item that never existed in the baseline gains NO phantom
    # annotation — only items matched by canonical term inherit their baseline pointers.
    new_antonyms = {
        "items": ["малий", "крихітний"],  # крихітний is fresh local membership
        "source": "Вікісловник: explicit antonym list",
        "source_urls": ["https://example.invalid/wiktionary/velykyi"],
    }
    baseline = {
        "items": ["малий"],  # крихітний absent from baseline
        "source": "Вікісловник: explicit antonym list + СУМ-20: протилежне → малий",
        "source_urls": [
            "https://example.invalid/wiktionary/velykyi",
            "https://example.invalid/sum20/velykyi",
        ],
    }
    entry = _run_antonym_annotation_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {}},
        new_antonyms=new_antonyms,
        baseline=baseline,
    )
    section = entry["sections"]["antonyms"]
    assert section["items"] == ["малий", "крихітний"]  # membership untouched
    # only малий's pointer is carried; крихітний gets no phantom annotation segment
    assert section["source"] == ("Вікісловник: explicit antonym list + СУМ-20: протилежне → малий")
    assert "крихітний" not in section["source"]
    assert entry["gate_provenance"]["antonyms_annotations"] == GATE_ANNOTATIONS_CARRIED


def test_offline_carry_over_matches_across_apostrophe_style(monkeypatch) -> None:
    # #5121 (d) / #5128 finding 1: a baseline pointer segment whose term uses a curly
    # apostrophe (бабу’ся) must still carry onto a present member stored with a straight
    # apostrophe (бабу'ся). Both sides normalize through the shared canonical key, so
    # apostrophe style never splits one member into two keys and silently drops the pointer.
    new_antonyms = {
        "items": ["бабу'ся"],  # straight-apostrophe stored form (local membership)
        "source": "Вікісловник: explicit antonym list",
        "source_urls": ["https://example.invalid/wiktionary/didus"],
    }
    baseline = {
        "items": ["бабу’ся"],  # curly-apostrophe baseline form
        "source": "Вікісловник: explicit antonym list + СУМ-20: протилежне → бабу’ся",
        "source_urls": [
            "https://example.invalid/wiktionary/didus",
            "https://example.invalid/sum20/didus",
        ],
    }
    entry = _run_antonym_annotation_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {}},  # annotation source not consultable -> carry path
        new_antonyms=new_antonyms,
        baseline=baseline,
    )
    section = entry["sections"]["antonyms"]
    assert section["items"] == ["бабу'ся"]  # membership untouched
    assert section["source"] == ("Вікісловник: explicit antonym list + СУМ-20: протилежне → бабу’ся")
    assert section["source_urls"] == [
        "https://example.invalid/wiktionary/didus",
        "https://example.invalid/sum20/didus",
    ]
    assert entry["gate_provenance"]["antonyms_annotations"] == GATE_ANNOTATIONS_CARRIED


def test_offline_carry_over_matches_across_stress_marks(monkeypatch) -> None:
    # #5121 (e) / #5128 finding 1: a baseline pointer segment whose term carries a stress
    # mark (мали́й) must still carry onto the present bare member (малий). Stress-stripping
    # in the shared canonical key keeps both on the same key.
    new_antonyms = {
        "items": ["малий"],  # bare stored form (local membership)
        "source": "Вікісловник: explicit antonym list",
        "source_urls": ["https://example.invalid/wiktionary/velykyi"],
    }
    baseline = {
        "items": ["малий"],
        "source": "Вікісловник: explicit antonym list + СУМ-20: протилежне → мали́й",
        "source_urls": [
            "https://example.invalid/wiktionary/velykyi",
            "https://example.invalid/sum20/velykyi",
        ],
    }
    entry = _run_antonym_annotation_gate(
        monkeypatch,
        offline=True,
        cache={"lookups": {}},
        new_antonyms=new_antonyms,
        baseline=baseline,
    )
    section = entry["sections"]["antonyms"]
    assert section["items"] == ["малий"]
    assert section["source"] == ("Вікісловник: explicit antonym list + СУМ-20: протилежне → мали́й")
    assert entry["gate_provenance"]["antonyms_annotations"] == GATE_ANNOTATIONS_CARRIED


def test_parse_phraseology_items_splits_multi_idiom_article() -> None:
    from scripts.lexicon.enrich_manifest import _parse_phraseology_items

    text = (
        "свіжий виво́дити / ви́вести на чи́сту во́ду кого. Викривати непорядність. "
        "сві́же о́ко. Той, хто бачить когось уперше. "
        "сві́жим о́ком, зі сл. гля́нути. Не так, як раніше."
    )
    items = _parse_phraseology_items(text, "свіжий")
    phrases = [item["phrase"] for item in items]
    assert any("чи́сту во́ду" in p or "чисту воду" in p for p in phrases)
    assert any("о́ко" in p for p in phrases)
    assert len(items) >= 2


def test_synonyms_slovnyk_sense_groups_parse_nested_senses() -> None:
    from scripts.lexicon.enrich_manifest import _synonyms_slovnyk_sense_groups

    cache = {
        "lookups": {
            "synonyms": {
                "dictionary_slug": "synonyms",
                "word": "свіжий",
                "source_url": "https://slovnyk.me/dict/synonyms/свіжий",
                "text": (
                    "БАДЬО́РИЙ (сповнений енергії, сили), БАДЬОРИ́СТИЙ рідше, СВІ́ЖИЙ, "
                    "ЕНЕРГІ́ЙНИЙ підсил. Голова ніколи не болить (М. Коцюбинський). "
                    "НОВИ́Й (який щойно з'явився), ОСТА́ННІЙ, СВІ́ЖИЙ підсил. Нові дані. "
                    "СВІ́ЖИЙ (про хліб), ГАРЯ́ЧИЙ, ТЕ́ПЛИЙ, М'ЯКИ́Й. Ще теплі пиріжки."
                ),
            }
        }
    }
    block = _synonyms_slovnyk_sense_groups("свіжий", cache)
    assert block is not None
    assert "бадьорий" in [x.casefold() for x in block["items"]]
    assert "гарячий" in [x.casefold() for x in block["items"]]
    assert len(block.get("synsets") or []) >= 2


def test_sense_honesty_tags_mark_truncated_and_ai_minimum() -> None:
    """#6437 PR2: enrich honesty tags label thin/truncated senses explicitly."""
    from scripts.lexicon.enrich_manifest import (
        SENSE_COMPLETENESS_DRAFT,
        SENSE_COMPLETENESS_TRUNCATED,
        SENSE_SOURCE_AI_MINIMUM,
        apply_sense_honesty_tags,
        truncate_with_honesty,
    )

    clipped, truncated = truncate_with_honesty("a" * 50 + " " + "b" * 50, 40)
    assert truncated is True
    assert clipped.endswith("…")
    tagged = apply_sense_honesty_tags(
        {"id": "sense-1", "learner_en": ["stub"]},
        truncated=True,
    )
    assert tagged["completeness"] == SENSE_COMPLETENESS_TRUNCATED

    ai_tagged = apply_sense_honesty_tags(
        {"id": "sense-2", "learner_en": ["stub"]},
        ai_minimum=True,
    )
    assert ai_tagged["source"] == SENSE_SOURCE_AI_MINIMUM
    assert ai_tagged["completeness"] == SENSE_COMPLETENESS_DRAFT

    intact, was_cut = truncate_with_honesty("short gloss", 40)
    assert was_cut is False
    assert intact == "short gloss"


def test_apply_sense_honesty_tags_preserves_dictionary_backed_source() -> None:
    """#6437: ai_minimum must not overwrite sourced dictionary provenance."""
    from scripts.lexicon.enrich_manifest import (
        SENSE_COMPLETENESS_DRAFT,
        SENSE_SOURCE_AI_MINIMUM,
        SENSE_SOURCE_SOURCED,
        apply_sense_honesty_tags,
    )

    for sourced in sorted(SENSE_SOURCE_SOURCED):
        tagged = apply_sense_honesty_tags(
            {
                "id": f"sense-{sourced}",
                "learner_en": ["stub"],
                "source": sourced,
            },
            ai_minimum=True,
        )
        assert tagged["source"] == sourced, (
            f"ai_minimum must not clobber dictionary-backed source={sourced!r}; got {tagged['source']!r}"
        )
        assert tagged["completeness"] == SENSE_COMPLETENESS_DRAFT

    unset_source = apply_sense_honesty_tags(
        {"id": "sense-unset", "learner_en": ["stub"]},
        ai_minimum=True,
    )
    assert unset_source["source"] == SENSE_SOURCE_AI_MINIMUM
    assert unset_source["completeness"] == SENSE_COMPLETENESS_DRAFT


def test_apply_manifest_sense_honesty_caps_annotation_and_stamps_truncated() -> None:
    """#6437 PR3: enrich emit path hard-caps an oversized annotation honestly."""
    from scripts.lexicon.enrich_manifest import (
        _SENSE_HONESTY_CAP,
        SENSE_COMPLETENESS_TRUNCATED,
        apply_manifest_sense_honesty,
    )

    long_note = "a" * (_SENSE_HONESTY_CAP + 50)
    entry = {
        "lemma": "брак",
        "senses": [
            {
                "id": "brak_defect",
                "learner_uk": "недолік",
                "learner_en": ["defect"],
                "grammar_notes": long_note,
                "source": "sum20_vetted",
            }
        ],
    }
    apply_manifest_sense_honesty(entry)
    sense = entry["senses"][0]
    assert len(sense["grammar_notes"]) <= _SENSE_HONESTY_CAP
    assert sense["grammar_notes"].endswith("…")
    assert sense["completeness"] == SENSE_COMPLETENESS_TRUNCATED
    # A dictionary-backed source survives truncation honesty (#6506 guard).
    assert sense["source"] == "sum20_vetted"
    # uk_source_def and the drill content itself are never touched.
    assert sense["learner_uk"] == "недолік"
    assert sense["learner_en"] == ["defect"]


def test_apply_manifest_sense_honesty_labels_unsourced_sense_ai_minimum() -> None:
    """#6437 PR3: a sense with no recorded provenance is honestly ai_minimum."""
    from scripts.lexicon.enrich_manifest import (
        SENSE_COMPLETENESS_DRAFT,
        SENSE_SOURCE_AI_MINIMUM,
        apply_manifest_sense_honesty,
    )

    entry = {
        "lemma": "брак",
        "senses": [{"id": "brak_defect", "learner_en": ["defect"]}],
    }
    apply_manifest_sense_honesty(entry)
    sense = entry["senses"][0]
    assert sense["source"] == SENSE_SOURCE_AI_MINIMUM
    assert sense["completeness"] == SENSE_COMPLETENESS_DRAFT


def test_apply_manifest_sense_honesty_skips_entries_without_senses() -> None:
    """#6437 PR3: most of the manifest predates the schema — leave it untouched."""
    from scripts.lexicon.enrich_manifest import apply_manifest_sense_honesty

    entry = {"lemma": "брак", "gloss": "вада"}
    apply_manifest_sense_honesty(entry)
    assert "senses" not in entry


def test_definition_body_keeps_full_dictionary_article_by_default() -> None:
    """#6437: multi-sense dictionary articles must not hard-cap mid-definition."""
    from scripts.lexicon.enrich_manifest import _definition_body, _truncate_text

    long_article = (
        "1》 Sense one about quality. "
        "2》 Sense two about cleanliness. "
        "3》 Sense three about air. "
        "4》 Sense four about cool weather. "
        "5》 Sense five about colour. "
        "6》 Sense six about appearance and youth. "
        "7》 Sense seven that would have been cut by a 900-char cap. "
        "8》 Phraseological tail."
    )
    # Pad so the full article exceeds the old 900 default.
    long_article = long_article + (" extra " * 120)
    assert len(long_article) > 900
    body = _definition_body(long_article)
    assert body == " ".join(long_article.split())
    assert not body.endswith("…")
    assert "Sense seven" in body
    assert "Phraseological tail" in body

    # Explicit limit still truncates, preferring a sense boundary when possible.
    clipped = _truncate_text(long_article, 200)
    assert clipped.endswith("…")
    assert "1》" in clipped


def test_literary_excerpt_prefers_nearby_sentence_boundaries() -> None:
    from scripts.lexicon.enrich_manifest import _literary_excerpt

    text = (
        "Передісторія дуже довга і не потрібна тут. "
        "На місці, де згоріла потвора, зійшлися голови міста й поклали квіти "
        "на свіжий моріжок у парку, виголосивши промову. "
        "Післямова також зайва для цього уривка."
    )
    excerpt = _literary_excerpt(text, "свіжий", radius=40)
    assert "свіжий" in excerpt.casefold() or "свіжий" in excerpt
    # Should not start mid-word without ellipsis marker when expanded.
    assert "моріжок" in excerpt


def test_literary_excerpt_uses_full_short_chunk_without_mid_word_cuts() -> None:
    from scripts.lexicon.enrich_manifest import _literary_excerpt

    full = (
        "Тільки що ліпше людям велося, то менше кожен відчував задоволення. "
        "А коли відбудували останню руїну, що залишилася з доби панування дракона, "
        "то на тому місці, де згоріла потвора, зійшлися найедукованіші голови міста й, "
        "поклавши квіти на свіжий моріжок у щойно впорядкованому парку, виголосили на честь "
        "дракона промову, в якій докладно насвітлювалося, що в особі страховиська відійшов "
        "у небуття єдиний гідний подиву світоч людства."
    )
    excerpt = _literary_excerpt(full, "свіжий")
    assert excerpt.startswith("Тільки")
    assert excerpt.endswith("людства.")
    assert "…оволення" not in excerpt
    assert "світоч л…" not in excerpt
    assert "свіжий" in excerpt


def test_etymology_rejects_mid_cut_esum_stubs() -> None:
    from scripts.lexicon.enrich_manifest import _etymology_text_is_displayable

    assert not _etymology_text_is_displayable("свіжий, свіжаік «новачок; свіжа во-")
    assert _etymology_text_is_displayable("From Proto-Slavic *svěžь.")


def test_resolve_primary_checkout_matches_git_common_dir() -> None:
    """enrich_manifest's primary-checkout fallback is portable, not hardcoded (#6571).

    _resolve_primary_checkout must agree with resolve_main_root and, when set,
    point at a directory owning the shared ``.git`` store. The source must not
    embed a /Users/... operator path (the runtime value legitimately reflects
    wherever this checkout lives)."""
    from lu_machinery.guardrails.worktree_containment import (
        NotAGitRepositoryError,
        resolve_main_root,
    )

    resolved = enrich_manifest_module._resolve_primary_checkout()
    try:
        expected = resolve_main_root(enrich_manifest_module.ROOT)
    except NotAGitRepositoryError:
        assert resolved is None
        return
    assert resolved == expected
    assert (resolved / ".git").is_dir()
    # Portability is a source-code property: the module must resolve the
    # primary checkout dynamically rather than embed an operator's absolute path.
    src = Path(enrich_manifest_module.__file__).read_text(encoding="utf-8")
    assert_no_checkout_paths(src)


def test_morphology_filters_russian_infinitive_tsya_form(monkeypatch) -> None:
    """Fix #6735: Atlas entry подаватися must not list Russian infinitive подаваться as a short form.

    Ukrainian short infinitive is подаватись (one с). Fixture mirrors VESUM tags:
    подаватись → verb:rev:imperf:inf; подаваться → verb:rev:imperf:inf:short.
    Monkeypatch verify_lemma like sibling _morphology tests — data/vesum.db is
    gitignored and absent in CI.
    """
    rows = [
        {"word_form": "подаватися", "tags": "verb:rev:imperf:inf", "pos": "verb"},
        {"word_form": "подаватись", "tags": "verb:rev:imperf:inf", "pos": "verb"},
        {"word_form": "подаваться", "tags": "verb:rev:imperf:inf:short", "pos": "verb"},
        {"word_form": "подавався", "tags": "verb:rev:imperf:past:m", "pos": "verb"},
        {"word_form": "подавалась", "tags": "verb:rev:imperf:past:f", "pos": "verb"},
        {"word_form": "подавалось", "tags": "verb:rev:imperf:past:n", "pos": "verb"},
        {"word_form": "подавались", "tags": "verb:rev:imperf:past:p", "pos": "verb"},
    ]
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: rows)
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    morphology = _morphology("подаватися")
    assert morphology is not None

    # Paradigm infinitive must include Ukrainian full (подаватися) and short (подаватись) forms
    paradigm = morphology.get("paradigm", {})
    assert paradigm.get("kind") == "verb"
    assert paradigm.get("infinitive") == "подаватися / подаватись"

    modern_forms = {row["form"] for row in morphology["forms"]}
    assert "подаватися" in modern_forms
    assert "подаватись" in modern_forms
    assert "подаваться" not in modern_forms

    # Marked forms must not list Russian подаваться as a short form
    marked_forms = morphology.get("marked_forms", [])
    marked_form_words = {row["form"] for row in marked_forms}
    assert "подаваться" not in marked_form_words


def test_wikidata_translation_heldout_table(monkeypatch) -> None:
    """Validate all held-out lemmas from the Wikidata translation spec (#4387)."""
    mock_data: dict[str, list[dict[str, Any]]] = {
        "школа": [
            {
                "id": "Q3914",
                "labels": {"uk": {"value": "школа"}, "en": {"value": "school"}},
                "descriptions": {
                    "uk": {"value": "заклад освіти"},
                    "en": {"value": "institution for the education of students by teachers"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q122754124"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Школа"}},
            },
            {
                "id": "Q48041007",
                "labels": {"uk": {"value": "Школа"}, "en": {"value": "School"}},
                "descriptions": {
                    "uk": {"value": "український телесеріал"},
                    "en": {"value": "Ukrainian drama television series"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q5398426"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Школа (телесеріал, 2018)"}},
            },
            {
                "id": "Q269770",
                "labels": {"uk": {"value": "школа-інтернат"}, "en": {"value": "boarding school"}},
                "descriptions": {"uk": {"value": "школа-інтернат"}, "en": {"value": "boarding school"}},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Школа-інтернат"}},
            },
            {
                "id": "Q18280338",
                "labels": {"uk": {"value": "Школа"}, "en": {"value": "The School"}},
                "descriptions": {
                    "uk": {"value": "повість Аркадія Гайдара"},
                    "en": {"value": "novella by Arkady Gaidar"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q7725634"}}}}]},
                "sitelinks": {},
            },
            {
                "id": "Q273593",
                "labels": {
                    "uk": {"value": "Національна вища школа красних мистецтв"},
                    "en": {"value": "Beaux-Arts de Paris"},
                },
                "descriptions": {},
                "claims": {},
                "sitelinks": {},
            },
        ],
        "ампір": [
            {
                "id": "Q191105",
                "labels": {"uk": {"value": "ампір"}, "en": {"value": "Empire style"}},
                "descriptions": {
                    "uk": {"value": "архітектурний стиль"},
                    "en": {"value": "19th-century art movement and style of architecture and interior design"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q32880"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Ампір"}},
            },
            {
                "id": "Q97159881",
                "labels": {"uk": {"value": "Ампір"}, "en": {"value": "Cinema Theatre Ampir"}},
                "descriptions": {},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q96083918"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Ампір (кінотеатр)"}},
            },
            {
                "id": "Q3796845",
                "labels": {"uk": {"value": "Ампір (фільм)"}, "en": {"value": "Empire"}},
                "descriptions": {"uk": {"value": "фільм 1986 року"}, "en": {"value": "1986 film by Alexander Sokurov"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q11424"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Ампір (фільм)"}},
            },
            {
                "id": "Q51449846",
                "labels": {"en": {"value": "Empire V"}},
                "descriptions": {"en": {"value": "2021 film directed by Victor Ginzburg"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q11424"}}}}]},
                "sitelinks": {},
            },
            {
                "id": "Q4064507",
                "labels": {"uk": {"value": "Ампір (значення)"}},
                "descriptions": {
                    "uk": {"value": "сторінка значень у проєкті Вікімедіа"},
                    "en": {"value": "Wikimedia disambiguation page"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q4167410"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Ампір (значення)"}},
            },
        ],
        "аптечний": [
            {
                "id": "Q620576",
                "labels": {"uk": {"value": "Аптечний сцинк"}, "en": {"value": "Scincus scincus"}},
                "descriptions": {"uk": {"value": "вид плазунів"}, "en": {"value": "species of reptile"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q16521"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Аптечний сцинк"}},
            },
            {
                "id": "Q1261193",
                "labels": {"uk": {"value": "Аптечний ковбой (фільм)"}, "en": {"value": "Drugstore Cowboy"}},
                "descriptions": {"uk": {"value": "фільм 1989 року"}, "en": {"value": "1989 film by Gus Van Sant"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q11424"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Аптечний ковбой (фільм)"}},
            },
            {
                "id": "Q1780285",
                "labels": {"uk": {"value": "Аптечний робот"}, "en": {"value": "pharmacy robot"}},
                "descriptions": {"en": {"value": "order picking machine to be used in pharmacies"}},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Аптечний робот"}},
            },
            {
                "id": "Q131982795",
                "labels": {"uk": {"value": "Аптечний провулок"}},
                "descriptions": {"en": {"value": "street in Donetsk"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q79007"}}}}]},
                "sitelinks": {},
            },
        ],
        "берегиня": [
            {
                "id": "Q2622635",
                "labels": {"uk": {"value": "Берегиня"}, "en": {"value": "Berehynia"}},
                "descriptions": {
                    "uk": {"value": "істота слов'янської міфології"},
                    "en": {"value": "Slavic water spirit"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q55138169"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Берегиня"}},
            },
            {
                "id": "Q4039798",
                "labels": {"uk": {"value": "Берегиня"}, "en": {"value": "Berehynia"}},
                "descriptions": {
                    "uk": {"value": "зоря в сузір'ї Персея"},
                    "en": {"value": "G-type main-sequence star in Perseus"},
                },
                "claims": {
                    "P31": [
                        {"mainsnak": {"datavalue": {"value": {"id": "Q523"}}}},
                        {"mainsnak": {"datavalue": {"value": {"id": "Q67206785"}}}},
                    ]
                },
                "sitelinks": {"ukwiki": {"title": "Берегиня (зоря)"}},
            },
            {
                "id": "Q12110232",
                "labels": {
                    "uk": {"value": "Київський академічний театр українського фольклору «Берегиня»"},
                    "en": {"value": "Kyiv Academic Theatre of Ukrainian Folklore"},
                },
                "descriptions": {},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Київський академічний театр українського фольклору «Берегиня»"}},
            },
            {
                "id": "Q18600282",
                "labels": {"uk": {"value": "Берегиня"}, "en": {"value": '"Bereginya" craft centre'}},
                "descriptions": {"uk": {"value": "центр народних ремесел"}, "en": {"value": "in Russia"}},
                "claims": {},
                "sitelinks": {},
            },
            {
                "id": "Q16692570",
                "labels": {"uk": {"value": "Берегиня"}},
                "descriptions": {"uk": {"value": "Чернігівська взуттєва фабрика"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q4830453"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Берегиня (фабрика)"}},
            },
        ],
        "індус": [
            {
                "id": "Q10090",
                "labels": {"uk": {"value": "індус"}, "en": {"value": "Hindu"}},
                "descriptions": {"uk": {"value": "послідовник індуїзму"}, "en": {"value": "adherents of Hinduism"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q41710"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Індус"}},
            },
            {
                "id": "Q8148",
                "labels": {"uk": {"value": "Інд"}, "en": {"value": "Indus River"}},
                "descriptions": {"uk": {"value": "річка в Азії"}, "en": {"value": "river in Asia"}},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Інд"}},
            },
            {
                "id": "Q932586",
                "labels": {"uk": {"value": "Індіанець"}, "en": {"value": "Indus"}},
                "descriptions": {
                    "uk": {"value": "сузір'я"},
                    "en": {"value": "constellation in the southern celestial hemisphere"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q8928"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Індіанець (сузір'я)"}},
            },
        ],
        "безмежжя": [],
        "істотно": [],
    }

    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: mock_data.get(lemma, []),
    )

    # 1. школа -> school (exact UK-label match, TV series & novella noise filtered)
    res_shkola = enrich_manifest_module._wikidata_translation("школа")
    assert res_shkola is not None
    assert res_shkola["en"] == ["school"]
    assert res_shkola["source"] == WIKIDATA_LABEL
    assert res_shkola["source_url"] == "https://www.wikidata.org/wiki/Q3914"

    # 2. ампір -> Empire style
    res_ampir = enrich_manifest_module._wikidata_translation("ампір")
    assert res_ampir is not None
    assert res_ampir["en"] == ["Empire style"]
    assert res_ampir["source"] == WIKIDATA_LABEL
    assert res_ampir["source_url"] == "https://www.wikidata.org/wiki/Q191105"

    # 3. аптечний -> None (all hits fail UK-label / sitelink exact match)
    assert enrich_manifest_module._wikidata_translation("аптечний") is None

    # 4. берегиня -> Berehynia (theonym exception with P31 Q55138169 and exact ukwiki sitelink; star/theatre/craft centre/factory filtered)
    res_berehynia = enrich_manifest_module._wikidata_translation("берегиня")
    assert res_berehynia is not None
    assert res_berehynia["en"] == ["Berehynia"]
    assert res_berehynia["source"] == WIKIDATA_LABEL
    assert res_berehynia["source_url"] == "https://www.wikidata.org/wiki/Q2622635"

    # 5. індус -> Hindu (Indus river/constellation filtered)
    res_indus = enrich_manifest_module._wikidata_translation("індус")
    assert res_indus is not None
    assert res_indus["en"] == ["Hindu"]
    assert res_indus["source"] == WIKIDATA_LABEL
    assert res_indus["source_url"] == "https://www.wikidata.org/wiki/Q10090"

    # 6. безмежжя -> None (empty search)
    assert enrich_manifest_module._wikidata_translation("безмежжя") is None

    # 7. істотно -> None (empty search)
    assert enrich_manifest_module._wikidata_translation("істотно") is None


def test_wikidata_translation_ambiguous_returns_none(monkeypatch) -> None:
    """When Wikidata yields 2+ distinct English labels for a variant, return None."""
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q1",
                "labels": {"uk": {"value": "термін"}, "en": {"value": "term"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Термін"}},
            },
            {
                "id": "Q2",
                "labels": {"uk": {"value": "термін"}, "en": {"value": "deadline"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Термін"}},
            },
        ],
    )
    assert enrich_manifest_module._wikidata_translation("термін") is None


def test_wikidata_translation_binomial_rejected(monkeypatch) -> None:
    """Scientific binomials and taxon items are rejected."""
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q100",
                "labels": {"uk": {"value": "лисиця"}, "en": {"value": "Vulpes vulpes"}},
                "descriptions": {"uk": {"value": "вид ссавців"}, "en": {"value": "species of mammal"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q16521"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Лисиця"}},
            }
        ],
    )
    assert enrich_manifest_module._wikidata_translation("лисиця") is None


def test_wikidata_translation_transliteration_rejected(monkeypatch) -> None:
    """Transliterations of the Ukrainian lemma are rejected."""
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q200",
                "labels": {"uk": {"value": "кобзар"}, "en": {"value": "Kobzar"}},
                "descriptions": {"uk": {"value": "виконавець"}, "en": {"value": "bard"}},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Кобзар"}},
            }
        ],
    )
    assert enrich_manifest_module._wikidata_translation("кобзар") is None


def test_wikidata_translation_noise_entity_rejected(monkeypatch) -> None:
    """Film, television, song, and star items are rejected."""
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q300",
                "labels": {"uk": {"value": "тіні"}, "en": {"value": "Shadows"}},
                "descriptions": {"uk": {"value": "фільм"}, "en": {"value": "1959 film"}},
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q11424"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Тіні (фільм)"}},
            }
        ],
    )
    assert enrich_manifest_module._wikidata_translation("тіні") is None


def test_wikidata_translation_sitelink_match_kept(monkeypatch) -> None:
    """An item where ukwiki title equals variant (even if labels.uk differs) is matched."""
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q400",
                "labels": {"en": {"value": "sculpture"}},
                "descriptions": {"en": {"value": "branch of visual arts"}},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Скульптура"}},
            }
        ],
    )
    res = enrich_manifest_module._wikidata_translation("скульптура")
    assert res is not None
    assert res["en"] == ["sculpture"]
    assert res["source"] == WIKIDATA_LABEL
    assert res["source_url"] == "https://www.wikidata.org/wiki/Q400"


@pytest.mark.parametrize("refused_action", [None, "wbsearchentities", "wbgetentities"])
def test_query_wikidata_sends_public_contact(monkeypatch, requests_mock, refused_action) -> None:
    def respond(request, context):
        action = "wbsearchentities" if "action=wbsearchentities&" in request.url else "wbgetentities"
        context.status_code = 403 if action == refused_action else 200
        return {"search": [{"id": "Q1"}]} if action == "wbsearchentities" else {"entities": {"Q1": {"id": "Q1"}}}

    requests_mock.get(requests_mock_lib.ANY, json=respond)
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: False)
    monkeypatch.setattr(enrich_manifest_module, "_polite_wikidata_delay", lambda: None)
    enrich_manifest_module.query_wikidata_uk_en.cache_clear()
    try:
        result = enrich_manifest_module.query_wikidata_uk_en("sample")
    finally:
        enrich_manifest_module.query_wikidata_uk_en.cache_clear()

    assert result == ([] if refused_action else [{"id": "Q1"}])
    expected = [(
        "https://www.wikidata.org/w/api.php?action=wbsearchentities&search=sample&language=uk&type=item&limit=5&format=json&utf8=1",
        "learn-ukrainian-word-atlas/1.0 (noncommercial educational; Wikidata wbsearch/entity per lemma; +https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)",
        "application/json",
        15,
    )]
    if refused_action != "wbsearchentities":
        expected.append((
            "https://www.wikidata.org/w/api.php?action=wbgetentities&ids=Q1&format=json&utf8=1&languages=uk%7Cen&props=labels%7Cdescriptions%7Cclaims%7Csitelinks",
            "learn-ukrainian-word-atlas/1.0 (noncommercial educational; Wikidata wbsearch/entity per lemma; +https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)",
            "application/json",
            15,
        ))
    calls = [(r.url, r.headers["User-Agent"], r.headers["Accept"], r.timeout) for r in requests_mock.request_history]
    assert calls == expected


def test_wikidata_translation_offline_mode(monkeypatch) -> None:
    """When offline mode is active, query_wikidata_uk_en returns empty list without calling network."""
    called = False

    def fake_search(query: str, **kwargs) -> list[dict[str, Any]]:
        nonlocal called
        called = True
        return [{"id": "Q999"}]

    monkeypatch.setattr("scripts.rag.source_query.wikidata_search_entities", fake_search)
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: True)
    enrich_manifest_module.query_wikidata_uk_en.cache_clear()
    res = enrich_manifest_module.query_wikidata_uk_en("тест_offline_unique")
    assert res == []
    assert not called


def test_wikidata_translation_ukwiki_regressions(monkeypatch) -> None:
    """Entities where labels.uk matches but ukwiki is missing or different must return None (#4387).

    Regressions:
    - бакай -> Buckeye (ukwiki missing/different)
    - дюк -> Duke (ukwiki is Герцог)
    - ци -> qi (ukwiki is Ці)
    """
    mock_data: dict[str, list[dict[str, Any]]] = {
        "бакай": [
            {
                "id": "Q12345",
                "labels": {"uk": {"value": "бакай"}, "en": {"value": "Buckeye"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {},
            }
        ],
        "дюк": [
            {
                "id": "Q67890",
                "labels": {"uk": {"value": "дюк"}, "en": {"value": "Duke"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Герцог"}},
            }
        ],
        "ци": [
            {
                "id": "Q11111",
                "labels": {"uk": {"value": "ци"}, "en": {"value": "qi"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Ці"}},
            }
        ],
    }
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: mock_data.get(lemma, []),
    )
    assert enrich_manifest_module._wikidata_translation("бакай") is None
    assert enrich_manifest_module._wikidata_translation("дюк") is None
    assert enrich_manifest_module._wikidata_translation("ци") is None


def test_wikidata_translation_offline_mocks_ukwiki_title_requirement(monkeypatch) -> None:
    """Validate that labels.uk match without ukwiki exact match returns None, while ukwiki exact match fills."""
    # 1. labels.uk exact, ukwiki missing -> None
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q501",
                "labels": {"uk": {"value": "міст"}, "en": {"value": "bridge"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {},
            }
        ],
    )
    assert enrich_manifest_module._wikidata_translation("міст") is None

    # 2. labels.uk exact, ukwiki different title -> None
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q502",
                "labels": {"uk": {"value": "міст"}, "en": {"value": "bridge"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Міст (значення)"}},
            }
        ],
    )
    assert enrich_manifest_module._wikidata_translation("міст") is None

    # 3. ukwiki exact + unique EN label -> fill
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q503",
                "labels": {"uk": {"value": "інший_лейбл"}, "en": {"value": "bridge"}},
                "descriptions": {},
                "claims": {},
                "sitelinks": {"ukwiki": {"title": "Міст"}},
            }
        ],
    )
    res = enrich_manifest_module._wikidata_translation("міст")
    assert res is not None
    assert res["en"] == ["bridge"]
    assert res["source"] == WIKIDATA_LABEL
    assert res["source_url"] == "https://www.wikidata.org/wiki/Q503"


def test_wikidata_translation_theonym_exception(monkeypatch) -> None:
    """Named mythological figures with transliterated English names are kept under the theonym exception."""
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q2622635",
                "labels": {"uk": {"value": "Берегиня"}, "en": {"value": "Berehynia"}},
                "descriptions": {
                    "uk": {"value": "істота слов'янської міфології"},
                    "en": {"value": "Slavic water spirit"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q55138169"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Берегиня"}},
            }
        ],
    )
    res = enrich_manifest_module._wikidata_translation("берегиня")
    assert res is not None
    assert res["en"] == ["Berehynia"]
    assert res["source"] == WIKIDATA_LABEL
    assert res["source_url"] == "https://www.wikidata.org/wiki/Q2622635"


def test_definition_cards_sum20_outranks_dialect_vts(monkeypatch) -> None:
    """When VTS leads with dialect/archaic marker while СУМ-20 has standard modern senses, СУМ-20 is top card."""
    cache = {
        "schema_version": 4,
        "lookups": {
            "vts": {
                "dictionary_slug": "vts",
                "word": "берегиня",
                "text": "БЕРЕГИ́НЯ, і, ж., діал. Русалка.",
            },
            "newsum": {
                "dictionary_slug": "newsum",
                "word": "берегиня",
                "text": (
                    "БЕРЕГИ́НЯ, і, ж. 1. За давньослов'янськими релігійними уявленнями, мати всього живого, "
                    "первісне божество – захисниця людини, богиня родючості, природи та добра; згодом "
                    "уважалася охоронницею дому і родини, подружньої вірності, покровителькою рибалок. "
                    "2. перен. Жінка, яка охороняє, піклується про когось або щось. "
                    "3. заст. Русалка."
                ),
            },
        },
    }
    _canonical_sum20_row(monkeypatch, cache["lookups"]["newsum"]["text"])
    cards = enrich_manifest_module._definition_cards(_conn(), "берегиня", cache=cache)
    assert len(cards) == 2
    assert cards[0]["id"] == "sum20"
    assert cards[1]["id"] == "vts"
    assert "богиня родючості" in cards[0]["definitions"][0]
    assert "Русалка" in cards[1]["definitions"][0]


def test_enrich_entry_berehynia_sum20_goddess_rework(monkeypatch) -> None:
    """Validate full enrichment rework for берегиня: СУМ-20 sense 1 hero gloss, definition cards, Berehynia translation, no rusalka synonym identity."""
    cache = {
        "schema_version": 4,
        "lookups": {
            "newsum": {
                "dictionary_slug": "newsum",
                "dictionary_label": "Словник української мови у 20 томах (СУМ-20)",
                "word": "берегиня",
                "source_url": "https://slovnyk.me/dict/newsum/%D0%B1%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
                "text": (
                    "БЕРЕГИ́НЯ, і, ж. 1. За давньослов'янськими релігійними уявленнями, мати всього живого, "
                    "первісне божество – захисниця людини, богиня родючості, природи та добра; згодом "
                    "уважалася охоронницею дому і родини, подружньої вірності, покровителькою рибалок. "
                    "2. перен. Жінка, яка охороняє, піклується про когось або щось. "
                    "3. заст. Русалка."
                ),
            },
            "vts": {
                "dictionary_slug": "vts",
                "dictionary_label": "Великий тлумачний словник сучасної української мови",
                "word": "берегиня",
                "source_url": "https://slovnyk.me/dict/vts/%D0%B1%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
                "text": "БЕРЕГИ́НЯ, і, ж., діал. Русалка.",
            },
            "synonyms": {
                "dictionary_slug": "synonyms",
                "dictionary_label": "Словник синонімів української мови",
                "word": "берегиня",
                "text": "БЕРЕГИНЯ (русалка) РУСА́ЛКА, НІ́МФА, НАЯ́ДА, МА́ВКА, ВІ́ЛА, УНДИ́НА, СИРЕ́НА.",
            },
            "ukreng": None,
        },
    }
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: cache)
    monkeypatch.setattr(enrich_manifest_module, "_e2u_translation", lambda *a, **k: None)
    monkeypatch.setattr(enrich_manifest_module, "_goroh_translation", lambda *a, **k: None)
    monkeypatch.setattr(
        enrich_manifest_module,
        "query_wikidata_uk_en",
        lambda lemma: [
            {
                "id": "Q2622635",
                "labels": {"uk": {"value": "Берегиня"}, "en": {"value": "Berehynia"}},
                "descriptions": {
                    "uk": {"value": "істота слов'янської міфології"},
                    "en": {"value": "Slavic water spirit"},
                },
                "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q55138169"}}}}]},
                "sitelinks": {"ukwiki": {"title": "Берегиня"}},
            }
        ],
    )
    monkeypatch.setattr(
        enrich_manifest_module,
        "classify_lemma",
        lambda lemma: {
            "classification": "standard",
            "is_russianism": False,
            "russian_shadow": False,
            "calque_warning": None,
            "attestations": [],
        },
    )
    monkeypatch.setattr(
        enrich_manifest_module,
        "_WIKI_REFERENCE_CACHE_DATA",
        {"берегиня": {
            "title": "Берегиня",
            "description": "істота слов'янської міфології",
            "extract": (
                "Береги́ня — істота східнослов’янської міфології, нижчий дух, "
                "споріднений із русалками. Ім'я духа пов'язують з берегами."
            ),
            "url": "https://uk.wikipedia.org/wiki/%D0%91%D0%B5%D1%80%D0%B5%D0%B3%D0%B8%D0%BD%D1%8F",
        }},
    )

    entry = {
        "lemma": "берегиня",
        "url_slug": "берегиня",
        "gloss": "діал. Русалка. Нариси стар. іст. УРСР, 1957, 191",
        "pos": "noun",
    }
    _canonical_sum20_row(monkeypatch, cache["lookups"]["newsum"]["text"])
    conn = _conn()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS literary_texts (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT,
            author TEXT,
            work TEXT,
            title TEXT,
            year INTEGER,
            text TEXT,
            source_url TEXT
        )
        """
    )
    conn.execute(
        """
        INSERT INTO literary_texts(chunk_id, author, work, title, year, text)
        VALUES ('feaa5fa7_c0557', 'Колектив', 'Енциклопедія українознавства', '', 1955,
        'Давні письмові джерела виявляють ці два прошарки, давніший, релігію »прежде Перуна« з культом роду, рожениць, упирів і берегинь, і пізнішу релігію »Перуна-бога«.')
        """
    )

    enrich_manifest_module.enrich_entry(entry, conn, {})

    # 1. Hero gloss replaced by СУМ-20 sense 1 (not Русалка)
    assert entry["gloss"].startswith("За давньослов'янськими релігійними уявленнями, мати всього живого")
    assert "богиня родючості" in entry["gloss"]
    assert not entry["gloss"].startswith("діал.")
    assert not entry["gloss"].startswith("Русалка")

    # 2. Definition cards: СУМ-20 is first card, contains all 3 senses
    cards = entry["enrichment"]["definition_cards"]
    assert len(cards) >= 1
    assert cards[0]["id"] == "sum20"
    sum20_body = cards[0]["definitions"][0]
    assert "1. За давньослов'янськими" in sum20_body
    assert "2. перен. Жінка, яка охороняє" in sum20_body
    assert "3. заст. Русалка" in sum20_body

    # 3. Translation is Berehynia from Wikidata
    assert entry["enrichment"]["translation"]["en"] == ["Berehynia"]

    # 4. Literary attestation uses feaa5fa7_c0557
    assert entry["enrichment"]["literary_attestation"]["chunk_id"] == "feaa5fa7_c0557"

    # 5. Synonyms do not identify her as a water-nymph / rusalka synset
    assert "synonyms" not in entry.get("sections", {})

    # 6. Wikipedia card is refused: live exact-title extract is rusalka-kin (#7379)
    wiki_ref = entry["wiki_reference"]
    assert "wikipedia" not in wiki_ref
    assert "русалк" not in str(wiki_ref).casefold()
    assert "нижчий дух" not in str(wiki_ref)


def test_ulif_authoritative_enrichment_integration(monkeypatch, tmp_path) -> None:
    """Validate authoritative ULIF DictUA enrichment integration for synonyms, antonyms, idioms, and stress."""
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path / "slovnyk-cache")
    monkeypatch.setenv("LEXICON_SLOVNYK_OFFLINE", "1")

    from scripts.lexicon.enrich_manifest import (
        _antonyms_ulif,
        _idioms_ulif,
        _stress_ulif,
        _synonyms_ulif,
        _ulif_has_tables,
    )
    from scripts.lexicon.source_attribution import ULIF_DICTUA_LABEL, ULIF_DICTUA_URL

    conn = _conn()
    # 1. Negative checks: table not yet present
    assert _ulif_has_tables(conn) is False
    assert _synonyms_ulif(conn, "добрий") is None
    assert _stress_ulif(conn, "добрий") is None
    assert _antonyms_ulif(conn, "добрий") is None
    assert _idioms_ulif(conn, "добрий") is None

    # 2. Set up ULIF DictUA tables
    conn.executescript(
        """
        CREATE TABLE ulif_dictua_entries (
            id INTEGER PRIMARY KEY,
            canonical_headword TEXT NOT NULL,
            normalized_query TEXT NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE ulif_dictua_sections (
            id INTEGER PRIMARY KEY,
            entry_id INTEGER NOT NULL REFERENCES ulif_dictua_entries(id),
            kind TEXT NOT NULL,
            source_order INTEGER NOT NULL DEFAULT 0,
            payload_json TEXT NOT NULL
        );
        """
    )
    assert _ulif_has_tables(conn) is True

    # Insert entry for добрий and homonym entry for двір 1
    conn.execute(
        "INSERT INTO ulif_dictua_entries (id, canonical_headword, normalized_query, status) VALUES (?, ?, ?, ?)",
        (1, "до́брий", "добрий", "ok"),
    )
    conn.execute(
        "INSERT INTO ulif_dictua_entries (id, canonical_headword, normalized_query, status) VALUES (?, ?, ?, ?)",
        (2, "дві́р 1", "двір", "ok"),
    )

    # Insert synonym section for добрий
    syn_payload = json.dumps(
        {
            "terms": [{"text": "ХОРО́ШИЙ"}],
            "register_labels": ["розм."],
            "citations": ["Який має позитивні якості."],
        },
        ensure_ascii=False,
    )
    conn.execute(
        "INSERT INTO ulif_dictua_sections (entry_id, kind, source_order, payload_json) VALUES (?, ?, ?, ?)",
        (1, "synonyms", 1, syn_payload),
    )

    # Insert antonym section for добрий
    ant_payload = json.dumps(
        {
            "rows": [
                {
                    "kind": "paired_sense",
                    "left": {"terms": [{"text": "до́брий"}]},
                    "right": {"terms": [{"text": "пога́ний"}]},
                }
            ]
        },
        ensure_ascii=False,
    )
    conn.execute(
        "INSERT INTO ulif_dictua_sections (entry_id, kind, source_order, payload_json) VALUES (?, ?, ?, ?)",
        (1, "antonyms", 1, ant_payload),
    )

    # Insert phraseology section for добрий
    idiom_payload = json.dumps(
        {
            "terms": [{"text": "до́брий ве́чір"}],
            "text": "традиційне вітання",
        },
        ensure_ascii=False,
    )
    conn.execute(
        "INSERT INTO ulif_dictua_sections (entry_id, kind, source_order, payload_json) VALUES (?, ?, ?, ?)",
        (1, "phraseology", 1, idiom_payload),
    )

    # Patch VESUM analyses so candidates pass validation
    _patch_vesum_analyses(monkeypatch, {"добрий": "adj", "хороший": "adj", "поганий": "adj", "двір": "noun"})

    # Test direct unit extractors
    stress_res = _stress_ulif(conn, "добрий")
    assert stress_res == {"form": "до́брий", "source": ULIF_DICTUA_LABEL}

    homonym_stress = _stress_ulif(conn, "двір")
    assert homonym_stress == {"form": "дві́р", "source": ULIF_DICTUA_LABEL}

    syn_res = _synonyms_ulif(conn, "добрий")
    assert syn_res is not None
    assert syn_res["items"] == ["хороший"]
    assert syn_res["source"] == ULIF_DICTUA_LABEL
    assert syn_res["source_urls"] == [ULIF_DICTUA_URL]
    assert syn_res["synsets"][0]["members"][0]["stressed"] == "хоро́ший"
    assert syn_res["synsets"][0]["members"][0]["register"] == "розм."

    ant_res = _antonyms_ulif(conn, "добрий", entry_pos="adj")
    assert ant_res is not None
    assert ant_res["items"] == ["поганий"]
    assert ant_res["source"] == ULIF_DICTUA_LABEL
    assert ant_res["source_urls"] == [ULIF_DICTUA_URL]

    idiom_res = _idioms_ulif(conn, "добрий")
    assert idiom_res is not None
    assert idiom_res["source"] == ULIF_DICTUA_LABEL
    assert idiom_res["source_urls"] == [ULIF_DICTUA_URL]
    assert idiom_res["items"][0]["phrase"] == "до́брий ве́чір"
    assert idiom_res["items"][0]["definition"] == "традиційне вітання"

    # Test full pipeline integration via enrich_entry with hermetic mocks
    cache = {
        "schema_version": 4,
        "lookups": {
            "vts": None,
            "newsum": None,
            "synonyms": None,
            "ukreng": None,
            "frazeolohichnyi": None,
            "antonyms": None,
            "paronyms": None,
        },
    }
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", lambda lemma: cache)

    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", lambda *a, **k: None)
    monkeypatch.setattr(enrich_manifest_module, "_e2u_translation", lambda *a, **k: None)
    monkeypatch.setattr(enrich_manifest_module, "_goroh_translation", lambda *a, **k: None)
    monkeypatch.setattr(
        enrich_manifest_module,
        "classify_lemma",
        lambda lemma: {
            "classification": "standard",
            "is_russianism": False,
            "russian_shadow": False,
            "calque_warning": None,
            "attestations": [],
        },
    )
    monkeypatch.setattr(enrich_manifest_module, "query_wikidata_uk_en", lambda lemma: [])
    monkeypatch.setattr(enrich_manifest_module, "query_wikipedia", lambda title: None)
    monkeypatch.setattr(enrich_manifest_module, "verify_lemma", lambda lemma: [])
    monkeypatch.setattr(enrich_manifest_module, "_stress_display_form", lambda form: "")
    monkeypatch.setattr(enrich_manifest_module, "resolve_paradigm_stress", lambda *args: None)

    entry = {
        "lemma": "добрий",
        "url_slug": "добрий",
        "pos": "adj",
        "gloss": "good",
    }

    assert enrich_manifest_module.enrich_entry(entry, conn, {}) is True

    # Validate sections populated from ULIF with authoritative attribution
    sections = entry.get("sections", {})
    assert "synonyms" in sections
    assert sections["synonyms"]["source"] == ULIF_DICTUA_LABEL
    assert sections["synonyms"]["source_urls"] == [ULIF_DICTUA_URL]
    assert sections["synonyms"]["items"] == ["хороший"]

    assert "antonyms" in sections
    assert sections["antonyms"]["source"] == ULIF_DICTUA_LABEL
    assert sections["antonyms"]["source_urls"] == [ULIF_DICTUA_URL]
    assert sections["antonyms"]["items"] == ["поганий"]

    assert "idioms" in sections
    assert sections["idioms"]["source"] == ULIF_DICTUA_LABEL
    assert sections["idioms"]["source_urls"] == [ULIF_DICTUA_URL]
    assert sections["idioms"]["items"][0]["phrase"] == "до́брий ве́чір"

    # Validate stress populated from ULIF
    enrichment = entry.get("enrichment", {})
    assert "stress" in enrichment
    assert enrichment["stress"]["source"] == ULIF_DICTUA_LABEL
    assert enrichment["stress"]["form"] == "до́брий"


def test_ulif_integration_preserves_shared_cache_and_forbids_network(monkeypatch, tmp_path) -> None:
    shared_cache = tmp_path / "shared-cache"
    shared_cache.mkdir()
    sentinel = shared_cache / "добрий.json"
    sentinel.write_bytes(b'{"sentinel":"preserve shared cache"}\n')
    before = sentinel.read_bytes()
    network_attempts = []

    def forbidden_request(*args, **kwargs):
        network_attempts.append(True)
        raise AssertionError("ULIF integration attempted a network request")

    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", shared_cache)
    monkeypatch.setenv("LEXICON_SLOVNYK_OFFLINE", "0")
    monkeypatch.setattr(enrich_manifest_module.requests.sessions.Session, "request", forbidden_request)
    real_fetch = enrich_manifest_module._fetch_slovnyk_entry
    isolated_tmp = tmp_path / "integration"

    test_ulif_authoritative_enrichment_integration(monkeypatch, isolated_tmp)

    assert sentinel.read_bytes() == before
    assert list(shared_cache.iterdir()) == [sentinel]
    assert enrich_manifest_module.SLOVNYK_CACHE.is_relative_to(isolated_tmp)
    assert enrich_manifest_module._phase1_offline_mode() is True
    # Exercise the real fetch, which the integration test replaces with a stub.
    assert real_fetch("добрий", "добрий", "newsum") is None
    assert network_attempts == []


def test_offline_mode_does_not_poison_slovnyk_cache(monkeypatch, tmp_path) -> None:
    """Validate that offline mode returns None for fetch and skips _cache_store_lookup to prevent cache poisoning (#6142)."""
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: True)

    # 1. _fetch_slovnyk_entry returns None in offline mode without making network requests
    assert enrich_manifest_module._fetch_slovnyk_entry("слово", "слово", "vts") is None

    # 2. _cache_store_lookup does not write to disk when offline
    dummy_cache_file = tmp_path / "слово.json"
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache_path", lambda lemma: dummy_cache_file)
    cache: dict[str, Any] = {"schema_version": 4, "lookups": {}}
    enrich_manifest_module._cache_store_lookup("слово", cache, "vts", None)
    assert not dummy_cache_file.exists()
    assert "vts" not in cache["lookups"]

    # 3. Card builders do not store poison miss into cache dict
    res = enrich_manifest_module._vts_definition_card("слово", cache)
    assert res is None
    assert "vts" not in cache["lookups"]


def test_slovnyk_cache_migrates_v3_preserving_positive_lookups(monkeypatch, tmp_path) -> None:
    """Validate that _slovnyk_cache migrates v3 rows preserving positive lookups and dropping nulls (#6142)."""
    monkeypatch.setattr(enrich_manifest_module, "_phase1_offline_mode", lambda: True)
    dummy_file = tmp_path / "слово.json"
    dummy_file.write_text(
        json.dumps(
            {
                "schema_version": 3,
                "lemma": "слово",
                "lookup_word": "слово",
                "lookups": {
                    "newsum": {"text": "одиниця мови", "word": "слово"},
                    "ukreng": None,
                },
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache_path", lambda lemma: dummy_file)
    cache = enrich_manifest_module._slovnyk_cache("слово")
    assert cache["schema_version"] == 4
    assert "newsum" in cache["lookups"]
    assert cache["lookups"]["newsum"]["text"] == "одиниця мови"
    assert "ukreng" not in cache["lookups"]


def test_usage_notes_cache_only_preserves_fields_and_never_fetches(tmp_path, monkeypatch):
    import copy
    import socket

    def forbidden(*args, **kwargs):
        raise AssertionError("offline apply attempted network or hydration")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", forbidden)
    monkeypatch.setattr(manifest_io, "load_manifest", forbidden)
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    cache = {
        "schema_version": 4,
        "lookup_word": "що",
        "lookups": {
            "davydov": {
                "dictionary_slug": "davydov",
                "word": "що",
                "text": "що " + "Cached essay fixture for extraction and preservation. " * 8,
            }
        },
    }
    cache_path = tmp_path / "що.json"
    cache_path.write_text(json.dumps(cache))
    cache_bytes = cache_path.read_bytes()
    existing = {"items": [{"text": "Existing note", "source": "Existing source"}]}
    manifest = {
        "entries": [
            {
                "lemma": "що",
                "sections": {"idioms": {"items": ["preserved"]}},
                "gate_provenance": {"usage_notes": "skipped-offline", "idioms": "skipped-offline"},
            },
            {"lemma": "що", "sections": {"usage_notes": existing}},
            {"lemma": "missing"},
        ]
    }
    before = copy.deepcopy(manifest)
    assert enrich_manifest_module.apply_cached_usage_notes(manifest) == 1
    assert manifest["entries"][0]["sections"]["usage_notes"]["items"]
    assert manifest["entries"][0]["sections"]["idioms"] == before["entries"][0]["sections"]["idioms"]
    assert manifest["entries"][0]["gate_provenance"] == {"idioms": "skipped-offline"}
    assert manifest["entries"][1:] == before["entries"][1:]
    assert enrich_manifest_module.apply_cached_usage_notes(manifest) == 0
    assert cache_path.read_bytes() == cache_bytes


@pytest.mark.parametrize("override", [{"schema_version": 3}, {"lookup_word": "other"}])
def test_usage_notes_cache_only_rejects_incompatible_cache(tmp_path, monkeypatch, override):
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    cache = {"schema_version": 4, "lookup_word": "що", "lookups": {"davydov": {"text": "Cached fixture. " * 30}}}
    cache.update(override)
    (tmp_path / "що.json").write_text(json.dumps(cache))
    manifest = {"entries": [{"lemma": "що"}]}
    assert enrich_manifest_module.apply_cached_usage_notes(manifest) == 0
    assert manifest == {"entries": [{"lemma": "що"}]}


def test_usage_notes_cache_only_cli_fails_closed_without_local_input(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("offline CLI attempted full enrichment or hydration")

    monkeypatch.setattr(enrich_manifest_module, "MANIFEST", tmp_path / "missing.json")
    monkeypatch.setattr(manifest_io, "load_manifest", forbidden)
    monkeypatch.setattr(enrich_manifest_module, "enrich", forbidden)
    with pytest.raises(FileNotFoundError):
        enrich_manifest_module.main(["--write", "--usage-notes-cache-only"])
    assert not list(tmp_path.iterdir())


def test_usage_notes_cache_only_cli_writes_separate_candidate(tmp_path, monkeypatch):
    import socket

    def forbidden(*args, **kwargs):
        raise AssertionError("offline CLI attempted network")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path / "cache")
    baseline = tmp_path / "baseline.json"
    baseline.write_text('{"entries": [{"lemma": "missing"}]}')
    original = baseline.read_bytes()
    output = tmp_path / "candidate.json"
    monkeypatch.setattr(enrich_manifest_module, "MANIFEST", baseline)
    assert (
        enrich_manifest_module.main(
            [
                "--write",
                "--usage-notes-cache-only",
                "--output",
                str(output),
            ]
        )
        == 0
    )
    assert json.loads(output.read_text()) == json.loads(original)
    assert baseline.read_bytes() == original
    with pytest.raises(SystemExit):
        enrich_manifest_module.main(
            [
                "--write",
                "--usage-notes-cache-only",
                "--output",
                str(baseline),
            ]
        )
    assert baseline.read_bytes() == original


@pytest.fixture
def hub_cache(tmp_path, monkeypatch):
    """Reuse the existing parser fixtures as offline cache input."""
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    cache = {
        "schema_version": 4,
        "lookup_word": "свіжий",
        "lookups": {
            "proverbs": {
                "word": "свіжий",
                "text": "Свіжий, як сироїжка. Має свіжий вигляд.",
                "paragraphs": [
                    {"text": "Свіжий, як сироїжка.", "strong": True},
                    {"text": "Має свіжий вигляд.", "strong": False},
                ],
            },
            "synonyms": {
                "word": "свіжий",
                "text": "СВІ́ЖИЙ (про хліб), ГАРЯ́ЧИЙ, ТЕ́ПЛИЙ, М'ЯКИ́Й.",
            },
            "davydov": {
                "word": "свіжий",
                "text": "свіжий " + "Cached essay fixture for extraction and preservation. " * 8,
            },
        },
    }
    path = tmp_path / "свіжий.json"
    path.write_text(json.dumps(cache), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "section,key,applicator",
    [
        ("proverbs", "items", "apply_cached_proverbs"),
        ("synonyms", "synsets", "apply_cached_synsets"),
    ],
)
def test_cached_hub_layers_populate_preserve_and_clear_gate(hub_cache, monkeypatch, section, key, applicator):
    import copy
    import socket

    def forbidden(*args, **kwargs):
        raise AssertionError("offline applicator attempted fetching or hydration")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", forbidden)
    monkeypatch.setattr(manifest_io, "load_manifest", forbidden)
    existing = {key: [{"preserved": True}]}
    manifest = {
        "entries": [
            {"lemma": "свіжий", "gate_provenance": {section: "skipped-offline", "other": "retained"}},
            {"lemma": "свіжий", "sections": {section: existing}},
            {"lemma": "missing"},
        ]
    }
    before = copy.deepcopy(manifest)
    cache_bytes = hub_cache.read_bytes()
    apply = getattr(enrich_manifest_module, applicator)
    assert apply(manifest) == 1
    block = manifest["entries"][0]["sections"][section]
    assert block[key]
    if section == "proverbs":
        assert block["items"][0]["text"] == "Свіжий, як сироїжка"
    else:
        assert "гарячий" in block["items"]
        assert block["synsets"][0]["members"][0]["lemma"] == "гарячий"
    assert manifest["entries"][0]["gate_provenance"] == {"other": "retained"}
    assert manifest["entries"][1:] == before["entries"][1:]
    assert apply(manifest) == 0
    assert hub_cache.read_bytes() == cache_bytes


@pytest.mark.parametrize("override", [{"schema_version": 3}, {"lookup_word": "other"}])
@pytest.mark.parametrize("applicator", ["apply_cached_proverbs", "apply_cached_synsets"])
def test_cached_hub_layers_reject_incompatible_cache(hub_cache, override, applicator):
    cache = json.loads(hub_cache.read_text())
    cache.update(override)
    hub_cache.write_text(json.dumps(cache))
    manifest = {"entries": [{"lemma": "свіжий"}]}
    assert getattr(enrich_manifest_module, applicator)(manifest) == 0
    assert manifest == {"entries": [{"lemma": "свіжий"}]}


@pytest.mark.parametrize("items", [[], ["existing synonym"]])
def test_cached_synsets_preserve_flat_synonyms(hub_cache, items):
    synonyms = {"items": items, "source": "original", "source_urls": ["original-url"], "extra": True}
    original = dict(synonyms)
    manifest = {"entries": [{"lemma": "свіжий", "sections": {"synonyms": synonyms}}]}
    assert enrich_manifest_module.apply_cached_synsets(manifest) == 1
    assert synonyms["synsets"]
    assert {k: synonyms[k] for k in original} == original


@pytest.mark.parametrize(
    "flag,expected",
    [
        ("--hub-cache-only", {"usage_notes", "proverbs", "synonyms"}),
        ("--proverbs-cache-only", {"proverbs"}),
        ("--synsets-cache-only", {"synonyms"}),
    ],
)
def test_hub_cache_only_cli_writes_offline_candidate(hub_cache, tmp_path, monkeypatch, flag, expected):
    import socket

    def forbidden(*args, **kwargs):
        raise AssertionError("offline CLI attempted network, hydration or full enrichment")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_cache", forbidden)
    monkeypatch.setattr(manifest_io, "load_manifest", forbidden)
    monkeypatch.setattr(enrich_manifest_module, "enrich", forbidden)
    baseline = tmp_path / "baseline.json"
    baseline.write_text('{"entries": [{"lemma": "свіжий"}]}', encoding="utf-8")
    original = baseline.read_bytes()
    monkeypatch.setattr(enrich_manifest_module, "MANIFEST", baseline)
    output = tmp_path / "candidate.json"
    assert enrich_manifest_module.main(["--write", flag, "--output", str(output)]) == 0
    sections = json.loads(output.read_text())["entries"][0]["sections"]
    assert set(sections) == expected
    for section in expected:
        assert sections[section]["synsets" if section == "synonyms" else "items"]
    assert baseline.read_bytes() == original
    with pytest.raises(SystemExit):
        enrich_manifest_module.main([flag, "--output", str(output)])
    with pytest.raises(SystemExit):
        enrich_manifest_module.main(["--write", flag, "--output", str(baseline)])
    assert baseline.read_bytes() == original
    monkeypatch.setattr(enrich_manifest_module, "MANIFEST", tmp_path / "missing.json")
    missing_output = tmp_path / "must-not-exist.json"
    with pytest.raises(FileNotFoundError):
        enrich_manifest_module.main(["--write", flag, "--output", str(missing_output)])
    assert not missing_output.exists()


@pytest.mark.parametrize(
    "cache",
    [
        None,
        {},
        {"schema_version": 4, "lemma": "sample", "lookup_word": "sample", "lookups": {}, "fetched_at": "invalid"},
        {"schema_version": 4, "lemma": "sample", "lookup_word": "sample", "lookups": {}, "fetched_at": "2026-01-01"},
    ],
)
def test_strict_cache_reuse_requires_provenance(cache):
    assert not enrich_manifest_module._reusable_slovnyk_cache(cache, "sample", "sample")


@pytest.mark.parametrize(
    "stored_lemma,expected", [("sample", True), ("sample / alias", True), ("other", False), (None, False)]
)
def test_strict_cache_reuse_matches_lookup_and_filename(stored_lemma, expected):
    cache = enrich_manifest_module._new_slovnyk_cache("sample", "sample") | {"lemma": stored_lemma}
    assert enrich_manifest_module._reusable_slovnyk_cache(cache, "sample / sibling", "sample") is expected


@pytest.mark.parametrize("version", [2, 4])
def test_strict_cache_distinct_lookup_collision_preserves_bytes(monkeypatch, tmp_path, version):
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    cache = enrich_manifest_module._new_slovnyk_cache("abc:def", "abc:def") | {"schema_version": version}
    path = enrich_manifest_module._slovnyk_cache_path("abc:def")
    path.write_text(json.dumps(cache))
    before = path.read_bytes()
    calls = []
    monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_outcome", lambda *_args: calls.append(1))
    outcomes = {}
    with pytest.raises(enrich_manifest_module._SlovnykCacheCollision, match="cache filename collision") as error:
        enrich_manifest_module._strict_slovnyk_cache("abc-def", outcomes, ("vts",))
    assert str(error.value) == "cache filename collision between distinct lookup identities"
    assert path.read_bytes() == before and not calls and not outcomes


@pytest.mark.parametrize(
    "change",
    [
        {"dictionary_slug": "other"},
        {"text": ""},
        {"word": ""},
        {"source_url": "https://slovnyk.me/dict/vts/other"},
        {"source_url": "https://[invalid"},
        {"source_url": "https://slovnyk.me/dict/vts/sample?query=1"},
    ],
)
def test_strict_cache_positive_identity_rejects_invalid_rows(change):
    row = {
        "dictionary_slug": "vts",
        "word": "sample",
        "text": "synthetic",
        "source_url": "https://slovnyk.me/dict/vts/sample",
    }
    assert not enrich_manifest_module._valid_slovnyk_positive(row | change, "vts", "sample")


def test_strict_cache_rechecks_unattested_null_then_empty_200(monkeypatch, tmp_path):
    from types import SimpleNamespace

    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_polite_slovnyk_delay", lambda: None)
    monkeypatch.delenv("LEXICON_SLOVNYK_OFFLINE", raising=False)
    path = enrich_manifest_module._slovnyk_cache_path("sample")
    path.write_text(
        json.dumps(enrich_manifest_module._new_slovnyk_cache("sample", "sample") | {"lookups": {"vts": None}})
    )
    before = path.read_bytes()
    calls = []

    def get(*_args, **_kwargs):
        calls.append(1)
        return SimpleNamespace(status_code=200, text="<article></article>", headers={})

    monkeypatch.setattr(enrich_manifest_module.requests, "get", get)
    outcomes = {}
    enrich_manifest_module._slovnyk_cache("sample", outcomes=outcomes, slugs=("vts", "newsum"))
    assert outcomes["vts"].status == "parse_error"
    assert "newsum" not in outcomes
    assert len(calls) == 1 and path.read_bytes() == before


def test_strict_cache_retries_then_stops_access_without_new_default_exception(monkeypatch, tmp_path):
    from types import SimpleNamespace

    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_polite_slovnyk_delay", lambda: None)
    monkeypatch.setattr(enrich_manifest_module, "_slovnyk_backoff_sleep", lambda *_args: None)
    monkeypatch.setattr(enrich_manifest_module, "_SLOVNYK_LOOKUP_SLUGS", ("vts",))
    monkeypatch.delenv("LEXICON_SLOVNYK_OFFLINE", raising=False)
    calls = []
    codes = iter([503, 503, 403, 403])

    def get(*_args, **_kwargs):
        code = next(codes)
        calls.append(code)
        return SimpleNamespace(status_code=code, text="unused", headers={})

    monkeypatch.setattr(enrich_manifest_module.requests, "get", get)
    outcomes = {}
    enrich_manifest_module._slovnyk_cache("sample", outcomes=outcomes)
    assert outcomes["vts"].status == "blocked" and outcomes["vts"].http_status == 403
    assert calls == [503, 503, 403]
    assert enrich_manifest_module._slovnyk_cache("sample")["lookups"] == {}
    assert calls == [503, 503, 403, 403]


@pytest.mark.parametrize("failure", ["serialize", "file-sync", "replace"])
def test_atomic_slovnyk_publication_preserves_old_bytes(monkeypatch, tmp_path, failure):
    path = tmp_path / "cache.json"
    path.write_text('{"old":"synthetic"}\n')
    before = path.read_bytes()
    if failure == "serialize":
        value = {"bad": object()}
        error = TypeError
    else:
        value = {"new": "synthetic"}
        error = OSError
        target = "fsync" if failure == "file-sync" else "replace"
        monkeypatch.setattr(enrich_manifest_module.os, target, lambda *_args: (_ for _ in ()).throw(OSError("private")))
    with pytest.raises(error):
        enrich_manifest_module._atomic_slovnyk_json(path, value)
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]


def test_atomic_slovnyk_write_orders_sync_and_replace(monkeypatch, tmp_path):
    events = []
    replace = enrich_manifest_module.os.replace
    fsync = enrich_manifest_module.os.fsync

    def sync(fd):
        events.append("sync")
        fsync(fd)

    def publish(source, target):
        events.append("replace")
        assert json.loads(source.read_text()) == {"synthetic": True}
        replace(source, target)

    monkeypatch.setattr(enrich_manifest_module.os, "fsync", sync)
    monkeypatch.setattr(enrich_manifest_module.os, "replace", publish)
    path = tmp_path / "nested/cache.json"
    enrich_manifest_module._atomic_slovnyk_json(path, {"synthetic": True})
    assert events == ["sync", "replace", "sync"]
    assert json.loads(path.read_text()) == {"synthetic": True}


def test_cache_store_lookup_atomic_boundary_removes_unattested_miss(monkeypatch, tmp_path):
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.delenv("LEXICON_SLOVNYK_OFFLINE", raising=False)
    cache = enrich_manifest_module._new_slovnyk_cache("sample", "sample")
    cache["not_found"] = {"vts": {"http_status": 404, "lookup_word": "sample"}}
    enrich_manifest_module._cache_store_lookup("sample", cache, "vts", None)
    data = json.loads(enrich_manifest_module._slovnyk_cache_path("sample").read_text())
    assert not enrich_manifest_module._resolved_slovnyk_lookup(data, "vts", "sample")
    assert data["lookups"] == {"vts": None} and data["not_found"] == {}
    cache["lookups"] = []
    before = enrich_manifest_module._slovnyk_cache_path("sample").read_bytes()
    enrich_manifest_module._cache_store_lookup("sample", cache, "newsum", None)
    assert enrich_manifest_module._slovnyk_cache_path("sample").read_bytes() == before


@pytest.mark.parametrize("evidence", [None, {}, {"vts": {"http_status": 404, "lookup_word": "other"}}])
def test_resolved_lookup_rejects_legacy_or_wrong_identity_null(evidence):
    cache = {"lookups": {"vts": None}, "not_found": evidence}
    assert not enrich_manifest_module._resolved_slovnyk_lookup(cache, "vts", "sample")
    cache["not_found"] = {"vts": {"http_status": 404, "lookup_word": "sample"}}
    assert enrich_manifest_module._resolved_slovnyk_lookup(cache, "vts", "sample")
    assert not enrich_manifest_module._resolved_slovnyk_lookup(cache, "vts", "")


@pytest.mark.parametrize("caller", ["strict", "tolerant", "store"])
def test_cache_publication_failure_preserves_previously_valid_rows(monkeypatch, tmp_path, caller):
    monkeypatch.setattr(enrich_manifest_module, "SLOVNYK_CACHE", tmp_path)
    monkeypatch.setattr(enrich_manifest_module, "_SLOVNYK_LOOKUP_SLUGS", ("vts", "newsum"))
    monkeypatch.delenv("LEXICON_SLOVNYK_OFFLINE", raising=False)
    row = {
        "dictionary_slug": "vts",
        "word": "sample",
        "text": "synthetic existing article",
        "source_url": "https://slovnyk.me/dict/vts/sample",
    }
    cache = enrich_manifest_module._new_slovnyk_cache("sample", "sample")
    cache["lookups"] = {"vts": row}
    path = enrich_manifest_module._slovnyk_cache_path("sample")
    enrich_manifest_module._atomic_slovnyk_json(path, cache)
    before = path.read_bytes()
    monkeypatch.setattr(enrich_manifest_module.os, "replace", lambda *_args: (_ for _ in ()).throw(OSError("private")))
    if caller == "strict":
        monkeypatch.setattr(
            enrich_manifest_module,
            "_fetch_slovnyk_outcome",
            lambda *_args: enrich_manifest_module._SlovnykOutcome("not_found", http_status=404),
        )
        outcomes = {}
        enrich_manifest_module._strict_slovnyk_cache("sample", outcomes, ("vts", "newsum"))
        assert outcomes["vts"].status == "reused" and outcomes["newsum"].status == "error"
    elif caller == "tolerant":
        monkeypatch.setattr(enrich_manifest_module, "_fetch_slovnyk_entry", lambda *_args: None)
        with pytest.raises(OSError):
            enrich_manifest_module._slovnyk_cache("sample")
    else:
        with pytest.raises(OSError):
            enrich_manifest_module._cache_store_lookup("sample", cache, "newsum", None)
    assert path.read_bytes() == before
    assert enrich_manifest_module._valid_slovnyk_positive(
        json.loads(path.read_text())["lookups"]["vts"], "vts", "sample"
    )
    assert list(tmp_path.iterdir()) == [path]


@pytest.fixture
def stage_a_store(monkeypatch):
    """A checked ULIF lemma with an official fallback, without reading host stores."""
    import hashlib
    from types import SimpleNamespace

    from scripts.verification import vesum

    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE ulif_dictua_entries(id, homonym_index, canonical_headword, grammatical_label,
            sense_gloss, response_sha256, status, homonym_checked, normalized_query);
        CREATE TABLE ulif_dictua_sections(id, entry_id, kind, payload_json);
        CREATE TABLE sum20_senses(article_id);
        INSERT INTO sum20_senses VALUES(1);
        CREATE TABLE sum20_mirror_articles(id, normalized_lookup_key, senses_json);
        CREATE TABLE sum20_articles(id, wordid, stressed_headword, pos, grammar, official_url,
            content_sha256, article_html, normalized_lookup_key, quarantine_reason);
        INSERT INTO ulif_dictua_sections VALUES(1,17014,'paradigm','{"rows":[["називний","амперме́тр",""]]}');
    """)
    conn.execute("INSERT INTO ulif_dictua_entries VALUES(17014,1,'амперме́тр','іменник чоловічого роду',"
                 "'',?,'ok',1,'амперметр')", ("a" * 64,))
    html = ('<article><div class="ENTRY"><div class="WORD">АМПЕРМЕ́ТР</div>'
            '<div class="LPART"><b>,</b> а, <i>ч.</i></div><div class="INTF">'
            '<div class="FORMULA">Прилад, яким вимірюють силу електричного струму</div>.</div></div></article>')
    conn.execute("INSERT INTO sum20_articles VALUES(1,1031,'АМПЕРМЕ́ТР','ч.','а, ч.',"
                 "'https://sum20ua.com/?wordid=1031',?,?,'амперметр','')",
                 (hashlib.sha256(html.encode()).hexdigest(), html))
    vocabulary = set(["амперметр", "прилад", "яким", "вимірюють", "силу", "електричного", "струму", "відпуск", "термічна", "обробка", "сталі"])
    monkeypatch.setattr(vesum, "verify_words", lambda words: {
        w: [{"lemma": w, "pos": "noun", "tags": "noun:inanim:m:v_naz"}] if w in vocabulary else [] for w in words
    })
    monkeypatch.setattr(vesum, "inspect_lemma", lambda lemma: SimpleNamespace(
        forms=[{"entry_id": 1}], status=vesum.InspectionStatus.CLEAN, source_version="fixture",
    ))
    try:
        yield conn
    finally:
        conn.close()


def test_stage_a_preserves_the_printed_gap_definition_and_refuses_quarantine_or_changed_source(stage_a_store):
    from scripts.lexicon.source_heteronyms import LookupUnavailable, validate_named_definitions

    db = stage_a_store
    _, card, reason = enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", "амперме́тр")
    assert reason == "sum20-official"
    assert card["definitions"] == ["Прилад, яким вимірюють силу електричного струму"]
    assert card["source"] == "СУМ-20" and card["source_url"] == "https://sum20ua.com/?wordid=1031"
    assert card["binding"]["ulif_gap"] and card["binding"]["entry_id"] == 17014
    entry = {"lemma": "амперметр", "pos": "noun", "enrichment": {
        "stress": {"form": "амперме́тр"}, "definition_cards": [card],
    }}
    validate_named_definitions(entry)
    with pytest.raises(ValueError, match="unbound"):
        validate_named_definitions({**entry, "pos": "verb"})
    card["definitions"][0] += " changed"
    with pytest.raises(ValueError, match="changed"):
        validate_named_definitions(entry)
    db.execute("UPDATE sum20_articles SET quarantine_reason='withdrawn'")
    assert enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", None)[1:] == (None, "no_official_article")
    db.execute("UPDATE sum20_articles SET quarantine_reason='', content_sha256='invalid'")
    with pytest.raises(LookupUnavailable):
        enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", None)


def test_printed_paradigm_rejects_mismatched_cells_and_cross_homonym_substitution(stage_a_store):
    from scripts.lexicon.source_heteronyms import printed_morphology, validate_named_definitions

    reading, card, _ = enrich_manifest_module.stage_a_reading(stage_a_store, "амперметр", "noun", None)
    assert printed_morphology(stage_a_store, reading) is None
    html = ('<table><tr><td class="td_left_style">називний</td>'
            '<td class="td_inner_style">амперме́тр</td><td class="td_inner_style"></td></tr></table>')
    payload = {"raw_html": html, "rows": [["називний", "амперме́тр", ""]]}
    stage_a_store.execute("UPDATE ulif_dictua_sections SET payload_json=?", (json.dumps(payload),))
    table = printed_morphology(stage_a_store, reading)
    assert [cell["text"] for cell in table["printed"][0]] == payload["rows"][0]
    entry = {"lemma": "амперметр", "pos": "noun", "enrichment": {
        "stress": {"form": reading["head"]}, "morphology": table, "definition_cards": [card],
    }}
    validate_named_definitions(entry)
    table["entry_id"] += 1
    with pytest.raises(ValueError, match="unbound Atlas paradigm"):
        validate_named_definitions(entry)
    # Stress-side morphology must also stay cross-bound to its own card (#14072 F1).
    good_table = printed_morphology(stage_a_store, reading)
    side_ok = {
        "lemma": "амперметр", "url_slug": "амперметр", "entry_type": "lemma",
        "heteronyms": [{
            "headword": reading["head"], "pos": "noun",
            "stress": {"form": reading["head"]}, "definition_cards": [card], "morphology": good_table,
        }],
    }
    validate_named_definitions(side_ok)
    mismatched_side_table = {**good_table, "entry_id": good_table["entry_id"] + 1}
    side_bad = {
        "lemma": "амперметр", "url_slug": "амперметр", "entry_type": "lemma",
        "heteronyms": [{
            "headword": reading["head"], "pos": "noun",
            "stress": {"form": reading["head"]}, "definition_cards": [card], "morphology": mismatched_side_table,
        }],
    }
    with pytest.raises(ValueError, match="unbound Atlas paradigm"):
        validate_named_definitions(side_bad)
    payload["rows"][0][1] = "changed"
    stage_a_store.execute("UPDATE ulif_dictua_sections SET payload_json=?", (json.dumps(payload),))
    assert printed_morphology(stage_a_store, reading) is None


def test_stage_a_never_falls_through_a_held_short_hint_or_mixes_homonyms(stage_a_store):
    db = stage_a_store
    lookup = enrich_manifest_module.stage_a_reading
    db.execute("UPDATE ulif_dictua_entries SET sense_gloss='(прилад)'")
    _, card, reason = lookup(db, "амперметр", "noun", None)
    assert reason == "ulif-short" and card["definitions"] == ["(прилад)"]
    assert not card["binding"]["ulif_gap"]
    for text, hold in [("(від: вало́к)", "pointer_only"), ("(радянський)", "soviet_framing"),
                       ("(unattested)", "unsupported_wording"), ("(невідоме)", "vesum_word")]:
        db.execute("UPDATE ulif_dictua_entries SET sense_gloss=?", (text,))
        assert lookup(db, "амперметр", "noun", None)[1:] == (None, hold)
    assert lookup(db, "амперметр", "verb", None)[1] is None
    assert lookup(db, "амперметр", "noun", "а́мперметр")[1] is None
    db.execute("INSERT INTO ulif_dictua_entries SELECT * FROM ulif_dictua_entries")
    assert lookup(db, "амперметр", "noun", None)[1:] == (None, "ambiguous_reading")
    db.execute("""UPDATE ulif_dictua_sections SET payload_json='{"rows":[["родовий","амперме́тр",""]]}'""")
    assert lookup(db, "амперметр", "noun", None)[1:] == (None, "unbound_lemma_form")


@pytest.mark.parametrize("failure", [
    None, "generation", "redirected_connection", "missing_store", "source_outage", "unmatched_hold", "changed_review", "changed_roles", "changed_enrollment", "changed_audit",
])
def test_stage_a_writer_cannot_inherit_a_mismatched_table_or_lose_held_routes(stage_a_store, tmp_path, monkeypatch, failure):
    import hashlib
    import subprocess
    from unittest.mock import patch

    from scripts.audit import ukrainian_data_overview as overview
    from scripts.lexicon import source_heteronyms, sum20_store

    db = tmp_path / "source.db"
    stage_a_store.execute("CREATE TABLE ulif_forms_build(state,source_fingerprint)")
    stage_a_store.execute("INSERT INTO ulif_forms_build VALUES('complete',?)", (overview.ULIF_FINGERPRINT,))
    stage_a_store.commit()
    with sqlite3.connect(db) as fixture:
        stage_a_store.backup(fixture)
    monkeypatch.delenv("SOURCES_DB_PATH", raising=False)
    selected = tmp_path / "missing.db" if failure == "missing_store" else db
    monkeypatch.setenv("LU_SOURCES_DB", str(selected))
    if failure == "redirected_connection":
        # An identical build fingerprint cannot vouch for a different main database.
        other = tmp_path / "other.db"
        other.write_bytes(db.read_bytes())
        reader = sum20_store.open_readonly
        monkeypatch.setattr(sum20_store, "open_readonly", lambda path: reader(other))
    elif failure == "source_outage":
        with sqlite3.connect(db) as fixture:
            fixture.execute("DROP TABLE ulif_forms_build")
    monkeypatch.setattr(enrich_manifest_module, "verify_word", lambda word: word == "амперметр")
    group = tmp_path / "groups.json"
    group.write_text(json.dumps({"group": [
        {"headword": "амперме́тр", "pos": "noun", "morphology": {"source": "other reading"}},
        {"headword": "амперметр", "pos": "noun", "morphology": {"source": "other reading"}},
    ]}))
    monkeypatch.setattr(source_heteronyms, "KEPT_PATH", group)
    entries = [
        {"url_slug": "group", "lemma": "амперметр", "gloss": "old"},
        {"url_slug": "held", "lemma": "held"},
        {"url_slug": "амперметр", "lemma": "амперметр", "pos": "noun", "gloss": "ammeter",
         "source_provenance": [{"source_locator": "fixture"}],
         "enrichment": {"translation": {"en": ["ammeter"], "source": "fixture", "pos": "noun"},
                        "meaning": {"definitions": ["stale"]}}},
    ]
    leads = [{"tool": "query_ulif_records", "locator": "entry_id=17014 homonym_index=1"},
             {"tool": "query_sum20", "locator": "https://sum20ua.com/?wordid=1031",
              "output": "**АМПЕРМЕ́ТР** (ч.)\n1. Прилад, яким вимірюють силу електричного струму"}]
    added = [{"slug": e["url_slug"], "kind": "article"} for e in entries[1:]]
    # One verified source match and one existing miss. Neither may fall back
    # to legacy reading fields when the independent review holds the route.
    holds = ["review-match", "review-miss"]
    for slug, pos in zip(holds, ("noun", "verb"), strict=True):
        entries.append({
            "url_slug": slug, "lemma": "амперметр", "pos": pos, "gloss": "old translation",
            "primary_source": "fixture", "heritage_status": {"classification": "fixture"},
            "definition_cards": [{"source": "legacy"}], "sections": {"synonyms": {"items": ["other"]}},
            "enrichment": {"morphology": {"forms": ["unrelated"]}, "meaning": {"source": "legacy"},
                           "translation": {"en": "unrelated"}, "definition_cards": [{"source": "legacy"}]},
        })
    enrolled = {"group": "stress_group", "амперметр": "ordinary_fill", **dict.fromkeys(holds, "known_hold")}
    monkeypatch.setattr(source_heteronyms, "STAGE_A_ROUTES_SHA256", source_heteronyms.projection_digest(sorted(enrolled)))
    _, card, reason = enrich_manifest_module.stage_a_reading(stage_a_store, "амперметр", "noun", None)
    previous = {"амперметр": {"card": card, "reason": reason}, "group": {"readings": [
        {"head": "амперме́тр", "card": card, "reason": reason},
        {"head": "амперметр", "card": None, "reason": "head_pos_or_stress_mismatch"},
    ]}}
    inputs = {
        "stage-a-enrolled-route-proof.json": {"enrolled": enrolled, "census_sha256": "fixture"},
        "roles.json": {"readings": [], "author_role_proof_sha256": "proof", "held_candidate_head": "head"},
        "role-supplement.json": {"baseline_proof_sha256": "proof", "new_rows": [], "disputed_entry_ids_to_hold": []},
        "old.census.json": previous,
        "manifest.json": {"entries": entries},
        "stage-a-resume-preflight.json": {
            "known_hold_routes": holds + (["absent"] if failure == "unmatched_hold" else []),
            "inherited_controls": {"source_generation": "other" if failure == "generation" else db.stem},
        },
        "atlas-stage-a-route-reconcile.json": {"live_total": 3, "candidate_total": 5, "live_only": [],
                                               "candidate_only": added, "manifest_sha256": "fixture"},
        "atlas-stage-a-per-slug-disposition.json": {"rows": [
            {"slug": "held", "disposition": "withhold"}, {"slug": "амперметр", "disposition": "approved"}]},
        "atlas-stage-a-official-leads.json": {"rows": [{"slug": "амперметр", "sources": leads}]},
    }
    for name, value in inputs.items():
        (tmp_path / name).write_text(json.dumps(value))
    # Substitute only the private snapshot and the site process boundary.
    (tmp_path / "atlas.zip").write_bytes(b"fixture")
    verify = overview.verify_digest
    sealed = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in tmp_path.iterdir() if p.is_file()}
    monkeypatch.setattr(overview, "verify_digest", lambda data, digest, name: verify(data, sealed[name], name))
    monkeypatch.setattr(overview, "active_atlas", lambda path: [
        {"slug": slug, "kind": "article", "entry": {"gloss": "амперметр"}} for slug in ["group", *holds]
    ])
    output = tmp_path / "candidate.json"
    argv = ["--write", "--stage-a-inputs", str(tmp_path), "--output", str(output)]
    changed = {"changed_review": "stage-a-resume-preflight.json", "changed_roles": "roles.json",
               "changed_enrollment": "stage-a-enrolled-route-proof.json", "changed_audit": "role-supplement.json"}
    if failure in changed:
        (tmp_path / changed[failure]).write_text("{}")
        with pytest.raises(ValueError, match=changed[failure]):
            enrich_manifest_module.main(argv)
        assert not output.exists()
        return
    with patch.object(subprocess, "run", side_effect=[
        subprocess.CompletedProcess([], 0, stdout=b"bundle"),
        subprocess.CompletedProcess([], 0, stdout=b'[[null],[null],["ammeter"],["old translation"],["old translation"]]'),
    ]) as run:
        if failure:
            error = source_heteronyms.LookupUnavailable
            message = "dictionary unavailable"
            if failure in {"generation", "redirected_connection"}:
                message = "generation mismatch"
            elif failure == "unmatched_hold":
                error = ValueError
                message = "unaccounted Stage A review holds"
            with pytest.raises(error, match=message):
                enrich_manifest_module.main(argv)
            assert not output.exists() and not output.with_suffix(".census.json").exists()
            if failure == "missing_store":
                assert not selected.exists()
            return
        assert enrich_manifest_module.main(argv) == 0
    assert json.loads(run.call_args.kwargs["input"])[0][1] == "old"
    result = json.loads(output.read_text())
    group_entry, official, *withheld = result["entries"]
    assert withheld == [
        {"url_slug": slug, "lemma": "амперметр", "entry_type": "lemma",
         "gloss": None, "pos": None, "heteronyms": []}
        for slug in holds
    ]
    assert group_entry["gloss"] is None
    # An unconfirmed heading cannot create a second tab or inherit a table.
    first, = group_entry["heteronyms"]
    assert "morphology" not in first and first["definition_cards"]
    assert not official["heteronyms"]
    assert official["enrichment"]["translation"]["en"] == ["ammeter"]
    assert result["stage_a_projection"] == {
        item["url_slug"]: source_heteronyms.projection_digest(item) for item in result["entries"]
    }
    assert "meaning" not in official["enrichment"]
    assert official["enrichment"]["definition_cards"][0]["wordid"] == 1031
    assert result["stage_a_descriptions"] == {"амперметр": source_heteronyms.description_digest("ammeter")}
    census = json.loads(output.with_suffix(".census.json").read_text())
    assert {s: row["reason"] for s, row in census.items()} == {
        "group": "stress_group", "held": "withhold", "амперметр": "sum20-official",
        "review-match": "review_hold", "review-miss": "review_hold",
    }
    assert [census[slug]["checked_reason"] for slug in holds] == ["sum20-official", "head_pos_or_stress_mismatch"]
    assert all(census[slug]["card"] is None for slug in holds)
    with pytest.raises(SystemExit) as refused:
        enrich_manifest_module.main(argv)
    assert refused.value.code == 2 and json.loads(output.read_text()) == result


@pytest.mark.parametrize("raw", ["{", "[]", "{}", '{"rows":[null]}'])
def test_malformed_paradigm_sections_raise_a_typed_source_stop(stage_a_store, raw):
    from scripts.lexicon.source_heteronyms import LookupUnavailable, printed_morphology

    reading, _, _ = enrich_manifest_module.stage_a_reading(stage_a_store, "амперметр", "noun", None)
    stage_a_store.execute("UPDATE ulif_dictua_sections SET payload_json=?", (raw,))
    with pytest.raises(LookupUnavailable, match="paradigm section"):
        printed_morphology(stage_a_store, reading)
    with pytest.raises(LookupUnavailable, match="paradigm section"):
        enrich_manifest_module.stage_a_reading(stage_a_store, "амперметр", "noun", None)


def test_stage_a_unavailable_sources_are_never_counted_as_misses(stage_a_store):
    from scripts.lexicon.source_heteronyms import LookupUnavailable

    stage_a_store.execute("DROP TABLE ulif_dictua_sections")
    with pytest.raises(LookupUnavailable, match="source read failed"):
        enrich_manifest_module.stage_a_reading(stage_a_store, "амперметр", "noun", None)


def test_stage_a_holds_the_entire_pointer_stratum_but_preserves_embedded_references():
    from scripts.lexicon.source_heteronyms import KEPT_PATH, POINTER, is_pointer_only

    pointers = [(slug, text) for slug, sides in json.loads(KEPT_PATH.read_text()).items()
                for side in sides for card in side["definition_cards"] for text in card["definitions"]
                if POINTER.fullmatch(text)]
    assert (len(pointers), len({slug for slug, _ in pointers})) == (60, 42)
    assert all(is_pointer_only(text) for _, text in pointers)
    assert is_pointer_only("Дія за знач. абстрагува́ти і абстрагува́тися.")
    assert not is_pointer_only("Дія за знач. анулюва́ти; скасування")
    assert not is_pointer_only("(від: мі́на - снаряд)")


def test_stage_a_preserves_printed_usage_and_holds_multiple_official_senses(stage_a_store):
    import hashlib

    db = stage_a_store
    html = db.execute("SELECT article_html FROM sum20_articles").fetchone()[0]
    html = html.replace("<i>ч.</i>", "<i>ч.</i>, <i>спец.</i>")

    def lookup(source):
        db.execute("UPDATE sum20_articles SET grammar='а, ч., спец.', article_html=?, content_sha256=?",
                   (source, hashlib.sha256(source.encode()).hexdigest()))
        return enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", None)[1:]

    card, reason = lookup(html)
    assert reason == "sum20-official"
    assert card["definitions"] == ["спец. Прилад, яким вимірюють силу електричного струму"]
    second = '<div class="INTN"><div class="FORMULA">Прилад</div>.</div>'
    assert lookup(html.replace("</div></article>", second + "</div></article>")) == (None, "official_sense_count")


def test_stage_a_register_is_never_borrowed_from_a_neighbour_or_another_sense(stage_a_store):
    db = stage_a_store
    db.execute("UPDATE ulif_dictua_entries SET sense_gloss='(прилад)'")

    def lookup(text):
        group = {"text": text, "terms": [{"text": "ПРИ́ЛАД"}]}
        db.execute("DELETE FROM ulif_dictua_sections WHERE kind='synonyms'")
        db.execute("INSERT INTO ulif_dictua_sections VALUES(2,17014,'synonyms',?)", (json.dumps(group),))
        return enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", None)[1:]

    assert "note" not in lookup("ПРИ́ЛАД розм ., АМПЕРМЕ́ТР , З'АМПЕРМЕ́ТР заст .")[0]
    card, _ = lookup("ПРИ́ЛАД , АМПЕРМЕ́ТР [ ВАРІАНТ ] заст .")
    assert card["note"] == "заст." and card["register_section"] == 2
    assert card["definitions"] == ["(прилад)"]
    db.execute("UPDATE ulif_dictua_entries SET sense_gloss='(прилад; обробка)'")
    assert lookup("ПРИ́ЛАД , АМПЕРМЕ́ТР розм .") == (None, "unresolved_register_scope")


def test_short_ulif_role_cannot_transfer_to_a_different_entry_response_or_text(stage_a_store):
    import hashlib

    from scripts.lexicon.source_heteronyms import LookupUnavailable

    stage_a_store.execute("UPDATE ulif_dictua_entries SET sense_gloss='(прилад)'")
    reading, _, _ = enrich_manifest_module.stage_a_reading(stage_a_store, "амперметр", "noun", None)
    proof = {"role": "meaning", "entry_id": 17014, "source_response_sha256": "a" * 64,
             "short_text_sha256": hashlib.sha256("(прилад)".encode()).hexdigest()}
    qualify = enrich_manifest_module._qualify_short
    assert qualify(reading, proof) == ""
    assert qualify(reading, None) == "missing_role"
    item = {**proof, "slug": "one", "role_input_index": 1, "adjudication_result_sha256": "c" * 64}
    index = {"readings": [], "author_role_proof_sha256": "proof"}
    audit = {"baseline_proof_sha256": "proof", "new_rows": [item], "disputed_entry_ids_to_hold": [17014]}
    assert qualify(reading, enrich_manifest_module._audited_roles(index, audit)["one"]) == "role_disputed"
    audit["disputed_entry_ids_to_hold"] = []
    assert qualify(reading, enrich_manifest_module._audited_roles(index, audit)["one"]) == ""
    index["readings"] = [item]
    with pytest.raises(LookupUnavailable, match="audit identity"):
        enrich_manifest_module._audited_roles(index, audit)
    for role in ("qualifier", "unknown", "pointer"):
        assert qualify(reading, {**proof, "role": role}) == f"role_{role}"
    for field, value in (("entry_id", 9), ("response_sha256", "b" * 64), ("meaning", "(other)")):
        with pytest.raises(LookupUnavailable, match="role and selected"):
            qualify({**reading, field: value}, proof)


def test_stress_tab_cannot_reuse_a_different_reviewed_short_definition(stage_a_store):
    from scripts.lexicon.source_heteronyms import ULIF_URL, LookupUnavailable

    db = stage_a_store
    db.execute("UPDATE ulif_dictua_entries SET sense_gloss='(прилад)'")
    _, card, reason = enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", None)
    prior = [{"head": "амперме́тр", "card": card, "reason": reason}]
    source = {"id": "ulif-1", "source_url": ULIF_URL, "definitions": ["прилад"]}
    sides = [{"headword": "амперме́тр", "pos": "noun", "definition_cards": [source]}]
    project = enrich_manifest_module._stage_a_sides
    assert project(db, "амперметр", sides, prior)[0][0]["definition_cards"] == [card]
    source["definitions"] = ["other"]
    with pytest.raises(LookupUnavailable, match="reviewed stress"):
        project(db, "амперметр", sides, prior)
    db.execute("UPDATE ulif_dictua_entries SET response_sha256=?", ("b" * 64,))
    with pytest.raises(LookupUnavailable, match="changed Stage A stress"):
        project(db, "амперметр", sides, prior)


def test_conflicting_mirror_or_vesum_partition_withholds_lemma_extras_without_losing_meaning(stage_a_store, monkeypatch):
    from scripts.verification import vesum

    db = stage_a_store
    reading, card, _ = enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", None)
    source = {"lemma": "амперметр", "pos": "noun", "enrichment": {
        "translation": {"en": ["ammeter"], "source": "fixture"}, "meaning": {"source": "other"},
        "sources": ["VESUM", "other"]}, "course_usage": [{"slug": "one", "track": "a1"}]}

    def optional(reason):
        evidence = enrich_manifest_module._lemma_evidence(db, reading)
        assert evidence["reason"] == reason
        target = {"enrichment": {"definition_cards": [card]}}
        enrich_manifest_module._stage_a_optional(db, source, target, reading, evidence)
        assert target["enrichment"]["definition_cards"] == [card]
        assert "meaning" not in target["enrichment"]
        return target

    positive = optional("single_reading")
    assert positive["enrichment"]["translation"] == source["enrichment"]["translation"]
    assert positive["course_usage"] == source["course_usage"]
    assert positive["enrichment"]["sources"] == ["VESUM"]
    db.execute("""INSERT INTO sum20_mirror_articles VALUES(1,'амперметр','{"headword":"other"}')""")
    assert optional("mirror_partition") == {"enrichment": {"definition_cards": [card]}}
    # Malformed non-dict mirror JSON must fail closed with LookupUnavailable (#14072 F2).
    from scripts.lexicon.source_heteronyms import LookupUnavailable

    db.execute("UPDATE sum20_mirror_articles SET senses_json='[]' WHERE id=1")
    with pytest.raises(LookupUnavailable, match="Invalid Stage A mirror row"):
        enrich_manifest_module._lemma_evidence(db, reading)
    db.execute("""UPDATE sum20_mirror_articles SET senses_json='{"headword":"other"}' WHERE id=1""")
    monkeypatch.setattr(vesum, "verify_words", lambda words: {
        "амперметр": [{"lemma": "амперметр", "pos": "noun", "tags": "noun:anim:m:v_naz"}],
    })
    assert optional("vesum_partition") == {"enrichment": {"definition_cards": [card]}}


def test_stage_a_bilingual_list_must_match_one_stressed_record(stage_a_store):
    db = stage_a_store
    db.execute("CREATE TABLE dmklinger_uk_en(id INTEGER, word TEXT, pos TEXT, translations TEXT)")
    reading, _, _ = enrich_manifest_module.stage_a_reading(db, "амперметр", "noun", None)
    translation = {"en": ["ammeter"], "source": "dmklinger", "pos": "noun"}
    source = {"lemma": "амперметр", "pos": "noun", "enrichment": {"translation": translation}}

    def project():
        evidence = {"reason": "single_reading"}
        target = {"enrichment": {}}
        enrich_manifest_module._stage_a_optional(db, source, target, reading, evidence)
        return target["enrichment"].get("translation"), evidence.get("translation_id")

    db.execute("INSERT INTO dmklinger_uk_en VALUES (1, ?, 'noun', ?)", ("амперметр", json.dumps(translation["en"])))
    assert project() == (None, None)
    db.execute("UPDATE dmklinger_uk_en SET word=?", (reading["head"],))
    assert project() == (translation, 1)
    translation["en"].append("different reading")
    assert project() == (None, None)


def test_stage_a_withholds_unlemmatized_literary_attestation_and_goroh_translation(stage_a_store):
    """Defect class: wrong_reading_literary_attestation, mixed-language/unverified translations, and mirror synonym splits."""
    reading, card, _ = enrich_manifest_module.stage_a_reading(stage_a_store, "амперметр", "noun", None)
    for bad_source in ("Горох (переклад)", "kaikki/Wiktionary (CC BY-SA 3.0)"):
        source = {
            "lemma": "амперметр",
            "pos": "noun",
            "wiki_reference": {
                "attribution": "uk.wiktionary",
                "wiktionary_url": "https://uk.wiktionary.org/wiki/%D0%B0%D0%BC%D0%BF%D0%B5%D1%80%D0%BC%D0%B5%D1%82%D1%80",
                "wikisource_url": "https://uk.wikisource.org/wiki/other",
            },
            "sections": {
                "synonyms": {
                    "source": "Словник синонімів української мови",
                    "mirror_source_urls": ["https://slovnyk.me/dict/synonyms/fixture"],
                    "items": ["татарське", "зілля"],
                },
                "form_notes": {
                    "source": "Орфографічний словник української мови",
                    "mirror_source_urls": ["https://slovnyk.me/dict/orthography/fixture"],
                    "items": [{"dictionary": "orthography", "text": "амперме́тр"}],
                },
            },
            "enrichment": {
                "translation": {"en": ["cattle", "rinder"], "source": bad_source},
                "literary_attestation": {
                    "source": "literary_fts",
                    "chunk_id": "653fcba4_c0000",
                    "text": "амперметр у чужому значенні",
                },
            },
        }
        target: dict[str, object] = {"enrichment": {"definition_cards": [card]}}
        enrich_manifest_module._stage_a_optional(stage_a_store, source, target, reading, {"reason": "single_reading"})
        assert "translation" not in target["enrichment"]
        assert "literary_attestation" not in target["enrichment"]
        assert target["enrichment"]["definition_cards"] == [card]
        assert "synonyms" not in target.get("sections", {})
        assert "form_notes" in target.get("sections", {})
        assert "wikisource_url" not in target.get("wiki_reference", {})
        assert target["wiki_reference"]["wiktionary_url"].startswith("https://uk.wiktionary.org/")


def test_stage_a_reading_bound_kaikki_and_dmklinger_preserve_per_reading_english_and_decolonized_etymology(
    stage_a_store, tmp_path,
):
    """Defect class: stage_a_reading_loses_bound_english_or_leaks_proper_noun_or_imperial_etymology."""
    db = stage_a_store
    db.execute("CREATE TABLE dmklinger_uk_en(id INTEGER, word TEXT, pos TEXT, translations TEXT)")
    db.execute(
        "INSERT INTO dmklinger_uk_en VALUES (1, 'замо́к', 'noun', ?)",
        (json.dumps(["lock (fastener)"]),),
    )
    kaikki_file = tmp_path / "kaikki.jsonl"
    kaikki_rows = [
        {
            "word": "замок", "pos": "noun",
            "forms": [{"form": "за́мок", "tags": ["canonical"]}],
            "senses": [{"glosses": ["castle"]}],
            "etymology_text": "Borrowed from Polish zamek (“castle”).",
        },
        {
            "word": "замок", "pos": "noun",
            "forms": [{"form": "замо́к", "tags": ["canonical"]}],
            "senses": [{"glosses": ["lock"]}],
            "etymology_text": "Compare Russian замо́к (zamók).",
        },
        {
            "word": "Одіссея", "pos": "name",
            "forms": [{"form": "Одіссе́я", "tags": ["canonical"]}],
            "senses": [{"glosses": ["the Odyssey"]}],
        },
        {
            "word": "одіссея", "pos": "noun",
            "forms": [{"form": "одіссе́я", "tags": ["canonical"]}],
            "senses": [{"glosses": ["odyssey"]}],
        },
    ]
    kaikki_file.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in kaikki_rows) + "\n", encoding="utf-8")

    kindex, proper = enrich_manifest_module._stage_a_kaikki_index({"замок", "одіссея"}, path=kaikki_file)
    assert "одіссея" in proper
    assert enrich_manifest_module._stage_a_reading_translation(db, "замок", "noun", "за́мок", kindex)["en"] == ["castle"]
    assert enrich_manifest_module._stage_a_reading_translation(db, "замок", "noun", "замо́к", kindex)["en"] == ["lock"]
    # Capitalized proper noun Одіссея never leaks into lowercase одіссея.
    assert enrich_manifest_module._stage_a_reading_translation(db, "одіссея", "noun", "одіссе́я", kindex)["en"] == ["odyssey"]
    # Decolonized etymology passes; Russian-comparison etymology is withheld.
    assert enrich_manifest_module._stage_a_reading_etymology("замок", "noun", "за́мок", kindex)["text"] == "Borrowed from Polish zamek (“castle”)."
    assert enrich_manifest_module._stage_a_reading_etymology("замок", "noun", "замо́к", kindex) is None


def test_stage_a_ulif_idioms_bind_to_entry_id_and_reject_unrelated_headword_phrases(stage_a_store):
    """Defect class: stage_a_idiom_cross_reading_leak_or_continuation_split."""
    db = stage_a_store
    db.execute("CREATE TABLE ulif_forms(entry_id INTEGER, form_unstressed TEXT)")
    db.execute("INSERT INTO ulif_forms VALUES (17014, 'амперметр'), (17014, 'амперметри')")
    db.execute("ALTER TABLE ulif_dictua_sections ADD COLUMN source_order INTEGER DEFAULT 0")
    p1 = json.dumps({
        "raw_html": "<p><b>амперме́́тр то́чний .</b> 1. Перше значення .</p>",
        "text": "амперме́́тр то́чний . 1. Перше значення .",
        "terms": [{"text": "амперме́́тр то́чний ."}],
    }, ensure_ascii=False)
    p2 = json.dumps({
        "raw_html": "<p>2. Друге значення .</p>",
        "text": "2. Друге значення .",
        "terms": [{"text": "випадковий уривок"}],
    }, ensure_ascii=False)
    p3 = json.dumps({
        "raw_html": "<p><b>чужи́й ви́раз .</b> Не містить форми слова .</p>",
        "text": "чужи́й ви́раз . Не містить форми слова .",
        "terms": [{"text": "чужи́й ви́раз ."}],
    }, ensure_ascii=False)
    db.execute("INSERT INTO ulif_dictua_sections VALUES (10, 17014, 'phraseology', ?, 0)", (p1,))
    db.execute("INSERT INTO ulif_dictua_sections VALUES (11, 17014, 'phraseology', ?, 1)", (p2,))
    db.execute("INSERT INTO ulif_dictua_sections VALUES (12, 17014, 'phraseology', ?, 2)", (p3,))

    idioms = enrich_manifest_module._stage_a_ulif_idioms(db, {"entry_id": 17014, "head": "амперме́тр"})
    assert idioms is not None
    assert len(idioms["items"]) == 1
    assert idioms["items"][0]["phrase"] == "амперме́тр то́чний"
    assert "1. Перше значення." in idioms["items"][0]["definition"]
    assert "2. Друге значення." in idioms["items"][0]["definition"]


def test_stage_a_orders_stress_pairs_by_puls_aspect_and_non_rare_attestation(stage_a_store):
    """Defect class: rare_homograph_opens_before_common_reading."""
    db = stage_a_store
    db.execute("CREATE TABLE puls_cefr(word TEXT, pos TEXT)")
    db.execute("INSERT INTO puls_cefr VALUES ('виникати', 'дієслово (недок.)')")
    db.execute("CREATE TABLE dmklinger_uk_en(id INTEGER, word TEXT, pos TEXT, translations TEXT)")
    db.execute("INSERT INTO dmklinger_uk_en VALUES (1, 'виника́ти', 'verb', ?)", (json.dumps(["arise", "emerge"]),))
    sides = [
        {"headword": "ви́никати", "pos": "verb"},
        {"headword": "виника́ти", "pos": "verb"},
    ]
    readings = [
        {"head": "ви́никати", "label": "дієслово доконаного виду"},
        {"head": "виника́ти", "label": "дієслово недоконаного виду"},
    ]
    ordered = enrich_manifest_module._stage_a_order_sides(db, "виникати", sides, readings, {})
    assert [s["headword"] for s in ordered] == ["виника́ти", "ви́никати"]


def test_stage_a_single_reading_preserve_keeps_public_fields_and_withholds_unverified_literary_and_faulty_sources(stage_a_store):
    """Defect class: single_reading_article_loses_public_english_or_leaks_unverified_literary_quote_or_faulty_source."""
    db = stage_a_store
    reading = {"entry_id": 17014, "head": "амперме́тр"}
    source = {
        "lemma": "амперметр",
        "pos": "noun",
        "enrichment": {
            "translation": {"en": ["ammeter"], "source": "e2u.org.ua (Rysin, Starko et al.)"},
            "literary_attestation": {"text": "Точний амперметр показав струм.", "source": "literary_fts"},
        },
        "sections": {
            "synonyms": {"source": "Словник синонімів української мови", "mirror_source_urls": ["https://slovnyk.me/x"], "items": ["split"]},
        },
    }
    target: dict[str, object] = {"enrichment": {}}
    enrich_manifest_module._stage_a_single_reading_preserve(db, source, target, reading, "noun", "амперметр", {}, set())
    assert target["enrichment"]["translation"] == source["enrichment"]["translation"]
    assert "literary_attestation" not in target["enrichment"]
    assert "synonyms" not in target.get("sections", {})

    # Unverified literary quotes (surname, soft-hyphen split, OCR surname break, opera title,
    # style-guide calque, Russian text) and Goroh mixed-language translations are all withheld.
    rejected_quotes = [
        ("галій", "Зібрав і упорядкував матеріяли Микола Галій."),
        ("індій", "перлина в Індій\xadському океані, картопля"),
        ("ненка", "Гестапівець (до Моргу ненка). Востаннє тобі раджу: проси пощади..."),
        ("батерфляй", "почала свою улюблену арію з «Мадам Батерфляй»"),
        ("заказати", "йде в ресторан вечерю для вас заказати"),
        ("амперметр", "Аще кто амперметр дворъ или иное."),
    ]
    for lemma, bad_quote in rejected_quotes:
        bad_target: dict[str, object] = {"enrichment": {}}
        enrich_manifest_module._stage_a_single_reading_preserve(
            db,
            {
                "lemma": lemma,
                "enrichment": {
                    "translation": {"en": ["cattle", "rinder"], "source": "Горох (переклад)"},
                    "literary_attestation": {"text": bad_quote, "source": "literary_fts"},
                },
            },
            bad_target,
            reading,
            "noun",
            lemma,
            {},
            set(),
        )
        assert "translation" not in bad_target["enrichment"]
        assert "literary_attestation" not in bad_target["enrichment"]


def test_stage_a_ulif_idiom_parser_preserves_multi_bold_headwords_across_inline_italics(stage_a_store):
    """Defect class: ulif_idiom_headword_truncated_at_first_bold_run."""
    db = stage_a_store
    db.execute("CREATE TABLE ulif_forms(entry_id INTEGER, form_unstressed TEXT)")
    db.execute("INSERT INTO ulif_forms VALUES (55, 'відносити'), (56, 'тікати'), (56, 'тікає'), (57, 'замок'), (57, 'замками')")
    db.execute("ALTER TABLE ulif_dictua_sections ADD COLUMN source_order INTEGER DEFAULT 0")
    p_vidn = json.dumps({
        "raw_html": "<p><b>відно́сити (</b><i>рідше </i><b>кла́сти) за (на) раху́нок </b><i>кого, чого. </i>Вважати що-небудь причиною.</p>",
        "text": "відно́сити ( рідше кла́сти ) за ( на ) раху́нок кого , чого . Вважати що-небудь причиною .",
    }, ensure_ascii=False)
    p_tik = json.dumps({
        "raw_html": "<p><b>душа́ в п’я́ти тіка́є (хова́ється </b><i>і т.\xa0ін.</i><b>) / втекла́ </b><i>чия. </i>Хтось боїться.</p>",
        "text": "душа́ в п’я́ти тіка́є ( хова́ється і т . ін . ) / втекла́ чия . Хтось боїться .",
    }, ensure_ascii=False)
    p_zam = json.dumps({
        "raw_html": "<p><b>трима́ти за сімома́ замка́ми. 1. </b><i>кого. </i>Замикати кого-небудь.</p>",
        "text": "трима́ти за сімома́ замка́ми . 1. кого . Замикати кого-небудь .",
    }, ensure_ascii=False)
    db.execute("INSERT INTO ulif_dictua_sections VALUES (21, 55, 'phraseology', ?, 0)", (p_vidn,))
    db.execute("INSERT INTO ulif_dictua_sections VALUES (22, 56, 'phraseology', ?, 0)", (p_tik,))
    db.execute("INSERT INTO ulif_dictua_sections VALUES (23, 57, 'phraseology', ?, 0)", (p_zam,))

    r1 = enrich_manifest_module._stage_a_ulif_idioms(db, {"entry_id": 55, "head": "відно́сити"})
    r2 = enrich_manifest_module._stage_a_ulif_idioms(db, {"entry_id": 56, "head": "тіка́ти"})
    r3 = enrich_manifest_module._stage_a_ulif_idioms(db, {"entry_id": 57, "head": "замо́к"})
    assert r1["items"][0]["phrase"] == "відно́сити (рідше кла́сти) за (на) раху́нок"
    assert r1["items"][0]["definition"].startswith("кого, чого. Вважати")
    assert r2["items"][0]["phrase"] == "душа́ в п’я́ти тіка́є (хова́ється і т. ін.) / втекла́"
    assert r3["items"][0]["phrase"] == "трима́ти за сімома́ замка́ми"
    assert r3["items"][0]["definition"].startswith("1. кого. Замикати")


def test_stage_a_blocks_dangling_etymology_bare_abbrev_gloss_and_cross_reading_english(stage_a_store, tmp_path):
    """Defect class: stage_a_dangling_etymology_abbrev_gloss_or_cross_reading_english_leak."""
    db = stage_a_store
    db.execute("CREATE TABLE balla_en_uk(id INTEGER, word TEXT, definition TEXT, text TEXT, source TEXT)")
    db.execute("INSERT INTO balla_en_uk VALUES (1, 'neat', '1) віл; бик', 'neat: віл', 'Балла')")
    db.execute("CREATE TABLE dmklinger_uk_en(id INTEGER, word TEXT, pos TEXT, translations TEXT)")
    db.execute(
        "INSERT INTO dmklinger_uk_en VALUES (1, 'пере́їзд', 'noun', ?)",
        (json.dumps(["crossing", "relocation", "move"]),),
    )

    # Dangling etymology pointers and bare abbreviation glosses ('Dim') are rejected.
    assert enrich_manifest_module._stage_a_clean_etymology_text("The same as etymology 1.") == ""
    assert enrich_manifest_module._stage_a_clean_etymology_text("See the etymology of the corresponding lemma form.") == ""
    assert enrich_manifest_module._stage_a_clean_etymology_text(
        "See the etymology of the corresponding lemma form. From сила (syla) + -ою (-oju)."
    ) == "From сила (syla) + -ою (-oju)."
    assert enrich_manifest_module._stage_a_clean_english_glosses(["Dim"]) == []
    assert enrich_manifest_module._stage_a_clean_english_glosses(["fig."]) == []
    # Ordinary English words (fig, arch, dim, part, bot, lit) must never be dropped (F4).
    assert enrich_manifest_module._stage_a_clean_english_glosses(["fig"]) == ["fig"]
    assert enrich_manifest_module._stage_a_clean_english_glosses(["part", "portion", "dim", "arch", "bot", "lit"]) == [
        "part", "portion", "dim", "arch", "bot", "lit",
    ]
    assert enrich_manifest_module._stage_a_clean_english_glosses(["sterilizer 2. pressure bomb"]) == [
        "sterilizer", "pressure bomb",
    ]

    # Proper-noun lemma guard also blocks Kaikki etymology on single-reading preserve.
    target: dict[str, object] = {"enrichment": {}}
    enrich_manifest_module._stage_a_single_reading_preserve(
        db,
        {
            "enrichment": {
                "translation": {"en": ["Dim"], "source": "e2u.org.ua (Rysin, Starko et al.)"},
                "etymology": {"text": "From Ancient Greek Odysseia.", "source": "kaikki/Wiktionary (CC BY-SA 3.0)"},
            },
        },
        target,
        {"entry_id": 17014, "head": "одіссе́я"},
        "noun",
        "одіссея",
        {},
        {"одіссея"},
    )
    assert "translation" not in target["enrichment"]
    assert "etymology" not in target["enrichment"]

    # Rare/dated SUM-20 stress homograph cannot take rare Kaikki or sibling-stem Balla glosses,
    # nor can a single conflated dmklinger row override a larger undocumented sibling reading.
    kaikki_file = tmp_path / "kaikki2.jsonl"
    kaikki_file.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in [
        {
            "word": "послуга", "pos": "noun",
            "forms": [{"form": "послу́га", "tags": ["canonical"]}],
            "senses": [{"tags": ["rare"], "glosses": ["favour"]}],
        },
        {
            "word": "воловий", "pos": "adj",
            "forms": [{"form": "во́ловий", "tags": ["canonical"]}],
            "senses": [{"glosses": ["neat"]}],
        },
    ]) + "\n", encoding="utf-8")
    kindex, _ = enrich_manifest_module._stage_a_kaikki_index({"послуга", "воловий"}, path=kaikki_file)
    assert enrich_manifest_module._stage_a_reading_translation(
        db, "послуга", "noun", "послу́га", kindex,
        multi_reading=True, sum20_stats={"послу́га": {"marked": "заст", "len": 781, "mirror_first": False}},
    ) is None
    assert enrich_manifest_module._stage_a_reading_translation(
        db, "воловий", "adj", "во́ловий", kindex,
        multi_reading=True,
        sum20_stats={"во́ловий": {"marked": "рідко", "len": 118, "mirror_first": True}},
        own_meaning="(від: во́ло)",
        sibling_meanings=["(від: віл)"],
    ) is None
    assert enrich_manifest_module._stage_a_reading_translation(
        db, "переїзд", "noun", "пере́їзд", {},
        multi_reading=True,
        sum20_stats={
            "пере́їзд": {"marked": None, "len": 538, "mirror_first": False},
            "переї́зд": {"marked": None, "len": 875, "mirror_first": True},
        },
        sibling_heads=["пере́їзд", "переї́зд"],
    ) is None


def test_stage_a_orders_stress_pairs_using_sum20_register_richness_and_non_inchoative(stage_a_store):
    """Defect class: dialectal_rare_or_inchoative_homograph_opens_before_primary_reading."""
    db = stage_a_store
    sides_verb = [{"headword": "забі́гати", "pos": "verb"}, {"headword": "забіга́ти", "pos": "verb"}]
    readings_verb = [
        {"head": "забі́гати", "label": "дієслово доконаного виду", "meaning": "(почати бігати)"},
        {"head": "забіга́ти", "label": "дієслово недоконаного виду", "meaning": "(до забі́гти)"},
    ]
    ordered_verb = enrich_manifest_module._stage_a_order_sides(db, "забігати", sides_verb, readings_verb, {}, sum20_stats={})
    assert [s["headword"] for s in ordered_verb] == ["забіга́ти", "забі́гати"]

    sides_adj = [{"headword": "при́кладний", "pos": "adj"}, {"headword": "прикладни́й", "pos": "adj"}]
    readings_adj = [
        {"head": "при́кладний", "label": "прикметник", "meaning": "(доладний)"},
        {"head": "прикладни́й", "label": "прикметник", "meaning": "(практичний)"},
    ]
    ordered_adj = enrich_manifest_module._stage_a_order_sides(
        db, "прикладний", sides_adj, readings_adj, {},
        sum20_stats={
            "при́кладний": {"marked": "діал", "len": 383, "mirror_first": True},
            "прикладни́й": {"marked": None, "len": 700, "mirror_first": False},
        },
    )
    assert [s["headword"] for s in ordered_adj] == ["прикладни́й", "при́кладний"]
