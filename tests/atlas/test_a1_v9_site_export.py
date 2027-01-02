"""`site-export`: cards that look alike (#15283), and cards that lack a source (#11943)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from scripts.atlas.a1_v9 import sense_identity, site_export
from scripts.atlas.a1_v9.paradigm import StressContext
from scripts.atlas.a1_v9.sources import Refusal, text_sha256
from tests.atlas.test_a1_v9_exemplar_rebuild import _valid_word_card_v3

ADVERB, PARTICLE, CONTROL = "wc_tdpr4c96sg4p", "wc_zcbh1yxrx2hd", "wc_ypzn1h33by3s"
CONJUNCTION, THAT, FRIEND, SECOND = "wc_medpnn5g4x38", "wc_hqegd3tewbkh", "wc_qp5msqsb9fzq", "wc_an861bqca1g6"
WORDS = {ADVERB: "так", PARTICLE: "так", CONTROL: "бачити", CONJUNCTION: "та", THAT: "той", FRIEND: "друг"}
# Rows as they stand in registry/atlas/a1-v9/words.json. `другий` has no finished card here.
ROWS: list[dict[str, Any]] = [
    *({"card_id": card_id, "word": word} for card_id, word in WORDS.items()),
    {"card_id": SECOND, "word": "другий"},
    {"card_id": "wc_r77bd1r6a8t2", "word": "та", "form_of": THAT},
    {"card_id": "wc_026n2mjexcaz", "word": "друга", "form_of": FRIEND},
    {"card_id": "wc_h4mpys8mqrk7", "word": "друга", "form_of": SECOND},
    {"card_id": "wc_fc4xtcm47js1", "word": "бачу", "form_of": CONTROL},
]


def _export(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    card_ids: list[str],
    rows: list[dict[str, Any]] = ROWS,
    *,
    edits: dict[str, Callable[[dict[str, Any]], None]] | None = None,
    waiting: dict[str, list[str]] | None = None,
    words: list[str] | None = None,
    undecided: set[str] | None = None,
) -> bytes:
    """Run the exporter over approved fixture records that `build_course` hands over in `card_ids` order."""
    records = [{**_valid_word_card_v3(), "card_id": card_id, "headword": WORDS[card_id]} for card_id in card_ids]
    for record in records:
        (edits or {}).get(record["card_id"], lambda _record: None)(record)

    def build(_root: Path, _readers: Any, out_dir: Path, **_kwargs: Any) -> None:
        held = [{"card_id": card_id, "reasons": reasons} for card_id, reasons in (waiting or {}).items()]
        for name, items in (("cards.jsonl", records), ("waiting.jsonl", held)):
            lines = [json.dumps(item, ensure_ascii=False) + "\n" for item in items]
            (out_dir / name).write_text("".join(lines), encoding="utf-8")

    decisions = {card_id: {"word": WORDS[card_id], "_file_sha256": "0" * 64} for card_id in card_ids}
    for card_id in undecided or ():
        del decisions[card_id]
    monkeypatch.setattr(site_export, "build_course", build)
    monkeypatch.setattr(site_export, "load_decisions", lambda _dir: (decisions, []))
    words_path, out_path = tmp_path / "words.json", tmp_path / "site-cards.json"
    words_path.write_text(json.dumps({"rows": rows}, ensure_ascii=False), encoding="utf-8")
    site_export.export_site_cards(tmp_path, None, out_path, words_path=words_path, words=words)
    return out_path.read_bytes()


def _lose_ulif(record: dict[str, Any]) -> None:
    record["identity"]["ulif"] = {}


def test_two_approved_cards_of_one_spelling_are_both_exported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the export stops at the second card of a spelling, or changes an unrelated card."""
    alone = json.loads(_export(tmp_path, monkeypatch, [CONTROL]))
    doc = json.loads(_export(tmp_path, monkeypatch, [ADVERB, PARTICLE, CONTROL]))
    assert {card["card_id"]: card["slug"] for card in doc["cards"]} == {
        ADVERB: "так",
        PARTICLE: "так",
        CONTROL: "бачити",
    }
    assert [card for card in doc["cards"] if card["card_id"] == CONTROL] == alone["cards"]


