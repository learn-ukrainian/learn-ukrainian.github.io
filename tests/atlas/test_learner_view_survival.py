"""Contract of the comparison between shared word cards and the A1 learner view (#15285).

Cards come from the real converter and the real exporter, so a change in either one shows here. The fields that no
source fills yet (collocations, spelling variants, etymology) are added to the shared card by `_with`.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from scripts.atlas import learner_view_survival as survival
from scripts.atlas import word_card_resolver as resolver
from scripts.atlas.a1_v9 import sense_identity
from scripts.atlas.a1_v9 import shared_card as sc
from scripts.atlas.a1_v9.site_export import SITE_CARDS_SCHEMA, project_site_card
from scripts.atlas.a1_v9.sources import Refusal, text_sha256
from scripts.atlas.word_card_fields import FIELD_GROUPS
from tests.atlas.test_a1_v9_shared_card import DEC_SHA, WC1, WC2, WS1, _base_record

IDIOMS = {"placed": [{"key": "abc123", "entry": "море#1", "source": "ulif"}]}
Card = dict[str, Any]


def _record(**overrides: Any) -> Card:
    """The finished noun of the converter's tests, without the facts that the learner view is known to lose."""
    record = _base_record(restrictions=[])
    del record["paradigm"]["plural_note"]
    record["senses"][0]["singular_only"] = []
    return record | overrides


def _verb_record() -> Card:
    """A perfective verb with a bound partner that stands in the second column of its table."""

    def column(aspect: str, lemma: str, entry: int) -> Card:
        form = {
            "plain": lemma, "origin": "vesum", "vesum_form_id": entry * 10, "tags": "verb:inf",
            "stress": {"state": "marked", "readings": [{"reading": lemma, "evidence": [f"ulif_forms:{entry}"]}]},
        }  # fmt: skip
        cell = {
            "slot": "inf",
            "label": "інфінітив",
            "obligation": "required",
            "form_state": "attested",
            "forms": [form],
        }
        return {"aspect": aspect, "lemma": lemma, "vesum_entry_id": entry, "sections": {"inf": [cell]}}

    partner = {
        "lemma": "прилітати", "aspect": "imperf", "evidence": "sum20_mirror_articles:101 [10:39]", "state": "bound",
        "card_id": WC2,
    }  # fmt: skip
    return _record(
        headword="прилетіти",
        grammar={"pos": "verb", "pos_label": "дієслово", "aspect": "perf", "aspect_label": "доконаний вид"},
        aspect_partners=[partner],
        paradigm={
            "profile": "verb_paired",
            "own_columns": [column("perf", "прилетіти", 10)],
            "partner_columns": [column("imperf", "прилітати", 99)],
        },
    )


def _pair(record: Card, **shared_options: Any) -> tuple[Card, Card]:
    """One record on both ways: the shared card and the learner view."""
    view = project_site_card(record, decision_file_sha256=DEC_SHA)
    shared = sc.to_shared_card(record, decision_file_sha256=DEC_SHA, **shared_options)
    if shared_options.get("idioms"):
        view["idioms"] = [{"key": row["key"], "entry": row["entry"]} for row in shared_options["idioms"]["placed"]]
    return shared, view


def _site(*views: Card, **more: Any) -> Card:
    return {"schema": SITE_CARDS_SCHEMA, "cards": list(views), **more}


def _with(shared: Card, field: str, value: Any, *, subject: str = WC1, norm: str = "x", source: str = "sum20") -> Card:
    """The shared card with one more sourced value."""
    card = copy.deepcopy(shared)
    template = next(a for a in card["assertions"] if a["field"] == "pos")
    kind = "sense" if subject.startswith("ws_") else "card"
    row = template | {
        "assertion_id": resolver.aid(source, "test@1", "test:1", {"id": subject}, field, norm, "1"),
        "subject": {"kind": kind, "id": subject}, "field": field, "value": value, "value_norm": norm,
        "source_id": source, "independence_group": f"G-{source}",
    }  # fmt: skip
    card["assertions"].append(row)
    resolver._recompute(card)
    return card


def _without(shared: Card, field: str) -> Card:
    """The shared card as the converter leaves it when no frozen source holds the field."""
    card = copy.deepcopy(shared)
    card["assertions"] = [a for a in card["assertions"] if a["field"] != field]
    card["links"] = [link for link in card["links"] if link["type"] != field]
    card["field_ledger"]["dispositions"][field] = "not_in_frozen_inputs"
    resolver._recompute(card)
    return card


