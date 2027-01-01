"""Assemble word cards over the frozen pilot, the reviewed A1 selection or a pinned post-A1 range.

Reads the admitted inventory, the frozen identity registry, the held `sources.db` / `vesum.db` / ULIF raw cache
and the permissions register. The pilot emits its source-scoped learner subset. The A1 selection emits private
cards and decision-queue coverage for every selected identity, including named holds.
Every Ukrainian value is a verbatim source value with its exact locator; nothing is generated, translated or
paraphrased. Derived ULIF forms are attached only after they authenticate against the held raw page.
Frequency is the lemma row of the offline GRAC wordlist snapshot (never a live call; a miss is held as unknown).
English gloss and example candidates come from the pinned stores with stable candidate ids and are written to
`decision-queue.json`; code never picks one: a field is asserted only when the committed judgment batch
(`--judgments`) selects current candidates with their exact store text and current digests, otherwise it is held
`judgment_pending`, and a judgment that does not bind refuses the build with a typed reason.

Assembly consumes the frozen identity allocation and the reviewed A1 sense companion. It checks each persistent
identity against its creation and mint evidence at load, at construction and before every build and verification.
It reads sources without modifying them. The same inputs give byte-identical cards. The build id covers
every row and query result it consumed. Cards are host-only build output: every write and deletion is refused in
the primary checkout and in every sibling worktree, and inside the running checkout only into git-ignored paths.

Exit codes of the CLI: 0 success, 1 source/data refusal, 2 usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import yaml
from lu_machinery.common.git_context import sanitized_git_env
from lu_machinery.common.scratch import ensure_scratch_root
from lu_machinery.guardrails import worktree_containment as containment
from lu_machinery.storage.topology import StoreBinding, StoreRefusal, resolve_store, store_data_dir

from scripts.atlas import word_card_foundation as foundation
from scripts.atlas import word_card_meanings as meanings
from scripts.atlas import word_card_sources as src
from scripts.atlas.allocate_pilot_identities import (
    BUILD_PREFIX,
    HOLDING_BUILD_PREFIX,
    IDENTITY_REFUSAL,
    identity_allocation_check,
    is_proper_name,
    label_pos,
    normalize_mwe_form,
    seeds,
)
from scripts.atlas.word_card_resolver import CONF_ORDER, _project, _recompute, aid, card_version
from scripts.lexicon import ulif_raw_cache

ASSEMBLER_VERSION = "pilot-assembly-v9"
A1_ASSEMBLER_VERSION = "a1-selection-assembly.v2"
# Registry mappings track the sense allocation rule, independently of assembly replay rules.
A1_SENSE_MAP_VERSION = "a1-selection-assembly.v1"
A1_SELECTION_VERSION = "atlas-a1-selection.v1"
A1_SELECTION_SHA256 = "a74d6d4b07016c0bc8122c722f00c9f37cf0c1246ad774c52320da3c1f86d4eb"
A1_SENSE_COMPANION = Path("registry/atlas/identity/a1-selection-senses.json")
A1_SENSE_ALLOCATION_VERSION = "atlas-a1-selection-senses.v1"
A1_SENSE_ALLOCATION_SHA256 = "1d16a78cdb0cc79891825f1d3778b554fca157724616ff15996121d3e682fab9"
# Build holds that `mint-a1-senses` resolves with one appended `unsplit` holding sense (inventory status, reason).
A1_MINTABLE_HOLDS = frozenset({("held", "sense_allocation_missing"),
                               ("existing", "existing_inventory_holding_sense_unallocated")})
RANGE_VERSION = "word-card-range.v1"
# CTO proper-name scope (#8977 / #8981, OO-38). Add learner names explicitly;
# source CEFR evidence alone never expands this set.
LEARNER_PROPER_NAME_ALLOWLIST = frozenset({"ЮНЕСКО"})
ALIAS_ORDER = ("uid", "register_position", "content", "query_headword_label", "vesum_entry_form", "table_row")
# Register source id -> (independence group, tier): schema.md §9.1 (lineage lives in R until the register records it).
# ukrainian_word_stress follows the register entry (ULIF-derived stress data, 2026-10-06): one lineage with ULIF.
LINEAGE = {
    "ulif": ("G-ULIF", 1),
    "frazeolohichnyi": ("G-ULIF", 1),
    "vesum": ("G-VESUM", 1),
    "puls": ("G-PULS", 2),
    "ukrainian_word_stress": ("G-ULIF", 2),
    "sum20": ("G-ULIF", 1),
    # A slovnyk.me copy of the same СУМ-20 work: the same lineage, never independent corroboration.
    "sum20_slovnyk_mirror": ("G-ULIF", 2),
    "vts_busel_slovnyk_me": ("G-VTS?", 2),
    "grac": ("G-GRAC", 2),
    # dmklinger is built from Wiktionary and DBnary (register entry): the community lineage.
    "dmklinger": ("G-WIKI", 2),
    # The slovnyk.me ukreng dictionary copies Балла; the register records no lineage, so it never corroborates.
    "slovnyk_me": ("G-BALLA?", 2),
    "textbooks": ("G-TEXTBOOKS", 2),
    "literary_corpus": ("G-LITERARY", 2),
}
# Fields where code lists candidates and a reviewed judgment chooses (approval DEC-2C2C-REGEN condition 1): every
# candidate, a single one included, waits as `judgment_pending` until the committed judgment file selects it.
JUDGMENT_FIELDS = ("english_gloss", "examples")
SENSE_JUDGMENT_FIELDS = frozenset({"examples"})
GLOSS_SOURCES = ("dmklinger", "slovnyk_me")
EXAMPLE_SOURCES = ("textbooks", "literary_corpus")
# Store-direct witnesses outside the frozen manifest rows: no persistent source record; the verifier re-reads them.
SUPPLEMENTAL_SOURCES = frozenset({"grac", *GLOSS_SOURCES, *EXAMPLE_SOURCES})
JUDGMENTS_VERSION = "atlas-word-card-judgments.v1"
QUEUE_VERSION = "atlas-word-card-decision-queue.v1"
TEXTBOOK_SELECTION = Path("docs/l2-uk-direct/textbook-selection.yaml")
GENDER_WORDS = {"чоловічого": "m", "жіночого": "f", "середнього": "n"}
# ULIF label lead words that name a PULS part of speech (PULS prints «іменник», «дієслово (недок.)», «числівник»).
LABEL_HEADS = {"іменник", "прикметник", "прислівник", "дієслово", "числівник", "сполучник", "прийменник", "займенник"}
CARD_FIELDS = (
    "spelling", "stress", "pos", "grammatical_label", "gender", "aspect", "paradigm", "cefr", "frequency",
    "heritage_status", "transliteration", "english_gloss", "spelling_variants",
)
MWE_FIELDS = ("mwe_form", "mwe_frame", "cefr", "frequency", "heritage_status", "english_gloss")
SENSE_FIELDS = (
    "definition_uk", "gloss_en", "sense_label", "register", "synonyms", "antonyms", "examples",
    "russification_exposed", "collocations",
)
RELATION_FIELDS = ("synonyms", "antonyms")
# WC-S requirement -> the card/sense fields that carry it (issue #8981 §word-card-source-coverage).
REQUIREMENT_FIELDS = {
    "WC-S01": ("definition_uk", "register", "pos", "grammatical_label", "synonyms", "antonyms"),
    "WC-S02": ("examples", "collocations", "frequency"),
    "WC-S03": ("spelling", "spelling_variants"),
    "WC-S04": ("heritage_status",),
    "WC-S05": ("heritage_status",),
    "WC-S06": ("cefr",),
    "WC-S07": ("stress", "paradigm"),
    "WC-S08": ("russification_exposed",),
    "WC-S09": ("synonyms", "antonyms", "definition_uk", "sense_label", "examples", "collocations"),
    "WC-S10": ("spelling", "stress", "pos", "paradigm", "cefr", "sense_label", "synonyms", "antonyms", "examples",
               "mwe_form"),
}
# Fields no frozen pilot input can supply. The reason is a closed vocabulary; it is never "absent from the world".
NOT_IN_FROZEN_INPUTS = {
    "heritage_status": "no heritage/etymology source (Грінченко, ЕСУМ) is in the frozen pilot S",
    "transliteration": "no register source produces it; the migrated atlas0 aliases are generator output",
    "gloss_en": "English gloss candidates are offered on the card field english_gloss; no source places them on a "
                "sense",
    "spelling_variants": "no spelling-variant source (Правопис 2019) is in the frozen pilot S",
    "russification_exposed": "no СУМ-11 / Антоненко contrast adjudication is in the frozen pilot S",
    "collocations": "no collocation source is in the frozen pilot S",
    "register": "no register-label source (СУМ-20 / ВТС labels) is in the frozen pilot S",
    "mwe_frame": "slot words are not separable from the aggregator entry body without an extractor",
}
# Normaliser versions this build carries (schema.md §12.1: every version a selector may pin stays available in R).
NORMALISERS = {"norm-v1": src.norm_v1}
# A1 sense source order after ULIF (#13624). СУМ-11 is never a meaning source.
A1_MEANING_ORDER = meanings.SOURCES
A1_MEANING_VERSION = "a1-modern-meanings.v1"
# Projection decisions that place a partition with another identity; any other withheld decision is partial evidence.
A1_OTHER_IDENTITY = frozenset({"unbound_partition", "vts_header_genitive_conflicts_with_bound_entry"})
SENSE_RULE_ALIGNED = "rules:one-unit-alignment"
SENSE_RULE_HOLDING = "rules:unsplit-holding"


class AssemblyError(foundation.Refusal):
    """Fixed, privacy-safe diagnostics only."""


class MissingAllocation(AssemblyError):
    """A card, sense or source record the frozen registry does not allocate (schema.md §13)."""


class JudgmentRefusal(AssemblyError):
    """A committed judgment that does not bind to the build's current candidates; `reason` is a closed code."""

    def __init__(self, reason: str, card_id: str | None = None, field: str | None = None):
        self.reason = reason
        super().__init__(f"{reason}: card {card_id} field {field}" if card_id else reason)


ALLOCATION_REFUSAL = IDENTITY_REFUSAL


def need(condition, message):
    if not condition:
        raise AssemblyError(message)


def allocated(condition):
    if not condition:
        raise MissingAllocation(ALLOCATION_REFUSAL)


def audit_allocation(registry: dict, manifest: dict) -> None:
    """The registry's persistent identities are the frozen pilot allocation (allocate_pilot_identities), or refuse."""
    try:
        identity_allocation_check(registry, manifest)
    except foundation.Refusal:
        raise MissingAllocation(ALLOCATION_REFUSAL) from None


def squeeze(text: str) -> str:
    """Letters and digits only, case-folded: containment test that ignores markup, punctuation and stress."""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFC", text.replace(src.ACUTE, "")).casefold())


def strip_aggregator_markup(text: str) -> str:
    return re.sub(r"\[/?'\]", "", text)


# --- loading -------------------------------------------------------------------------------------------

class Inputs:
    """Everything `build` reads, loaded once and read-only."""

    def __init__(self, manifest, registry, register, sources, hashes, wp3_units, heldout="unverified", *,
                 judgments=None, books=None, a1=False):
        self.manifest = manifest
        self.a1 = a1
        self.registry = registry
        self.register_doc = register
        self.register = {s["id"]: s for s in register["sources"]}
        self.register_version = register["schema_version"]
        # Committed judgment batch, (card_id, field) -> entry; the textbook selection that attributes corpus rows.
        judgments = empty_judgments() if judgments is None else judgments
        self.judgments = judgment_index(judgments)
        self.judgments_sha256 = foundation.digest(judgments)
        self.books = {} if books is None else books
        self.books_sha256 = foundation.digest(self.books)
        self.sources = sources
        self.hashes = hashes
        self.wp3_units = wp3_units
        self.heldout = heldout
        if a1:
            self.units, self.entry_by_unit, self.sense_events = a1_allocation(manifest, registry)
            self.records, self.record_ids = {}, {}
        else:
            selection = manifest["selection"]
            self.units = selection["units"]
            self.records = {r["locator"]: r for r in selection["source_records"]}
            self.entry_by_unit, self.sense_events = pilot_allocation(manifest, registry)
            self.record_ids = {(r["source_id"], r["locator"]): bound_source_record(registry, r)
                               for r in selection["source_records"]}
        self.check_allocation()

    def check_allocation(self) -> None:
        """Re-audit the CURRENT registry against the frozen allocation and every derived view against it.

        Run at construction and again by `build` and `verify`: a registry or view changed after construction is
        refused with a fixed diagnostic, never refreshed, and no earlier success is cached.
        """
        try:
            if self.a1:
                allocated(foundation.digest(self.manifest) == self.hashes["manifest"]
                          and foundation.digest(self.registry) == self.hashes["registry_file"]
                          and (self.units, self.entry_by_unit, self.sense_events)
                          == a1_allocation(self.manifest, self.registry)
                          and not self.records and not self.record_ids)
                return
            audit_allocation(self.registry, self.manifest)
            selection = self.manifest["selection"]
            entry_by_unit, sense_events = pilot_allocation(self.manifest, self.registry)
            record_ids = {(r["source_id"], r["locator"]): bound_source_record(self.registry, r)
                          for r in selection["source_records"]}
            current = (self.units, self.records, self.entry_by_unit, self.sense_events, self.record_ids)
            expected = (selection["units"], {r["locator"]: r for r in selection["source_records"]}, entry_by_unit,
                        sense_events, record_ids)
        except foundation.Refusal:
            raise
        except (KeyError, TypeError, AttributeError, ValueError) as error:  # malformed inputs or views
            raise MissingAllocation(ALLOCATION_REFUSAL) from error
        allocated(current == expected)


def a1_allocation(selection: dict, registry: dict) -> tuple[list, dict, dict]:
    """Bind the selected rows to the effective registry and its existing sense mints."""
    entries = {entry["card_id"]: entry for entry in registry["entries"]}
    units, entry_by_unit = [], {}
    sense_ids: set[str] = set()
    for row in selection["records"]:
        if row["status"] != "selected":
            continue
        entry = entries[row["card_id"]]
        key = entry["key_at_creation"]
        allocated(entry["state"] == "active" and entry["card_kind"] in {"lexeme", "proper_name"}
                  and (key["spelling"], key["pos"]) == (row["text"], row["pos"]))
        unit = {"unit_key": row["word_id"], "entry_type": "lexeme_candidate",
                "vesum_entry": row["entry"]["entry_id"]}
        units.append(unit)
        entry_by_unit[unit["unit_key"]] = entry
        sense_ids.update(sense["sense_id"] for sense in entry["senses"])
    allocated(len(units) == selection["counts"]["selected"] == len(entry_by_unit)
              == len({entry["card_id"] for entry in entry_by_unit.values()}))
    sense_events = {event["to"][0]: json.loads(event["evidence"]) for event in registry["events"]
                    if event["kind"] == "sense_mint" and event["to"][0] in sense_ids}
    allocated(set(sense_events) == sense_ids)
    return units, entry_by_unit, sense_events


def load_a1_registry(selection: dict, base: dict) -> dict:
    """Admit the reviewed W2 input and replay its pinned allocation read-only."""
    from scripts.atlas import a1_selection

    foundation.fields(selection, ("schema_version", "word_store", "identity", "counts", "records"))
    for row in selection["records"]:
        common = ("status", "text", "word_id", "word_sha256")
        if row["status"] == "selected":
            foundation.fields(row, (*common, "entry", "pos", "card_id", "mapping"))
        else:
            foundation.fields(row, (*common, "reason"), ("entry", "pos", "candidate_card_ids"))
    need(foundation.digest(selection) == A1_SELECTION_SHA256, "A1 selection differs from the reviewed W2 input")

    root = Path(__file__).resolve().parents[2]
    need(base == foundation.load(root / "registry/atlas/identity/registry.json"),
         "A1 selection requires the reviewed base identity registry")
    prior, _ = a1_selection.prior_allocation(root)
    companion_path = root / a1_selection.COMPANION
    identity = selection["identity"]
    need(foundation.digest(prior) == identity["base_sha256"]
         and foundation.file_digest(companion_path) == identity["companion_sha256"],
         "A1 selection allocation evidence differs from W2")
    companion = foundation.load(companion_path)
    effective = dict(prior, entries=prior["entries"] + companion["entries"], events=prior["events"] + companion["events"])
    foundation.registry_check(effective)
    return effective


def apply_a1_sense_companion(selection: dict, registry: dict, companion: dict) -> dict:
    """Replay the reviewed opaque sense IDs onto selected cards.

    A previously unsensed card receives either its checked ULIF sense units as active senses, or one `unsplit`
    holding sense minted for the bound СУМ-20 or ВТС source partition that carries its definitions (schema.md §6;
    no cross-source alignment, operator decision 2026-09-29). A card whose earlier A1 slice already gave it senses
    keeps them unchanged and may receive only that one holding sense, ordered after them.
    """
    foundation.fields(companion, ("schema_version", "selection_sha256", "base_sha256", "cards"))
    allocated(companion["schema_version"] == A1_SENSE_ALLOCATION_VERSION
              and companion["selection_sha256"] == foundation.digest(selection)
              and companion["base_sha256"] == foundation.digest(registry))
    _, entries_by_unit, _ = a1_allocation(selection, registry)
    prior = {entry["card_id"]: entry["senses"] for entry in entries_by_unit.values()}
    additions = companion["cards"]
    allocated(isinstance(additions, dict) and set(additions) <= set(prior))
    next_event = max(int(event["event_id"][3:]) for event in registry["events"]) + 1
    build = "a1-selection-senses@sha256:" + foundation.digest(companion)
    events = []
    senses_by_card: dict[str, list[dict]] = {}
    for card_id, senses in sorted(additions.items()):
        allocated(isinstance(senses, list) and bool(senses))
        holding = len(senses) == 1 and senses[0].get("state") == "unsplit"
        allocated(holding or not prior[card_id])
        senses_by_card[card_id] = list(prior[card_id])
        for order, sense in enumerate(senses, len(prior[card_id]) + 1):
            if holding:
                foundation.fields(sense, ("sense_id", "source_id", "locator", "snapshot_id", "row_sha256", "state"))
                allocated(sense["source_id"] in meanings.SOURCES and foundation.hex_digest(sense["row_sha256"]))
                evidence = {**sense, "card_id": card_id, "source_sense_key": sense["locator"]}
            else:
                foundation.fields(sense, ("sense_id", "locator", "snapshot_id", "row_sha256"), ("label_hold",))
                allocated(foundation.hex_digest(sense["row_sha256"])
                          and ("label_hold" not in sense or sense["label_hold"] == "ulif_source_label_case_error"))
                evidence = {**sense, "card_id": card_id, "source_id": "ulif", "source_sense_key": sense["locator"]}
            senses_by_card[card_id].append({"sense_id": sense["sense_id"], "order": order,
                                            "state": "unsplit" if holding else "active"})
            events.append({"event_id": f"ie_{next_event:04d}", "kind": "sense_mint", "cards": [card_id],
                           "to": [sense["sense_id"]], "build_id": build,
                           "evidence": foundation.canonical(evidence).decode()})
            next_event += 1
    effective = dict(registry, registry_version=registry["registry_version"] + 1,
                     entries=[dict(entry, senses=senses_by_card[entry["card_id"]])
                              if entry["card_id"] in senses_by_card else entry for entry in registry["entries"]],
                     events=registry["events"] + events)
    foundation.registry_check(effective)
    return effective


def pilot_allocation(manifest: dict, registry: dict) -> tuple[dict, dict]:
    """The audited allocation's views: unit key -> card entry, and sense id -> its mint evidence.

    Each frozen unit binds one-to-one to the card created in the pilot build whose creation source keys name the
    unit and whose single mint names the unit, its anchor row, that row's snapshot and content. Each of the card's
    senses, numbered in order, binds to its single mint under the pilot or holding build, naming the same unit and
    row and the sense's own state; a holding sense is `unsplit`. Nothing is inferred: these are the frozen records.
    """
    sha = manifest["manifest_sha256"]
    build, holding = BUILD_PREFIX + sha, HOLDING_BUILD_PREFIX + sha
    records = {r["locator"]: r for r in manifest["selection"]["source_records"]}
    units = manifest["selection"]["units"]
    pilot = [e for e in registry["entries"] if e["created_in_build"] == build]
    mints = defaultdict(list)
    for event in registry["events"]:
        for target in event.get("cards", []) + event.get("to", []):
            mints[target].append(event)
    allocated(len(pilot) == len(units) == len({u["unit_key"] for u in units}))
    entry_by_unit, sense_events = {}, {}
    for unit in units:
        anchor = records[unit["anchor_locator"]]
        matches = [e for e in pilot if unit["unit_key"] in foundation.source_keys(e)]
        allocated(len(matches) == 1)
        entry = matches[0]
        allocated((entry["card_kind"] == "mwe") == (unit["entry_type"] == "mwe_candidate"))
        events = mints[entry["card_id"]]
        allocated(len(events) == 1 and events[0]["kind"] == "mint" and events[0]["build_id"] == build)
        evidence = json.loads(events[0]["evidence"])
        allocated((evidence["source_partition"], evidence["anchor_locator"], evidence["snapshot_id"],
                   evidence["source_row_sha256"]) == (unit["unit_key"], anchor["locator"], anchor["snapshot_id"],
                                                      anchor["content_sha256"]))
        allocated([s["order"] for s in entry["senses"]] == list(range(1, len(entry["senses"]) + 1)))
        for sense in entry["senses"]:
            events = mints[sense["sense_id"]]
            allocated(len(events) == 1 and events[0]["kind"] == "sense_mint"
                      and events[0]["build_id"] in (build, holding))
            evidence = json.loads(events[0]["evidence"])
            allocated((evidence["source_partition"], evidence["anchor_locator"], evidence["source_row_sha256"],
                       evidence["state"]) == (unit["unit_key"], anchor["locator"], anchor["content_sha256"],
                                              sense["state"])
                      and (events[0]["build_id"] == build or sense["state"] == "unsplit"))
            sense_events[sense["sense_id"]] = evidence
        entry_by_unit[unit["unit_key"]] = entry
    allocated(len({e["card_id"] for e in entry_by_unit.values()}) == len(units))
    return entry_by_unit, sense_events


