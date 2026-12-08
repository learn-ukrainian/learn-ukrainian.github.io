"""The fix loop (#8430 r4): layer assignment, budgets, dependency closure, the module verdict.

Reads the findings database (``lu_machinery.review.findings_db``), the engine's provenance file
``lesson-<n>.provenance.yaml`` and closure file ``module.closure.yaml``, and prints a
report for the driver. It performs no repair and takes no automatic branch:

* **Layer of a finding** — from provenance, never from substrings. A defective span the
  engine printed from a record is that record's layer (``pack`` or ``word_store``), except
  the ``incorrect`` side of an ``E-`` record and a writer-typed distractor
  (``option_origin: writer_typed`` with ``is_key: false``), which are defective by design
  and never blamed (layer ``not_blamed``). ``plan_defect`` -> ``plan``; ``evidence_gap`` ->
  ``pack_builder``; ``engine_or_gate`` -> ``engine``; writer prose or an absence finding ->
  ``regenerate_lesson``; several layers implicated -> ``mixed``; a location provenance cannot
  place -> ``unlocated`` (the driver decides).
* **Signal** — the same ``dimension`` + ``sub_dimension`` in two or more lessons of a module.
  Printed; the driver decides whether the style card or the prompt is the cause.
* **Budgets** — counted against ``(level, slug, lesson n)`` in the database, so a change of
  plan, pack, card or prompt never resets them. Every terminal path is named ``operator``.
* **Closure** — regenerating lesson k makes lessons k+1..N (the recap included) stale.
* **Module verdict** — ``module-verdict.yaml``, computed from the lesson verdicts of record,
  the open settle items and the plan's promotion state. A module with an open settle item
  is never APPROVE. ``compute_and_write_module_verdict`` computes and publishes it inside one
  ``BEGIN IMMEDIATE`` transaction, so a writer that would land between the two (a review failure,
  a settle outcome, an operator decision) is held off until the transaction commits, landing after
  it instead: the transaction guarantees the file is written from one consistent, complete read of
  that state, not that the file stays fresh forever after (it is a tracked file, read outside the
  transaction, on its own schedule). ``input_fingerprint`` records the sha256 of every column of
  every database row and file the computation read, canonical and independent of ordering or
  ``computed_at`` (#8774 r6: no column is hand-picked, so a row field the verdict logic starts
  reading later is covered without a matching edit to the fingerprint);
  ``fixloop verdict --check`` (``module_verdict_problems``) recomputes it and refuses a file whose
  verdict, holds or fingerprint disagree with a fresh recomputation — the gate a module build wires
  in before it lands, so a stale ``APPROVE`` a later failure superseded is never trusted (#8774 r5).
  ``scripts.build.build_arc_landing`` runs this same check before trusting a module's ``APPROVE``
  toward the ``reviewed`` landing state, when a findings database is present to check against
  (#8774 r6; see that module's docstring).
* **Projections** — the database is the source of truth. ``lesson-<n>.verdict.yaml`` and
  ``plan-review.yaml`` are projections of the latest accepted first-seat attempt of their target
  (highest ``attempts.seq``). A missing or disagreeing file is stale: the module is HOLD
  (``verdict_projection_stale``) until ``--repair-projections`` rewrites it from the database.
* **Current manifest** — established, never asserted (``establish_current_manifest``): the
  ``.manifest.sha256`` sidecar is a 64-hex digest, the lesson's manifest file exists and hashes to exactly
  that digest, and the manifest is fresh (``changed_inputs`` reports nothing). Otherwise the module holds
  with ``current_manifest_unknown`` (no, garbage or unmatched sidecar, missing manifest) or
  ``current_manifest_stale`` (an input changed); the module verdict, ``close_moot_items`` and ``record`` all use
  that one function. ``close_moot_items`` is the one moot-close step (older open settle items of a target whose
  current manifest has an accepted attempt); ``record``, its replay and ``--repair-projections`` all run it, so it
  is idempotent and no single moment decides it.
* **A verdict counts only on the current manifest** — a lesson counts toward APPROVE only when its latest accepted
  verdict's ``manifest_sha256`` **equals** the established current digest; otherwise the module holds with
  ``review_on_superseded_manifest`` naming the lesson and both digests. The closure file is an input to dependency
  staleness only, never to this comparison. The second-seat agreement is looked up on that same digest.
* **Second seat** — a lesson the sampling rule selects (``second_seat.selected``, ``second_seat_divisor``) needs an
  ``agreement`` row for its **current** manifest before the module can be APPROVE; otherwise it holds with
  ``second_seat_pending``. A recorded disagreement takes the settle-item path.
* **The findings database** lives in ``batch_state/review-findings/`` under the configured
  durable state root (``findings_db.batch_root``), shared by every worktree of the repository, so a budget
  or settle item recorded from one worktree is the same one every other worktree reads.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path
from typing import Any, NamedTuple

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection
except ModuleNotFoundError as exc:
    if exc.name != "scripts":
        raise
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection  # type: ignore[no-redef]

import yaml
from jsonschema import Draft202012Validator
from lu_machinery.review import findings_db, second_seat

from scripts.build.fresh import plan_manifest as pm
from scripts.build.fresh.manifest import changed_inputs
from scripts.build.fresh.path_guard import checked_existing_path
from scripts.curriculum.evidence import lock
from scripts.review.validate.validate import fold_quote

REPO_ROOT = Path(__file__).resolve().parents[2]
TREE = "curriculum/l2-uk-en"
PROVENANCE_SCHEMA = REPO_ROOT / "schemas" / "lesson-provenance-v1.schema.json"
CLOSURE_SCHEMA = REPO_ROOT / "schemas" / "module-closure-v1.schema.json"
LIVE_STATUSES = frozenset({"active", "persisting"})

# Layers (see the module docstring).
PACK, WORD_STORE, PLAN, PACK_BUILDER, ENGINE = "pack", "word_store", "plan", "pack_builder", "engine"
REGENERATE, MIXED, NOT_BLAMED, UNLOCATED = "regenerate_lesson", "mixed", "not_blamed", "unlocated"
RECORD_LAYER = {
    "word": WORD_STORE,
    "quote": PACK,
    "example": PACK,
    "exercise_text": PACK,
    "error": PACK,
    "note": PACK,
    "video": PACK,
    "resource": PACK,
    "image": PACK,
    "inventory_letter": PLAN,
}

# Terminal transitions: every path ends at the operator.
TERMINAL = "operator"
REASON_REVISE = "revise_budget_exhausted"
REASON_REGENERATIONS = "regeneration_budget_exhausted"
REASON_REVIEW_FAILURE = "review_failure_after_fallback"
REASON_SETTLE = "settle_needs_operator"
REASON_UNSUPPORTED_LESSONS = "unsupported_claim_in_three_lessons"
REASON_DISPUTED = "verdict_disputed"

HOLD_PROJECTION_STALE = "verdict_projection_stale"
HOLD_CURRENT_MANIFEST_UNKNOWN = "current_manifest_unknown"
HOLD_CURRENT_MANIFEST_STALE = "current_manifest_stale"
HOLD_REVIEW_ON_SUPERSEDED_MANIFEST = "review_on_superseded_manifest"
HOLD_SECOND_SEAT_PENDING = "second_seat_pending"
HOLD_AGREEMENT_AMBIGUOUS = findings_db.AGREEMENT_AMBIGUOUS
PROJECTION_FIELDS = ("verdict", "attempt_id", "manifest_sha256", "validated_at")

MODULE_VERDICT_NAME = "module-verdict.yaml"
MODULE_VERDICT_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Fresh module verdict (computed by scripts.review.fixloop)",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "module_verdict_schema",
        "level",
        "slug",
        "verdict",
        "computed_at",
        "input_fingerprint",
        "plan",
        "lessons",
        "settle_items",
        "holds",
        "terminal",
    ],
    "properties": {
        "module_verdict_schema": {"const": 1},
        "level": {"type": "string", "minLength": 1},
        "slug": {"type": "string", "minLength": 1},
        "verdict": {"enum": ["APPROVE", "REVISE", "HOLD"]},
        "computed_at": {"type": "string", "minLength": 1},
        "input_fingerprint": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "plan": {"type": "object", "required": ["state"], "properties": {"state": {"type": "string"}}},
        "lessons": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["n", "kind", "state", "verdict", "attempt_id", "manifest_sha256", "validated_at", "stale"],
                "properties": {
                    "n": {"type": "integer", "minimum": 1},
                    "kind": {"enum": ["lesson", "recap"]},
                    "state": {"enum": ["current", "stale", "unreviewed"]},
                    "verdict": {"enum": ["APPROVE", "REVISE", None]},
                    "attempt_id": {"type": ["string", "null"]},
                    "manifest_sha256": {"type": ["string", "null"]},
                    "validated_at": {"type": ["string", "null"]},
                    "stale": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "settle_items": {
            "type": "object",
            "additionalProperties": False,
            "required": ["open", "waiting_for_operator", "supported_defect_pending"],
            "properties": {
                key: {"type": "array", "items": {"type": "object"}}
                for key in ("open", "waiting_for_operator", "supported_defect_pending")
            },
        },
        "holds": {"type": "array", "items": {"type": "object", "required": ["code", "detail"]}},
        "terminal": {"type": "array", "items": {"type": "object", "required": ["transition", "reason"]}},
    },
}


class FixLoopError(Exception):
    """The loop cannot be computed (missing plan, unreadable closure, a budget that forbids the step)."""


class ProvenanceError(FixLoopError):
    """A provenance file is missing or does not conform to lesson-provenance-v1."""


class TerminalTransition(FixLoopError):
    """A budget is spent: the module goes to the operator instead of another round."""

    def __init__(self, reason: str, detail: str) -> None:
        self.reason, self.detail = reason, detail
        super().__init__(f"{TERMINAL}: {reason}: {detail}")


# --- paths --------------------------------------------------------------------------------


def state_dir(root: Path, level: str, slug: str) -> Path:
    return pm.state_dir(Path(root).resolve(), level, slug)


def plan_lessons(root: Path, level: str, slug: str) -> list[dict[str, Any]]:
    """The module's lessons (``n`` and ``kind``) as its plan lists them."""
    path = Path(root).resolve() / TREE / "lesson-plans" / level / f"{slug}.yaml"
    from scripts.curriculum.validate.loader import load_plan

    plan = load_plan(path)
    try:
        lessons = plan["lessons"]
        return [{"n": int(item["n"]), "kind": "recap" if item.get("kind") == "recap" else "lesson"} for item in lessons]
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError) as error:
        raise FixLoopError(f"the plan of {level}/{slug} is unreadable: {error}") from error