def _rows(shared: Card, view: Card, field: str, subject: str | None = None) -> list[Card]:
    world = survival._World({shared["card_id"]: shared}, _site(view))
    rows = survival.classify_card(shared, view, world)
    return [row for row in rows if row["field"] == field and subject in (None, row["subject"])]


def _causes(shared: Card, view: Card, field: str, subject: str | None = None) -> set[str]:
    return {row["root_cause"] for row in _rows(shared, view, field, subject)}


def _codes(rows: list[Card]) -> set[str]:
    return {code for row in rows for _cause, code in row["codes"]}


def test_every_field_group_and_member_has_one_disposition_and_every_shown_field_has_a_check() -> None:
    """Defect class: a field group or member without a disposition, or a field called shown that nothing compares."""
    assert set(survival.FIELD_DISPOSITIONS) == set(FIELD_GROUPS) and len(FIELD_GROUPS) == 27
    for group, members in FIELD_GROUPS.items():
        entry = survival.FIELD_DISPOSITIONS[group]
        assert set(entry.get("members", {})) <= set(members)
        for field in (group, *members):
            disposition = survival.disposition_of(field)
            assert disposition in survival.DISPOSITIONS
            shown = disposition in (survival.CARRIED, survival.PROJECTED)
            # Homographs are links between cards; `stress_variant_of`, `mwe_form` and the like never occur at A1.
            assert not shown or field in survival.CHECKS or field in ("homograph_of", "stress_variant_of", "mwe_form")
            assert shown or field not in survival.CHECKS


def _regional() -> tuple[Card, Card, str, str | None]:
    return *_pair(_record()), "regional", WS1


def _two_stresses() -> tuple[Card, Card, str, str | None]:
    readings = [{"reading": r, "evidence": ["ulif_forms:101"]} for r in ("мо́ре", "море́")]
    shared, view = _pair(_record(stress={"state": "marked", "readings": readings}))
    assert [r["reading"] for r in view["stress"]["readings"]] == ["мо́ре", "море́"]
    return shared, view, "stress", None


def _aspect_partner() -> tuple[Card, Card, str, str | None]:
    return *_pair(_verb_record()), "aspect_pair", None


def _governed_case() -> tuple[Card, Card, str, str | None]:
    return *_pair(_record()), "government", WS1


@pytest.mark.parametrize("fixture", [_regional, _two_stresses, _aspect_partner, _governed_case])
def test_shown_field_survives_and_its_absence_is_a_missing_source(
    fixture: Callable[[], tuple[Card, Card, str, str | None]],
) -> None:
    """Defect class: a surviving dialect label, stress variant, aspect pair or government reported as lost, or the
    absence of its source reported as an extraction gap."""
    shared, view, field, subject = fixture()
    assert _causes(shared, view, field, subject) == {survival.SURVIVED}
    group = survival.GROUP_OF[field]
    bare = _without(shared, field)
    world = survival._World({WC1: bare}, _site(view))
    rows = [r for r in survival.classify_card(bare, view, world) if r["group"] == group]
    if field == "regional":  # the group falls back to its first field, which the converter marks as not available
        rows = [r for r in rows if r["field"] == "heritage_status"]
    assert rows and {r["root_cause"] for r in rows} == {survival.MISSING_SOURCE}


def test_collocations_and_idioms_never_stand_in_for_each_other() -> None:
    """Defect class: a collocation of one meaning counted as an idiom, or an idiom as a collocation."""
    shared, view = _pair(_record(), idioms=IDIOMS)
    assert _causes(shared, view, "idioms", WC1) == {survival.SURVIVED}
    assert _causes(shared, view, "collocations") == {survival.MISSING_SOURCE}
    linked = _with(shared, "collocations", "Чорне море", subject=WS1)
    assert _codes(_rows(linked, view, "collocations", WS1)) == {"collocations_not_yet_exported"}
    assert _causes(linked, view, "collocations", WS1) == {survival.GAP}
    assert _rows(linked, view, "idioms") == _rows(shared, view, "idioms")
    del view["idioms"]
    assert _codes(_rows(linked, view, "idioms", WC1)) == {"idiom_dropped"}