def bound_source_record(registry: dict, record: dict) -> dict:
    """The persistent source record a frozen row is bound to, as observed in that row's own snapshot.

    The binding is the registry correspondence whose source, locator AND snapshot are the frozen row's
    (schema.md §12.1: locators are snapshot-local, so a later snapshot reusing a row number is history, never this
    row). Exactly one record may claim the row in its snapshot; a missing, held or competing claim refuses before
    anything is attached. The returned view keeps only that snapshot's aliases, so `source_record_key` is the
    strongest alias at extraction time (schema.md §4).
    """
    snapshot, locator = record["snapshot_id"], record["locator"]

    def claims(sr):
        return [c for c in sr["correspondence"] if c["snapshot_id"] == snapshot and (
            c.get("locator") == locator or locator in c.get("candidates", []))]
    claimants = [(sr, c) for sr in registry["source_records"] for c in claims(sr)]
    if not claimants:
        raise MissingAllocation("Frozen source row has no correspondence in its own snapshot; run allocation first")
    need(len(claimants) == 1 and claimants[0][1]["status"] == "unique"
         and claimants[0][0]["source_id"] == record["source_id"],
         "Frozen source row has a held, ambiguous or competing correspondence in its own snapshot")
    sr = claimants[0][0]
    aliases = [a for a in sr["aliases"] if a["snapshot_id"] == snapshot]
    need(aliases, "Frozen source record has no alias observed in its own snapshot")
    return {**sr, "aliases": aliases}


def sha_of_file(path: Path) -> str:
    return foundation.file_digest(path)


def raw_cache_path(sources_db: Path) -> Path:
    """The held ULIF raw-response cache of this sources store (`LU_ULIF_RAW_CACHE` wins, as everywhere)."""
    return ulif_raw_cache.cache_path(sources_db)


def load_inputs(manifest_path, registry_path, register_path, sources_db, vesum_db, atlas_db, stack: ExitStack,
                scratch: Path, heldout_manifest=None, *, grac_db: Path | None = None,
                judgments_path: Path | None = None, allow_a1: bool = True):
    """Load and authenticate the frozen inputs. Source rows are re-read and compared to the frozen literal rows.

    The GRAC frequency snapshot is required (frequency is read offline only; default: the resolved local snapshot);
    the judgment batch is optional (no batch: every judgment field with candidates is held `judgment_pending`).
    """
    manifest = foundation.load(manifest_path)
    a1 = isinstance(manifest, dict) and manifest.get("schema_version") == A1_SELECTION_VERSION
    registry = foundation.load(registry_path)
    if a1:
        need(allow_a1, "The A1 selection is supported by build and verify")
        registry = load_a1_registry(manifest, registry)
        companion = foundation.load(foundation.ROOT / A1_SENSE_COMPANION)
        need(foundation.digest(companion) == A1_SENSE_ALLOCATION_SHA256,
             "A1 sense companion differs from the reviewed allocation")
        registry = apply_a1_sense_companion(manifest, registry, companion)
        frozen_records = []
    else:
        foundation.manifest_check(manifest, manifest_path)
        foundation.allocation_check(manifest, registry)
        audit_allocation(registry, manifest)  # before any source store is opened or the extract is written
        frozen_records = manifest["selection"]["source_records"]
    judgments = load_judgments(judgments_path)
    books = foundation.load_register(Path(__file__).resolve().parents[2] / TEXTBOOK_SELECTION).get("sources")
    need(isinstance(books, dict), "The textbook selection has no sources mapping")
    register = foundation.load_register(register_path)
    # The register file may grow after the freeze; the referenced entries are pinned, not the whole file.
    if not a1:
        counts = foundation.selection_check(manifest["selection"], {s["id"] for s in register["sources"]})
        foundation.register_pin_check(manifest, register, manifest_path, counts)
    heldout = foundation.isolation([manifest, registry], heldout_manifest, ("registry",))
    bindings = {name: resolve_store(name, Path(__file__).resolve().parents[2], binding=StoreBinding(name, path))
                for name, path in (("sources", sources_db), ("vesum", vesum_db))}
    need(not any(isinstance(b, StoreRefusal) for b in bindings.values()), "Local source store binding refused")
    sources_db, vesum_db = bindings["sources"].path, bindings["vesum"].path
    sources_conn = foundation.readonly(stack, sources_db)
    vesum_conn = foundation.readonly(stack, vesum_db)
    atlas_conn = None if a1 else foundation.readonly(stack, atlas_db)
    raw_path = raw_cache_path(sources_db)
    need(raw_path.is_absolute() and raw_path.is_file(),
         "The ULIF raw-response cache of the sources store is missing; derived forms cannot be authenticated")
    raw_conn = foundation.readonly(stack, raw_path)
    drift = 0
    for record in frozen_records:
        conn = atlas_conn if record.get("database") == "atlas" else sources_conn
        observed = foundation.rows(conn, record["table"], record["row_key"])
        need(observed == [record["raw_row"]] and foundation.digest(observed[0]) == record["content_sha256"],
             "Source row drift against the frozen literal row; re-admit the source version")
        drift += 1
    # The GRAC snapshot is resolved and opened with the other stores, after every input audit.
    grac_db = store_path("grac", grac_db)
    need(grac_db.is_absolute() and grac_db.is_file(),
         "The GRAC frequency snapshot is missing; frequency is read only from the offline snapshot")
    grac_conn = foundation.readonly(stack, grac_db)
    sources = src.PilotSources(sources_conn, vesum_conn, raw_conn, store_data_dir(sources_db).parent,
                               grac=grac_conn)
    vesum_sha = sources.vesum_canonical_sha()
    if a1:
        need(vesum_sha == manifest["word_store"]["vesum_sha256"], "VESUM snapshot differs from the W2 selection")
        wp3, extracted = [], {"tables": {}, "content_sha256": foundation.digest({})}
    else:
        entry_ids = sorted(r["raw_row"]["id"] for r in frozen_records if r["table"] == "ulif_dictua_entries")
        extract = scratch / "pilot-wp3-extract.sqlite"
        require_host_only([extract])
        extracted = src.write_extract(sources_conn, entry_ids, extract)
        wp3 = wp3_card_units(extract, set(entry_ids))
    source_ids = {r["source_id"] for r in frozen_records} | set(meanings.SOURCES) | SUPPLEMENTAL_SOURCES
    if a1:
        source_ids |= {"vesum", "puls", "ulif"}
    hashes = {
        "sources_file": sha_of_file(sources_db),
        "vesum_canonical": vesum_sha,
        "atlas_file": sha_of_file(atlas_db) if not a1 else None,
        "registry_file": foundation.digest(registry) if a1 else sha_of_file(registry_path),
        "register_entries": foundation.register_entries_digest(register, sorted(source_ids)),
        "manifest": foundation.digest(manifest) if a1 else manifest["manifest_sha256"],
        "frozen_rows_verified": drift,
        "extract_rows": extracted["tables"],
        "extract_sha256": extracted["content_sha256"],
    }
    return Inputs(manifest, registry, register, sources, hashes, wp3, heldout, judgments=judgments, books=books, a1=a1)


def wp3_card_units(extract: Path, entry_ids: set[int]):
    from scripts.projects.open_model_data.review_build.components import (
        ComponentContext,
        c3_relations,
        c4_phraseology,
    )
    from scripts.projects.open_model_data.review_build.components.wp3_sources import STORE
    from scripts.projects.open_model_data.review_build.snapshot import SnapshotReader

    kept = []
    with SnapshotReader({STORE: extract}) as reader:
        ctx = ComponentContext(reader, {})
        for module in (c3_relations, c4_phraseology):
            for unit in module.iter_card_units(ctx):
                parent = int(unit.parent_key.rpartition("=")[2])
                if parent in entry_ids:
                    kept.append(unit)
    return kept


# --- sense placement (schema.md §6, identity.md §8) --------------------------------------------------------

def relation_units(wp3_units, entry_id: int) -> dict[str, list]:
    """The entry's C3 synonym/antonym units by kind, in extraction order."""
    parent = f"ulif_dictua_entries:id={entry_id}"
    by_kind = defaultdict(list)
    for u in wp3_units:
        if u.parent_key == parent and u.candidate.operation in RELATION_FIELDS:
            by_kind[u.candidate.operation].append(u)
    return by_kind


def aligned_sense(senses: list[dict], units_of_kind: list) -> dict | None:
    """The one rule: automatic only when the card has exactly one ACTIVE sense and the source one unit."""
    active = [s for s in senses if s["state"] == "active"]
    return active[0] if len(active) == 1 and len(units_of_kind) == 1 else None


def holding_sense(senses: list[dict]) -> dict | None:
    return next((s for s in senses if s["state"] == "unsplit"), None)


def needs_holding_sense(senses: list[dict], units_by_kind: dict[str, list]) -> bool:
    """True when an accepted unit cannot be aligned and the card has no `unsplit` sense to hold it.

    Allocation and assembly share this check: the allocator appends exactly the senses the build will need.
    """
    if holding_sense(senses) is not None:
        return False
    return any(u.candidate.outcome == "accepted" and aligned_sense(senses, units) is None
               for units in units_by_kind.values() for u in units)


# --- assertion construction ----------------------------------------------------------------------------

class Builder:
    """Collects the assertions of one card and keeps ids unique."""

    def __init__(self, register: dict, register_version: int):
        self.register = register
        self.register_version = register_version
        self.assertions: dict[str, dict] = {}

    def add(self, subject_kind, subject_id, field, value, value_norm, source_id, snapshot_id, locator, version,
            confidence="high", mapping=None, record=None):
        group, tier = LINEAGE[source_id]
        subject = {"kind": subject_kind, "id": subject_id}
        entry = self.register[source_id]
        a = {
            "assertion_id": aid(source_id, snapshot_id, locator, subject, field, value_norm, version),
            "subject": subject,
            "field": field,
            "value": value,
            "value_norm": value_norm,
            "source_id": source_id,
            "snapshot_id": snapshot_id,
            "locator": locator,
            "extraction_version": version,
            "extraction_confidence": confidence,
            "producer": {"kind": "source_extract", "name": f"{source_id} extractor", "version": version},
            "review": {"status": "none"},
            "licence_ref": {"register_source_id": source_id, "register_version": self.register_version,
                            "appears_in": list(entry.get("appears_in", []))},
            "independence_group": group,
            "tier": tier,
            "status": "active",
        }
        if record:
            a["source_record_id"] = record["source_record_id"]
            aliases = sorted(record["aliases"], key=lambda x: ALIAS_ORDER.index(x["kind"]) if x["kind"] in
                             ALIAS_ORDER else len(ALIAS_ORDER))
            if aliases:
                a["source_record_key"] = aliases[0]["key"]
        if mapping:
            a["mapping"] = mapping
        self.assertions.setdefault(a["assertion_id"], a)
        return a["assertion_id"]


def mapping(confidence, basis, ambiguous=False, note=None):
    out = {"confidence": confidence, "basis": basis}
    if ambiguous:
        out["ambiguous"] = True
    if note:
        out["note"] = note
    return out


# --- lexeme evidence ----------------------------------------------------------------------------------

def label_part_of_speech(label: str) -> str | None:
    """The PULS-comparable part of speech a ULIF label names: plural-only nouns and surnames are nouns."""
    if label.startswith(("множинний іменник", "прізвище", "власна назва")):
        return "іменник"
    head = label.split()[0].rstrip(",") if label else ""
    return head if head in LABEL_HEADS else None


def parse_gender(label: str) -> list[str]:
    head = label.split(",")[0]
    if "множинний" in head:
        return []
    return sorted({letter for word, letter in GENDER_WORDS.items() if word in head})


def parse_aspect(label: str) -> str | None:
    head = label.split(",")[0]
    if "недоконаного і доконаного" in head or "доконаного і недоконаного" in head:
        return "both"
    if "недоконаного" in head:
        return "imperf"
    if "доконаного" in head:
        return "perf"
    return None


def vesum_gender(lemma_rows: list[dict]) -> list[str]:
    found = set()
    for row in lemma_rows:
        tokens = row["tags"].split(":")
        if row["pos"] == "noun" and row["word_form"] == row["lemma"]:
            found.update(t for t in tokens if t in src.GENDERS)
    return sorted(found)


def vesum_aspect(rows: list[dict]) -> str | None:
    return src.vesum_aspect_of([row["tags"] for row in rows])


def declared(forms: list[str], proper: bool) -> str:
    cleaned = [f if proper else f.lower() for f in forms]
    return "|".join(sorted(set(cleaned)))


class Ledger:
    """Field accounting: every applicable field of every card ends in exactly one disposition."""

    def __init__(self):
        self.cards: dict[str, dict] = {}
        self.unattached: list[dict] = []

    def start(self, card_id, unit_key):
        self.cards[card_id] = {"unit_key": unit_key, "fields": {}, "held": [], "notes": []}

    def field(self, card_id, name, disposition, reason=None, **extra):
        item = {"disposition": disposition}
        if reason:
            item["reason"] = reason
        item.update(extra)
        self.cards[card_id]["fields"][name] = item

    def hold(self, card_id, kind, reason, **extra):
        self.cards[card_id]["held"].append({"kind": kind, "reason": reason, **extra})


def class_homonyms(inputs: Inputs, raw: dict, unit: dict, proper: bool) -> dict[int, dict]:
    """Checked ULIF homonyms of the anchor's POS and proper/common class (identity.md §4 step 1).

    A homonym whose forms did not authenticate is kept with `paradigm: None`: an unknown competitor is never
    dropped, so it can never make another homonym's match look unique.
    """
    sources = inputs.sources
    entry_id = raw["id"]
    class_pos = label_pos(raw["grammatical_label"])
    homonyms = {}
    for row in sources.homonyms(raw["normalized_query"]):
        head_proof = sources.vesum_forms(src.unstressed(row["canonical_headword"]))
        common_proof = sources.vesum_forms(src.unstressed(row["canonical_headword"]).lower())
        same = (label_pos(row["grammatical_label"]) == class_pos
                and is_proper_name(row["grammatical_label"], row["canonical_headword"], row["sense_gloss"],
                                   head_proof, common_proof) == proper
                and (class_pos is not None or row["grammatical_label"] == raw["grammatical_label"]))
        if row["id"] != entry_id and not same:
            continue
        forms = sources.forms(row["id"])
        head = row["canonical_headword"] or (unit["literal_head"] if row["id"] == entry_id
                                             else lemma_row_head(forms or []))
        if head or forms is None or row["id"] == entry_id:
            homonyms[row["id"]] = {"head": head, "row": row, "aspect": parse_aspect(row["grammatical_label"]),
                                   "paradigm": src.ulif_paradigm(
                                       forms, pronoun=row["grammatical_label"].startswith("займенник"),
                                   ) if forms is not None else None}
    return homonyms


def puls_matches_identity(row: dict, spelling: str, proper: bool, ulif_label: str = "") -> bool:
    """A spelling-keyed common PULS row cannot identify a proper-name homonym.

    A name needs both its exact case-kept headword and an explicit source name
    label or disambiguator. A proper abbreviation also qualifies when PULS prints
    that exact uppercase abbreviation itself. A capital alone confers no scope.
    """
    word = src.unstressed(row["word"])
    source_proper = is_proper_name(row["pos"], word, row["guideword"])
    if proper and ulif_label == "абревіатура" and spelling.isupper() and word == spelling:
        source_proper = True
    return source_proper == proper and (not proper or word == spelling)


def vesum_spelling_rows(sources: src.PilotSources, spelling: str, pos: str, proper: bool) -> list[dict]:
    """Read the same-class lemma, trying lowercase for capitalized common lexemes."""
    rows = [r for r in sources.vesum_forms(spelling)
            if r["pos"] == pos and ("prop" in r["tags"].split(":")) == proper]
    if not rows and not proper and spelling != spelling.lower():
        rows = [r for r in sources.vesum_forms(spelling.lower())
                if r["pos"] == pos and "prop" not in r["tags"].split(":")]
    return rows