# --- verdict files: projections of the database -------------------------------------------------


def projection_name(kind: str, n: int | None) -> str:
    return f"lesson-{n}.verdict.yaml" if kind == "lesson" else pm.REVIEW_NAME


def projection_document(attempt: sqlite3.Row) -> dict[str, Any]:
    """What the verdict file of a target holds: the latest accepted attempt's own fields."""
    document = {name: attempt[name] for name in PROJECTION_FIELDS}
    if attempt["access"] == "full":
        document.update({name: attempt[name] for name in ("access", "reviewer_model", "reviewer_family", "harness")})
    return document


def projection_problem(directory: Path, kind: str, n: int | None, latest: sqlite3.Row | None) -> str | None:
    """Why the verdict file of a target is not the projection of its latest accepted attempt; None when it is."""
    name = projection_name(kind, n)
    path = Path(directory) / name
    if latest is None:
        return f"{name} exists but the database holds no accepted attempt for it" if path.exists() else None
    of_record = f"the latest accepted attempt is {latest['attempt_id']} ({latest['verdict']})"
    if not path.is_file():
        return f"{name} is missing; {of_record}"
    try:
        record = yaml.safe_load(path.read_bytes())
    except yaml.YAMLError:
        record = None
    if record != projection_document(latest):
        seen = (
            f"{record.get('verdict')} of {record.get('attempt_id')}" if isinstance(record, dict) else "nothing usable"
        )
        return f"{name} holds {seen}, but {of_record}"
    return None


def publish_projection(
    conn: SQLiteConnection, root: Path, level: str, slug: str, kind: str, n: int | None,
    *, canary_dir: Path | None = None,
) -> Path | None:
    """Write the verdict file of a target from the database (temp file + atomic rename); None with no accepted attempt.

    Call it after the attempt is committed. The latest attempt is read under the database's write
    lock, so two publishers cannot leave the older attempt in the file: the last one to write has
    read the last committed row.
    """
    directory = canary_dir or state_dir(root, level, slug)
    boundary = directory.relative_to(root) if canary_dir else f"{TREE}/evidence"
    with findings_db.transaction(conn):  # a mutex only: nothing here changes a row
        latest = findings_db.latest_accepted(conn, level, slug, kind, n)
        if latest is None:
            return None
        path = checked_existing_path(Path(root).resolve(), directory / projection_name(kind, n), boundary)
        lock.atomic_write(path, lock.yaml_bytes(projection_document(latest)))
    return path


class CurrentManifest(NamedTuple):
    """Whether a target's current manifest is established: its digest, or the hold code and the reason it is not."""

    digest: str | None
    hold: str | None = None
    detail: str = ""


def establish_current_manifest(
    root: Path, directory: Path, kind: str, n: int | None, closure: dict[str, Any] | None = None
) -> CurrentManifest:
    """Establish (never assume) the manifest the engine currently points at for a target.

    Established only when the ``.manifest.sha256`` sidecar is a 64-hex digest, the target's current
    manifest file exists and hashes to exactly that digest, and (a lesson) the manifest is fresh: none of
    the files it pins changed (``changed_inputs``, the engine's own freshness). When the engine's closure
    is at hand it must not report the lesson's current manifest as none either. Otherwise ``current_manifest_unknown``
    (no, garbage or unmatched sidecar, missing manifest) or ``current_manifest_stale`` (inputs changed).
    One function for the module verdict, ``close_moot_items`` and ``record``: a target that is not established is
    never approved and never has its older settle items closed on a guess. A plan manifest's freshness is the plan
    review's own (``plan_review_status``), so only its identity is established here.
    """
    lesson = kind == "lesson"
    name = f"lesson-{n}" if lesson else "plan-review"
    unknown = HOLD_CURRENT_MANIFEST_UNKNOWN
    try:
        digest = (Path(directory) / (f"{name}.manifest.sha256")).read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return CurrentManifest(None, unknown, f"{name} has no readable manifest sidecar")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        return CurrentManifest(None, unknown, f"the manifest sidecar of {name} is not a sha256 digest")
    manifest_path = Path(directory) / (f"{name}.manifest.yaml")
    try:
        content = manifest_path.read_bytes()
    except OSError:
        return CurrentManifest(None, unknown, f"the current manifest of {name} is missing")
    if pm.sha256_bytes(content) != digest:
        return CurrentManifest(None, unknown, f"the current manifest of {name} does not hash to its sidecar")
    if lesson:
        if closure is not None:
            entry = next((item for item in closure["lessons"] if item["n"] == n), None)
            if entry is None or entry["current_manifest_sha256"] is None:
                return CurrentManifest(None, unknown, f"the closure reports no current manifest for {name}")
        try:
            document = yaml.safe_load(content)
            changed = changed_inputs(document, Path(root))
        except (yaml.YAMLError, AttributeError, TypeError, KeyError) as error:
            return CurrentManifest(None, unknown, f"the current manifest of {name} is unusable: {error}")
        if changed:
            named = ", ".join(f"{item['input']} ({item['entry']['path']})" for item in changed)
            return CurrentManifest(
                None, HOLD_CURRENT_MANIFEST_STALE, f"{name}: inputs changed since the manifest: {named}"
            )
    return CurrentManifest(digest)


def _readable_closure(directory: Path) -> dict[str, Any] | None:
    try:
        return read_closure(directory)
    except (OSError, ValueError, yaml.YAMLError):
        return None


def close_moot_items(
    conn: SQLiteConnection,
    root: Path,
    directory: Path,
    level: str,
    slug: str,
    kind: str,
    n: int | None,
    *,
    moment: str,
) -> tuple[list[int], CurrentManifest]:
    """Close the target's older open settle items as moot when its current manifest has an accepted attempt.

    The one place ``moot_superseded`` is decided: ``record``, its replay and ``verdict --repair-projections``
    all run it, so it is idempotent (an item closed once is not open again) and does not depend on the
    sidecar being present at any one moment. Runs inside the caller's transaction. Returns the closed item
    ids and the current-manifest result (no digest: nothing was decided; a later run will).
    """
    current = establish_current_manifest(
        root, directory, kind, n, _readable_closure(directory) if kind == "lesson" else None
    )
    if current.digest is None:
        return [], current
    attempt = findings_db.accepted_attempt_on(conn, level, slug, kind, n, current.digest)
    if attempt is None:
        return [], current
    return (
        findings_db.close_superseded_items(
            conn,
            level=level,
            slug=slug,
            lesson_n=n,
            current_manifest_sha256=current.digest,
            superseded_by=attempt["attempt_id"],
            decided_at=moment,
        ),
        current,
    )