def test_output_does_not_depend_on_the_order_of_cards_or_words(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the order of the input decides which of two words comes first."""
    ids = list(WORDS)
    assert _export(tmp_path, monkeypatch, ids) == _export(tmp_path, monkeypatch, ids[::-1], ROWS[::-1])


def test_the_same_card_twice_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a true duplicate silently overwrites the first record of the same card."""
    with pytest.raises(Refusal, match="duplicate_card_id"):
        _export(tmp_path, monkeypatch, [ADVERB, ADVERB])


def test_a_linked_form_of_a_shared_spelling_points_to_its_exported_card(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a linked form is lost, becomes a card, points to a card that is not exported,
    or a form with a spelling of its own (`бачу`) opens a new page."""
    doc = json.loads(_export(tmp_path, monkeypatch, [CONJUNCTION, THAT, FRIEND, CONTROL]))
    assert [(form["slug"], form["target_card_id"]) for form in doc["linked_forms"]] == [("друга", FRIEND), ("та", THAT)]
    assert len(doc["cards"]) == 4
    assert "linked_forms" not in json.loads(_export(tmp_path, monkeypatch, [CONTROL]))


def test_a_card_without_its_source_is_listed_and_the_others_do_not_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: one refused, unfinished or malformed card stops the export, vanishes without a word,
    changes another card, or keeps a linked form that then leads nowhere."""
    alone = json.loads(_export(tmp_path, monkeypatch, [CONTROL]))
    doc = json.loads(
        _export(
            tmp_path,
            monkeypatch,
            [CONJUNCTION, THAT, FRIEND, CONTROL],
            edits={THAT: _lose_ulif, CONJUNCTION: lambda record: record.pop("grammar")},
            waiting={FRIEND: ["example_unavailable"]},
        )
    )
    assert doc["cards"] == alone["cards"]
    assert "linked_forms" not in doc
    assert {item["card_id"]: (item["word"], item["reason"]) for item in doc["refused"]} == {
        CONJUNCTION: ("та", "error:KeyError:'grammar'"),
        THAT: ("той", "ulif_source_missing"),
        FRIEND: ("друг", "decided_card_not_finished:example_unavailable"),
    }
    assert alone["refused"] == []


@pytest.mark.parametrize(
    ("words", "code"), [(["той"], "selected_card_refused.*ulif_source_missing"), (None, "no_card_exported")]
)
def test_a_named_card_or_an_empty_document_still_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, words: list[str] | None, code: str
) -> None:
    """Defect class: `--word` reports success for a refused card, or a document without cards is written."""
    with pytest.raises(Refusal, match=code):
        _export(tmp_path, monkeypatch, [THAT], edits={THAT: _lose_ulif}, words=words)
    assert not (tmp_path / "site-cards.json").exists()


def _metro() -> dict[str, Any]:
    """`метро` as compiled: СУМ-20 (mirror) prints only the word it stands for."""
    record = _valid_word_card_v3()
    meaning = (
        "Міська електрична залізниця, що проходить під землею в тунелях, а на поверхні по мостах-естакадах "
        "або по спеціально відведених ділянках вулиці."
    )
    record["senses"][0]["definition"] = "Те саме, що метрополіте́н."
    record["senses"][0]["lasting"]["definition_sha256"] = text_sha256(
        sense_identity.normal(record["senses"][0]["definition"])
    )
    record["senses"][0]["cross_reference"] = {
        "status": "resolved",
        "choice": "only",
        "meanings": [
            {
                "target": "метрополітен",
                "sense_number": 1,
                "shades": 0,
                "definition": meaning,
                "definition_locator": "sum20_mirror_articles:54300 [34:177]",
                "definition_sha256": text_sha256(meaning),
                "source": "sum20_mirror_articles",
                "id": 54300,
            }
        ],
    }
    return record


def test_a_meaning_that_points_to_another_word_carries_both_meanings_and_both_sources() -> None:
    """Defect class: the page shows only «Те саме, що …», or shows the found meaning as if it were the printed one."""
    meaning = site_export.project_site_card(_metro(), decision_file_sha256="0" * 64)["meaning"]
    assert meaning["definition"] == "Те саме, що метрополіте́н."
    assert meaning["source"]["id"] == 5703
    (reference,) = meaning["references"]
    assert (reference["target"], reference["source"]["id"]) == ("метрополітен", 54300)
    assert reference["definition"].startswith("Міська електрична залізниця") and "via" not in reference
    # A pointer to a pointer (далі, далеко, далекий): the card keeps the word that the dictionary prints.
    record = _metro()
    record["senses"][0]["cross_reference"]["meanings"][0].update(target="залізниця", via="метрополітен")
    (reference,) = site_export.project_site_card(record, decision_file_sha256="0" * 64)["meaning"]["references"]
    assert (reference["via"], reference["target"]) == ("метрополітен", "залізниця")
    # Defect class: the word between is not the one that the printed pointer names.
    for wrong in ("трамвай", "залізниця", "", None):
        record["senses"][0]["cross_reference"]["meanings"][0]["via"] = wrong
        with pytest.raises(Refusal, match="cross_reference_sense_not_projected"):
            site_export.project_site_card(record, decision_file_sha256="0" * 64)


def test_every_named_meaning_reaches_the_page_in_order() -> None:
    """Defect class: the page gets one of several named meanings, or a later one escapes the source check."""
    record = _metro()
    meanings = record["senses"][0]["cross_reference"]["meanings"]
    later = "Інше значення."
    meanings.append(
        {
            **meanings[0],
            "sense_number": 2,
            "shades": 3,
            "definition": later,
            "definition_locator": "sum20_mirror_articles:54300 [180:194]",
            "definition_sha256": text_sha256(later),
        }
    )
    references = site_export.project_site_card(record, decision_file_sha256="0" * 64)["meaning"]["references"]
    assert [(r["number"], r["shades"], r["definition"]) for r in references][1] == (2, 3, later)
    assert [r["number"] for r in references] == [1, 2]
    meanings[1]["id"] = 1
    with pytest.raises(Refusal, match="cross_reference_sense_not_projected"):
        site_export.project_site_card(record, decision_file_sha256="0" * 64)


@pytest.mark.parametrize(
    "change",
    [
        {"target": "трамвай"},
        {"definition": "Інше тлумачення."},
        {"source": "sum11", "definition_locator": "sum11:54300 [34:177]"},
        {"id": None},
        {"definition_locator": "sum20_mirror_articles:1 [34:177]"},
    ],
    ids=lambda change: next(iter(change)),
)
def test_a_reference_without_its_own_source_is_refused(change: dict[str, Any]) -> None:
    """Defect class: the found meaning belongs to another word, was changed, or has no article of its own."""
    record = _metro()
    record["senses"][0]["cross_reference"]["meanings"][0].update(change)
    with pytest.raises(Refusal, match="cross_reference_sense_not_projected"):
        site_export.validate_finished_card_sources(record)


@pytest.mark.parametrize("change", [{"status": "missing"}, {"meanings": []}], ids=["missing", "empty"])
def test_a_pointer_without_any_meaning_is_refused(change: dict[str, Any]) -> None:
    """Defect class: a finished card leads the learner to a word whose meaning was not found."""
    record = _metro()
    record["senses"][0]["cross_reference"].update(change)
    with pytest.raises(Refusal, match="cross_reference_sense_not_projected"):
        site_export.validate_finished_card_sources(record)


def _cell(record: dict[str, Any]) -> dict[str, Any]:
    return record["paradigm"]["own_columns"][0]["sections"]["inf"][0]


def _pronoun() -> dict[str, Any]:
    """`я` as compiled: ULIF prints «до ме́не» beside the bare `мене́` of the same cell."""
    record = _valid_word_card_v3()
    bare = {"state": "marked", "readings": [{"reading": "мене́", "evidence": ["ulif_forms:4351972"]}]}
    after = {"state": "marked", "readings": [{"reading": "до ме́не", "evidence": ["ulif_forms:4351973"]}]}
    _cell(record)["forms"] = [
        {"origin": "vesum", "plain": "мене", "vesum_form_id": 6863509, "stress": bare},
        {
            "origin": "synthesized",
            "plain": "до мене",
            "vesum_form_id": None,
            "rule": "ulif_prepositional_variant",
            "condition": "з прийменником",
            "stress": after,
        },
    ]
    return record


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"rule": "guessed"},
        {"condition": None},
        {"plain": "до тебе"},
        {"stress": {"state": "marked", "readings": [{"reading": "до ме́не", "evidence": ["ulif_paradigm"]}]}},
    ],
    ids=["sourced", "unknown_rule", "no_condition", "other_word", "no_ulif_row"],
)
def test_a_form_after_a_preposition_needs_its_rule_and_its_evidence(change: dict[str, Any]) -> None:
    """Defect class: a sourced «до ме́не» refuses the whole pronoun, or an unsourced one passes with it."""
    record = _pronoun()
    _cell(record)["forms"][1].update(change)
    if not change:
        site_export.validate_finished_card_sources(record)
        return
    with pytest.raises(Refusal, match="forms_source_missing"):
        site_export.validate_finished_card_sources(record)


