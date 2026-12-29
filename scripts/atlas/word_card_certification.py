"""Exact-artifact certification at word-card acceptance and export boundaries.

Only the repository review ledger grants approval. A run reads that authority
once, hashes each dependency once, and discards its cache on exit. Reimports and
cached packages therefore consult current withdrawals and snapshot bindings.
"""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cached_property
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match
from lu_machinery.common.jsonl import jsonl_lines
from lu_machinery.common.repo_root import machinery_path, machinery_root, resolve_path
from lu_machinery.common.scratch import ensure_scratch_root
from lu_machinery.common.task_log_io import read_task_log_bytes

from scripts.atlas import word_card_golden_set as gold

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REVIEW_EVIDENCE_PATH = PROJECT_ROOT / "docs/atlas/word-cards/review-evidence-ledger.json"
PERMISSIONS_REGISTER_PATH = PROJECT_ROOT / "docs/sources/permissions-register.yaml"
SCHEMA_PATH = PROJECT_ROOT / "schemas/word-card-v1.schema.json"
# The pilot and universe v1 retain their original fingerprint contract.
IMPLEMENTATION_PATHS = (
    *sorted(PROJECT_ROOT.glob("scripts/atlas/*.py")),
    *sorted(PROJECT_ROOT.glob("scripts/review/**/*.py")),
    machinery_path('dispatcher/providers/agy.py'),
    machinery_path('dispatcher/types.py'),
    machinery_path('agent_runtime/adapters/agy.py'),
    PROJECT_ROOT / "scripts/audit/generate_practice_deck.py",
    PROJECT_ROOT / "scripts/lexicon/teacher_deck_shard.py",
    PROJECT_ROOT / "scripts/practice/densify_paradigm_from_lexemes.py",
    PROJECT_ROOT / "scripts/lexicon/runner/ulif_dictua_parse.py",
    PROJECT_ROOT / "scripts/lexicon/source_attribution.py",
    PROJECT_ROOT / "scripts/lexicon/ulif_raw_cache.py",
    PROJECT_ROOT / "scripts/lexicon/lemma_normalization.py",
    PROJECT_ROOT / "scripts/wiki/sources_db.py",
    PROJECT_ROOT / "scripts/lexicon/manifest_io.py",
    PROJECT_ROOT / "scripts/lexicon/publish_manifest.py",
    PROJECT_ROOT / "scripts/lexicon/export_open_dataset.py",
    PROJECT_ROOT / "scripts/open_dataset/publish.py",
    PROJECT_ROOT / "scripts/open_dataset/russification.py",
    PROJECT_ROOT / "scripts/open_dataset/hydrate.py",
    PROJECT_ROOT / "scripts/config/vesum_source.lock.json",
    PROJECT_ROOT / "scripts/projects/open_model_data/source_completeness_manifest.py",
    PROJECT_ROOT / "scripts/projects/open_model_data/word_cards/dataset_projection.py",
)
RULE_PATHS = (
    *sorted(PROJECT_ROOT.glob("schemas/word-card-*.schema.json")),
    PROJECT_ROOT / "docs/atlas/word-cards/schema.md",
    PROJECT_ROOT / "docs/atlas/word-cards/identity.md",
    PROJECT_ROOT / "docs/atlas/word-cards/export-invariants.md",
    PROJECT_ROOT / "docs/atlas/word-cards/acceptance-export-path-census.json",
    PROJECT_ROOT / "docs/atlas/word-cards/golden-set-spec.md",
    PROJECT_ROOT / "docs/atlas/word-cards/certification-spec.md",
    PROJECT_ROOT / "agents_extensions/shared/rules/ukrainian-linguistics.md",
    PROJECT_ROOT / "agents_extensions/shared/rules/mcp-sources-and-dictionaries.md",
    PROJECT_ROOT / "registry/atlas/source-completeness/manifest-contract.md",
    PROJECT_ROOT / "docs/sources/permissions-register.yaml",
    machinery_path('config/model_catalog.yaml'),
)
REPLAY_RUNTIME_LOCKS = (
    PROJECT_ROOT / ".python-version",
    PROJECT_ROOT / "uv.lock",
    PROJECT_ROOT / "scripts/config/vesum_source.lock.json",
)
RANGE_BUILD_VERSION = "word-card-range.v1"
RANGE_SPEC_VERSION = "word-card-certification-spec.v3"
RANGE_RECEIPT_VERSION = "word-card-certification-receipt.v3"
RANGE_BUILD_ID = {"type": "string", "pattern": r"^word-card-range\.v1@sha256:[0-9a-f]{64}$"}
# The A1 selection build (`word_card_assembly.A1_ASSEMBLER_VERSION`), certified as one batch.
SELECTION_BUILD_VERSION = "a1-selection-assembly.v2"
SELECTION_SPEC_VERSION = "word-card-certification-spec.v4"
SELECTION_RECEIPT_VERSION = "word-card-certification-receipt.v4"
SELECTION_BUILD_ID = {"type": "string", "pattern": r"^a1-selection-assembly\.v2@sha256:[0-9a-f]{64}$"}
BATCH_RECEIPTS = {RANGE_BUILD_VERSION: RANGE_RECEIPT_VERSION, SELECTION_BUILD_VERSION: SELECTION_RECEIPT_VERSION}


def _replay_import_paths() -> list[str]:
    """Run only in the clean probe interpreter."""
    # These are entry points, including lazy replay and acceptance imports.
    # The interpreter discovers the dependencies of each entry point.
    from lu_machinery.agent_runtime.adapters import agy as agy_adapter  # noqa: F401
    from lu_machinery.dispatcher import checks  # noqa: F401  # Lazy AGY identity validator.
    from lu_machinery.dispatcher.providers import agy as agy_provider  # noqa: F401
    from lu_machinery.review import record_cf_verdict  # noqa: F401

    # The A1 selection replay (version 4) loads the last six lazily: word_card_assembly's A1 identity, stress,
    # sense and example code, verify_a1 and the GRAC reader. a1_selection imports the slice6 reader chain.
    from scripts.atlas import (  # noqa: F401
        a1_card_examples,
        a1_card_projection,
        a1_selection,
        word_card_assembly,
        word_card_assertion_check,
        word_card_human_audit,
        word_card_universe,
        word_card_verify,
    )
    from scripts.projects.open_model_data.word_cards import dataset_projection  # noqa: F401
    from scripts.rag import source_query, word_identity  # noqa: F401
    from scripts.review.receipts import outcomes  # noqa: F401

    package_root = machinery_root()
    runtime_root = Path(sys.prefix).resolve()
    paths = set()
    for module in tuple(sys.modules.values()):
        origin = getattr(module, "__file__", None)
        if origin is not None:
            path = Path(origin).resolve()
            if path.is_relative_to(package_root) or (
                path.is_relative_to(PROJECT_ROOT) and not path.is_relative_to(runtime_root)
            ):
                paths.add(str(path))
    return sorted(paths)


def replay_implementation_paths() -> tuple[Path, ...]:
    """Measure file-backed replay imports without inheriting the caller's imports."""
    probe = """
import json
import sys
sys.path.insert(0, sys.argv[1])
from scripts.atlas.word_card_certification import _replay_import_paths
print(json.dumps(_replay_import_paths()))
"""
    try:
        output = subprocess.run(
            [Path(sys.prefix) / "bin/python", "-I", "-B", "-c", probe, str(PROJECT_ROOT)],
            check=True, capture_output=True, text=True, timeout=30,
        ).stdout
        paths = json.loads(output)
        if not isinstance(paths, list) or not paths or any(
            not isinstance(path, str) or not Path(path).is_absolute() for path in paths
        ):
            raise ValueError("Invalid replay import paths")
        return tuple(Path(path) for path in paths)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        raise UncertifiedCardRefusal("Could not measure the replay import closure") from exc


class UncertifiedCardRefusal(ValueError):
    """No acceptance or export output may be written after this refusal."""


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


