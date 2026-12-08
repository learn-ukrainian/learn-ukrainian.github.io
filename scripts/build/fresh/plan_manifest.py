"""Content-addressed plan-review attempt manifest and the plan review's freshness rules.

A plan review (docs/epics/fresh-build-review-contracts.md, "Contract 1") runs
against one manifest holding the sha256 of every input the reviewer sees. The
engine writes it after two reports exist and are current: the strict
``pack-verify`` report of the provisional pack (written here, in-process) and the
provisional ``plan-validate`` report (written by ``plan-validate --write-report``).
This module also owns the shared freshness check that decides whether a review of
record still describes the tree — before promotion (every input unchanged) and
after promotion (every input unchanged except the plan, whose only allowed
difference is the ``evidence_ref.sha256`` transition proven by the promotion
receipt). Promotion runs in position order, so an earlier plan the plan-validate
report pinned may likewise differ only by its own promotion, proven against that
plan's own review of record and the pack its manifest of record pinned (#8425).
The helpers of ``manifest.py`` are reused, including its private
``_input``.

The manifest names every file the reviewer receives, including the full prior
planned learner state: the engine writes it as deterministic YAML
(``plan-review.learner-state.yaml`` with its lock sidecar) and records it as
``inputs.learner_state``. ``learner_state.sha256`` stays the canonical-JSON
identity of the same ``planned_state`` result the file holds.

Schema 2 pins the reviewer-visible projection of the cited word records, grammar,
arc neighbours and system-or-chunk table, decisions and provisional validation
outcomes. Eligibility and freshness compare that immutable snapshot with the
current tree and a current provisional report. The whole requirements document
stays pinned. Schema 1 reviews retain their original whole-file pins.

Outside A1, the mapped v1 module's activity totals (#9166; #8889 §A3) are the
``plan-review.v1-totals.yaml`` document (deterministic YAML with its lock sidecar),
pinned as ``inputs.v1_totals``: activities and response opportunities by placement
and type, counted by ``activity_report.v1_totals`` from
``curriculum/l2-uk-en/<previous edition>/<slug>/activities.yaml`` (the level's
``level_config.PREVIOUS_EDITIONS`` entry, same slug). A level with no previous
edition, or a slug whose v1 activities file git does not track, is recorded as
such, never omitted. "No v1 module" is decided from the repository, not the working
tree: a tracked v1 file that is missing or unreadable on disk (a sparse checkout)
refuses the manifest (``v1_totals_unavailable``) rather than pinning a false baseline.
The document names the v1 file and its sha256, so the freshness check also sees
the v1 source change. ``inputs.v1_totals`` is the one input the schema does not
require. Ordinary A1 plan-review manifests omit it. A1 adapt lineage belongs
to the lesson provenance. The freshness check still checks historical pins.
"""

from __future__ import annotations

import functools
import hashlib
import json
import re
import sqlite3
import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator

from scripts.build.fresh import plan_context
from scripts.build.fresh.manifest import _input, learner_state_document, learner_state_sha256, materialize_learner_state
from scripts.build.fresh.manifest import sha256 as file_sha256
from scripts.build.fresh.path_guard import checked_path, validate_module
from scripts.curriculum.evidence import lock
from scripts.curriculum.learner_state.planned import PlannedStateError, planned_state
from scripts.curriculum.validate.activity_report import v1_placements, v1_totals
from scripts.curriculum.validate.loader import PlanError, load_plan
from scripts.curriculum.validate.report import Report
from scripts.curriculum.validate.validate import REPORT_NAME as VALIDATE_REPORT_NAME
from scripts.curriculum.validate.validate import (
    _declared_pack_path,
    build_plan_report,
    pending_promotion,
    provisional_input_paths,
)
from scripts.level_config import PREVIOUS_EDITIONS

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA = REPO_ROOT / "schemas" / "plan-review-manifest-v1.schema.json"
SCHEMA_V2 = REPO_ROOT / "schemas" / "plan-review-manifest-v2.schema.json"
TREE = "curriculum/l2-uk-en"
PACK_VERIFY_REPORT_NAME = "pack-verify.report.json"
MANIFEST_NAME = "plan-review.manifest.yaml"
SIDECAR_NAME = "plan-review.manifest.sha256"
LEARNER_STATE_NAME = "plan-review.learner-state.yaml"
V1_TOTALS_NAME = "plan-review.v1-totals.yaml"
REQUIREMENTS_REL = "docs/epics/fresh-build-requirements.md"
REVIEW_NAME = "plan-review.yaml"
RECEIPT_NAME = "plan-promotion.yaml"
_SHA = re.compile(r"[0-9a-f]{64}")

#: The manifest input names, in schema order.
INPUT_NAMES = (
    "plan",
    "pack",
    "pack_lock",
    "words",
    "words_lock",
    "learner_state",
    "requirements",
    "arc",
    "arc_source",
    "decisions",
    "scope",
    "grammar",
    "validate_report",
    "pack_verify_report",
    "v1_totals",
)
PROJECTED_INPUTS = frozenset({"words", "words_lock", "arc", "arc_source", "decisions", "grammar", "validate_report"})
SCOPED_INPUT_NAMES = (*(name for name in INPUT_NAMES if name not in PROJECTED_INPUTS), "shared_context")
#: Pins omitted by current A1 manifests or by manifests written before #9166.
OPTIONAL_INPUT_NAMES = frozenset({"v1_totals"})
_RECEIPT_KEYS = (
    "manifest_sha256",
    "reviewed_plan_sha256",
    "promoted_plan_sha256",
    "pack_sha256",
    "attempt_id",
    "promoted_at",
)

# Refusal codes (stable identifiers; the CLI prints them as the JSON reason prefix).
INPUT_MISSING = "input_missing"
PLAN_UNREADABLE = "plan_unreadable"
ARC_UNREADABLE = "arc_unreadable"
PACK_PATH_MISMATCH = "pack_path_mismatch"
PACK_CHANGED_DURING_VERIFY = "pack_changed_during_verify"
PACK_VERIFY_REFUSED = "pack_verify_report_refused"
VALIDATE_REPORT_REFUSED = "validate_report_refused"
LEARNER_STATE_UNAVAILABLE = "learner_state_unavailable"
V1_TOTALS_UNAVAILABLE = "v1_totals_unavailable"
LOCK_MISMATCH = "lock_mismatch"
MANIFEST_INVALID = "manifest_invalid"
MANIFEST_COLLISION = "manifest_collision"
REVIEW_MISSING = "review_missing"
REVIEW_NOT_APPROVED = "review_not_approved"
MANIFEST_HASH_MISMATCH = "manifest_hash_mismatch"
INPUTS_CHANGED_SINCE_REVIEW = "inputs_changed_since_review"
PROMOTED_PLAN_INVALID = "promoted_plan_invalid"
PROMOTION_FAILED = "promotion_failed"


class PlanReviewError(ValueError):
    """A refusal with a stable code and, when it concerns files, the paths at fault."""

    def __init__(self, code: str, message: str, paths: list[str] | None = None):
        self.code = code
        self.message = message
        self.paths = sorted(paths or [])
        super().__init__(f"{code}: {message}")


def state_dir(root: Path, level: str, slug: str) -> Path:
    return root / TREE / "evidence" / level / "_state" / slug


def _guarded(root: Path, path: Path, allowed: str = f"{TREE}/evidence") -> Path:
    return checked_path(root, path.relative_to(root), allowed)