def projection_targets(root: Path, level: str, slug: str) -> list[tuple[str, int | None]]:
    return [("plan", None), *(("lesson", item["n"]) for item in plan_lessons(root, level, slug))]


def repair_projections(conn: SQLiteConnection, root: Path, level: str, slug: str) -> dict[str, list[str]]:
    """Rewrite every stale or missing verdict file of the module from the database.

    A file with no accepted attempt behind it cannot be repaired (there is nothing to project); it
    is returned under ``unrepairable`` and keeps holding the module. It also runs the moot-close step
    (``close_moot_items``) for every target, so items ``record`` could not close are closed here.
    """
    directory = state_dir(root, level, slug)
    repaired: list[str] = []
    unrepairable: list[str] = []
    moot: list[str] = []
    for kind, n in projection_targets(root, level, slug):
        with findings_db.transaction(conn):
            closed, _ = close_moot_items(conn, root, directory, level, slug, kind, n, moment=findings_db.now_iso())
        moot += [str(item) for item in closed]
        latest = findings_db.latest_accepted(conn, level, slug, kind, n)
        if projection_problem(directory, kind, n, latest) is None:
            continue
        if latest is None:
            unrepairable.append(projection_name(kind, n))
        else:
            publish_projection(conn, root, level, slug, kind, n)
            repaired.append(projection_name(kind, n))
    return {"repaired": repaired, "unrepairable": unrepairable, "moot_closed": moot}


# --- layer assignment -----------------------------------------------------------------------


def load_provenance(directory: Path, n: int) -> dict[str, Any]:
    """``lesson-<n>.provenance.yaml`` validated against its schema; ProvenanceError when it is not usable."""
    path = Path(directory) / f"lesson-{n}.provenance.yaml"
    try:
        document = yaml.safe_load(path.read_bytes())
    except (OSError, yaml.YAMLError) as error:
        raise ProvenanceError(f"{path.name} is unreadable: {error}") from error
    schema = json.loads(PROVENANCE_SCHEMA.read_text(encoding="utf-8"))
    problems = [error.message for error in Draft202012Validator(schema).iter_errors(document)]
    if problems:
        raise ProvenanceError(f"{path.name} does not conform to lesson-provenance-v1: {problems[0]}")
    return document


def span_layer(span: dict[str, Any]) -> str:
    """The layer one provenance span is blamed on; ``not_blamed`` for a span that is defective by design."""
    if span.get("record_side") == "incorrect":
        return NOT_BLAMED
    if span.get("option_origin") == "writer_typed" and span.get("is_key") is False:
        return NOT_BLAMED
    if span["source"] == "record":
        return RECORD_LAYER[span["record_kind"]]
    return REGENERATE


def _unit_texts(provenance: dict[str, Any]) -> dict[tuple, list[dict[str, Any]]]:
    units: dict[tuple, list[dict[str, Any]]] = {}
    for span in provenance["spans"]:
        key = (span["tab"], span["step"], span["activity"], span["item"], span["block"])
        units.setdefault(key, []).append(span)
    for spans in units.values():
        spans.sort(key=lambda item: item["span"])
    return units


def _spans_of_quote(units: dict[tuple, list[dict[str, Any]]], location: dict[str, Any]) -> list[dict[str, Any]]:
    """Every provenance span a location's quote overlaps, across the units the location names."""
    quote = fold_quote(location["quote"])
    found: list[dict[str, Any]] = []
    for key, spans in units.items():
        if key[0] != location.get("tab"):
            continue
        if "activity" in location and key[2] != location["activity"]:
            continue
        if ("activity" in location or "item" in location) and key[3] != location.get("item"):
            continue
        text, owners = "", []
        for index, span in enumerate(spans):
            folded = fold_quote(span["text"])
            text += folded
            owners.extend([index] * len(folded))
        start = text.find(quote)
        while start != -1:
            for index in sorted(set(owners[start : start + len(quote)])):
                if spans[index] not in found:
                    found.append(spans[index])
            start = text.find(quote, start + 1)
    return found


def layer_for_finding(finding: dict[str, Any], provenance: dict[str, Any] | None, *, kind: str) -> str | None:
    """The layer a finding is fixed at (None for a resolved finding, which is history).

    ``provenance`` is the lesson's provenance document, or None when it cannot be used, in
    which case a finding that depends on provenance is ``unlocated``.
    """
    if finding["status"] not in LIVE_STATUSES:
        return None
    dimension = finding["dimension"]
    if dimension == "evidence_gap":
        return PACK_BUILDER
    if dimension == "plan_defect" or kind == "plan":
        return PLAN
    if dimension == "engine_or_gate":
        return ENGINE
    locations = finding.get("locations") or []
    if not locations:
        return REGENERATE  # an absence: the lesson lacks something its writer owed
    if provenance is None:
        return UNLOCATED
    units = _unit_texts(provenance)
    spans = [span for location in locations for span in _spans_of_quote(units, location)]
    if not spans:
        return UNLOCATED
    layers = {span_layer(span) for span in spans}
    blamed = layers - {NOT_BLAMED}
    if not blamed:
        return NOT_BLAMED
    return next(iter(blamed)) if len(blamed) == 1 else MIXED


# --- the signal, the gate list and the level-wide claim count ----------------------------------


