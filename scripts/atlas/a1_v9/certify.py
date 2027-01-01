"""v9 §7.8 certifier: byte-identical replay plus record invariants.

`certify` recompiles the pilot from the stores and requires the committed records and
receipt to match byte for byte, then re-derives every publication decision from the
cells and refuses any record that breaks a v9 invariant.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from scripts.curriculum.evidence.lock import atomic_write

from .compiler import PILOT, RECEIPT, RECORDS, SELECTION, load_json
from .examples import (
    UKRAINIAN_REVIEWERS,
    classify_passage,
    has_error_correction,
    in_example_corpus,
    meaning_form_link,
    passage_row,
    review_value,
    scope_hits,
)
from .paradigm import blockers
from .sources import Refusal, canonical, require, text_sha256

# Design §6.A.1 regression fixtures: error-correction / defective-text pages
# (ULP lesson 184, «Виправте помилки в реченнях», and grade-10 ex. 417).
EXCLUSION_FIXTURES = {54195: "error_correction", 72422: "error_correction"}

PROVEN_ABSENCES = frozenset(
    {"aspect_ineligible", "pluralia_tantum", "singularia_tantum", "pronoun_no_nominative", "vesum_nv", "invariable_pos"}
)


def encode_records(records: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical(record) + b"\n" for record in records)


def encode_receipt(receipt: dict[str, Any]) -> bytes:
    return canonical(receipt) + b"\n"


def cells(record: dict[str, Any], *, own_only: bool = True) -> list[dict[str, Any]]:
    paradigm = record["paradigm"]
    out: list[dict[str, Any]] = []
    columns = paradigm.get("own_columns", []) + ([] if own_only else paradigm.get("partner_columns", []))
    for column in columns:
        for rows in column["sections"].values():
            out += rows
    for rows in (paradigm.get("table") or {}).get("cells", {}).values():
        out += rows
    out += paradigm.get("cells", [])
    return out


def check_record(
    record: dict[str, Any], selection: dict[str, str], readers: Any, homonym_ids: dict[str, set[str]]
) -> None:
    card = record["card_id"]
    require(record["schema"] == "word-card.v3", f"schema:{card}")
    if record.get("homonym"):
        # A homonym card's ID is recorded in pilot.json; the A1 view keeps the selection's ID.
        require(card in homonym_ids.get(record["word_id"], set()), f"card_id_not_in_selection:{card}")
        require(
            (selection.get(record["word_id"]) == card) == record["homonym"]["a1_view"],
            f"homonym_a1_view_not_selection_card:{card}",
        )
    else:
        require(selection.get(record["word_id"]) == card, f"card_id_not_in_selection:{card}")
    require(record["default_toggle_state"] == "off", f"toggle_not_off:{card}")
    lasting = [s["lasting"] for s in record["senses"]]
    require(all(bool(m["sense_id"]) != bool(m["reason"]) for m in lasting), f"sense_without_number_or_reason:{card}")
    require(record["translations"] == {}, f"translations_in_default_record:{card}")
    all_cells = cells(record, own_only=False)
    for cell in all_cells:
        for form in cell["forms"]:
            if form["origin"] == "synthesized":
                require(form["vesum_form_id"] is None and form.get("rule"), f"synthesized_cell_bound_to_vesum:{card}")
            stress = form["stress"]
            if stress["state"] == "marked":
                require(
                    stress["readings"] and all(r["reading"].count("́") >= 1 for r in stress["readings"]),
                    f"marked_without_reading:{card}",
                )
            else:
                require(not stress["readings"], f"unmarked_with_reading:{card}")
        state = cell["form_state"]
        if state.startswith("structurally_absent:"):
            reason = state.split(":", 1)[1]
            require(reason in PROVEN_ABSENCES, f"unproven_absence:{card}:{cell['slot']}:{reason}")
            require(not cell["forms"], f"absent_cell_with_forms:{card}")
            if reason == "pronoun_no_nominative":
                column = cell["slot"].split(":")[0]
                nominative = next((c for c in all_cells if c["slot"] == f"{column}:v_naz"), None)
                require(nominative is not None and not nominative["forms"], f"pronoun_dash_beside_nominative:{card}")
            if reason == "singularia_tantum":
                senses = {s["sense_id"] for s in record["senses"]}
                covered = {
                    r["sense_id"] for r in record["restrictions"] if r["kind"] == "singularia_tantum" and r["evidence"]
                }
                require(senses and senses <= covered, f"card_wide_plural_dash_without_every_sense:{card}")
    for example in record["examples"]:
        if example.get("state") == "admitted":
            check_admitted(record, example, readers)
            continue
        require(example["review"]["state"] == "pending_admission", f"example_admitted_without_passage_admission:{card}")
        require(
            "example_candidate_pending_admission" in record["publication"]["notices"],
            f"unreviewed_example_not_flagged:{card}",
        )
    own_blockers = sorted({code for cell in cells(record) for code in blockers(cell)})
    publication = record["publication"]
    require(publication["blockers"] == own_blockers, f"blockers_not_rederived:{card}")
    if publication["status"] == "ready":
        require(not own_blockers and not publication["holds"], f"ready_with_blocker_or_hold:{card}")
        for cell in cells(record):
            if cell["obligation"] == "required":
                require(
                    not (cell["stress_state"] or "").startswith("unresolved:"),
                    f"required_cell_published_with_unresolved_stress:{card}",
                )
        require(record["senses"] and all(s["definition"] for s in record["senses"]), f"ready_with_empty_sense:{card}")
    dictionary = record["identity"]["dictionary"]
    if dictionary.get("source") == "slovnyk_me_entries":
        row = readers.sources.execute(
            "SELECT dictionary_slug, use_role, sovietization_risk FROM slovnyk_me_entries WHERE id=?",
            (dictionary["id"],),
        ).fetchone()
        require(row == ("vts", "reference", 0), f"vts_row_outside_allowlist:{card}")


def check_admitted(record: dict[str, Any], example: dict[str, Any], readers: Any) -> None:
    """Re-check an admitted example against the store, independently of the compiler's path."""
    card = record["card_id"]
    require(
        record["publication"]["status"] == "ready" and not record["publication"]["holds"],
        f"example_on_unready_card:{card}",
    )
    review = example["review"]
    contributor = UKRAINIAN_REVIEWERS.get(example["contributor"]["model"], example["contributor"]["family"])
    reviewer = UKRAINIAN_REVIEWERS.get(review["reviewer_model"])
    require(review["verdict"] == "APPROVE" and review["id"], f"example_without_review:{card}")
    require(reviewer is not None and reviewer != contributor, f"example_review_not_independent:{card}")
    require(review.get("pinned_head"), f"example_review_without_head:{card}")
    passage = example["passage"]
    sense = next((s for s in record["senses"] if s["sense_id"] == example["sense_id"]), None)
    require(sense is not None and sense["definition"], f"example_sense_missing:{card}")
    assert sense is not None
    # Recomputed here, never copied: the approval must bind this card's example, passage, sense and
    # meaning-to-forms link as the record now states them.
    value = review_value(card, example["text"], passage, sense, meaning_form_link(record["identity"]))
    require(review["value_sha256"] == value == example["value_sha256"], f"example_review_value_mismatch:{card}")
    require(passage["table"] == "textbooks", f"example_passage_table:{card}")
    row = passage_row(readers, passage["id"])
    require(
        row is not None
        and text_sha256(row["text"]) == passage["chunk_sha256"]
        and row["chunk_id"] == passage["chunk_id"],
        f"example_passage_changed:{card}",
    )
    assert row is not None
    start, end = passage["span"]
    require(row["text"][start:end] == example["text"], f"example_not_verbatim:{card}")
    require(in_example_corpus(row), f"example_outside_corpus:{card}")
    # The owner's order: never an example from an activity where the learner fixes errors.
    require(not has_error_correction(row["text"]), f"example_from_error_correction:{card}")
    require(not classify_passage(readers, row["text"]), f"example_in_excluded_scope:{card}")
    require(not scope_hits(readers, row["text"], start, end), f"example_in_excluded_scope:{card}")