def assemble_lexeme(inputs: Inputs, unit: dict, entry: dict, ledger: Ledger, homograph_count: Counter,
                    match_cache: dict):
    """Assertions for a ULIF-anchored lexeme or proper-name card."""
    card_id = entry["card_id"]
    key = entry["key_at_creation"]
    spelling, pos = key["spelling"], key["pos"]
    kind = entry["card_kind"]
    proper = kind == "proper_name"
    anchor = inputs.records[unit["anchor_locator"]]
    raw = anchor["raw_row"]
    entry_id = raw["id"]
    srec = inputs.record_ids[("ulif", anchor["locator"])]
    snapshot = anchor["snapshot_id"]
    b = Builder(inputs.register, inputs.register_version)
    sources = inputs.sources
    ledger.start(card_id, unit["unit_key"])

    # ULIF homonyms of the same class and the VESUM entries of the spelling (identity.md §4): same part of speech
    # and proper names only with proper names. Common-noun evidence never attaches to a proper-name card.
    homonyms = class_homonyms(inputs, raw, unit, proper)
    keep_gender = any(len(slot) > 1 and any(t in src.GENDERS for t in slot)
                      for h in homonyms.values() if h["paradigm"] for slot in h["paradigm"]["slots"])
    vesum_rows = sources.vesum_forms(spelling)
    entries_all = src.vesum_paradigm([r for r in vesum_rows if r["pos"] == pos], keep_gender)
    wanted = {eid: e for eid, e in entries_all.items() if ("prop" in e["flags"]) == proper}
    cache_key = (entry_id, tuple(sorted(wanted)))
    if cache_key not in match_cache:
        match_cache[cache_key] = src.match_identity(entry_id, homonyms, wanted)
    match = match_cache[cache_key]
    vesum_entry = match["vesum_entry"]
    if vesum_entry is None and match["candidates"]:
        # Unselected candidate evidence stays visible in the ledger with what excluded it; it is never attached.
        ledger.hold(card_id, "identity", "vesum_correspondence_unresolved",
                    candidates=[f"vesum:entry:{c}" for c in match["candidates"]],
                    evidence={f"vesum:entry:{k}": v for k, v in match["evidence"].items()})
    vsnap = "vesum@" + inputs.hashes["vesum_canonical"][:16]
    v_conf = {"high": "high", "medium": "medium"}.get(match["confidence"], "unresolved")
    v_map = mapping(v_conf, match["basis"] if match["basis"] in {"paradigm", "stress", "entry"} else "paradigm",
                    note="; ".join(match["notes"]) or None)
    v_rows = [r for r in vesum_rows if r["entry_id"] == vesum_entry] if vesum_entry else []
    v_lemma_rows = [r for r in v_rows if r["word_form"] == r["lemma"]]
    v_locator = f"vesum:entry:{vesum_entry}" if vesum_entry else None

    head_text = raw["canonical_headword"]
    recovered = not head_text
    head_record = srec
    head_locator = f"{anchor['locator']} [canonical_headword]"
    head_confidence = "high"
    if recovered:
        paradigm_record = next((inputs.records[k] for k in unit["source_record_keys"]
                                if inputs.records[k]["table"] == "ulif_dictua_sections"), None)
        need(paradigm_record is not None, "Empty ULIF headword without the frozen paradigm section")
        head_text = unit["literal_head"]
        head_locator = f"{paradigm_record['locator']} [payload_json#/raw_html first data row]"
        head_confidence = "medium"
        head_record = inputs.record_ids[("ulif", paradigm_record["locator"])]
    else:
        need(src.nfc(head_text) == src.nfc(unit["literal_head"]), "Unit head differs from the frozen ULIF headword")

    # spelling
    spelling_rows = vesum_spelling_rows(sources, spelling, pos, proper)
    sp_norm = spelling_rows[0]["lemma"] if spelling_rows else (spelling if proper else spelling.lower())
    b.add("card", card_id, "spelling", spelling, sp_norm, "ulif", snapshot, head_locator, src.EXTRACTION["ulif_entry"],
          head_confidence, record=head_record)
    if v_lemma_rows:
        b.add("card", card_id, "spelling", v_lemma_rows[0]["lemma"], sp_norm, "vesum", vsnap, v_locator + " [lemma]",
              src.EXTRACTION["vesum"], "high", mapping=v_map)
    ledger.field(card_id, "spelling", "asserted")

    # stress: the stressed headword; a part printed with several marks declares a doublet.
    readings = src.stress_forms(head_text)
    b.add("card", card_id, "stress", readings if len(readings) > 1 else readings[0],
          declared(readings, proper) if len(readings) > 1 else (readings[0] if proper else readings[0].lower()),
          "ulif", snapshot, head_locator, src.EXTRACTION["ulif_entry"], head_confidence, record=head_record)
    vesum_stress = sorted(entries_all[vesum_entry]["stress"]) if vesum_entry else []
    if vesum_stress:
        b.add("card", card_id, "stress", vesum_stress if len(vesum_stress) > 1 else vesum_stress[0],
              declared(vesum_stress, proper), "vesum", vsnap, v_locator + " [source_comment]",
              src.EXTRACTION["vesum"], "high", mapping=v_map)
    for k in unit["source_record_keys"]:
        rec = inputs.records[k]
        if rec["source_id"] == "ukrainian_word_stress":
            payload = json.loads(rec["raw_row"]["payload_json"])
            form = src.nfc(payload["form"])
            b.add("card", card_id, "stress", form, form if proper else form.lower(), "ukrainian_word_stress",
                  rec["snapshot_id"], rec["locator"], src.EXTRACTION["uws"], "medium",
                  mapping=mapping("medium", "spelling", note="spelling-keyed migrated row"),
                  record=inputs.record_ids[("ukrainian_word_stress", rec["locator"])])
    ledger.field(card_id, "stress", "asserted",
                 vesum_stress="present" if vesum_stress else "no stress in VESUM for this entry")

    # pos
    label = raw["grammatical_label"]
    u_pos = label_pos(label)
    if u_pos:
        b.add("card", card_id, "pos", u_pos, u_pos, "ulif", snapshot, f"{anchor['locator']} [grammatical_label]",
              src.EXTRACTION["ulif_entry"], "high", record=srec)
    if v_rows:
        b.add("card", card_id, "pos", v_rows[0]["pos"], v_rows[0]["pos"], "vesum", vsnap, v_locator + " [pos]",
              src.EXTRACTION["vesum"], "high", mapping=v_map)
    if u_pos or v_rows:
        ledger.field(card_id, "pos", "asserted")
    else:
        ledger.field(card_id, "pos", "unresolved",
                     "the ULIF label names no part of speech and no VESUM entry is attached to this homonym")
    b.add("card", card_id, "grammatical_label", label, src.norm_v1(label), "ulif", snapshot,
          f"{anchor['locator']} [grammatical_label]", src.EXTRACTION["ulif_entry"], "high", record=srec)
    ledger.field(card_id, "grammatical_label", "asserted")

    # gender (nouns) and aspect (verbs)
    if pos == "noun":
        genders = parse_gender(label)
        if genders:
            b.add("card", card_id, "gender", genders, "|".join(genders), "ulif", snapshot,
                  f"{anchor['locator']} [grammatical_label]", src.EXTRACTION["ulif_entry"], "medium", record=srec)
        vg = vesum_gender(v_lemma_rows)
        if vg:
            b.add("card", card_id, "gender", vg, "|".join(vg), "vesum", vsnap, v_locator + " [tags]",
                  src.EXTRACTION["vesum"], "high", mapping=v_map)
        if genders or vg:
            ledger.field(card_id, "gender", "asserted")
        else:
            ledger.field(card_id, "gender", "not_applicable", "plural-only or no gender in the label")
    else:
        ledger.field(card_id, "gender", "not_applicable", "not a noun")
    if pos == "verb":
        aspect = parse_aspect(label)
        if aspect:
            b.add("card", card_id, "aspect", aspect, aspect, "ulif", snapshot,
                  f"{anchor['locator']} [grammatical_label]", src.EXTRACTION["ulif_entry"], "medium", record=srec)
        va = vesum_aspect(v_rows) if v_rows else None
        if va:
            b.add("card", card_id, "aspect", va, va, "vesum", vsnap, v_locator + " [tags]",
                  src.EXTRACTION["vesum"], "high", mapping=v_map)
        ledger.field(card_id, "aspect", "asserted" if (aspect or va) else "source_absent")
    else:
        ledger.field(card_id, "aspect", "not_applicable", "not a verb")

    # paradigm: per slot, ULIF (authenticated rows, accepted slots) and VESUM (every visible form of the matched
    # entry's slots), each in the source's own slots, forms and tags.
    paradigm = homonyms[entry_id]["paradigm"]
    vparadigm = entries_all[vesum_entry] if vesum_entry else None
    # The forms are parsed from the entry's paradigm section; a frozen section record is their source record.
    section_locator = next((k for k in unit["source_record_keys"]
                            if inputs.records[k]["table"] == "ulif_dictua_sections"), None)
    forms_record = inputs.record_ids[("ulif", section_locator)] if section_locator else srec
    refused, failed, withheld_slots = ulif_paradigm_slots(b, ledger, sources, card_id, entry_id, paradigm,
                                                          forms_record)
    if vparadigm:
        for slot, item in sorted(vparadigm["slots"].items()):
            name = src.slot_name(slot)
            b.add("card", card_id, "paradigm", {"slot": name, "forms": sorted(item["forms"]),
                                                "tags": sorted(item["tags"])},
                  f"{name}=" + "|".join(sorted(item["forms"])), "vesum", vsnap, f"{v_locator} [slot {name}]",
                  src.EXTRACTION["vesum"], "high", mapping=v_map)
    if (paradigm and paradigm["slots"] and not refused and not failed) or (vparadigm and vparadigm["slots"]):
        ledger.field(card_id, "paradigm", "asserted",
                     withheld_slots=withheld_slots or None,
                     identity_match=match["method"])
    elif refused:
        ledger.field(card_id, "paradigm", "held", "derived ULIF forms did not authenticate against the held raw page",
                     detail=refused)
    else:
        ledger.field(card_id, "paradigm", "not_applicable", "invariable: no inflection slots in ULIF or VESUM")

    # cefr: PULS is spelling-keyed; ambiguous on a spelling with several cards.
    puls_keys = [k for k in unit["source_record_keys"] if inputs.records[k]["source_id"] == "puls"]
    ambiguous = homograph_count[spelling.lower()] > 1
    if proper:
        ambiguous = sum(e["card_kind"] == "proper_name" and e["key_at_creation"]["spelling"] == spelling
                        for e in inputs.entry_by_unit.values()) > 1
    for k in puls_keys:
        rec = inputs.records[k]
        row = rec["raw_row"]
        if not puls_matches_identity(row, spelling, proper, raw["grammatical_label"]):
            ledger.hold(card_id, "cefr", "proper_common_identity_mismatch", locator=rec["locator"],
                        source_record_id=inputs.record_ids[("puls", rec["locator"])]["source_record_id"])
            continue
        puls_pos, label_head = row["pos"].split()[0], label_part_of_speech(raw["grammatical_label"])
        guide = f"guideword present: {row['guideword']}" if row["guideword"] else None
        if not proper and label_head and puls_pos != label_head:
            conf, note = "unresolved", f"PULS part of speech {row['pos']} differs from the ULIF label"
        else:
            conf, note = "medium", guide or "spelling-keyed PULS row"
        b.add("card", card_id, "cefr", row["level"], row["level"], "puls", rec["snapshot_id"],
              f"{rec['locator']} [level]", src.EXTRACTION["puls"], "high",
              mapping=mapping(conf, "sense" if proper else "spelling", ambiguous=ambiguous, note=note),
              record=inputs.record_ids[("puls", rec["locator"])])
    asserted_cefr = any(a["field"] == "cefr" for a in b.assertions.values())
    ledger.field(card_id, "cefr", "asserted" if asserted_cefr else ("held" if puls_keys else "source_absent"),
                 spelling_ambiguous=ambiguous if puls_keys else None)
    frequency(inputs, b, card_id, sp_norm, ambiguous, ledger)

    senses(inputs, b, unit, entry, anchor, srec, ledger)
    attach_meanings(inputs, b, entry, raw["id"], homonyms, match, proper, ledger)
    relations(inputs, b, unit, entry, srec, ledger)
    for name in NOT_IN_FROZEN_INPUTS:
        if name in CARD_FIELDS:
            ledger.field(card_id, name, "not_in_frozen_inputs", NOT_IN_FROZEN_INPUTS[name])
    return b, match


def ulif_paradigm_slots(b: Builder, ledger: Ledger, sources: src.PilotSources, card_id: str, entry_id: int,
                        paradigm: dict | None, record: dict | None = None) -> tuple[str | None, str | None, dict]:
    """Emit each slot of one bound ULIF entry with its stressed forms, or hold it.

    Rows that do not authenticate against the held raw page hold the whole entry (`forms_unauthenticated`), as does
    a recorded materializer failure (`forms_entry_failed`). A slot with an asterisk-marked, preposition-bound or
    unmapped-label row holds with those reasons, and a slot with only asterisk-marked forms holds `asterisk_marked`.
    Returns (refusal, failure, withheld slots).
    """
    failed = sources.forms_failed(entry_id)
    refused = sources.forms_status(entry_id)
    withheld_slots: dict[str, list[str]] = {}
    locator = f"ulif:ulif_forms:entry:{entry_id}"
    if refused:
        ledger.hold(card_id, "paradigm", "forms_unauthenticated", detail=refused, locator=locator,
                    **({"source_record_id": record["source_record_id"]} if record else {}))
    elif failed:
        ledger.hold(card_id, "paradigm", "forms_entry_failed", detail=failed)
    elif paradigm is None:
        raise AssemblyError("Authenticated ULIF forms have no grouped paradigm")
    else:
        forms_snapshot = "ulif-forms@sha256:" + foundation.digest(sources.forms(entry_id))
        for slot, item in sorted(paradigm["slots"].items()):
            name = src.slot_name(slot)
            if item["withheld"]:
                withheld_slots[name] = item["withheld"]
                ledger.hold(card_id, "paradigm_slot", ",".join(item["withheld"]), slot=name, source="ulif")
                continue
            b.add("card", card_id, "paradigm", {"slot": name, "forms": item["stressed"], "row_ids": item["rows"]},
                  f"{name}=" + "|".join(item["forms"]), "ulif", forms_snapshot, f"{locator}:slot:{name}",
                  src.EXTRACTION["ulif_forms"], "high", record=record)
        for slot in sorted(paradigm.get("uncertain_only", {})):
            ledger.hold(card_id, "paradigm_slot", "asterisk_marked", slot=src.slot_name(slot), source="ulif")
    return refused, failed, withheld_slots


def frequency(inputs: Inputs, b: Builder, card_id: str, lemma: str, ambiguous: bool, ledger: Ledger) -> None:
    """The lemma's GRAC frequency from the offline snapshot. The wordlist is lemma-keyed: it counts every homograph
    of the spelling, so the mapping is spelling-level. A snapshot miss is unknown (partial snapshot or below its
    floor), never zero, and is held with the snapshot's coverage."""
    snapshot = inputs.sources.grac_snapshot()
    row = inputs.sources.grac_lemma(lemma)
    if row is None:
        ledger.field(card_id, "frequency", "held", "frequency_not_in_snapshot",
                     snapshot_complete=snapshot["complete"], snapshot_floor=snapshot["floor"])
        return
    value = str(row["frq"])
    b.add("card", card_id, "frequency", value, value, "grac", f"grac@sha256:{snapshot['sha256'][:16]}",
          f"grac:items:lemma:{lemma}", src.EXTRACTION["grac"], "high",
          mapping=mapping("medium", "spelling", ambiguous=ambiguous,
                          note=f"lemma-keyed {row['corpus']} wordlist row; relfreq {row['relfreq']}"))
    ledger.field(card_id, "frequency", "asserted", spelling_ambiguous=ambiguous)


def ulif_owners(registry: dict) -> dict[int, set[str]]:
    """A checked ULIF partition already owned by another card cannot seed this one."""
    owners: dict[int, set[str]] = defaultdict(set)
    for entry in registry["entries"]:
        for key in foundation.source_keys(entry):
            match = re.fullmatch(r"ulif:(?:ulif_dictua_entries:id|entry):(\d+)", key)
            if match:
                owners[int(match[1])].add(entry["card_id"])
    return owners


def a1_ulif_identity(
    sources: src.PilotSources, lemma: str, target: int, by_entry: dict, *, homonyms: dict | None = None,
) -> tuple[dict | None, str | None]:
    """Use the existing A1 matching rules and authenticate the head and gloss against the held raw page."""
    from scripts.atlas import a1_card_projection as projection

    # A shared paradigm cannot establish that the ULIF homonym is a personal name.
    if any({"fname", "lname", "pname"}.intersection(row["tags"].split(":")) for row in by_entry[target]):
        return None, "ulif_proper_name_kind_unbound"
    if homonyms is None:
        homonyms = projection.ulif_candidates(sources, lemma, by_entry)
    if not homonyms:
        return None, "ulif_entry_absent"
    keep_gender = by_entry[target][0]["pos"] in {"verb", "adj"}
    paradigms = src.vesum_paradigm([row for rows in by_entry.values() for row in rows], keep_gender)
    uid = projection.bound_ulif(homonyms, paradigms, target)
    if uid is None:
        uid = projection.definition_ulif_entry(homonyms, target, lemma, paradigms[target]["stress"], frozenset())
    if uid is None:
        return None, "ulif_identity_unresolved"
    candidate = homonyms[uid]
    if not candidate["replay"] or candidate["replay"]["content_sha256"] != candidate["row"]["content_sha256"]:
        return None, "ulif_entry_unverified"
    return candidate, None


def a1_ulif_stress_entries(
    homonyms: dict, target: int, lemma: str, vesum_stress: set[str], foreign_ulif: frozenset[int],
) -> list[dict]:
    """Authenticated ULIF entries whose headwords agree on one explicit stress for this VESUM entry."""
    from scripts.atlas import a1_card_projection as projection

    resolved, _reason, _ids = projection.headword_ulif_stress(
        homonyms, target, lemma, vesum_stress, foreign_ulif,
    )
    if resolved is None:
        return []
    locator = resolved[1]
    prefix, suffix = "ulif_dictua_entries:", "/canonical_headword"
    if not (locator.startswith(prefix) and locator.endswith(suffix)):
        return []
    raw_ids = locator.removeprefix(prefix).removesuffix(suffix).split(",")
    entries = []
    for raw_id in raw_ids:
        uid = int(raw_id)
        entry = homonyms.get(uid)
        if (entry is None or not entry["replay"]
                or entry["replay"]["content_sha256"] != entry["row"]["content_sha256"]
                or src.ACUTE not in entry["head"]):
            return []
        entries.append(entry)
    return entries


def _a1_puls_pos(citation: list[dict]) -> str | None:
    """PULS part-of-speech class for a VESUM entry: noun/adj pronouns map to pron; adv:pron stays adv."""
    if not citation:
        return None
    pos = citation[0]["pos"]
    if not isinstance(pos, str):
        return None
    tags = {token for row in citation for token in row["tags"].split(":")}
    if "pron" in tags and pos in {"noun", "adj"}:
        return "pron"
    return pos


def a1_puls_cefr(
    puls_rows: list[dict], lemma: str, proper: bool, target: int, by_entry: dict,
    citation: list[dict], homonyms: dict, add_cefr, hold_cefr,
) -> None:
    """Attach exact PULS CEFR rows when the card's VESUM class is unambiguous for the spelling."""
    if not puls_rows:
        hold_cefr("cefr", "puls", "checked_none")
        return
    tags = {token for row in citation for token in row["tags"].split(":")}
    target_pos = _a1_puls_pos(citation)
    target_aspect = vesum_aspect(by_entry[target])
    same_class = [
        eid for eid, erows in by_entry.items()
        if any("prop" in row["tags"].split(":") for row in erows) == proper
        and _a1_puls_pos([row for row in erows if row["word_form"] == lemma] or erows) == target_pos
        and src.aspect_compatible(vesum_aspect(erows), target_aspect)
    ]
    matched_heads = {
        src.nfc(entry["head"]) for entry in homonyms.values()
        if entry["candidates"] and target in entry["candidates"] and entry["head"]
    }
    unauth_ok = any(
        entry["row"].get("status") == "ok" and entry["candidates"] is None and entry["replay"] is None
        for entry in homonyms.values()
    )
    bound = len(same_class) == 1 and len(matched_heads) <= 1 and not unauth_ok
    eligible = []
    for row in puls_rows:
        label = row["pos"] or ""
        source_pos = label_pos(label) or {
            "займенник": "pron", "вигук": "intj", "частка": "part", "числівник": "numr",
        }.get(label)
        if source_pos == "numr" and row["guideword"] == "порядковий числівник" and "numr" in tags:
            source_pos = "adj"
        source_aspect = "imperf" if "(недок.)" in label else "perf" if "(док.)" in label else None
        locator = f"puls_cefr:{row['id']}"
        if not bound:
            hold_cefr("cefr", "puls", "entry_witness_unbound", 1, locator)
        elif (source_pos != target_pos or not src.aspect_compatible(source_aspect, target_aspect)
              or not puls_matches_identity(row, lemma, proper)):
            hold_cefr("cefr", "puls", "entry_witness_grammar_mismatch", 1, locator)
        elif row["level"] not in {"A1", "A2", "B1", "B2", "C1"}:
            hold_cefr("cefr", "puls", "invalid_cefr_level", 1, locator)
        else:
            eligible.append((locator, row))
    conflicting = len({row["level"] for _, row in eligible}) > 1
    for locator, row in eligible:
        if conflicting:
            hold_cefr("cefr", "puls", "conflicting_cefr_levels", 1, locator)
        else:
            add_cefr("cefr", "puls", locator, row["level"], label=row["source"])


def a1_source_senses(candidate: dict, proper: bool) -> tuple[list[tuple[dict, str]], str | None]:
    """Read the exact structured ULIF sense units. A bare entry cannot seed a sense."""
    row = candidate["row"]
    gloss = row["sense_gloss"]
    if not gloss:
        return [], "ulif_structured_sense_absent"
    if not (gloss.startswith("(") and gloss.endswith(")") and all(unit.strip() for unit in gloss[1:-1].split(";"))):
        return [], "ulif_sense_structure_unresolved"
    if proper and ";" in gloss:
        return [], "ulif_proper_name_disambiguator"
    locator = f"ulif:ulif_dictua_entries:id:{row['id']}"
    snapshot = "ulif-entry-page@" + candidate["raw"]["paradigm"]
    anchor = {"locator": locator, "raw_row": row}
    units = seeds(None, anchor, proper)
    if any(re.match(r"(?:від\s*:|див\.|пор\.)", text.casefold()) for _, _, text in units):
        return [], "ulif_sense_cross_reference"
    return [({"locator": f"{locator} [{key.split(' ', 1)[1]}]", "snapshot_id": snapshot,
              "row_sha256": foundation.digest(row)}, text)
            for _, key, text in units], None


def a1_bound_ulif(
    sources: src.PilotSources, lemma: str, target: int, by_entry: dict, card_id: str, owners: dict,
) -> tuple[dict, dict | None, str | None]:
    """The card's ULIF homonyms and its one bound, authenticated ULIF entry, else the reason none binds.

    A personal name reads no ULIF homonyms; an entry another allocated card owns never binds here.
    """
    from scripts.atlas import a1_card_projection as projection

    personal_name = any({"fname", "lname", "pname"}.intersection(row["tags"].split(":")) for row in by_entry[target])
    homonyms = {} if personal_name else projection.ulif_candidates(sources, lemma, by_entry)
    candidate, reason = a1_ulif_identity(sources, lemma, target, by_entry, homonyms=homonyms)
    if candidate is not None and owners.get(candidate["row"]["id"], set()) - {card_id}:
        candidate, reason = None, "ulif_entry_owned_by_other_card"
    return homonyms, candidate, reason


