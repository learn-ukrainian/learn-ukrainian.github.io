"""v9 §7.8 certifier: byte-identical replay plus record invariants.

`certify` recompiles the pilot from the stores and requires the committed records and
receipt to match byte for byte, then re-derives every publication decision from the
cells and refuses any record that breaks a v9 invariant.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .compiler import RECEIPT, RECORDS, SELECTION, load_json
from .paradigm import blockers
from .sources import Refusal, canonical, require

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


def check_record(record: dict[str, Any], selection: dict[str, str], readers: Any) -> None:
    card = record["card_id"]
    require(record["schema"] == "word-card.v3", f"schema:{card}")
    require(selection.get(record["word_id"]) == card, f"card_id_not_in_selection:{card}")
    require(record["default_toggle_state"] == "off", f"toggle_not_off:{card}")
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
    for record in first:
        check_record(record, selection, readers)
    records_path, receipt_path = root / RECORDS, root / RECEIPT
    if write:
        records_path.parent.mkdir(parents=True, exist_ok=True)
        records_path.write_bytes(encode_records(first))
        receipt_path.write_bytes(encode_receipt(receipt))
    else:
        if records_path.read_bytes() != encode_records(first):
            raise Refusal("committed_records_drift")
        if receipt_path.read_bytes() != encode_receipt(receipt):
            raise Refusal("committed_receipt_drift")
    result: dict[str, Any] = receipt
    return result