def example_audit(records: list[dict[str, Any]], readers: Any) -> dict[str, Any]:
    """Counts the certify command prints, plus the §6.A.2 exclusion fixtures."""
    admitted = [e for r in records for e in r["examples"] if e.get("state") == "admitted"]
    from_error_correction = 0
    for example in admitted:
        row = passage_row(readers, example["passage"]["id"])
        if row is None or has_error_correction(row["text"]):
            from_error_correction += 1
    require(from_error_correction == 0, "example_from_error_correction")
    fixtures = {}
    for row_id, expected in EXCLUSION_FIXTURES.items():
        row = passage_row(readers, row_id)
        require(row is not None, f"exclusion_fixture_missing:{row_id}")
        assert row is not None
        kinds = classify_passage(readers, row["text"])
        if not in_example_corpus(row):
            kinds = ["example_outside_corpus", *kinds]
        require(expected in kinds, f"exclusion_fixture_admitted:{row_id}")
        fixtures[f"textbooks:{row_id}"] = kinds
    return {
        "admitted": len(admitted),
        "cards_with_admitted_example": sum(
            1 for r in records if any(e.get("state") == "admitted" for e in r["examples"])
        ),
        "from_error_correction": from_error_correction,
        "exclusion_fixtures": fixtures,
    }


def certify(root: Path, readers: Any, compile_fn: Any, *, write: bool) -> dict[str, Any]:
    first, receipt = compile_fn(root, readers)
    # The replay starts cold: no stress or Anna-500 cache carries over from the first compile.
    readers.reset_caches()
    second, receipt_again = compile_fn(root, readers)
    require(encode_records(first) == encode_records(second), "replay_not_byte_identical")
    require(encode_receipt(receipt) == encode_receipt(receipt_again), "receipt_replay_not_byte_identical")
    selection = {
        r["word_id"]: r.get("card_id") for r in load_json(root, SELECTION)["records"] if r["status"] == "selected"
    }
    pilot = load_json(root, PILOT)
    homonym_ids = {
        word_id: {card["card_id"] for card in group["cards"]}
        for word_id, group in (pilot.get("homonym_cards") or {}).items()
    }
    for record in first:
        check_record(record, selection, readers, homonym_ids)
    audit = example_audit(first, readers)
    records_path, receipt_path = root / RECORDS, root / RECEIPT
    if write:
        atomic_write(records_path, encode_records(first))
        atomic_write(receipt_path, encode_receipt(receipt))
    else:
        if records_path.read_bytes() != encode_records(first):
            raise Refusal("committed_records_drift")
        if receipt_path.read_bytes() != encode_receipt(receipt):
            raise Refusal("committed_receipt_drift")
    result: dict[str, Any] = {**receipt, "examples": audit}
    return result