def test_spelling_variants_and_inflected_forms_never_stand_in_for_each_other() -> None:
    """Defect class: another spelling of the word counted as a form of its paradigm, or the other way round."""
    shared, view = _pair(_record())
    assert _causes(shared, view, "spelling_variants") == {survival.MISSING_SOURCE}
    variant = _with(shared, "spelling_variants", "морє")
    assert _causes(variant, view, "spelling_variants") == {survival.GAP}
    assert _rows(variant, view, "paradigm") == _rows(shared, view, "paradigm")
    view["forms"]["tables"] = []
    assert "form_dropped" in _codes(_rows(variant, view, "paradigm"))
    assert _codes(_rows(variant, view, "spelling_variants")) == {"spelling_variants_not_yet_exported"}


def test_dispute_between_sources_stays_a_conflict_although_the_page_shows_a_reading() -> None:
    """Defect class: an unresolved source conflict hidden behind the one reading that the learner sees."""
    shared, view = _pair(_record())
    disputed = _with(shared, "stress", "море́", norm="море́")
    assert _causes(disputed, view, "stress") == {survival.CONFLICT}
    report = survival.compare([disputed], _site(view))
    assert report["fields"]["stress"]["conflicts_in_all_shared_cards"] == 1
    assert report["fields"]["stress"]["outcomes"][survival.SURVIVED] == 0


def test_choice_for_learners_is_never_reported_as_a_loss() -> None:
    """Defect class: an intentional learner omission misreported as an extraction gap or a missing source."""
    shared, view = _pair(_record())
    told = _with(shared, "etymology", "праслов'янське", norm="x")
    assert _causes(told, view, "etymology") == {survival.OMITTED}
    assert _causes(shared, view, "etymology") == {survival.MISSING_SOURCE}
    grammar = _rows(shared, view, "grammar")
    assert grammar[0]["codes"] == [(survival.OMITTED, "dictionary_header")]
    # The withheld header does not hide the grammar that the learner does see.
    assert grammar[0]["root_cause"] == survival.SURVIVED
    # So are government and labels of the dictionary header, and a linked form without a page of its own.
    assert _rows(shared, view, "government", WC1)[0]["codes"] == [(survival.OMITTED, "dictionary_header")]
    assert _rows(shared, view, "regional", WC1)[0]["codes"] == [(survival.OMITTED, "dictionary_header")]
    linked = sc.to_shared_card(_record(), linked_forms=[{"card_id": WC2, "word": "моря"}], decision_file_sha256=DEC_SHA)
    assert _causes(linked, view, "linked_forms") == {survival.OMITTED}


def _clear(*path: str) -> Callable[[Card], None]:
    def change(view: Card) -> None:
        for key in path[:-1]:
            view = view[key]
        view[path[-1]] = type(view[path[-1]])()

    return change


def _drop_identity(view: Card) -> None:
    view["meaning"]["canonical_sense_id"] = None


def _drop_identity_of_example(view: Card) -> None:
    view["examples"][0]["canonical_sense_id"] = None


def _drop_attribution(view: Card) -> None:
    view["examples"][0]["attribution"] = ""


def _change_parent(view: Card) -> None:
    view["meaning"]["sense_identity"]["parent_sense_id"] = WS1[:-1] + "z"


def _change_condition(view: Card) -> None:
    view["forms"]["tables"][0]["rows"][0]["cells"][0]["forms"][0]["condition"] = "x"


def _drop_one_reading(view: Card) -> None:
    view["stress"]["readings"].pop()


@pytest.mark.parametrize(
    ("field", "damage", "code"),
    [
        ("government", _clear("meaning", "government"), "government_dropped"),
        ("definition_uk", _drop_identity, "sense_identity_dropped"),
        ("definition_uk", _clear("meaning", "definition"), "definition_changed"),
        ("definition_uk", _clear("meaning", "other_senses"), "sense_dropped"),
        ("diminutives", _clear("meaning", "other_senses"), "sense_dropped"),
        ("examples", _clear("examples"), "example_dropped"),
        ("examples", _drop_identity_of_example, "sense_identity_dropped"),
        ("examples", _drop_attribution, "attribution_dropped"),
        ("definition_uk", _change_parent, "parent_identity_dropped"),
        ("sense_label", _clear("meaning", "qualifier"), "label_dropped"),
        ("regional", _clear("meaning", "qualifier"), "label_dropped"),
        ("style", _clear("meaning", "qualifier"), "label_dropped"),
        ("stress", _drop_one_reading, "stress_reading_dropped"),
        ("paradigm", _clear("forms", "tables"), "form_dropped"),
        ("paradigm", _change_condition, "form_dropped"),
        ("spelling", _clear("headword"), "spelling_dropped"),
        ("pos", _clear("grammar", "pos"), "pos_dropped"),
        ("gender", _clear("grammar", "gender"), "gender_dropped"),
        ("grammar", _clear("grammar", "animacy"), "grammar_animacy_dropped"),
        ("grammatical_label", _clear("provenance", "ulif_entries"), "ulif_label_dropped"),
    ],
)
def test_value_dropped_on_the_way_to_learners_is_an_extraction_gap(
    field: str, damage: Callable[[Card], None], code: str
) -> None:
    """Defect class: a value that the shared card holds and the exporter loses goes unreported, or is excused."""
    shared, view = _pair(_record())
    assert code not in _codes(_rows(shared, view, field))
    damage(view)
    hit = [row for row in _rows(shared, view, field) if (survival.GAP, code) in row["codes"]]
    assert hit and {row["root_cause"] for row in hit} == {survival.GAP}
    assert {row["stage"] for row in hit} == {"shared_to_learner"}