class CertificationAuthority:
    """Authority snapshot and dependency hashes for one acceptance/export run."""

    def __init__(self) -> None:
        self.hashes: dict[Path, str] = {}
        self.snapshots: dict[tuple[str, str], str] = {}
        self.json_values: dict[Path, Any] = {}
        self.certifications: dict[tuple[Path, str, str], dict] = {}
        self.ledger = gold.decode(REVIEW_EVIDENCE_PATH.read_bytes())
        if not isinstance(self.ledger, dict) or self.ledger.get("schema_version") != "word-card-review-evidence.v1":
            raise UncertifiedCardRefusal("unsupported review evidence ledger")
        reviews = self.ledger["approved_reviews"]
        if not isinstance(reviews, list):
            raise UncertifiedCardRefusal("approved_reviews must be a list")
        self.reviews = {r["card_id"]: r for r in reviews}
        if len(self.reviews) != len(reviews):
            raise UncertifiedCardRefusal("duplicate card review evidence")
        self.batches = self.ledger.get("approved_batches", {})
        gold.validate(self.batches, BATCH_APPROVALS, "batch review evidence")
        self.validator = Draft202012Validator(json.loads(SCHEMA_PATH.read_bytes()))
        self.rules = self.fingerprint(RULE_PATHS)
        self.register = self.file_hash(PERMISSIONS_REGISTER_PATH)

    @cached_property
    def implementation(self) -> str:
        return self.fingerprint(IMPLEMENTATION_PATHS)

    @cached_property
    def replay_implementation(self) -> str:
        return self.fingerprint((*replay_implementation_paths(), *REPLAY_RUNTIME_LOCKS))

    def file_hash(self, path: Path) -> str:
        if path not in self.hashes:
            with path.open("rb") as source:
                self.hashes[path] = hashlib.file_digest(source, "sha256").hexdigest()
        return self.hashes[path]

    def fingerprint(self, paths: tuple[Path, ...]) -> str:
        package_root = machinery_root()
        hashes = {}
        for path in paths:
            if path.is_relative_to(package_root):
                key = Path("lu_machinery") / path.relative_to(package_root)
            else:
                key = path.relative_to(PROJECT_ROOT)
            hashes[key.as_posix()] = self.file_hash(path)
        return digest(hashes)

    def snapshot(self, category: str, name: str) -> str:
        if (category, name) in self.snapshots:
            return self.snapshots[category, name]
        binding = self.ledger["snapshot_bindings"][category][name]
        relative = Path(binding["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise UncertifiedCardRefusal("snapshot authority must be repository relative")
        path = (PROJECT_ROOT / relative).resolve()
        if not path.is_relative_to(PROJECT_ROOT.resolve()):
            raise UncertifiedCardRefusal("snapshot authority must be repository relative")
        # A lock may name a canonical data digest instead of being the data.
        # Its bytes are still bound by the review's implementation fingerprint.
        if "json_keys" in binding or binding.get("canonical_json") is True:
            if path not in self.json_values:
                self.json_values[path] = json.loads(path.read_bytes())
            value = self.json_values[path]
            for key in binding.get("json_keys", []):
                value = value[key]
            self.snapshots[category, name] = digest(value) if binding.get("canonical_json") is True else value
        else:
            self.snapshots[category, name] = self.file_hash(path)
        return self.snapshots[category, name]


_AUTHORITY: ContextVar[dict[str, CertificationAuthority] | None] = ContextVar("word_card_authority", default=None)


@contextmanager
def certification_run() -> Iterator[None]:
    """Reuse authority within this run, never across separately invoked runs."""
    current = _AUTHORITY.get()
    token = _AUTHORITY.set(current if current is not None else {})
    try:
        yield
    finally:
        _AUTHORITY.reset(token)


def _current_authority() -> CertificationAuthority:
    state = _AUTHORITY.get()
    if state is None:
        return CertificationAuthority()
    if "authority" not in state:
        state["authority"] = CertificationAuthority()
    return state["authority"]


def _replayed_receipt(authority: CertificationAuthority, reference: Any, base: Path,
                      *, version: str | None = None) -> dict:
    gold.validate(reference, gold.REF, "mandatory certification receipt")
    key = (base, reference["path"], reference["sha256"])
    if key not in authority.certifications:
        authority.certifications[key] = verify_certification_receipt(reference, base, version=version)
    receipt = authority.certifications[key]
    if version is not None and receipt["schema_version"] != version:
        raise UncertifiedCardRefusal("unexpected certification receipt version")
    return receipt


def looks_like_card(value: Any) -> bool:
    return isinstance(value, dict) and bool(
        {"card_id", "card_kind", "build", "quality", "assertions"}.intersection(value)
    )


@certification_run()
def load_certified_card_for_export(card: Any, *, required_approval: str = "dataset") -> dict[str, Any]:
    """Return only the exact certified card, with approval for this projection.

    There are no caller-supplied approvals, snapshot overrides or draft bypasses.
    Tests redirect the authority files to temporary fixtures.
    """
    try:
        if isinstance(card, str):
            card = json.loads(card)
        if not isinstance(card, dict) or "card_id" not in card:
            raise UncertifiedCardRefusal("entry is not a certified word card")
        state = _AUTHORITY.get()
        authority = state.get("authority")
        if authority is None:
            authority = CertificationAuthority()
            state["authority"] = authority
        if not authority.validator.is_valid(card):
            raise UncertifiedCardRefusal("invalid word-card schema")
        review = card["quality"]["linguistic_review"]
        build = card["build"]
        if build["rules_version"] in BATCH_RECEIPTS:
            return _load_batch_card(card, authority, required_approval)
        evidence = authority.reviews.get(card["card_id"], {})
        if (card["state"] != "active" or card["quality"]["identity_confidence"] not in {"high", "medium"}
                or not isinstance(review.get("record"), str) or not review["record"].strip()
                or not isinstance(review.get("lane"), str) or not review["lane"].strip()
                or review["status"] != "reviewed" or required_approval not in review.get("approved_for", [])
                or evidence.get("status") != "active"
                or not isinstance(evidence.get("approved_for"), list)
                or required_approval not in evidence.get("approved_for", [])
                or evidence.get("record") != review.get("record")
                or evidence.get("lane") != review.get("lane")):
            raise UncertifiedCardRefusal("missing, withdrawn or inapplicable certification")
        if (build["rules_version"] != "rules-v1"
                or build["card_version"] != "cv_" + digest({k: v for k, v in card.items() if k != "build"})[:24]
                or evidence.get("card_version") != build["card_version"]
                or evidence.get("build_sha256") != digest(build)
                or evidence.get("implementation_sha256") != authority.implementation
                or evidence.get("rules_sha256") != authority.rules):
            raise UncertifiedCardRefusal("certification does not match artifact, implementation or rules")
        inputs = build["inputs"]
        for category in ("S", "V", "I", "O"):
            if not isinstance(inputs.get(category), dict) or not inputs[category]:
                raise UncertifiedCardRefusal("missing source or removal snapshot")
            for name, snapshot in inputs[category].items():
                if snapshot["content_sha256"] != authority.snapshot(category, name):
                    raise UncertifiedCardRefusal("source or removal snapshot changed")
        if ("vesum" not in inputs["V"] or "overlay" not in inputs["O"]
                or "suppressions" not in inputs["O"]
                or inputs["R"]["rules"]["version"] != build["rules_version"]
                or inputs["R"]["normaliser"]["version"] != "norm-v1"
                or inputs["R"]["register"]["content_sha256"] != authority.register):
            raise UncertifiedCardRefusal("missing or stale rules, permissions or suppression binding")
        receipt = _replayed_receipt(authority, evidence.get("certification_receipt"), REVIEW_EVIDENCE_PATH.parent)
        if receipt["cards"].get(card["card_id"]) != digest(card):
            raise UncertifiedCardRefusal("card is outside exact-artifact certification")
        return card
    except UncertifiedCardRefusal:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise UncertifiedCardRefusal("missing or invalid certification authority") from exc


def _load_batch_card(card: dict, authority: CertificationAuthority, required_approval: str) -> dict:
    """A range (v3) or A1 selection (v4) card needs its build's active batch entry and replayed receipt."""
    build = card["build"]
    kind = "range" if build["rules_version"] == RANGE_BUILD_VERSION else "selection"
    approval = authority.batches.get(build["build_id"], {})
    if (card["state"] != "active" or card["quality"]["identity_confidence"] not in {"high", "medium"}
            or approval.get("status") != "active" or required_approval not in approval["approved_for"]
            or approval["certification_receipt"] is None):
        raise UncertifiedCardRefusal(f"missing, withdrawn or inapplicable {kind} approval")
    receipt = _replayed_receipt(authority, approval["certification_receipt"], REVIEW_EVIDENCE_PATH.parent,
                                version=BATCH_RECEIPTS[build["rules_version"]])
    if receipt["build_id"] != build["build_id"] or receipt["cards"].get(card["card_id"]) != digest(card):
        raise UncertifiedCardRefusal(f"card is outside exact {kind} certification")
    return card


@certification_run()
def certified_inventory(manifest: Any, *, required_approval: str = "dataset") -> list[dict[str, Any]]:
    """Check both inventories, including mixed legacy/card manifests, before writes."""
    if not isinstance(manifest, dict):
        raise UncertifiedCardRefusal("invalid card inventory")
    if set(manifest) - {"cards", "entries", "version", "generated_at", "manifest_fingerprint"}:
        raise UncertifiedCardRefusal("unreviewed fields outside card inventory")
    for key in ("version", "generated_at"):
        if key in manifest and not isinstance(manifest[key], str):
            raise UncertifiedCardRefusal("invalid card inventory metadata")
    if "manifest_fingerprint" in manifest:
        fingerprint = manifest["manifest_fingerprint"]
        if (not isinstance(fingerprint, dict) or set(fingerprint) != {"schema_version", "fingerprint"}
                or type(fingerprint["schema_version"]) is not int or not isinstance(fingerprint["fingerprint"], str)):
            raise UncertifiedCardRefusal("invalid card inventory fingerprint")
    cards = []
    for key in ("cards", "entries"):
        if key in manifest:
            if not isinstance(manifest[key], list):
                raise UncertifiedCardRefusal("invalid card inventory")
            cards.extend(manifest[key])
    if not cards:
        raise UncertifiedCardRefusal("empty certified inventory")
    for card in cards:
        load_certified_card_for_export(card, required_approval=required_approval)
    if len({card["card_id"] for card in cards}) != len(cards):
        raise UncertifiedCardRefusal("duplicate certified card")
    return cards


def card_entry_type(card: dict[str, Any]) -> str:
    """Map schema card kinds to the existing Atlas article classification."""
    return {"lexeme": "lemma", "mwe": "multiword_term", "proper_name": "proper_name"}[card["card_kind"]]


def card_head(card: dict[str, Any]) -> str:
    return card["key_at_creation"]["spelling"]


def card_field(card: dict[str, Any], name: str) -> str | None:
    selected = card.get("fields", {}).get(name, {}).get("selected")
    for assertion in card.get("assertions", []):
        if assertion.get("assertion_id") == selected and assertion.get("status") == "active":
            value = assertion.get("value")
            return value.strip() or None if isinstance(value, str) else None
    return None


def guard_card_inventory(manifest: dict[str, Any], *, required_approval: str = "site") -> None:
    """Legacy evidence stays evidence; a card inventory must pass certification."""
    entries = manifest.get("entries", [])
    if ("cards" in manifest or manifest.get("certified") is True
            or (isinstance(entries, list) and any(looks_like_card(entry) for entry in entries))):
        certified_inventory(manifest, required_approval=required_approval)


# Phase 5 consumes independent evidence. It never appoints evaluators or creates gold.
FACETS = ("identity", "sense_binding", "stress", "source_fidelity", "citation_validity", "abstention")
CONTROL_FACETS = {"wrong-homonym": "identity", "wrong-stress": "stress",
                  "unsupported-definition": "source_fidelity"}
FROZEN = gold.obj({"implementation_sha256": gold.SHA, "rules_sha256": gold.SHA,
                   "inputs_sha256": gold.SHA})
NULLABLE_REF = {"anyOf": [gold.REF, {"type": "null"}]}
REMOVAL_SNAPSHOTS = {"anyOf": [gold.obj({"overlay": gold.SHA, "suppressions": gold.SHA}), {"type": "null"}]}
PROJECTIONS = gold.obj({facet: gold.obj({"gold_field": gold.TEXT, "card_pointer": gold.TEXT}) for facet in FACETS})
CERTIFICATION_SPEC = gold.obj({
    "schema_version": {"const": "word-card-certification-spec.v1"},
    "gold_spec": gold.REF, "gold_seal": gold.REF, "isolation": gold.REF,
    "complete_data_receipt": gold.REF, "mechanics_receipt": gold.REF,
    "frozen": FROZEN, "author": gold.ACTOR,
    "evaluators": gold.array(gold.ADJUDICATOR, 2),
    "projections": PROJECTIONS,
    "cases": gold.array(gold.obj({"case_id": gold.TEXT, "card": gold.REF})),
    "controls": gold.array(gold.obj({"control_id": gold.TEXT, "case_id": gold.TEXT,
                                    "class": {"enum": list(CONTROL_FACETS)}, "card": gold.REF}), 3),
})
RANGE_PREREQUISITES = ("original50_receipt", "complete_data_receipt", "mechanics_receipt", "human_audit")
SELECTION_PREREQUISITES = ("heldout_receipt", "complete_data_receipt", "mechanics_receipt", "full_review_receipt",
                           "human_audit")
AUDIT_SELECTION = {"anyOf": [
    {"type": "null"}, gold.obj({"frozen_at": gold.TEXT, "seed": gold.TEXT, "seed_issued_at": gold.TEXT}),
]}
# Version 4: the steward's seed for the owner's spot check, issued after the freeze and both automated reviews.
# The seed record names the pinned full-review receipt digest: a seed cannot commit to a receipt pinned later.
OWNER_SELECTION = {"anyOf": [
    {"type": "null"}, gold.obj({"frozen_at": gold.TEXT, "seed": gold.TEXT, "seed_issued_at": gold.TEXT,
                                "sample_size": {"type": "integer", "minimum": 30}, "full_review_sha256": gold.SHA}),
]}
RANGE_SPEC = gold.obj({
    "schema_version": {"const": RANGE_SPEC_VERSION},
    "batch": gold.ACTOR_ID, "frozen": FROZEN, "author": gold.ACTOR,
    "range": gold.obj({name: gold.REF for name in ("selection", "registry", "sources", "suppressions")}),
    "assembly_sha256": gold.SHA,
    "removal_snapshots": REMOVAL_SNAPSHOTS,
    "audit_selection": AUDIT_SELECTION,
    **dict.fromkeys(RANGE_PREREQUISITES, NULLABLE_REF),
})
SELECTION_SPEC = gold.obj({
    "schema_version": {"const": SELECTION_SPEC_VERSION},
    "batch": gold.ACTOR_ID, "frozen": FROZEN, "author": gold.ACTOR,
    # Exact bytes passed to word_card_assembly.load_inputs and build.
    "selection": gold.obj({name: gold.REF for name in ("selection", "registry", "judgments", "suppressions")}),
    # Host-only stores opened read-only; the build ID binds every consumed read, not their file bytes.
    "stores": gold.obj({name: gold.TEXT for name in ("sources", "vesum", "grac")}),
    "build_id": SELECTION_BUILD_ID, "assembly_sha256": gold.SHA,
    "heldout_selection": gold.REF, "heldout_input": gold.REF,
    "removal_snapshots": REMOVAL_SNAPSHOTS,
    "audit_selection": OWNER_SELECTION,
    **dict.fromkeys(SELECTION_PREREQUISITES, NULLABLE_REF),
})
RANGE_AUDIT = gold.obj({
    "packet_sha256": gold.SHA,
    "reviewer_record": gold.TEXT,
    "decisions": gold.array(gold.obj({
        "card_id": gold.TEXT, "verdict": {"enum": ["accept", "reject"]},
        "field": {"type": ["string", "null"]}, "reason": gold.TEXT,
    })),
})
MECHANICS = gold.obj({
    "schema_version": {"const": "word-card-mechanics-acceptance.v1"},
    "status": {"const": "MECHANICS_ACCEPTED"}, "frozen": FROZEN,
    "cards_sha256": gold.SHA, "accepted_by": gold.ACTOR,
    "evidence": gold.array(gold.REF),
})
TASK_ACTOR = gold.obj({"task_id": gold.TEXT, "run_nonce": {"type": "string", "pattern": "^[0-9a-f]{32}$"},
                       "model": gold.TEXT, "family": gold.TEXT})
OFFSET = {"type": "integer", "minimum": 0}
SPAN = {"type": "array", "items": OFFSET, "minItems": 2, "maxItems": 2}
FREEZER = gold.obj({"identity": gold.TEXT, "model": gold.TEXT, "record": gold.REF, "model_record": gold.REF,
    "identity_span": SPAN, "model_span": SPAN, "model_identity_span": SPAN,
    "task": {"anyOf": [TASK_ACTOR, {"type": "null"}]}})
NATIVE50 = gold.obj({
    "schema_version": {"const": "a1-original50-inspection.v1"}, "frozen": FROZEN,
    "selection_sha256": gold.SHA, "input_sha256": gold.SHA, "scope_sha256": gold.SHA,
    "authors": gold.array(TASK_ACTOR), "freezer": FREEZER, "producer": TASK_ACTOR,
    "transcript": gold.REF, "result": gold.REF,
})
# What the dispatched freezer task returns (R4): the held-out draw it made for this exact freeze.
HELDOUT_FREEZE = gold.obj({"schema_version": {"const": "a1-heldout-freeze.v1"}, "frozen": FROZEN,
                           "heldout_selection_sha256": gold.SHA, "heldout_input_sha256": gold.SHA})
NATIVE_CALL = gold.obj({"conversation_id": gold.TEXT, "step_index": OFFSET, "quote": gold.TEXT, "span": SPAN})
NATIVE_SCORE = gold.obj({"verdict": {"const": "pass"}, "reason": gold.TEXT,
    "findings": {"type": "array", "maxItems": 0}, "calls": gold.array(NATIVE_CALL)})
NATIVE_JUDGMENTS = gold.obj({"schema_version": {"const": "a1-original50-judgments.v1"},
    "scope_sha256": gold.SHA, "items": gold.array(gold.obj({"card_id": gold.TEXT,
        "card_version": gold.TEXT, "meaning": NATIVE_SCORE, "stress": NATIVE_SCORE}), 50)})
CODE_FIRST_DATA = gold.obj({"schema_version": {"const": "a1-complete-data-replay.v1"},
    "inputs": gold.obj(dict.fromkeys(gold.INPUT_NAMES, gold.REF)), "universe_count": gold.COUNT,
    "candidate_entry_count": gold.COUNT, "roles": gold.obj({"assembler": gold.ACTOR})})
# Version 4 complete data covers only the A1 selection words (#13639 R6); ranges keep the whole vocabulary.
A1_DATA = gold.obj({"schema_version": {"const": "a1-selection-complete-data-replay.v1"},
    "inputs": gold.obj(dict.fromkeys(gold.A1_INPUT_NAMES, gold.REF)), "universe_count": gold.COUNT,
    "roles": gold.obj({"assembler": gold.ACTOR})})
# Held-out producers and review seats: transcript reader -> families it may attest. Only the AGY reader exists.
# Sol through Codex (#13639 R2) stays refused until a real retained Codex review log proves parity (#13652).
PRODUCER_ROUTES = {"agy": frozenset({"google"})}
UNPROVEN_PRODUCER_ROUTES = frozenset({"codex", "claude"})
# A full-review stress check cites the stress oracle and a dictionary record with stress (R5).
STRESS_ORACLE, STRESS_RECORDS = "verify_stress", frozenset({"query_ulif_records", "query_sum20"})
# The automated full review (#13639 R5): two seats, each a set of finished chunk tasks over the whole population.
REVIEW_CHECK = gold.obj({"field": gold.TEXT, "calls": gold.array(NATIVE_CALL)})
REVIEW_JUDGMENTS = gold.obj({"schema_version": {"const": "a1-full-review-judgments.v1"},
    "population_sha256": gold.SHA, "items": gold.array(gold.obj({
        "card_id": gold.TEXT, "card_version": gold.TEXT, "verdict": {"enum": ["accept", "reject"]},
        "field": {"type": ["string", "null"]}, "reason": gold.TEXT, "checks": gold.array(REVIEW_CHECK)}))})
FULL_REVIEW = gold.obj({
    "schema_version": {"const": "a1-full-review.v1"}, "frozen": FROZEN, "population_sha256": gold.SHA,
    "seats": {**gold.array(gold.obj({"family": gold.ACTOR_ID, "chunks": gold.array(gold.obj({
        "producer": TASK_ACTOR, "transcript": gold.REF, "result": gold.REF}))}), 2), "maxItems": 2},
})


def _batch_approval(prerequisites: dict) -> dict:
    return gold.obj({
        "status": {"enum": ["active", "withdrawn"]},
        "record": gold.TEXT, "lane": gold.TEXT,
        "approved_for": gold.array({"enum": ["site", "dataset"]}, 0),
        "certification_receipt": NULLABLE_REF,
        "prerequisites": gold.obj({"frozen": FROZEN, **prerequisites}),
    })


# One closed entry schema per build-ID kind; any other key refuses the whole ledger.
BATCH_APPROVALS = {
    "type": "object",
    "additionalProperties": False,
    "patternProperties": {
        RANGE_BUILD_ID["pattern"]: _batch_approval(dict.fromkeys(RANGE_PREREQUISITES, NULLABLE_REF)),
        SELECTION_BUILD_ID["pattern"]: _batch_approval({
            **dict.fromkeys(SELECTION_PREREQUISITES, NULLABLE_REF),
            # The held-out inspection's authors and freezer, admitted with the other prerequisites. The authors are
            # the steward's reconciliation of every task that supplied a lexical decision to the build (R1).
            "heldout_authors": {"anyOf": [gold.array(TASK_ACTOR), {"type": "null"}]},
            "heldout_freezer": {"anyOf": [FREEZER, {"type": "null"}]},
            # Every family that wrote builder code (R3); no mechanics acceptor may come from one of them.
            "builder_authors": {"anyOf": [gold.array(gold.ACTOR), {"type": "null"}]},
            # The steward who admits this entry; it holds no other role in the batch (R4).
            "steward": gold.ACTOR,
        }),
    },
}


def _native50_scope(inspection: dict, packet: dict, spec: dict) -> str:
    gold.validate(inspection, NATIVE50, "native original50 inspection")
    gold.require(spec["heldout_selection"]["sha256"] == inspection["selection_sha256"]
                 and spec["heldout_input"]["sha256"] == inspection["input_sha256"],
                 "original50_selection_or_input_changed")
    scope = digest({"frozen": spec["frozen"], "heldout": packet["heldout"]})
    gold.require(len(packet["heldout"]) == 50 and inspection["frozen"] == spec["frozen"]
                 and inspection["scope_sha256"] == scope
                 and all(r["current_version_matches"] and not any(a["missing"] for a in r["assertions"])
                         for r in packet["heldout"]), "original50_membership_version_or_source_changed")
    return scope


def _native_task(actor: dict, task_root: Path, *, qualified_reviewer: bool = False) -> tuple[dict, str]:
    from lu_machinery.review import record_cf_verdict as reviews

    task, reply = reviews._task(actor["task_id"], task_root)
    gold.require(task.get("run_nonce") == actor["run_nonce"] and bool(task.get("result_sha256"))
                 and task.get("repository") == "learn-ukrainian/learn-ukrainian.github.io"
                 and task.get("resolved_model_known") is True and task.get("returncode") == 0
                 and task.get("error") is None,
                 "original50_task_identity_mismatch")
    model = task["resolved_model"]
    if qualified_reviewer:
        model, family = reviews.reviewer_identity({**task, "model": model})
    else:
        family = reviews._author_model_family(task["agent"], model)
        gold.require(family not in reviews.UNRESOLVED_AUTHOR_FAMILIES, "original50_actor_model_unknown")
    gold.require((model, family) == (actor["model"], actor["family"]), "original50_actor_model_mismatch")
    return task, reply


def _native50_freezer(freezer: dict, authors: list[dict], producer: dict, base: Path) -> None:
    from lu_machinery.review.record_cf_verdict import UNRESOLVED_AUTHOR_FAMILIES, resolve_family

    gold.require(resolve_family(freezer["model"]) not in UNRESOLVED_AUTHOR_FAMILIES,
                 "original50_freezer_model_unknown")
    freeze_record = gold.reference(freezer["record"], base).decode("utf-8")
    model_record = gold.reference(freezer["model_record"], base).decode("utf-8")
    for field, record, span in (("identity", freeze_record, "identity_span"),
                               ("identity", model_record, "model_identity_span"),
                               ("model", model_record, "model_span")):
        start, end = freezer[span]
        gold.require(0 <= start < end <= len(record) and record[start:end] == freezer[field],
                     "original50_freezer_identity_untraceable")
    gold.require(freezer["identity"].removeprefix("session:") not in
                 {a["task_id"].removeprefix("session:") for a in [*authors, producer]},
                 "original50_freezer_not_independent")


def _native50_sources(score: dict, facet: str, lemma: str, calls: dict, code: str = "original50") -> None:
    from lu_machinery.agent_runtime.adapters.agy import _SAVED_OUTPUT_POINTER_RE

    from scripts.review.receipts.outcomes import classify_outcome

    gold.require(bool(score["reason"].strip()) and bool(score["calls"]), code + "_per_card_sources_missing")
    for reference in score["calls"]:
        call = calls.get((reference["conversation_id"], reference["step_index"]), {})
        parameters = call.get("parameters", {})
        tool = parameters.get("ToolName")
        allowed = {"query_sum20", "query_ulif_records", "search_slovnyk_me"}
        if facet == "stress":
            allowed.add("verify_stress")
        arguments = parameters.get("Arguments")
        arguments = json.loads(arguments) if isinstance(arguments, str) else arguments
        body = call.get("output")
        subjects = [arguments.get(k) for k in ("word", "lemma", "query")] if isinstance(arguments, dict) else []
        words = arguments.get("words") if isinstance(arguments, dict) else None
        subjects.extend(words if isinstance(words, list) else [words])
        gold.require(tool in allowed and isinstance(arguments, dict)
                     and lemma in subjects
                     and isinstance(body, str) and bool(body.strip()) and not call.get("output_missing")
                     and _SAVED_OUTPUT_POINTER_RE.search(body) is None,
                     code + "_per_card_sources_missing")
        outcome = classify_outcome(tool, "ok", body, arguments=arguments)
        start, end = reference["span"]
        gold.require(outcome["status"] == "hits_found" and outcome["hits"] > 0
                     and 0 <= start < end <= len(body) and body[start:end] == reference["quote"],
                     code + "_source_quote_unsupported")


def _outside_authors(actor: dict, authors: list[dict]) -> bool:
    """The one author-set rule for held-out producers and review seats (R1, R2, R5).

    An actor qualifies only from a family that supplied none of the build's lexical decisions, and never as one
    of the listed author tasks. `actor` and `authors` carry `family` and, where known, `task_id`.
    """
    return (actor["family"] not in {a["family"] for a in authors}
            and actor.get("task_id") not in {a["task_id"] for a in authors})


def _producer_evidence(producer: dict, transcript_ref: dict, result_ref: dict, base: Path, task_root: Path,
                       authors: list[dict], code: str) -> tuple[bytes, dict, dict]:
    """Replay one finished qualified Ukrainian review task: custody, route, transcript, result and Sources calls.

    Shared by the held-out inspection and every full-review chunk. The task's family must be outside every author
    family (R1, R2). Returns the result bytes, the completed Sources calls keyed by AGY conversation and step, and
    the task record.
    """
    from lu_machinery.dispatcher.providers import agy
    from lu_machinery.review import record_cf_verdict as reviews

    task, reply = _native_task(producer, task_root, qualified_reviewer=True)
    agent = task.get("agent")
    gold.require(agent not in UNPROVEN_PRODUCER_ROUTES, code + "_producer_route_unproven")
    gold.require(agent == "agy" and producer["family"] in PRODUCER_ROUTES.get(agent, ())
                 and _outside_authors(producer, authors)
                 and reviews.is_ukrainian_review(task)
                 and task.get("resolved_model_known") is True
                 and task.get("resolved_model_source") == agy.MODEL_SOURCE
                 and task.get("resolved_model") == producer["model"], code + "_untrusted_producer")
    relative = Path("logs") / (producer["task_id"] + ".stdout.log")
    log = task_root / relative
    try:
        runner, _ = read_task_log_bytes(log)
    except FileNotFoundError:
        runner, _ = read_task_log_bytes(task_root / reviews.ARCHIVE_DIR_NAME / relative)
    # A receipt can pin the runner log itself, whose original path may now be gone.
    if base / transcript_ref["path"] == log:
        gold.validate(transcript_ref, gold.REF, "reference")
        gold.require(gold.sha(runner) == transcript_ref["sha256"], "Referenced evidence digest mismatch")
        transcript = runner
    else:
        transcript = gold.reference(transcript_ref, base)
        gold.require(transcript == runner, code + "_transcript_not_runner_bound")
    result = gold.reference(result_ref, base)
    gold.require(gold.sha(result) == task["result_sha256"] and gold.decode(result) == json.loads(reply),
                 code + "_result_not_task_bound")
    parsed = agy.parse(transcript.decode("utf-8"), "", 0, None)
    gold.require(not parsed.error and parsed.text == reply and parsed.resolved_model == producer["model"]
                 and agy.identity_failure(task["model"], parsed.resolved_model) is None,
                 code + "_transcript_model_or_result_mismatch")
    calls: dict[tuple, dict] = {}
    for line in jsonl_lines(transcript.decode("utf-8")):
        if not line.strip():
            continue
        event = json.loads(line)
        key = agy._completed_sources_call(event)
        if key is not None:
            gold.require(key not in calls or calls[key] == event["step_update"]["tool_info"],
                         code + "_conflicting_sources_call")
            calls[key] = event["step_update"]["tool_info"]
    gold.require(task.get("sources_mcp_call_count") == parsed.sources_mcp_call_count == len(calls),
                 code + "_sources_capture_count_mismatch")
    return result, calls, task


def _verify_native50(inspection: dict, packet: dict, spec: dict, base: Path, admission: dict) -> list[dict]:
    """Replay real task custody and per-card Sources evidence; write no authority.

    `admission` is the build's steward batch entry, which must admit this exact inspection, its authors and freezer.
    """
    scope = _native50_scope(inspection, packet, spec)
    task_root = _task_root()
    authors = inspection["authors"]
    gold.require(len({a["task_id"] for a in authors}) == len(authors), "original50_duplicate_authors")
    admitted = admission.get("prerequisites") or {}
    gold.require(admission.get("status") == "active" and bool(admission.get("record"))
                 and admitted.get("heldout_receipt") == spec["heldout_receipt"]
                 and admitted.get("heldout_authors") == authors
                 and admitted.get("heldout_freezer") == inspection["freezer"], "original50_not_steward_admitted")
    author_tasks = [_native_task(author, task_root)[0] for author in authors]
    freezer, producer = inspection["freezer"], inspection["producer"]
    _native50_freezer(freezer, authors, producer, base)
    # The freezer is a separate dispatched task, so task custody binds its run nonce (R4), and its retained
    # result is the draw: this exact freeze and both held-out pins.
    gold.require(freezer["task"] is not None, "original50_freezer_not_a_dispatched_task")
    freezer_task, draw = _native_task(freezer["task"], task_root)
    gold.require((freezer["identity"], freezer["model"]) ==
                 (freezer["task"]["task_id"], freezer["task"]["model"]), "original50_freezer_identity_mismatch")
    draw = gold.decode(draw)
    gold.validate(draw, HELDOUT_FREEZE, "held-out freeze result")
    gold.require(draw["frozen"] == spec["frozen"]
                 and draw["heldout_selection_sha256"] == spec["heldout_selection"]["sha256"]
                 and draw["heldout_input_sha256"] == spec["heldout_input"]["sha256"], "original50_freezer_draw_unbound")
    identities = {a["task_id"] for a in authors} | {producer["task_id"]}
    identities.update(t["task_identity"]["task_id"] for t in author_tasks
                      if isinstance(t.get("task_identity"), dict) and t["task_identity"].get("task_id"))
    gold.require(freezer["identity"].removeprefix("session:") not in
                 {identity.removeprefix("session:") for identity in identities}, "original50_freezer_not_independent")
    result, calls, producer_task = _producer_evidence(producer, inspection["transcript"], inspection["result"], base,
                                                      task_root, authors, "original50")
    # The draw precedes the inspection: the freezer task finished before the producer task started.
    gold.require(_task_time(freezer_task, "finished_at") < _task_time(producer_task, "started_at"),
                 "original50_freezer_after_inspection")
    judgments = gold.decode(result)
    gold.validate(judgments, NATIVE_JUDGMENTS, "native original50 judgments")
    expected = {row["card_id"]: row for row in packet["heldout"]}
    gold.require(judgments["scope_sha256"] == scope and len(judgments["items"]) == 50
                 and len({r["card_id"] for r in judgments["items"]}) == 50
                 and {r["card_id"] for r in judgments["items"]} == set(expected), "original50_judgment_denominator")
    for row in judgments["items"]:
        card = expected[row["card_id"]]
        gold.require(row["card_version"] == card["card_version"], "original50_judgment_version_changed")
        lemma = card["card"]["key_at_creation"]["spelling"]
        for facet in ("meaning", "stress"):
            _native50_sources(row[facet], facet, lemma, calls)
    return [{"id": a["task_id"], "family": a["family"]} for a in authors]


def _task_root() -> Path:
    """The dispatcher's task store, resolved the way the dispatcher resolves it, never from the checkout."""
    from lu_machinery.common.task_store_paths import tasks_dir

    return tasks_dir()


def _task_time(task: dict, field: str):
    """A dispatcher-written task timestamp (`started_at`, `finished_at`); refuses a missing or naive one."""
    from datetime import datetime

    value = task.get(field)
    if not isinstance(value, str):
        raise gold.Refusal("task_time_unknown")
    moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    gold.require(moment.tzinfo is not None, "task_time_unknown")
    return moment


def _verify_full_review(review: dict, packet: dict, spec: dict, base: Path, authors: list[dict]) -> dict:
    """Replay both automated review seats over the whole population (#13639 R5); write no authority.

    `authors` are the authenticated held-out authors: the steward's reconciliation of every lexical decision.
    Each seat is one family outside every author family, the two families differ, and every chunk is replayed
    like the held-out producer. Each seat must judge every population card exactly once, at its exact version,
    with a cited Sources check per audit field of the card and for stress. Returns each card's seat verdicts,
    whether any seat rejected, and when the last chunk task finished.
    """
    gold.validate(review, FULL_REVIEW, "full review receipt")
    gold.require(bool(authors), "full_review_authors_unbound")
    gold.require(review["frozen"] == spec["frozen"] and review["population_sha256"] == packet["population_sha256"],
                 "full_review_population_changed")
    families = [seat["family"] for seat in review["seats"]]
    gold.require(len(set(families)) == 2 and all(_outside_authors({"family": f}, authors) for f in families),
                 "full_review_seats_not_independent")
    population = {row["card_id"]: row for row in packet["judgment_cards"]}
    task_root = _task_root()
    verdicts: dict[str, list[dict]] = {card_id: [] for card_id in population}
    finished, tasks = [], set()
    for seat in review["seats"]:
        seen: set[str] = set()
        for chunk in seat["chunks"]:
            producer = chunk["producer"]
            gold.require(producer["family"] == seat["family"] and producer["task_id"] not in tasks,
                         "full_review_chunk_not_seat_bound")
            tasks.add(producer["task_id"])
            result, calls, task = _producer_evidence(producer, chunk["transcript"], chunk["result"], base, task_root,
                                                     authors, "full_review")
            finished.append(_task_time(task, "finished_at"))
            judgments = gold.decode(result)
            gold.validate(judgments, REVIEW_JUDGMENTS, "full review judgments")
            gold.require(judgments["population_sha256"] == packet["population_sha256"], "full_review_population_changed")
            for item in judgments["items"]:
                card = population.get(item["card_id"])
                if card is None or item["card_id"] in seen:
                    raise gold.Refusal("full_review_denominator")
                seen.add(item["card_id"])
                gold.require(item["card_version"] == card["card_version"], "full_review_version_changed")
                required = {*card["fields"], "stress"}
                checked = [check["field"] for check in item["checks"]]
                gold.require(len(checked) == len(set(checked)) and set(checked) == required,
                             "full_review_check_coverage")
                gold.require((item["field"] in required) if item["verdict"] == "reject"
                             else item["field"] is None, "full_review_reject_without_field")
                lemma = card["card"]["key_at_creation"]["spelling"]
                for check in item["checks"]:
                    _native50_sources({"reason": item["reason"], "calls": check["calls"]},
                                      "stress" if check["field"] == "stress" else "meaning", lemma, calls,
                                      "full_review")
                    if check["field"] == "stress":
                        tools = {calls[(c["conversation_id"], c["step_index"])]["parameters"]["ToolName"]
                                 for c in check["calls"]}
                        gold.require(STRESS_ORACLE in tools and bool(tools & STRESS_RECORDS),
                                     "full_review_stress_evidence_missing")
                verdicts[item["card_id"]].append({"family": seat["family"], "verdict": item["verdict"],
                                                  "field": item["field"], "reason": item["reason"]})
        gold.require(seen == set(population), "full_review_denominator")
    return {"verdicts": verdicts, "rejected": any(row["verdict"] == "reject" for rows in verdicts.values()
                                                  for row in rows),
            "finished_at": max(finished).isoformat()}

FINDING = gold.obj({"code": {"enum": ["invented_ukrainian", "wrong_identity", "material"]},
                    "owner": gold.TEXT, "dependency": gold.TEXT, "evidence": gold.REF})
SCORE = gold.obj({"facet": {"enum": list(FACETS)}, "verdict": {"enum": ["pass", "fail"]},
                  "reason": gold.TEXT, "source_claims_sha256": gold.SHA,
                  "findings": gold.array(FINDING, 0)})
ASSESSMENTS = gold.obj({
    "schema_version": {"const": "word-card-language-evaluation.v1"},
    "spec_sha256": gold.SHA,
    "reports": gold.array(gold.obj({"evaluator_id": gold.TEXT,
                                   "items": gold.array(gold.obj({
                                       "item_id": gold.TEXT, "card_sha256": gold.SHA,
                                       "inspected_complete_card": {"const": True},
                                       "scores": gold.array(SCORE, len(FACETS)),
                                   }))}), 2),
})


def frozen_artifact(authority: CertificationAuthority, cards: list[dict]) -> dict:
    """Bind code, parser, rules, and every declared live input, without approval."""
    for card in cards:
        gold.require(authority.validator.is_valid(card), "Invalid evaluated card schema")
        gold.require(card["build"]["card_version"] ==
                     "cv_" + digest({key: value for key, value in card.items() if key != "build"})[:24],
                     "Invalid evaluated card version")
        inputs = card["build"]["inputs"]
        for category in ("S", "V", "I", "O"):
            gold.require(bool(inputs.get(category)), "Missing evaluated input snapshot")
            for name, snapshot in inputs[category].items():
                gold.require(snapshot["content_sha256"] == authority.snapshot(category, name),
                             "Evaluated source snapshot changed")
        gold.require("vesum" in inputs["V"] and {"overlay", "suppressions"} <= inputs["O"].keys(),
                     "Missing evaluated source authority")
        gold.require(inputs["R"]["register"]["content_sha256"] == authority.register
                     and inputs["R"]["rules"]["version"] == card["build"]["rules_version"] == "rules-v1"
                     and inputs["R"]["normaliser"]["version"] == "norm-v1", "Stale evaluated rules")
    return {"implementation_sha256": authority.implementation, "rules_sha256": authority.rules,
            "inputs_sha256": digest({card["card_id"]: card["build"]["inputs"] for card in cards})}


def _range_human_packet(active: list[dict], assembly: dict, sources: dict, spec: dict) -> dict:
    from scripts.atlas import word_card_human_audit as human

    decisions = [{"card_id": card["card_id"], "field": assertion["field"]}
                 for card in active for assertion in card["assertions"] if assertion["status"] == "active"]
    chosen, sampling = human.select_cards(active, decisions, **(spec["audit_selection"] or {}))
    selected = set(chosen)
    judgment_cards = []
    for card in active:
        if card["card_id"] not in selected:
            continue
        rows = []
        for assertion in card["assertions"]:
            if assertion["status"] != "active":
                continue
            # build_range already re-authenticated this precise capture, locator, and span.
            receipt = assembly["receipts"][assertion["assertion_id"]]
            rows.append({"assertion": assertion, "decision": {"extraction": "exact"}, "missing": [],
                         "receipt": receipt, "record": sources["records"][receipt["record_key"]]})
        judgment_cards.append({"card_id": card["card_id"], "card_version": card["build"]["card_version"],
                               "card": card, "assertions": rows, "evidence_sha256": digest(rows)})
    return {"schema_version": "word-card-range-human-packet.v1", "frozen": spec["frozen"],
            "batch_fingerprint": digest(spec["frozen"]), "sampling": sampling,
            "judgment_cards": judgment_cards, "unit_holds": assembly["ledger"]["holds"]}


def _check_batch_snapshots(authority: CertificationAuthority, kind: str, removals: dict | None,
                           expected: list[tuple[str, str, str]], replayed_suppressions: str) -> list[str]:
    """Hold unless every batch-qualified input and the removal snapshots match current steward authority."""
    holds = []
    if removals is None:
        holds.append("current_removal_authority_missing")
    else:
        expected = [*expected, *(("O", name, value) for name, value in removals.items())]
        if removals["suppressions"] != replayed_suppressions:
            holds.append(kind + "_did_not_apply_current_suppressions")
        # Neither assembler has an overlay input, so only a current empty overlay can be replayed.
        if removals["overlay"] != digest({"entries": []}):
            holds.append(kind + "_overlay_replay_unsupported")
    for category, name, pin in expected:
        try:
            current = authority.snapshot(category, name)
        except (OSError, ValueError, KeyError, TypeError):
            holds.append(f"current_{kind}_snapshot_authority_missing")
        else:
            if current != pin:
                holds.append(f"current_{kind}_snapshot_changed")
    return sorted(set(holds))


def _batch_admission(authority: CertificationAuthority, kind: str, build_id: str, frozen: dict,
                     prerequisites: dict, inspection_keys: tuple[str, ...] = ()) -> tuple[dict, list[str]]:
    """The build's steward batch entry and its holds. `inspection_keys` are checked by the held-out adapter."""
    admission = authority.batches.get(build_id, {})
    admitted = {key: value for key, value in (admission.get("prerequisites") or {}).items()
                if key not in inspection_keys}
    holds = []
    if admission.get("status") != "active" or admitted != {"frozen": frozen, **prerequisites}:
        holds.append(kind + "_prerequisites_not_steward_admitted")
    holds.extend("missing_" + name for name, ref in prerequisites.items() if ref is None)
    return admission, holds


def _batch_evidence(kind: str, spec: dict, base: Path, frozen: dict, cards: list[dict], packet: dict | None,
                    prerequisites: dict, *, selection: tuple[dict, str] | None = None,
                    independent_of: list[dict] | None = None) -> tuple[list[str], list[dict]]:
    """Replay complete data, mechanics and the human audit; shared by versions 3 and 4.

    Version 4 passes `selection`, the pinned A1 selection and its digest, which selects the A1-scoped complete-data
    replay (R6), and `independent_of`: the authenticated held-out authors and the steward-admitted builder authors.
    The accepting mechanics actor must differ from each in ID and family (R3); `[]` means one of the two sets is
    unbound, which holds acceptance as unbound. Returns the holds and the actors this evidence names.
    """
    holds = []
    authors = [spec["author"]]
    named = []
    complete_data, mechanics, audit = (prerequisites[name] for name in
                                       ("complete_data_receipt", "mechanics_receipt", "human_audit"))
    if complete_data is not None:
        data = gold.decode(gold.reference(complete_data, base))
        gold.validate(data, CODE_FIRST_DATA if selection is None else A1_DATA, kind + " complete-data replay")
        if selection is None:
            gold.complete_data(data, (base / complete_data["path"]).parent)
        else:
            gold.complete_data_a1(data, (base / complete_data["path"]).parent, *selection)
        authors.append(data["roles"]["assembler"])
        named.append(data["roles"]["assembler"])
    if mechanics is not None:
        evidence = gold.decode(gold.reference(mechanics, base))
        gold.validate(evidence, MECHANICS, kind + " mechanics acceptance")
        gold.require(evidence["frozen"] == frozen and evidence["cards_sha256"] == digest(cards),
                     "Mechanics binds another " + kind)
        if independent_of is not None:
            if not independent_of:
                holds.append("mechanics_independent_acceptance_unbound")
            authors.extend(independent_of)
        accepted_by = evidence["accepted_by"]
        named.append(accepted_by)
        gold.require(all(accepted_by["id"] != author["id"] and accepted_by["family"] != author["family"]
                         for author in authors),
                     f"Self-accepted {kind} mechanics")
        for ref in evidence["evidence"]:
            gold.reference(ref, (base / mechanics["path"]).parent)
    if audit is not None and packet:
        from scripts.atlas import word_card_human_audit as human

        submission = gold.decode(gold.reference(audit, base))
        gold.validate(submission, RANGE_AUDIT, kind + " human audit")
        if packet.get("owner_sample", False) is None:
            # Version 4: no seeded owner sample exists until the seed and both verified reviews do.
            holds.append("owner_sample_not_drawn")
        else:
            human.decision_records(packet, submission)
            if any(row["verdict"] == "reject" for row in submission["decisions"]):
                holds.append("MATERIAL_FINDING_HOLDS_BATCH")
    return holds, named


def _evaluate_range(spec_path: Path, spec_sha256: str, spec: dict) -> dict:
    from scripts.atlas import word_card_assembly as assembly
    from scripts.atlas import word_card_foundation as foundation

    gold.validate(spec, RANGE_SPEC, "range certification specification")
    authority = _current_authority()
    base = spec_path.parent
    range_refs = spec["range"]
    frozen = {"implementation_sha256": authority.replay_implementation, "rules_sha256": authority.rules,
              "inputs_sha256": digest({"batch": spec["batch"], "author": spec["author"],
                                       "assembly": spec["assembly_sha256"],
                                       "range": {name: ref["sha256"] for name, ref in range_refs.items()},
                                       "removal_snapshots": spec["removal_snapshots"]})}
    gold.require(frozen == spec["frozen"], "Frozen range artifact changed")
    inputs = {name: gold.decode(gold.reference(ref, base)) for name, ref in range_refs.items()}
    foundation.schema(inputs["suppressions"], "word-card-suppression-v1.schema.json")
    rebuilt = assembly.build_range(inputs["selection"], inputs["registry"], inputs["sources"],
                                   foundation.load_register(PERMISSIONS_REGISTER_PATH), inputs["suppressions"])
    gold.require(digest(rebuilt) == spec["assembly_sha256"], "Delivered range assembly changed")
    report = rebuilt["report"]
    build_id = report["build_id"]
    cards = [rebuilt["cards"][card_id] for card_id in sorted(rebuilt["cards"])]
    gold.require(all(authority.validator.is_valid(card) and card["build"]["build_id"] == build_id
                     and card["build"]["rules_version"] == RANGE_BUILD_VERSION for card in cards),
                 "Invalid range replay card")
    unit_count = len(inputs["selection"]["units"])
    unit_hold_count = len(rebuilt["ledger"]["holds"])
    gold.require(report["units_in"] == unit_count == len(cards) + unit_hold_count
                 and report["cards"] == len(cards) and report["holds"] == unit_hold_count,
                 "Range replay denominator changed")
    batch = "range:" + spec["batch"]
    holds = _check_batch_snapshots(authority, "range", spec["removal_snapshots"], [
        ("S", batch + ":capture", digest(inputs["sources"])),
        ("I", batch + ":registry", digest(inputs["registry"])),
        ("O", batch + ":selection", digest(inputs["selection"]))], digest(inputs["suppressions"]))
    active = [card for card in cards if card["state"] == "active"]
    packet = _range_human_packet(active, rebuilt, inputs["sources"], spec) if active else None
    if not packet or not packet["judgment_cards"]:
        holds.append("no_auditable_active_range_cards")
    prerequisites = {name: spec[name] for name in RANGE_PREREQUISITES}
    _, admission_holds = _batch_admission(authority, "range", build_id, frozen, prerequisites)
    holds.extend(admission_holds)
    if prerequisites["original50_receipt"] is not None:
        # The A1 anchor is a certified A1 selection (version 4) receipt; the field name is historical.
        _replayed_receipt(authority, prerequisites["original50_receipt"], base, version=SELECTION_RECEIPT_VERSION)
    holds.extend(_batch_evidence("range", spec, base, frozen, cards, packet, prerequisites)[0])
    return {"schema_version": RANGE_RECEIPT_VERSION, "status": "HELD" if holds else "CERTIFIED",
            "spec": {"path": spec_path.name, "sha256": spec_sha256}, "frozen": frozen, "build_id": build_id,
            "case_count": len(cards), "unit_count": unit_count, "unit_hold_count": unit_hold_count,
            "human_packet": packet, "holds": holds, "cards": {card["card_id"]: digest(card) for card in cards}}


# The batch-qualified snapshot names: the card `build.inputs` digests the selection builder emits.
SELECTION_BINDINGS = (("S", "consumed"), ("V", "vesum"), ("I", "identity_registry"), ("I", "sense_allocation"),
                      ("O", "selection"), ("O", "judgments"))


def _evaluate_selection(spec_path: Path, spec_sha256: str, spec: dict) -> dict:
    """Replay the A1 selection build (load_inputs, build, verify_a1) and certify it as one batch."""
    from contextlib import ExitStack

    from lu_machinery.review.record_cf_verdict import RecordError

    from scripts.atlas import word_card_assembly as assembly
    from scripts.atlas import word_card_foundation as foundation
    from scripts.atlas import word_card_human_audit as human

    gold.validate(spec, SELECTION_SPEC, "selection certification specification")
    gold.require(assembly.A1_ASSEMBLER_VERSION == SELECTION_BUILD_VERSION, "Unsupported selection assembler")
    authority = _current_authority()
    base = spec_path.parent
    refs = spec["selection"]
    frozen = {"implementation_sha256": authority.replay_implementation, "rules_sha256": authority.rules,
              "inputs_sha256": digest({"batch": spec["batch"], "author": spec["author"], "build_id": spec["build_id"],
                                       "assembly_sha256": spec["assembly_sha256"],
                                       "selection": {name: ref["sha256"] for name, ref in refs.items()},
                                       "removal_snapshots": spec["removal_snapshots"]})}
    gold.require(frozen == spec["frozen"], "Frozen selection artifact changed")
    pinned = {name: gold.decode(gold.reference(ref, base)) for name, ref in refs.items()}
    gold.require(isinstance(pinned["selection"], dict)
                 and pinned["selection"].get("schema_version") == assembly.A1_SELECTION_VERSION,
                 "Selection certification requires an A1 selection")
    foundation.schema(pinned["suppressions"], "word-card-suppression-v1.schema.json")
    heldout_selection, heldout_input = (gold.decode(gold.reference(spec[name], base))
                                        for name in ("heldout_selection", "heldout_input"))
    stores = {name: base / path for name, path in spec["stores"].items()}
    with ExitStack() as stack:
        # The A1 path opens no atlas store and writes no scratch extract; a non-A1 manifest was refused above.
        scratch = Path(stack.enter_context(
            tempfile.TemporaryDirectory(prefix="word-card-certification-", dir=ensure_scratch_root())))
        inputs = assembly.load_inputs(base / refs["selection"]["path"], base / refs["registry"]["path"],
                                      PERMISSIONS_REGISTER_PATH, stores["sources"], stores["vesum"], None, stack,
                                      scratch, grac_db=stores["grac"], judgments_path=base / refs["judgments"]["path"])
        gold.require(inputs.a1 and inputs.manifest == pinned["selection"]
                     and inputs.judgments_sha256 == digest(pinned["judgments"]), "Selection replay read other inputs")
        result = assembly.build(inputs, pinned["suppressions"])
        gold.require(result["build_id"] == spec["build_id"], "Selection build inputs changed")
        delivered, files = assembly.output_payload(result, {})
        files.pop("report.json")  # It records observed store file digests, which a republished store may change.
        gold.require(digest({"cards": delivered, "files": files}) == spec["assembly_sha256"],
                     "Delivered selection assembly changed")
        records = pinned["selection"]["records"]
        selected = [row["card_id"] for row in records if row["status"] == "selected"]
        held = [row for row in records if row["status"] != "selected"]
        gold.require(len(set(selected)) == len(selected) and set(result["cards"]) == set(selected)
                     and all(isinstance(row.get("reason"), str) and row["reason"].strip() for row in held),
                     "Selection replay denominator changed")
        gold.require(assembly.verify_a1(inputs, result, pinned["suppressions"])["passed"] is True,
                     "Selection replay failed verify_a1")
        block = {key: value for key, value in result["block"].items() if key != "card_version"}
        cards = [result["cards"][card_id] for card_id in sorted(result["cards"])]
        gold.require(block["build_id"] == spec["build_id"] and block["rules_version"] == SELECTION_BUILD_VERSION
                     and all(authority.validator.is_valid(card) and {
                         key: value for key, value in card["build"].items() if key != "card_version"} == block
                         for card in cards)
                     and {entry["content_sha256"] for entry in block["inputs"]["S"].values()}
                     == {block["inputs"]["S"]["consumed"]["content_sha256"]}, "Invalid selection replay card")
        active = [card for card in cards if card["state"] == "active"]
        packet = human.selection_packet(inputs, active, frozen, heldout_selection, heldout_input) if active else None
    inputs_block, batch = block["inputs"], "selection:" + spec["batch"]
    holds = _check_batch_snapshots(authority, "selection", spec["removal_snapshots"], [
        (category, f"{batch}:{name}", inputs_block[category][name]["content_sha256"])
        for category, name in SELECTION_BINDINGS], inputs_block["O"]["suppressions"]["content_sha256"])
    if not packet or not packet["judgment_cards"]:
        holds.append("no_auditable_active_selection_cards")
    prerequisites = {name: spec[name] for name in SELECTION_PREREQUISITES}
    admission, admission_holds = _batch_admission(authority, "selection", spec["build_id"], frozen, prerequisites,
                                                  ("heldout_authors", "heldout_freezer", "builder_authors", "steward"))
    holds.extend(admission_holds)
    admitted = admission.get("prerequisites") or {}
    # Every identity holding a role in this batch, for the steward's independence (R4).
    roles = [spec["author"]["id"], *(actor["id"] for actor in admitted.get("builder_authors") or [])]
    inspection_authors, heldout_refusal = [], None
    if spec["heldout_receipt"] is not None:
        try:
            inspection = gold.decode(gold.reference(spec["heldout_receipt"], base))
            if packet is None:  # No active card, so no held-out rows to inspect.
                raise gold.Refusal("original50_membership_version_or_source_changed")
            inspection_authors = _verify_native50(inspection, packet, spec,
                                                  (base / spec["heldout_receipt"]["path"]).parent, admission)
            roles.extend([*(a["id"] for a in inspection_authors), inspection["producer"]["task_id"],
                          inspection["freezer"]["identity"]])
        except (OSError, ValueError, TypeError, KeyError, RecordError) as exc:
            holds.append("heldout_refused:" + type(exc).__name__)
            heldout_refusal = {"type": type(exc).__name__, "detail": str(exc)}
    review, full_review_refusal = None, None
    if spec["full_review_receipt"] is not None:
        try:
            document = gold.decode(gold.reference(spec["full_review_receipt"], base))
            if packet is None:  # No active card, so no population to review.
                raise gold.Refusal("full_review_population_changed")
            # Independence is from the authenticated held-out authors: the reconciled lexical decision authors.
            review = _verify_full_review(document, packet, spec, (base / spec["full_review_receipt"]["path"]).parent,
                                         [{"task_id": a["id"], "family": a["family"]} for a in inspection_authors])
            roles.extend(chunk["producer"]["task_id"] for seat in document["seats"] for chunk in seat["chunks"])
        except (OSError, ValueError, TypeError, KeyError, RecordError) as exc:
            holds.append("full_review_refused:" + type(exc).__name__)
            full_review_refusal = {"type": type(exc).__name__, "detail": str(exc)}
    if review is not None and review["rejected"]:
        holds.append("MATERIAL_FINDING_HOLDS_BATCH")  # Any seat reject holds the whole batch; no vote, no rerun.
    if review is not None and packet is not None and spec["audit_selection"] is not None:
        seed = dict(spec["audit_selection"])
        gold.require(seed.pop("full_review_sha256") == spec["full_review_receipt"]["sha256"],
                     "Steward seed must commit to the pinned full review")
        packet = human.owner_sample(packet, review["verdicts"], **seed, reviews_finished_at=review["finished_at"],
                                    full_review_sha256=spec["full_review_receipt"]["sha256"])
    builder_authors = admitted.get("builder_authors")
    evidence_holds, named = _batch_evidence(
        "selection", spec, base, frozen, cards, packet, prerequisites,
        selection=(pinned["selection"], refs["selection"]["sha256"]),
        independent_of=[*inspection_authors, *builder_authors] if inspection_authors and builder_authors else [])
    holds.extend(evidence_holds)
    roles.extend(actor["id"] for actor in named)
    if "steward" in admitted and admitted["steward"]["id"] in roles:
        holds.append("steward_not_independent")
    return {"schema_version": SELECTION_RECEIPT_VERSION, "status": "HELD" if holds else "CERTIFIED",
            "spec": {"path": spec_path.name, "sha256": spec_sha256}, "frozen": frozen, "build_id": spec["build_id"],
            "case_count": len(cards), "selection_count": len(records), "held_count": len(held),
            "human_packet": packet, "heldout_refusal": heldout_refusal, "full_review_refusal": full_review_refusal,
            "holds": sorted(set(holds), key=holds.index),
            "cards": {card["card_id"]: digest(card) for card in cards}}


@certification_run()
def evaluate_certification(spec_path: Path, spec_sha256: str,
                           evaluation_path: Path | None, evaluation_sha256: str | None) -> dict:
    """Replay pinned prerequisites and return a deterministic private exact-artifact receipt.

    Trusted pins must come from the independent steward, never from the author.
    This checks evidence and literal projections; language judgments remain external.
    Retain the returned receipt beside the specification; its references are relative
    to that directory.
    No files, approvals, release state, or review ledger entries are written.
    """
    _, spec = gold.read(spec_path, spec_sha256)
    batch_evaluators = {SELECTION_SPEC_VERSION: _evaluate_selection, RANGE_SPEC_VERSION: _evaluate_range}
    if isinstance(spec, dict) and spec.get("schema_version") in batch_evaluators:
        gold.require(evaluation_path is None and evaluation_sha256 is None,
                     "Batch evidence cannot consume a sample pass")
        return batch_evaluators[spec["schema_version"]](spec_path, spec_sha256, spec)
    if evaluation_path is None or evaluation_sha256 is None:
        raise ValueError("Legacy certification requires a pinned evaluation")
    gold.validate(spec, CERTIFICATION_SPEC, "certification specification")
    base = spec_path.parent
    gold_path = base / spec["gold_spec"]["path"]
    gold_spec_sha = spec["gold_spec"]["sha256"]
    seal_path = base / spec["gold_seal"]["path"]
    seal_raw = gold.reference(spec["gold_seal"], base)
    gold.require(seal_path.name == "seal.json", "Invalid sealed gold path")
    verified = gold.verify(gold_path, gold_spec_sha, seal_path.parent,
                           base / spec["isolation"]["path"], spec["isolation"]["sha256"])
    gold.require(verified["seal_sha256"] == gold.sha(seal_raw), "Gold seal changed during verification")
    _, source_spec = gold.read(gold_path, gold_spec_sha)
    gold.require(spec["complete_data_receipt"]["sha256"] ==
                 source_spec["inputs"]["complete_data_receipt"]["sha256"], "Different complete-data receipt")
    gold.reference(spec["complete_data_receipt"], base)
    gold.require(spec["frozen"]["implementation_sha256"] == source_spec["assembler_build_sha256"],
                 "Gold custody binds another implementation")
    _, membership = gold.read(seal_path.parent / "membership.json")
    _, answers = gold.read(seal_path.parent / "answers.json")
    gold.require([row["case_id"] for row in spec["cases"]] == [row["case_id"] for row in membership["cases"]],
                 "Reduced, duplicated or reordered gold denominator")
    cards = [gold.decode(gold.reference(row["card"], base)) for row in spec["cases"]]
    gold.require(len({card["card_id"] for card in cards}) == len(cards), "Duplicate evaluated card identity")
    authority = _current_authority()
    gold.require(spec["frozen"] == frozen_artifact(authority, cards), "Frozen artifact changed")
    mechanics_path = base / spec["mechanics_receipt"]["path"]
    mechanics = gold.decode(gold.reference(spec["mechanics_receipt"], base))
    gold.validate(mechanics, MECHANICS, "accepted mechanics receipt")
    gold.require(mechanics["frozen"] == spec["frozen"]
                 and mechanics["cards_sha256"] == digest(cards), "Mechanics binds another artifact")
    authors = [spec["author"], source_spec["roles"]["assembler"]]
    gold.require(all(mechanics["accepted_by"]["id"] != actor["id"]
                     and mechanics["accepted_by"]["family"] != actor["family"] for actor in authors),
                 "Self-accepted mechanics")
    for ref in mechanics["evidence"]:
        gold.reference(ref, mechanics_path.parent)
    evaluators = spec["evaluators"]
    gold.require(len({actor["id"] for actor in evaluators}) == len(evaluators)
                 and len({actor["family"] for actor in evaluators}) >= 2, "Duplicate or same-family evaluators")
    for actor in evaluators:
        gold.require(all(actor["id"] != author["id"] and actor["family"] != author["family"] for author in authors),
                     "Self-certification refused")
        gold.reference(actor["qualification"], base)
    gold.require(set(row["class"] for row in spec["controls"]) == set(CONTROL_FACETS),
                 "Missing planted control class")
    case_cards = {row["case_id"]: card for row, card in zip(spec["cases"], cards, strict=True)}
    expectations = {row["case_id"]: {item["field"]: item for item in row["expectations"]}
                    for row in answers["cases"]}
    gold.require(len({row["gold_field"] for row in spec["projections"].values()}) == len(FACETS)
                 and len({row["card_pointer"] for row in spec["projections"].values()}) == len(FACETS),
                 "Facets must have distinct gold fields and card projections")
    gold.require({row["gold_field"] for row in spec["projections"].values()} == set(source_spec["required_fields"]),
                 "Unscored sealed gold fields")
    items = {key: (key, card, None) for key, card in case_cards.items()}
    for control in spec["controls"]:
        key, case_id = control["control_id"], control["case_id"]
        gold.require(key not in items and case_id in case_cards, "Duplicate or unknown control identity")
        card = gold.decode(gold.reference(control["card"], base))
        gold.require(authority.validator.is_valid(card), "Invalid control card schema")
        facet = CONTROL_FACETS[control["class"]]
        pointer = spec["projections"][facet]["card_pointer"]
        original = case_cards[case_id]
        gold.require(gold.canonical(card) != gold.canonical(original)
                     and card["card_id"] == original["card_id"], "Unchanged or foreign control")
        # A control replaces exactly one frozen facet projection, never unrelated card data.
        clone = json.loads(json.dumps(original))
        parent_pointer, _, leaf = pointer.rpartition("/")
        parent = gold.pointer_value(clone, parent_pointer) if parent_pointer else clone
        leaf = leaf.replace("~1", "/").replace("~0", "~")
        value = gold.pointer_value(card, pointer)
        if isinstance(parent, list):
            parent[int(leaf)] = value
        else:
            parent[leaf] = value
        gold.require(gold.canonical(clone) == gold.canonical(card)
                     and gold.canonical(gold.pointer_value(original, pointer)) != gold.canonical(value),
                     "Control must alter only its target facet")
        items[key] = (case_id, card, control["class"])
    _, assessment = gold.read(evaluation_path, evaluation_sha256)
    gold.validate(assessment, ASSESSMENTS, "independent language evaluation")
    gold.require(assessment["spec_sha256"] == spec_sha256, "Evaluation belongs to another frozen specification")
    gold.require(sorted(row["evaluator_id"] for row in assessment["reports"]) ==
                 sorted(actor["id"] for actor in evaluators), "Incomplete or duplicate evaluator coverage")
    scores = {facet: {"passed": 0, "denominator": len(cards) * len(evaluators)} for facet in FACETS}
    controls = {name: {"detected": 0, "denominator": sum(row["class"] == name for row in spec["controls"])
                       * len(evaluators)} for name in CONTROL_FACETS}
    findings = []
    for report in assessment["reports"]:
        gold.require(sorted(row["item_id"] for row in report["items"]) == sorted(items),
                     "Reduced or duplicate evaluation denominator")
        for row in report["items"]:
            key = row["item_id"]
            case_id, card, control_class = items[key]
            gold.require(row["card_sha256"] == digest(card), "Evaluation binds another card")
            gold.require(sorted(score["facet"] for score in row["scores"]) == sorted(FACETS),
                         "Missing or duplicate semantic facet")
            failed_facets = set()
            for score in row["scores"]:
                facet = score["facet"]
                projection = spec["projections"][facet]
                expected = expectations[case_id][projection["gold_field"]]
                gold.require(score["source_claims_sha256"] == digest(expected), "Unbound source inspection")
                observed = gold.pointer_value(card, projection["card_pointer"])
                wanted = expected["claims"][0]["value"] if expected["state"] == "value" else None
                literal_pass = gold.canonical(observed) == gold.canonical(wanted)
                passed = score["verdict"] == "pass" and not score["findings"] and literal_pass
                gold.require(score["verdict"] != "fail" or bool(score["findings"]),
                             "Failed criterion requires source-gap or repair owner")
                gold.require(not score["findings"] or score["verdict"] == "fail", "Hidden material finding")
                for finding in score["findings"]:
                    gold.reference(finding["evidence"], evaluation_path.parent)
                if not passed:
                    failed_facets.add(facet)
                    if control_class is None or facet != CONTROL_FACETS[control_class]:
                        findings.append({"item_id": key, "evaluator_id": report["evaluator_id"], "facet": facet,
                                         "findings": score["findings"] or [{"code": "material", "owner": "open-model-data",
                                                                             "dependency": "repair literal source mismatch"}]})
                if control_class is None:
                    scores[facet]["passed"] += int(passed)
            if control_class is not None:
                target = CONTROL_FACETS[control_class]
                target_score = next(score for score in row["scores"] if score["facet"] == target)
                detected = target in failed_facets and target_score["verdict"] == "fail"
                controls[control_class]["detected"] += int(detected)
                if not detected:
                    findings.append({"item_id": key, "evaluator_id": report["evaluator_id"], "facet": target,
                                     "findings": [{"code": "material", "owner": report["evaluator_id"],
                                                   "dependency": "repair missed planted control"}]})
    status = "CERTIFIED" if not findings else "FAILED"
    return {"schema_version": "word-card-certification-receipt.v1", "status": status,
            "spec": {"path": spec_path.name, "sha256": spec_sha256},
            "evaluation": {"path": Path(os.path.relpath(evaluation_path, base)).as_posix(),
                           "sha256": evaluation_sha256},
            "frozen": spec["frozen"], "gold_seal_sha256": verified["seal_sha256"],
            "case_count": len(cards), "strata": source_spec["strata"],
            "evaluators": evaluators, "scores": scores, "controls": controls, "findings": findings,
            "cards": {card["card_id"]: digest(card) for card in cards}}


def _read_certification_receipt(ref: dict, base: Path) -> tuple[dict, Path]:
    """Validate the receipt envelope before dereferencing or replaying its evidence."""
    legacy_shape = gold.obj({
        "schema_version": {"const": "word-card-certification-receipt.v1"},
        "spec": gold.REF, "evaluation": gold.REF,
        **{key: {} for key in ("status", "frozen", "gold_seal_sha256", "case_count", "strata",
                              "evaluators", "scores", "controls", "findings", "cards")},
    })
    try:
        receipt = gold.decode(gold.reference(ref, base))
        batch_shape = {"spec": gold.REF, "status": {"enum": ["HELD", "CERTIFIED"]}, "frozen": FROZEN,
                       "case_count": OFFSET, "human_packet": {"type": ["object", "null"]},
                       "holds": gold.array(gold.TEXT, 0), "cards": {"type": "object", "additionalProperties": gold.SHA}}
        range_shape = gold.obj({
            **batch_shape, "schema_version": {"const": RANGE_RECEIPT_VERSION}, "build_id": RANGE_BUILD_ID,
            "unit_count": gold.COUNT, "unit_hold_count": OFFSET,
        })
        selection_shape = gold.obj({
            **batch_shape, "schema_version": {"const": SELECTION_RECEIPT_VERSION}, "build_id": SELECTION_BUILD_ID,
            "selection_count": gold.COUNT, "held_count": OFFSET,
            **{key: {"anyOf": [gold.obj({"type": gold.TEXT, "detail": {"type": "string"}}), {"type": "null"}]}
               for key in ("heldout_refusal", "full_review_refusal")},
        })
        gold.validate(receipt, {"oneOf": [legacy_shape, range_shape, selection_shape]}, "exact-artifact receipt")
    except (OSError, ValueError, TypeError) as exc:
        raise UncertifiedCardRefusal("Invalid exact-artifact receipt") from exc
    return receipt, (base / ref["path"]).parent


def verify_certification_receipt(ref: dict, base: Path, *, version: str | None = None) -> dict:
    """Replay a pinned receipt against current evidence; a copied CERTIFIED is insufficient."""
    receipt, base = _read_certification_receipt(ref, base)
    if version is not None and receipt["schema_version"] != version:
        raise UncertifiedCardRefusal("unexpected certification receipt version")
    spec, evaluation = receipt["spec"], receipt.get("evaluation")
    replay = evaluate_certification(base / spec["path"], spec["sha256"],
                                    base / evaluation["path"] if evaluation else None,
                                    evaluation["sha256"] if evaluation else None)
    if gold.canonical(replay) != gold.canonical(receipt) or replay["status"] != "CERTIFIED":
        raise UncertifiedCardRefusal("Failed or stale certification receipt")
    return receipt


def certification_summary(ref: dict, base: Path) -> dict:
    """Return aggregate evaluation evidence without protected IDs, paths, or source text."""
    receipt, base = _read_certification_receipt(ref, base)
    # Failed evaluations remain publishable as failed, but their evidence must replay too.
    spec, evaluation = receipt["spec"], receipt.get("evaluation")
    replay = evaluate_certification(base / spec["path"], spec["sha256"],
                                    base / evaluation["path"] if evaluation else None,
                                    evaluation["sha256"] if evaluation else None)
    if gold.canonical(replay) != gold.canonical(receipt):
        raise UncertifiedCardRefusal("Stale evaluation summary")
    if receipt["schema_version"] == RANGE_RECEIPT_VERSION:
        return {"schema_version": "word-card-certification-summary.v3",
                "status": receipt["status"], "receipt_sha256": ref["sha256"],
                "case_count": receipt["case_count"], "unit_count": receipt["unit_count"],
                "unit_hold_count": receipt["unit_hold_count"], "holds": receipt["holds"]}
    if receipt["schema_version"] == SELECTION_RECEIPT_VERSION:
        return {"schema_version": "word-card-certification-summary.v4",
                "status": receipt["status"], "receipt_sha256": ref["sha256"],
                "case_count": receipt["case_count"], "selection_count": receipt["selection_count"],
                "held_count": receipt["held_count"], "holds": receipt["holds"]}
    codes: dict[str, int] = {}
    for row in receipt["findings"]:
        for finding in row["findings"]:
            codes[finding["code"]] = codes.get(finding["code"], 0) + 1
    return {"schema_version": "word-card-certification-summary.v1", "status": receipt["status"],
            "receipt_sha256": ref["sha256"], "case_count": receipt["case_count"],
            "evaluator_count": len(receipt["evaluators"]), "scores": receipt["scores"],
            "controls": receipt["controls"], "finding_count": len(receipt["findings"]), "finding_codes": codes}


def _required_replay_inputs(spec: dict) -> list[tuple[str, dict]]:
    if spec["schema_version"] == RANGE_SPEC_VERSION:
        return [("range." + name, ref) for name, ref in spec["range"].items()]
    return ([("selection." + name, ref) for name, ref in spec["selection"].items()]
            + [(name, spec[name]) for name in ("heldout_selection", "heldout_input")])


def _code_first_preflight(spec: dict, base: Path) -> list[str]:
    """Name every stale frozen fingerprint and absent or drifted non-nullable input before the batch replay."""
    authority = _current_authority()
    problems = [f"frozen.{name} does not match the current {label} fingerprint {current}"
                for name, label, current in (("implementation_sha256", "implementation", authority.replay_implementation),
                                             ("rules_sha256", "rules", authority.rules))
                if spec["frozen"][name] != current]
    for label, ref in _required_replay_inputs(spec):
        path = base / ref["path"]
        if not path.is_file():
            problems.append("missing non-nullable input " + label)
            continue
        with path.open("rb") as source:
            if hashlib.file_digest(source, "sha256").hexdigest() != ref["sha256"]:
                problems.append(f"non-nullable input {label} does not match its pinned sha256")
    return problems


def _refusal_reason(exc: Exception) -> str:
    """A typed reason without host paths (OSError and symlink-loop messages carry them).

    A loop reads the same whether a direct read (`OSError` ELOOP) or `resolve_path` (`RuntimeError`) met it.
    """
    if (isinstance(exc, OSError) and exc.errno == errno.ELOOP) or (
            isinstance(exc, RuntimeError) and str(exc).startswith("Symlink loop")):
        return "symlink loop in a path"
    if isinstance(exc, OSError):
        return f"{type(exc).__name__}: {exc.strerror or 'inaccessible input'}"
    return str(exc) if isinstance(exc, ValueError) and str(exc) else f"{type(exc).__name__}: {exc}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Evaluate a pinned A1 selection (v4) or range (v3) certification specification and write its "
                    "private receipt.\n"
                    "Use to measure a frozen cohort's holds. It grants no approval and never writes the review ledger.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python -m scripts.atlas.word_card_certification --spec "$STEWARD_ROOT/a1/spec.json" \\
    --spec-sha256 <sha256> --output "$STEWARD_ROOT/a1/receipt.json"
Inputs: the pinned version 3 or 4 spec and its referenced evidence; a version 4 spec also names the
host-only Sources, VESUM and GRAC stores that its replay opens read-only.
Outputs: the private receipt at --output, moved into place after replay, and a public summary
(status, hold codes, counts and receipt digest) on stdout. Both use the specification's version.
No ledger, approval, card, registry or network writes.
Exit codes: 0 receipt CERTIFIED (still not admission or export approval); 3 receipt HELD, holds printed;
2 refused or usage error with nothing written: invalid spec, stale frozen fingerprint, missing or drifted
input, or an output inside a Git checkout, away from the spec, or over referenced evidence;
1 an unexpected failure (Python's own exit code), never a receipt. If the summary cannot be printed after the
receipt is written, stderr says so and the exit code is still 0 or 3.
Related: docs/atlas/word-cards/certification-spec.md (Certification command), a1-certification-path.md; #12658, #6321.
""")
    parser.add_argument("--spec", type=Path, required=True,
                        help="Frozen word-card-certification-spec.v3 or .v4 JSON outside every "
                             "checkout, e.g. \"$STEWARD_ROOT/a1/spec.json\"; its references resolve against that directory")
    parser.add_argument("--spec-sha256", required=True,
                        help="Steward-pinned SHA-256 of the exact spec bytes, 64 lowercase hex digits")
    parser.add_argument("--output", type=Path, required=True,
                        help="Receipt path in the spec's directory, e.g. \"$STEWARD_ROOT/a1/receipt.json\"; refused "
                             "inside any repository checkout or over the spec or referenced evidence")
    args = parser.parse_args(argv)
    from lu_machinery.guardrails import worktree_containment as containment

    from scripts.atlas import word_card_assembly as assembly

    pending: Path | None = None
    try:
        gold.require(args.output.name not in {"", ".", ".."}, "Receipt output must name a file")
        _, spec = gold.read(args.spec, args.spec_sha256)
        is_range = isinstance(spec, dict) and spec.get("schema_version") == RANGE_SPEC_VERSION
        error = best_match(gold.VALIDATOR(RANGE_SPEC if is_range else SELECTION_SPEC).iter_errors(spec))
        if error is not None:
            raise gold.Refusal(f"Invalid code-first certification specification at {error.json_path}: {error.message}")
        base = args.spec.parent
        prerequisite_names = RANGE_PREREQUISITES if is_range else SELECTION_PREREQUISITES
        refs = [ref for _, ref in _required_replay_inputs(spec)]
        refs.extend(spec[name] for name in prerequisite_names if spec[name] is not None)
        # A version 4 replay opens these stores; the receipt must not replace one either.
        refs.extend({"path": path} for path in ({} if is_range else spec["stores"]).values())
        # Every check, the staging file and the final rename use this one resolved directory, so no
        # alias (a literal `~`, `..` or a link) can differ between what is checked and what is written.
        directory = resolve_path(args.output.parent)
        target = directory / args.output.name
        gold.require(not any(path.is_relative_to(resolve_path(PROJECT_ROOT)) for path in (resolve_path(target), directory)),
                     "Receipt output must be outside the repository: certification receipts are private and host-only")
        try:
            containment.resolve_main_root(directory)
        except containment.NotAGitRepositoryError:
            pass
        else:
            raise gold.Refusal("Receipt output must be outside every Git checkout: certification receipts are private")
        assembly.require_host_only([target, directory])
        gold.require(directory == resolve_path(base),
                     "Receipt output must be in the spec's directory: receipt references resolve against it")
        evidence = {resolve_path(args.spec), *(resolve_path(base / ref["path"]) for ref in refs)}
        gold.require(resolve_path(target) not in evidence,
                     "Receipt output must not replace the specification or referenced evidence")
        with certification_run():
            problems = _code_first_preflight(spec, base)
            if problems:
                for problem in problems:
                    print("CERTIFICATION_REFUSED: " + problem, file=sys.stderr)
                return 2
            raw = gold.canonical(evaluate_certification(args.spec, args.spec_sha256, None, None))
            # A fresh exclusive file: no existing entry, link or concurrent run's file is written or removed.
            candidate = directory / f".{args.output.name}.{secrets.token_hex(16)}.pending"
            descriptor = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            pending = candidate  # Cleanup owns the file only after exclusive creation succeeds.
            with os.fdopen(descriptor, "wb") as staged:
                staged.write(raw)
            summary = certification_summary({"path": pending.name, "sha256": gold.sha(raw)}, base)
        pending.replace(target)
        pending = None
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, RuntimeError) as exc:
        print("CERTIFICATION_REFUSED: " + _refusal_reason(exc), file=sys.stderr)
        return 2
    finally:
        if pending is not None:
            try:
                pending.unlink(missing_ok=True)
            except OSError as exc:
                # Reported, never raised: an exception here would replace the refusal's exit code.
                print("CERTIFICATION_REFUSED: a hidden .pending staging file is left in the spec's directory: "
                      + _refusal_reason(exc), file=sys.stderr)
    # HELD is not 1, which Python uses for an uncaught exception: a crash never reads as a receipt.
    code = 0 if summary["status"] == "CERTIFIED" else 3
    try:
        if sys.stdout is None:  # Python sets it to None when the process starts with descriptor 1 closed.
            raise OSError("stdout is closed")
        print(json.dumps(summary, sort_keys=True), flush=True)
    except (OSError, ValueError) as exc:
        # The receipt is already in place, so its exit code stands. Detaching the failed stream stops
        # Python's exit-time flush from failing again and replacing that code with 120.
        sys.stdout = None
        try:
            print(f"CERTIFICATION_SUMMARY_NOT_PRINTED: the {summary['status']} receipt was written to --output, "
                  f"but its summary could not be printed: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        except (OSError, ValueError):
            sys.stderr = None
    return code


if __name__ == "__main__":
    raise SystemExit(main())
