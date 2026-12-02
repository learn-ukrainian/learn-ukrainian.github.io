"""Compare the recovered A1 cohort with a code-built word-card output."""

from __future__ import annotations

import argparse
import hashlib
import sys
from collections import Counter
from pathlib import Path

from scripts.atlas import word_card_foundation as foundation
from scripts.atlas import word_card_sources as src
from scripts.atlas.a1_word_cards import selected_assertions

ROOT = Path(__file__).resolve().parents[2]
SELECTION = Path("registry/atlas/a1/selection.json")
INVENTORY = Path("registry/atlas/a1-v1-inventory.json")
SLICES = tuple(f"slice{number}" for number in range(2, 7))
FIELDS = ("spelling", "pos", "gender", "aspect", "paradigm", "stress", "cefr")
RECOVERED_COUNT = 236


def read(path):
    raw = path.read_bytes()
    return foundation.parse(raw), hashlib.sha256(raw).hexdigest()


def census(root=ROOT):
    """Reconcile the historical card IDs against the W2 selection and its VESUM identities."""
    selection, selection_sha = read(root / SELECTION)
    inventory, inventory_sha = read(root / INVENTORY)
    inventory_digest = foundation.digest(inventory)
    foundation.require(selection["schema_version"] == "atlas-a1-selection.v1", "Unsupported A1 selection")
    vesum_sha = inventory["sources"]["vesum_pipeline_identity"]["canonical_jsonl_sha256"]
    foundation.require(selection["word_store"]["vesum_sha256"] == vesum_sha, "Selection VESUM snapshot differs")
    selected, by_entry, word_ids = {}, {}, set()
    for row in selection["records"]:
        word_id, status = row["word_id"], row["status"]
        foundation.require(word_id not in word_ids and status in {"selected", "held"}, "Invalid A1 selection row")
        word_ids.add(word_id)
        if status == "selected":
            card_id = row["card_id"]
            foundation.require(card_id not in selected and row["entry"]["source"] == "vesum",
                               "Duplicate card ID or non-VESUM selection")
            selected[card_id] = row
        entry = row.get("entry")
        if isinstance(entry, dict) and entry["source"] == "vesum":
            entry_id = entry["entry_id"]
            foundation.require(type(entry_id) is int and entry_id not in by_entry, "Invalid or duplicate VESUM entry")
            by_entry[entry_id] = row
    counts = selection["counts"]
    foundation.require((len(word_ids), len(selected), len(word_ids) - len(selected))
                       == (counts["words"], counts["selected"], counts["held"]), "Selection counts do not reconcile")

    cohort, historical_entries, slice_shas = {}, set(), {}
    for name in SLICES:
        manifest, slice_shas[name] = read(root / f"registry/atlas/a1-v1-{name}.json")
        foundation.require(manifest["inventory_sha256"] == inventory_digest,
                           "Recovered slice inventory pin differs")
        entries = {}
        for claim in manifest["claims"]:
            if claim["field"] == "spelling":
                card_id, entry_id = claim["card_id"], claim["entry_id"]
                foundation.require(card_id not in entries and type(entry_id) is int,
                                   "Invalid or duplicate historical spelling identity")
                entries[card_id] = entry_id
        cards = manifest["card_ids"]
        foundation.require(len(cards) == len(entries) and set(cards) == entries.keys(),
                           "Historical spelling claims do not cover the slice")
        for card_id in cards:
            entry_id = entries[card_id]
            foundation.require(card_id not in cohort and entry_id not in historical_entries,
                               "Duplicate historical card ID or VESUM entry")
            historical_entries.add(entry_id)
            row = by_entry.get(entry_id)
            item = {"slice": name, "card_id": card_id, "vesum_entry_id": entry_id,
                    "word_id": row["word_id"] if row else None}
            if card_id in selected and selected[card_id] is row:
                item.update(status="matched", reason="same_card_id_and_vesum_entry")
            elif card_id in selected or (row and row["status"] == "selected"):
                item.update(status="unresolved", reason="selection_identity_conflict")
            else:
                item.update(status="missing", reason=row["reason"] if row else "no_word_store_entry")
            cohort[card_id] = item
    foundation.require(len(cohort) == RECOVERED_COUNT, "Historical cohort must contain 236 distinct cards")
    return {
        "inputs": {"selection_sha256": selection_sha, "inventory_sha256": inventory_sha, "vesum_sha256": vesum_sha,
                   "slice_manifests_sha256": slice_shas},
        "counts": {"recovered": len(cohort), "selected": len(selected),
                   "membership": dict(Counter(item["status"] for item in cohort.values())),
                   "membership_reasons": dict(Counter(item["reason"] for item in cohort.values())),
                   "selected_ids_outside_cohort": len(selected.keys() - cohort.keys())},
        "membership": list(cohort.values()),
    }


