"""The v10 field inventory, in display order. An outcome never grants export permission."""

from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path

# Primary field -> other assertion / link names in the same row of fields-v10.md.
# Preserve individual resolutions (including the subject and paradigm slot) within a group.
FIELD_GROUPS = {
    "spelling": ("mwe_form",),
    "stress": ("stress_variant_of",),
    "pos": ("grammatical_label", "gender", "aspect", "grammar"),
    "paradigm": (),
    "homograph_of": ("linked_forms",),
    "definition_uk": ("sense_label",),
    "gloss_en": ("english_gloss",),
    "examples": (),
    "government": (),
    "aspect_pair": (),
    "collocations": (),
    "synonyms": ("synonym",),
    "antonyms": ("antonym",),
    "idioms": (),
    "proverbs": (),
    "style": ("register",),
    "heritage_status": ("regional",),
    "etymology": (),
    "spelling_variants": ("orthoepy", "orthography"),
    "paronyms": (),
    "job_names": (),
    "diminutives": (),
    "word_family": (),
    "audio": (),
    "picture": (),
    "component_of": ("mwe_frame", "see_also", "frequency"),
    "excluded": (),
}
GROUP_OF = {name: key for key, others in FIELD_GROUPS.items() for name in (key, *others)}
SENSE_FIELDS = frozenset({"definition_uk", "gloss_en", "examples", "government", "collocations", "synonyms",
                          "antonyms", "idioms", "proverbs", "style", "regional", "paronyms", "job_names",
                          "diminutives", "word_family"})
PARALLEL_FIELDS = SENSE_FIELDS | {"grammar", "linked_forms", "aspect_pair", "audio", "picture", "orthoepy", "orthography"}


def extraction_facts(ledger: dict) -> dict:
    """Retain only replay inputs, never candidate text, private notes or precomputed reasons."""
    fields = ledger["fields"]
    facts = {name: item["disposition"] for name, item in fields.items()
             if name in GROUP_OF and item["disposition"] != "asserted"}
    sources = fields.get("definition_uk", {}).get("sources", {})
    out: dict = {
        "dispositions": facts,
        "empty_lookups": sorted(source for source, item in sources.items()
                                if item.get("has") is False and item.get("used") is False
                                and item.get("reason") == "source_absent"),
        "held_slots": sorted({r["slot"] for r in ledger.get("held", []) if r["kind"] == "paradigm_slot"}),
    }
    absent = sorted({r["slot"] for r in ledger.get("held", []) if r["kind"] == "paradigm_absent"})
    if absent:
        out["absent_slots"] = absent
    reasons = {r["slot"]: r["reason"] for r in ledger.get("held", [])
               if r["kind"] in ("paradigm_slot", "paradigm_absent") and r.get("reason")}
    if reasons:
        out["slot_reasons"] = dict(sorted(reasons.items()))
    return out


def _missing(card: dict, field: str) -> dict:
    facts = card["field_ledger"]
    disposition = facts["dispositions"].get(field)
    refs = [f"field_ledger/dispositions/{field}"] if disposition else []
    reason = "extraction_not_finished"
    if field == "excluded" or (field == "aspect_pair" and card["key_at_creation"]["pos"] != "verb"):
        reason, refs = "does_not_apply", ["policy:v10" if field == "excluded" else "key_at_creation/pos"]
    elif disposition == "not_applicable":
        reason = "does_not_apply"
    elif disposition == "not_in_frozen_inputs":
        reason = "source_not_available"
    elif disposition == "source_absent" and field == "definition_uk":
        from scripts.atlas.word_card_meanings import SOURCES

        consumed = card["build"].get("inputs", {}).get("S", {}).get("consumed", {})
        if facts["empty_lookups"] == sorted(SOURCES) and re.fullmatch("[0-9a-f]{64}", consumed.get("content_sha256", "")):
            reason = "no_evidence"
            refs += ["field_ledger/empty_lookups", "build/inputs/S/consumed"]
    return {"reason": reason, "evidence_refs": refs}


def _resolved(card, subject, name, resolution, slot=None):
    row = {"subject": subject, "field": name}
    if slot is not None:
        row["slot"] = slot
    ids = {aid for value in resolution["values"]
           if slot is None or value["value_norm"].partition("=")[0] == slot for aid in value["assertion_ids"]}
    if resolution["state"] == "conflict":
        return {**row, "reason": "sources_disagree", "evidence_refs": sorted(ids)}
    if resolution["selected"] and ids:
        return {**row, "evidence_refs": sorted(ids)}
    return {**row, **_missing(card, name)}