def same_dimension_signal(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    """``dimension`` + ``sub_dimension`` pairs found in two or more lessons of the module's live findings."""
    lessons: dict[tuple[str, str], set[int]] = {}
    for row in rows:
        if row["kind"] != "lesson" or row["status"] not in LIVE_STATUSES or row["lesson_n"] is None:
            continue
        lessons.setdefault((row["dimension"], row["sub_dimension"] or ""), set()).add(row["lesson_n"])
    return [
        {"dimension": dimension, "sub_dimension": sub or None, "lessons": sorted(found)}
        for (dimension, sub), found in sorted(lessons.items())
        if len(found) >= 2
    ]


def gate_candidates(rows: list[sqlite3.Row], pattern: str) -> list[dict[str, Any]]:
    """Live findings whose ``could_be_a_gate`` matches ``pattern`` (the schema's ``^yes .+$``), for the driver to file."""
    matcher = re.compile(pattern)
    return [
        {
            "finding_ref": findings_db.finding_ref(row["review_id"], row["attempt_id"], row["finding_id"]),
            "lesson_n": row["lesson_n"],
            "dimension": row["dimension"],
            "could_be_a_gate": row["could_be_a_gate"],
        }
        for row in rows
        if row["status"] in LIVE_STATUSES and row["could_be_a_gate"] and matcher.search(row["could_be_a_gate"])
    ]


def normalize_claim(text: str) -> str:
    """A disputed object compared as words: NFC, case folded, whitespace collapsed, ends trimmed.

    Stress marks (U+0301) are kept: which syllable carries the stress is what a stress claim disputes, so
    two forms that differ only in stress are two claims.
    """
    folded = unicodedata.normalize("NFC", text).casefold()
    return " ".join(folded.split()).strip(" \t.,;:!?\"'«»“”„()[]")


def claim_key(finding: dict[str, Any]) -> tuple[str, str, str]:
    """The identity of a claim across lessons: ``dimension``, ``sub_dimension`` and the disputed object.

    The object is the finding's ``expected`` (review-v1: the form the reviewer says it should be) when
    it has one, otherwise its ``claim`` text. The quote is never part of it: it is where the claim
    was seen in one lesson, not what the claim is.
    """
    disputed = finding.get("expected") or finding["claim"]
    return (finding["dimension"], finding.get("sub_dimension") or "", normalize_claim(disputed))


def unsupported_claim_counts(conn: SQLiteConnection, level_threshold: int) -> list[dict[str, Any]]:
    """Unsupported claims that recur across lessons of the level, keyed by :func:`claim_key`.

    Only the latest accepted first-seat attempt of each lesson counts (a claim a regenerated lesson no
    longer makes is not a recurrence). ``to_operator`` is set at the threshold.
    """
    rows = conn.execute(
        "SELECT f.finding_json, a.slug, a.lesson_n FROM findings f JOIN attempts a"
        " ON a.review_id = f.review_id AND a.attempt_id = f.attempt_id"
        " WHERE f.evidence_kind = 'unsupported_by_source' AND f.status IN ('active', 'persisting')"
        " AND a.seed_id IS NULL AND a.role = 'first' AND a.verdict IN ('APPROVE', 'REVISE') AND a.kind = 'lesson'"
        " AND a.seq = (SELECT MAX(b.seq) FROM attempts b WHERE b.level = a.level AND b.slug = a.slug"
        " AND b.kind = a.kind AND b.lesson_n = a.lesson_n AND b.role = 'first' AND b.seed_id IS NULL"
        " AND b.verdict IN ('APPROVE', 'REVISE'))"
    ).fetchall()
    groups: dict[tuple, set[tuple[str, int]]] = {}
    for row in rows:
        groups.setdefault(claim_key(json.loads(row["finding_json"])), set()).add((row["slug"], row["lesson_n"]))
    return [
        {
            "dimension": key[0],
            "sub_dimension": key[1] or None,
            "claim": key[2],
            "lessons": sorted(found),
            "to_operator": len(found) >= level_threshold,
        }
        for key, found in sorted(groups.items())
        if len(found) >= 2
    ]


# --- closure and lesson freshness ----------------------------------------------------------------


def read_closure(directory: Path) -> dict[str, Any] | None:
    """``module.closure.yaml`` (schema-checked), or None when the engine has not written it."""
    path = Path(directory) / "module.closure.yaml"
    if not path.is_file():
        return None
    document = yaml.safe_load(path.read_bytes())
    Draft202012Validator(json.loads(CLOSURE_SCHEMA.read_text(encoding="utf-8"))).validate(document)
    return document


def dependents(closure: dict[str, Any], k: int) -> list[int]:
    """Lessons whose manifests go stale when lesson ``k`` is regenerated: k+1..N, the recap included.

    Every later lesson's digest reads lesson k; the closure's own stale records that name lesson
    ``k`` as the upstream are added, so a lesson the row list omits still shows.
    """
    later = {row["n"] for row in closure["lessons"] if row["n"] > k}
    later |= {record["n"] for record in closure["stale"] if record.get("upstream") == k}
    return sorted(later)


def lesson_review_state(
    root: Path, directory: Path, n: int, kind: str, closure: dict[str, Any] | None
) -> dict[str, Any]:
    """The lesson verdict of record and whether it is still current.

    The verdict file names the manifest reviewed. It is stale when that manifest's pinned
    inputs changed (every pin, found structurally, like the closure does), when the history copy
    of the manifest is gone or altered, when the engine's closure records a stale input for it,
    or when a newer manifest of the lesson exists.
    """
    row: dict[str, Any] = {
        "n": n,
        "kind": kind,
        "state": "unreviewed",
        "verdict": None,
        "attempt_id": None,
        "manifest_sha256": None,
        "validated_at": None,
        "stale": [],
    }
    path = Path(directory) / f"lesson-{n}.verdict.yaml"
    if not path.is_file():
        return row
    try:
        record = yaml.safe_load(path.read_bytes())
    except yaml.YAMLError:
        record = None
    if (
        not isinstance(record, dict)
        or record.get("verdict") not in ("APPROVE", "REVISE")
        or not re.fullmatch(r"[0-9a-f]{64}", str(record.get("manifest_sha256", "")))
    ):
        row.update(state="stale", stale=[f"{path.name} is not a lesson verdict"])
        return row
    digest = record["manifest_sha256"]
    row.update(
        verdict=record["verdict"],
        attempt_id=record.get("attempt_id"),
        manifest_sha256=digest,
        validated_at=record.get("validated_at"),
    )
    reasons: list[str] = []
    history = Path(directory) / "manifests" / f"lesson-{n}" / f"{digest}.yaml"
    manifest = None
    try:
        content = history.read_bytes()
        if pm.sha256_bytes(content) != digest:
            reasons.append("the manifest of record does not hash to its name")
        else:
            manifest = yaml.safe_load(content)
    except OSError:
        reasons.append("the manifest of record is missing")
    if manifest is not None:
        for change in changed_inputs(manifest, Path(root)):
            reasons.append(f"{change['input']} ({change['entry']['path']}) changed since the review")
    if closure is not None:
        entry = next((item for item in closure["lessons"] if item["n"] == n), None)
        if entry is not None and entry["current_manifest_sha256"] not in (None, digest):
            reasons.append("a newer manifest exists; the review is of a superseded one")
        for record_ in closure["stale"]:
            if record_["n"] == n and record_["manifest_sha256"] == digest:
                text = f"{record_['input']} ({record_['path']}) is stale in the closure"
                if not any(record_["input"] in reason for reason in reasons):
                    reasons.append(text)
    row.update(state="stale" if reasons else "current", stale=reasons)
    return row


# --- budgets and transitions ------------------------------------------------------------------------


def latest_first_attempts(conn: SQLiteConnection, level: str, slug: str) -> dict[int, sqlite3.Row]:
    """The first-seat, accepted, non-seeded lesson attempt of record per lesson: the latest recorded."""
    latest: dict[int, sqlite3.Row] = {}
    for attempt in findings_db.module_attempts(conn, level, slug):
        if attempt["kind"] == "lesson":
            latest[attempt["lesson_n"]] = attempt
    return latest


_BUDGETED_ATTEMPTS = """
    FROM attempts
    WHERE level = :level AND slug = :slug AND lesson_n IS NULLIF(:n, :plan_n)
      AND kind = CASE WHEN :n = :plan_n THEN 'plan' ELSE 'lesson' END
      AND role = 'first' AND seed_id IS NULL
"""


def latest_budgeted_attempt(conn: SQLiteConnection, level: str, slug: str, n: int) -> sqlite3.Row | None:
    """The latest first-seat, non-seeded attempt of lesson ``n`` (0: the plan), whatever its verdict."""
    params = {"level": level, "slug": slug, "n": n, "plan_n": findings_db.PLAN_LESSON_N}
    row: sqlite3.Row | None = conn.execute(
        f"SELECT * {_BUDGETED_ATTEMPTS} ORDER BY seq DESC LIMIT 1", params
    ).fetchone()
    return row


def review_failure_terminal(conn: Any, level: str, slug: str, n: int, params: dict[str, Any]) -> bool:
    """Whether lesson ``n`` (0: the plan) is stopped for review failures (#13531).

    ``findings_db.review_failure_terminal`` decides it while a recorded grant is unspent: the stop
    is lifted for exactly one further attempt, which spends the grant whatever its verdict. The
    failure counter is never reset, so the stop also stays lifted while every attempt since the
    latest grant is an accepted review (APPROVE or REVISE): the granted attempt succeeded and
    nothing has failed or been rejected since. The first failed or rejected attempt after the grant
    reinstates the stop until a new grant is recorded. That clause belongs in the machinery check
    (agentic-machinery/machinery#1866); remove it here once a release carrying the fix is adopted.
    """
    if not findings_db.review_failure_terminal(conn, level, slug, n, params):
        return False
    query = {"level": level, "slug": slug, "n": n, "plan_n": findings_db.PLAN_LESSON_N}
    since, not_accepted = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(verdict NOT IN ('APPROVE', 'REVISE') OR failure_reason IS NOT NULL), 0)"
        f" {_BUDGETED_ATTEMPTS} AND seq > ("
        "  SELECT MAX(after_attempt_seq) FROM review_failure_grants"
        "  WHERE level = :level AND slug = :slug AND lesson_n = :n)",
        query,
    ).fetchone()
    return not (since and not not_accepted)