def recovered_cards(receipt, paths, membership):
    """Use only the five assemblies whose bytes match the historical recovery pins."""
    cards, hashes = {}, {}
    pins = receipt["historical_slices"]
    foundation.require(pins.keys() == set(SLICES), "Historical recovery receipt must pin all five slices")
    for name, path in zip(SLICES, paths, strict=True):
        slice_doc, sha = read(path)
        foundation.require(sha == pins[name]["assembly_file_sha256"], f"{name} historical assembly digest differs")
        by_id = {card["card_id"]: card for card in slice_doc["cards"]}
        expected = {item["card_id"] for item in membership if item["slice"] == name}
        foundation.require(len(slice_doc["cards"]) == pins[name]["cards"] == len(expected)
                           and by_id.keys() == expected, f"{name} historical assembly IDs differ")
        cards.update(by_id)
        hashes[name] = sha
    return cards, hashes


def built_cards(directory):
    cards, hashes, build_ids = {}, {}, set()
    for path in sorted(directory.glob("*.json")):
        card, sha = read(path)
        foundation.require(card["card_id"] == path.stem, "Built card ID differs from its filename")
        cards[path.stem], hashes[path.stem] = card, sha
        build_ids.add(card["build"]["build_id"])
    foundation.require(len(build_ids) == 1, "Built cards must belong to one nonempty build")
    return cards, {"build_id": build_ids.pop(), "cards_sha256": foundation.digest(hashes)}


def canonical_paradigm_slot(slot: str, *, keep_gender: bool) -> str | None:
    """Map a raw VESUM tag or a builder slot name onto the builder's canonical slot name.

    Historical paradigm assertions store the raw tag (`noun:anim:f:v_dav`). The builder stores
    the `vesum_slot` name (`v_dav.s`). A key that is not a grammatical slot stays unclassified.
    """
    if not isinstance(slot, str) or not slot:
        return None
    if ":" in slot:
        mapped = src.vesum_slot(slot.split(":"), keep_gender, include_related=True)
    else:
        tokens = slot.split(".")
        if not tokens or any(token not in src.SLOT_ORDER for token in tokens):
            return None
        mapped = src.slot_key(tokens)
    if not mapped:
        return None
    name = src.slot_name(mapped)
    if isinstance(name, str) and name:
        return name
    return None


def _card_pos(card: dict) -> str | None:
    card_id = card.get("card_id")
    for assertion in card.get("assertions", ()):
        if assertion.get("field") != "pos" or assertion.get("subject") != {"kind": "card", "id": card_id}:
            continue
        value = assertion.get("value")
        if isinstance(value, str) and value:
            return value
    key = card.get("key_at_creation")
    pos = key.get("pos") if isinstance(key, dict) else None
    if isinstance(pos, str) and pos:
        return pos
    return None


def _canonical_paradigm_values(values: dict, *, keep_gender: bool) -> dict | None:
    folded: dict[str, set] = {}
    for slot, forms in values.items():
        name = canonical_paradigm_slot(slot, keep_gender=keep_gender)
        if name is None:
            return None
        folded.setdefault(name, set()).update(forms)
    return {key: sorted(folded[key]) for key in sorted(folded)}


def _canonical_slots(slots, *, keep_gender: bool) -> list | None:
    names = []
    for slot in slots:
        name = canonical_paradigm_slot(slot, keep_gender=keep_gender)
        if name is None:
            return None
        names.append(name)
    return sorted(names)


def paradigm_difference_class(old: dict, new: dict, before: dict, after: dict) -> str:
    """Separate a slot-key spelling difference from a form-set difference.

    `slot_key_only` when both sides name the same canonical slots with the same forms and the
    same field state. Anything else, including a key that will not map, stays `unresolved`.
    """
    pos = _card_pos(new) or _card_pos(old)
    if pos is None:
        return "unresolved"
    keep_gender = pos in {"adj", "verb"}
    old_values = _canonical_paradigm_values(before["values"], keep_gender=keep_gender)
    new_values = _canonical_paradigm_values(after["values"], keep_gender=keep_gender)
    old_conflicts = _canonical_slots(before["conflict_slots"], keep_gender=keep_gender)
    new_conflicts = _canonical_slots(after["conflict_slots"], keep_gender=keep_gender)
    same_forms = (old_values is not None and old_values == new_values and before["state"] == after["state"]
                  and old_conflicts is not None and old_conflicts == new_conflicts)
    key_spelling_differs = before["values"] != after["values"] or before["conflict_slots"] != after["conflict_slots"]
    if same_forms and key_spelling_differs:
        return "slot_key_only"
    return "unresolved"


def difference_counts(differences: list) -> dict:
    """Count parity differences by class. Key-format-only rows are not unresolved."""
    classes = Counter(item["class"] for item in differences)
    return {
        "differences": len(differences),
        "unresolved_differences": classes["unresolved"],
        "slot_key_only_differences": classes["slot_key_only"],
        "difference_classes": dict(sorted(classes.items())),
    }