def field_outcomes(card: dict) -> list[dict]:
    """Resolve each subject independently. An unsearched legacy gap is never a negative result."""
    cid = card["card_id"]
    senses = {s["sense_id"]: s["fields"] for s in card["senses"] if s["state"] in {"active", "unsplit"}}
    links: dict[tuple[str, str], list] = {}
    for link in card["links"]:
        for endpoint in link["endpoints"]:
            if link["state"] == "active" and endpoint["id"] == cid:
                key = (endpoint.get("sense_id", cid), link["type"])
                links.setdefault(key, []).append(link["link_id"])
    rows = []
    for primary, others in FIELD_GROUPS.items():
        names = (primary, *others)
        subjects = {sid: fields for sid, fields in senses.items()
                    if primary in SENSE_FIELDS or any(n in fields or (sid, n) in links for n in names)}
        if not subjects or any(n in card["fields"] or (cid, n) in links for n in names):
            subjects[cid] = card["fields"]
        for subject, fields in subjects.items():
            found = []
            for name in names:
                resolution = fields.get(name)
                cited_links = links.get((subject, name), [])
                if name == "paradigm":
                    slots = (resolution or {}).get("propositions", {})
                    for slot, prop in slots.items():
                        found.append(_resolved(card, subject, name, {**prop, "values": resolution["values"]}, slot))
                    held_slots = set(card["field_ledger"]["held_slots"])
                    slot_reasons = card["field_ledger"].get("slot_reasons") or {}
                    for slot in sorted(held_slots - slots.keys()):
                        refs = ["field_ledger/held_slots"] + (
                            [f"slot_reason:{slot}:{slot_reasons[slot]}"] if slot in slot_reasons else []
                        )
                        found.append({"subject": subject, "field": name, "slot": slot,
                                      "reason": "extraction_not_finished", "evidence_refs": refs})
                    for slot in sorted(set(card["field_ledger"].get("absent_slots") or ()) - slots.keys() - held_slots):
                        refs = ["field_ledger/absent_slots"] + (
                            [f"slot_reason:{slot}:{slot_reasons[slot]}"] if slot in slot_reasons else []
                        )
                        found.append({"subject": subject, "field": name, "slot": slot,
                                      "reason": "does_not_apply", "evidence_refs": refs})
                    if found:
                        continue
                if resolution:
                    row = _resolved(card, subject, name, resolution)
                    if "reason" not in row:
                        row["evidence_refs"].extend(sorted(cited_links))
                    found.append(row)
                elif cited_links:
                    found.append({"subject": subject, "field": name, "evidence_refs": sorted(cited_links)})
            if not found or (primary == "definition_uk" and primary not in fields):
                found.append({"subject": subject, "field": primary, **_missing(card, primary)})
            rows.extend(found)
    return rows


def report(card: dict) -> dict:
    """Expand references for private inspection. Read old v1 cards without rewriting their versions."""
    from scripts.atlas.word_card_resolver import _recompute

    card = copy.deepcopy(card)
    if "field_ledger" not in card:
        card["field_ledger"] = extraction_facts({"fields": {}})
    _recompute(card)
    assertions = {a["assertion_id"]: a for a in card["assertions"] if a["status"] == "active"}
    links = {link["link_id"]: link for link in card["links"]}
    grouped: dict[str, list] = {key: [] for key in FIELD_GROUPS}
    for row in card["field_outcomes"]:
        if "reason" not in row:
            values = []
            for ref in row["evidence_refs"]:
                link = links.get(ref)
                if link:
                    values.append({"value": link["endpoints"], "basis": link["basis"],
                                   "link_id": ref, "assertion_ids": link["assertion_ids"],
                                   "sources": [assertions[i] for i in link["assertion_ids"] if i in assertions]})
                else:
                    values.append({key: assertions[ref][key] for key in
                                   ("value", "source_id", "snapshot_id", "locator", "producer")})
            row = {**row, "values": values}
        grouped[GROUP_OF[row["field"]]].append(row)
    return grouped


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect all 27 field groups on a shared word card.\nUse for private diagnostics, never publication.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Example:
  .venv/bin/python -m scripts.atlas.word_card_fields docs/atlas/word-cards/examples/vybihaty-imperf.json
Outputs: JSON with cited values or missing reasons on stdout. Writes no files.
Exit codes: 0 success, 1 unreadable or malformed card, 2 usage error.
Related: docs/atlas/word-cards/schema.md, #15285.""")
    parser.add_argument("card", type=Path, help="One assembled v1 JSON file, e.g. cards/wc_example.json")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(report(json.loads(args.card.read_bytes())), ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"Cannot inspect card: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