def test_a_form_whose_stress_the_sources_dispute_is_refused() -> None:
    """Defect class: `себе` reaches the page with «до се́бе» alone, although ULIF prints «до́ себе»."""
    record = _pronoun()
    _cell(record)["forms"][1]["stress"]["source_disagreement"] = {"ulif_readings": ["до́ себе"]}
    with pytest.raises(Refusal, match="form_stress_sources_disagree"):
        site_export.validate_finished_card_sources(record)


def test_only_an_optional_form_may_stand_without_an_attested_stress() -> None:
    """Defect class: `почитано` refuses the whole card, gets a guessed stress or loses its mark as unattested,
    or a required form passes without a stress."""
    record = _valid_word_card_v3()
    cell = _cell(record)
    form = {"origin": "vesum", "plain": "почитано", "vesum_form_id": 1}
    cell.update(obligation="optional", forms=[{**form, "stress": {"state": "unresolved:ulif_slot_omitted"}}])
    tables = site_export.project_site_card(record, decision_file_sha256="0" * 64)["forms"]["tables"]
    shown = tables[0]["rows"][0]["cells"][0]
    assert (shown["obligation"], shown["forms"][0]["display"]) == ("optional", "почитано")
    assert (shown["forms"][0]["stress_state"], shown["forms"][0]["stress_evidence"]) == (
        "unresolved:ulif_slot_omitted",
        [],
    )
    for obligation, state in (
        ("required", "unresolved:ulif_slot_omitted"),
        ("conditional_required", "unresolved:ulif_slot_omitted"),
        ("optional", "unresolved:dictionary_stress_conflict"),
    ):
        cell.update(obligation=obligation, forms=[{**form, "stress": {"state": state}}])
        with pytest.raises(Refusal, match="form_stress_source_missing"):
            site_export.validate_finished_card_sources(record)