def field_value(card, field, assertions):
    """Read the selected literal values, retaining all alternatives when the field conflicts."""
    resolution = card["fields"].get(field, {})
    state = resolution.get("state")
    propositions = resolution.get("propositions", {})
    conflict_slots = {slot for slot, prop in propositions.items() if prop["state"] == "conflict"}
    if propositions:
        ids = {aid for prop in propositions.values() for aid in selected_assertions(prop)}
        ids.update(aid for entry in resolution["values"] if entry["value_norm"].partition("=")[0] in conflict_slots
                   for aid in entry["assertion_ids"])
    else:
        ids = set(selected_assertions(resolution))
    if state == "conflict" and not propositions:
        ids.update(assertion_id for entry in resolution["values"] for assertion_id in entry["assertion_ids"])
    values, witnesses = {}, []
    for assertion_id in sorted(ids):
        assertion = assertions[assertion_id]
        foundation.require(assertion["field"] == field and assertion["subject"] == {"kind": "card", "id": card["card_id"]},
                           "Field resolution references another field or subject")
        value = assertion["value"]
        if field == "paradigm":
            slot, variants = value["slot"], value["forms"]
        else:
            slot, variants = field, value if isinstance(value, list) else [value]
        foundation.require(isinstance(slot, str) and isinstance(variants, list)
                           and all(isinstance(variant, str) for variant in variants), "Invalid parity field value")
        values.setdefault(slot, set()).update(variants)
        witnesses.append({key: assertion[key] for key in ("source_id", "snapshot_id", "locator", "value")})
    visible_state = state if state in {"conflict", "suppressed"} else ("present" if values else "empty")
    return {
        "state": visible_state,
        "conflict_slots": sorted(conflict_slots),
        "values": {key: sorted(forms) for key, forms in values.items()},
    }, witnesses


def compare(membership, recovered, built):
    """Compare exact card IDs. Stating which source is right requires separate evidence."""
    rows, differences = [], []
    for item in membership:
        card_id = item["card_id"]
        if card_id not in built:
            rows.append(item | {"field_status": "built_card_missing"})
            continue
        old, new = recovered[card_id], built[card_id]
        indexes = [{a["assertion_id"]: a for a in card["assertions"]} for card in (old, new)]
        foundation.require(all(len(index) == len(card["assertions"])
                               for index, card in zip(indexes, (old, new), strict=True)), "Duplicate assertion ID")
        rows.append(item | {"field_status": "compared"})
        for field in FIELDS:
            before, before_sources = field_value(old, field, indexes[0])
            after, after_sources = field_value(new, field, indexes[1])
            if before != after:
                kind = paradigm_difference_class(old, new, before, after) if field == "paradigm" else "unresolved"
                differences.append({"card_id": card_id, "field": field, "class": kind, "old": before,
                                    "new": after, "old_witnesses": before_sources, "new_witnesses": after_sources})
    return rows, differences


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Account for the 236 recovered A1 word cards against the W2 selection.\n"
                    "Use compare when you have the pinned historical outputs and one code-built card directory.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python -m scripts.atlas.word_card_parity census
  .venv/bin/python -m scripts.atlas.word_card_parity compare \\
    --recovery-receipt data/datasets/word-cards/receipts/a1-original50-recovery.json \\
    --recovered slice2.json slice3.json slice4.json slice5.json slice6.json --built-cards build/cards
Outputs: JSON diagnostic on stdout. All inputs are read-only.
Exit codes: 0 diagnostic produced, 1 input refused, 2 invalid command line.
Related: #13581, docs/atlas/word-cards/a1-v1-inventory.md.""",
    )
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("census", help="account for each recovered card in the tracked W2 selection")
    comparison = commands.add_parser("compare", help="compare the seven code-filled fields for each built card")
    comparison.add_argument("--recovery-receipt", type=Path, required=True, help="Recovery receipt JSON from #13564")
    comparison.add_argument("--recovered", nargs=len(SLICES), type=Path, required=True,
                            metavar=("SLICE2", "SLICE3", "SLICE4", "SLICE5", "SLICE6"),
                            help="Five historical assembly JSON files in slice order")
    comparison.add_argument("--built-cards", type=Path, required=True,
                            help="One builder output's cards directory containing <card_id>.json files")
    args = parser.parse_args(argv)
    try:
        report = census()
        report["fields"] = FIELDS
        if args.operation == "compare":
            receipt, receipt_sha = read(args.recovery_receipt)
            old, old_sha = recovered_cards(receipt, args.recovered, report["membership"])
            new, build = built_cards(args.built_cards)
            report["inputs"].update(recovery_receipt_sha256=receipt_sha, historical_assemblies_sha256=old_sha,
                                    built=build)
            report["membership"], report["differences"] = compare(report["membership"], old, new)
            report["counts"].update(built=len(new), compared=len(old.keys() & new.keys()),
                                    missing_built_cards=len(old.keys() - new.keys()),
                                    **difference_counts(report["differences"]))
        sys.stdout.buffer.write(foundation.canonical(report) + b"\n")
        return 0
    except foundation.Refusal as error:
        print(f"REFUSED: {error}", file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        print("REFUSED: invalid or inaccessible parity input", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
