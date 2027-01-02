"""One admission decision per assertion, for a specific destination and inventory (#15281)."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from scripts.atlas import word_card_certification as certification
from scripts.atlas import word_card_foundation as foundation

ROOT = Path(__file__).resolve().parents[2]
PILOT_REGISTER_PIN_PATH = ROOT / "registry/atlas/pilot/pilot-v1.register-pin.json"
_HISTORICAL_SOURCE_ID = "".join(("sum", "11"))
# The build records every source read, including empty results, under this key.
# It is not a permissions-register source.
_READ_LOG_INPUT_KEY = "consumed"
# These books share the textbooks table, but have register rows and scopes of their own, or none.
_RESTRICTED_BOOK = re.compile(r"(?:^|[\s:/])(?:ulp-\d|anna-ohoiko-|owned-|private-|uni-|pohribnyi-)")


class AdmissionRefusal(ValueError):
    """A projection cannot preserve its permission or citation contract."""


def checked_withdrawals(entries: list[dict]) -> list[dict]:
    if not isinstance(entries, list):
        raise AdmissionRefusal("Withdrawals must be an array")
    result = []
    for entry in entries:
        if (not isinstance(entry, dict) or set(entry) != {"selector", "justification"}
                or not isinstance(entry["justification"], str) or not entry["justification"].strip()):
            raise AdmissionRefusal("Withdrawal requires a selector and nonempty justification")
        selector = entry["selector"]
        if (not isinstance(selector, dict) or not selector or set(selector) - {"source_id", "locator"}
                or any(not isinstance(v, str) or not v.strip() for v in selector.values())):
            raise AdmissionRefusal("Withdrawal selects a source_id, a locator, or both")
        result.append(copy.deepcopy(entry))
    return sorted(result, key=foundation.canonical)


def _matches(assertion: dict, selector: dict) -> bool:
    return all(
        assertion["source_id"] == value if key == "source_id" else
        value in {assertion["locator"], assertion.get("source_record_key")}
        for key, value in selector.items()
    )


def _names_restricted_book(assertion: dict) -> bool:
    """A card serialized before its converter knew these books cites them as ordinary textbooks."""
    value = assertion.get("value")
    passage = value.get("passage") if isinstance(value, dict) else None
    places = [assertion["locator"], assertion.get("source_record_key")]
    if isinstance(passage, dict):
        places += [passage.get("source_file"), passage.get("chunk_id")]
    return assertion["source_id"] == "textbooks" and any(_RESTRICTED_BOOK.search(str(p)) for p in places if p)


def _filter_reason(assertion: dict, source: dict | None, withdrawn: set[str],
                   scope: str) -> str | None:
    if assertion["status"] != "active":
        return "inactive"
    if assertion["assertion_id"] in withdrawn:
        return "withdrawn"
    if source is None or scope not in source.get("appears_in", []):
        return f"{scope}_scope_absent"
    if _names_restricted_book(assertion):
        return "misattributed_source"
    # Context is retained in the internal card. No Soviet dictionary payload
    # enters this modern-definition dataset, even when its scope says dataset.
    if assertion["source_id"] == _HISTORICAL_SOURCE_ID or assertion["field"] in {
        "russification_exposed", "soviet_colonization_context",
    }:
        return "historical_context_only"
    producer = assertion["producer"]
    if producer["kind"] == "estimator" or ("derived_id" in producer and producer["kind"] != "generator"):
        return "derived_without_lineage"
    mapping = assertion.get("mapping", {})
    if mapping.get("confidence") in ("low", "unresolved") or mapping.get("ambiguous", False):
        return "unresolved_mapping"
    if assertion["review"]["status"] == "rejected":
        return "rejected"
    return None


def _bound_register_source_ids(card: dict) -> list[str] | None:
    """Register sources an assembled card binds: ``S`` except the read log, plus ``V``.

    A1 selection cards pin ``register_entries_digest`` over that set (the
    builder's frozen sources, meaning sources, supplemental sources, and
    VESUM). A key that is not a register source fails closed in
    ``register_entries_digest`` and does not match.
    """
    inputs = card.get("build", {}).get("inputs")
    if not isinstance(inputs, dict):
        return None
    sources, validation = inputs.get("S"), inputs.get("V")
    if not isinstance(sources, dict) or not isinstance(validation, dict):
        return None
    source_ids = (set(sources) - {_READ_LOG_INPUT_KEY}) | set(validation)
    if not source_ids or any(not isinstance(item, str) or not item.strip() for item in source_ids):
        return None
    return sorted(source_ids)


def _register_matches(card: dict, register: dict, register_hash: str, pilot_pin: Path) -> bool:
    expected = card["build"]["inputs"]["R"]["register"]["content_sha256"]
    if expected in {register_hash, foundation.digest(register)}:
        return True
    source_sets = [
        [source["id"] for source in register["sources"]],
        sorted({a["source_id"] for a in card["assertions"] if "source_id" in a}),
    ]
    if card["build"]["inputs"]["R"].get("assembler", {}).get("ref") == "scripts/atlas/word_card_assembly.py":
        # Assembly pins the whole pilot selection, including sources absent
        # from an individual card. VESUM validation assertions are separate.
        source_sets.append(json.loads(pilot_pin.read_bytes())["source_ids"])
    bound = _bound_register_source_ids(card)
    if bound is not None:
        source_sets.append(bound)
    for source_ids in source_sets:
        try:
            if (expected == foundation.register_entries_digest(register, source_ids)
                    and all(a["source_id"] in source_ids for a in card["assertions"] if "source_id" in a)):
                return True
        except (foundation.Refusal, KeyError):
            continue
    return False


def derivation_index(derivations: dict | None) -> dict[str, dict]:
    """Bind the input edges and output identity to the id recorded on the certified assertion."""
    if derivations is None:
        return {}
    foundation.schema(derivations, "word-card-derivation-v1.schema.json")
    records: dict[str, dict] = {}
    for entry in derivations["entries"]:
        identity = {k: entry[k] for k in ("generator", "generator_version", "rules_version", "inputs")}
        identity["configuration_sha256"] = entry["configuration"]["sha256"]
        identity["output"] = {k: entry["output"][k] for k in ("kind", "key")}
        key = "wd_" + foundation.digest(identity)[:24]
        if key != entry["derived_id"] or key in records:
            raise AdmissionRefusal("Stale or duplicate derivation identity")
        records[key] = entry
    return records


def affected(seeds: set[str], records: dict[str, dict]) -> tuple[set[str], set[str]]:
    """Follow assertion outputs through any number of steps to all consumers (§12.2)."""
    assertions, consumers = set(seeds), set()
    changed = True
    while changed:
        changed = False
        for key, entry in records.items():
            output = entry["output"]
            generated = output["kind"] == "assertion"
            if key in consumers or (assertions.isdisjoint(entry["inputs"]["assertion_ids"])
                                    and not (generated and output["key"] in assertions)):
                continue
            consumers.add(key)
            if generated and output["key"] not in assertions:
                assertions.add(output["key"])
                changed = True
    return assertions, consumers


def produces(entry: dict, assertion: dict) -> bool:
    """The companion and the assertion must name one another and agree on the output bytes."""
    output = entry["output"]
    return (entry["kind"] == "generated_assertion" and output["key"] == assertion["assertion_id"]
            and output["content_sha256"] == foundation.digest(assertion) and bool(entry["inputs"]["assertion_ids"]))


def _origin(a: dict, card: dict, entry: dict | None, inventory: dict, destination: str) -> dict | None:
    producer = a["producer"]
    if (entry is None or entry["status"] != "active" or "invalidated_by" in entry
            or not produces(entry, a)
            or not entry["generator"].strip() or not entry["generator_version"].strip()
            or entry["generator"] != producer["name"] or entry["generator_version"] != producer.get("version")
            or entry["build_id"] != card["build"]["build_id"] or not entry["build_id"].strip()
            or entry["rules_version"] != card["build"]["rules_version"] or not entry["rules_version"].strip()
            or entry["configuration"]["sha256"] == "0" * 64 or not entry["configuration"]["ref"].strip()
            or "method" not in producer):
        return None
    inputs = entry["inputs"]
    origin = {"producer": producer, "inputs": inputs, "configuration_sha256": entry["configuration"]["sha256"],
              "output_sha256": entry["output"]["content_sha256"]}
    if producer["method"] == "model":
        review = a["review"]
        subject = a["subject"]
        meanings = [key for key in inputs["assertion_ids"] if key in inventory
                    and inventory[key][0] is card and inventory[key][1].get("field") == "definition_uk"
                    and inventory[key][1]["subject"] == subject
                    and foundation.nonempty(inventory[key][1]["value"])
                    and inventory[key][1]["producer"]["kind"] == "source_extract"]
        if (a["source_id"] != "course_authored" or len(meanings) != 1 or subject["kind"] != "sense"
                or not any(s["sense_id"] == subject["id"] and s["state"] == "active" for s in card["senses"])
                or review["status"] != "reviewed" or destination not in review.get("approved_for", [])
                or not review.get("record", "").strip() or not review.get("lane", "").strip()):
            return None
        origin.update(source_meaning=meanings[0], review=review)
    return copy.deepcopy(origin)


def _field(assertion: dict, source: dict, register: dict) -> dict:
    source_id = source["id"]
    reference = assertion["licence_ref"]
    if (reference["register_source_id"] != source_id
            or reference["register_version"] != register["schema_version"]
            or not assertion["locator"].strip() or not assertion["snapshot_id"].strip()
            or set(reference.get("appears_in", source["appears_in"])) != set(source["appears_in"])
            or not foundation.nonempty(source.get("citation", {}).get("form"))
            or not foundation.nonempty(source.get("terms", {}).get("licence", {}).get("name"))):
        raise AdmissionRefusal("Incomplete or mismatched field citation")
    return {
        "assertion_id": assertion["assertion_id"], "subject": copy.deepcopy(assertion["subject"]),
        "field": assertion["field"], "value": copy.deepcopy(assertion["value"]),
        "citation": {
            "source_id": source_id, "snapshot_id": assertion["snapshot_id"],
            "locator": assertion["locator"], "source_record_id": assertion.get("source_record_id"),
            "source_record_key": assertion.get("source_record_key"),
            "licence_ref": copy.deepcopy(reference), "attribution": source["citation"]["form"],
            "licence": copy.deepcopy(source["terms"]["licence"]),
            "terms_ref": f"docs/sources/permissions-register.yaml#sources/{source_id}/terms",
        },
    }


@dataclass(frozen=True)
class Admission:
    fields: dict[str, dict]
    refusals: dict[str, str]
    statuses: dict[str, str]
    register_hash: str
    operator_decisions: list[dict]
    withdrawals: list[dict]


@certification.certification_run()
def admit(
    cards: list[dict], *, destination: str, register_path: Path | None = None,
    withdrawals: list[dict] | None = None, derivations: dict | None = None,
    allow_candidates: bool = False, pilot_pin: Path = PILOT_REGISTER_PIN_PATH,
) -> Admission:
    """Return only cited, permitted values. Candidate mode is for labelled private previews."""
    if destination not in {"dataset", "site", "internal"}:
        raise AdmissionRefusal("Unknown destination")
    withdrawals = checked_withdrawals([] if withdrawals is None else withdrawals)
    if not cards or len({c["card_id"] for c in cards}) != len(cards):
        raise AdmissionRefusal("Input cards must be nonempty and unique")
    register_bytes = (register_path or certification.PERMISSIONS_REGISTER_PATH).read_bytes()
    register_hash = hashlib.sha256(register_bytes).hexdigest()
    register = yaml.safe_load(register_bytes)
    # Projection annotations extend the assembled card schema, not certification.
    schema = json.loads(certification.SCHEMA_PATH.read_bytes())
    schema["properties"].update({
        "card_version": {"type": "string", "minLength": 1},
        "known_gaps": {"type": "array"},
    })
    validator = Draft202012Validator(schema)
    statuses = {}
    for card in cards:
        if not validator.is_valid(card):
            raise AdmissionRefusal("Invalid word-card schema")
        if card["state"] != "active":
            raise AdmissionRefusal("Only active cards may be projected")
        try:
            certification.load_certified_card_for_export(card, required_approval=destination)
        except certification.UncertifiedCardRefusal:
            if not allow_candidates:
                raise
            statuses[card["card_id"]] = "CANDIDATE"
        else:
            statuses[card["card_id"]] = "CERTIFIED"
        if not _register_matches(card, register, register_hash, pilot_pin):
            raise AdmissionRefusal("Projection register differs from card register")
    sources = {s["id"]: s for s in register["sources"]}
    if len(sources) != len(register["sources"]) or not all(map(foundation.nonempty, sources)):
        raise AdmissionRefusal("Duplicate or empty register source")
    for source in sources.values():
        scopes = source.get("appears_in", [])
        if not isinstance(scopes, list) or any(scope not in {"internal", "site", "dataset"} for scope in scopes):
            raise AdmissionRefusal("Invalid register source scopes")

    records = derivation_index(derivations)
    inventory = {}
    versions = {card["card_id"]: card["build"]["card_version"] for card in cards}
    for card in cards:
        for a in card["assertions"]:
            if a["assertion_id"] in inventory:
                raise AdmissionRefusal("Duplicate assertion identity")
            inventory[a["assertion_id"]] = (card, a)
    withdrawn: set[str] = set()
    for entry in withdrawals:
        matches = {key for key, (_, a) in inventory.items()
                   if a["status"] == "active" and _matches(a, entry["selector"])}
        if not matches:
            raise AdmissionRefusal("Withdrawal selector matches no active assertion")
        withdrawn.update(matches)
    withdrawn, _ = affected(withdrawn, records)
    generated = {entry["output"]["key"] for entry in records.values() if entry["output"]["kind"] == "assertion"}
    fields, refusals, pending = {}, {}, {}
    for key, (card, a) in inventory.items():
        reason = _filter_reason(a, sources.get(a.get("source_id")), withdrawn, destination)
        if reason:
            refusals[key] = reason
            continue
        source = sources[a["source_id"]]
        if a["producer"]["kind"] != "generator":
            if key in generated:  # the companion knows better than the label
                refusals[key] = "derived_without_lineage"
                continue
            fields[key] = _field(a, source, register)
            continue
        origin = _origin(a, card, records.get(a["producer"].get("derived_id")), inventory, destination)
        if origin is None:
            refusals[key] = "derived_without_lineage"
            continue
        inputs = origin["inputs"]
        pins = inputs["card_versions"]
        if (set(pins) != set(inputs["card_ids"]) or any(versions.get(k) != v for k, v in pins.items())
                or any(k not in inventory or (statuses[card["card_id"]] == "CERTIFIED"
                       and statuses[inventory[k][0]["card_id"]] != "CERTIFIED") for k in inputs["assertion_ids"])):
            refusals[key] = "stale_input"
            continue
        pending[key] = _field(a, source, register) | origin

    # Only admitted assertions can support a new value. Missing, blocked and cyclic inputs stay out.
    while pending:
        ready = [k for k, field in pending.items() if fields.keys() >= set(field["inputs"]["assertion_ids"])]
        if not ready:
            refusals.update(dict.fromkeys(pending, "ineligible_input"))
            break
        for key in ready:
            fields[key] = pending.pop(key)
    return Admission(fields, refusals, statuses, register_hash, register.get("operator_decisions", []), withdrawals)
