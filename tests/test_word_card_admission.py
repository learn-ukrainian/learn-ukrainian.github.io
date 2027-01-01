"""Public fields, exact reviews and dependency walks over synthetic authority only."""

import hashlib
import json

import pytest
import yaml

from scripts.atlas import word_card_admission as admission
from scripts.atlas import word_card_assembly as assembly
from scripts.atlas import word_card_resolver as resolver
from scripts.atlas.word_card_foundation import digest
from scripts.projects.open_model_data.word_cards import dataset_projection as projection
from tests.projects.open_model_data import test_word_card_dataset_release as release_fixtures
from tests.test_word_card_resolver import assertion
from tests.word_card_certification_fixtures import certification_fixture  # noqa: F401

release_input = release_fixtures.release_input


@pytest.mark.parametrize("index", [2, 3], ids=["internal-only", "unregistered"])
def test_source_must_be_registered_for_destination(release_input, index):
    card = release_input.card
    result = admission.admit([card], destination="dataset")
    assert card["assertions"][index]["assertion_id"] not in result.fields
    assert card["assertions"][0]["assertion_id"] in result.fields


@pytest.mark.parametrize("fault", ["locator", "scopes"])
def test_incomplete_citation_or_stale_licence_refuses_even_a_preview(release_input, fault):
    a = release_input.card["assertions"][0]
    if fault == "locator":
        a["locator"] = " "
    else:
        a["licence_ref"]["appears_in"] = ["site"]
    with pytest.raises(admission.AdmissionRefusal, match="citation"):
        admission.admit([release_input.card], destination="dataset", allow_candidates=True)


def record(source, output, method=None):
    """Produce the §11 companion independently of the reader, including the output backlink."""
    config = {"ref": "fixture", "sha256": digest({"temperature": 0})}
    identity = {
        "generator": "synthetic-" + (method or "page"), "generator_version": "revision-2",
        "rules_version": "rules-v1", "configuration_sha256": config["sha256"],
        "inputs": {"assertion_ids": [source["assertion_id"]], "card_ids": [], "card_versions": {}},
        "output": {"kind": "assertion" if method else "atlas_page", "key": output["assertion_id"] if method else "page"},
    }
    derived_id = "wd_" + digest(identity)[:24]
    if method:
        output["producer"] = {"kind": "generator", "method": method, "name": identity["generator"],
                              "version": identity["generator_version"], "derived_id": derived_id}
    identity.pop("configuration_sha256")
    identity["output"]["content_sha256"] = digest(output)
    return {**identity, "configuration": config, "build_id": "synthetic", "status": "active",
            "derived_id": derived_id, "kind": "generated_assertion" if method else "atlas_page"}


@pytest.fixture
def chain(release_input):
    card = release_input.card
    register = yaml.safe_load(release_input.register.read_bytes())
    register["sources"].append({**register["sources"][0], "id": "course_authored",
                                "citation": {"form": "Synthetic course material"}})
    release_input.register.write_text(yaml.safe_dump(register))
    card["build"]["inputs"]["R"]["register"]["content_sha256"] = hashlib.sha256(
        release_input.register.read_bytes()).hexdigest()
    sense = "ws_0123456789ab"
    card["senses"] = [{"sense_id": sense, "order": 1, "state": "active", "sense_map": [], "fields": {}}]
    meaning = assertion("ulif", "G-source", 1, "definition_uk", "source meaning", sense, "sense")
    gloss = assertion("course_authored", "G-course", 3, "gloss_en", "model text", sense, "sense")
    rule = assertion("course_authored", "G-course", 3, "examples", "derived text", sense, "sense")
    gloss["review"] = {"status": "reviewed", "record": "fixture-proof", "lane": "independent",
                       "approved_for": ["dataset"]}
    spelling = assertion("vesum", "G-spelling", 1, "spelling", "independent", card["card_id"])
    card["assertions"] = [rule, gloss, meaning, spelling]
    entries = [record(rule, {"page": 1}), record(gloss, rule, "rule"), record(meaning, gloss, "model")]
    return {"schema_version": "1", "entries": entries}