def _relative(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


#: Top-level directories whose entries are code, resolved against this
#: repository (the same root outside tests) rather than the curriculum tree's
#: root — e.g. schemas/module-plan-v2.schema.json, or
#: scripts/curriculum/validate/placement_table.yaml (issue #8889 r5 §B2).
_CODE_ROOTS = ("schemas", "scripts")
_PLAN_SCHEMA_REL = "schemas/module-plan-v2.schema.json"
_PRE_REV2_PLAN_SCHEMA_SHA = "112982f5ff3a7477596a52dce0003e3c7cf9579c98a41eca068a31f6087776e2"
# Receipt-proven A1 promotions from before revision 3 (#13718), before the
# about-lesson / overview_en plan revision (#13730), or before the per-lesson
# R-30 orientation revision (C-9741 / D3), or before the writer-contract
# about-lesson display Ukrainian rule (#13751, which changes only the contract's
# doc_sha256 in the decisions record), or before the optional observe practice
# and numeric option_range plan fields (#13782), or before the A1 adapt-mode
# decisions (#13783) and the R2 ear-taught clip credit (#13729), both of which
# change only doc_sha256 entries in the decisions record, can retain these exact
# pre-revision pins. Both ends are pinned so a later input change still makes a
# review stale.
_A1_CHOICE_REVISION_PINS: dict[str, tuple[frozenset[str], str]] = {
    _PLAN_SCHEMA_REL: (
        frozenset({
            _PRE_REV2_PLAN_SCHEMA_SHA,
            "c6fe7a400a722b8e0d2b2377bf6c7d230ed9605b78088bcc9e472dc0f014cfca",
            "a4cbe798ab4cf56ae56edd4530cf2c369c69ded77fe62687062629c6b5f8d8ad",
            "d7da5509299b2985477a7443ffa801888e2b06010369651b25e724d0ec94e2c5",
        }),
        "f669c531e5be8cd07291cc641bc3d162ece862338bd062c80411bb61834fe2e3",
    ),
    "scripts/curriculum/validate/placement_table.yaml": (
        frozenset({
            "b3268a3feae54e4a91f28d5a0858989f291ed3280412345ef07f031075543234",
            "3185bb890d208738677271dbaf3e09e48748329e73d66fbf74995407d50d9c1f",
        }),
        "4dfd90f1b97ebe8bd08940c1402a2ddea1695cf99bc74218596ceb9f21672908",
    ),
    f"{TREE}/lesson-plans/a1/_decisions.yaml": (
        frozenset({
            "618cd9691f054944a128b21a18cdd259f718439366eb6372a67821bed3a111fc",
            "fc9fe088811ce431e27244876f20ec3dfd8d61e9affa18c6d0544b5911147456",
            "95fdd334462beb9e647322327db9cc94f0c13b5a567ddbc6575cf8c2155b6820",
            "e18e6bbcabc4f11c14f3f134f2e2302a9e6773efe45126d9a28c6c0ca588cd09",
            "6d358674cd0fc49023d3d74a8db65c1b8308cc322532e9695348fbea2c48df1c",
            "aeccbbd4dc6b7cbde95d474ec4343f341fc673f879f8734bef62a358588de13c",
            "78aa6b9aa0ddd9aed579028bed0c04413660d9dbf9a33eb64485d9dc6d6744d6",
            "57440d14cca2a19c7becd1a644ac5d1a49b25e6866c0ee8c1470035dc34e8b46",
            "f633214aaa62993925bfd3c6cf9a77173e156053a150c83259d97a1cad1a8380",
            "f6377d0f8ebaf2289e7cda653924e205e0526d17911716701ff31a4642a90480",
            "c80f21bc78952179fbcdc5dd92d14f06906f18cb0aa41d61782a077e1085aba3",
        }),
        "e1e1536a1452c50b72b11cd8bd81b69ca1bf4d7f60de39f968f3ea35b55a4022",
    ),
    REQUIREMENTS_REL: (
        frozenset({
            "fbbe55990264441591b3158adb928621da26bf726c620729bcddd4f6b17ed67f",
        }),
        "331a3e0771cb2094072251898b35e6c2374af8d51938ef2b7f200e357a1559f0",
    ),
    "schemas/fresh-activity-constraints-v1.json": (
        frozenset({
            "baa0f94159cec8f95d29875b1246bd9d841d1cf6e7e89593acf5859cb0dce04c",
            "c64414d052261f33d4b406c141846a297092bef84fc525484061c1893c8bc5b8",
            "a637df051ed4026610d598125256a9215e53f0c5c94f29052e0e8f0fd4c6c674",
        }),
        "b2442b572d7c3ab24f674f4eed49675d9c2d7e6bb1fab3959671760c9e1d7572",
    ),
}


def _a1_revision_pin_matches(path: str, recorded: str | None, actual: str | None) -> bool:
    pin = _A1_CHOICE_REVISION_PINS.get(path)
    return pin is not None and recorded in pin[0] and actual == pin[1]
#: C29 reads this data from the installed repository, like code inputs, even
#: when validating a separate curriculum tree. Other registry data stays local
#: to that tree; do not broaden this exception to the registry directory.
_CODE_OWNED_DATA_FILES = ("registry/lexicon/source-inventory/ohoiko-oho-a1-reference.yaml",)


def current_sha(root: Path, relative: str) -> str | None:
    """sha256 of a recorded repo-relative path now; None when it is not a file.

    Entries under a _CODE_ROOTS directory and exact _CODE_OWNED_DATA_FILES
    paths resolve against this repository: C29 reads its reference inventory
    from the installed repository. Everything else uses the tree's root.
    """
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    code_owned = (rel.parts and rel.parts[0] in _CODE_ROOTS) or rel.as_posix() in _CODE_OWNED_DATA_FILES
    base = REPO_ROOT if code_owned else root
    path = base / rel
    return file_sha256(path) if path.is_file() else None


# --- the plan's single-field promotion edit ------------------------------------------


def promoted_plan_bytes(plan_bytes: bytes, pack_sha256: str) -> bytes:
    """The plan bytes with ``evidence_ref.sha256`` set to ``pack_sha256`` and nothing else changed.

    A YAML-preserving edit: the value's own span in the file is replaced (its
    quote style kept), so comments, key order and every other byte survive. The
    result is parsed and compared with the original document; anything but the
    one field differing — or the value not reading back as a string — is refused.
    """
    text = plan_bytes.decode("utf-8")
    node = yaml.compose(text, Loader=yaml.SafeLoader)
    for key in ("evidence_ref", "sha256"):
        if not isinstance(node, yaml.MappingNode):
            raise PlanReviewError(PLAN_UNREADABLE, "the plan has no evidence_ref.sha256 mapping to promote")
        node = next((value for name, value in node.value if getattr(name, "value", None) == key), None)
    if not isinstance(node, yaml.ScalarNode):
        raise PlanReviewError(PLAN_UNREADABLE, "the plan has no evidence_ref.sha256 scalar to promote")
    start, end = node.start_mark.index, node.end_mark.index
    quote = text[start] if text[start : start + 1] in {"'", '"'} else ""
    candidates = [quote + pack_sha256 + quote] if quote else [pack_sha256, f"'{pack_sha256}'"]
    expected = yaml.safe_load(text)
    expected["evidence_ref"]["sha256"] = pack_sha256
    for candidate in candidates:
        edited = text[:start] + candidate + text[end:]
        if yaml.safe_load(edited) == expected:
            return edited.encode("utf-8")
    raise PlanReviewError(PLAN_UNREADABLE, "evidence_ref.sha256 cannot be replaced without changing another field")


# --- reports ---------------------------------------------------------------------------


def _read_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def verify_pack_strict(level: str, slug: str, **kwargs: Any) -> dict[str, Any]:
    """``pack-verify --strict`` in-process on the pack of (level, slug).

    A thin import-late wrapper over ``scripts.curriculum.evidence.verify.verify_pack``
    (not edited here; #8527 owns it) so importing this module stays cheap.
    """
    from scripts.curriculum.evidence.verify import verify_pack

    return verify_pack(level, slug, strict=True, **kwargs)


def pack_verify_report(
    level: str, slug: str, result: dict[str, Any], pack: dict[str, str], pack_lock: dict[str, str]
) -> dict:
    """The stored pack-verify report: the verified pack and lock hashes, the status and every finding."""
    return {
        "report_schema": 1,
        "kind": "pack-verify",
        "strict": True,
        "level": level,
        "slug": slug,
        "pack": pack,
        "pack_lock": pack_lock,
        "status": result.get("status"),
        "errors": list(result.get("errors", [])),
        "warnings": list(result.get("warnings", [])),
        "reports": list(result.get("reports", [])),
        "chunk_id_moved": list(result.get("chunk_id_moved", [])),
        "not_checked": list(result.get("not_checked", [])),
        "counts": {key: value for key, value in sorted(result.items()) if key.endswith("_count")},
    }


def json_bytes(document: dict) -> bytes:
    """Deterministic report bytes: sorted keys, UTF-8, trailing newline."""
    return (json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def pack_verify_problems(root: Path, level: str, slug: str, report_path: Path) -> dict[str, str]:
    """Why the stored pack-verify report is not a strict pass over the current pack and lock ({path: why})."""
    pack_rel = f"{TREE}/evidence/{level}/{slug}.yaml"
    report_rel = _relative(root, report_path)
    report = _read_json(report_path)
    if report is None:
        return {report_rel: "missing, unreadable or not a JSON object"}
    problems: dict[str, str] = {}
    if report.get("kind") != "pack-verify" or (report.get("level"), report.get("slug")) != (level, slug):
        problems[report_rel] = "not a pack-verify report of this module"
    if report.get("strict") is not True or report.get("status") != "ok" or report.get("errors"):
        problems[report_rel] = "not a strict pass (status ok, no errors)"
    for key, rel in (("pack", pack_rel), ("pack_lock", f"{pack_rel}.lock")):
        recorded = report.get(key) if isinstance(report.get(key), dict) else {}
        actual = current_sha(root, rel)
        if recorded.get("path") != rel or actual is None or recorded.get("sha256") != actual:
            problems[rel] = f"differs from the {key} the pack-verify report verified"
    if not lock.check(root / pack_rel):
        problems[pack_rel] = "the pack bytes disagree with their lock"
    return problems


def validate_report_problems(
    root: Path,
    level: str,
    slug: str,
    report_path: Path,
    *,
    plan_transition: tuple[str, str] | None = None,
) -> dict[str, str]:
    """Why the stored plan-validate report is not a current provisional pass ({path: why}).

    Every recorded input hash must equal the file now. ``plan_transition`` is
    ``(plan path, reviewed sha)``: after a proven promotion the report's plan
    entry legitimately still holds the reviewed hash. An earlier module's plan the
    report pinned may differ only by that module's own receipt-proven promotion
    (``_other_plan``), so promoting positions in order keeps later reviews current.
    """
    report_rel = _relative(root, report_path)
    report = _read_json(report_path)
    if report is None:
        return {report_rel: "missing, unreadable or not a JSON object"}
    problems: dict[str, str] = {}
    if (report.get("level"), report.get("slug")) != (level, slug):
        problems[report_rel] = "not a plan-validate report of this module"
    if report.get("status") != "pass" or report.get("failures") or report.get("waivers"):
        problems[report_rel] = "not a clean pass (status pass, zero failures, no waivers)"
    if report.get("mode") != "provisional":
        problems[report_rel] = "not a provisional-mode report (run plan-validate --provisional-pack --write-report)"
    inputs = report.get("inputs")
    if not isinstance(inputs, dict) or not inputs:
        problems[report_rel] = "records no inputs"
        return problems
    plan_rel = f"{TREE}/lesson-plans/{level}/{slug}.yaml"
    pack_rel = f"{TREE}/evidence/{level}/{slug}.yaml"
    required = {
        plan_rel,
        pack_rel,
        f"{pack_rel}.lock",
        f"{TREE}/evidence/{level}/_words.yaml",
        f"{TREE}/evidence/{level}/_words.yaml.lock",
        f"{TREE}/lesson-plans/{level}/_arc.yaml",
        f"{TREE}/lesson-plans/{level}/_grammar.yaml",
        f"{TREE}/lesson-plans/{level}/_scope/{slug}.yaml",
    }
    for path in sorted(required - set(inputs)):
        problems[path] = "not among the inputs the plan-validate report recorded"
    for path, recorded in sorted(inputs.items()):
        if plan_transition is not None and path == plan_transition[0]:
            if recorded != plan_transition[1]:
                problems[path] = "the plan-validate report recorded a plan other than the reviewed one"
            continue
        actual = current_sha(root, path)
        if actual == recorded:
            continue
        if level == "a1" and plan_transition and _a1_revision_pin_matches(path, recorded, actual):
            continue
        other = _other_plan(path, plan_rel)
        if other is None:
            problems[path] = "changed since the plan-validate report read it"
            continue
        live = (root / path).read_bytes() if (root / path).is_file() else None
        proved, why = _earlier_plan_proof(root, *other, recorded, live)
        if not proved:
            problems[path] = f"changed since the plan-validate report read it ({why})"
    return problems


def _report_outcome(
    root: Path,
    level: str,
    slug: str,
    plan_path: Path,
    plan: dict,
    report_plan_hashes: dict[str, str],
    pack_sha: str,
    *,
    promoted: bool = False,
) -> dict:
    """Validate a live provisional report before taking its reviewer-visible outcomes."""
    report_path = state_dir(root, level, slug) / VALIDATE_REPORT_NAME
    try:
        report = json.loads(
            plan_context.read_tree_file(root, report_path), object_pairs_hook=plan_context.unique_mapping
        )
        if not isinstance(report, dict) or set(report) != set(Report(level, slug).to_json()):
            raise ValueError("malformed provisional report fields")
        if (report["level"], report["slug"], report["mode"]) != (level, slug, "provisional"):
            raise ValueError("not a provisional-mode report for this module")
        if not isinstance(report["validator"], str) or not report["validator"]:
            raise ValueError("malformed validator field")
        plan_rel = plan_path.relative_to(root).as_posix()
        position = plan["arc_ref"]["position"]
        recorded_inputs = report["inputs"]
        if not isinstance(recorded_inputs, dict):
            raise ValueError("malformed inputs map")
        legacy_choices = (
            level == "a1"
            and promoted
            and recorded_inputs.get(_PLAN_SCHEMA_REL) == _PRE_REV2_PLAN_SCHEMA_SHA
        )
        prior_revision_choices = (
            level == "a1"
            and promoted
            and recorded_inputs.get(_PLAN_SCHEMA_REL) in _A1_CHOICE_REVISION_PINS[_PLAN_SCHEMA_REL][0]
        )
        for path, digest in sorted(recorded_inputs.items()):
            relative = Path(path)
            if (
                relative.is_absolute() or ".." in relative.parts or relative.as_posix() != path
                or not isinstance(digest, str) or _SHA.fullmatch(digest) is None
            ):
                raise ValueError(f"malformed input path or sha256: {path}")
            if path == plan_rel:
                continue
            code_owned = (relative.parts and relative.parts[0] in _CODE_ROOTS) or path in _CODE_OWNED_DATA_FILES
            # The validator's code inputs are installed beside it for standalone curriculum fixture trees.
            base = REPO_ROOT if code_owned and not (root / "scripts").is_dir() else root
            try:
                data = plan_context.read_tree_file(base, base / relative)
            except FileNotFoundError:
                raise PlanReviewError(VALIDATE_REPORT_REFUSED, f"{path}: missing validator input", [path]) from None
            actual = sha256_bytes(data)
            if actual == digest:
                continue
            if prior_revision_choices and _a1_revision_pin_matches(path, digest, actual):
                continue
            prior = _other_plan(path, plan_rel)
            why = ""
            if prior is not None:
                proved, why = _earlier_plan_proof(root, *prior, digest, data)
                if proved:
                    continue
            detail = f" ({why})" if why else ""
            raise PlanReviewError(
                VALIDATE_REPORT_REFUSED, f"{path}: changed since the plan-validate report read it{detail}", [path]
            )
        missing = provisional_input_paths(
            plan_path, level, position, legacy_a1_choices=legacy_choices,
        ) - recorded_inputs.keys()
        if missing:
            raise PlanReviewError(
                VALIDATE_REPORT_REFUSED, "validate_report_dependency_missing: " + ", ".join(sorted(missing)),
                sorted(missing),
            )
        recorded_plan = recorded_inputs[plan_rel]
        if recorded_plan not in report_plan_hashes:
            raise ValueError(f"{plan_rel}: the report read neither the reviewed plan nor its proven promotion")
        for key in ("failures", "waivers", "notes", "not_checked"):
            rows = report[key]
            if not isinstance(rows, list) or not all(
                isinstance(row, dict) and set(row) == {"code", "message", "lesson", "step"}
                and isinstance(row["code"], str) and row["code"] and isinstance(row["message"], str)
                and (row["lesson"] is None or (type(row["lesson"]) is int and row["lesson"] > 0))
                and (row["step"] is None or isinstance(row["step"], str))
                for row in rows
            ):
                raise ValueError(f"malformed {key} outcomes")
        if report["status"] != "pass" or report["failures"] or report["waivers"]:
            codes = sorted({row["code"] for key in ("failures", "waivers") for row in report[key]})
            raise ValueError(f"not a clean pass ({report['status']}): " + ", ".join(codes))
        evidence_sha = report_plan_hashes[recorded_plan]
        expected_pending = (
            [vars(pending_promotion(evidence_sha, pack_sha))] if evidence_sha != pack_sha else []
        )
        pending = [row for row in report["not_checked"] if row["code"] == "pending_promotion"]
        if pending != expected_pending:
            raise ValueError("pending_promotion does not describe the validated plan and pack")
        if not isinstance(report["activity_report"], dict) or report["activity_report"] != build_plan_report(plan):
            raise ValueError("activity_report does not describe the validated plan")
        return {
            **{key: value for key, value in report.items() if key not in {"inputs", "validator"}},
            "not_checked": [row for row in report["not_checked"] if row["code"] != "pending_promotion"],
        }
    except PlanReviewError:
        raise
    except (OSError, ValueError, PlanError, yaml.YAMLError, KeyError, TypeError, AttributeError) as error:
        raise PlanReviewError(
            VALIDATE_REPORT_REFUSED, str(error), [report_path.relative_to(root).as_posix()]
        ) from error


def _project_shared_context(
    root: Path, level: str, slug: str, position: int, reviewed_bytes: bytes, pack_sha: str,
    *, promoted_sha: str | None = None,
) -> bytes:
    plan_path = root / TREE / "lesson-plans" / level / f"{slug}.yaml"
    try:
        plan = load_plan(plan_path, text=reviewed_bytes.decode("utf-8"))
        evidence_sha = plan["evidence_ref"]["sha256"]
        pack_path = root / TREE / "evidence" / level / f"{slug}.yaml"
        pack_bytes = plan_context.read_tree_file(root, pack_path)
        declared = _declared_pack_path(root / TREE, plan["evidence_ref"]["path"])
        if (
            position != plan["arc_ref"]["position"] or (level, slug) != (plan["level"], plan["slug"])
            or sha256_bytes(pack_bytes) != pack_sha or declared != pack_path
            or not isinstance(evidence_sha, str) or _SHA.fullmatch(evidence_sha) is None
        ):
            raise ValueError("the reviewed plan, position and pack do not match")
        report_plan_hashes = {sha256_bytes(reviewed_bytes): evidence_sha}
        if promoted_sha is not None:
            report_plan_hashes[promoted_sha] = pack_sha
        sections = plan_context.project(root, level, slug, plan)
        outcome = _report_outcome(
            root, level, slug, plan_path, plan, report_plan_hashes, pack_sha, promoted=promoted_sha is not None,
        )
        return lock.yaml_bytes({**sections, "validate_outcome": json_bytes(outcome).decode("utf-8")})
    except PlanReviewError:
        raise
    except plan_context.ContextError as error:
        raise PlanReviewError(error.code, error.message) from error
    except (OSError, PlanError, ValueError, yaml.YAMLError, KeyError, TypeError, AttributeError) as error:
        raise PlanReviewError("shared_context_unavailable", str(error)) from error


def shared_context_problems(
    root: Path, manifest: dict, *, reviewed_bytes: bytes | None = None, promoted_sha: str | None = None
) -> dict[str, str]:
    """Independently compare one manifest's snapshot with the current tree."""
    level, slug = manifest["level"], manifest["slug"]
    inputs = manifest["inputs"]
    entry = inputs["shared_context"]
    try:
        path = plan_context.snapshot_path(state_dir(root, level, slug), entry["sha256"])
        if root / entry["path"] != path:
            raise ValueError("the snapshot path does not match the module and pinned digest")
        snapshot = plan_context.read_snapshot(root, path, entry["sha256"])
        plan = inputs["plan"]
        expected_plan = f"{TREE}/lesson-plans/{level}/{slug}.yaml"
        expected_pack = f"{TREE}/evidence/{level}/{slug}.yaml"
        if plan["path"] != expected_plan or inputs["pack"]["path"] != expected_pack:
            raise ValueError("the plan or pack pin is not at its module path")
        if reviewed_bytes is None:
            reviewed_bytes = plan_context.read_tree_file(root, root / plan["path"])
        if sha256_bytes(reviewed_bytes) != plan["sha256"]:
            raise ValueError("the plan bytes do not hash to its pin")
        live = _project_shared_context(
            root, level, slug, manifest["position"], reviewed_bytes, inputs["pack"]["sha256"], promoted_sha=promoted_sha
        )
        if snapshot != live:
            changes = plan_context.differences(snapshot, live)
            return {f"shared_context.{section}": reason for section, reason in changes.items()} or {
                entry["path"]: "shared_context_changed: snapshot bytes differ from the canonical projection"
            }
        return {}
    except PlanReviewError as error:
        return {path: str(error) for path in error.paths or [entry["path"]]}
    except (OSError, ValueError, yaml.YAMLError, KeyError, TypeError, AttributeError) as error:
        return {entry["path"]: f"shared_context_unavailable: {error}"}


_PLAN_PATH = re.compile(rf"{re.escape(TREE)}/lesson-plans/([^/]+)/([^/_][^/]*)\.yaml")


def _other_plan(path: str, own_plan_rel: str) -> tuple[str, str] | None:
    """(level, slug) when a recorded input is another module's plan, else None.

    A plan-validate report pins every plan at an earlier arc position (rule 4);
    such a plan's own proven promotion (its ``evidence_ref.sha256`` set to the
    pack its review of record pinned, see ``_earlier_plan_proof``) is the one change that does not stale the
    later report. The module's own plan is never excused here: its transition is
    ``plan_transition``, decided against its own manifest of record.
    """
    match = _PLAN_PATH.fullmatch(path)
    if match is None or path == own_plan_rel:
        return None
    try:
        validate_module(match[1], match[2])
    except ValueError:
        return None
    return match[1], match[2]


# --- manifest ----------------------------------------------------------------------------


@functools.cache
def _manifest_schema_validator(version: int) -> Draft202012Validator:
    schema = SCHEMA_V2 if version == 2 else SCHEMA
    return Draft202012Validator(json.loads(schema.read_text(encoding="utf-8")))


def validate_manifest_document(manifest: Any) -> None:
    version = manifest.get("manifest_schema") if isinstance(manifest, dict) else None
    if type(version) is not int or version not in {1, 2}:
        raise PlanReviewError(MANIFEST_INVALID, "unsupported plan-review manifest_schema")
    errors = sorted(_manifest_schema_validator(version).iter_errors(manifest), key=lambda error: error.json_path)
    if errors:
        raise PlanReviewError(MANIFEST_INVALID, "; ".join(f"{e.json_path}: {e.message}" for e in errors))
    try:
        validate_module(manifest["level"], manifest["slug"])
    except ValueError as error:
        raise PlanReviewError(MANIFEST_INVALID, str(error)) from error
    for name, entry in manifest["inputs"].items():
        relative = Path(entry["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise PlanReviewError(MANIFEST_INVALID, f"inputs.{name}.path {entry['path']!r} is not repo-relative")


def manifest_paths(root: Path, level: str, slug: str) -> tuple[Path, Path]:
    directory = state_dir(root, level, slug)
    return directory / MANIFEST_NAME, directory / SIDECAR_NAME


def history_path(root: Path, level: str, slug: str, digest: str) -> Path:
    return state_dir(root, level, slug) / "manifests" / "plan" / f"{digest}.yaml"


def unlink_current(root: Path, level: str, slug: str) -> None:
    for path in manifest_paths(root, level, slug):
        path.unlink(missing_ok=True)


def prior_planned_state(root: Path, level: str, position: int) -> Any:
    """The full prior planned learner state before this position (lesson 1).

    No waiver: a plan review needs every earlier position present, so a missing
    prior plan refuses instead of reviewing against an incomplete state.
    """
    try:
        return planned_state(
            level,
            position,
            1,
            plans_dir=root / TREE / "lesson-plans" / level,
            evidence_dir=root / TREE / "evidence" / level,
        )
    except PlannedStateError as error:
        raise PlanReviewError(LEARNER_STATE_UNAVAILABLE, str(error)) from error


def planned_state_sha256(root: Path, level: str, position: int) -> str:
    """The canonical-JSON identity of :func:`prior_planned_state`."""
    return learner_state_sha256(prior_planned_state(root, level, position))


def _v1_source(root: Path, level: str, slug: str) -> tuple[dict[str, str], bytes | None]:
    """The mapped v1 module's identity block and its activities.yaml bytes (None when there is none)."""
    edition = PREVIOUS_EDITIONS.get(level)
    if edition is None:
        return {"status": "no_previous_edition", "reason": f"level {level} has no previous edition"}, None
    relative = f"{TREE}/{edition}/{slug}/activities.yaml"
    path = root / relative
    if not path.is_file() and not _git_tracks(root, relative):
        return {"status": "absent", "path": relative, "reason": "no v1 activities file for this slug"}, None
    try:
        data = path.read_bytes()
    except OSError as error:
        raise PlanReviewError(
            V1_TOTALS_UNAVAILABLE,
            f"{relative} is tracked by git but cannot be read from the working tree ({error.strerror}); "
            f"a sparse checkout may exclude it (git sparse-checkout add {TREE}/{edition})",
            [relative],
        ) from error
    return {"status": "present", "path": relative, "sha256": sha256_bytes(data)}, data


def _git_tracks(root: Path, relative: str) -> bool:
    """Whether git tracks ``relative`` in the index or at HEAD (sparse-excluded entries included).

    Refuses when git cannot answer: an unknown answer must not be recorded as "no v1 module".
    """
    tracked = False
    for command in (["ls-files", "--", relative], ["ls-tree", "--name-only", "HEAD", "--", relative]):
        try:
            done = subprocess.run(
                ["git", "-C", str(root), *command], capture_output=True, text=True, timeout=30, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise PlanReviewError(
                V1_TOTALS_UNAVAILABLE, f"cannot ask git whether {relative} is tracked: {error}", [relative]
            ) from error
        if done.returncode != 0:
            raise PlanReviewError(
                V1_TOTALS_UNAVAILABLE,
                f"cannot ask git whether {relative} is tracked: {done.stderr.strip() or f'exit {done.returncode}'}",
                [relative],
            )
        tracked = tracked or bool(done.stdout.strip())
    return tracked


def v1_totals_document(root: Path, level: str, slug: str) -> dict[str, Any]:
    """The plan-review v1 totals document of (level, slug); see the module docstring."""
    v1_module, data = _v1_source(root, level, slug)
    document: dict[str, Any] = {"v1_totals_schema": 1, "level": level, "slug": slug, "v1_module": v1_module}
    if data is None:
        document["totals"] = "no_mapped_v1_module"
        return document
    try:
        parsed = yaml.safe_load(data.decode("utf-8"))
        document["v1_module"]["shape"] = (
            "flat list (no placement marker; counted as inline)" if isinstance(parsed, list) else "inline/workbook keys"
        )
        document["totals"] = v1_totals(v1_placements(parsed, v1_module["path"]))
    except (UnicodeDecodeError, yaml.YAMLError, ValueError, AttributeError, TypeError) as error:
        raise PlanReviewError(
            V1_TOTALS_UNAVAILABLE, f"{v1_module['path']} cannot be counted: {error}", [v1_module["path"]]
        ) from error
    return document


def _arc_source_path(root: Path, arc_path: Path) -> Path:
    """The arc source document ``_arc.yaml`` names in ``source.path`` (a repo-relative docs/epics markdown file)."""
    try:
        recorded = yaml.safe_load(arc_path.read_bytes())["source"]["path"]
    except (OSError, yaml.YAMLError, KeyError, TypeError) as error:
        raise PlanReviewError(ARC_UNREADABLE, f"{_relative(root, arc_path)} names no source document") from error
    relative = Path(str(recorded))
    if relative.is_absolute() or ".." in relative.parts or relative.parts[:2] != ("docs", "epics"):
        raise PlanReviewError(
            ARC_UNREADABLE, f"{_relative(root, arc_path)} source.path {recorded!r} is not under docs/epics"
        )
    path = root / relative
    if not path.is_file():
        raise PlanReviewError(INPUT_MISSING, f"input missing: {relative.as_posix()}", [relative.as_posix()])
    return path


def _entry(root: Path, path: Path) -> dict[str, str]:
    try:
        return _input(path, root)
    except FileNotFoundError as error:
        raise PlanReviewError(
            INPUT_MISSING, f"input missing: {_relative(root, path)}", [_relative(root, path)]
        ) from error


def write_plan_manifest(level: str, slug: str, *, repo_root: Path, sources_instance: Any = None) -> tuple[dict, str]:
    """Run pack-verify --strict on the provisional pack, then write the plan-review manifest.

    Refuses (PlanReviewError, and the current manifest pointer is removed so a
    stale one is never read as current) when an input is missing, the
    pack-verify result is not a strict pass, or the plan-validate report is
    not a current provisional pass. Returns (manifest, sha256 of its bytes).
    """
    root = repo_root.resolve()
    load_plan(_guarded(root, root / TREE / "lesson-plans" / level / f"{slug}.yaml", f"{TREE}/lesson-plans"))
    try:
        return _write_plan_manifest(level, slug, root, sources_instance)
    except PlanReviewError:
        unlink_current(root, level, slug)
        raise


def _write_plan_manifest(level: str, slug: str, root: Path, sources_instance: Any) -> tuple[dict, str]:
    plans = root / TREE / "lesson-plans" / level
    evidence = root / TREE / "evidence" / level
    directory = state_dir(root, level, slug)
    plan_path = plans / f"{slug}.yaml"
    pack_path = evidence / f"{slug}.yaml"
    words_path = evidence / "_words.yaml"
    files = {
        "plan": plan_path,
        "pack": pack_path,
        "pack_lock": Path(f"{pack_path}.lock"),
        "words": words_path,
        "words_lock": Path(f"{words_path}.lock"),
        "arc": plans / "_arc.yaml",
        "decisions": plans / "_decisions.yaml",
        "scope": plans / "_scope" / f"{slug}.yaml",
        "grammar": plans / "_grammar.yaml",
        "validate_report": directory / VALIDATE_REPORT_NAME,
        "requirements": root / REQUIREMENTS_REL,
    }
    missing = [_relative(root, path) for path in files.values() if not path.is_file()]
    if missing:
        raise PlanReviewError(INPUT_MISSING, "input missing: " + ", ".join(missing), missing)
    files["arc_source"] = _arc_source_path(root, files["arc"])

    try:
        plan = load_plan(plan_path)
        position = plan["arc_ref"]["position"]
        declared = _declared_pack_path(root / TREE, plan["evidence_ref"]["path"])
    except (PlanError, KeyError, TypeError) as error:
        raise PlanReviewError(PLAN_UNREADABLE, f"{_relative(root, plan_path)}: {error}") from error
    if declared != pack_path.resolve():
        raise PlanReviewError(
            PACK_PATH_MISMATCH,
            f"evidence_ref.path resolves to {declared}, not the module pack {_relative(root, pack_path)} "
            "that pack-verify checks",
        )

    pack_before = (file_sha256(pack_path), file_sha256(files["pack_lock"]))
    try:
        result = verify_pack_strict(
            level, slug, evidence_dir=evidence, plans_dir=plans, sources_instance=sources_instance, repo_root=root
        )
    except (OSError, sqlite3.Error) as error:
        raise PlanReviewError(PACK_VERIFY_REFUSED, f"pack-verify --strict could not run: {error}") from error
    if (file_sha256(pack_path), file_sha256(files["pack_lock"])) != pack_before:
        raise PlanReviewError(PACK_CHANGED_DURING_VERIFY, f"{_relative(root, pack_path)} changed while pack-verify ran")
    report_path = _guarded(root, directory / PACK_VERIFY_REPORT_NAME)
    document = pack_verify_report(
        level,
        slug,
        result,
        {"path": _relative(root, pack_path), "sha256": pack_before[0]},
        {"path": _relative(root, files["pack_lock"]), "sha256": pack_before[1]},
    )
    lock.atomic_write(report_path, json_bytes(document), mode=0o600)
    files["pack_verify_report"] = report_path

    problems = pack_verify_problems(root, level, slug, report_path)
    if problems:
        raise PlanReviewError(
            PACK_VERIFY_REFUSED,
            "pack-verify --strict is not a pass over the current pack: "
            + "; ".join(f"{path} ({why})" for path, why in sorted(problems.items())),
            list(problems),
        )
    for name in ("pack", "words"):
        if not lock.check(files[name]):
            raise PlanReviewError(
                LOCK_MISMATCH, f"{_relative(root, files[name])} disagrees with its lock", [_relative(root, files[name])]
            )
    plan_bytes = plan_context.read_tree_file(root, plan_path)
    content = _project_shared_context(root, level, slug, position, plan_bytes, pack_before[0])
    context_sha = sha256_bytes(content)
    context_path = plan_context.snapshot_path(directory, context_sha)
    try:
        if _guarded(root, context_path) != context_path:
            raise ValueError("the snapshot path is not a literal checkout file")
        if context_path.exists() and context_path.read_bytes() != content:
            raise ValueError("content-addressed snapshot collision")
        if not context_path.exists() or not lock.check(context_path):
            lock.write(context_path, content)
        plan_context.read_snapshot(root, context_path, context_sha)
    except (OSError, ValueError) as error:
        raise PlanReviewError("shared_context_unavailable", str(error)) from error
    files["shared_context"] = context_path
    state = prior_planned_state(root, level, position)
    state_path = _guarded(root, directory / LEARNER_STATE_NAME)
    try:
        materialize_learner_state(state_path, learner_state_document(state), root)
    except (OSError, ValueError) as error:
        raise PlanReviewError(
            LEARNER_STATE_UNAVAILABLE, f"cannot write {_relative(root, state_path)}: {error}"
        ) from error
    files["learner_state"] = state_path

    if level != "a1":
        totals_path = _guarded(root, directory / V1_TOTALS_NAME)
        try:
            lock.write(totals_path, lock.yaml_bytes(v1_totals_document(root, level, slug)))
        except OSError as error:
            raise PlanReviewError(V1_TOTALS_UNAVAILABLE, f"cannot write {_relative(root, totals_path)}: {error}") from error
        files["v1_totals"] = totals_path

    manifest = {
        "manifest_schema": 2,
        "kind": "plan",
        "level": level,
        "slug": slug,
        "position": position,
        "inputs": {
            name: _entry(root, files[name]) for name in SCOPED_INPUT_NAMES
            if name in files or name not in OPTIONAL_INPUT_NAMES
        },
        "learner_state": {"sha256": learner_state_sha256(state), "source": "planned_state"},
    }
    if (
        manifest["inputs"]["plan"]["sha256"] != sha256_bytes(plan_bytes)
        or tuple(manifest["inputs"][key]["sha256"] for key in ("pack", "pack_lock")) != pack_before
    ):
        raise PlanReviewError(INPUTS_CHANGED_SINCE_REVIEW, "the plan or pack changed while writing the manifest")
    validate_manifest_document(manifest)
    content = lock.yaml_bytes(manifest)
    digest = sha256_bytes(content)
    history = _guarded(root, history_path(root, level, slug, digest))
    if history.exists():
        if history.read_bytes() != content:
            raise PlanReviewError(
                MANIFEST_COLLISION, f"content-addressed manifest collision: {_relative(root, history)}"
            )
    else:
        lock.atomic_write(history, content)
    current, sidecar = (_guarded(root, path) for path in manifest_paths(root, level, slug))
    lock.atomic_write(current, content)
    lock.atomic_write(sidecar, f"{digest}\n".encode("ascii"))
    return manifest, digest


# --- freshness ---------------------------------------------------------------------------


@dataclass
class Freshness:
    """Whether a manifest's inputs still describe the tree.

    ``state`` is ``fresh`` (every input unchanged), ``promoted`` (every input
    unchanged except the plan, whose evidence_ref.sha256 transition the
    promotion receipt proves) or ``stale``; ``stale`` maps each offending path
    to why.
    """

    state: str
    stale: dict[str, str] = field(default_factory=dict)


def _read_receipt(directory: Path) -> dict | None:
    path = directory / RECEIPT_NAME
    if not path.is_file():
        return None
    try:
        data = yaml.safe_load(path.read_bytes())
    except (OSError, yaml.YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def _receipt_proof(
    root: Path, level: str, slug: str, reviewed_sha: str, live_plan: bytes | None, manifest_sha: str
) -> tuple[bool, str]:
    """(proved, why not): the promotion receipt of (level, slug) proves the live plan is the
    plan whose hash is ``reviewed_sha`` plus the pack hash, and nothing else.

    ``manifest_sha`` binds the receipt to the module's own manifest of record, whose
    pinned pack ``plan_review_freshness`` checks against the tree. An earlier plan a
    later plan-validate report pinned is proven by ``_earlier_plan_proof`` instead.
    """
    directory = state_dir(root, level, slug)
    receipt = _read_receipt(directory)
    if receipt is None:
        return False, "no promotion receipt"
    if receipt.get("manifest_sha256") != manifest_sha:
        return False, "the promotion receipt belongs to another manifest"
    full_keys = {"review_access", "reviewer_model", "reviewer_family", "harness"}
    expected_keys = set(_RECEIPT_KEYS) | (full_keys if receipt.get("review_access") == "full" else set())
    if set(receipt) != expected_keys or not all(isinstance(receipt[key], str) for key in expected_keys):
        return False, "the promotion receipt is malformed"
    if receipt["reviewed_plan_sha256"] != reviewed_sha:
        return False, "the promotion receipt does not map the reviewed plan hash"
    if live_plan is None or receipt["promoted_plan_sha256"] != sha256_bytes(live_plan):
        return False, "the plan is not the plan the promotion receipt recorded"
    pack_path = root / TREE / "evidence" / level / f"{slug}.yaml"
    if not pack_path.is_file() or receipt["pack_sha256"] != file_sha256(pack_path):
        return False, "the pack is not the pack the promotion receipt recorded"
    why = _reviewed_copy_problem(directory, reviewed_sha, receipt["pack_sha256"], live_plan)
    return not why, why


def _reviewed_copy_problem(directory: Path, reviewed_sha: str, pack_sha: str, live_plan: bytes) -> str:
    """Why the live plan is not the stored reviewed copy promoted to ``pack_sha`` ('' when it is)."""
    reviewed_copy = directory / f"plan-reviewed.{reviewed_sha}.yaml"
    if not reviewed_copy.is_file() or sha256_bytes(reviewed_copy.read_bytes()) != reviewed_sha:
        return "the reviewed plan copy is missing or altered"
    try:
        expected = promoted_plan_bytes(reviewed_copy.read_bytes(), pack_sha)
    except PlanReviewError:
        return "the reviewed plan copy cannot be promoted"
    if expected != live_plan:
        return "the plan differs from the reviewed plan in more than evidence_ref.sha256"
    return ""


def receipt_identity(review: dict) -> dict[str, str]:
    """The reviewer identity a promotion receipt carries, taken from the review of record."""
    if review.get("access") != "full":
        return {}
    return {
        "review_access": "full",
        "reviewer_model": review["reviewer_model"],
        "reviewer_family": review["reviewer_family"],
        "harness": review["harness"],
    }


def _instant(value: Any) -> datetime | None:
    """A UTC instant in the canonical form plan-promote writes (``YYYY-MM-DDTHH:MM:SS+00:00``), else None."""
    try:
        moment = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    if moment.utcoffset() != timedelta(0) or moment.isoformat(timespec="seconds") != value:
        return None
    return moment


def _earlier_plan_proof(root: Path, level: str, slug: str, recorded: str, live_plan: bytes | None) -> tuple[bool, str]:
    """(proved, why not): an earlier plan a later plan-validate report pinned at ``recorded`` was
    promoted exactly as its own review of record allows, and nothing else changed.

    The proof is the earlier module's review of record (APPROVE, ``manifest_sha256``,
    ``attempt_id``) and the stored manifest of record that hash names. The reviewed
    plan hash and the pack hash come from that manifest, never from the receipt: the
    report's recorded plan must be the reviewed plan, the current pack and lock must be
    the pinned ones, and the live plan must be the reviewed copy with only
    ``evidence_ref.sha256`` set to the pinned pack hash. The receipt must say exactly
    that — the manifest hash, attempt id and reviewer identity of the review of record,
    the reviewed, promoted and pinned pack hashes — with a canonical ``promoted_at``
    no earlier than the review's ``validated_at`` (when recorded) and not in the future.
    A receipt is evidence only of what the manifest of record already pins.
    """
    try:
        review = read_review(root, level, slug)
        manifest_sha = review["manifest_sha256"]
        manifest = load_manifest_of_record(root, level, slug, manifest_sha)
    except PlanReviewError as error:
        return False, f"no approved review of record for the promotion ({error.message})"
    plan_rel = f"{TREE}/lesson-plans/{level}/{slug}.yaml"
    pack_rel = f"{TREE}/evidence/{level}/{slug}.yaml"
    pinned = manifest["inputs"]
    if (manifest["level"], manifest["slug"]) != (level, slug) or pinned["plan"]["path"] != plan_rel:
        return False, "the manifest of record belongs to another module"
    if pinned["plan"]["sha256"] != recorded:
        return False, "the review of record approved another plan than the one the plan-validate report read"
    pack_sha = pinned["pack"]["sha256"]
    for key, rel in (("pack", pack_rel), ("pack_lock", f"{pack_rel}.lock")):
        if pinned[key]["path"] != rel or current_sha(root, rel) != pinned[key]["sha256"]:
            return False, f"the {key} is not the {key} the review of record pinned"
    if not lock.check(root / pack_rel):
        return False, "the pack bytes disagree with their lock"
    if live_plan is None:
        return False, "the plan is missing"

    directory = state_dir(root, level, slug)
    receipt = _read_receipt(directory)
    if receipt is None:
        return False, "no promotion receipt"
    expected = {
        "manifest_sha256": manifest_sha,
        "reviewed_plan_sha256": recorded,
        "promoted_plan_sha256": sha256_bytes(live_plan),
        "pack_sha256": pack_sha,
        "attempt_id": review["attempt_id"],
        **receipt_identity(review),
    }
    if set(receipt) != {*expected, "promoted_at"}:
        return False, "the promotion receipt is malformed"
    differing = sorted(key for key, value in expected.items() if receipt[key] != value)
    if differing:
        return False, "the promotion receipt disagrees with the review of record on " + ", ".join(differing)
    promoted_at = _instant(receipt["promoted_at"])
    floor = _instant(review["validated_at"]) if "validated_at" in review else datetime.min.replace(tzinfo=UTC)
    if promoted_at is None or floor is None or not floor <= promoted_at <= datetime.now(UTC):
        return False, "the promotion receipt's promoted_at is not a time between the review of record and now"
    why = _reviewed_copy_problem(directory, recorded, pack_sha, live_plan)
    return not why, why


def plan_review_freshness(root: Path, manifest: dict, manifest_sha: str) -> Freshness:
    """Re-check every manifest input, both reports' recorded inputs, the pack and words
    against their locks, the planned learner-state hash, and the v1 source the v1
    totals document records.

    A plan hash change requires a proven promotion receipt (see
    ``_receipt_proof``). Such an A1 promotion can also retain pins across the
    exact choice contract revision. An optional input a manifest omits is not
    checked: the review of record never saw it.
    """
    root = root.resolve()
    level, slug = manifest["level"], manifest["slug"]
    stale: dict[str, str] = {}
    inputs = manifest["inputs"]

    scoped = manifest["manifest_schema"] == 2
    plan_entry = inputs["plan"]
    plan_file = root / plan_entry["path"]
    if scoped:
        try:
            live_plan = plan_context.read_tree_file(root, plan_file)
        except (OSError, ValueError) as error:
            live_plan = None
            stale[plan_entry["path"]] = f"shared_context_unavailable: {error}"
    else:
        live_plan = plan_file.read_bytes() if plan_file.is_file() else None
    proved, why = _receipt_proof(root, level, slug, plan_entry["sha256"], live_plan, manifest_sha)
    if scoped and proved:
        proved, why = _earlier_plan_proof(root, level, slug, plan_entry["sha256"], live_plan)
    promoted = proved
    if live_plan is None:
        stale.setdefault(plan_entry["path"], "missing")
    elif not proved and sha256_bytes(live_plan) != plan_entry["sha256"]:
        stale.setdefault(plan_entry["path"], f"changed since the manifest ({why})")

    for name in SCOPED_INPUT_NAMES if scoped else INPUT_NAMES:
        if name in {"plan", "shared_context"} or (name in OPTIONAL_INPUT_NAMES and name not in inputs):
            continue
        entry = inputs[name]
        actual = current_sha(root, entry["path"])
        if actual is None:
            stale.setdefault(entry["path"], "missing")
        elif actual != entry["sha256"] and not (
            level == "a1" and promoted and _a1_revision_pin_matches(entry["path"], entry["sha256"], actual)
        ):
            stale.setdefault(entry["path"], "changed since the manifest")

    pack_rel = f"{TREE}/evidence/{level}/{slug}.yaml"
    words_rel = f"{TREE}/evidence/{level}/_words.yaml"
    for rel in (pack_rel, words_rel):
        if not (root / rel).is_file():
            stale.setdefault(rel, "missing")
        elif not lock.check(root / rel):
            stale.setdefault(rel, "its bytes disagree with its lock")

    directory = state_dir(root, level, slug)
    if scoped:
        if live_plan is not None and plan_entry["path"] not in stale:
            try:
                reviewed = (
                    plan_context.read_tree_file(root, directory / f"plan-reviewed.{plan_entry['sha256']}.yaml")
                    if promoted else live_plan
                )
                stale.update(shared_context_problems(
                    root, manifest, reviewed_bytes=reviewed,
                    promoted_sha=sha256_bytes(live_plan) if promoted else None,
                ))
            except (OSError, ValueError) as error:
                stale["shared_context"] = f"shared_context_unavailable: {error}"
    else:
        transition = (plan_entry["path"], plan_entry["sha256"]) if promoted else None
        for path, reason in validate_report_problems(
            root, level, slug, directory / VALIDATE_REPORT_NAME, plan_transition=transition
        ).items():
            stale.setdefault(path, reason)
    for path, reason in pack_verify_problems(root, level, slug, directory / PACK_VERIFY_REPORT_NAME).items():
        stale.setdefault(path, reason)

    try:
        state_sha = planned_state_sha256(root, level, manifest["position"])
    except PlanReviewError as error:
        stale.setdefault("learner_state", f"cannot be recomputed ({error.message})")
    else:
        if state_sha != manifest["learner_state"]["sha256"]:
            stale.setdefault("learner_state", "the planned learner state changed since the manifest")

    if "v1_totals" in inputs:
        why = _v1_source_problem(root, level, slug, inputs["v1_totals"]["path"])
        if why:
            stale.setdefault("v1_totals", why)

    if stale:
        return Freshness("stale", stale)
    return Freshness("promoted" if promoted else "fresh")


def _v1_source_problem(root: Path, level: str, slug: str, totals_rel: str) -> str:
    """Why the v1 source the pinned totals document records no longer describes the tree ('' when it does)."""
    try:
        recorded = yaml.safe_load((root / totals_rel).read_bytes())["v1_module"]
    except (OSError, yaml.YAMLError, KeyError, TypeError):
        return "the v1 totals document cannot be read"
    try:
        live = _v1_source(root, level, slug)[0]
    except PlanReviewError as error:
        return f"the mapped v1 module cannot be checked ({error.message})"
    if {key: recorded.get(key) for key in live} != live or set(recorded) - set(live) - {"shape"}:
        return "the mapped v1 module changed since the manifest"
    return ""


def load_manifest_of_record(root: Path, level: str, slug: str, digest: str) -> dict:
    """The immutable history copy of a manifest, verified against its content address."""
    path = history_path(root, level, slug, digest)
    try:
        content = path.read_bytes()
    except OSError as error:
        raise PlanReviewError(
            MANIFEST_HASH_MISMATCH, f"no manifest {digest} in the history", [_relative(root, path)]
        ) from error
    if sha256_bytes(content) != digest:
        raise PlanReviewError(
            MANIFEST_HASH_MISMATCH, f"{_relative(root, path)} does not hash to its name", [_relative(root, path)]
        )
    manifest = yaml.safe_load(content)
    validate_manifest_document(manifest)
    return manifest


def read_review(root: Path, level: str, slug: str) -> dict:
    """plan-review.yaml (written by the future R2b record step): the three fields read here are
    ``verdict``, ``manifest_sha256`` and ``attempt_id``."""
    path = state_dir(root, level, slug) / REVIEW_NAME
    if not path.is_file():
        raise PlanReviewError(
            REVIEW_MISSING, f"no plan review of record: {_relative(root, path)}", [_relative(root, path)]
        )
    try:
        review = yaml.safe_load(path.read_bytes())
    except yaml.YAMLError as error:
        raise PlanReviewError(REVIEW_MISSING, f"{_relative(root, path)} is not valid YAML: {error}") from error
    if not isinstance(review, dict) or not _SHA.fullmatch(str(review.get("manifest_sha256", ""))):
        raise PlanReviewError(REVIEW_MISSING, f"{_relative(root, path)} carries no manifest_sha256")
    if review.get("verdict") != "APPROVE":
        raise PlanReviewError(REVIEW_NOT_APPROVED, f"the plan review verdict is {review.get('verdict')!r}, not APPROVE")
    if not isinstance(review.get("attempt_id"), str) or not review["attempt_id"]:
        raise PlanReviewError(REVIEW_MISSING, f"{_relative(root, path)} carries no attempt_id")
    return review


def plan_review_status(level: str, slug: str, *, repo_root: Path) -> dict[str, Any]:
    """The state of the plan review of record.

    ``unreviewed`` (no review file), ``not_approved``, ``reviewed_pending_promotion``
    (APPROVE, every input unchanged, plan not yet promoted), ``reviewed_promoted``
    (APPROVE and the receipt-proven plan transition) or ``stale`` (with every
    changed path). Only the two ``reviewed_*`` states are a plan review a build may rely on.
    """
    root = repo_root.resolve()
    try:
        review = read_review(root, level, slug)
    except PlanReviewError as error:
        state = {REVIEW_MISSING: "unreviewed", REVIEW_NOT_APPROVED: "not_approved"}[error.code]
        return {"state": state, "reason": error.message, "stale": {}}
    digest = review["manifest_sha256"]
    try:
        manifest = load_manifest_of_record(root, level, slug, digest)
    except PlanReviewError as error:
        return {
            "state": "stale",
            "reason": error.message,
            "stale": {path: "manifest of record unavailable" for path in error.paths},
        }
    freshness = plan_review_freshness(root, manifest, digest)
    if freshness.state == "stale":
        return {"state": "stale", "manifest_sha256": digest, "stale": dict(sorted(freshness.stale.items()))}
    state = "reviewed_promoted" if freshness.state == "promoted" else "reviewed_pending_promotion"
    status = {"state": state, "manifest_sha256": digest, "attempt_id": review["attempt_id"], "stale": {}}
    if review.get("access") == "full":
        status["review_access"] = "full"
    return status
