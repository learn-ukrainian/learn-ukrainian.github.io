"""Bind the plan review of record to the dispatch that produced it (#12114 AC-02).

``plan-review.yaml`` is a projection the recorder (``scripts.review.record``) writes
from the findings database after it has checked the bound dispatch record. Its three
fields alone prove nothing: anyone can write the file. Before a plan is promoted, or a
promoted plan passes strict validation, this module re-establishes the chain from
host-local state, read-only:

1. the findings database holds an accepted plan attempt on the manifest the caller relies on
   (the promoted manifest, or the one about to be promoted), and ``plan-review.yaml`` is exactly
   the projection of the latest such attempt. A later attempt on another candidate manifest of
   the same plan does not unbind it (#13865); a later attempt on the same manifest supersedes it;
2. that attempt's dispatch record is a ``done`` full-access task bound to the same
   review id, attempt id and manifest hash, its saved result hashes to its recorded
   ``result_sha256``, and its reviewer identity is the attempt's;
3. the saved return ``plan-review.<attempt_id>.yaml`` hashes to the attempt's
   ``return_sha256``;
4. the attempt's Sources receipt ledger verifies against its sidecar and holds at
   least one ``ok`` receipt of this review attempt.

Each failure names what is missing. The database, task records and receipt ledger are
host-local state (``batch_state`` under the host's configured durable state root) and never
in the repository, so a host without them, or with no state root configured at all (CI),
cannot run this check: ``ReviewStateUnavailable`` says so, and the caller decides whether
that is declared.
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
from pathlib import Path
from typing import Any

import yaml

from scripts.build.fresh import plan_manifest as pm

REVIEW_UNBOUND = "review_unbound"
REVIEW_STATE_UNAVAILABLE = "review_state_unavailable"
_SHA256 = re.compile(r"[0-9a-f]{64}")


class ReviewStateUnavailable(pm.PlanReviewError):
    """The host-local review state (findings database) is absent: the binding cannot be checked here."""


def _sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def promoted_manifest_sha256(root: Path, level: str, slug: str) -> str | None:
    """The manifest digest the plan's promotion receipt names, or None without a readable one."""
    path = pm.state_dir(Path(root).resolve(), level, slug) / pm.RECEIPT_NAME
    try:
        receipt = yaml.safe_load(path.read_bytes())
    except (OSError, yaml.YAMLError):
        return None
    digest = receipt.get("manifest_sha256") if isinstance(receipt, dict) else None
    return digest if isinstance(digest, str) and _SHA256.fullmatch(digest) else None


