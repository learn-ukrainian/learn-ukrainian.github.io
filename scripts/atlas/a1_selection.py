"""Generate the fresh A1 word-card selection and allocate its new card identities."""

import argparse
import fcntl
import hashlib
import json
import os
import secrets
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from scripts.atlas import a1_slice6_inputs
from scripts.atlas import word_card_foundation as foundation
from scripts.atlas.a1_vocabulary_inventory import serialize
from scripts.atlas.allocate_pilot_identities import identity_allocation_check, normalized
from scripts.atlas.normalization import normalize_atlas_text
from scripts.curriculum.evidence.lock import atomic_write
from scripts.curriculum.evidence.word_records import is_formula, printed

ROOT = Path(__file__).resolve().parents[2]
WORDS = Path("curriculum/l2-uk-en/evidence/a1/_words.yaml")
INVENTORY = Path("registry/atlas/a1-v1-inventory.json")
COMPANION = Path("registry/atlas/identity/a1-selection.json")
SELECTION = Path("registry/atlas/a1/selection.json")


def prior_allocation(root):
    """Audit the original pilot and replay the previously allocated slices."""
    registry = foundation.load(root / "registry/atlas/identity/registry.json")
    pilot = foundation.load(root / "registry/atlas/pilot/pilot-v1.json")
    identity_allocation_check(registry, pilot)
    latest = foundation.load(root / a1_slice6_inputs.MANIFEST)
    foundation.require(foundation.digest(latest) == a1_slice6_inputs.MANIFEST_SHA256,
                       "The prior A1 allocation manifest differs from its reviewed digest")
    effective = a1_slice6_inputs.allocation(
        registry, foundation.load(root / a1_slice6_inputs.COMPANION), latest["allocation_pins"], root,
    )
    return effective, foundation.load(root / INVENTORY)


def selection_plan(words, registry, inventory, snapshot):
    """Use source identities for matches and spelling only to detect unresolved collisions."""
    cards = {entry["card_id"]: entry for entry in registry["entries"]}
    by_vesum = defaultdict(set)
    by_spelling = defaultdict(set)
    pilot_matches = defaultdict(set)
    for card_id, entry in cards.items():
        key = entry["key_at_creation"]
        if entry["card_kind"] != "mwe":
            by_spelling[normalize_atlas_text(key["spelling"]), key["pos"]].add(card_id)
        for locator in key["source_keys"]:
            if locator["source_id"] == "vesum":
                by_vesum[locator["key"]].add(card_id)
    for row in inventory["rows"]:
        mapping = row["mapping"]
        if mapping.get("pilot", {}).get("reason") == "authenticated_pilot_match":
            pilot_matches[mapping["entry_id"]].add(mapping["pilot"]["card_id"])

    rows = []
    new = {}
    for word in words:
        word_id = word["id"]
        row = {"word_id": word_id, "text": printed(word), "word_sha256": foundation.digest(word)}
        rows.append(row)
        if is_formula(word):
            row.update(status="held", reason="unsupported_formula")
            continue
        evidence = word["entry"]
        row.update(pos=word["pos"], entry=evidence)
        if evidence == "unresolved" or evidence["source"] != "vesum":
            row.update(status="held", reason="missing_mapping")
            continue
        entry_id = evidence["entry_id"]
        locator = f"vesum:entry:{entry_id}"
        direct = by_vesum[locator]
        proven = direct | pilot_matches[entry_id]
        candidates = proven or by_spelling[normalize_atlas_text(word["lemma"]), word["pos"]]
        if len(proven) == 1:
            card_id = next(iter(proven))
            entry = cards[card_id]
            key = entry["key_at_creation"]
            if (entry["state"] == "active" and entry["card_kind"] != "mwe"
                    and (key["spelling"], key["pos"]) == (normalized(word["lemma"]), word["pos"])):
                row.update(status="selected", card_id=card_id,
                           mapping="vesum_entry" if direct else "authenticated_pilot_match")
                continue
        if candidates or not word["forms"]:
            row.update(status="held",
                       reason="ambiguous_mapping" if len(candidates) > 1 else "missing_mapping",
                       candidate_card_ids=sorted(candidates))
            continue
        proper = any("prop" in form["tags"].split(":") for form in word["forms"])
        new[word_id] = {
            "card_kind": "proper_name" if proper else "lexeme",
            "key_at_creation": {
                "spelling": normalized(word["lemma"]), "pos": word["pos"],
                "source_keys": [{"source_id": "vesum", "key": locator, "snapshot_id": snapshot}],
            },
        }
        row.update(status="selected", mapping="new_allocation")

    reused = Counter(row["card_id"] for row in rows if "card_id" in row)
    for row in rows:
        if reused[row.get("card_id")] > 1:
            row.update(status="held", reason="ambiguous_mapping", candidate_card_ids=[row.pop("card_id")])
            del row["mapping"]
    return rows, new


def allocation_companion(registry, new, card_ids):
    """Bind the added card IDs to their creation keys and mint history."""
    base = foundation.digest(registry)
    build = "a1-selection-allocation@sha256:" + foundation.digest({"base_sha256": base, "keys": new})
    last_event = max((int(event["event_id"][3:]) for event in registry["events"]), default=0)
    entries, events = [], []
    for number, (word_id, spec) in enumerate(new.items(), start=last_event + 1):
        card_id = card_ids[word_id]
        entry = dict(spec, card_id=card_id, created_in_build=build, state="active", senses=[])
        entries.append(entry)
        events.append({"event_id": f"ie_{number:04d}", "kind": "mint", "cards": [card_id],
                       "build_id": build,
                       "evidence": foundation.canonical({"word_id": word_id, **spec}).decode()})
    return {"schema_version": "atlas-a1-selection-allocation.v1", "base_sha256": base,
            "entries": entries, "events": events}