def test_the_impersonal_form_of_a_chosen_homonym_keeps_the_stress_that_ulif_prints() -> None:
    """Defect class: `да́но` counts as unattested, because ULIF files it under past tense and VESUM does not."""

    rows = [{"id": 907391, "form": "дано", "stressed": "да́но", "tags": ["past", "impers"], "variant": 1}]
    matched = StressContext._filter_rows(rows, "дано", "verb:perf:impers")
    assert [row["id"] for row in matched] == [907391]
    assert StressContext._filter_rows(rows, "дано", "verb:perf:past:n") == []


def test_the_word_above_a1_reaches_the_page_with_its_meaning_or_the_card_is_refused() -> None:
    """Defect class: the page shows a sentence with a word above A1 and does not say so, or cannot find the word in it."""
    record = _valid_word_card_v3()
    [example] = [ex for ex in record["examples"] if ex["state"] == "admitted"]
    gloss = {"lemma": "вікно", "definition": "(отвір)", "definition_locator": "x", "source": "ulif_dictua_entries"}
    example["text"] = "Я його у ві́кно бачила."
    example["above_level"] = {"word": "вікно", "recognisable": False, "gloss": gloss}
    [shown] = site_export.project_site_card(record, decision_file_sha256="0" * 64)["examples"]
    assert shown["above_level"]["text_parts"] == ["Я його у ", "ві́кно", " бачила."]
    assert shown["above_level"]["gloss"]["definition"] == "(отвір)" and shown["above_level"]["gloss"]["source_label"]
    gloss["pointer"] = {"text": "див. віконце", "source": "sum20_articles", "target": "віконце", "locator": "x"}
    [shown] = site_export.project_site_card(record, decision_file_sha256="0" * 64)["examples"]
    assert shown["above_level"]["gloss"]["pointer"]["text"] == "див. віконце"
    assert "СУМ-20" in shown["above_level"]["gloss"]["pointer"]["source_label"]
    for key in gloss.keys() - {"pointer"}:
        example["above_level"]["gloss"] = {k: v for k, v in gloss.items() if k != key}
        with pytest.raises(Refusal, match="marked_word_meaning_missing"):
            site_export.project_site_card(record, decision_file_sha256="0" * 64)
    example["above_level"] = {"word": "джміль", "recognisable": False, "gloss": gloss}
    with pytest.raises(Refusal, match="marked_word_not_in_the_sentence"):
        site_export.project_site_card(record, decision_file_sha256="0" * 64)


def _tatoeba() -> dict[str, Any]:
    """`лінивий` has an example from Tatoeba, here on the fixture card."""
    record = _valid_word_card_v3()
    [example] = [ex for ex in record["examples"] if ex["state"] == "admitted"]
    example["text"] = "Він розумний, але лінивий."
    sha256 = text_sha256(example["text"])
    example["passage"] = {"table": "tatoeba", "id": 6928296, "span": [0, 26], "chunk_sha256": sha256}
    example["attribution"] = "Tatoeba, речення 6928296, deniko, CC BY 2.0 FR"
    example["tatoeba"] = {
        "id": 6928296,
        "chunk_sha256": sha256,
        "contributor": "deniko",
        "license": "CC BY 2.0 FR",
        "native_language": "ukr",
        "origin": "translation",
        "trail": [{"id": 6928296, "lang": "ukr"}, {"id": 2460180, "lang": "eng", "original": True}],
    }
    return record


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"tatoeba": None},
        {"contributor": ""},
        {"contributor": "brambury"},
        {"license": "CC0"},
        {"id": 1, "trail": [{"id": 1, "lang": "ukr", "original": True}], "origin": "original"},
    ],
    ids=["sourced", "no_row", "no_contributor", "credit_names_another", "other_licence", "other_sentence"],
)
def test_a_tatoeba_sentence_needs_its_contributor_and_its_licence(change: dict[str, Any]) -> None:
    """Defect class: a sentence under CC BY goes out without the contributor, or with the credit of another sentence."""
    record = _tatoeba()
    [example] = [ex for ex in record["examples"] if ex["state"] == "admitted"]
    if "tatoeba" in change:
        del example["tatoeba"]
    else:
        example["tatoeba"].update(change)
    if "id" in change:
        example["attribution"] = "Tatoeba, речення 1, deniko, CC BY 2.0 FR"
    if change:
        with pytest.raises(Refusal, match="tatoeba_credit_missing"):
            site_export.validate_finished_card_sources(record)
        return
    [shown] = site_export.project_site_card(record, decision_file_sha256="0" * 64)["examples"]
    assert shown["source_label"] == "Tatoeba, речення 6928296, deniko, CC BY 2.0 FR"
    assert shown["tatoeba"] == {"contributor": "deniko", "license": "CC BY 2.0 FR"}


