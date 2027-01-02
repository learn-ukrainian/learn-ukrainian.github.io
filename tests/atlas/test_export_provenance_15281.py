"""One synthetic permissions register in front of both word-card adapters (#15281).

`site_export.py` writes the A1 pages, `word_card_admission.py` with `dataset_projection.py` writes the shared
datasets. Every text here is an Atlas fixture or made up.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.atlas import word_card_admission as admission
from scripts.atlas import word_card_foundation as foundation
from scripts.atlas.a1_v9 import sense_identity, site_export
from scripts.atlas.a1_v9.idioms import SITE_IDIOMS_NAME
from scripts.atlas.a1_v9.sources import Refusal, text_sha256
from scripts.atlas.ulif_idioms.clean import FRAZ_2003_SOURCE_ID
from scripts.projects.open_model_data.word_cards import dataset_projection as projection
from tests.atlas import test_a1_v9_idioms as idiom_fixtures
from tests.atlas.test_a1_v9_exemplar_rebuild import _valid_word_card_v3
from tests.atlas.test_a1_v9_site_export import CONTROL, THAT, _export, _tatoeba
from tests.test_word_card_admission import record as derivation
from tests.test_word_card_resolver import assertion
from tests.word_card_certification_fixtures import certification_fixture  # noqa: F401

readers = idiom_fixtures.readers

EVERYWHERE = ["internal", "site", "dataset"]
MIRROR = "sum20_slovnyk_mirror"
SCOPES = {
    **dict.fromkeys(("vesum", "ulif", "sum20", "textbooks", "course_authored", "frazeolohichnyi"), EVERYWHERE),
    MIRROR: ["site"],
    "literary_corpus": ["internal"],
    # Tatoeba has no row: an unknown source.
}
SENSE_A, SENSE_B = "ws_0123456789ab", "ws_0123456789ac"


def _write_register(path: Path, **changes: list[str] | None) -> dict[str, list[str]]:
    """Write the register with changed scopes (None deletes the row) and return the scopes of each source."""
    scopes = {source: scope for source, scope in {**SCOPES, **changes}.items() if scope is not None}
    sources = [
        {
            "id": source,
            "appears_in": scope,
            "citation": {"form": f"Synthetic {source}"},
            "terms": {"licence": {"name": "Fixture terms", "spdx": None}},
        }
        for source, scope in scopes.items()
    ]
    path.write_text(yaml.safe_dump({"schema_version": 2, "sources": sources}), encoding="utf-8")
    return scopes


@pytest.fixture
def register(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "permissions.yaml"
    _write_register(path)
    monkeypatch.setattr(foundation, "REGISTER", path)
    return path


# --- the A1 adapter -------------------------------------------------------------------------------------------------


def _example(table: str, text: str, **extra: Any) -> dict[str, Any]:
    example = _valid_word_card_v3()["examples"][0]
    return {**example, "text": text, "passage": {**example["passage"], "table": table}, **extra}


def _official(record: dict[str, Any]) -> None:
    """Give the card its meaning from СУМ-20 itself, not from the mirror."""
    record["identity"]["dictionary"]["source"] = "sum20_articles"
    [sense] = record["senses"]
    locator = sense["definition_locator"].replace("sum20_mirror_articles", "sum20_articles")
    sense["definition_locator"] = sense["lasting"]["locator"] = locator


def _mixed(record: dict[str, Any]) -> None:
    """Add an internal-only and an unknown example to the permitted one."""
    record["examples"] += [_example("literary_texts", "INTERNAL-ONLY"), _tatoeba()["examples"][0]]


def _a1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **edits: Callable[[dict[str, Any]], None]
) -> tuple[dict[str, dict[str, Any]], dict[str, str], str]:
    """Run the real exporter; return its cards, its refusals and the bytes that would be published."""
    ids = {"control": CONTROL, "that": THAT}
    raw = _export(tmp_path, monkeypatch, list(ids.values()), edits={ids[name]: edit for name, edit in edits.items()})
    doc = json.loads(raw)
    return (
        {card["card_id"]: card for card in doc["cards"]},
        {row["card_id"]: row["reason"] for row in doc["refused"]},
        raw.decode(),
    )


# --- the shared adapter ---------------------------------------------------------------------------------------------


class Shared:
    """A shared card: sense A from a site-only source, sense B from an open one, each with a model gloss."""

    def __init__(self, authority: Any) -> None:
        self.authority, self.card = authority, authority.card
        self.card["senses"] = [
            {"sense_id": sense, "order": order, "state": "active", "sense_map": [], "fields": {}}
            for order, sense in enumerate((SENSE_A, SENSE_B), 1)
        ]
        self.named = {
            "spelling": assertion("vesum", "G-VESUM", 1, "spelling", "independent", self.card["card_id"]),
            "textbook": assertion("textbooks", "G-TEXTBOOKS", 2, "examples", "open example", SENSE_A, "sense"),
            "internal": assertion("literary_corpus", "G-LITERARY", 2, "examples", "INTERNAL-ONLY", SENSE_A, "sense"),
            "unknown": assertion("tatoeba", "G-TATOEBA", 2, "examples", "UNREGISTERED", SENSE_A, "sense"),
        }
        entries = []
        for name, sense, source in (("a", SENSE_A, MIRROR), ("b", SENSE_B, "ulif")):
            meaning = assertion(source, "G-ULIF", 1, "definition_uk", f"meaning {name}", sense, "sense")
            gloss = assertion("course_authored", "G-PROJECT", 3, "gloss_en", f"model gloss {name}", sense, "sense")
            gloss["review"] = {
                "status": "reviewed",
                "record": f"review-{name}",
                "lane": "independent",
                "approved_for": ["site", "dataset"],
            }
            derived = assertion("course_authored", "G-PROJECT", 3, "examples", f"derived {name}", sense, "sense")
            entries += [derivation(meaning, gloss, "model"), derivation(gloss, derived, "rule")]
            self.named |= {f"meaning_{name}": meaning, f"gloss_{name}": gloss, f"derived_{name}": derived}
        self.derivations = {"schema_version": "1", "entries": entries}
        self.card["assertions"] = list(self.named.values())
        self.rebind()

    def rebind(self, **changes: list[str] | None) -> dict[str, list[str]]:
        """Change the register and build the card against it."""
        scopes = _write_register(self.authority.register, **changes)
        content = self.authority.register.read_bytes()
        self.card["build"]["inputs"]["R"]["register"]["content_sha256"] = hashlib.sha256(content).hexdigest()
        return scopes

    def release(self, scope: str, *, certified: bool = False, **options: Any) -> dict[str, dict[str, Any]]:
        """Run the real projection, as a labelled preview or certified; return its fields under the names used here."""
        if certified:
            self.authority.approve(self.card)
        release = projection.create_release(
            [self.card],
            release_version="v0.1.0",
            scope=scope,
            derivations=self.derivations,
            allow_candidates=not certified,
            **options,
        )
        assert release.manifest["certified_count"] == int(certified)
        names = {value["assertion_id"]: name for name, value in self.named.items()}
        rows = [json.loads(line) for line in release.dataset.decode().split("\n") if line]
        return {names[field["assertion_id"]]: field for row in rows for field in row["fields"]}


@pytest.fixture
def shared(certification: Any) -> Shared:
    return Shared(certification)


# --- mixed scopes ---------------------------------------------------------------------------------------------------


def test_a1_export_keeps_only_sources_with_site_scope(
    register: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: an internal-only or unregistered source reaches the public A1 page."""
    plain, _, _ = _a1(tmp_path, monkeypatch, that=_official)
    cards, refused, raw = _a1(tmp_path, monkeypatch, control=_mixed, that=_official)
    assert refused == {}
    assert cards == plain
    assert cards[CONTROL]["examples"][0]["passage"]["table"] == "textbooks"
    assert "INTERNAL-ONLY" not in raw and "tatoeba" not in raw


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        (
            "site",
            {"spelling", "textbook", "meaning_a", "gloss_a", "derived_a", "meaning_b", "gloss_b", "derived_b"},
        ),
        ("dataset", {"spelling", "textbook", "meaning_b", "gloss_b", "derived_b"}),
    ],
)
def test_shared_projection_decides_each_field_by_destination(shared: Shared, scope: str, expected: set[str]) -> None:
    """Defect class: a site-only meaning, or a gloss or derived text made from it, enters the dataset; an
    internal-only or unregistered source enters either output."""
    fields = shared.release(scope)
    assert set(fields) == expected
    for field in fields.values():
        assert scope in SCOPES[field["citation"]["source_id"]]