def assemble_a1_lexeme(inputs: Inputs, unit: dict, entry: dict, ledger: Ledger, owners: dict, puls_rows: list):
    """Assemble one W2-selected identity from its exact VESUM entry and available checked witnesses."""
    card_id = entry["card_id"]
    lemma, pos = (entry["key_at_creation"][key] for key in ("spelling", "pos"))
    proper = entry["card_kind"] == "proper_name"
    target = unit["vesum_entry"]
    by_entry = src.group_by(inputs.sources.vesum_forms(lemma), lambda row: row["entry_id"])
    rows = by_entry.get(target, [])
    need(rows and all(row["pos"] == pos and ("prop" in row["tags"].split(":")) == proper for row in rows)
         and any(row["word_form"] == lemma for row in rows), "W2 VESUM entry does not bind to its selected card")
    personal_name = any({"fname", "lname", "pname"}.intersection(row["tags"].split(":")) for row in rows)
    homonyms, candidate, reason = a1_bound_ulif(inputs.sources, lemma, target, by_entry, card_id, owners)
    builder = Builder(inputs.register, inputs.register_version)
    ledger.start(card_id, unit["unit_key"])
    snapshot = "vesum@" + inputs.hashes["vesum_canonical"][:16]
    locator = f"vesum:entry:{target}"

    def vesum_field(field, value, norm, part):
        builder.add("card", card_id, field, value, norm, "vesum", snapshot,
                    f"{locator} [{part}]", src.EXTRACTION["vesum"])
        ledger.field(card_id, field, "asserted")

    vesum_field("spelling", rows[0]["lemma"], lemma, "lemma")
    vesum_field("pos", rows[0]["pos"], pos, "pos")
    citation = [row for row in rows if row["word_form"] == lemma]
    if genders := vesum_gender(citation):
        vesum_field("gender", genders, "|".join(genders), "tags")
    if aspect := vesum_aspect(rows):
        vesum_field("aspect", aspect, aspect, "tags")
    paradigm = src.vesum_paradigm(rows, keep_gender=pos in {"adj", "verb"})[target]
    for slot, item in sorted(paradigm["slots"].items()):
        name, forms = src.slot_name(slot), sorted(item["forms"])
        vesum_field("paradigm", {"slot": name, "forms": forms, "tags": sorted(item["tags"])},
                    f"{name}=" + "|".join(forms), f"slot {name}")
    # The bound ULIF entry's stressed slot forms beside VESUM's, with the pilot's entry and slot holds.
    if candidate is None:
        ledger.hold(card_id, "paradigm", reason, source="ulif")
    else:
        refused, _failed, withheld = ulif_paradigm_slots(builder, ledger, inputs.sources, card_id,
                                                         candidate["row"]["id"], candidate["paradigm"])
        if any(a["field"] == "paradigm" for a in builder.assertions.values()):
            ledger.field(card_id, "paradigm", "asserted", **({"withheld_slots": withheld} if withheld else {}))
        elif refused:
            ledger.field(card_id, "paradigm", "held",
                         "derived ULIF forms did not authenticate against the held raw page", detail=refused)
    stress = sorted(paradigm["stress"])
    if stress:
        vesum_field("stress", stress if len(stress) > 1 else stress[0], declared(stress, proper), "source_comment")
    foreign_ulif = frozenset(uid for uid, cids in owners.items() if cids - {card_id})
    stress_entries = (
        [candidate] if candidate is not None and src.ACUTE in candidate["head"] else
        a1_ulif_stress_entries(homonyms, target, lemma, {s.casefold() for s in stress}, foreign_ulif)
        if not personal_name and candidate is None else []
    )
    for stress_entry in stress_entries:
        readings = src.stress_forms(stress_entry["head"])
        row = stress_entry["row"]
        builder.add("card", card_id, "stress", readings if len(readings) > 1 else readings[0],
                    declared(readings, proper), "ulif", "ulif-entry-page@" + stress_entry["raw"]["paradigm"],
                    f"ulif:ulif_dictua_entries:id:{row['id']} [canonical_headword]", src.EXTRACTION["ulif_entry"])
        ledger.field(card_id, "stress", "asserted")

    by_id = {f"puls_cefr:{row['id']}": row for row in puls_rows}

    def add_cefr(field, source, key, level, *, label):
        row = by_id[key]
        builder.add("card", card_id, field, level, level, source, "puls-row@sha256:" + foundation.digest(row),
                    f"puls:puls_cefr:id:{row['id']} [level]", src.EXTRACTION["puls"], "high",
                    mapping=mapping("medium", "spelling"))
        ledger.field(card_id, field, "asserted")

    a1_puls_cefr(puls_rows, lemma, proper, target, by_entry, citation, homonyms, add_cefr,
                 lambda field, source, hold_reason, count=0, locator=None: ledger.hold(card_id, field, hold_reason,
                                                                                       locator=locator))
    frequency(inputs, builder, card_id, lemma, len(by_entry) > 1, ledger)
    return builder, {"vesum_entry": target, "confidence": "high", "method": "unique_match", "basis": "entry",
                     "notes": []}, candidate, reason


def a1_modern_meanings(inputs: Inputs, lemma: str, target: int, puls_rows: list, unique: bool,
                       foreign_ulif: frozenset[int]) -> dict:
    """The first of СУМ-20, its mirror and ВТС whose source partition the A1 projection binds to this identity.

    Binding is `a1_card_projection.card_values`: its partition reader and correspondence rules, unchanged. A source
    contributes only definitions inside ONE bound source-local partition, each with its exact span; several bound
    partitions, or none, hold the source. СУМ-11 is not a candidate.
    """
    from scripts.atlas import a1_card_projection as projection

    _, values, decisions, _ = projection.card_values(inputs.sources, lemma, target, inputs.register_doc, puls_rows,
                                                     unique, None, foreign_ulif)
    reasons: dict[str, list[str]] = {}
    for source in A1_MEANING_ORDER:
        chosen = [v for v in values if v["field"] == "definition_uk" and v["source_id"] == source]
        own = [d for d in decisions if d["field"] == "definition_uk" and d["source"] == source]
        held = sorted({d["reason"] for d in own})
        if not chosen:
            reasons[source] = held or ["source_unbound"]
            continue
        # Anything the projection bound but withheld (a second bound homonym section without definitions, a
        # truncated or unreplayed sense, a licence refusal) makes the emitted subset partial: hold the source.
        withheld = sorted({d["reason"] for d in own if d["status"] == "withheld" and d["reason"] not in A1_OTHER_IDENTITY})
        if withheld:
            reasons[source] = ["source_partially_withheld", *withheld]
            continue
        within = [[part for part in a1_cited_partitions(inputs, source, value["locator"], lemma)
                   if a1_value_in_partition(source, value, part)] for value in chosen]
        owners = {part["locator"]: part for parts in within for part in parts}
        if len(owners) != 1 or any(len(parts) != 1 for parts in within):
            reasons[source] = ["source_partitions_not_unique"]
            continue
        part = next(iter(owners.values()))
        witness = {"source_id": source, "locator": part["locator"], "snapshot_id": part["snapshot"],
                   "row_sha256": foundation.digest(part["row"])}
        units = [(a1_meaning_locator(source, v["locator"]), part["snapshot"], v["value"]) for v in chosen]
        return {"source": source, "witness": witness, "units": units, "reasons": reasons}
    return {"source": None, "witness": None, "units": [], "reasons": reasons}


def a1_cited_partitions(inputs: Inputs, source: str, locator: str, lemma: str) -> list[dict]:
    """The served partitions of the row a definition cites, read under that row's own headword.

    A possessive sub-entry (`її`) cites the parent pronoun's СУМ-20 mirror page (`вона`); every other definition
    cites a row of the card's own spelling.
    """
    spelling = lemma
    match = A1_MEANING_LOCATORS[source].fullmatch(a1_meaning_locator(source, locator))
    if source == "sum20_slovnyk_mirror" and match:
        row = inputs.sources.sources.execute("SELECT headword FROM sum20_mirror_articles WHERE id=?",
                                             (int(match[1]),)).fetchone()
        if row is None:
            return []
        spelling = row["headword"]
    return list(meanings.candidates(inputs.sources, meanings.key(spelling), a1_rules=True)[source])


def a1_meaning_locator(source: str, locator: str) -> str:
    """Projection locators name their table; the assertion locator also names its register source."""
    return locator if locator.startswith(source + ":") else f"{source}:{locator}"


def a1_value_in_partition(source: str, value: dict, part: dict) -> bool:
    """A projected definition lies inside exactly this partition of its source row (span containment)."""
    if part["reason"] or not part["text"]:
        return False
    locator: str = value["locator"]
    if source == "sum20":
        return locator.startswith(str(part["locator"]) + "/sense/")
    if source == meanings.SOURCES[2]:
        return locator == str(part["locator"])
    match = re.fullmatch(r"sum20_mirror_articles:(\d+) \[article_text:(\d+):(\d+)\]", locator)
    start, end = part["span"]
    return bool(match and int(match[1]) == part["row"]["id"] and start <= int(match[2]) <= int(match[3]) <= end)


def a1_sense_inventory(inputs: Inputs, entry: dict, builder: Builder, ledger: Ledger, candidate, reason,
                       meaning: dict | None = None) -> dict:
    """Check proposed sense witnesses against the companion before offering their IDs to a judgment.

    The sense source order is ULIF, then СУМ-20 (official, then its mirror), then ВТС. Earlier ULIF seeds keep
    priority unless every seed is explicitly unaligned and the checked entry yields no structured sense units.
    Then the first bound modern dictionary partition can supply definitions on a separate `unsplit` holding sense.
    """
    card_id = entry["card_id"]
    events = inputs.sense_events
    holding = [s for s in entry["senses"]
               if s["state"] == "unsplit" and events[s["sense_id"]].get("source_id") in meanings.SOURCES]
    added = [sense for sense in entry["senses"]
             if "row_sha256" in events[sense["sense_id"]] and events[sense["sense_id"]]["source_id"] == "ulif"]
    existing = [s for s in entry["senses"] if s not in holding and s not in added]
    witnesses, reason = a1_source_senses(candidate, entry["card_kind"] == "proper_name") if candidate else ([], reason)
    ulif_seeds = [events[s["sense_id"]] for s in existing if a1_ulif_seeded(events[s["sense_id"]])]
    if not added and ulif_seeds:
        unaligned = all(event.get("basis") == "unaligned source unit; no structured seed"
                        and "literal_gloss_unit" in event and event["literal_gloss_unit"] is None
                        for event in ulif_seeds)
        if candidate is None or witnesses or not unaligned:
            need(not holding, "A1 holding sense allocated to a ULIF-seeded card")
            a1_definition_held(ledger, card_id, "ulif_seeded_inventory", meaning)
            return {"status": "existing", "source": "ulif"}
    if not added and not existing and witnesses:
        need(not holding, "A1 holding sense allocated to a card with checked ULIF senses")
        reason = "sense_allocation_missing"
        ledger.hold(card_id, "sense_inventory", reason)
        ledger.field(card_id, "sense_label", "held", reason)
        a1_definition_held(ledger, card_id, "ulif_sense_unallocated", meaning)
        return {"status": "held", "reason": reason}
    if not added:
        return a1_meaning_inventory(inputs, entry, builder, ledger, reason, meaning, holding, existing)
    need(len(added) == len(witnesses), "A1 sense allocation differs from its checked ULIF source")
    proven, held_labels = [], []
    for sense, (witness, text) in zip(added, witnesses, strict=True):
        sense_id = sense["sense_id"]
        event = inputs.sense_events[sense_id]
        need(all(event[key] == value for key, value in witness.items()),
             "A1 sense allocation differs from its checked ULIF source")
        proof = {"sense_id": sense_id, "source_id": "ulif", **witness}
        if label_hold := event.get("label_hold"):
            proof["label_hold"] = label_hold
            held_labels.append(label_hold)
            ledger.hold(card_id, "sense_label", label_hold, sense_id=sense_id, locator=witness["locator"])
        else:
            builder.add("sense", sense_id, "sense_label", text, src.norm_v1(text), "ulif", witness["snapshot_id"],
                        witness["locator"], src.EXTRACTION["ulif_entry"])
        proven.append(proof)
    all_labels_held = len(held_labels) == len(added)
    ledger.field(card_id, "sense_label", "held" if all_labels_held else "asserted",
                 held_labels[0] if all_labels_held else None, senses=len(added))
    a1_definition_held(ledger, card_id, "ulif_seeded_inventory", meaning)
    return {"status": "allocated", "source": "ulif", "witnesses": proven}


def a1_active_senses(entry: dict) -> list[dict]:
    """Examples wait for an active sense; a holding sense alone does not open the example search."""
    return [s for s in entry["senses"] if s["state"] == "active"]


def mint_a1_holding_senses(inputs: Inputs, companion: dict, choose=None) -> tuple[dict, list[dict]]:
    """Append one `unsplit` holding sense per A1 card whose bound sense source is СУМ-20 or ВТС and that has none.

    The cards are those the current build holds with `sense_allocation_missing` (previously unsensed) or
    `existing_inventory_holding_sense_unallocated` (senses from an earlier A1 slice, kept unchanged); each mint
    records the source, the bound partition locator, its snapshot and row digest. Existing companion entries are
    never changed. A new id is refused unless it is absent from the whole effective identity registry and the
    companion.
    """
    import secrets

    choose = choose or (lambda: "ws_" + "".join(secrets.choice(foundation.ALPHABET) for _ in range(12)))
    coverage = build(inputs)["queue"]["coverage"]
    occupied = {e["card_id"] for e in inputs.registry["entries"]}
    occupied |= {s["sense_id"] for e in inputs.registry["entries"] for s in e["senses"]}
    occupied |= {r["source_record_id"] for r in inputs.registry["source_records"]}
    occupied |= {target for event in inputs.registry["events"] for target in event.get("to", []) + event.get("cards", [])}
    occupied |= {s["sense_id"] for senses in companion["cards"].values() for s in senses}
    cards, minted = dict(companion["cards"]), []
    for card_id, row in sorted(coverage.items()):
        inventory = row["sense_inventory"]
        if (inventory["status"], inventory.get("reason")) not in A1_MINTABLE_HOLDS \
                or inventory.get("source") not in meanings.SOURCES:
            continue
        need(card_id not in cards, "A1 sense companion already allocates this card")
        sense_id = choose()
        need(re.fullmatch(r"ws_[a-z0-9]{12}", sense_id) and sense_id not in occupied,
             "Random identifier reuse; allocation refused without write")
        occupied.add(sense_id)
        cards[card_id] = [{"sense_id": sense_id, **inventory["witness"], "state": "unsplit"}]
        minted.append({"card_id": card_id, "word_id": row["word_id"], "sense_id": sense_id, **inventory["witness"]})
    return dict(companion, cards=dict(sorted(cards.items()))), minted


def companion_bytes(companion: dict) -> bytes:
    """The sense companion's committed layout: one compact JSON line per sense, so an append adds lines only."""
    head = [f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in companion.items() if k != "cards"]
    lines = ["{", *head, '  "cards": {']
    items = list(companion["cards"].items())
    for i, (card_id, senses) in enumerate(items):
        lines.append(f"    {json.dumps(card_id)}: [")
        lines += ["      " + json.dumps(sense, ensure_ascii=False, separators=(",", ":"))
                  + ("," if j < len(senses) - 1 else "") for j, sense in enumerate(senses)]
        lines.append("    ]" + ("," if i < len(items) - 1 else ""))
    return ("\n".join([*lines, "  }", "}"]) + "\n").encode()


def a1_ulif_seeded(event: dict) -> bool:
    """A registry sense whose mint names a ULIF sense unit (ULIF is first in the A1 sense order)."""
    return bool(event.get("literal_gloss_unit") or event.get("source_id") == "ulif"
                or str(event.get("source_unit", "")).startswith("ulif:"))


def a1_definition_held(ledger: Ledger, card_id: str, reason: str, meaning: dict | None) -> None:
    ledger.field(card_id, "definition_uk", "held", reason, withheld=meaning["reasons"] if meaning else {})


def a1_meaning_inventory(inputs: Inputs, entry: dict, builder: Builder, ledger: Ledger, ulif_reason: str | None,
                         meaning: dict | None, holding: list[dict], existing: list[dict]) -> dict:
    """Attach the bound modern-dictionary partition to the card's allocated `unsplit` holding sense, or hold."""
    card_id = entry["card_id"]
    need(len(holding) <= 1, "A1 card has more than one allocated holding sense")
    source = meaning["source"] if meaning else None
    reasons = meaning["reasons"] if meaning else {}
    if not existing:
        ledger.field(card_id, "sense_label", "held", ulif_reason)
    if meaning is None or source is None or not holding:
        need(not holding, "A1 holding sense allocated without a bound source partition")
        # An inventory seeded before this build keeps its senses: attaching a bound definition to one of them would
        # need a cross-source alignment (operator decision 2026-09-29), so it waits for an appended holding sense.
        reason = ("modern_source_unbound" if source is None else
                  "existing_inventory_holding_sense_unallocated" if existing else "sense_allocation_missing")
        a1_definition_held(ledger, card_id, reason, meaning)
        if existing:
            out = {"status": "existing", "reason": reason, "source": source, "meanings": reasons}
        else:
            held = ulif_reason if source is None else reason
            ledger.hold(card_id, "sense_inventory", held)
            out = {"status": "held", "reason": held, "source": source, "meanings": reasons}
        if meaning is not None and source is not None:
            out["witness"] = meaning["witness"]
        return out
    sense_id = holding[0]["sense_id"]
    witness = meaning["witness"]
    event = inputs.sense_events[sense_id]
    need(all(event[key] == value for key, value in witness.items()),
         "A1 holding sense allocation differs from its bound source partition")
    for locator, snapshot, text in meaning["units"]:
        builder.add("sense", sense_id, "definition_uk", text, src.norm_v1(text), source, snapshot, locator,
                    A1_MEANING_VERSION,
                    mapping=mapping("unresolved", "sense", ambiguous=True,
                                    note="resolved lexeme; source partition retained without cross-source sense "
                                         "alignment"))
    ledger.field(card_id, "definition_uk", "asserted", source=source, units=len(meaning["units"]),
                 partition=witness["locator"], withheld=reasons)
    out = {"status": "existing" if existing else "allocated", "source": source,
           "witnesses": [{"sense_id": sense_id, **witness}], "meanings": reasons}
    if not existing:
        out["ulif_reason"] = ulif_reason
    return out


def lemma_row_head(forms: list[dict]) -> str:
    """The stressed lemma printed in a checked entry whose header cell was not parsed (identity.md §2.2)."""
    return next((src.nfc(f["form_stressed"]) for f in forms if f["is_lemma"] and f["form_stressed"]), "")


def senses(inputs: Inputs, b: Builder, unit, entry, anchor, srec, ledger):
    """Seed-gloss sense assertions; sense ids and seeding were fixed by the registry."""
    card_id = entry["card_id"]
    for sense in entry["senses"]:
        event = inputs.sense_events[sense["sense_id"]]
        literal = event.get("literal_gloss_unit")
        if literal:
            index = re.search(r"sense_gloss\[(\d+)\]$", event["source_unit"]).group(1)
            b.add("sense", sense["sense_id"], "sense_label", literal, src.norm_v1(literal), "ulif",
                  anchor["snapshot_id"], f"{anchor['locator']} [sense_gloss[{index}]]",
                  src.EXTRACTION["ulif_entry"], "medium", record=srec)
    labelled = sum(1 for s in entry["senses"] if inputs.sense_events[s["sense_id"]].get("literal_gloss_unit"))
    ledger.field(card_id, "sense_label", "asserted" if labelled else "source_absent",
                 reason=None if labelled else "ULIF entry has no sense gloss; one unsplit sense",
                 senses=len(entry["senses"]))


def attach_meanings(inputs, b, entry, entry_id, homonyms, match, proper, ledger):
    """Retain source partitions on the frozen unsplit sense; never seed or align by position."""
    card_id = entry["card_id"]
    selected = meanings.select(inputs.sources, meanings.key(entry["key_at_creation"]["spelling"]),
                               homonyms, entry_id, match["vesum_entry"] is not None and
                               match["confidence"] != "unresolved", proper)
    hold = holding_sense(entry["senses"])
    accounting = {}
    for source, item in selected.items():
        witness = item["witness"]
        reason = item["reason"]
        if witness and hold is None:
            reason = "unsplit_sense_unallocated"
        used = witness is not None and reason is None
        accounting[source] = {"has": item["has"], "used": used, "reason": reason}
        if not used:
            continue
        accounting[source]["source_url"] = witness["url"]
        b.add("sense", hold["sense_id"], "definition_uk", witness["text"], src.norm_v1(witness["text"]),
              source, witness["snapshot"], witness["locator"], meanings.VERSION,
              mapping=mapping("unresolved", "sense", ambiguous=True,
                              note="resolved lexeme; source partition retained without cross-source sense alignment"))
    shown = any(item["used"] for item in accounting.values())
    reason = None if shown else next((x["reason"] for x in accounting.values()
                                     if x["reason"] != "source_absent"), "source_absent")
    disposition = "asserted" if shown else "source_absent" if reason == "source_absent" else "unresolved"
    ledger.field(card_id, "definition_uk", disposition, reason,
                 sources=accounting, identity_status=match["confidence"])


def relations(inputs: Inputs, b: Builder, unit, entry, srec, ledger):
    """C3 synonym/antonym groups of the entry: aligned by the one-unit rule, otherwise held on the `unsplit` sense.

    A unit that cannot be aligned is retained whole (payload, locator, source record) on the card's registry-
    allocated `unsplit` holding sense with an `unresolved`, ambiguous mapping; it never votes. A card without a
    holding sense is refused: the build never mints one and never places a unit on the card or a seeded sense.
    """
    card_id = entry["card_id"]
    entry_id = inputs.records[unit["anchor_locator"]]["raw_row"]["id"]
    by_kind = relation_units(inputs.wp3_units, entry_id)
    if needs_holding_sense(entry["senses"], by_kind):
        raise MissingAllocation("Card needs an unsplit holding sense the frozen registry does not allocate; run the "
                                "append-only holding-sense allocation (allocate_pilot_identities --append-holding)")
    hold = holding_sense(entry["senses"])
    for kind in RELATION_FIELDS:
        units = by_kind.get(kind, [])
        accepted = [u for u in units if u.candidate.outcome == "accepted"]
        withheld = [u for u in units if u.candidate.outcome != "accepted"]
        for u in withheld:
            ledger.hold(card_id, kind, u.candidate.reason, locator=f"ulif:ulif_dictua_sections:{u.source_key}")
        target = aligned_sense(entry["senses"], units)
        aligned = unaligned = 0
        for u in accepted:
            c = u.candidate
            members = next(v for v in c.response if v.slot == "members")
            discriminator = next((v for v in c.slots if v.slot == "sense"), None)
            section_id = int(u.source_key.rpartition("=")[2])
            locator = f"ulif:ulif_dictua_sections:id:{section_id} [payload_json#/raw_html]"
            value = {"members": members.text, "group": u.group_key, "span": list(members.span) if members.span
                     else None, "discriminator": discriminator.text if discriminator else None}
            snap = "ulif-section@sha256:" + members.citations[0].field_sha256
            if target is not None:
                b.add("sense", target["sense_id"], kind, value, src.norm_v1(members.text), "ulif", snap, locator,
                      src.EXTRACTION["ulif_section"], "high",
                      mapping=mapping("high", "sense", note="one active card sense and one source group"),
                      record=srec)
                aligned += 1
            else:
                active = sum(1 for s in entry["senses"] if s["state"] == "active")
                b.add("sense", hold["sense_id"], kind, value, src.norm_v1(members.text), "ulif", snap, locator,
                      src.EXTRACTION["ulif_section"], "high",
                      mapping=mapping("unresolved", "sense", ambiguous=True,
                                      note=f"{len(units)} source group(s) against {active} active card sense(s): "
                                           "held on the unsplit sense, no alignment by position"), record=srec)
                unaligned += 1
        if not units:
            ledger.field(card_id, kind, "source_absent", "the entry has no ULIF section of this kind")
        else:
            ledger.field(card_id, kind, "asserted" if aligned else ("unresolved" if unaligned else "held"),
                         aligned=aligned, held_unsplit=unaligned, withheld=len(withheld))