def test_a_form_that_only_ulif_prints_names_its_own_row() -> None:
    """Defect class: `лю́ті` refuses the whole card, or a form without a row, or with the stress of another row, passes."""
    record = _valid_word_card_v3()
    stress = {"state": "marked", "readings": [{"reading": "лю́ті", "evidence": ["ulif_forms:1890796"]}]}
    form = {"origin": "ulif", "plain": "люті", "vesum_form_id": None, "ulif_form_id": 1890796, "stress": stress}
    _cell(record)["forms"].append(form)
    table = site_export.project_site_card(record, decision_file_sha256="0" * 64)["forms"]["tables"][0]
    shown = table["rows"][0]["cells"][0]["forms"][-1]
    assert (shown["display"], shown["origin"], shown["ulif_form_id"]) == ("лю́ті", "ulif", 1890796)
    one_syllable = {"stress": {"state": "none", "readings": []}}
    for change in ({"ulif_form_id": None, **one_syllable}, {"ulif_form_id": 1890797}, {"origin": "guessed"}):
        _cell(record)["forms"][-1] = {**form, **change}
        with pytest.raises(Refusal, match="forms_source_missing"):
            site_export.validate_finished_card_sources(record)


KYIV = "wc_ezw2j6fng108"


def _make_name(note: str) -> Callable[[dict[str, Any]], None]:
    """`Київ` as compiled: no meaning, no example, no decision. Only its forms are those of the fixture."""

    def edit(record: dict[str, Any]) -> None:
        ulif = {"ulif_entry_id": 13603, "headword": "Ки́їв", "label": "іменник чоловічого роду", "sha256": "3" * 64}
        citation = [2551919, "noun:inanim:m:v_naz:prop:geo"]
        record["identity"].update(
            ulif=ulif, vesum_citation=citation, dictionary=dict.fromkeys(record["identity"]["dictionary"])
        )
        record.update(card_kind="name", senses=[], examples=[], views={"a1": {"sense_id": None, "lesson": 2}})
        record["name_kind"] = {
            "label": "географічна назва",
            "source": "vesum:2551919 noun:inanim:m:v_naz:prop:geo",
            "note": note,
            "note_source": "ulif_dictua_entries:13603 sense_gloss",
        }

    return edit