def check_companion(registry, new, companion):
    entries = companion["entries"]
    foundation.require(len(entries) == len(new), "The A1 allocation has a different set of creation keys")
    card_ids = dict(zip(new, (entry["card_id"] for entry in entries), strict=True))
    foundation.require(companion == allocation_companion(registry, new, card_ids),
                       "The A1 allocation differs from its creation keys or mint history")
    effective = dict(registry, entries=registry["entries"] + entries, events=registry["events"] + companion["events"])
    foundation.registry_check(effective)
    return card_ids


def allocate(path, selection_path, registry, new):
    """Publish the new companion once, using the existing opaque card ID format."""
    # Lock the identity directory for the existence check and atomic write, with no lock file to clean up.
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX)
        if path.exists():
            return check_companion(registry, new, foundation.load(path))
        foundation.require(not selection_path.exists(),
                           "Restore the missing identity companion for the existing A1 selection from Git")
        card_ids = {word_id: "wc_" + "".join(secrets.choice(foundation.ALPHABET) for _ in range(12))
                    for word_id in new}
        companion = allocation_companion(registry, new, card_ids)
        check_companion(registry, new, companion)
        atomic_write(path, serialize(companion).encode())
        return card_ids
    finally:
        os.close(directory)


def run(root, *, check=False, allocate_ids=False):
    raw_words = (root / WORDS).read_bytes()
    store = yaml.safe_load(raw_words)
    foundation.schema(store, "evidence-words-v1.schema.json")
    foundation.require(store["level"] == "a1", "Expected an A1 word store")
    words = store["words"]
    foundation.require(len({word["id"] for word in words}) == len(words), "Duplicate A1 word ID")
    anchors = [word["entry"]["entry_id"] for word in words
               if isinstance(word["entry"], dict) and word["entry"]["source"] == "vesum"]
    foundation.require(len(set(anchors)) == len(anchors), "Duplicate A1 VESUM entry ID")
    registry, inventory = prior_allocation(root)
    vesum = store["built_with"]["vesum"]
    foundation.require(vesum == inventory["sources"]["vesum_pipeline_identity"]["canonical_jsonl_sha256"],
                       "VESUM snapshot differs from the prior identity mapping evidence")
    rows, new = selection_plan(words, registry, inventory, "vesum@sha256:" + vesum)
    path = root / COMPANION
    output = root / SELECTION
    if allocate_ids:
        return {"allocated": len(allocate(path, output, registry, new))}
    foundation.require(path.is_file(), "The A1 identity companion is missing. Restore it from Git for an existing "
                       "selection, or use --allocate for a new selection.")
    raw_companion = path.read_bytes()
    card_ids = check_companion(registry, new, foundation.parse(raw_companion))
    for row in rows:
        if row["word_id"] in card_ids:
            row["card_id"] = card_ids[row["word_id"]]
    counts = dict(Counter(row.get("reason", row.get("mapping")) for row in rows))
    selection = {
        "schema_version": "atlas-a1-selection.v1",
        "word_store": {"path": WORDS.as_posix(), "sha256": hashlib.sha256(raw_words).hexdigest(),
                       "vesum_sha256": vesum},
        "identity": {"base_sha256": foundation.digest(registry), "companion_path": COMPANION.as_posix(),
                     "companion_sha256": hashlib.sha256(raw_companion).hexdigest()},
        "counts": {"words": len(words), "selected": sum(row["status"] == "selected" for row in rows),
                   "held": sum(row["status"] == "held" for row in rows), "by_disposition": counts},
        "records": rows,
    }
    content = serialize(selection).encode()
    if check:
        foundation.require(output.is_file() and output.read_bytes() == content,
                           "The committed A1 selection differs from the generated bytes")
    else:
        atomic_write(output, content)
    return selection["counts"]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Generate the A1 Atlas selection from the fresh-build word store.\n"
                    "Use it to prepare card inputs before assembly or certification.",
        epilog="""Examples:
  .venv/bin/python -m scripts.atlas.a1_selection --allocate
  .venv/bin/python -m scripts.atlas.a1_selection
  .venv/bin/python -m scripts.atlas.a1_selection --check
Outputs: --allocate creates registry/atlas/identity/a1-selection.json once.
          Default regenerates registry/atlas/a1/selection.json using that allocation.
          --check compares selection bytes and writes nothing. All modes print counts.
Exit codes: 0 succeeded, 1 input or replay refused, 2 invalid CLI usage.
Related: docs/atlas/word-cards/schema.md, #13569.
""",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--allocate", action="store_true", help="Create or verify the identity companion (default off).")
    mode.add_argument("--check", action="store_true", help="Compare the generated selection byte for byte (default off).")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(run(ROOT, check=args.check, allocate_ids=args.allocate), sort_keys=True))
    except foundation.Refusal as error:
        parser.exit(1, f"A1 selection refused: {error}\n")
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as error:
        parser.exit(1, f"A1 selection refused: could not read or validate the inputs ({type(error).__name__})\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