def test_every_grammar_fact_that_the_exporter_leaves_out_is_reported_by_name() -> None:
    """Defect class: a grammar fact of the shared card that the learner view has no key for passes as shown, be it a
    known one, one that somebody adds later, or the second one on the same card."""
    facts = {
        "number": "тільки множина (множинний іменник)",
        "pron_type": ["присвійний"],
        "conj_type": "сурядний",
        "reflexive": {"lemma": "датися", "evidence": "slovnyk_me_entries:1 [0:1]"},
        "added_later": "x",
    }
    record = _record(restrictions=[{"kind": "singularia_tantum"}])
    record["grammar"] |= facts
    record["paradigm"]["plural_note"] = "УМІФ не подає форм множини"
    row = _rows(*_pair(record), "grammar")[0]
    lost = {f"grammar_{key}_not_exported" for key in (*facts, "restrictions", "plural_note")}
    assert row["root_cause"] == survival.GAP and _codes([row]) == lost | {"dictionary_header"}
    assert row["values"] == {survival.GAP: 1, survival.OMITTED: 1}
    # Empty facts and the notes of the builder are no losses.
    record = _record()
    record["grammar"] |= {"number": None, "pron_type": [], "comparison": {"state": "omitted"}}
    assert _codes(_rows(*_pair(record), "grammar")) == {"dictionary_header"}


def test_number_mark_printed_above_a_meaning_is_reported_when_the_page_loses_it() -> None:
    """Defect class: a meaning that exists only in one number is shown as if it had both."""
    record = _record()
    record["senses"][0]["singular_only"] = ["sum20_articles:55 [18:28]"]
    assert _codes(_rows(*_pair(record), "definition_uk", WS1)) == {"singular_only_not_shown"}
    record["senses"][0]["qualifier"] = "тільки одн., перен., діал."
    assert _causes(*_pair(record), "definition_uk", WS1) == {survival.SURVIVED}


def test_meaning_that_a_definition_points_to_is_expected_for_the_chosen_meaning_only() -> None:
    """Defect class: the explained word behind «Зменш. до …» disappears unnoticed from the chosen meaning, or its
    absence from another meaning, where the page never prints it, is called a loss."""
    record = _record()
    first, second = record["senses"]
    shared, view = _pair(record)
    other = _rows(shared, view, "definition_uk", second["lasting"]["sense_id"])[0]
    assert other["root_cause"] == survival.SURVIVED
    assert other["codes"] == [(survival.OMITTED, "pointed_meaning_of_another_meaning")]
    first["definition"], first["cross_reference"] = second["definition"], second["cross_reference"]
    first["lasting"]["definition_sha256"] = second["lasting"]["definition_sha256"]
    shared, view = _pair(record)
    assert _rows(shared, view, "definition_uk", WS1)[0]["codes"] == []
    del view["meaning"]["references"]
    assert _codes(_rows(shared, view, "definition_uk", WS1)) == {"pointed_meaning_dropped"}


def test_second_aspect_partner_and_second_government_frame_do_not_hide_behind_the_first() -> None:
    """Defect class: one shown value of a field excuses the loss of another value of the same field."""
    record = _verb_record()
    record["aspect_partners"].append(record["aspect_partners"][0] | {"lemma": "долітати", "card_id": None})
    row = _rows(*_pair(record), "aspect_pair")[0]
    # The link between the two cards repeats the first partner and is no third value.
    assert row["root_cause"] == survival.GAP and row["values"] == {survival.SURVIVED: 1, survival.GAP: 1}
    shared, view = _pair(_record())
    view["meaning"]["government"] = "чогось"
    assert _causes(shared, view, "government", WS1) == {survival.GAP}