def test_a_name_is_exported_from_the_word_list_without_a_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a finished name has no decision, so it is neither exported nor listed as refused; its linked form
    counts as a name; or an unfinished name vanishes without a word."""
    monkeypatch.setitem(WORDS, KYIV, "Київ")
    rows = [*ROWS, *({"card_id": i, "word": w, "kind": "name"} for i, w in ((KYIV, "Київ"), ("wc_usa", "США")))]
    rows.append({"card_id": "wc_form", "word": "Києві", "kind": "name", "form_of": KYIV})
    doc = json.loads(
        _export(
            tmp_path,
            monkeypatch,
            [CONTROL, KYIV],
            rows,
            edits={KYIV: _make_name("(столиця Україні)")},
            waiting={"wc_usa": ["required_stress_unresolved"]},
            undecided={KYIV},
        )
    )
    with pytest.raises(Refusal, match="no_card_exported"):  # every decision is outdated: no document of names alone
        edits = {KYIV: _make_name("(столиця Україні)"), CONTROL: _lose_ulif}
        _export(tmp_path, monkeypatch, [CONTROL, KYIV], rows, edits=edits, undecided={KYIV})
    [name] = [card for card in doc["cards"] if card["card_id"] == KYIV]
    assert name["card_kind"] == "name" and name["slug"] == "київ" and name["forms"]["tables"]
    assert not {"meaning", "examples"} & set(name) and "decision" not in name["provenance"]
    assert [(r["word"], r["reason"]) for r in doc["refused"]] == [
        ("США", "name_card_not_finished:required_stress_unresolved")
    ]


@pytest.mark.parametrize(
    "doc",
    [
        [],
        {"rows": {}},
        {"rows": [None]},
        {"rows": [{"word": "Київ", "kind": "name"}]},
        {"rows": [{"card_id": "wc_form", "word": "Києві", "form_of": []}]},
    ],
)
def test_a_malformed_word_list_is_refused_by_name(tmp_path: Path, doc: object) -> None:
    """Defect class: a broken word list ends in a traceback, or a name without an ID is passed over."""
    path = tmp_path / "words.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(Refusal, match="word_list_malformed"):
        site_export._word_rows(path)


@pytest.mark.parametrize(
    ("note", "shown"),
    [("(місто в Україні)", "(місто в Україні)"), ("(столиця Україні)", None), ("(географічна назва)", None)],
    ids=["printed", "misprint", "repeats_the_label"],
)
def test_the_kind_of_a_name_is_shown_as_its_sources_print_it(note: str, shown: str | None) -> None:
    """Defect class: the page prints the misprint of УМІФ or says the kind twice, or the kind belongs to another entry."""
    record = _valid_word_card_v3()
    _make_name(note)(record)
    kind = site_export.project_site_card(record, decision_file_sha256=None)["name_kind"]
    assert (kind["label"], kind.get("note")) == ("географічна назва", shown)
    for change, code in (
        ({"source": "vesum:1 noun:inanim:m:v_naz:prop:geo"}, "name_kind_source_missing"),
        ({"label": None}, "name_kind_source_missing"),
        ({"note_source": "ulif_dictua_entries:1 sense_gloss"}, "name_note_source_missing"),
    ):
        broken = {**record, "name_kind": {**record["name_kind"], **change}}
        with pytest.raises(Refusal, match=code):
            site_export.validate_finished_card_sources(broken)


def _sense(
    sense_id: str,
    number: int | str,
    definition: str,
    locator: str,
    *,
    ws: str | None = None,
    reason: str | None = None,
    parent: str | None = None,
    qualifier: str = "",
    partner_ref: dict[str, Any] | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "sense_id": sense_id,
        "number": number,
        "qualifier": qualifier,
        "definition": definition,
        "definition_locator": locator,
        "lasting": {
            "sense_id": ws,
            "reason": reason,
            "parent_sense_id": parent,
            "locator": locator,
            "definition_sha256": text_sha256(sense_identity.normal(definition)),
        },
    }
    if partner_ref is not None:
        item["partner_ref"] = partner_ref
    return item


def _with_attached_senses(senses: list[dict[str, Any]], *, chosen: str) -> dict[str, Any]:
    record = _valid_word_card_v3()
    record["senses"] = senses
    record["views"]["a1"]["sense_id"] = chosen
    record["examples"][0]["sense_id"] = chosen
    return record


def test_canonical_sense_ids_survive_when_local_dictionary_numbering_shifts() -> None:
    """Defect class: when a new dictionary snapshot inserts a sense and shifts local numbering (s1 -> s2,
    s1.1 -> s2.1, s2 -> s3), exported senses or admitted examples lose or reassign their durable ws_ IDs."""
    primary_def = "Сприймати очима, спостерігати."
    sub_def = "Зустрічати кого-небудь; мати особисту зустріч із кимсь."
    second_def = "Добре розуміти, усвідомлювати."
    inserted_def = "Сприймати зором."

    snap1 = _with_attached_senses(
        [
            {
                "sense_id": "s1",
                "number": 1,
                "qualifier": "кого, що.",
                "definition": primary_def,
                "definition_locator": "sum20_mirror_articles:5703 [100:130]",
            },
            {
                "sense_id": "s1.1",
                "number": "1.1",
                "qualifier": "",
                "definition": sub_def,
                "definition_locator": "sum20_mirror_articles:5703 [200:255]",
            },
            {
                "sense_id": "s2",
                "number": 2,
                "qualifier": "",
                "definition": second_def,
                "definition_locator": "sum20_mirror_articles:5703 [300:330]",
            },
        ],
        chosen="s1",
    )
    minted_ids = iter(["ws_aaaaaaaaaaa1", "ws_aaaaaaaaaaa2", "ws_aaaaaaaaaaa3"])
    registry = sense_identity.update(sense_identity.empty(), [snap1], choose=lambda: next(minted_ids))
    sense_identity.attach(registry, snap1)
    card1 = site_export.project_site_card(snap1, decision_file_sha256="0" * 64)

    # Snapshot 2 inserts a new meaning at #1, shifting local display numbering: s1 -> s2, s1.1 -> s2.1, s2 -> s3.
    snap2 = _with_attached_senses(
        [
            {
                "sense_id": "s1",
                "number": 1,
                "qualifier": "",
                "definition": inserted_def,
                "definition_locator": "sum20_mirror_articles:5703 [35:51]",
            },
            {
                "sense_id": "s2",
                "number": 2,
                "qualifier": "кого, що.",
                "definition": primary_def,
                "definition_locator": "sum20_mirror_articles:5703 [458:488]",
            },
            {
                "sense_id": "s2.1",
                "number": "2.1",
                "qualifier": "",
                "definition": sub_def,
                "definition_locator": "sum20_mirror_articles:5703 [727:782]",
            },
            {
                "sense_id": "s3",
                "number": 3,
                "qualifier": "",
                "definition": second_def,
                "definition_locator": "sum20_mirror_articles:5703 [1277:1307]",
            },
        ],
        chosen="s2",
    )
    sense_identity.attach(registry, snap2)
    card2 = site_export.project_site_card(snap2, decision_file_sha256="0" * 64)

    assert (card1["meaning"]["sense_id"], card2["meaning"]["sense_id"]) == ("s1", "s2")
    assert card1["meaning"]["canonical_sense_id"] == card2["meaning"]["canonical_sense_id"] == "ws_aaaaaaaaaaa1"
    assert card2["meaning"]["sense_identity"] == {
        "sense_id": "ws_aaaaaaaaaaa1",
        "reason": None,
        "parent_sense_id": None,
        "article": {
            "table": "sum20_mirror_articles",
            "id": 5703,
            "sha256": snap2["identity"]["dictionary"]["sha256"],
        },
        "partition": "article",
        "locator": "sum20_mirror_articles:5703 [458:488]",
        "definition_sha256": text_sha256(sense_identity.normal(primary_def)),
    }
    assert (card1["examples"][0]["sense_id"], card2["examples"][0]["sense_id"]) == ("s1", "s2")
    assert card1["examples"][0]["canonical_sense_id"] == card2["examples"][0]["canonical_sense_id"] == "ws_aaaaaaaaaaa1"
    assert card2["examples"][0]["sense_identity"] == card2["meaning"]["sense_identity"]

    other1 = {s["sense_id"]: s for s in card1["meaning"]["other_senses"]}
    other2 = {s["sense_id"]: s for s in card2["meaning"]["other_senses"]}
    assert other1["s1.1"]["canonical_sense_id"] == other2["s2.1"]["canonical_sense_id"] == "ws_aaaaaaaaaaa2"
    assert other2["s2.1"]["sense_identity"]["parent_sense_id"] == "ws_aaaaaaaaaaa1"
    assert other1["s2"]["canonical_sense_id"] == other2["s3"]["canonical_sense_id"] == "ws_aaaaaaaaaaa3"
    # The newly inserted meaning has not been allocated yet: explicitly reported as unresolved, never guessed.
    assert other2["s1"]["canonical_sense_id"] is None
    assert other2["s1"]["sense_identity"]["reason"] == "not_allocated"
    assert other2["s1"]["sense_identity"]["locator"] == "sum20_mirror_articles:5703 [35:51]"


def test_partner_ref_sense_retains_its_own_article_and_partition_provenance() -> None:
    """Defect class: a «Док. до X» sense read from a partner verb's article loses its partner article/partition
    in exported sense_identity provenance."""
    partner_sha = "a" * 64
    partner_ref = {
        "target": "бачити",
        "target_source": "sum20_articles",
        "target_id": 9102,
        "target_sha256": partner_sha,
        "target_partition": "homonym:2",
    }
    record = _with_attached_senses(
        [
            _sense(
                "s1",
                1,
                "Сприймати очима, спостерігати.",
                "sum20_articles:9102 [12:42]",
                ws="ws_bbbbbbbbbbb1",
                partner_ref=partner_ref,
            )
        ],
        chosen="s1",
    )
    card = site_export.project_site_card(record, decision_file_sha256="0" * 64)
    ident = card["meaning"]["sense_identity"]
    assert ident["sense_id"] == "ws_bbbbbbbbbbb1"
    assert ident["article"] == {"table": "sum20_articles", "id": 9102, "sha256": partner_sha}
    assert ident["partition"] == "homonym:2"
    assert card["examples"][0]["sense_identity"] == ident


def test_unresolved_primary_sense_exports_explicit_reason_to_meaning_and_examples() -> None:
    """Defect class: an unresolved primary sense drops its explicit reason, fabricates a ws_ ID, or fails to
    propagate its unresolved state to admitted examples."""
    record = _with_attached_senses(
        [
            _sense(
                "s2",
                2,
                "Сприймати очима, спостерігати.",
                "sum20_mirror_articles:5703 [458:488]",
                ws=None,
                reason="another_homonym",
            )
        ],
        chosen="s2",
    )
    card = site_export.project_site_card(record, decision_file_sha256="0" * 64)
    assert card["meaning"]["sense_id"] == "s2"
    assert card["meaning"]["canonical_sense_id"] is None
    assert card["meaning"]["sense_identity"]["reason"] == "another_homonym"
    assert card["meaning"]["sense_identity"]["article"]["id"] == 5703
    assert card["examples"][0]["canonical_sense_id"] is None
    assert card["examples"][0]["sense_identity"]["reason"] == "another_homonym"


@pytest.mark.parametrize(
    ("mutate", "expected_code"),
    [
        (lambda r: r["senses"][0].pop("lasting"), "sense_identity_missing"),
        (lambda r: r["senses"][0]["lasting"].update(sense_id="s2", reason=None), "sense_identity_invalid"),
        (
            lambda r: r["senses"][0]["lasting"].update(sense_id="ws_5v0mwxs1yer7", reason="not_allocated"),
            "sense_identity_invalid",
        ),
        (lambda r: r["senses"][0]["lasting"].update(sense_id=None, reason=None), "sense_identity_invalid"),
        (lambda r: r["senses"][0]["lasting"].update(sense_id=None, reason="   "), "sense_identity_invalid"),
        (lambda r: r["senses"][0]["lasting"].update(parent_sense_id="s1"), "sense_identity_invalid"),
        (lambda r: r["senses"][0]["lasting"].update(parent_sense_id="ws_5v0mwxs1yer7"), "sense_identity_invalid"),
        (
            lambda r: r["senses"][0]["lasting"].update(
                sense_id=None, reason="not_allocated", parent_sense_id="ws_17wpc2ke7e00"
            ),
            "sense_identity_invalid",
        ),
        (
            lambda r: r["senses"][0]["lasting"].update(locator="sum20_mirror_articles:5703 [0:10]"),
            "sense_identity_mismatch",
        ),
        (
            lambda r: (
                r["senses"][0].update(definition_locator="sum20_mirror_articles:9999 [10:40]"),
                r["senses"][0]["lasting"].update(locator="sum20_mirror_articles:9999 [10:40]"),
            ),
            "sense_identity_mismatch",
        ),
        (lambda r: r["senses"][0]["lasting"].update(definition_sha256="0" * 64), "sense_identity_mismatch"),
        (
            lambda r: r["senses"].append(
                {
                    "sense_id": "s3",
                    "number": 3,
                    "definition": "Добре розуміти.",
                    "definition_locator": "sum20_mirror_articles:5703 [1277:1292]",
                }
            ),
            "sense_identity_missing",
        ),
        (
            lambda r: r["senses"].append(
                _sense(
                    "s3",
                    3,
                    "Добре розуміти.",
                    "sum20_mirror_articles:5703 [1277:1292]",
                    ws="ws_5v0mwxs1yer7",
                )
            ),
            "sense_identity_duplicate",
        ),
        (
            lambda r: r["senses"][0].update(
                partner_ref={"target_source": "sum11", "target_id": 1, "target_sha256": "a" * 64}
            ),
            "sense_identity_article_missing",
        ),
        (
            lambda r: r["examples"][0].update(canonical_sense_id="ws_17wpc2ke7e00"),
            "example_sense_identity_mismatch",
        ),
        (
            lambda r: r["examples"][0].update(lasting={"sense_id": "ws_17wpc2ke7e00"}),
            "example_sense_identity_mismatch",
        ),
    ],
    ids=[
        "missing_lasting",
        "local_id_as_ws",
        "both_ws_and_reason",
        "neither_ws_nor_reason",
        "blank_reason",
        "bad_parent_id",
        "self_parent_id",
        "parent_when_unresolved",
        "locator_mismatch",
        "locator_wrong_article",
        "definition_hash_mismatch",
        "secondary_sense_missing_lasting",
        "duplicate_ws_across_senses",
        "bad_partner_ref",
        "example_canonical_sense_id_mismatch",
        "example_lasting_mismatch",
    ],
)
def test_corrupted_or_mismatched_sense_identity_is_refused_fail_closed(
    mutate: Callable[[dict[str, Any]], Any], expected_code: str
) -> None:
    """Defect class: a card with missing, forged, duplicated, or mismatched sense identity metadata
    escapes fail-closed validation during site export."""
    record = _valid_word_card_v3()
    site_export.validate_finished_card_sources(record)
    mutate(record)
    with pytest.raises(Refusal, match=expected_code):
        site_export.validate_finished_card_sources(record)