def record_review_failure_grant(
    conn: Any, level: str, slug: str, n: int, reason: str, decided_by: str, params: dict[str, Any]
) -> int:
    """Grant one more review attempt of lesson ``n`` (0: the plan) after its review-failure stop.

    Returns the attempt sequence the grant follows; the next budgeted attempt spends it. The stop
    is checked with :func:`review_failure_terminal` in the same write transaction as the insert, so
    a target that reopens in between (its granted retry was accepted) never receives a second
    grant. ``findings_db.record_review_failure_grant`` checks only the narrower machinery predicate
    inside its own transaction, which cannot be nested; switch back to it once
    agentic-machinery/machinery#1866 is adopted.
    """
    if not reason.strip() or not decided_by.strip():
        raise FixLoopError("a review failure grant needs a reason and who decided it")
    if n < findings_db.PLAN_LESSON_N:
        raise FixLoopError("a review failure grant needs a positive lesson number or 0 for the plan")
    query = {
        "level": level,
        "slug": slug,
        "n": n,
        "plan_n": findings_db.PLAN_LESSON_N,
        "reason": reason,
        "decided_by": decided_by,
        "decided_at": findings_db.now_iso(),
    }
    with findings_db.transaction(conn):
        if not review_failure_terminal(conn, level, slug, n, params):
            raise FixLoopError(f"{level} {slug} {n} is not stopped for review failures; nothing to grant")
        row = conn.execute(
            "INSERT INTO review_failure_grants (level, slug, lesson_n, after_attempt_seq, reason, decided_by, decided_at)"
            f" VALUES (:level, :slug, :n, (SELECT COALESCE(MAX(seq), 0) {_BUDGETED_ATTEMPTS}), :reason, :decided_by,"
            " :decided_at) RETURNING after_attempt_seq",
            query,
        ).fetchone()
    return int(row[0])


def terminal_transitions(
    conn: SQLiteConnection,
    level: str,
    slug: str,
    lesson_ns: list[int],
    params: dict[str, Any],
    *,
    needs_regeneration: bool,
) -> list[dict[str, Any]]:
    """Every terminal transition the database's counters and settle items imply for the module (all: ``operator``)."""
    found: list[dict[str, Any]] = []
    budgets = findings_db.module_budgets(conn, level, slug)
    for n, row in sorted(budgets.items()):
        where = "the plan review" if n == findings_db.PLAN_LESSON_N else f"lesson {n}"
        if findings_db.revise_budget_terminal(conn, level, slug, n, params):
            found.append(
                _terminal(
                    REASON_REVISE,
                    f"{where}: REVISE round {row['revise_rounds']} exceeds {params['max_revise_rounds']}",
                    n,
                )
            )
        if review_failure_terminal(conn, level, slug, n, params):
            found.append(
                _terminal(
                    REASON_REVIEW_FAILURE,
                    f"{where}: {row['review_failures']} failed reviews (retry and fallback spent)",
                    n,
                )
            )
        if row["disputed"]:
            found.append(_terminal(REASON_DISPUTED, f"{where}: {row['disputed']}", n))
    limit = params["regeneration_factor"] * len(lesson_ns)
    spent = sum(row["regenerations"] for row in budgets.values())
    if needs_regeneration and findings_db.regeneration_budget_terminal(conn, level, slug, len(lesson_ns), params):
        found.append(
            _terminal(
                REASON_REGENERATIONS, f"{spent} of {limit} regenerations spent and a lesson still needs one", None
            )
        )
    for item in findings_db.module_settle_items(conn, level, slug):
        if findings_db.is_waiting_for_operator(item):
            found.append(
                _terminal(REASON_SETTLE, f"settle item {item['item_id']} ended {item['outcome']}", item["lesson_n"])
            )
    return found


def _terminal(reason: str, detail: str, lesson_n: int | None) -> dict[str, Any]:
    return {"transition": TERMINAL, "reason": reason, "detail": detail, "lesson": lesson_n}


def regenerate(
    conn: SQLiteConnection,
    level: str,
    slug: str,
    n: int,
    lesson_ns: list[int],
    params: dict[str, Any],
    closure: dict[str, Any] | None,
) -> dict[str, Any]:
    """Spend one regeneration of lesson ``n``; raises TerminalTransition when a budget forbids it.

    Returns the count and the lessons that are stale until they are re-reviewed on new manifests.
    """
    if n not in lesson_ns:
        raise FixLoopError(f"lesson {n} is not a lesson of {level}/{slug}")
    limit = params["regeneration_factor"] * len(lesson_ns)
    with findings_db.transaction(conn):  # the check and the increment are one write: no concurrent call overspends
        if findings_db.revise_budget_terminal(conn, level, slug, n, params):
            raise TerminalTransition(
                REASON_REVISE, f"lesson {n} has had more than {params['max_revise_rounds']} REVISE rounds"
            )
        spent = sum(row["regenerations"] for row in findings_db.module_budgets(conn, level, slug).values())
        if findings_db.regeneration_budget_terminal(conn, level, slug, len(lesson_ns), params):
            raise TerminalTransition(REASON_REGENERATIONS, f"{spent} of {limit} regenerations are spent")
        findings_db.bump_budget(conn, level, slug, n, "regenerations")
    stale = dependents(closure, n) if closure is not None else [m for m in lesson_ns if m > n]
    return {"lesson": n, "regenerations": spent + 1, "limit": limit, "stale_until_re_reviewed": stale}


# --- the module verdict -----------------------------------------------------------------------


def _item_view(item: sqlite3.Row) -> dict[str, Any]:
    return {
        "item_id": item["item_id"],
        "finding_ref": item["finding_ref"],
        "kind": item["kind"],
        "lesson_n": item["lesson_n"],
        "outcome": item["outcome"],
    }


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _row_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    """Every column of a database row, for fingerprinting; ``None`` unchanged."""
    return dict(row) if row is not None else None


def _target_fingerprint(
    conn: SQLiteConnection, directory: Path, level: str, slug: str, kind: str, n: int | None
) -> dict[str, Any]:
    """A projection target's raw inputs: the database's latest accepted attempt and the file's agreement with it."""
    latest = findings_db.latest_accepted(conn, level, slug, kind, n)
    return {
        "latest_accepted": _row_dict(latest),
        "projection_problem": projection_problem(directory, kind, n, latest),
    }


def module_verdict_fingerprint_inputs(
    conn: SQLiteConnection,
    root: Path,
    level: str,
    slug: str,
    lessons: list[dict[str, Any]],
    closure: dict[str, Any] | None,
    plan_status: dict[str, Any],
    *,
    params: dict[str, Any],
) -> dict[str, Any]:
    """Exactly the database rows and files ``compute_module_verdict`` reads, canonical and order-independent.

    Every database row is hashed by its full set of columns (``_row_dict``), not a hand-picked
    subset: a column added to a read row later is covered without a matching edit here, and no
    column already read (e.g. ``reviewer_model``) can change without moving the fingerprint (#8774
    r6). Nothing is excluded: every column of every row this function reads is a stored, static
    value for a given database state, so including it cannot make the fingerprint depend on
    anything but that state. ``plan_status`` is the one exception, and it is not a database row: it
    keeps its existing ``state``/``attempt_id``/``manifest_sha256`` filter because ``compute_module_verdict``
    gates only on ``plan_status["state"]`` (the free-text ``reason``/``stale`` detail is diagnostic,
    not a verdict input).

    Feeds :func:`module_verdict_fingerprint` only; it decides nothing about the module itself. ``lessons``,
    ``closure`` and ``plan_status`` are the caller's own reads, passed in so this never re-derives them
    differently from the verdict it is fingerprinting.
    """
    directory = state_dir(root, level, slug)
    lesson_inputs: dict[str, Any] = {}
    for item in lessons:
        n = item["n"]
        current = establish_current_manifest(root, directory, "lesson", n, closure)
        lesson_inputs[str(n)] = {
            **_target_fingerprint(conn, directory, level, slug, "lesson", n),
            "review_state": lesson_review_state(root, directory, n, item["kind"], closure),
            "current_manifest": {"digest": current.digest, "hold": current.hold, "detail": current.detail},
            "second_seat_selected": second_seat.selected(level, slug, n, params["second_seat_divisor"]),
            "has_agreement": (
                findings_db.has_agreement_on(conn, level, slug, n, current.digest) if current.digest else False
            ),
        }
    settle_items = [_row_dict(item) for item in findings_db.module_settle_items(conn, level, slug)]
    budget_rows = conn.execute(
        "SELECT * FROM budgets WHERE level = ? AND slug = ? ORDER BY lesson_n", (level, slug)
    ).fetchall()
    budgets = {str(row["lesson_n"]): _row_dict(row) for row in budget_rows}
    decisions = [
        _row_dict(row)
        for row in conn.execute(
            "SELECT * FROM budget_decisions WHERE level = ? AND slug = ? ORDER BY seq", (level, slug)
        ).fetchall()
    ]
    latest_budgeted = {
        str(row["lesson_n"]): _row_dict(latest_budgeted_attempt(conn, level, slug, row["lesson_n"]))
        for row in budget_rows
    }
    grants = [
        _row_dict(row)
        for row in conn.execute(
            "SELECT * FROM review_failure_grants WHERE level = ? AND slug = ? ORDER BY lesson_n, after_attempt_seq",
            (level, slug),
        ).fetchall()
    ]
    return {
        "closure": closure,
        "plan_status": {
            key: value for key, value in plan_status.items() if key in ("state", "attempt_id", "manifest_sha256")
        },
        "plan_target": _target_fingerprint(conn, directory, level, slug, "plan", None),
        "lessons": lesson_inputs,
        "settle_items": settle_items,
        "budgets": budgets,
        "budget_decisions": decisions,
        "review_failure_grants": grants,
        "latest_budgeted_attempts": latest_budgeted,
    }