def test_word_that_a_definition_points_to_is_found_under_its_stress_mark() -> None:
    """Defect class: a diminutive or job name reported as lost because the dictionary prints its stress."""
    record = _record()
    sense = record["senses"][1]
    sense["definition"] = "Зменш.-пестл. до ді́д 1."
    sense["lasting"]["definition_sha256"] = text_sha256(sense_identity.normal(sense["definition"]))
    shared, view = _pair(record)
    ws = sense["lasting"]["sense_id"]
    assert _causes(shared, view, "diminutives", ws) == {survival.SURVIVED}
    view["meaning"]["other_senses"][0]["definition"] = "Зменш.-пестл. до ба́ба 1."
    assert _codes(_rows(shared, view, "diminutives", ws)) == {"pointed_word_dropped"}


def _inventory() -> tuple[list[Card], Card]:
    """Six cards of five spellings, two of them published."""
    records = []
    for index, word in enumerate(("море", "коса", "коса", "небо", "річка", "гора")):
        record = _record(card_id=f"{WC1[:-1]}{'defghj'[index]}", headword=word)
        for number, sense in enumerate(record["senses"]):
            sense["lasting"]["sense_id"] = f"{WS1[:-2]}{'defghj'[index]}{number + 2}"
        if word == "гора":
            record["senses"][1]["lasting"] = {"sense_id": None, "reason": "not_allocated"}
        records.append(record)
    forms = [{"card_id": f"{WC2[:-2]}z{n}", "word": w} for n, w in enumerate(("моря", "морю", "небо"), start=2)]
    shared = sc.convert_build(
        records,
        linked_forms_by_card={records[0]["card_id"]: forms},
        decision_shas={record["card_id"]: DEC_SHA for record in records},
    )
    views = [project_site_card(record, decision_file_sha256=DEC_SHA) for record in records[:2]]
    refused = [{"card_id": records[2]["card_id"], "word": "коса", "reason": "decided_card_not_finished:held:х,коса"}]
    return shared, _site(*views, refused=refused)


def test_lemmas_homonyms_linked_forms_senses_and_published_cards_are_five_different_counts() -> None:
    """Defect class: one denominator standing in for another, or a linked form or homonym counted as a lemma."""
    shared, site = _inventory()
    counts = survival.compare(shared, site)["denominators"]
    assert (counts["shared_cards"], counts["published_cards"]) == (6, 2)
    assert counts["all_shared"] == {
        "unique_lemmas": 5,
        "homonyms": 2,
        "linked_forms": 3,
        "senses": 11,
        "senses_without_lasting_id": 1,
    }
    assert counts["published"] == {
        "unique_lemmas": 2,
        "homonyms": 0,
        "linked_forms": 3,
        "senses": 4,
        "senses_without_lasting_id": 0,
    }


def test_two_cards_of_one_vesum_entry_are_joined_by_card_and_sense_identity() -> None:
    """Defect class: two homonym cards that share a VESUM entry, a spelling and their texts collapse into one, or the
    loss on one card is charged to the other."""
    shared, site = _inventory()
    shared, site = shared[1:3], _site(*(copy.deepcopy(site["cards"][1]) for _ in range(2)))
    first, second = site["cards"]
    second["card_id"] = shared[1]["card_id"]
    for index, sense in enumerate((second["meaning"], *second["meaning"]["other_senses"])):
        sense["canonical_sense_id"] = sense["sense_identity"]["sense_id"] = shared[1]["senses"][index]["sense_id"]
    second["examples"][0]["canonical_sense_id"] = second["meaning"]["canonical_sense_id"]
    assert shared[0]["key_at_creation"]["paradigm_key"] == shared[1]["key_at_creation"]["paradigm_key"]
    report = survival.compare(shared, site)
    assert report["denominators"]["published_cards"] == 2 and report["denominators"]["published"]["senses"] == 4
    # Two cards with two meanings each, and every meaning has a definition and a label.
    assert report["fields"]["definition_uk"]["outcomes"][survival.SURVIVED] == 8
    assert report["fields"]["government"]["cards_lost_on_the_way_to_learners"] == []
    second["meaning"]["government"] = ""
    lost = survival.compare(shared, site)["fields"]["government"]
    assert lost["cards_lost_on_the_way_to_learners"] == [second["card_id"]]
    # The identity of a meaning decides, not its text: the meaning of the other card is not this one.
    second["meaning"] = first["meaning"]
    assert survival.compare(shared, site)["fields"]["definition_uk"]["codes"][survival.GAP] == {
        "sense_identity_dropped": 4
    }