# --- MWE cards ------------------------------------------------------------------------------------------

def aggregator_form(word: str) -> str:
    """The printed headword of an aggregator row: `<fna>` content when tagged, else the text before ` {{</fras>}}`."""
    tagged = re.search(r"<fna>(.*?)</fna>", word)
    if tagged:
        return tagged.group(1).strip()
    return re.sub(r"\s*\{\{</fras>\}\}\s*$", "", word).strip()


def assemble_mwe(inputs: Inputs, unit: dict, entry: dict, ledger: Ledger, idiom_units):
    card_id = entry["card_id"]
    anchor = inputs.records[unit["anchor_locator"]]
    raw = anchor["raw_row"]
    srec = inputs.record_ids[("frazeolohichnyi", anchor["locator"])]
    b = Builder(inputs.register, inputs.register_version)
    ledger.start(card_id, unit["unit_key"])
    form = src.nfc(aggregator_form(raw["word"]))
    need(form == src.nfc(unit["literal_head"]), "Aggregator headword differs from the frozen unit head")
    b.add("card", card_id, "mwe_form", form, src.norm_v1(form), "frazeolohichnyi", anchor["snapshot_id"],
          f"{anchor['locator']} [word]", src.EXTRACTION["frazeolohichnyi"], "high", record=srec)
    ledger.field(card_id, "mwe_form", "asserted")
    sense = entry["senses"][0]
    body = strip_aggregator_markup(raw["definition"])
    ledger.hold(card_id, "definition_uk", "entry_body_unsegmented", locator=f"{anchor['locator']} [definition]",
                detail="heading, label, numbered senses and quotations are one text; no reviewed segmenter")
    # ULIF phraseology of the pilot entries that is the same dictionary record (identity.md §9).
    wanted = normalize_mwe_form(form)
    matched = 0
    for u in idiom_units:
        c = u.candidate
        if c.outcome != "accepted":
            continue
        slot = next((v for v in c.slots if v.slot == "idiom"), None)
        definition = next((v for v in c.response if v.slot == "definition"), None)
        citations = [v for v in c.response if v.slot == "citation"]
        if slot is None or definition is None or normalize_mwe_form(slot.text) != wanted:
            continue
        squeezed = squeeze(body)
        same = squeeze(definition.text) in squeezed and any(squeeze(v.text) in squeezed for v in citations)
        section_id = int(u.source_key.rpartition("=")[2])
        if not same:
            ledger.hold(card_id, "ulif_phraseology", "same_form_different_record",
                        locator=f"ulif:ulif_dictua_sections:id:{section_id}")
            continue
        entry_id = int(u.parent_key.rpartition("=")[2])
        record = inputs.record_ids[("ulif", f"ulif:ulif_dictua_entries:id:{entry_id}")]
        locator = f"ulif:ulif_dictua_sections:id:{section_id} [payload_json#/raw_html]"
        snap = "ulif-section@sha256:" + definition.citations[0].field_sha256
        sense_map = mapping("high", "sense", note="same dictionary record: definition and quotation contained in "
                                                   "the aggregator entry body")
        b.add("sense", sense["sense_id"], "definition_uk", definition.text, src.norm_v1(definition.text), "ulif",
              snap, locator, src.EXTRACTION["ulif_section"], "high", mapping=sense_map, record=record)
        for v in citations:
            b.add("sense", sense["sense_id"], "examples", v.text, src.norm_v1(v.text), "ulif", snap, locator,
                  src.EXTRACTION["ulif_section"], "high", mapping=sense_map, record=record)
        b.add("card", card_id, "mwe_form", src.nfc(unstressed_idiom(slot.text)),
              src.norm_v1(unstressed_idiom(slot.text)), "ulif", snap, locator, src.EXTRACTION["ulif_section"], "low",
              record=record)
        matched += 1
    if matched:
        ledger.field(card_id, "definition_uk", "asserted", matched_ulif_records=matched)
        ledger.field(card_id, "examples", "asserted")
    else:
        ledger.field(card_id, "definition_uk", "held", "entry_body_unsegmented; no same-record ULIF phraseology")
        ledger.field(card_id, "examples", "held", "quotations are inside the unsegmented entry body")
    for name, reason in NOT_IN_FROZEN_INPUTS.items():
        if name in MWE_FIELDS:
            ledger.field(card_id, name, "not_in_frozen_inputs", reason)
    ledger.field(card_id, "frequency", "not_applicable", "the GRAC wordlist snapshot counts single lemmas only")
    ledger.field(card_id, "sense_label", "not_applicable", "idiom card: one unsplit sense, no seed gloss")
    return b


def unstressed_idiom(text: str) -> str:
    """The printed idiom without the source's (doubled) accents and its closing full stop."""
    return src.nfc(text.replace(src.ACUTE, "")).rstrip(". ").strip()


def account_remaining_fields(ledger: Ledger, card_id: str, card_kind: str, *, a1=False):
    """Every applicable field not decided above is a field no frozen input supplies."""
    names = (MWE_FIELDS if card_kind == "mwe" else CARD_FIELDS) + SENSE_FIELDS
    fields = ledger.cards[card_id]["fields"]
    for name in names:
        reason = "no selected A1 input supplies this field" if a1 else NOT_IN_FROZEN_INPUTS.get(
            name, "no frozen pilot input supplies this field")
        fields.setdefault(name, {"disposition": "not_in_frozen_inputs", "reason": reason})


# --- judgment fields: store candidates, the decision queue and the committed judgment batch ----------------

JUDGMENT_KEYS = frozenset({"card_id", "field", "candidate_set_sha256", "evidence_sha256", "decision", "choices"})
CHOICE_KEYS = frozenset({"candidate_id", "expected_text"})


def empty_judgments() -> dict:
    return {"schema_version": JUDGMENTS_VERSION, "judgments": []}


def load_judgments(path: Path | None):
    """The committed batch at `path` (no path: the empty batch). Unparseable bytes refuse with a typed reason; the
    parsed value is never replaced by a default, so `judgment_index` checks whatever the file holds."""
    if path is None:
        return empty_judgments()
    try:
        doc = foundation.load(path)
    except (UnicodeDecodeError, ValueError, RecursionError):  # JSON syntax, encoding, depth, duplicate keys
        raise JudgmentRefusal("judgment_batch_malformed") from None
    if doc is None:  # a supplied file holding `null` is malformed, never "no batch"
        raise JudgmentRefusal("judgment_batch_malformed")
    return doc


def judgment_index(doc: dict) -> dict[tuple[str, str], dict]:
    """Check the batch's shape and index it by (card_id, field); `judged_field` checks each binding."""
    if (not isinstance(doc, dict) or set(doc) != {"schema_version", "judgments"}
            or doc["schema_version"] != JUDGMENTS_VERSION or not isinstance(doc["judgments"], list)):
        raise JudgmentRefusal("judgment_batch_malformed")
    index = {}
    for item in doc["judgments"]:
        if (not isinstance(item, dict) or set(item) != JUDGMENT_KEYS or not isinstance(item["choices"], list)
                or not all(isinstance(item[k], str) and item[k]
                           for k in ("card_id", "field", "decision", "candidate_set_sha256", "evidence_sha256"))
                or item["field"] not in JUDGMENT_FIELDS or item["decision"] not in {"select", "abstain"}):
            raise JudgmentRefusal("judgment_malformed")
        card_id, field = item["card_id"], item["field"]
        keys = CHOICE_KEYS | ({"sense_id"} if field in SENSE_JUDGMENT_FIELDS else set())
        if (item["decision"] == "abstain") != (not item["choices"]) or any(
                not isinstance(c, dict) or set(c) != keys or not all(isinstance(v, str) and v for v in c.values())
                for c in item["choices"]):
            raise JudgmentRefusal("judgment_malformed", card_id, field)
        if len({c["candidate_id"] for c in item["choices"]}) != len(item["choices"]):
            raise JudgmentRefusal("judgment_duplicate_choice", card_id, field)
        if (card_id, field) in index:
            raise JudgmentRefusal("judgment_duplicate", card_id, field)
        index[card_id, field] = item
    return index


def candidate(card_id: str, field: str, source_id: str, locator: str, text: str, snapshot: str,
              label: str | None = None) -> dict:
    """One verbatim store value offered for a judgment. Its id is stable across rebuilds: it names the card, the
    field and the source locator, never the text, so changed store text keeps the id and fails the text binding."""
    key = "|".join((card_id, field, source_id, locator))
    return {"candidate_id": "wcc_" + hashlib.sha256(key.encode()).hexdigest()[:24], "source_id": source_id,
            "locator": locator, "text": text, "snapshot_id": snapshot, "label": label}


def gloss_candidates(inputs: Inputs, entry: dict) -> tuple[list[dict], Counter]:
    """Literal English glosses of the card's spelling: dmklinger translations of a compatible part of speech and
    the literal glosses of each slovnyk.me ukreng article (each Roman homonym partition separately). The sources are
    spelling-keyed, so a homograph's gloss can appear here; choosing is the judgment's job, never the builder's."""
    card_id, key = entry["card_id"], entry["key_at_creation"]
    spelling = key["spelling"]
    sources = inputs.sources
    found: list[dict] = []
    excluded: Counter[str] = Counter()
    allowed = {"pron", "pronoun"} if key["pos"] == "pron" else {key["pos"]}
    for row in sources.entry_rows("dmklinger_uk_en", spelling):
        if entry["card_kind"] != "mwe" and row.get("pos") and not ({label_pos(row["pos"]), row["pos"]} & allowed):
            excluded["dmklinger:part_of_speech_mismatch"] += 1
            continue
        try:
            values = json.loads(row["translations"] or "null")
        except ValueError:
            values = None
        if not isinstance(values, list) or any(not isinstance(v, str) for v in values):
            excluded["dmklinger:malformed_translations"] += 1
            continue
        snapshot = "dmklinger@sha256:" + foundation.digest(row)[:16]
        for index, text in enumerate(values):
            if text.strip():
                found.append(candidate(card_id, "english_gloss", "dmklinger",
                                       f"dmklinger_uk_en:{row['record_id']}/translations/{index}", text, snapshot))
    for row in sources.slovnyk_rows(spelling)["ukreng"]:
        if row["use_role"] != "reference":
            excluded["slovnyk_me:not_a_reference_row"] += 1
            continue
        text, reason = sources.slovnyk_full(row)
        if reason:
            excluded[f"slovnyk_me:{reason}"] += 1
            continue
        snapshot = "slovnyk_me@sha256:" + foundation.digest(text)[:16]
        parts: list[str | None] = [*src.ukreng_partitions(text)] or [None]
        for part in parts:
            glosses, reason = src.literal_ukreng_glosses(
                row, text, spelling, partition_choice={"partition": part} if part else None)
            if not glosses:
                excluded[f"slovnyk_me:{reason}"] += 1
            prefix = f"slovnyk_me_entries:{row['id']}" + (f"/partition/{part}" if part else "")
            for index, gloss in enumerate(glosses):
                found.append(candidate(card_id, "english_gloss", "slovnyk_me", f"{prefix}/gloss/{index}", gloss,
                                       snapshot, row["dictionary_label"]))
    return found, excluded


def example_puls_index(sources: src.PilotSources, rows: list[dict] | None = None) -> dict[str, list[dict]]:
    """PULS rows by every exact token key a1_card_examples uses to admit the surrounding words of an example.

    `rows` are the whole `puls_cefr` table in id order when the caller has already read it (one table scan).
    """
    from scripts.atlas import a1_card_examples as examples
    from scripts.rag.word_identity import normalize_evidence_form
    from scripts.wiki.sources_db import _fold_dict_key

    index = defaultdict(list)
    if rows is None:
        rows = [src.row_dict(r) for r in sources.sources.execute("SELECT * FROM puls_cefr ORDER BY id")]
    for row in rows:
        word = _fold_dict_key(row["word"])
        variants = word.split(",") if row["pos"] in examples.FUNCTION_LABELS else (word,)
        keys = {normalize_evidence_form(variant.strip()) for variant in variants}
        if all(examples.UK_TOKEN_RE.fullmatch(key) for key in keys):
            for key in sorted(keys):
                index[key].append(row)
    sources._use("projection:examples:puls", index)
    return index


def example_gap(inputs: Inputs, entry: dict, match: dict):
    """The example search of a lexeme card over the forms of its matched VESUM entry (None without one).

    The search's sentence filters are a1_card_examples'; its single sense is the card itself because placing an
    example on a sense is part of the judgment.
    """
    from scripts.atlas import a1_card_examples as examples
    from scripts.rag.word_identity import normalize_evidence_form

    if entry["card_kind"] == "mwe" or not match.get("vesum_entry"):
        return None
    rows = [r for r in inputs.sources.vesum_forms(entry["key_at_creation"]["spelling"])
            if r["entry_id"] == match["vesum_entry"]]
    if not rows:
        return None
    sense = {"source_id": "card", "source_key": entry["card_id"], "locator": entry["card_id"], "value": ""}
    return examples.ExampleGap(rows[0]["lemma"], match["vesum_entry"], rows[0]["pos"],
                               frozenset(normalize_evidence_form(r["word_form"]) for r in rows), (sense,))


def example_candidates(inputs: Inputs, gaps: dict) -> dict[str, tuple[list[dict], Counter]]:
    """One scan of the registered corpora for every card's example search; sentences become candidates."""
    from scripts.atlas import a1_card_examples as examples

    if gaps:
        examples.search_corpora(list(gaps.values()), inputs.sources, inputs.register_doc, inputs.books,
                                example_puls_index(inputs.sources))
    snapshots = {source: f"{source}@sha256:" + inputs.sources.consumed.get(f"projection:examples:{source}", "")[:16]
                 for source in EXAMPLE_SOURCES}
    out = {}
    for card_id, gap in gaps.items():
        # The search matches on a normalised sentence; the candidate offers the verbatim span its locator cites.
        found = [candidate(card_id, "examples", v["source_id"], v["locator"], inputs.sources.example_span(v["locator"]),
                           snapshots[v["source_id"]], v["source_label"]) for v in gap.values]
        out[card_id] = (found, Counter({f"{source}:{reason}": count
                                        for (source, reason), (count, _) in sorted(gap.attempts.items())}))
    return out


def judged_field(inputs: Inputs, b: Builder, entry: dict, field: str, found: tuple[list[dict], Counter],
                 ledger: Ledger, queue: list, used: set, unavailable: str | None = None) -> None:
    """Hold, assert or refuse one judgment field. Code never picks: without a committed judgment every candidate set
    (one candidate included) is queued and the field held `judgment_pending`. A judgment must name current
    candidates by id with their exact store text, the current candidate-set and evidence digests and, for a sense
    field, one of the card's senses; anything else refuses the build with a typed reason."""
    card_id = entry["card_id"]
    candidates, excluded = found
    judgment = inputs.judgments.get((card_id, field))
    if judgment is not None:
        used.add((card_id, field))
    extra = {"excluded": dict(sorted(excluded.items()))} if excluded else {}
    if not candidates:
        if judgment is not None:
            raise JudgmentRefusal("judgment_without_candidates", card_id, field)
        ledger.field(card_id, field, "unresolved" if unavailable else "source_absent",
                     unavailable or "no candidate in the pinned stores", **extra)
        return
    by_id = {c["candidate_id"]: c for c in candidates}
    need(len(by_id) == len(candidates), "Duplicate judgment candidate locator")
    set_sha, evidence_sha = candidate_digests(by_id)
    subjects = judgment_subjects(entry, field)
    item = {"card_id": card_id, "spelling": entry["key_at_creation"]["spelling"], "field": field,
            "subjects": subjects, "candidate_set_sha256": set_sha, "evidence_sha256": evidence_sha,
            "status": "judgment_pending", "candidates": candidates}
    queue.append(item)
    if judgment is None:
        ledger.field(card_id, field, "held", "judgment_pending", candidates=len(candidates),
                     candidate_set_sha256=set_sha, **extra)
        return
    bind_judgment(judgment, by_id, subjects, card_id, field)
    ref = "judgment@sha256:" + foundation.digest(judgment)
    if judgment["decision"] == "abstain":
        item["status"] = "judgment_abstained"
        ledger.field(card_id, field, "held", "judgment_abstained", judgment=ref, **extra)
        return
    item["status"] = "judged"
    for proposal in judged_assertions(judgment, by_id, card_id, field):
        kind, subject_id = proposal["subject"]
        b.add(kind, subject_id, field, proposal["value"], proposal["value_norm"], proposal["source_id"],
              proposal["snapshot_id"], proposal["locator"], proposal["extraction_version"], "high",
              mapping=mapping("medium", "sense" if field in SENSE_JUDGMENT_FIELDS else "spelling",
                              note=f"selected by {ref}"))
    ledger.field(card_id, field, "asserted", judgment=ref, candidates=len(candidates), **extra)


def candidate_digests(by_id: dict[str, dict]) -> tuple[str, str]:
    """(candidate-set digest over the sorted ids, evidence digest over the full candidate records in id order)."""
    return foundation.digest(sorted(by_id)), foundation.digest([by_id[k] for k in sorted(by_id)])


def judgment_subjects(entry: dict, field: str) -> list[str]:
    """What a choice may attach to: one of the card's senses for a sense field, else the card itself."""
    return [s["sense_id"] for s in entry["senses"]] if field in SENSE_JUDGMENT_FIELDS else [entry["card_id"]]


def bind_judgment(judgment: dict, by_id: dict[str, dict], subjects: list[str], card_id: str, field: str) -> None:
    """Refuse (typed) unless every choice names a current candidate with its exact store text and an allowed
    subject, and the judgment was made against the current candidate set and evidence. Shared with the verifier."""
    from scripts.atlas import a1_card_examples as examples

    for choice in judgment["choices"]:
        chosen = by_id.get(choice["candidate_id"])
        if chosen is None:
            raise JudgmentRefusal("judgment_unknown_candidate", card_id, field)
        if choice["expected_text"] != chosen["text"]:
            raise JudgmentRefusal("judgment_expected_text_mismatch", card_id, field)
        if field in SENSE_JUDGMENT_FIELDS and choice["sense_id"] not in subjects:
            raise JudgmentRefusal("judgment_unknown_sense", card_id, field)
    set_sha, evidence_sha = candidate_digests(by_id)
    if judgment["candidate_set_sha256"] != set_sha:
        raise JudgmentRefusal("judgment_candidate_set_changed", card_id, field)
    if judgment["evidence_sha256"] != evidence_sha:
        raise JudgmentRefusal("judgment_evidence_changed", card_id, field)
    if field == "examples" and len(judgment["choices"]) > examples.MAX_EXAMPLES:
        raise JudgmentRefusal("judgment_too_many_choices", card_id, field)


def judged_assertions(judgment: dict, by_id: dict[str, dict], card_id: str, field: str) -> list[dict]:
    """The assertion content each choice of a bound `select` judgment yields (also what the verifier expects)."""
    out = []
    for choice in judgment["choices"]:
        chosen = by_id[choice["candidate_id"]]
        out.append({"subject": ("sense", choice["sense_id"]) if field in SENSE_JUDGMENT_FIELDS else ("card", card_id),
                    "value": chosen["text"], "value_norm": src.norm_v1(chosen["text"]),
                    "source_id": chosen["source_id"], "snapshot_id": chosen["snapshot_id"],
                    "locator": chosen["locator"], "extraction_version": src.EXTRACTION[chosen["source_id"]]})
    return out


# --- card assembly --------------------------------------------------------------------------------------

def card_json(inputs: Inputs, entry: dict, builder: Builder, match: dict):
    """One card from its assertions: resolutions, links added later, quality; the build block is set at the end."""
    sense_rows = []
    for sense in entry["senses"]:
        event = inputs.sense_events[sense["sense_id"]]
        if "source_unit" in event:
            source_unit = event["source_unit"]
            source_id = "ulif" if source_unit.startswith("ulif:") else "frazeolohichnyi"
            version = event.get("rules_version", "")
        else:
            source_id, source_unit = event["source_id"], event["source_sense_key"]
            version = A1_SENSE_MAP_VERSION
        smap = [{"source_id": source_id, "source_sense_key": source_unit, "mapped_by": "registry:" + version}]
        row = {"sense_id": sense["sense_id"], "order": sense["order"], "state": sense["state"], "merged_into": None,
               "sense_map": smap, "fields": {}}
        if sense["state"] == "active" and (event.get("literal_gloss_unit") or "row_sha256" in event):
            row["seeded_from"] = "ulif_sense_gloss:" + source_unit
        sense_rows.append(row)
    key = entry["key_at_creation"]
    identity_keys = [dict(k) for k in key["source_keys"]]
    if match.get("vesum_entry"):
        identity_keys.append({"source_id": "vesum", "key": f"vesum:entry:{match['vesum_entry']}",
                              "match_note": f"{match['method']}; basis {match['basis']}"})
    identity = {
        "confidence": match["confidence"], "method": match["method"],
        "decided_by": (f"rules:{A1_ASSEMBLER_VERSION}" if inputs.a1
                       else f"rules:{inputs.manifest['rules_version']}/{ASSEMBLER_VERSION}"),
        "source_keys": identity_keys, "notes": list(match["notes"]),
    }
    out = card_with_assertions(entry, builder, identity, sense_rows)
    refresh_sense_maps(out)
    return out