def module_verdict_fingerprint(
    conn: SQLiteConnection,
    root: Path,
    level: str,
    slug: str,
    lessons: list[dict[str, Any]],
    closure: dict[str, Any] | None,
    plan_status: dict[str, Any],
    *,
    params: dict[str, Any],
) -> str:
    """The sha256 of the canonical serialisation of every input ``compute_module_verdict`` read.

    Changes when any read row or file changes, and only then: it does not depend on ``computed_at``,
    on dict or row ordering, or on whether a change happened to move a hold or the verdict.
    """
    inputs = module_verdict_fingerprint_inputs(conn, root, level, slug, lessons, closure, plan_status, params=params)
    return hashlib.sha256(_canonical_json(inputs).encode("utf-8")).hexdigest()


def compute_module_verdict(
    conn: SQLiteConnection, level: str, slug: str, *, root: Path, params: dict[str, Any], now: str | None = None
) -> dict[str, Any]:
    """The module verdict document. APPROVE only when nothing holds it (see ``holds``)."""
    root = Path(root).resolve()
    directory = state_dir(root, level, slug)
    lessons = plan_lessons(root, level, slug)
    lesson_ns = [item["n"] for item in lessons]
    closure = read_closure(directory)
    holds: list[dict[str, Any]] = []
    if closure is None:
        holds.append({"code": "closure_missing", "detail": "module.closure.yaml has not been written by the engine"})
    plan = pm.plan_review_status(level, slug, repo_root=root)
    if plan["state"] != "reviewed_promoted":
        holds.append({"code": "plan_not_promoted", "detail": f"the plan review is {plan['state']}"})
    plan_problem = projection_problem(
        directory, "plan", None, findings_db.latest_accepted(conn, level, slug, "plan", None)
    )
    if plan_problem:
        holds.append({"code": HOLD_PROJECTION_STALE, "detail": plan_problem})
    rows = []
    projection_stale: set[int] = set()
    for item in lessons:
        problem = projection_problem(
            directory, "lesson", item["n"], findings_db.latest_accepted(conn, level, slug, "lesson", item["n"])
        )
        if problem:  # the file is not the database's latest accepted attempt: trust neither, hold, name why
            projection_stale.add(item["n"])
            holds.append({"code": HOLD_PROJECTION_STALE, "detail": f"lesson {item['n']}: {problem}"})
            rows.append(
                {
                    "n": item["n"],
                    "kind": item["kind"],
                    "state": "stale",
                    "verdict": None,
                    "attempt_id": None,
                    "manifest_sha256": None,
                    "validated_at": None,
                    "stale": [problem],
                }
            )
        else:
            rows.append(lesson_review_state(root, directory, item["n"], item["kind"], closure))
    for row in rows:
        if row["n"] in projection_stale:
            continue
        if row["state"] == "unreviewed":
            holds.append({"code": "lesson_unreviewed", "detail": f"lesson {row['n']} has no review of record"})
        elif row["state"] == "stale":
            holds.append({"code": "lesson_review_stale", "detail": f"lesson {row['n']}: " + "; ".join(row["stale"])})
        elif row["verdict"] == "REVISE":
            holds.append({"code": "lesson_revise", "detail": f"lesson {row['n']} is REVISE"})
    for row in rows:
        if row["n"] in projection_stale:
            continue
        current = establish_current_manifest(root, directory, "lesson", row["n"], closure)
        if current.digest is None:
            holds.append({"code": current.hold, "detail": f"lesson {row['n']}: {current.detail}"})
            continue
        if row["manifest_sha256"] is not None and row["manifest_sha256"] != current.digest:
            detail = (
                f"lesson {row['n']}: the review names manifest {row['manifest_sha256']}, "
                f"the current manifest is {current.digest}"
            )
            row.update(state="stale", stale=[*row["stale"], "the review is of a superseded manifest"])
            holds.append({"code": HOLD_REVIEW_ON_SUPERSEDED_MANIFEST, "detail": detail})
        elif (
            row["state"] == "current"
            and row["verdict"] == "APPROVE"
            and second_seat.selected(level, slug, row["n"], params["second_seat_divisor"])
            and (gate := findings_db.agreement_state(conn, level, slug, row["n"], current.digest))
            != findings_db.AGREEMENT_SATISFIED
        ):
            if gate == findings_db.AGREEMENT_AMBIGUOUS:
                holds.append(
                    {
                        "code": HOLD_AGREEMENT_AMBIGUOUS,
                        "detail": f"lesson {row['n']}: a second-seat comparison names a first-seat attempt id that"
                        " exists under more than one review, so it cannot be attributed to this review",
                    }
                )
            else:
                holds.append(
                    {
                        "code": HOLD_SECOND_SEAT_PENDING,
                        "detail": f"lesson {row['n']} is in the second-seat sample and has no second review of its"
                        " current manifest",
                    }
                )
    by_lesson = {row["n"]: row for row in rows}
    open_items, waiting, pending_fix = [], [], []
    for item in findings_db.module_settle_items(conn, level, slug):
        view = _item_view(item)
        if findings_db.is_open(item):
            open_items.append(view)
        elif findings_db.is_waiting_for_operator(item):
            waiting.append(view)
        elif item["outcome"] == "supported_defect":
            reviewed = by_lesson.get(item["lesson_n"], {})
            if reviewed.get("manifest_sha256") == item["manifest_sha256"]:
                pending_fix.append(view)  # the defect is confirmed and the lesson has not been rebuilt since
    holds += [
        {"code": "settle_open", "detail": f"settle item {item['item_id']} ({item['finding_ref']}) is open"}
        for item in open_items
    ]
    holds += [
        {
            "code": "settle_operator_pending",
            "detail": f"settle item {item['item_id']} ended {item['outcome']}: the operator decides",
        }
        for item in waiting
    ]
    holds += [
        {
            "code": "settle_supported_defect",
            "detail": f"settle item {item['item_id']} confirmed the defect; lesson {item['lesson_n']} is not rebuilt",
        }
        for item in pending_fix
    ]
    needs_regeneration = any(row["state"] == "current" and row["verdict"] == "REVISE" for row in rows) or bool(
        pending_fix
    )
    terminal = terminal_transitions(conn, level, slug, lesson_ns, params, needs_regeneration=needs_regeneration)
    if terminal:
        holds.append(
            {
                "code": "terminal_operator",
                "detail": "; ".join(f"{item['reason']} ({item['detail']})" for item in terminal),
            }
        )
    if not holds:
        verdict = "APPROVE"
    elif needs_regeneration and not terminal:
        verdict = "REVISE"
    else:
        verdict = "HOLD"
    document = {
        "module_verdict_schema": 1,
        "level": level,
        "slug": slug,
        "verdict": verdict,
        "computed_at": now or findings_db.now_iso(),
        "input_fingerprint": module_verdict_fingerprint(conn, root, level, slug, lessons, closure, plan, params=params),
        "plan": {key: value for key, value in plan.items() if key in ("state", "attempt_id", "manifest_sha256")},
        "lessons": rows,
        "settle_items": {"open": open_items, "waiting_for_operator": waiting, "supported_defect_pending": pending_fix},
        "holds": holds,
        "terminal": terminal,
    }
    Draft202012Validator(MODULE_VERDICT_SCHEMA).validate(document)
    return document