def test_homonyms_and_linked_forms_are_judged_by_what_the_page_can_show() -> None:
    """Defect class: an unfinished homonym called lost, or a listed or missing linked form of a repeated spelling
    judged like one that has a spelling of its own."""
    shared, site = _inventory()
    fields = survival.compare(shared, site)["fields"]["homograph_of"]
    assert fields["codes"][survival.OMITTED] == {
        "homonym_without_a_finished_card": 1,
        "linked_form_with_a_spelling_of_its_own": 1,
    }
    assert fields["codes"][survival.GAP]["linked_form_dropped"] == 1
    head = site["cards"][0]["card_id"]
    site["linked_forms"] = [{"card_id": f"{WC2[:-2]}z4", "slug": "небо", "word": "небо", "target_card_id": head}]
    listed = survival.compare(shared, site)["fields"]["homograph_of"]
    assert "linked_form_dropped" not in listed["codes"].get(survival.GAP, {})
    assert listed["values"][survival.SURVIVED] == 1


def _write(directory: Path, shared: list[Card], site: Card) -> tuple[Path, Path]:
    cards, view = directory / "shared", directory / "site" / "a1-v9-word-cards.json"
    cards.mkdir(parents=True)
    view.parent.mkdir()
    (cards / "cards.jsonl").write_text("\n".join(json.dumps(card, ensure_ascii=False) for card in shared) + "\n")
    view.write_text(json.dumps(site, ensure_ascii=False))
    return cards, view


def test_report_is_the_same_for_any_input_order_and_holds_no_dictionary_text(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a word, definition or quotation leaks into the public report, or the order of cards changes it."""
    shared, site = _inventory()
    cards, view = _write(tmp_path / "a", shared, site)
    assert survival.main(["--shared-dir", str(cards), "--site-dir", str(view.parent)]) == 0
    printed = capsys.readouterr().out
    cards, _ = _write(tmp_path / "b", shared[::-1], site)
    out = tmp_path / "report.json"
    assert survival.main(["--shared-dir", str(cards), "--site-json", str(view), "--out", str(out)]) == 0
    assert out.read_text(encoding="utf-8") == printed
    assert not re.search("[А-Яа-яІіЇїЄєҐґ]", printed)
    report = json.loads(printed)
    assert report["unpublished_cards_by_reason"] == {"decided_card_not_finished:held": 1, "no_committed_decision": 3}
    assert set(report["fields"]) == set(FIELD_GROUPS)
    assert report["source_versions"]["sources"] and len(report["learner_view_sha256"]) == 64


def test_inputs_that_cannot_be_compared_are_refused(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a report over unmatched, repeated, outdated or damaged inputs, or a report over its own input."""
    shared, view = _pair(_record())
    other = copy.deepcopy(view)
    other["provenance"]["meaning_form_link_sha256"] = "2" * 64
    stranger = view | {"card_id": WC2}
    no_outcome = shared | {"field_outcomes": []}
    for cards, site, reason in (
        ([shared], _site(other), "inputs_from_different_builds"),
        ([shared], _site(view, stranger), "learner_card_without_shared_card"),
        ([shared], _site(view, view), "site_cards_missing_or_repeated"),
        ([shared], _site(), "site_cards_missing_or_repeated"),
        ([shared, shared], _site(view), "shared_cards_missing_or_repeated"),
        ([], _site(view), "shared_cards_missing_or_repeated"),
        ([shared], _site(view) | {"schema": "other"}, "site_cards_schema_mismatch"),
        ([no_outcome], _site(view), "field_without_outcome"),
    ):
        with pytest.raises(Refusal, match=reason):
            survival.compare(cards, site)

    cards, path = _write(tmp_path, [shared], _site(view))
    for out in (path, cards / "report.json"):
        assert survival.main(["--shared-dir", str(cards), "--site-json", str(path), "--out", str(out)]) == 2
        assert "out_would_change_an_input" in capsys.readouterr().err
    assert json.loads(path.read_text()) == _site(view) and not (cards / "report.json").exists()
    assert survival.main(["--shared-dir", str(tmp_path / "none"), "--site-json", str(path)]) == 2
    assert survival.main(["--shared-dir", str(cards), "--site-dir", str(tmp_path)]) == 2
    path.write_text('{"schema": "a1-v9-site-cards.v1", "cards": [7]}')
    assert survival.main(["--shared-dir", str(cards), "--site-json", str(path)]) == 2
    assert "malformed_input:TypeError" in capsys.readouterr().err