def card_with_assertions(entry: dict, builder: Builder, identity: dict, sense_rows: list[dict]) -> dict:
    assertions = sorted(builder.assertions.values(), key=lambda a: (a["field"], a["assertion_id"]))
    return {
        "schema_version": "1", "card_id": entry["card_id"], "card_kind": entry["card_kind"], "state": "active",
        "merged_into": None, "split_into": None, "key_at_creation": entry["key_at_creation"],
        "identity": identity, "senses": sense_rows,
        "links": [], "fields": {}, "assertions": assertions,
        "quality": {
            "identity_confidence": identity["confidence"],
            "extraction_confidence_min": max((a["extraction_confidence"] for a in assertions), key=CONF_ORDER.index)
            if assertions else "high",
            "linguistic_review": {"status": "none"},
            "practice_eligibility": [],
        },
        "overlay_applied": [],
        "build": {},
    }


def refresh_sense_maps(card: dict) -> None:
    """Registry units plus one unit per LIVE relation group on each sense (schema.md §6: `unsplit` senses carry
    every unit that could not be aligned). A withdrawn group leaves the map with its assertion's withdrawal."""
    by_sense = defaultdict(list)
    for a in card["assertions"]:
        if a["subject"]["kind"] == "sense" and a["field"] in RELATION_FIELDS and a["status"] == "active":
            section = re.search(r"id:(\d+)", a["locator"]).group(1)
            rule = SENSE_RULE_ALIGNED if a["mapping"]["confidence"] == "high" else SENSE_RULE_HOLDING
            unit = {"source_id": "ulif", "source_sense_key": f"ulif:section:{section}", "mapped_by": rule}
            if unit not in by_sense[a["subject"]["id"]]:
                by_sense[a["subject"]["id"]].append(unit)
        elif a["subject"]["kind"] == "sense" and a["field"] == "definition_uk" and a["source_id"] in meanings.SOURCES \
                and a["status"] == "active":
            by_sense[a["subject"]["id"]].append({"source_id": a["source_id"],
                "source_sense_key": a["locator"], "mapped_by": SENSE_RULE_HOLDING})
    for row in card["senses"]:
        registry_units = [u for u in row["sense_map"] if u["mapped_by"].startswith("registry:")]
        row["sense_map"] = registry_units + sorted(by_sense[row["sense_id"]], key=lambda u: u["source_sense_key"])


def attach_unmatched_phraseology(inputs: Inputs, ledger: Ledger, cards: dict) -> None:
    """ULIF phraseology of the pilot entries that no allocated MWE card carries: accounted, never silently dropped."""
    matched = {a["locator"].split(" ")[0] for c in cards.values() for a in c["assertions"]
               if a["source_id"] == "ulif" and a["field"] == "definition_uk" and a["subject"]["kind"] == "sense"}
    for u in inputs.wp3_units:
        if u.candidate.operation != "idiom_definition":
            continue
        locator = f"ulif:ulif_dictua_sections:{u.source_key.replace('=', ':')}"
        if locator in matched:
            continue
        ledger.unattached.append({"kind": "phraseology", "outcome": u.candidate.outcome, "reason": u.candidate.reason,
                                  "locator": locator,
                                  "entry": int(u.parent_key.rpartition("=")[2])})


def mwe_identity():
    return {"confidence": "high", "method": "unique_match", "vesum_entry": None, "candidates": [],
            "basis": "entry", "notes": ["one aggregator entry anchors the expression (identity.md §9)"]}


def homograph_links(cards: dict[str, dict]) -> None:
    """Derived `homograph_of` links between cards with equal spelling and distinct identity (schema.md §7.2)."""
    by_spelling = defaultdict(list)
    for card in cards.values():
        if card["card_kind"] in {"lexeme", "proper_name"}:
            by_spelling[card["key_at_creation"]["spelling"].lower()].append(card)
    for group in by_spelling.values():
        group.sort(key=lambda c: c["card_id"])
        for i, left in enumerate(group):
            for right in group[i + 1:]:
                evidence = sorted(
                    a["assertion_id"] for card in (left, right) for a in card["assertions"]
                    if a["field"] == "spelling" and a["source_id"] == "ulif" and a["status"] == "active")
                endpoints = [{"id": left["card_id"]}, {"id": right["card_id"]}]
                canon = "|".join(e["id"] for e in endpoints)
                link = {
                    "link_id": "wl_" + hashlib.sha256(f"homograph_of|{canon}".encode()).hexdigest()[:24],
                    "type": "homograph_of", "endpoints": endpoints, "basis": "derived",
                    "derived_by": "rules:homograph_of equal key_at_creation.spelling ignoring case, distinct identity",
                    "assertion_ids": evidence, "state": "active" if evidence else "suppressed",
                }
                left["links"].append(link)
                right["links"].append(json.loads(json.dumps(link)))


def build_id_of(inputs: Inputs, suppressions: dict, consumed: str) -> str:
    """Content address of every input the build consumed, supplemental candidate and absence evidence included."""
    version = A1_ASSEMBLER_VERSION if inputs.a1 else ASSEMBLER_VERSION
    material = {"manifest": inputs.hashes["manifest"], "registry": inputs.hashes["registry_file"],
                "register": inputs.hashes["register_entries"], "vesum": inputs.hashes["vesum_canonical"],
                "consumed": consumed, "extract": inputs.hashes["extract_sha256"],
                "suppressions": foundation.digest(suppressions), "assembler": version,
                "judgments": inputs.judgments_sha256, "textbook_selection": inputs.books_sha256}
    prefix = A1_ASSEMBLER_VERSION if inputs.a1 else "pilot-assembly"
    return prefix + "@sha256:" + foundation.digest(material)


def build_block(inputs: Inputs, suppressions: dict, build_id: str, consumed: str, reads: int) -> dict:
    h = inputs.hashes
    if inputs.a1:
        return {
            "build_id": build_id, "rules_version": A1_ASSEMBLER_VERSION, "card_version": "cv_" + "0" * 24,
            "inputs": {
                "S": {source: {"ref": f"{source} source rows and queries in consumed", "content_sha256": consumed}
                      for source in sorted({"ulif", "puls"} | set(meanings.SOURCES) | SUPPLEMENTAL_SOURCES)} | {
                    "consumed": {"ref": "every source row and query, including empty results",
                                 "content_sha256": consumed, "note": f"{reads} reads"}},
                "V": {"vesum": {"ref": "vesum_build_metadata.canonical_jsonl_sha256",
                                "content_sha256": h["vesum_canonical"]}},
                "I": {"identity_registry": {"ref": "effective W2 registry plus reviewed sense companion",
                                            "content_sha256": h["registry_file"]},
                      "sense_allocation": {"ref": A1_SENSE_COMPANION.as_posix(),
                                           "content_sha256": A1_SENSE_ALLOCATION_SHA256}},
                "O": {"selection": {"ref": "registry/atlas/a1/selection.json", "content_sha256": h["manifest"]},
                      "judgments": {"ref": JUDGMENTS_VERSION, "content_sha256": inputs.judgments_sha256},
                      "suppressions": {"ref": "suppression selectors", "content_sha256": foundation.digest(suppressions)}},
                "R": {"assembler": {"ref": "scripts/atlas/word_card_assembly.py", "version": A1_ASSEMBLER_VERSION},
                      "forms_parser": {"ref": "scripts/lexicon/runner/ulif_dictua_parse.py",
                                       "version": src.FORMS_PARSER_VERSION},
                      "register": {"ref": "docs/sources/permissions-register.yaml referenced entries",
                                   "content_sha256": h["register_entries"]},
                      "textbook_selection": {"ref": TEXTBOOK_SELECTION.as_posix(),
                                             "content_sha256": inputs.books_sha256}},
            },
        }
    frozen_sources = inputs.manifest["database_file_sha256"]["sources"]
    frozen_atlas = inputs.manifest["database_file_sha256"]["atlas"]
    return {
        "build_id": build_id,
        "rules_version": inputs.manifest["rules_version"],
        "inputs": {
            "S": {
                "ulif": {"ref": "sources.ulif_dictua_entries + ulif_dictua_sections + ulif_forms",
                         "content_sha256": frozen_sources,
                         "note": "whole-file digest at freeze. Frozen rows "
                                 "are re-read literally at every build; every other row read is in S.consumed"},
                "consumed": {"ref": "every row lookup and query result the build read: ULIF homonym queries, "
                                    "ulif_forms rows with their entry fingerprint, raw manifest and raw page digests, "
                                    "VESUM lemma queries, SUM-20 articles and senses, admitted VTS rows and "
                                    "authenticated full-cache text (empty results included)",
                             "content_sha256": consumed, "note": f"{reads} reads"},
                "wp3_extract": {"ref": "verbatim rows of the pilot entries, their homonym siblings, their sections "
                                       "and the СУМ-20 tables read by the C3/C4 ingestion",
                                "content_sha256": h["extract_sha256"]},
                "puls": {"ref": "sources.puls_cefr", "content_sha256": frozen_sources, "note": "frozen rows only"},
                "frazeolohichnyi": {"ref": "sources.frazeolohichnyi", "content_sha256": frozen_sources,
                                    "note": "frozen rows only"},
                "atlas0": {"ref": "data/atlas.db enrichment", "content_sha256": frozen_atlas,
                           "note": "frozen row only"},
                "sum20": {"ref": "sources.sum20_articles + sum20_senses; exact rows in consumed",
                          "content_sha256": consumed},
                "sum20_slovnyk_mirror": {"ref": "sources.sum20_mirror_articles rows served by sum20-mirror-rule-v1; "
                                                "exact rows in consumed",
                                         "content_sha256": consumed},
                "vts_busel_slovnyk_me": {"ref": "sources.slovnyk_me_entries dictionary_slug=vts + "
                                               "hash-bound full local cache; exact witnesses in consumed",
                                        "content_sha256": consumed},
                "grac": {"ref": "grac_frequency.db lemma wordlist snapshot (offline; scripts/ingest/"
                                "grac_frequency_ingest.py); snapshot identity and exact rows in consumed",
                         "content_sha256": consumed},
                "dmklinger": {"ref": "sources.dmklinger_uk_en exact-word rows; exact rows in consumed",
                              "content_sha256": consumed},
                "slovnyk_me": {"ref": "sources.slovnyk_me_entries dictionary_slug=ukreng + hash-bound full local "
                                      "cache; exact witnesses in consumed", "content_sha256": consumed},
                "textbooks": {"ref": "sources.textbooks rows attributed by the textbook selection; corpus digest "
                                     "in consumed", "content_sha256": consumed},
                "literary_corpus": {"ref": "sources.literary_texts modern ukrlib prose and fables; corpus digest in "
                                           "consumed", "content_sha256": consumed},
            },
            "V": {"vesum": {"ref": "data/vesum.db vesum_build_metadata.canonical_jsonl_sha256",
                            "content_sha256": h["vesum_canonical"]}},
            "I": {"identity_registry": {"ref": "registry/atlas/identity/registry.json",
                                        "version": f"registry_version {inputs.registry['registry_version']}",
                                        "content_sha256": h["registry_file"]}},
            "O": {"suppressions": {"ref": "suppression selectors",
                                   "content_sha256": foundation.digest(suppressions),
                                   "note": f"{len(suppressions.get('entries', []))} selector(s); no overlay batches"},
                  "overlay": {"ref": "registry/atlas/overlay", "content_sha256": foundation.digest({"entries": []}),
                              "note": "no overlay exists for the pilot"},
                  "judgments": {"ref": f"committed judgment batch ({JUDGMENTS_VERSION})",
                                "content_sha256": inputs.judgments_sha256,
                                "note": f"{len(inputs.judgments)} judgment(s); none means every judgment field "
                                        "with candidates is held judgment_pending"}},
            "R": {"rules": {"ref": "scripts/atlas/word_card_resolver.py", "version": inputs.manifest["rules_version"]},
                  "normaliser": {"ref": "norm_v1()", "version": inputs.manifest["normaliser_version"]},
                  "assembler": {"ref": "scripts/atlas/word_card_assembly.py", "version": ASSEMBLER_VERSION},
                  "forms_parser": {"ref": "scripts/lexicon/runner/ulif_dictua_parse.py",
                                   "version": src.FORMS_PARSER_VERSION},
                  "register": {"ref": "docs/sources/permissions-register.yaml referenced entries",
                               "version": f"schema_version {inputs.register_version}",
                               "content_sha256": h["register_entries"],
                               "note": "digest of the pinned referenced entries; the file may grow after the freeze"},
                  "textbook_selection": {"ref": str(TEXTBOOK_SELECTION) + " sources",
                                         "content_sha256": inputs.books_sha256}},
        },
        "card_version": "cv_" + "0" * 24,
    }


# --- suppression (takedown) ----------------------------------------------------------------------------

def check_selector(selector: dict, records: dict[str, dict]) -> None:
    """Refuse a selector this build cannot evaluate, or whose parts contradict each other, before anything is
    matched (fail closed). `records` are the registry's persistent source records by id."""
    kind = selector["kind"]
    if kind == "assertion_id":
        need(selector.get("fallback", {}).get("kind") == "assertion_content",
             "An assertion_id selector needs a complete assertion_content fallback")
        check_selector(selector["fallback"], records)
    elif kind == "assertion_content":
        need(selector["normaliser_version"] in NORMALISERS,
             "Suppression selector is pinned to a normaliser this build does not carry; re-pin it")
    elif kind == "source_record":
        record = records.get(selector["source_record_id"])
        if record is None:
            raise MissingAllocation("Suppression selector names a source record the registry does not allocate")
        need(record["source_id"] == selector["source_id"],
             "Suppression selector's source_id contradicts its source record; correct the selector")
        need("alias_at_creation" not in selector
             or selector["alias_at_creation"] in {a["key"] for a in record["aliases"]},
             "Suppression selector's alias_at_creation is not an alias of its source record; correct the selector")
    elif kind != "source":
        raise AssemblyError("Unsupported suppression selector kind")


def resolve_selector(selector: dict, inventory: dict[str, tuple[dict, str]]) -> dict:
    """The selector as it applies to this inventory (schema.md §12.1): an `assertion_id` selector is its id while
    that id exists anywhere in the ORIGINAL assertion inventory and its content fallback only after the id is gone.
    While the id exists, the fallback must still describe that assertion; otherwise the selector is inconsistent
    and is refused rather than left to withdraw something else once the id disappears."""
    if selector["kind"] != "assertion_id":
        return selector
    present = inventory.get(selector["assertion_id"])
    if present is None:
        return selector["fallback"]
    assertion, spelling = present
    need(selector_matches(selector["fallback"], assertion, spelling),
         "Suppression selector's fallback does not describe its present assertion; correct the selector")
    return {"kind": "assertion_id", "assertion_id": selector["assertion_id"]}


def proposition(assertion: dict, normalise) -> str:
    """The assertion's proposition regenerated from its RAW value under one normaliser (schema.md §8.1, §12.1):
    a declared set is the sorted set of its members, a paradigm slot is `<slot>=<forms>`, a relation group its
    members text, anything else the normalised text."""
    field, value = assertion["field"], assertion["value"]
    if field == "paradigm":
        return value["slot"] + "=" + "|".join(sorted({normalise(src.unstressed(f)) for f in value["forms"]}))
    if isinstance(value, dict) and "members" in value:
        return normalise(value["members"])
    if isinstance(value, list):
        return "|".join(sorted({normalise(v) for v in value}))
    return normalise(value)


def selector_proposition(value_norm: str, assertion: dict, normalise) -> str:
    """A selector's pinned `value_norm` in the same canonical form as the assertion it is compared with: the slot
    stays its slot and a set stays a whole set, so one member never equals a declared set."""
    if assertion["field"] == "paradigm":
        slot, _, forms = value_norm.partition("=")
        return slot + "=" + "|".join(sorted({normalise(f) for f in forms.split("|")}))
    if isinstance(assertion["value"], list):
        return "|".join(sorted({normalise(v) for v in value_norm.split("|")}))
    return normalise(value_norm)


def selector_matches(selector: dict, assertion: dict, spelling: str) -> bool:
    """One assertion against one RESOLVED selector (`resolve_selector`): an assertion_id selector is id-only here."""
    kind = selector["kind"]
    if kind == "source":
        return assertion["source_id"] == selector["source_id"]
    if kind == "source_record":
        return (assertion["source_id"], assertion.get("source_record_id")) == (
            selector["source_id"], selector["source_record_id"])
    if kind == "assertion_content":
        if (assertion["source_id"], assertion["field"]) != (selector["source_id"], selector["field"]) or \
                src.nfc(spelling) != src.nfc(selector["subject_spelling"]):
            return False
        if "value_norm" not in selector:
            return True
        normalise = NORMALISERS[selector["normaliser_version"]]
        return proposition(assertion, normalise) == selector_proposition(selector["value_norm"], assertion, normalise)
    if kind == "assertion_id":
        need("fallback" not in selector, "An assertion_id selector must be resolved against the inventory first")
        return assertion["assertion_id"] == selector["assertion_id"]
    raise AssemblyError("Unsupported suppression selector kind")


def apply_suppressions(cards: dict[str, dict], suppressions: dict, source_records: list[dict],
                       *, derivations: dict | None = None) -> list[dict]:
    """Match every selector against the ORIGINAL assertion inventory, suppress the union, then recompute
    resolutions, link states, sense maps and card states once (schema.md §12.1-§12.2).

    Each selector is validated against the registry's source records and resolved against the original inventory
    (existing assertion id or its fallback) before anything is matched, and must match something there, whatever
    other selectors also match, so the outcome never depends on selector order. Every match is credited to every
    selector that reached it; the assertion's single `suppression_ref` is the smallest matching suppression id.
    Invalidate the supplied derivation ledger in place. Returns the takedown report.
    """
    from scripts.atlas.word_card_admission import affected, derivation_index, produces

    dependencies = derivation_index(derivations)
    entries = suppressions["entries"]
    ids = [e["suppression_id"] for e in entries]
    need(len(ids) == len(set(ids)), "Duplicate suppression id")
    records = {sr["source_record_id"]: sr for sr in source_records}
    inventory = {}
    card_ids = {}
    for card in cards.values():
        for a in card["assertions"]:
            need(a["assertion_id"] not in inventory, "Assertion id is not unique across the build")
            inventory[a["assertion_id"]] = (a, card["key_at_creation"]["spelling"])
            card_ids[a["assertion_id"]] = card["card_id"]
            if entries and a["status"] == "active" and a["producer"]["kind"] in {"generator", "estimator"}:
                record = dependencies.get(a["producer"].get("derived_id"))
                need(record and produces(record, a), "Missing or stale suppression dependencies")
    for entry in entries:
        check_selector(entry["selector"], records)
    resolved = {entry["suppression_id"]: resolve_selector(entry["selector"], inventory) for entry in entries}
    report, owners, invalidated = [], defaultdict(list), defaultdict(list)
    for entry in entries:
        sid = entry["suppression_id"]
        matches = {key for key, (a, spelling) in inventory.items() if selector_matches(resolved[sid], a, spelling)}
        need(matches, "Suppression selector matches no assertion; re-pin it before building")
        assertions, consumers = affected(matches, dependencies)
        touched = assertions & inventory.keys()
        for key in touched:
            owners[key].append(sid)
        for key in consumers:
            invalidated[key].append(sid)
        report.append({"suppression_id": sid, "assertions": sorted(touched),
                       "cards": sorted({card_ids[k] for k in touched}),
                       "fields": sorted({f"{card_ids[k]}:{inventory[k][0]['field']}" for k in touched}),
                       **({"derivations": sorted(consumers)} if consumers else {})})
    for key, selectors in invalidated.items():
        dependencies[key].update(status="invalidated", invalidated_by=min(selectors))
    for card in cards.values():
        for a in card["assertions"]:
            matched = owners.get(a["assertion_id"])
            if matched:
                a["status"] = "suppressed"
                a["suppression_ref"] = min(matched)
    status = {a["assertion_id"]: a["status"] for c in cards.values() for a in c["assertions"]}
    for card in cards.values():
        for link in card["links"]:
            cited = [status.get(i) for i in link["assertion_ids"]]
            gone = any(s != "active" for s in cited) if link["basis"] == "derived" else (
                bool(cited) and all(s != "active" for s in cited))
            if gone:
                link["state"] = "suppressed"
        _recompute(card)
        refresh_sense_maps(card)
        live = [a for a in card["assertions"] if a["status"] == "active"]
        if card["assertions"] and not live:
            card["state"] = "suppressed"
        if "card_version" in card.get("build", {}):
            card["build"]["card_version"] = card_version(card)
    return report


# --- build ---------------------------------------------------------------------------------------------