def write_module_verdict(root: Path, document: dict[str, Any]) -> Path:
    directory = state_dir(root, document["level"], document["slug"])
    path = checked_existing_path(Path(root).resolve(), directory / MODULE_VERDICT_NAME, f"{TREE}/evidence")
    lock.atomic_write(path, lock.yaml_bytes(document))
    return path


def compute_and_write_module_verdict(
    conn: SQLiteConnection, level: str, slug: str, *, root: Path, params: dict[str, Any], now: str | None = None
) -> tuple[dict[str, Any], Path]:
    """Compute the module verdict and publish it inside the one transaction that read it.

    ``BEGIN IMMEDIATE`` (``findings_db.transaction``) holds off every other writer for the whole
    window between deciding the verdict and publishing it, so a writer that would otherwise land in
    that gap (a review failure, a settle outcome, an operator decision) is blocked until this
    transaction commits and lands after it instead: the file is written from one consistent,
    complete read of the database, never a half-updated one. That is what the transaction
    guarantees, not that the file stays fresh forever after: ``module-verdict.yaml`` is a tracked
    file, read outside this transaction (by ``build_arc_landing.py``, on its own schedule), so a
    later writer can still supersede the state this file was computed from at any point after this
    call returns. ``write_module_verdict`` writes by temp file and rename, so an exception before
    the rename leaves no new or partial file; a process kill between the rename landing and this
    transaction's own commit is a different case the rename itself cannot be rolled back from, since
    it is not part of the database transaction. Neither case is what keeps the file trustworthy at
    the moment something reads it: :func:`module_verdict_problems` (``fixloop verdict --check``) is,
    because it recomputes from the database whenever it is run and refuses a file whose verdict,
    holds or ``input_fingerprint`` disagree with that fresh recomputation.
    """
    with findings_db.transaction(conn):
        document = compute_module_verdict(conn, level, slug, root=root, params=params, now=now)
        path = write_module_verdict(root, document)
    return document, path


def module_verdict_problems(
    conn: SQLiteConnection, level: str, slug: str, *, root: Path, params: dict[str, Any]
) -> list[str]:
    """Why ``module-verdict.yaml`` disagrees with a fresh recomputation; empty when it does not.

    Read-only: it never writes (not the verdict file, not a projection). This is what ``fixloop
    verdict --check`` runs, and what a module build wires in before it lands the module: a stale
    ``APPROVE`` a later database write superseded fails here instead of reaching
    ``build_arc_landing.py``, which calls this function itself (when a local findings database
    exists) rather than trusting the file directly.
    """
    root = Path(root).resolve()
    path = state_dir(root, level, slug) / MODULE_VERDICT_NAME
    fresh = compute_module_verdict(conn, level, slug, root=root, params=params)
    if not path.is_file():
        return [f"{MODULE_VERDICT_NAME} is missing; a fresh recomputation is {fresh['verdict']}"]
    try:
        stored = yaml.safe_load(path.read_bytes())
    except yaml.YAMLError as error:
        return [f"{MODULE_VERDICT_NAME} is not valid YAML: {error}"]
    if not isinstance(stored, dict):
        return [f"{MODULE_VERDICT_NAME} does not hold a mapping"]
    problems = []
    if stored.get("verdict") != fresh["verdict"]:
        problems.append(f"verdict is {stored.get('verdict')!r} on file; a fresh recomputation is {fresh['verdict']!r}")
    if stored.get("holds") != fresh["holds"]:
        problems.append("holds on file disagree with a fresh recomputation")
    if stored.get("input_fingerprint") != fresh["input_fingerprint"]:
        problems.append(
            "input_fingerprint disagrees with a fresh recomputation: the file was computed from a"
            " database state a later write has since superseded"
        )
    return problems


# --- the report -------------------------------------------------------------------------------


def build_report(
    conn: SQLiteConnection, level: str, slug: str, *, root: Path, params: dict[str, Any]
) -> dict[str, Any]:
    """Everything the driver reads: verdict, layers of live findings, signal, gate candidates, budgets, transitions."""
    root = Path(root).resolve()
    directory = state_dir(root, level, slug)
    module = compute_module_verdict(conn, level, slug, root=root, params=params)
    latest = latest_first_attempts(conn, level, slug)
    plan_attempt = [a for a in findings_db.module_attempts(conn, level, slug) if a["kind"] == "plan"][-1:]
    rows = findings_db.module_findings(conn, level, slug)
    layers: dict[str, list[dict[str, Any]]] = {}
    provenance_cache: dict[int, dict[str, Any] | None] = {}
    problems: list[str] = []
    for attempt in [*plan_attempt, *latest.values()]:
        for row in conn.execute(
            "SELECT * FROM findings WHERE review_id = ? AND attempt_id = ? ORDER BY rowid",
            (attempt["review_id"], attempt["attempt_id"]),
        ):
            if row["status"] not in LIVE_STATUSES:
                continue
            layer = row["layer"]
            if layer in (None, UNLOCATED) and attempt["kind"] == "lesson":
                n = attempt["lesson_n"]
                if n not in provenance_cache:
                    try:
                        provenance_cache[n] = load_provenance(directory, n)
                    except ProvenanceError as error:
                        provenance_cache[n] = None
                        problems.append(str(error))
                layer = layer_for_finding(json.loads(row["finding_json"]), provenance_cache[n], kind="lesson")
            layers.setdefault(layer or UNLOCATED, []).append(
                {
                    "finding_ref": findings_db.finding_ref(row["review_id"], row["attempt_id"], row["finding_id"]),
                    "lesson_n": attempt["lesson_n"],
                    "severity": row["severity"],
                    "dimension": row["dimension"],
                    "sub_dimension": row["sub_dimension"],
                    "claim": row["claim"],
                }
            )
    lesson_ns = [item["n"] for item in plan_lessons(root, level, slug)]
    budgets = findings_db.module_budgets(conn, level, slug)
    return {
        "level": level,
        "slug": slug,
        "verdict": module["verdict"],
        "holds": module["holds"],
        "lessons": module["lessons"],
        "layers": dict(sorted(layers.items())),
        "signal": same_dimension_signal(rows),
        "gate_candidates": gate_candidates(rows, params["gate_candidate_pattern"]),
        "unsupported_claims": unsupported_claim_counts(conn, params["unsupported_claim_lessons_to_operator"]),
        "budgets": {
            "per_lesson": {str(n): row for n, row in sorted(budgets.items())},
            "regenerations": sum(row["regenerations"] for row in budgets.values()),
            "regeneration_limit": params["regeneration_factor"] * len(lesson_ns),
            "max_revise_rounds": params["max_revise_rounds"],
        },
        "terminal": module["terminal"]
        + [
            _terminal(
                REASON_UNSUPPORTED_LESSONS,
                f"{item['dimension']} {item['claim']!r} in {len(item['lessons'])} lessons",
                None,
            )
            for item in unsupported_claim_counts(conn, params["unsupported_claim_lessons_to_operator"])
            if item["to_operator"]
        ],
        "problems": problems,
    }


def render_report(report: dict[str, Any]) -> str:
    lines = [f"module {report['level']}/{report['slug']}: {report['verdict']}"]
    for hold in report["holds"]:
        lines.append(f"  hold {hold['code']}: {hold['detail']}")
    for row in report["lessons"]:
        lines.append(f"  lesson {row['n']} ({row['kind']}): {row['state']} {row['verdict'] or '-'}")
    for layer, items in report["layers"].items():
        lines.append(f"layer {layer}: {len(items)} finding(s)")
        lines += [
            f"  {item['finding_ref']} lesson {item['lesson_n']} {item['severity']} {item['dimension']}"
            for item in items
        ]
    for item in report["signal"]:
        sub = f"/{item['sub_dimension']}" if item["sub_dimension"] else ""
        lines.append(
            f"SIGNAL (no automatic branch): {item['dimension']}{sub} in lessons {item['lessons']}: "
            "the driver decides whether the style card or the prompt is the cause and records why"
        )
    for item in report["gate_candidates"]:
        lines.append(f"GATE CANDIDATE {item['finding_ref']}: {item['could_be_a_gate']} (file a tracked gate issue)")
    budgets = report["budgets"]
    lines.append(f"regenerations {budgets['regenerations']}/{budgets['regeneration_limit']}")
    lines += [f"  lesson {n}: {row}" for n, row in budgets["per_lesson"].items()]
    lines += [f"TERMINAL -> {item['transition']}: {item['reason']}: {item['detail']}" for item in report["terminal"]]
    lines += [f"note: {problem}" for problem in report["problems"]]
    return "\n".join(lines)


