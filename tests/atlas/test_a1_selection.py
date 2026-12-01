import json

import pytest
import yaml

from scripts.atlas import a1_selection as selection
from scripts.atlas.word_card_foundation import Refusal


def test_selection_preserves_every_word_record_and_never_remints_existing_ids(tmp_path, monkeypatch):
    digest = "a" * 64
    store = {
        "evidence_schema": 1,
        "level": "a1",
        "built_with": {
            "mcp_commit": "a" * 40, "sources_db": digest, "vesum": digest, "trie": digest, "ulif_forms": "pending",
        },
        "words": [],
    }

    def word(number, lemma, entry):
        return {
            "id": f"W-{number:03d}", "lemma": lemma, "pos": "noun", "entry": entry, "ulif": "pending",
            "forms": [{"form": lemma, "stressed": lemma, "tags": "noun:inanim:m:v_naz", "stress_source": "none",
                       "markers": [], "learner": True}],
        }

    def vesum(entry_id):
        return {"source": "vesum", "entry_id": entry_id}

    formula = {
        "id": "W-007", "kind": "formula", "text": "first second", "definition_sha256": digest,
        "parts": [{"word": "W-001", "form": "first"}, {"word": "W-002", "form": "second"}],
        "entry": {"source": "formula"},
    }
    store["words"] = [
        word(1, "first", vesum(11)), word(2, "second", vesum(22)), word(3, "third", vesum(33)),
        word(4, "ambiguous", vesum(44)), word(5, "unconfirmed", vesum(55)),
        dict(word(6, "unresolved", "unresolved"), forms=[], candidates=[]), formula,
    ]
    words_path = tmp_path / selection.WORDS
    words_path.parent.mkdir(parents=True)
    words_path.write_text(yaml.safe_dump(store), encoding="utf-8")

    direct, pilot = "wc_000000000001", "wc_000000000002"

    def existing(card_id, spelling, source, key):
        return {
            "card_id": card_id, "card_kind": "lexeme", "state": "active", "created_in_build": "fixture",
            "senses": [], "key_at_creation": {"spelling": spelling, "pos": "noun", "source_keys": [
                {"source_id": source, "key": key},
            ]},
        }

    entries = [
        existing(direct, "first", "vesum", "vesum:entry:11"),
        existing(pilot, "second", "ulif", "ulif:entry:2"),
        existing("wc_000000000003", "ambiguous", "ulif", "ulif:entry:3"),
        existing("wc_000000000004", "ambiguous", "atlas0", "atlas0:slug:ambiguous"),
        existing("wc_000000000005", "unconfirmed", "ulif", "ulif:entry:5"),
    ]
    registry = {
        "schema_version": "1", "registry_version": 1, "entries": entries, "source_records": [],
        "events": [
            {"event_id": f"ie_{number:04d}", "kind": "mint", "cards": [entry["card_id"]],
             "build_id": "fixture", "evidence": entry["key_at_creation"]["source_keys"][0]["key"]}
            for number, entry in enumerate(entries, start=1)
        ],
    }
    inventory = {
        "sources": {"vesum_pipeline_identity": {"canonical_jsonl_sha256": digest}},
        "rows": [{"mapping": {"entry_id": 22, "pilot": {
            "reason": "authenticated_pilot_match", "card_id": pilot,
        }}}],
    }
    monkeypatch.setattr(selection, "ROOT", tmp_path)
    monkeypatch.setattr(selection, "prior_allocation", lambda root: (registry, inventory))
    companion = tmp_path / selection.COMPANION
    companion.parent.mkdir(parents=True)
    assert selection.main(["--allocate"]) == 0
    allocation = companion.read_bytes()
    added, = json.loads(allocation)["entries"]
    new_card = added["card_id"]
    assert new_card not in {entry["card_id"] for entry in entries}
    assert selection.main(["--allocate"]) == 0
    assert companion.read_bytes() == allocation

    output = tmp_path / selection.SELECTION
    assert selection.main([]) == 0
    expected_bytes = output.read_bytes()
    manifest = json.loads(expected_bytes)
    assert manifest["counts"]["words"] == 7
    assert manifest["counts"]["selected"] == 3
    assert manifest["counts"]["held"] == 4
    assert [(row["word_id"], row.get("card_id"), row.get("reason")) for row in manifest["records"]] == [
        ("W-001", direct, None),
        ("W-002", pilot, None),
        ("W-003", new_card, None),
        ("W-004", None, "ambiguous_mapping"),
        ("W-005", None, "missing_mapping"),
        ("W-006", None, "missing_mapping"),
        ("W-007", None, "unsupported_formula"),
    ]
    assert selection.main(["--check"]) == 0
    assert selection.main([]) == 0
    assert output.read_bytes() == expected_bytes

    manifest["records"].pop()
    output.write_text(json.dumps(manifest), encoding="utf-8")
    stale_bytes = output.read_bytes()
    with pytest.raises(SystemExit, match="1"):
        selection.main(["--check"])
    assert output.read_bytes() == stale_bytes
    assert companion.read_bytes() == allocation

    companion.unlink()
    with pytest.raises(Refusal, match="Restore the missing identity companion"):
        selection.run(tmp_path, allocate_ids=True)
    assert not companion.exists()
    assert output.read_bytes() == stale_bytes
    companion.write_bytes(allocation)

    # A later allocator invocation must refuse a changed key set without replacing the old IDs.
    store["words"].append(word(8, "eighth", vesum(88)))
    words_path.write_text(yaml.safe_dump(store), encoding="utf-8")
    with pytest.raises(Refusal, match="different set of creation keys"):
        selection.run(tmp_path, allocate_ids=True)
    assert companion.read_bytes() == allocation