def build(inputs: Inputs, suppressions: dict | None = None) -> dict:
    """Pure assembly over loaded inputs. Returns {cards, ledger, build_id, takedown, block}."""
    if suppressions is None:
        suppressions = {"schema_version": "1", "entries": []}
    else:
        foundation.schema(suppressions, "word-card-suppression-v1.schema.json")
    inputs.check_allocation()  # the registry and every view as they are NOW, before any source read
    allocated_cards = {e["card_id"] for e in inputs.registry["entries"]}
    need(len(inputs.units) == len(set(inputs.entry_by_unit)), "Duplicate frozen unit key")
    inputs.sources.begin()
    spelling_count = Counter(
        inputs.entry_by_unit[u["unit_key"]]["key_at_creation"]["spelling"].lower() for u in inputs.units
        if u["entry_type"] == "lexeme_candidate")
    ledger = Ledger()
    idiom_units = [u for u in inputs.wp3_units if u.candidate.operation == "idiom_definition"]
    cards: dict[str, dict] = {}
    match_cache: dict = {}
    assembled, gaps, sense_inventory = [], {}, {}
    puls_by_word: dict[str, list[dict]] = defaultdict(list)
    if inputs.a1:
        from scripts.wiki.sources_db import _fold_dict_key

        owners = ulif_owners(inputs.registry)
        for row in inputs.sources.sources.execute("SELECT * FROM puls_cefr ORDER BY id"):
            puls_by_word[_fold_dict_key(row["word"])].append(src.row_dict(row))
        inputs.sources._use("a1:puls_cefr_by_word", dict(puls_by_word))
        a1_spellings = Counter(_fold_dict_key(inputs.entry_by_unit[u["unit_key"]]["key_at_creation"]["spelling"])
                               for u in inputs.units)
    for unit in inputs.units:
        entry = inputs.entry_by_unit[unit["unit_key"]]
        if entry["card_id"] not in allocated_cards:
            raise MissingAllocation("Card is not allocated in the frozen identity registry")
        for sense in entry["senses"]:
            need(sense["sense_id"] in inputs.sense_events, "Sense without registry mint evidence")
        if unit["entry_type"] == "mwe_candidate":
            builder = assemble_mwe(inputs, unit, entry, ledger, idiom_units)
            match = mwe_identity()
        elif inputs.a1:
            lemma = entry["key_at_creation"]["spelling"]
            puls_rows = puls_by_word[_fold_dict_key(lemma)]
            builder, match, candidate, reason = assemble_a1_lexeme(inputs, unit, entry, ledger, owners, puls_rows)
            foreign = frozenset(uid for uid, cids in owners.items() if cids - {entry["card_id"]})
            meaning = a1_modern_meanings(inputs, lemma, unit["vesum_entry"], puls_rows,
                                         a1_spellings[_fold_dict_key(lemma)] == 1, foreign)
            sense_inventory[entry["card_id"]] = a1_sense_inventory(inputs, entry, builder, ledger, candidate, reason,
                                                                   meaning)
        else:
            builder, match = assemble_lexeme(inputs, unit, entry, ledger, spelling_count, match_cache)
        if unit["entry_type"] != "mwe_candidate" and (not inputs.a1 or a1_active_senses(entry)):
            gap = example_gap(inputs, entry, match)
            if gap is not None:
                gaps[entry["card_id"]] = gap
        assembled.append((entry, builder, match))
    found_examples = example_candidates(inputs, gaps)
    queue: list[dict] = []
    used: set[tuple[str, str]] = set()
    for entry, builder, match in assembled:
        card_id = entry["card_id"]
        judged_field(inputs, builder, entry, "english_gloss", gloss_candidates(inputs, entry), ledger, queue, used)
        if entry["card_kind"] != "mwe":
            unavailable = None if card_id in gaps else "no matched VESUM entry: example readings cannot be bound to this card"
            if inputs.a1 and not a1_active_senses(entry):
                inventory = sense_inventory[card_id]
                unavailable = inventory["ulif_reason"] if "ulif_reason" in inventory else inventory["reason"]
            judged_field(inputs, builder, entry, "examples", found_examples.get(card_id, ([], Counter())), ledger,
                         queue, used, unavailable)
        account_remaining_fields(ledger, card_id, entry["card_kind"], a1=inputs.a1)
        cards[card_id] = card_json(inputs, entry, builder, match)
    unknown = sorted(set(inputs.judgments) - used)
    if unknown:
        raise JudgmentRefusal("judgment_unknown_card_or_field", *unknown[0])
    attach_unmatched_phraseology(inputs, ledger, cards)
    homograph_links(cards)
    takedown = apply_suppressions(cards, suppressions, inputs.registry["source_records"])
    consumed = inputs.sources.consumed_digest()
    build_id = build_id_of(inputs, suppressions, consumed)
    block = build_block(inputs, suppressions, build_id, consumed, len(inputs.sources.consumed))
    for card in cards.values():
        card["build"] = json.loads(json.dumps(block))
        _recompute(card, ledger=ledger.cards[card["card_id"]])
        card["build"]["card_version"] = card_version(_project(card))
    decision_queue = {"schema_version": QUEUE_VERSION, "build_id": build_id, "judgments_sha256": inputs.judgments_sha256,
                      "items": sorted(queue, key=lambda q: (q["card_id"], q["field"]))}
    if inputs.a1:
        decision_queue["coverage"] = {
            card_id: {"word_id": ledger.cards[card_id]["unit_key"], "sense_inventory": sense_inventory[card_id],
                      "fields": {field: ledger.cards[card_id]["fields"][field] for field in JUDGMENT_FIELDS}}
            for card_id in sorted(cards)}
    return {"cards": cards, "ledger": ledger, "build_id": build_id, "takedown": takedown, "block": block,
            "consumed": dict(inputs.sources.consumed), "queue": decision_queue}


def build_range(frozen: dict, registry: dict, sources: dict, register: dict, suppressions: dict) -> dict:
    """Replay a frozen range of allocated lexemes with at most one official definition per unit."""
    from scripts.atlas.word_card_assertion_check import Refusal as ReceiptRefusal
    from scripts.atlas.word_card_assertion_check import frozen_definition_receipt

    foundation.schema(suppressions, "word-card-suppression-v1.schema.json")
    foundation.fields(frozen, ("schema_version", "registry_sha256", "units"))
    need(frozen["schema_version"] == RANGE_VERSION, "Unsupported word-card range version")
    need(foundation.digest(registry) == frozen["registry_sha256"], "Frozen range registry digest mismatch")
    foundation.registry_check(registry)
    entries = {entry["card_id"]: entry for entry in registry["entries"]}
    source_register = {source["id"]: source for source in register["sources"]}
    units = frozen["units"]
    need(isinstance(units, list) and units, "Frozen range needs an ordered list of units")
    cards, holds, receipts = {}, {}, {}
    ledger = Ledger()
    seen = set()
    for unit in units:
        foundation.fields(unit, ("unit_key", "card_id"), ("anchor_locator", "definition"))
        unit_key, card_id = unit["unit_key"], unit["card_id"]
        need(unit_key not in seen and card_id not in cards and card_id not in holds, "Duplicate frozen range unit")
        seen.add(unit_key)
        entry = entries.get(card_id)
        if entry is None or entry["state"] != "active" or unit_key not in foundation.source_keys(entry):
            raise MissingAllocation(ALLOCATION_REFUSAL)
        need(entry["card_kind"] == "lexeme", "Frozen range supports active lexemes only")
        keys = entry["key_at_creation"]["source_keys"]
        anchor, definition = unit.get("anchor_locator"), unit.get("definition")
        if anchor is not None:
            witnesses = [key for key in keys if key["source_id"] == "ulif" and key["key"] == anchor]
            allocated(len(witnesses) == 1 and anchor.startswith("ulif:ulif_dictua_entries:id:"))
            bound_source_record(registry, {"source_id": "ulif", "locator": anchor,
                                           "snapshot_id": witnesses[0]["snapshot_id"]})
        if anchor is None or definition is None:
            reason, dependency = (("missing_ulif_anchor", "frozen ULIF anchor") if anchor is None else
                                  ("missing_definition_witness", "frozen official definition span"))
            holds[card_id] = {"unit_key": unit_key, "reason": reason,
                              "owner": "Atlas coordinator", "dependency": dependency}
            continue

        foundation.fields(definition, ("sense_id", "record_key", "locator", "source_sense_key", "span", "receipt_sha256"))
        sense_id = definition["sense_id"]
        allocated(any(sense["sense_id"] == sense_id and sense["state"] in {"active", "unsplit"}
                      for sense in entry["senses"]))
        try:
            receipt = frozen_definition_receipt(definition, card_id, entry["key_at_creation"]["spelling"],
                                                sources, register)
        except ReceiptRefusal as error:
            raise AssemblyError(str(error)) from error
        locator = receipt["locator"] + receipt["payload_pointer"] + ":" + ":".join(map(str, receipt["span"]))
        builder = Builder(source_register, register["schema_version"])
        value = receipt["quotation"]
        assertion_id = builder.add("sense", sense_id, "definition_uk", value, src.norm_v1(value), receipt["source_id"],
                                   receipt["snapshot_id"], locator, RANGE_VERSION, mapping=mapping("high", "sense"))
        receipts[assertion_id] = receipt
        sense_rows = [{**sense, "merged_into": sense.get("merged_into"), "sense_map": [], "fields": {}}
                      for sense in entry["senses"]]
        identity = {"confidence": "high", "method": "unique_match", "source_keys": keys,
                    "decided_by": f"rules:{RANGE_VERSION}"}
        cards[card_id] = card_with_assertions(entry, builder, identity, sense_rows)
        ledger.start(card_id, unit_key)
        for field in CARD_FIELDS + SENSE_FIELDS:
            ledger.field(card_id, field, "held", "missing_frozen_field_witness", owner="Atlas coordinator",
                         dependency="frozen source witness and reviewed binding")

    need(len(units) == len(cards) + len(holds), "Frozen range units do not reconcile")
    takedown = apply_suppressions(cards, suppressions, registry["source_records"])
    build_inputs = {
        "S": {"capture": {"ref": "frozen Sources capture", "content_sha256": foundation.digest(sources)}},
        "V": {"unused": {"ref": "no VESUM fields consumed", "content_sha256": foundation.digest({})}},
        "I": {"registry": {"ref": "frozen identity registry", "content_sha256": frozen["registry_sha256"]}},
        "O": {"range": {"ref": "frozen range selection", "content_sha256": foundation.digest(frozen)},
              "suppressions": {"ref": "range suppression selectors", "content_sha256": foundation.digest(suppressions)}},
        "R": {"assembler": {"ref": "scripts/atlas/word_card_assembly.py", "version": RANGE_VERSION},
              "register": {"ref": "docs/sources/permissions-register.yaml", "content_sha256": foundation.digest(register)}},
    }
    build_id = RANGE_VERSION + "@sha256:" + foundation.digest(build_inputs)
    for card_id, card in cards.items():
        (assertion,) = card["assertions"]
        receipt = receipts[assertion["assertion_id"]]
        sense = next(s for s in card["senses"] if s["sense_id"] == assertion["subject"]["id"])
        if assertion["status"] == "active":
            sense["sense_map"] = [{"source_id": receipt["source_id"], "source_sense_key": receipt["sense_key"],
                                   "mapped_by": f"rules:{RANGE_VERSION}"}]
            ledger.field(card_id, "definition_uk", "asserted", receipt_id=receipt["receipt_id"])
        else:
            ledger.field(card_id, "definition_uk", "held", "source_suppressed")
        card["build"] = {"build_id": build_id, "rules_version": RANGE_VERSION, "inputs": build_inputs}
        _recompute(card, ledger=ledger.cards[card_id])
        card["build"]["card_version"] = card_version(_project(card))
    report = {"build_id": build_id, "units_in": len(units), "cards": len(cards), "holds": len(holds)}
    return {"cards": cards, "receipts": receipts, "report": report, "takedown": takedown,
            "ledger": {"build_id": build_id, "cards": ledger.cards, "holds": holds, "excluded_cards": {}}}


# --- reports -------------------------------------------------------------------------------------------

def accounting(result: dict) -> dict:
    """Counts only: no Ukrainian text leaves the host-only output through the report."""
    cards = result["cards"]
    ledger = result["ledger"].cards
    dispositions = Counter()
    per_field = defaultdict(Counter)
    for item in ledger.values():
        for name, d in item["fields"].items():
            dispositions[d["disposition"]] += 1
            per_field[name][d["disposition"]] += 1
    states = defaultdict(Counter)
    for card in cards.values():
        for name, res in card["fields"].items():
            states[name][res["state"]] += 1
        for sense in card["senses"]:
            for name, res in sense["fields"].items():
                states[name][res["state"]] += 1
    holds = Counter()
    for item in ledger.values():
        for held in item["held"]:
            holds[(held["kind"], held["reason"])] += 1
    requirement = {}
    for rid, names in REQUIREMENT_FIELDS.items():
        c = Counter()
        for name in names:
            c.update(per_field.get(name, {}))
        requirement[rid] = dict(sorted(c.items()))
    relation = [a for c in cards.values() for a in c["assertions"] if a["field"] in RELATION_FIELDS]
    return {
        "cards": len(cards),
        "card_kinds": dict(Counter(c["card_kind"] for c in cards.values())),
        "assertions": sum(len(c["assertions"]) for c in cards.values()),
        "assertions_by_source": dict(Counter(a["source_id"] for c in cards.values() for a in c["assertions"])),
        "identity_confidence": dict(Counter(c["identity"]["confidence"] for c in cards.values())),
        "identity_method": dict(Counter(c["identity"]["method"] for c in cards.values())),
        "relation_units": {"total": len(relation),
                           "aligned": sum(1 for a in relation if a["mapping"]["confidence"] == "high"),
                           "held_unsplit": sum(1 for a in relation if a["mapping"]["confidence"] == "unresolved"),
                           "on_card_subject": sum(1 for a in relation if a["subject"]["kind"] == "card")},
        "field_states": {k: dict(sorted(v.items())) for k, v in sorted(states.items())},
        "field_dispositions": dict(sorted(dispositions.items())),
        "field_dispositions_by_field": {k: dict(sorted(v.items())) for k, v in sorted(per_field.items())},
        "held_units": {f"{k[0]}:{k[1]}": v for k, v in sorted(holds.items())},
        "requirement_coverage": requirement,
        "links": sum(1 for c in cards.values() for link in c["links"]) // 2,
        "unattached_phraseology": dict(Counter(
            f"{u['outcome']}:{u['reason']}" for u in result["ledger"].unattached)),
        "consumed_reads": len(result.get("consumed", {})),
    }


def learner_cards(cards: dict[str, dict]) -> dict[str, dict]:
    """Admit allow-listed, source-scoped names only, excluding common-word homographs.

    PULS assertions on names have already passed the exact-headword and proper
    disambiguator check. Ambiguous, withdrawn and unresolved rows confer no scope.
    """
    lexemes = {card["key_at_creation"]["spelling"].lower() for card in cards.values()
               if card["card_kind"] == "lexeme" and "key_at_creation" in card}
    selected = {key: card for key, card in cards.items() if card["card_kind"] != "proper_name" or (
        "key_at_creation" in card and card["key_at_creation"]["spelling"] in LEARNER_PROPER_NAME_ALLOWLIST
        and card["key_at_creation"]["spelling"].lower() not in lexemes and any(
        a["source_id"] == "puls" and a["field"] == "cefr" and a["status"] == "active"
        and a.get("review", {}).get("status") != "rejected"
        and a.get("mapping", {}).get("confidence") in {"high", "medium"}
        and not a.get("mapping", {}).get("ambiguous", False) for a in card["assertions"]))}
    for key, card in selected.items():
        links = [link for link in card["links"] if all(e["id"] in selected for e in link["endpoints"])]
        if links != card["links"]:
            card = {**card, "links": links, "build": dict(card["build"])}
            _recompute(card)
            card["build"]["card_version"] = card_version(_project(card))
            selected[key] = card
    return selected


def learner_accounting(result: dict) -> dict:
    """Account for the published subset while conserving all allocated identities in the audit ledger."""
    cards = learner_cards(result["cards"])
    ledger = Ledger()
    ledger.cards = {key: value for key, value in result["ledger"].cards.items() if key in cards}
    ledger.unattached = result["ledger"].unattached
    return accounting({**result, "cards": cards, "ledger": ledger}) | {
        "allocated_cards": len(result["cards"]), "excluded_cards": len(result["cards"]) - len(cards)}


# --- host-only output ------------------------------------------------------------------------------------

def _checkouts(anchor: Path) -> tuple[list[Path], Path]:
    """Every registered checkout of the repository that owns `anchor`, and the one `anchor` is in.

    Discovery failure is a refusal: an unknown layout is never classified as "outside the repository".
    """
    try:
        main_root = containment.resolve_main_root(anchor)
    except containment.NotAGitRepositoryError as error:
        raise AssemblyError("Cannot resolve the repository checkouts; output refused") from error
    checkouts = containment.registered_worktrees(main_root)
    need(main_root in checkouts, "Cannot list the registered worktrees; output refused")
    current = max((c for c in checkouts if containment.canonicalize(anchor).is_relative_to(c)),
                  key=lambda c: len(c.parts), default=None)
    need(current is not None, "The running checkout is not a registered worktree; output refused")
    return checkouts, current


def require_host_only(paths: list[Path], anchor: Path | None = None) -> None:
    """Refuse any write or deletion target that would land in a protected checkout (schema.md §13 host-only).

    Each path is canonicalised (symlinks followed) before the decision. A target outside every registered checkout
    is host scratch. Inside a checkout, only the running checkout's git-ignored paths are writable; the primary
    checkout and every sibling worktree, including ones outside the primary tree, are refused whatever their
    ignore rules. Called before every mkdir, write and stale-file deletion.
    """
    anchor = Path(__file__).resolve().parent if anchor is None else anchor
    checkouts, current = _checkouts(anchor)
    inside = []
    for path in paths:
        target = containment.canonicalize(path)
        owner = max((c for c in checkouts if target.is_relative_to(c)), key=lambda c: len(c.parts), default=None)
        if owner is None:
            continue
        need(owner == current, "Output must not be written into the primary checkout or another worktree")
        inside.append(str(target.relative_to(current)))
    if not inside:
        return
    proc = subprocess.run(["git", "-C", str(current), "check-ignore", "-z", "--stdin"], input="\0".join(inside),
                          capture_output=True, text=True, check=False, timeout=60,
                          env=sanitized_git_env())
    need(proc.returncode in (0, 1), "Cannot check the ignore rules of the output; output refused")
    ignored = set(filter(None, proc.stdout.split("\0")))
    need(set(inside) <= ignored, "Output must be outside the repository or in an ignored tree: cards are host-only")


def write_host_only(output: Path, files: dict[str, dict], cards: dict[str, dict] | None = None,
                    anchor: Path | None = None) -> None:
    """Write named JSON files (and, when given, the card directory) under `output` after the containment check."""
    targets = [output, *(output / name for name in files)]
    cards_dir = output / "cards"
    stale = []
    if cards is not None:
        stale = sorted(cards_dir.glob("*.json")) if cards_dir.is_dir() else []
        targets += [cards_dir, *(cards_dir / f"{card_id}.json" for card_id in cards), *stale]
    require_host_only(targets, anchor)
    if cards is not None:
        cards_dir.mkdir(parents=True, exist_ok=True)
        for path in stale:
            path.unlink()
        for card_id, card in sorted(cards.items()):
            foundation.write(cards_dir / f"{card_id}.json", card)
    for name, value in files.items():
        foundation.write(output / name, value)


def output_payload(result: dict, report: dict) -> tuple[dict, dict]:
    is_a1 = "coverage" in result["queue"]
    cards = result["cards"] if is_a1 else learner_cards(result["cards"])
    files = {"ledger.json": {"build_id": result["build_id"], "cards": result["ledger"].cards,
                             "unattached": result["ledger"].unattached,
                             "excluded_cards": {key: "proper_name_excluded_by_learner_rule"
                                                for key in result["cards"] if key not in cards}},
             "build-manifest.json": {"build_id": result["build_id"], "inputs": result["block"]["inputs"],
                                     "rules_version": result["block"]["rules_version"]},
             "report.json": report,
             "decision-queue.json": result["queue"]}
    if not is_a1:
        files["meanings.json"] = meaning_report(result)
    if result["takedown"]:
        files["takedown-report.json"] = {"build_id": result["build_id"], "suppressions": result["takedown"]}
    return cards, files


def write_output(output: Path, result: dict, report: dict, anchor: Path | None = None) -> None:
    cards, files = output_payload(result, report)
    write_host_only(output, files, cards, anchor)


def replay_report_matches(actual: object, expected: dict, integrity: dict) -> bool:
    if not isinstance(actual, dict):
        return False
    # Batch 1 emits the integrity checks as its report.
    if foundation.digest(actual) == foundation.digest(integrity):
        return True
    # A republished store can preserve every consumed row with different file bytes.
    # The build manifest pins those reads. Compare all report fields except these observations.
    observed_key = "observed_store_file_sha256"
    observed = actual.get(observed_key)
    current = expected[observed_key]
    return (isinstance(observed, dict) and observed.keys() == current.keys()
            and all(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)
                    for value in observed.values())
            and foundation.digest(actual | {observed_key: current}) == foundation.digest(expected))