# --- CLI --------------------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.review.fixloop",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "The fix loop of the fresh build's review (#8430): report a module's review state, write its\n"
            "module verdict, spend a regeneration, record a dispute or the operator's settle decision.\n"
            "Use after scripts.review.record has recorded reviews. It repairs nothing and branches on nothing:\n"
            "it prints the layer of every live finding, the same-dimension signal, the gate candidates and the\n"
            "terminal transitions (always to the operator), and the driver acts.\n"
            "Do NOT use it to run a review or to change a plan, pack or lesson."
        ),
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.review.fixloop report a1 my-module\n"
            "  .venv/bin/python -m scripts.review.fixloop verdict a1 my-module\n"
            "  .venv/bin/python -m scripts.review.fixloop verdict a1 my-module --repair-projections\n"
            "  .venv/bin/python -m scripts.review.fixloop verdict a1 my-module --check\n"
            "  .venv/bin/python -m scripts.review.fixloop regenerate a1 my-module 2\n"
            "  .venv/bin/python -m scripts.review.fixloop dispute a1 my-module 2 --reason 'writer lane disputes'\n"
            "  .venv/bin/python -m scripts.review.fixloop operator-decision a1 7 --decision 'keep: attested'\n"
            "  .venv/bin/python -m scripts.review.fixloop budget-decision a1 my-module 2 --decision 'one more round'"
            " --decided-by operator\n"
            "  .venv/bin/python -m scripts.review.fixloop budget-decision a1 my-module 0 --budget review_failures"
            " --decision 'one more attempt' --decided-by operator\n"
            "\nOutputs: report prints text (--json: one object); verdict writes\n"
            "curriculum/l2-uk-en/evidence/<level>/_state/<slug>/module-verdict.yaml; regenerate, dispute,\n"
            "operator-decision and budget-decision update batch_state/review-findings/<level>.sqlite. With --repair-projections,\n"
            "report and verdict first rewrite lesson-<n>.verdict.yaml and plan-review.yaml from the database.\n"
            "verdict --check never writes: it recomputes and compares against module-verdict.yaml on disk.\n"
            "Exit codes: 0 done; 3 a terminal transition (the module goes to the operator); 2 usage or data error;\n"
            "1 (verdict --check only) the file on disk disagrees with a fresh recomputation."
        ),
    )
    parser.add_argument("--repo-root", type=Path, default=None, help="repository root (default: this repository)")
    parser.add_argument(
        "--db", type=Path, default=None,
        help="findings database (default: batch_state/review-findings/<level>.sqlite under the configured state root)"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("report", "print the module's review state"),
        ("verdict", "compute and write module-verdict.yaml"),
    ):
        item = sub.add_parser(name, help=help_text)
        item.add_argument("level")
        item.add_argument("slug")
        item.add_argument("--json", action="store_true", help="print the report as one JSON object")
        item.add_argument(
            "--repair-projections",
            action="store_true",
            help="first rewrite every missing or disagreeing verdict file from the database's latest accepted attempt",
        )
        if name == "verdict":
            item.add_argument(
                "--check",
                action="store_true",
                help=(
                    "read-only: recompute the verdict and refuse (exit 1) if module-verdict.yaml is missing or its"
                    " verdict, holds or input_fingerprint disagree with the recomputation; never writes"
                    " (incompatible with --repair-projections)"
                ),
            )
    regen = sub.add_parser("regenerate", help="spend one regeneration of a lesson (refused past the budget)")
    regen.add_argument("level")
    regen.add_argument("slug")
    regen.add_argument("n", type=int)
    dispute = sub.add_parser("dispute", help="record that the writer's lane disputes a verdict (terminal: operator)")
    dispute.add_argument("level")
    dispute.add_argument("slug")
    dispute.add_argument("n", type=int)
    dispute.add_argument("--reason", required=True)
    budget = sub.add_parser(
        "budget-decision",
        help="record the operator's decision on a terminal budget (one more round, regeneration or review attempt)",
    )
    budget.add_argument("level")
    budget.add_argument("slug")
    budget.add_argument("n", type=int, help="the lesson whose budget is terminal (0: the plan review)")
    budget.add_argument(
        "--budget",
        choices=("revise_rounds", "regenerations", "review_failures"),
        default="revise_rounds",
        help=(
            "the terminal budget decided on (default: revise_rounds); review_failures allows exactly one more"
            " first-seat review attempt of lesson n (0: the plan) after the review-failure stop, spent by that"
            " attempt whatever its verdict, and prints the attempt sequence it follows; refused (exit 2) unless"
            " lesson n is stopped for review failures"
        ),
    )
    budget.add_argument("--decision", required=True)
    budget.add_argument("--decided-by", required=True)
    decision = sub.add_parser("operator-decision", help="record the operator's decision on a settle item sent to them")
    decision.add_argument("level")
    decision.add_argument("item_id", type=int)
    decision.add_argument("--decision", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.repo_root).resolve() if args.repo_root else REPO_ROOT
    params = findings_db.load_parameters()
    conn = findings_db.connect(args.db or findings_db.db_path(args.level, root))
    try:
        if args.command == "verdict" and getattr(args, "check", False):
            if args.repair_projections:
                print("error: --check is read-only; it cannot be combined with --repair-projections", file=sys.stderr)
                return 2
            problems = module_verdict_problems(conn, args.level, args.slug, root=root, params=params)
            for problem in problems:
                print(f"error: {problem}", file=sys.stderr)
            if problems:
                return 1
            print(json.dumps({"check": "ok", "level": args.level, "slug": args.slug}, sort_keys=True))
            return 0
        repair: dict[str, list[str]] | None = None
        if args.command in ("report", "verdict") and args.repair_projections:
            repair = repair_projections(conn, root, args.level, args.slug)
            print(
                f"repaired verdict files: {repair['repaired']}; unrepairable: {repair['unrepairable']};"
                f" moot items closed: {repair['moot_closed']}",
                file=sys.stderr,
            )
        if args.command == "report":
            report = build_report(conn, args.level, args.slug, root=root, params=params)
            print(
                json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) if args.json else render_report(report)
            )
            return 0
        if args.command == "verdict":
            document, path = compute_and_write_module_verdict(conn, args.level, args.slug, root=root, params=params)
            print(
                json.dumps(
                    {
                        "verdict": document["verdict"],
                        "path": path.relative_to(root).as_posix(),
                        "holds": document["holds"],
                        **({"projections": repair} if repair is not None else {}),
                    },
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "regenerate":
            lesson_ns = [item["n"] for item in plan_lessons(root, args.level, args.slug)]
            closure = read_closure(state_dir(root, args.level, args.slug))
            try:
                result = regenerate(conn, args.level, args.slug, args.n, lesson_ns, params, closure)
            except TerminalTransition as error:
                print(
                    json.dumps({"transition": TERMINAL, "reason": error.reason, "detail": error.detail}, sort_keys=True)
                )
                return 3
            print(json.dumps(result, sort_keys=True))
            return 0
        if args.command == "dispute":
            with findings_db.transaction(conn):
                findings_db.mark_disputed(conn, args.level, args.slug, args.n, args.reason)
            print(
                json.dumps({"transition": TERMINAL, "reason": REASON_DISPUTED, "detail": args.reason}, sort_keys=True)
            )
            return 3
        if args.command == "budget-decision" and args.budget == "review_failures":
            after = record_review_failure_grant(
                conn, args.level, args.slug, args.n, args.decision, args.decided_by, params
            )
            print(
                json.dumps(
                    {"budget": args.budget, "after_attempt_seq": after, "decision": args.decision}, sort_keys=True
                )
            )
            return 0
        if args.command == "budget-decision":
            counted = findings_db.record_budget_operator_decision(
                conn, args.level, args.slug, args.n, args.decision, args.decided_by, budget=args.budget
            )
            print(json.dumps({"budget": args.budget, "counted": counted, "decision": args.decision}, sort_keys=True))
            return 0
        findings_db.record_operator_decision(conn, args.item_id, args.decision)
        print(json.dumps({"item_id": args.item_id, "operator_decision": args.decision}, sort_keys=True))
        return 0
    except (FixLoopError, findings_db.FindingsDbError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