def check_review_binding(
    root: Path,
    level: str,
    slug: str,
    *,
    manifest_sha256: str | None,
    db_path: Path | None = None,
    tasks_dir: Path | None = None,
) -> dict[str, Any]:
    """Raise ``PlanReviewError(review_unbound)`` naming what is missing, else return the binding.

    ``manifest_sha256`` is the manifest the caller relies on: plan-promote's current manifest,
    strict validation's promoted manifest (``promoted_manifest_sha256``). The review of record
    is the latest accepted attempt on exactly that manifest; None (no such manifest) is unbound.

    The findings database defaults to the one the recorder writes (``findings_db.db_path``,
    under the configured durable state root); dispatch records to the dispatcher's task store
    (``task_store_paths.tasks_dir``), whose sibling ``review-receipts`` holds the attempt
    ledger dispatch claimed. Raises ``ReviewStateUnavailable`` when this host has no findings
    database for the level, including when no state root is configured. An invalid state
    configuration still raises.
    """
    from lu_machinery.common.repo_root import configured_state_root
    from lu_machinery.common.task_store_paths import tasks_dir as dispatch_tasks_dir
    from lu_machinery.lib.readonly_sqlite import open_readonly
    from lu_machinery.orchestration.task_record_store import relocated_result_file
    from lu_machinery.review import findings_db

    from scripts.review import fixloop
    from scripts.review import record as recorder
    from scripts.review.receipts import ledger

    root = Path(root).resolve()
    if db_path is None and configured_state_root() is None:
        raise ReviewStateUnavailable(
            REVIEW_STATE_UNAVAILABLE,
            f"no durable state root is configured on this host (no host context, no LU_STATE_ROOT), so "
            f"there is no findings database for {level}; the plan review's dispatch binding cannot be checked",
        )
    database = Path(db_path) if db_path is not None else findings_db.db_path(level, root)
    tasks = Path(tasks_dir) if tasks_dir is not None else dispatch_tasks_dir()
    if not database.is_file():
        raise ReviewStateUnavailable(
            REVIEW_STATE_UNAVAILABLE,
            f"no findings database for {level} on this host; the plan review's dispatch binding cannot be checked",
        )

    def unbound(message: str) -> pm.PlanReviewError:
        return pm.PlanReviewError(
            REVIEW_UNBOUND, f"the plan review of {level}/{slug} is not bound to a dispatch: {message}"
        )

    if manifest_sha256 is None:
        raise unbound("no promotion receipt names the promoted manifest the review must have approved")
    directory = pm.state_dir(root, level, slug)
    conn = open_readonly(database)
    conn.row_factory = sqlite3.Row
    try:
        of_record = findings_db.accepted_attempt_on(conn, level, slug, "plan", None, manifest_sha256)
    except sqlite3.Error as error:
        raise unbound(f"the findings database cannot be read ({error})") from error
    finally:
        conn.close()
    problem = fixloop.projection_problem(directory, "plan", None, of_record)
    if problem is not None or of_record is None:
        raise unbound(f"on manifest {manifest_sha256}: {problem or f'no {pm.REVIEW_NAME}'}")
    attempt = dict(of_record)
    binding = {key: attempt[key] for key in ("review_id", "attempt_id", "manifest_sha256")}

    task_id = attempt["task_id"]
    try:
        task, task_path = recorder._read_dispatch_record(task_id, tasks)
        identity = recorder.identity_from_record(task, task_id, record_path=task_path)
    except recorder.RecordError as error:
        raise unbound(f"no usable dispatch record {task_id}: {error}") from error
    if task.get("status") != "done":
        raise unbound(f"dispatch record {task_id} is {task.get('status')!r}, not done")
    if task.get("review_attempt") != binding:
        raise unbound(
            f"dispatch record {task_id} is not bound to review {binding['review_id']} attempt "
            f"{binding['attempt_id']} of manifest {binding['manifest_sha256']}"
        )
    if task.get("review_access") != "full" or attempt["access"] != "full":
        raise unbound(f"dispatch record {task_id} is not a full-access review")
    if identity != {
        "model": attempt["reviewer_model"],
        "harness": attempt["harness"],
        "family": attempt["reviewer_family"],
    }:
        raise unbound(f"dispatch record {task_id} names another reviewer than the recorded attempt")
    canonical = tasks / f"{task_id}.result"
    declared = task.get("result_file")
    result = Path(relocated_result_file(task_path, str(canonical)))
    if (
        not isinstance(declared, str)
        or Path(declared).resolve() != canonical.resolve()
        or (_sha256(result) is None or _sha256(result) != task.get("result_sha256"))
    ):
        raise unbound(f"the saved result of dispatch {task_id} is missing or does not hash to its result_sha256")

    saved = directory / f"plan-review.{binding['attempt_id']}.yaml"
    if _sha256(saved) != attempt["return_sha256"]:
        raise unbound(f"the saved return {saved.name} is missing or does not hash to the recorded return_sha256")

    receipts_path = tasks.parent / "review-receipts" / binding["review_id"] / f"{binding['attempt_id']}.jsonl"
    try:
        receipts = ledger.records(receipts_path)
    except (ledger.LedgerError, OSError, ValueError) as error:
        raise unbound(f"the Sources receipt ledger does not verify ({error})") from error
    bound = [
        receipt
        for receipt in receipts
        if receipt.get("status") == "ok" and all(receipt.get(key) == value for key, value in binding.items())
    ]
    if not bound:
        raise unbound(f"0 ok Sources receipts of this attempt in its ledger ({len(receipts)} rows)")
    return {**binding, "task_id": task_id, "sources_receipts": len(bound)}