def a1_accounting(result: dict) -> dict:
    inventory = [row["sense_inventory"] for row in result["queue"]["coverage"].values()]
    counts = Counter(row["status"] for row in inventory)
    return accounting(result) | {"sense_inventory": {
        "existing_cards": counts["existing"],
        "previously_unsensed_cards": counts["allocated"] + counts["held"],
        "allocated_cards": counts["allocated"],
        "allocated_senses": sum(len(row.get("witnesses", [])) for row in inventory),
        "held_cards": counts["held"],
        "held_by_reason": dict(sorted(Counter(row["reason"] for row in inventory if row["status"] == "held").items())),
        **a1_sense_sources(inventory),
    }}


def a1_sense_sources(inventory: list[dict]) -> dict:
    """Cards citing a sense per source (ULIF, then СУМ-20, its mirror, ВТС), and the specific reason for the rest."""
    cited: Counter[str] = Counter()
    uncited: Counter[str] = Counter()
    withheld: dict[str, Counter[str]] = {source: Counter() for source in A1_MEANING_ORDER}
    for row in inventory:
        if any("label_hold" not in witness for witness in row.get("witnesses", [])):
            cited[row["source"]] += 1
            continue
        reason = row.get("reason") or ("ulif_label_held" if row.get("witnesses") else "ulif_seeded_inventory"
                                       if row.get("source") == "ulif" else "existing_inventory")
        uncited[reason] += 1
        for source, reasons in row.get("meanings", {}).items():
            withheld[source].update(reasons)
    return {"cited_cards_by_source": dict(sorted(cited.items())),
            "uncited_cards_by_reason": dict(sorted(uncited.items())),
            "uncited_modern_source_reasons": {source: dict(sorted(counts.items()))
                                              for source, counts in withheld.items()}}


def verify_a1(inputs: Inputs, result: dict, suppressions: dict) -> dict:
    """Check selected identity conservation and resolve assertion values from the held stores."""
    from scripts.atlas import word_card_verify as verifier

    inputs.check_allocation()
    cards, coverage = result["cards"], result["queue"]["coverage"]
    expected = {inputs.entry_by_unit[unit["unit_key"]]["card_id"]: unit for unit in inputs.units}
    errors: Counter[str] = Counter()
    if not (cards.keys() == coverage.keys() == expected.keys() == result["ledger"].cards.keys()):
        return {"conservation": {"passed": False, "cards": len(cards), "selected": len(expected)}, "passed": False}
    resolver = verifier.Resolver(inputs)
    validator = verifier.Draft202012Validator(foundation.load(verifier.SCHEMA))
    owners = ulif_owners(inputs.registry)
    count = 0
    for card_id, card in cards.items():
        unit = expected[card_id]
        entry = inputs.entry_by_unit[unit["unit_key"]]
        if problem := a1_ulif_paradigm_problem(inputs, card, unit, result["ledger"].cards[card_id]["held"], owners):
            errors[f"ulif:paradigm:{problem}"] += 1
        errors["card_schema"] += not validator.is_valid(card)
        errors["identity"] += any(card[field] != entry[field] for field in ("card_id", "card_kind", "key_at_creation"))
        errors["queue_word_id"] += coverage[card_id]["word_id"] != unit["unit_key"]
        errors["sense_inventory"] += [
            {key: sense[key] for key in ("sense_id", "order", "state")} for sense in card["senses"]
        ] != entry["senses"]
        senses = {sense["sense_id"] for sense in card["senses"]}
        errors.update(verifier.public_tombstones(card))
        for assertion in card["assertions"]:
            count += 1
            subject = assertion["subject"]
            errors["assertion_subject"] += subject["id"] not in (senses if subject["kind"] == "sense" else {card_id})
            field, source, locator = (assertion[key] for key in ("field", "source_id", "locator"))
            errors["assertion_id"] += assertion["assertion_id"] != aid(
                source, assertion["snapshot_id"], locator, subject, field, assertion["value_norm"],
                assertion["extraction_version"])
            if source == "vesum":
                errors["vesum_entry"] += not locator.startswith(f"vesum:entry:{unit['vesum_entry']} [")
            if field == "examples":
                # The two builds separately bind the reviewed judgment against the current candidate set.
                errors["example_span"] += inputs.sources.example_span(locator) != assertion["value"]
            elif source in meanings.SOURCES:
                if problem := a1_meaning_span(inputs, card, assertion):
                    errors[f"{source}:{field}:{problem}"] += 1
            elif problem := resolver.check(card, assertion):
                errors[f"{source}:{field}:{problem}"] += 1
    withdrawal = verifier.withdrawal(cards, result["takedown"], suppressions, inputs.registry["source_records"])
    failures = {key: value for key, value in errors.items() if value}
    return {"passed": not failures and withdrawal["passed"],
            "conservation": {"passed": not failures, "cards": len(cards), "selected": len(expected)},
            "locators_checked": count, "errors": failures, "withdrawal": withdrawal}


def a1_ulif_paradigm_problem(inputs: Inputs, card: dict, unit: dict, held: list[dict], owners: dict) -> str | None:
    """Account for every ULIF slot of the card's bound entry against the store.

    The bound entry is re-derived from the selected VESUM entry. An unbound card or an entry whose forms do not
    authenticate carries no ULIF slot and holds the paradigm. Otherwise the emitted slots are exactly the entry's
    unwithheld slots, and the slot holds are exactly its withheld and asterisk-only slots. Values are re-read by the
    Resolver.
    """
    sources, card_id = inputs.sources, card["card_id"]
    lemma = card["key_at_creation"]["spelling"]
    by_entry = src.group_by(sources.vesum_forms(lemma), lambda row: row["entry_id"])
    _, bound, _ = a1_bound_ulif(sources, lemma, unit["vesum_entry"], by_entry, card_id, owners)
    emitted = [a for a in card["assertions"] if a["field"] == "paradigm" and a["source_id"] == "ulif"]
    slot_holds = sorted(h["slot"] for h in held if h["kind"] == "paradigm_slot" and h.get("source") == "ulif")
    entry_held = any(h["kind"] == "paradigm" for h in held)
    if bound is None:
        return None if entry_held and not emitted and not slot_holds else "unbound_entry_not_held"
    uid = bound["row"]["id"]
    if sources.forms_status(uid) or sources.forms_failed(uid):
        return None if entry_held and not emitted and not slot_holds else "refused_forms_not_held"
    forms = sources.forms(uid)
    snapshot = "ulif-forms@sha256:" + foundation.digest(forms)
    if any(a["locator"] != f"ulif:ulif_forms:entry:{uid}:slot:{a['value']['slot']}" or a["snapshot_id"] != snapshot
           for a in emitted):
        return "entry_or_snapshot_unbound"
    paradigm = src.ulif_paradigm(forms)
    accepted = sorted(src.slot_name(slot) for slot, item in paradigm["slots"].items() if not item["withheld"])
    withheld = sorted([src.slot_name(slot) for slot, item in paradigm["slots"].items() if item["withheld"]]
                      + [src.slot_name(slot) for slot in paradigm["uncertain_only"]])
    if sorted(a["value"]["slot"] for a in emitted) != accepted or slot_holds != withheld or entry_held:
        return "slot_not_accounted"
    return None


A1_MEANING_LOCATORS = {
    "sum20": re.compile(r"sum20:sum20_articles:id:(\d+) \[article_text\]/sense/(\d+)"),
    "sum20_slovnyk_mirror": re.compile(r"sum20_slovnyk_mirror:sum20_mirror_articles:(\d+) \[article_text:(\d+):(\d+)\]"),
    "vts_busel_slovnyk_me": re.compile(r"vts_busel_slovnyk_me:slovnyk_me_entries:id:(\d+) \[full_text:(\d+):(\d+)\]"),
}


def a1_meaning_span(inputs: Inputs, card: dict, assertion: dict) -> str | None:
    """Re-read one A1 definition from its authenticated served row: the exact span and the row snapshot."""
    source, value = assertion["source_id"], assertion["value"]
    if assertion["field"] != "definition_uk" or assertion["subject"]["kind"] != "sense":
        return "meaning_field_or_subject"
    match = A1_MEANING_LOCATORS[source].fullmatch(assertion["locator"])
    if not match:
        return "locator_grammar"
    rows = {part["row"]["id"]: part for part in a1_cited_partitions(
        inputs, source, assertion["locator"], card["key_at_creation"]["spelling"])}
    part = rows.get(int(match[1]))
    if part is None:
        return "row_missing"
    if assertion["snapshot_id"] != part["snapshot"]:
        return "snapshot_mismatch"
    row = part["row"]
    if source == "sum20":
        text = next((r["definition"] for r in inputs.sources.sources.execute(
            "SELECT * FROM sum20_senses WHERE article_id=? AND sense_order=? ORDER BY id", (row["id"], int(match[2])))),
            None)
    elif source == "sum20_slovnyk_mirror":
        if hashlib.sha256(row["article_text"].encode()).hexdigest() != row["content_sha256"]:
            return "row_digest_mismatch"
        text = row["article_text"][int(match[2]):int(match[3])]
    else:
        full, reason = meanings.full_vts(row, inputs.sources.meaning_cache_root)
        if full is None:
            return reason
        text = full[int(match[2]):int(match[3])]
    return None if text == value else "span_text_mismatch"


def meaning_report(result: dict) -> dict:
    """Per-lexeme availability, use and typed gaps, plus all retained source partitions."""
    rows = []
    for card_id, card in sorted(result["cards"].items()):
        if card["card_kind"] == "mwe":
            continue
        field = result["ledger"].cards[card_id]["fields"]["definition_uk"]
        assertions = [a for a in card["assertions"] if a["field"] == "definition_uk"
                      and a["source_id"] in meanings.SOURCES and a["status"] == "active"]
        sources = {s: {**item, "used": any(a["source_id"] == s for a in assertions),
                       "reason": "source_suppressed" if item["used"] and not any(a["source_id"] == s
                                   for a in assertions) else item["reason"]} for s, item in field["sources"].items()}
        reason = field.get("reason") or ("source_suppressed" if not assertions else None)
        rows.append({"card_id": card_id, "spelling": card["key_at_creation"]["spelling"],
                     "identity_status": card["identity"]["confidence"], "sources": sources,
                     "meanings_shown": bool(assertions), "unresolved_reason": reason,
                     "partitions": [{"source_id": a["source_id"], "locator": a["locator"],
                                     "source_url": sources[a["source_id"]]["source_url"],
                                     "snapshot_id": a["snapshot_id"], "text": a["value"],
                                     "sense_alignment": "unresolved"} for a in assertions]})
    return {"lexemes": len(rows), "meanings_shown": sum(r["meanings_shown"] for r in rows),
            "unresolved_by_reason": dict(sorted(Counter(r["unresolved_reason"] for r in rows
                                                        if not r["meanings_shown"]).items())),
            "sources": {s: {"has": sum(r["sources"][s]["has"] for r in rows),
                            "used": sum(r["sources"][s]["used"] for r in rows),
                            "unresolved_by_reason": dict(sorted(Counter(r["sources"][s]["reason"] for r in rows
                                if not r["sources"][s]["used"]).items()))} for s in meanings.SOURCES},
            "rows": rows}


# --- CLI -----------------------------------------------------------------------------------------------

def load_suppressions(path: Path | None) -> dict:
    if path is None:
        return {"schema_version": "1", "entries": []}
    data = foundation.load(path)
    foundation.schema(data, "word-card-suppression-v1.schema.json")
    return data


def store_path(name: str, explicit: Path | None) -> Path:
    """An explicit path, else the primary checkout's store; a refused or missing store stops the build."""
    from lu_machinery.common.repo_root import main_checkout_root
    from lu_machinery.storage.topology import StoreRefusal, resolve_store

    if explicit is not None:
        return explicit
    if name == "atlas":
        return main_checkout_root(Path(__file__).resolve().parents[2]) / "data" / "atlas.db"
    if name == "grac":
        from scripts.rag.source_query import grac_db_path

        try:
            return grac_db_path()
        except (ValueError, RuntimeError, OSError) as error:
            raise AssemblyError("The GRAC frequency snapshot is unavailable") from error
    binding = resolve_store(name)
    if isinstance(binding, StoreRefusal):
        raise AssemblyError(f"The {name} store is unavailable ({binding.reason})")
    return binding.path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python -m scripts.atlas.word_card_assembly build \\
    --manifest registry/atlas/a1/selection.json --registry registry/atlas/identity/registry.json \\
    --register docs/sources/permissions-register.yaml --output "$TMPDIR/a1-word-cards"
  .venv/bin/python -m scripts.atlas.word_card_assembly build-range \\
    --range registry/atlas/word-card-scale-slice1.json --range-sha256 "$RANGE_SHA256" \\
    --registry registry/atlas/identity/registry.json --register docs/sources/permissions-register.yaml \\
    --sources-bundle "$TMPDIR/frozen-sources.json" --output "$TMPDIR/word-card-range"
Outputs: private v1 cards, per-unit and field accounting, and exact range receipts. Databases are read-only.
Exit codes: 0 success, 1 input or verification refusal, 2 usage error.
Related: #8981 (pilot), #12658 and #10512 (word-card scale and completeness).
""",
    )
    commands = parser.add_subparsers(dest="operation", required=True)
    help_text = {
        "build": "assemble the frozen pilot or A1 selection into --output (host-only, ignored tree)",
        "verify": "re-read every locator, recheck identities, determinism and on-disk outputs; exit 1 on failure",
        "rehearse": "withdrawal and rollback rehearsal against the frozen pilot; writes takedown-rehearsal.json",
    }
    for name, text in help_text.items():
        command = commands.add_parser(name, help=text, description=text)
        command.add_argument("--manifest", type=Path, required=True,
                             help="Frozen pilot inventory JSON" if name == "rehearse" else
                             f"Frozen pilot inventory or reviewed {A1_SELECTION_VERSION} JSON")
        command.add_argument("--registry", type=Path, required=True, help="Frozen v1 identity registry JSON")
        command.add_argument("--register", type=Path, required=True, help="Source permissions register YAML")
        command.add_argument("--output", type=Path, required=True, help="Private output directory")
        command.add_argument("--suppressions", type=Path, help="Frozen suppression selectors YAML/JSON (default: none)")
        command.add_argument("--heldout-manifest", type=Path, help="Held-out isolation manifest JSON (default: none)")
        command.add_argument("--judgments", type=Path,
                             help=f"Committed {JUDGMENTS_VERSION} judgment batch JSON (default: none; every gloss and "
                                  "example candidate set is held judgment_pending)")
        command.add_argument("--grac-db", type=Path,
                             help="Offline GRAC frequency snapshot (default: grac_frequency.db beside the primary "
                                  "sources store; LU_GRAC_FREQUENCY_DB overrides)")
        for store in ("sources", "vesum", "atlas"):
            command.add_argument(f"--{store}-db", type=Path, help=f"{store} database (default: the primary store); "
                                 "the ULIF raw cache is the one ulif_raw_cache.cache_path() binds to --sources-db"
                                 if store == "sources" else f"{store} database (default: the primary store)")
    command = commands.add_parser(
        "mint-a1-senses", help="append unsplit holding senses for A1 cards whose sense source is СУМ-20 or ВТС",
        description="Append one opaque unsplit holding sense per A1 card with a bound СУМ-20 or ВТС partition and "
                    "a sense_allocation_missing or existing_inventory_holding_sense_unallocated hold. Print the "
                    "minted rows and the new companion digest for A1_SENSE_ALLOCATION_SHA256.")
    command.add_argument("--manifest", type=Path, required=True, help=f"Reviewed {A1_SELECTION_VERSION} JSON")
    command.add_argument("--registry", type=Path, required=True, help="Base v1 identity registry JSON")
    command.add_argument("--register", type=Path, required=True, help="Source permissions register YAML")
    command.add_argument("--dry-run", action="store_true", help="Print the mints without writing the companion")
    for store in ("sources", "vesum", "grac"):
        command.add_argument(f"--{store}-db", type=Path, help=f"{store} database (default: the primary store)")
    command = commands.add_parser("build-range", help="assemble a pinned post-A1 lexeme range",
                                  description="Replay pinned lexeme definitions and write private cards and holds.")
    command.add_argument("--range", type=Path, required=True, help="Frozen word-card-range.v1 selection JSON")
    command.add_argument("--range-sha256", required=True, help="Approved SHA-256 of the selection file bytes")
    command.add_argument("--registry", type=Path, required=True, help="Allocated v1 identity registry JSON")
    command.add_argument("--register", type=Path, required=True, help="Current source permissions register YAML")
    command.add_argument("--sources-bundle", type=Path, required=True, help="Private JSON with captured calls and records")
    command.add_argument("--suppressions", type=Path, help="Applicable frozen suppression selectors (default: none)")
    command.add_argument("--output", type=Path, required=True, help="New private directory for cards, receipts and ledger")
    args = parser.parse_args(argv)
    try:
        if args.operation == "mint-a1-senses":
            with ExitStack() as stack:
                scratch = Path(stack.enter_context(
                    tempfile.TemporaryDirectory(prefix="word-card-assembly-", dir=ensure_scratch_root())))
                inputs = load_inputs(args.manifest, args.registry, args.register, store_path("sources", args.sources_db),
                                     store_path("vesum", args.vesum_db), None, stack, scratch, grac_db=args.grac_db)
                need(inputs.a1, "mint-a1-senses needs the A1 selection")
                path = foundation.ROOT / A1_SENSE_COMPANION
                companion, minted = mint_a1_holding_senses(inputs, foundation.load(path))
            data = companion_bytes(companion)
            if not args.dry_run:
                path.write_bytes(data)
            print(json.dumps({"minted": minted, "cards": len(minted),
                              "by_source": dict(sorted(Counter(m["source_id"] for m in minted).items())),
                              "companion_sha256": foundation.digest(companion), "written": not args.dry_run},
                             ensure_ascii=False, sort_keys=True))
            return 0
        if args.operation != "verify":
            require_host_only([args.output])
        suppressions = load_suppressions(args.suppressions)
        if args.operation == "build-range":
            need(not args.output.exists(), "Range output directory already exists")
            selection = args.range.read_bytes()
            need(hashlib.sha256(selection).hexdigest() == args.range_sha256, "Frozen range file digest mismatch")
            result = build_range(json.loads(selection), foundation.load(args.registry), foundation.load(args.sources_bundle),
                                 foundation.load_register(args.register), suppressions)
            files = {f"{name}.json": result[name] for name in ("ledger", "receipts", "report", "takedown")}
            write_host_only(args.output, files, result["cards"])
            print(json.dumps(result["report"], sort_keys=True))
            return 0
        with ExitStack() as stack:
            scratch = Path(stack.enter_context(
                tempfile.TemporaryDirectory(prefix="word-card-assembly-", dir=ensure_scratch_root())))
            inputs = load_inputs(
                args.manifest, args.registry, args.register, store_path("sources", args.sources_db),
                store_path("vesum", args.vesum_db), store_path("atlas", args.atlas_db), stack, scratch,
                args.heldout_manifest, grac_db=args.grac_db, judgments_path=args.judgments,
                allow_a1=args.operation != "rehearse")
            from scripts.atlas import word_card_verify as verifier

            if args.operation == "rehearse":
                if suppressions["entries"]:
                    build(inputs, suppressions)  # Check that explicitly supplied selectors still bind.
                outcome = verifier.rehearse(inputs)
                write_host_only(args.output, {"takedown-rehearsal.json": outcome})
                print(json.dumps(outcome, ensure_ascii=False, sort_keys=True))
                return 0 if outcome["passed"] else 1
            result = build(inputs, suppressions)
            observed = {"sources": inputs.hashes["sources_file"]}
            if not inputs.a1:
                observed["atlas"] = inputs.hashes["atlas_file"]
            report = (a1_accounting(result) if inputs.a1 else learner_accounting(result)) | {
                "build_id": result["build_id"], "heldout_isolation": inputs.heldout,
                "frozen_rows_verified": inputs.hashes["frozen_rows_verified"], "observed_store_file_sha256": observed,
            }
            if args.operation == "build":
                write_output(args.output, result, report)
                print(json.dumps(report, ensure_ascii=False, sort_keys=True))
                return 0
            outcome = (verify_a1(inputs, result, suppressions) if inputs.a1
                       else verifier.verify(inputs, result, build(inputs, suppressions), suppressions))
            on_disk = {p.stem: foundation.load(p) for p in (args.output / "cards").glob("*.json")}
            expected_cards, files = output_payload(result, report)
            matches = {}
            for name, expected in files.items():
                path = args.output / name
                if not path.is_file():
                    matches[name] = False
                    continue
                actual = foundation.load(path)
                matches[name] = (replay_report_matches(actual, expected, outcome) if name == "report.json"
                                 else foundation.digest(actual) == foundation.digest(expected))
            outcome["on_disk"] = {"passed": set(on_disk) == set(expected_cards) and all(
                foundation.digest(on_disk[k]) == foundation.digest(v) for k, v in expected_cards.items())
                and all(matches.values()), "cards": len(on_disk), "decision_queue": matches["decision-queue.json"],
                "files": matches}
            outcome["passed"] = outcome["passed"] and outcome["on_disk"]["passed"]
            print(json.dumps(outcome, ensure_ascii=False, sort_keys=True))
            return 0 if outcome["passed"] else 1
    except (foundation.Refusal, ValueError, KeyError, TypeError, OSError, yaml.YAMLError) as error:
        message = str(error) if isinstance(error, foundation.Refusal) else "Invalid or inaccessible input"
        print("REFUSED: " + message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