def test_model_origin_separate_from_dictionary_and_withdrawal_reaches_rule(release_input, chain):
    card = release_input.card
    release_input.approve(card)
    rule, gloss, meaning, spelling = card["assertions"]
    result = release_fixtures.release(release_input, derivations=chain)
    fields = {a["assertion_id"]: a for a in json.loads(result.dataset)["fields"]}
    exported = fields[gloss["assertion_id"]]
    assert exported["producer"] == gloss["producer"]
    assert exported["review"] == gloss["review"]
    assert exported["citation"]["source_id"] == "course_authored"
    assert fields[exported["source_meaning"]]["citation"]["source_id"] == "ulif"
    assert exported["output_sha256"] == digest(gloss)
    assert fields[rule["assertion_id"]]["inputs"]["assertion_ids"] == [gloss["assertion_id"]]
    replacement = projection.withdraw_release(
        [card], previous_version="v0.1.0-pilot", release_version="v0.1.1", derivations=chain,
        selector={"locator": meaning["locator"]}, justification="Synthetic removal",
    )
    assert replacement.withdrawal_notice["previous_dataset_sha256"] == result.manifest["dataset_sha256"]
    assert replacement.withdrawal_notice["removed_field_citations"] == 3
    assert json.loads(replacement.dataset)["fields"] == [fields[spelling["assertion_id"]]]
    assert all(entry["status"] == "active" for entry in chain["entries"])


@pytest.mark.parametrize("fault", ["review", "version", "sense", "digest", "withdrawn", "ineligible"])
def test_invalid_model_provenance_also_blocks_consumers(release_input, chain, fault):
    card = release_input.card
    rule, gloss, meaning, spelling = card["assertions"]
    entry = chain["entries"][-1]
    if fault == "review":
        gloss["review"] = {"status": "none"}
    elif fault == "version":
        del gloss["producer"]["version"]
    elif fault == "sense":
        meaning["subject"] = spelling["subject"]
    elif fault == "digest":
        entry["output"]["content_sha256"] = digest("other output")
    elif fault == "withdrawn":
        entry["status"] = "invalidated"
    else:
        meaning["review"] = {"status": "rejected"}
    if fault != "digest":
        entry["output"]["content_sha256"] = digest(gloss)
    release_input.approve(card)
    result = admission.admit([card], destination="dataset", derivations=chain)
    assert {rule["assertion_id"], gloss["assertion_id"]}.isdisjoint(result.fields)
    assert spelling["assertion_id"] in result.fields


def test_rewritten_dependency_cannot_evade_withdrawal(release_input, chain):
    card = release_input.card
    chain["entries"][-1]["inputs"]["assertion_ids"] = [card["assertions"][-1]["assertion_id"]]
    with pytest.raises(admission.AdmissionRefusal, match="derivation"):
        admission.admit([card], destination="dataset", derivations=chain, allow_candidates=True)


def test_persistent_suppression_invalidates_every_consumer_and_recomputes_card(release_input, chain):
    card = release_input.card
    resolver._recompute(card)
    previous = resolver.public_projection(card)
    selectors = {"entries": [{"suppression_id": "removal", "selector": {"kind": "source", "source_id": "ulif"}}]}
    report, = assembly.apply_suppressions({card["card_id"]: card}, selectors, [], derivations=chain)
    assert set(report["derivations"]) == {e["derived_id"] for e in chain["entries"]}
    assert all(e["status"] == "invalidated" and e["invalidated_by"] == "removal" for e in chain["entries"])
    public = resolver.public_projection(card)
    assert card["build"]["card_version"] == resolver.card_version(card)
    assert public["build"]["card_version"] != previous["build"]["card_version"]
    assert [a.get("value") for a in public["assertions"]] == [None, None, None, "independent"]
    for a in previous["assertions"][:3]:
        assert a["value"] not in json.dumps(public)
