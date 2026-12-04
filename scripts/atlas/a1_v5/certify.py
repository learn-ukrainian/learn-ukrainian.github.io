"""Deterministic replay certifier for the A1 v5 pilot (certification v5 §5 item 1).

The certifier recompiles every record from the pinned inputs twice, requires both runs and
the committed records to be byte-identical, then re-derives the mechanically checkable facts
from the sources (POS, stress helpers, passage type) instead of trusting record fields.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from scripts.atlas.a1_v5 import compiler as c

RECEIPT_SCHEMA = "word-card-certification-receipt.v5"


def check_stress(helper: dict[str, Any], plain: str) -> None:
    """A monosyllable has no mark; a polysyllable has one mark per reading or an explicit pending state."""
    polysyllabic = c.syllables(plain) > 1
    state = helper.get("state")
    if not polysyllabic:
        c.require(state == "none" and not helper["readings"], "monosyllable_marked:" + plain)
        return
    c.require(state in ("marked", "pending"), "polysyllabic_form_without_stress_helper:" + plain)
    if state == "pending":
        c.require(not helper["readings"] and helper.get("reason"), "pending_stress_untyped:" + plain)
        return
    c.require(helper["readings"], "marked_stress_without_reading:" + plain)
    for reading in helper["readings"]:
        c.require(reading["reading"].count(c.ACUTE) == 1, "stress_mark_count:" + reading["reading"])
        c.require(reading["reading"].replace(c.ACUTE, "") == plain, "stress_base_spelling:" + reading["reading"])
        c.require(reading["evidence"], "stress_without_source:" + reading["reading"])


def check_forms(forms: dict[str, Any]) -> None:
    for row in forms["rows"]:
        for cell in row["cells"]:
            c.require((cell["state"] == "attested") == bool(cell["forms"]), "cell_state_mismatch:" + row["slot"])
            for item in cell["forms"]:
                c.require(c.ACUTE not in item["plain"], "stress_inside_plain_form:" + item["plain"])
                check_stress(item["stress"], item["plain"])


def check_pos(record: dict[str, Any], readers: c.Readers) -> None:
    """Teaching POS must equal the one derived from the VESUM entry, whatever the inventory bucket says."""
    vesum = record["identity"]["vesum"]
    if vesum is None:
        c.require(record["grammar"]["pos"] == "expression", "formula_pos")
        return
    forms = readers.entry_forms(vesum[1])
    citation = c.citation_form(forms, record["headword"]["plain"])
    c.require(c.vesum_ref(citation) == vesum, "identity_vesum_drift")
    c.require(record["grammar"]["pos"] == c.teaching_pos(citation["tags"]), "teaching_pos_mismatch")


def check_example(example: dict[str, Any], readers: c.Readers) -> None:
    """Re-read the source chunk and reclassify the span; an excluded passage is refused."""
    source = example["source"]
    row = readers.chunk(source["table"], source["row_id"])
    c.require(c.text_sha256(row["text"]) == source["chunk_sha256"], "example_chunk_drift")
    a, b = source["offsets"]
    c.require(row["text"][a:b] == example["plain"], "example_offsets_drift")
    value = {"attribution": example["passage"].get("attribution"),
             "effective_genre": example["work"].get("effective_genre")}
    classified = c.classify_example(row, source["offsets"], value, readers)
    c.require(classified["passage_type"] == example["passage_type"], "passage_type_replay_mismatch")
    c.require(classified["scope"] == example["scope"], "passage_scope_replay_mismatch")
    c.require(example["passage_type"] not in c.EXCLUDED_PASSAGES, "example_in_excluded_scope")
    rebuilt = "".join(token["stress"]["readings"][0]["reading"] if token["stress"]["state"] == "marked"
                      else token["text"] for token in example["tokens"])
    c.require(rebuilt.replace(c.ACUTE, "") == "".join(t["text"] for t in example["tokens"]), "example_helper_base")
    for token in example["tokens"]:
        check_stress(token["stress"], token["text"])


def check_record(record: dict[str, Any], readers: c.Readers) -> None:
    c.require(c.ACUTE not in record["headword"]["plain"], "stress_inside_headword")
    check_pos(record, readers)
    if "stress" in record["headword"]:
        check_stress(record["headword"]["stress"], record["headword"]["plain"])
    check_forms(record["forms"])
    for example in record["examples"]:
        check_example(example, readers)
    if record["schema"] == c.RECORD_SCHEMA:
        a1 = record["a1"]
        c.require(a1["sense_id"] == record["sense"]["sense_id"], "a1_sense_pointer")
        c.require(a1["reviewed_gloss_id"] == record["gloss"]["gloss_id"], "a1_gloss_pointer")
        c.require(any(e["example_id"] == a1["example_id"] for e in record["examples"]), "a1_example_pointer")
        slots = {(row["slot"], cell["column"]) for row in record["forms"]["rows"] for cell in row["cells"]}
        c.require(all(tuple(key) in slots for key in a1["highlighted_slots"]), "a1_slot_pointer")
        c.require(record["publication"]["state"] != "ready" or not record["publication"]["reasons"],
                  "ready_with_reasons")


def check_ledger(ledger: list[dict[str, Any]], items: list[str]) -> None:
    ids = [row["id"] for row in ledger]
    c.require(ids == items and len(set(ids)) == len(ids), "ledger_inventory_mismatch")
    for row in ledger:
        c.require(("card_id" in row) != ("disposition" in row), "ledger_row_shape:" + row["id"])
        if "disposition" in row:
            c.require(row["disposition"] in ("lesson_context", "expression", "held") and row["reason"],
                      "ledger_disposition:" + row["id"])


def compiler_revision() -> str:
    package = Path(c.__file__).parent
    return c.digest([[path.name, c.file_sha256(path)] for path in sorted(package.glob("*.py"))])


def certify(root: Path, readers: c.Readers) -> dict[str, Any]:
    records, ledger = c.compile_pilot(root, readers)
    first = (c.jsonl(records), c.jsonl(ledger))
    replay_records, replay_ledger = c.compile_pilot(root, readers)
    c.require(first == (c.jsonl(replay_records), c.jsonl(replay_ledger)), "replay_not_byte_identical")
    c.require((root / c.RECORDS).read_bytes() == first[0], "records_projection_diff")
    c.require((root / c.LEDGER).read_bytes() == first[1], "ledger_projection_diff")
    pilot = c.load_json(root, c.PILOT)
    check_ledger(ledger, pilot["items"])
    for record in records:
        check_record(record, readers)
    decisions = [entry for record in records for entry in record["decisions"]]
    by_id = {row["id"]: row for row in ledger}
    counts = Counter(row.get("disposition", "linked") for row in ledger)
    return {
        "schema": RECEIPT_SCHEMA,
        "inputs": {"design_sha256": pilot["design_sha256"], "pilot_sha256": c.file_sha256(root / c.PILOT),
                   "decisions_sha256": c.file_sha256(root / c.DECISIONS),
                   "selection_sha256": pilot["selection"]["sha256"], "inventory_sha256": pilot["inventory"]["sha256"]},
        "source_pins": readers.pins(),
        "compiler_revision": compiler_revision(),
        "records_sha256": c.text_sha256(first[0].decode()),
        "ledger_sha256": c.text_sha256(first[1].decode()),
        "record_digests": {record["course_ids"][0]: c.digest(record) for record in records},
        "coverage": {"pilot_items": len(ledger), "cohort_denominator": 311, **dict(sorted(counts.items())),
                     "a1_meaning_holds": sorted(r["course_ids"][0] for r in records if (r.get("a1") or {}).get("state") == "held"),
                     "identity_holds": sorted(i for i, row in by_id.items() if row.get("disposition") == "held")},
        "publication": dict(sorted(Counter(r["publication"]["state"] for r in records).items())),
        "decisions": dict(sorted(Counter(entry["state"] for entry in decisions).items())),
        "certification": "pilot_replay_passed",
    }