# --- withdrawal and rerun -------------------------------------------------------------------------------------------


def test_withdrawn_meaning_leaves_both_outputs_with_everything_made_from_it(
    shared: Shared, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a source loses its scope in the register, and a rerun still shows its text or what depends on it,
    or drops a card or a field of another source."""
    monkeypatch.setattr(foundation, "REGISTER", shared.authority.register)
    cards, refused, _ = _a1(tmp_path, monkeypatch, that=_official)
    fields = shared.release("site", certified=True)
    assert cards[CONTROL]["meaning"]["source"]["table"] == "sum20_mirror_articles" and refused == {}
    assert fields["meaning_a"]["citation"]["source_id"] == MIRROR
    assert fields["derived_a"]["inputs"]["assertion_ids"] == [shared.named["gloss_a"]["assertion_id"]]

    _write_register(shared.authority.register, **{MIRROR: ["internal"]})
    with pytest.raises(admission.AdmissionRefusal, match="register differs"):
        shared.release("site")  # built before the withdrawal: not even a preview

    shared.rebind(**{MIRROR: ["internal"]})
    after_cards, after_refused, raw = _a1(tmp_path, monkeypatch, that=_official)
    after_fields = shared.release("site", certified=True)
    assert after_cards == {THAT: cards[THAT]}
    assert after_refused == {CONTROL: f"source_not_site_eligible:{MIRROR}"}
    assert "sum20_mirror_articles" not in raw
    assert after_fields == {name: field for name, field in fields.items() if not name.endswith("_a")}


def test_selector_withdrawal_reaches_the_same_dependents(shared: Shared) -> None:
    """Defect class: a takedown of one source row keeps the gloss that a model wrote from it."""
    fields = shared.release("site")
    takedown = {"selector": {"locator": shared.named["meaning_a"]["locator"]}, "justification": "Synthetic removal"}
    assert set(fields) - set(shared.release("site", withdrawals=[takedown])) == {"meaning_a", "gloss_a", "derived_a"}


def _book(source_file: str) -> Callable[[dict[str, Any]], None]:
    def edit(record: dict[str, Any]) -> None:
        record["examples"].append(_example("textbooks", "BLOCKED"))
        record["examples"][-1]["passage"]["source_file"] = source_file

    return edit


def _marked_word(record: dict[str, Any]) -> None:
    gloss = {"lemma": "вікно", "definition": "BLOCKED", "definition_locator": "x", "source": "slovnyk_me_entries"}
    above = {"word": "вікно", "recognisable": False, "gloss": gloss}
    record["examples"].append(_example("textbooks", "Я його у вікно бачила.", above_level=above))


def _partner_sense(record: dict[str, Any]) -> None:
    locator = "slovnyk_me_entries:7 [0:7]"
    record["senses"].append(
        {
            "sense_id": "s9",
            "definition": "BLOCKED",
            "definition_locator": locator,
            "partner_ref": {"target_source": "slovnyk_me_entries", "target_id": 7, "target_sha256": "a" * 64},
            "lasting": {
                "sense_id": None,
                "reason": "not_allocated",
                "locator": locator,
                "definition_sha256": text_sha256(sense_identity.normal("BLOCKED")),
            },
        }
    )


@pytest.mark.parametrize(
    ("edit", "source"),
    [
        (_book("ulp-1-00-lesson-notes"), "ulp_private"),
        (_book("uni-ukrmova-2020"), "textbooks_university"),
        (_marked_word, "vts_busel_slovnyk_me"),
        (_partner_sense, "vts_busel_slovnyk_me"),
    ],
)
def test_an_optional_part_goes_alone(
    edit: Callable[[dict[str, Any]], None],
    source: str,
    register: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: an example or further meaning outlives its source, hides behind the row of another source, or
    takes the whole card with it."""
    plain, _, _ = _a1(tmp_path, monkeypatch)
    _write_register(register, **{source: ["internal", "site"]})
    allowed, _, _ = _a1(tmp_path, monkeypatch, control=edit)
    assert allowed[CONTROL] != plain[CONTROL] and allowed[THAT] == plain[THAT]
    _write_register(register, **{source: ["internal"]})
    cards, refused, raw = _a1(tmp_path, monkeypatch, control=edit)
    assert cards == plain and refused == {} and "BLOCKED" not in raw


def test_an_example_from_a_book_without_a_register_row_is_left_out(
    register: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a book that no register row covers is published under the row of the school textbooks."""
    plain, _, _ = _a1(tmp_path, monkeypatch)
    cards, refused, raw = _a1(tmp_path, monkeypatch, control=_book("pohribnyi-1992"))
    assert cards == plain and refused == {} and "BLOCKED" not in raw


def _stress_from_vts(record: dict[str, Any]) -> None:
    record["stress"]["readings"][0]["evidence"] = ["vts_head:slovnyk_me_entries:7 [0:7]"]


def _form_by_spelling_rule(record: dict[str, Any]) -> None:
    [cell] = record["paradigm"]["own_columns"][0]["sections"]["inf"]
    cell["forms"].append({**cell["forms"][0], "origin": "synthesized", "rule": "pravopys_2019_117"})
    cell["form_state"] = "synthesized"


def _only_internal_example(record: dict[str, Any]) -> None:
    record["examples"] = [_example("literary_texts", "INTERNAL-ONLY")]


def _reference(record: dict[str, Any]) -> None:
    record["senses"][0]["cross_reference"] = {"status": "resolved", "meanings": [{"source": "slovnyk_me_entries"}]}


@pytest.mark.parametrize(
    ("edit", "source"),
    [
        (_stress_from_vts, "vts_busel_slovnyk_me"),
        (_form_by_spelling_rule, "pravopys_2019"),
        (_only_internal_example, "literary_corpus"),
        (_reference, "vts_busel_slovnyk_me"),
    ],
)
def test_a_required_part_without_a_permitted_source_refuses_the_card(
    edit: Callable[[dict[str, Any]], None], source: str, register: Path
) -> None:
    """Defect class: a stress, a form, the only example or the meaning behind a pointer stays without its source."""
    record = _valid_word_card_v3()
    edit(record)
    permitted = site_export.site_source_ids(register)
    with pytest.raises(Refusal, match=f"source_not_site_eligible:{source}"):
        site_export.withhold_ineligible_sources(record, permitted)
    assert site_export.withhold_ineligible_sources(record, permitted | {source}) == record


def test_idioms_of_a_withdrawn_dictionary_leave_the_cards_and_the_count(
    register: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, readers: Any
) -> None:
    """Defect class: the idiom file still prints the articles of a withdrawn dictionary, a card names an idiom that is
    gone, or its links vanish from the count."""
    links: list[tuple[str, str, str | None]] = [("бачити#1", "ба́чити дале́ко", None), ("бачити#1", "ба́чити бі́са", None)]
    build = idiom_fixtures._build(links)
    build["idioms"]["ба́чити бі́са"]["source_id"] = FRAZ_2003_SOURCE_ID
    build_path, out = tmp_path / "ulif_idioms.json", tmp_path / "site-cards.json"
    build_path.write_text(json.dumps(build), encoding="utf-8")
    _export(tmp_path, monkeypatch, [CONTROL])

    def export() -> tuple[dict[str, Any], list[dict[str, str]]]:
        doc = site_export.export_site_cards(
            tmp_path, readers, out, words_path=tmp_path / "words.json", idioms_build=build_path
        )
        return json.loads((tmp_path / SITE_IDIOMS_NAME).read_text(encoding="utf-8")), doc["cards"][0]["idioms"]

    before, named = export()
    assert len(named) == 2 and before["counts"]["links_placed"] == before["counts"]["variants"] == 2
    _write_register(register, frazeolohichnyi=["internal"])
    after, named = export()
    [key] = after["idioms"]
    assert named == [{"key": key, "entry": "бачити#1"}]
    assert after["idioms"][key] == before["idioms"][key] and after["idioms"][key]["source"] == "ulif"
    assert after["counts"] == {
        "cards_with_idioms": 1,
        "links_placed": 1,
        "links_waiting": {"source_not_site_eligible": 1},
        "idioms": 1,
        "variants": 1,
    }


@pytest.mark.parametrize(
    ("content", "code"),
    [
        (None, "permissions_register_unreadable"),
        ("sources: [", "permissions_register_unreadable"),
        ("sources: []", "permissions_register_malformed"),
        ("sources: [{id: ulif, appears_in: website}]", "permissions_register_malformed"),
        ("sources: [{id: [ulif], appears_in: [site]}]", "permissions_register_malformed"),
        (
            "sources: [{id: ulif, appears_in: [site]}, {id: ulif, appears_in: [internal]}]",
            "permissions_register_malformed",
        ),
    ],
)
def test_without_a_sound_register_nothing_is_written(
    content: str | None, code: str, register: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a missing or broken register counts as permission for every source."""
    if content is None:
        register.unlink()
    else:
        register.write_text(content, encoding="utf-8")
    with pytest.raises(Refusal, match=code):
        _export(tmp_path, monkeypatch, [CONTROL])
    assert not (tmp_path / "site-cards.json").exists()


# --- text that a model wrote ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("scope", ["site", "dataset"])
def test_a_model_gloss_keeps_its_origin_and_differs_from_a_quotation(shared: Shared, scope: str) -> None:
    """Defect class: the output loses who wrote a gloss, from which meaning, in which revision or who reviewed it, or
    cites a dictionary for it."""
    fields, gloss, meaning = shared.release(scope, certified=True), shared.named["gloss_b"], shared.named["meaning_b"]
    exported = fields["gloss_b"]
    assert exported["producer"] == gloss["producer"]
    assert (exported["producer"]["kind"], exported["producer"]["method"]) == ("generator", "model")
    assert exported["producer"]["version"] == "revision-2"
    assert exported["subject"] == {"kind": "sense", "id": SENSE_B} == fields["meaning_b"]["subject"]
    assert exported["source_meaning"] == meaning["assertion_id"] == fields["meaning_b"]["assertion_id"]
    assert exported["review"] == gloss["review"] and exported["review"]["record"] == "review-b"
    assert exported["citation"]["source_id"] == "course_authored"
    assert fields["meaning_b"]["citation"]["source_id"] == "ulif"
    for attested in ("spelling", "textbook", "meaning_b"):
        assert not {"producer", "review", "source_meaning"} & set(fields[attested])


def test_a_gloss_without_its_companion_is_withheld(shared: Shared) -> None:
    """Defect class: without the derivation record a gloss goes out as if it needed no origin."""
    shared.derivations = {"schema_version": "1", "entries": []}
    assert set(shared.release("dataset")) == {"spelling", "textbook", "meaning_b"}


def test_a_gloss_that_cites_a_dictionary_is_withheld(shared: Shared) -> None:
    """Defect class: a model gloss with a sound derivation record goes out under the citation of a dictionary."""
    gloss = shared.named["gloss_b"]
    gloss["source_id"] = gloss["licence_ref"]["register_source_id"] = "ulif"
    shared.derivations["entries"][2] = derivation(shared.named["meaning_b"], gloss, "model")
    assert set(shared.release("dataset")) == {"spelling", "textbook", "meaning_b"}


@pytest.mark.parametrize("source", ["ulif", "course_authored"])
def test_a_gloss_relabelled_as_an_extract_is_refused(shared: Shared, source: str) -> None:
    """Defect class: a producer label alone turns a model gloss into an attested dictionary quotation."""
    gloss = shared.named["gloss_b"]
    gloss.update(producer={"kind": "source_extract", "name": "dictionary"}, source_id=source, review={"status": "none"})
    gloss["licence_ref"]["register_source_id"] = source
    assert set(shared.release("dataset", certified=True)) == {"spelling", "textbook", "meaning_b"}


BOOK = "anna-ohoiko-1000-words-2nd-ed"


@pytest.mark.parametrize(
    "stale",
    [
        {"locator": f"textbook:{BOOK}::section:12"},
        {"source_record_key": "textbooks:owned-oho-a1-workbook_s0001"},
        {"value": {"text": "open example", "passage": {"table": "textbooks", "source_file": "ulp-1-00-lesson-notes"}}},
        {"value": {"text": "open example", "passage": {"table": "textbooks", "chunk_id": f"{BOOK}_s0001"}}},
        {"value": {"text": "open example", "passage": {"table": "textbooks", "source_file": "uni-ukrmova-2020"}}},
        {"source_record_key": "textbooks:pohribnyi-ukrainska-literaturna-vymova-1992_s0001"},
    ],
    ids=["locator", "record_key", "source_file", "chunk_id", "university", "internal_only"],
)
def test_an_older_card_cannot_pass_a_restricted_book_off_as_a_school_textbook(
    shared: Shared, stale: dict[str, Any]
) -> None:
    """Defect class: a card serialized under the old source name carries a book without dataset scope into the
    dataset, be it only as a preview."""
    school = {"passage": {"table": "textbooks", "source_file": "9-klas-ukrlit-zabolotnyi-2026"}}
    shared.named["textbook"]["value"] = school
    assert "textbook" in shared.release("dataset")
    shared.named["textbook"].update(stale)
    assert set(shared.release("dataset")) == {"spelling", "meaning_b", "gloss_b", "derived_b"}


def _gloss(record: dict[str, Any]) -> dict[str, Any]:
    _marked_word(record)
    return record["examples"][-1]["above_level"]["gloss"]


@pytest.mark.parametrize(
    "add",
    [
        lambda r: r.update(translations={"en": {"s2": "to see"}}),
        lambda r: r["senses"][0].update(gloss_en="to see"),
        lambda r: r["senses"][0].update(producer={"kind": "generator", "method": "model", "name": "synthetic"}),
        lambda r: r["examples"][0].update(producer={"kind": "generator", "method": "model", "name": "synthetic"}),
        lambda r: _gloss(r).update(english_gloss="window"),
    ],
    ids=["translations", "sense_gloss", "generated_meaning", "generated_example", "marked_word_gloss"],
)
def test_the_a1_export_refuses_text_of_a_model(
    add: Callable[[dict[str, Any]], Any], register: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: the A1 document, which has no field for an origin, prints a model text under the name of a
    dictionary or book, or drops it without a word."""
    _write_register(register, vts_busel_slovnyk_me=["site"])
    cards, refused, _ = _a1(tmp_path, monkeypatch, control=add)
    assert set(cards) == {THAT}
    assert refused == {CONTROL: "generated_text_in_site_record"}
