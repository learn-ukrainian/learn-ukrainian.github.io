"""Record a review attempt (#8430 r4, R2b-A): validate a return, then write everything that follows from it.

The raw return must match the bound task's whole saved result (#9025). A bare
YAML mapping is kept unchanged; otherwise one yaml/yml fenced mapping is
extracted, and only that mapping (with any prompt-hash attestation) is saved.
Missing, multiple or unusable YAML fences refuse before anything is recorded.

``python -m scripts.review.record <review.yaml> --manifest ... --lesson ... --ledger ...
--task-id ...`` runs the active validator in-process (``validate_review``; nothing of its
rejections is re-implemented), then:

1. reserves ``lesson-<n>.review.<attempt_id>.yaml`` (a plan review: ``plan-review.<attempt_id>.yaml``) in the
   module's ``_state`` directory with create-exclusive semantics and writes the return's bytes to it (fsynced
   before the name appears). The bytes validated, hashed (``return_sha256``) and stored are the in-memory
   bytes; they are read once, validated from a private copy only this process knows (never the reserved
   name) and the reserved file is re-hashed against them inside the transaction that inserts the row, which
   is rolled back when it differs. The same attempt id with different bytes is refused
   (``attempt_return_conflict``), the same bytes again are idempotent;
2. **accepted** — writes the ``attempts`` row and one ``findings`` row per finding, one settle item per
   active ``unsupported_by_source`` finding, closes the lesson's older open settle items as
   ``moot_superseded`` (``fixloop.close_moot_items``, the step replay and ``fixloop verdict
   --repair-projections`` also run) when its current manifest has an accepted attempt, and counts a REVISE
   round. When the current manifest cannot be established the attempt is still recorded, the close is skipped
   with a note (``moot_note``), and the next replay or repair closes the items.
   **After the commit** it projects the database's latest accepted attempt of the target into the verdict
   file the landing reads (``lesson-<n>.verdict.yaml``, a plan: ``plan-review.yaml``; temp file + atomic
   rename). The file is a projection, never a source: if the write fails the attempt stays recorded, the
   outcome carries ``projection_error`` (exit 2) and the fix loop holds the module until
   ``fixloop verdict <level> <slug> --repair-projections`` rewrites it;
3. **rejected** — writes the saved return and an ``attempts`` row (``verdict: REJECTED`` with the
   validator's codes), nothing else. Count it as a failed review with ``--failure``;
   An APPROVE is rejected the same way when the attempt's ledger has no successful receipt of one of the
   Sources operations every Ukrainian review runs (rules core P2: ``verify_words``, ``query_cefr_level``,
   ``check_russian_shadow``), with one ``required_source_missing_<tool>`` code per missing operation; a
   REVISE is recorded without them;
   A first-seat lesson attempt past a **terminal budget** is refused the same way (``budget_terminal``, a
   REJECTED row that touches no budget, settle item or verdict file): the lesson's REVISE rounds are past the
   limit, or the module's regenerations are spent and the lesson's verdict of record is a REVISE on the very
   manifest under review. It is accepted again after ``fixloop budget-decision`` records the operator's decision;
   A return that still carries the ``<prompt_sha256>`` placeholder is attested from the bound dispatch record
   before anything is saved; when that cannot be done (no bound record, the prompt does not render, the hashes
   differ, the line is not replaceable) the recorder refuses with ``prompt_sha256_unattestable`` (exit 2) and
   records nothing, so the attempt id stays unspent (#9130). CLI paths are made absolute against the caller's
   working directory first, so ``--repo-root`` cannot re-base a relative ``--manifest``;
4. ``--failure <reason>`` records a review that returned nothing (or a rejected return): an
   ``attempts`` row and one more ``budgets.review_failures``.

Identities are trusted, not self-reported: the reviewer's model and harness come from the dispatch
record (``batch_state/tasks/<task-id>.json``), its family from the closeout resolver
(``lu_machinery.review.reviewer_resolver.resolve_author_family``), the writer's family from
``lesson-<n>.writer.yaml`` through the same resolver. An unknown model or family fails closed: an
unresolvable writer refuses the attempt (``writer_identity_unknown``, nothing recorded), and a first- or
second-seat reviewer of the writer's own family is rejected (``same_family_review``, a REJECTED row).
A plan review has no lesson writer record, so the writer check applies to lesson reviews only.

A lesson attempt is also refused as **stale** when any file its manifest pins (found structurally,
``scripts.build.fresh.manifest.changed_inputs``) has changed since the manifest was written.
An attempt recorded with ``--seed-id`` (a seeded lesson ``seed-<id>``, or a measurement lesson meant to be clean
``clean-<id>``, R3) is kept apart: it never writes a verdict file, a budget or a settle item, and the fix loop never
reads it. It is also refused unless its identities are established and independent
(``lu_machinery.review.seeds.manifest.check_attempt_identity``): the writer (from ``lesson-<n>.writer.yaml``), the
reviewer (from the dispatch record), and for a linguistic seed the planter and gold checker recorded in its scoring
manifest, all as families the resolver confirms. Each violated rule is refused with its named code
(``same_family_review``, ``planter_is_writer``, ``planter_is_reviewer``, ``gold_checker_is_planter``,
``gold_checker_is_reviewer``, ``gold_check_not_passed``), an identity that cannot be established with
``seed_identity_unknown`` or ``seed_identity_mismatch``; nothing is recorded for a refused pair, so it can never
become a scored observation. The seed's identities are then written to ``seed_identities``.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # run as a file: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection
except ModuleNotFoundError as exc:
    if exc.name != "scripts":
        raise
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection  # type: ignore[no-redef]

import yaml
from lu_machinery.orchestration.task_record_store import locate_task_record, relocated_result_file, task_record_path
from lu_machinery.review import findings_db, second_seat
from lu_machinery.review.seeds import manifest as seed_manifest

from scripts.build.fresh.manifest import (
    canary_manifest_directory,
    changed_inputs,
    receipt_store_file,
    receipt_store_pins,
)
from scripts.build.fresh.path_guard import canary_state_dir, checked_existing_path
from scripts.review import fixloop
from scripts.review.receipts import ledger as receipt_ledger
from scripts.review.validate.validate import (
    PROMPT_SHA_PLACEHOLDER,
    ReviewReturnError,
    extract_review_yaml,
    validate_review,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
TREE = "curriculum/l2-uk-en"
TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")

# record's own rejection codes, beside the validator's (scripts/review/validate/codes.py).
MANIFEST_INPUTS_STALE = "manifest_inputs_stale"
ATTEMPT_IDENTITY_MISMATCH = "attempt_identity_mismatch"
SAME_FAMILY_REVIEW = "same_family_review"
WRITER_IDENTITY_UNKNOWN = "writer_identity_unknown"
ATTEMPT_RETURN_CONFLICT = "attempt_return_conflict"
SEED_ID_UNRECOGNISED = "seed_id_unrecognised"
SEED_UNSUPPORTED = "seed_unsupported"
BUDGET_TERMINAL = "budget_terminal"
PROMPT_SHA256_UNATTESTABLE = "prompt_sha256_unattestable"
REVIEW_RETURN_TASK_MISMATCH = "review_return_task_mismatch"
PREVIOUS_LEDGER_MISMATCH = "previous_ledger_mismatch"
FINDINGS_DB_NOT_SHARED = "findings_db_not_shared"
# Rules core P2: a Ukrainian review runs these Sources operations. An APPROVE whose ledger has no successful
# receipt of one is rejected with ``required_source_missing_<tool>``, one code per missing operation.
REQUIRED_APPROVAL_SOURCES = ("verify_words", "query_cefr_level", "check_russian_shadow")
REQUIRED_SOURCE_MISSING = "required_source_missing_"


class RecordError(Exception):
    """Nothing could be recorded (unknown identity, unusable manifest, an attempt recorded twice)."""

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(f"{code}: {message}" if code else message)
        self.code = code


@dataclass
class Outcome:
    accepted: bool
    verdict: str
    review_id: str
    attempt_id: str
    kind: str
    findings: int = 0
    rejection_codes: list[str] = field(default_factory=list)
    settle_items: list[int] = field(default_factory=list)
    agreement: dict[str, Any] | None = None
    verdict_file: str | None = None
    saved_return: str | None = None
    terminal: list[dict[str, Any]] = field(default_factory=list)
    replay: bool = False
    seed_id: str | None = None
    moot_items: list[int] = field(default_factory=list)
    moot_note: str | None = None
    projection_error: str | None = None
    next: str | None = None

    def payload(self) -> dict[str, Any]:
        return {
            key: value
            for key, value in self.__dict__.items()
            if value not in (None, [], False) or key in ("accepted", "findings")
        }


# --- identity ---------------------------------------------------------------------------


def _read_dispatch_record(task_id: str, tasks_dir: Path) -> tuple[Any, Path]:
    """Read one safe dispatch identity record and return its actual provenance path."""
    if not TOKEN_RE.fullmatch(task_id):
        raise RecordError(f"task id {task_id!r} is not a task token")
    path = locate_task_record(Path(tasks_dir), task_id) or task_record_path(Path(tasks_dir), task_id)
    try:
        task = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RecordError(
            f"the dispatch record {path} is unreadable ({error}); the reviewer's identity is unknown"
        ) from error
    return task, path


def resolve_reviewer_identity(task_id: str, tasks_dir: Path) -> dict[str, str]:
    """The reviewer's model, harness and family from the dispatch record; unknown identities refuse."""
    task, path = _read_dispatch_record(task_id, tasks_dir)
    return identity_from_record(task, task_id, record_path=path)


# PROMPT_SHA_PLACEHOLDER (imported from the validator, whose draft check accepts it):
# the return templates print ``prompt_sha256: "<prompt_sha256>"`` for the seat, but a prompt cannot contain its own
# hash (#9022). The value the field records is the sha256 of the **rendered review prompt** — the file the prompt
# check verifies byte for byte and the dispatch was given (the record's ``prompt_sha256``, taken before the runtime
# appends its own blocks). The recorder attests it only when that dispatch hash equals a fresh render of this
# attempt's manifest with this attempt's ids, so a wrong or stale task record can never supply it.
_REVIEWER_LINE = re.compile(r"(?:\A\ufeff|(?<![^\r\n]))reviewer:(?:\r\n?|\n)")
_PLACEHOLDER_LINE = re.compile(
    r"""(?<![^\r\n])[ \t]+prompt_sha256:[ \t]*(?P<value>(?P<q>["']?)<prompt_sha256>(?P=q))[ \t]*(?=[\r\n]|\Z)"""
)
_YAML_STR = "tag:yaml.org,2002:str"
HEX64 = re.compile(r"[0-9a-f]{64}")


def dispatch_prompt_sha256(
    task_id: str, tasks_dir: Path, *, review_id: str, attempt_id: str, manifest_sha256: str
) -> str | None:
    """The sha256 of the prompt a dispatch was given, only from the task bound to this review attempt.

    The dispatch record must name this ``review_id``, ``attempt_id`` and manifest hash in its ``review_attempt``
    block (written by legacy dispatch; an attempt id is never reused, #8517), so the record of another
    seat, or a record without that block, supplies nothing.
    """
    path = locate_task_record(Path(tasks_dir), task_id) or task_record_path(Path(tasks_dir), task_id)
    try:
        task = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(task, dict):
        return None
    bound = task.get("review_attempt")
    if bound != {"review_id": review_id, "attempt_id": attempt_id, "manifest_sha256": manifest_sha256}:
        return None
    value = task.get("prompt_sha256")
    return value if isinstance(value, str) and HEX64.fullmatch(value) else None


def _render_prompt_sha256(
    manifest_path: Path, root: Path, review_id: str, attempt_id: str, review_access: str = "isolated",
    *, rules_context: tuple[str, dict[str, Any]] | None = None,
) -> tuple[str | None, str]:
    """``(sha256, "")`` of this manifest's review prompt rendered with these ids, or ``(None, why it cannot be)``."""
    from scripts.review.prompts.render import RenderError, render

    try:
        rendered = render(
            Path(manifest_path), repo_root=root, review_id=review_id, attempt_id=attempt_id,
            review_access=review_access, rules_context=rules_context,
        )
    except (RenderError, OSError, ValueError) as error:
        return None, str(error)
    return rendered.prompt_sha256, ""


def rendered_prompt_sha256(
    manifest_path: Path, root: Path, review_id: str, attempt_id: str, review_access: str = "isolated"
) -> str | None:
    """The sha256 of this manifest's review prompt rendered with these ids, or ``None`` when it cannot be rendered."""
    return _render_prompt_sha256(manifest_path, root, review_id, attempt_id, review_access)[0]


def _reviewer_prompt_sha256_nodes(root: yaml.Node | None) -> tuple[yaml.ScalarNode, yaml.Node, yaml.ScalarNode] | None:
    """Return the unique ``reviewer`` entry and its unique ``prompt_sha256`` scalar.

    Every key of both mappings must be a string scalar other than ``<<``: a merge (``<<`` in any quoting or escape,
    which some parsers merge even when quoted) or a key under another tag (``!!binary``) can carry a second
    ``reviewer`` or ``prompt_sha256`` that ``safe_load`` flattens away or another parser reads.
    """

    def unique_entry(node: yaml.Node | None, name: str) -> tuple[yaml.ScalarNode, yaml.Node] | None:
        if not isinstance(node, yaml.MappingNode):
            return None
        found = []
        for key, value in node.value:
            if not (isinstance(key, yaml.ScalarNode) and key.tag == _YAML_STR) or key.value == "<<":
                return None
            if key.value == name:
                found.append((key, value))
        return found[0] if len(found) == 1 else None

    reviewer = unique_entry(root, "reviewer")
    if reviewer is None:
        return None
    key, mapping = reviewer
    field = unique_entry(mapping, "prompt_sha256")
    if field is None or not isinstance(field[1], yaml.ScalarNode):
        return None
    return key, mapping, field[1]


def attest_prompt_sha256(data: bytes, attested: str | None) -> bytes:
    """Fill ``reviewer.prompt_sha256`` when, and only when, the seat left the template placeholder there.

    The document must hold one ``reviewer`` mapping with one ``prompt_sha256`` key (in any YAML spelling), and only
    plain string keys at both levels, so no parser can read another value; bytes that are not UTF-8 are not
    replaced. Only the parsed scalar's span on the exact placeholder line (matching quotes or none) is touched.
    If the result would change another field, or there is no attested hash, leave the original bytes intact.
    """
    if attested is None:
        return data
    try:
        text = data.decode("utf-8")
        original = yaml.safe_load(text)
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except (UnicodeDecodeError, yaml.YAMLError):
        return data
    reviewer = original.get("reviewer") if isinstance(original, dict) else None
    if not isinstance(reviewer, dict) or reviewer.get("prompt_sha256") != PROMPT_SHA_PLACEHOLDER:
        return data
    nodes = _reviewer_prompt_sha256_nodes(root)
    if nodes is None:
        return data
    reviewer_key, mapping, scalar = nodes
    reviewer_start = reviewer_key.start_mark.index
    if reviewer_start == 1 and text.startswith("\ufeff"):
        reviewer_start = 0
    header = _REVIEWER_LINE.match(text, reviewer_start)
    if header is None:
        return data

    start, end = scalar.start_mark.index, scalar.end_mark.index
    matches = list(_PLACEHOLDER_LINE.finditer(text, header.end(), mapping.end_mark.index))
    if len(matches) != 1 or matches[0].span("value") != (start, end):
        return data
    replaced = f'{text[:start]}"{attested}"{text[end:]}'.encode()
    try:
        filled = yaml.safe_load(replaced)
    except yaml.YAMLError:
        return data
    expected = {**original, "reviewer": {**reviewer, "prompt_sha256": attested}}
    return replaced if filled == expected else data


def _carries_placeholder(data: bytes) -> bool:
    """Whether the return leaves the template's ``reviewer.prompt_sha256`` placeholder for the recorder to attest."""
    loaded = _load_yaml_bytes(data)
    reviewer = loaded.get("reviewer") if isinstance(loaded, dict) else None
    return isinstance(reviewer, dict) and reviewer.get("prompt_sha256") == PROMPT_SHA_PLACEHOLDER


def _verify_task_return(
    data: bytes, task_id: str, tasks_dir: Path, *, review_id: str, attempt_id: str, manifest_sha256: str
) -> None:
    """Match the raw return to the parent-saved result and its terminal dispatch hash."""
    path = locate_task_record(Path(tasks_dir), task_id) or task_record_path(Path(tasks_dir), task_id)
    try:
        task = json.loads(path.read_bytes())
        bound = {"review_id": review_id, "attempt_id": attempt_id, "manifest_sha256": manifest_sha256}
        saved_path = Path(tasks_dir) / f"{task_id}.result"
        matched = (
            task.get("review_attempt") == bound
            and task.get("status") == "done"
            and isinstance(task.get("result_file"), str)
            and Path(task["result_file"]).resolve() == saved_path.resolve()
            and task.get("result_sha256") == hashlib.sha256(data).hexdigest()
            and Path(relocated_result_file(path, str(saved_path))).read_bytes() == data
        )
    except (OSError, ValueError, TypeError, AttributeError):
        matched = False
    if not matched:
        raise RecordError(
            "the review return is not the bound task's saved result; nothing was recorded and the attempt id is unspent",
            REVIEW_RETURN_TASK_MISMATCH,
        )


def attested_return(
    data: bytes,
    *,
    task_id: str,
    tasks_dir: Path,
    manifest_path: Path,
    root: Path,
    review_id: str,
    attempt_id: str,
    manifest_sha256: str,
) -> bytes:
    """Extract the mapping and attest its prompt hash, binding the original whole return first.

    A formal bound return must first match its task's saved result and terminal hash, including when it carries
    a real prompt hash. An unbound custom return without the placeholder is passed to the validator. One with it would only be
    rejected as ``schema_invalid`` and spend the attempt id (ids are never reused, #8517), so each way the
    attestation can fail is named and raised here, before anything is saved or written.
    """
    try:
        extracted = extract_review_yaml(data)
    except ReviewReturnError as exc:
        raise RecordError(str(exc), exc.code) from exc
    if not _carries_placeholder(extracted):
        # Older custom returns with a real hash retain their validator path. A
        # formal attempt cannot bypass the task binding by supplying a real hash.
        path = locate_task_record(Path(tasks_dir), task_id) or task_record_path(Path(tasks_dir), task_id)
        task = json.loads(path.read_bytes())
        if isinstance(task, dict) and task.get("review_attempt") is not None:
            _verify_task_return(
                data, task_id, tasks_dir, review_id=review_id, attempt_id=attempt_id, manifest_sha256=manifest_sha256
            )
        return extracted

    def refuse(cause: str) -> RecordError:
        return RecordError(
            f"reviewer.prompt_sha256 is the template placeholder and cannot be attested: {cause}; "
            "nothing was recorded and the attempt id is unspent",
            PROMPT_SHA256_UNATTESTABLE,
        )

    sent = dispatch_prompt_sha256(
        task_id, tasks_dir, review_id=review_id, attempt_id=attempt_id, manifest_sha256=manifest_sha256
    )
    if sent is None:
        raise refuse(
            f"the dispatch record {task_id} is not bound to review {review_id} attempt {attempt_id} of this manifest "
            "or holds no prompt_sha256"
        )
    _verify_task_return(
        data, task_id, tasks_dir, review_id=review_id, attempt_id=attempt_id, manifest_sha256=manifest_sha256
    )
    path = locate_task_record(Path(tasks_dir), task_id) or task_record_path(Path(tasks_dir), task_id)
    task = json.loads(path.read_bytes())
    from lu_machinery.review.render_contract import recorded_core_context

    try:
        prompt = Path(task["prompt_file"]).read_bytes()
        contract = task["review_contract"]
        if hashlib.sha256(prompt).hexdigest() != sent or contract.get("prompt_sha256") != sent:
            raise ValueError("saved prompt hash differs")
        rules_context = recorded_core_context(contract["machinery_dependencies"]["rules_core"], prompt.decode("utf-8"))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise refuse(f"the dispatch hash {sent} is not the hash of this attempt's recorded prompt ({exc})") from exc
    rendered, why = _render_prompt_sha256(
        manifest_path, root, review_id, attempt_id, task.get("review_access", "isolated"), rules_context=rules_context,
    )
    if rendered is None:
        raise refuse(f"the prompt cannot be rendered from {manifest_path} ({why})")
    if rendered != sent:
        raise refuse(f"the dispatch hash {sent} is not the hash of this attempt's rendered prompt ({rendered})")
    filled = attest_prompt_sha256(extracted, sent)
    if filled == extracted:
        raise refuse(
            "the placeholder line is not in the form the recorder can replace (the single indented prompt_sha256 line "
            "in reviewer:, its value exactly <prompt_sha256>, quoted or bare)"
        )
    return filled


def identity_from_record(task: Any, task_id: str, *, record_path: Path | str | None = None) -> dict[str, str]:
    """The reviewer's ``model``, ``harness`` and ``family`` from an already-parsed dispatch record.

    Takes the parsed record itself (not a path) so a caller that has already read and checked a record
    (e.g. ``adjudicate.check_dispatch_binding``) derives identity from that same parse: nothing here
    re-reads the file, so a record replaced on disk between a caller's read and this call cannot change
    the identity returned. ``record_path``, when known to the caller, names the file in the "not an object"
    message instead of the task id, which is not a filesystem path.
    """
    if not isinstance(task, dict):
        raise RecordError(f"the dispatch record {record_path if record_path is not None else task_id} is not an object")
    harness = task.get("agent")
    if not isinstance(harness, str) or not harness.strip():
        raise RecordError(f"the dispatch record {task_id} names no harness")
    if harness == "cursor":  # a multi-model harness: only a concrete, attested model counts
        model = task.get("resolved_model") if task.get("resolved_model_known") is True else None
        identifier = f"cursor:{model}" if model else None
    else:
        model = (
            task.get("resolved_model")
            if task.get("review_access") == "full" and task.get("resolved_model_known") is True
            else task.get("model")
        )
        identifier = model
    if not isinstance(model, str) or not model.strip() or identifier is None:
        raise RecordError(f"the dispatch record {task_id} names no attested model")
    try:
        family = second_seat.concrete_family(identifier, what=f"dispatch record {task_id}")
    except second_seat.IdentityError as error:
        raise RecordError(str(error)) from error
    access = task.get("review_access", "isolated")  # older task records predate full mode
    if access not in ("full", "isolated"):
        raise RecordError("dispatch record has an unknown review access mode", "review_access_invalid")
    if access == "full" and {"claude": "anthropic", "codex": "openai", "agy": "google"}.get(harness) != family:
        raise RecordError("full review requires a supported Ukrainian seat", "full_review_harness_unsupported")
    if access == "full" and not isinstance(task.get("review_attempt"), dict):
        raise RecordError("full access requires a bound dispatch record", REVIEW_RETURN_TASK_MISMATCH)
    return {"model": model.strip(), "harness": harness.strip(), "family": family}


def _writer_family(directory: Path, lesson_n: int) -> str:
    """The writer's family from ``lesson-<n>.writer.yaml``; an unresolvable writer refuses (nothing is recorded)."""
    try:
        return second_seat.writer_family(directory, lesson_n)
    except second_seat.IdentityError as error:
        raise RecordError(str(error), WRITER_IDENTITY_UNKNOWN) from error


def _check_seed_identity(
    conn: SQLiteConnection,
    root: Path,
    seed_id: str,
    target: tuple[str, str, int],
    writer: str,
    reviewer_family: str,
) -> None:
    """Refuse a measurement attempt whose identities are unknown or break an independence rule (fail closed).

    On success the seed's identities are written to ``seed_identities`` (a clean lesson has no planter or gold
    checker, so it has no row).
    """
    try:
        record = seed_manifest.check_attempt_identity(
            seed_id, target=target, writer_family=writer, reviewer_family=reviewer_family, repo_root=root
        )
    except seed_manifest.MeasurementError as error:
        raise RecordError(str(error).removeprefix(f"{error.code}: "), error.code) from error
    if isinstance(record, seed_manifest.Seed):
        with findings_db.transaction(conn):
            findings_db.record_seed_identity(conn, record.identity_row())


# --- files ------------------------------------------------------------------------------


def _load_yaml_bytes(data: bytes) -> Any:
    try:
        return yaml.safe_load(data)
    except yaml.YAMLError:
        return None


def _reserve_return(
    root: Path, directory: Path, name: str, data: bytes, *, canary_dir: Path | None = None
) -> tuple[Path, str]:
    """Reserve ``name`` for this return's bytes; the sha256 of ``data`` is what every later step is held to.

    The bytes are written and fsynced to an exclusively created temporary file (mkstemp: ``O_CREAT|O_EXCL``)
    and then linked to the name, which fails when the name is taken: exactly one recorder creates it, and it
    appears complete, so a crash never leaves a partial file that would wedge the attempt id. Whoever finds
    the name taken reads it back; a different return under this attempt id is refused
    (``attempt_return_conflict``), an identical one is the same attempt again.
    """
    boundary = canary_dir.relative_to(root) if canary_dir else f"{TREE}/evidence"
    target = checked_existing_path(root, directory / name, boundary)
    digest = hashlib.sha256(data).hexdigest()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{name}.", dir=target.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            os.fchmod(stream.fileno(), 0o644)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        with contextlib.suppress(FileExistsError):
            os.link(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    _require_saved(target, digest, name)
    return target, digest


def _validate_private_copy(name: str, data: bytes, **kwargs: Any) -> Any:
    """Run the validator on ``data`` itself: a copy in a private directory, never the reserved file."""
    with tempfile.TemporaryDirectory(prefix=".review-return.") as private:
        copy = Path(private) / name
        copy.write_bytes(data)
        return validate_review(copy, **kwargs)


def _require_saved(target: Path, digest: str, name: str) -> None:
    """The reserved file must still hold exactly the bytes being recorded."""
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise RecordError(f"{name} holds a different return for this attempt", ATTEMPT_RETURN_CONFLICT)


def _publish(
    outcome: Outcome, conn: SQLiteConnection, root: Path, level: str, slug: str, kind: str, lesson_n: int | None,
    *, canary_dir: Path | None = None,
) -> None:
    """Project the database's latest accepted attempt of the target into its verdict file (after the commit)."""
    try:
        path = fixloop.publish_projection(conn, root, level, slug, kind, lesson_n, canary_dir=canary_dir)
    except (OSError, ValueError) as error:
        outcome.projection_error = f"{fixloop.projection_name(kind, lesson_n)} could not be written: {error}"
        outcome.next = "record the same attempt again to repair the canary verdict" if canary_dir else (
            f"the attempt is recorded but its verdict file is stale (the module holds): "
            f"python -m scripts.review.fixloop verdict {level} {slug} --repair-projections"
        )
        return
    outcome.verdict_file = _rel(root, path)


# --- the manifest -----------------------------------------------------------------------


def _load_manifest(manifest_path: Path) -> tuple[dict[str, Any], str]:
    try:
        data = Path(manifest_path).read_bytes()
    except OSError as error:
        raise RecordError(f"the manifest {manifest_path} is unreadable: {error}") from error
    manifest = _load_yaml_bytes(data)
    if not isinstance(manifest, dict) or manifest.get("kind") not in ("plan", "lesson"):
        raise RecordError(f"{manifest_path} is not a plan or lesson review manifest")
    if not isinstance(manifest.get("level"), str) or not isinstance(manifest.get("slug"), str):
        raise RecordError(f"{manifest_path} names no level and slug")
    if manifest["kind"] == "lesson" and not isinstance(manifest.get("lesson"), int):
        raise RecordError(f"{manifest_path} names no lesson number")
    return manifest, hashlib.sha256(data).hexdigest()


def _canary_directory(root: Path, manifest_path: Path, manifest: dict[str, Any]) -> Path | None:
    directory = canary_manifest_directory(manifest, root)
    path = Path(os.path.abspath(manifest_path))
    if directory is None and not canary_state_dir(root, manifest["level"], manifest["slug"], path.parent):
        return None
    if directory is None or path != directory / f"lesson-{manifest.get('lesson')}.manifest.yaml" or path.resolve() != path:
        raise RecordError("use the current manifest in its pinned canary directory", "canary_review_layout_invalid")
    return directory


def _stale_message(root: Path, manifest: dict[str, Any]) -> str | None:
    """A lesson manifest's changed pins, as one message; None when every pinned file is unchanged."""
    changed = changed_inputs(manifest, root)
    if not changed:
        return None
    return "; ".join(
        f"{item['input']} ({item['entry']['path']}) {'is gone' if item['current_sha256'] is None else 'changed'}"
        for item in changed
    )


def _previous_ledger(manifest: dict[str, Any], given: Path | None) -> Path | None:
    """A re-review's previous ledger: ``given``, else the manifest's receipt-store pin, holding the pinned bytes.

    The validator resolves a ``resolved`` or ``persisting`` finding's receipts in this ledger, so it must be
    the ledger the manifest pinned; anything else is a driver error (``previous_ledger_mismatch``).
    """
    pins = receipt_store_pins(manifest)
    if not pins:
        return given
    entry = pins[0][1]
    try:
        path = given if given is not None else receipt_store_file(entry["path"])
        actual = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except (OSError, ValueError) as err:
        raise RecordError(
            f"the previous ledger {entry['path']} is unreadable ({err})", PREVIOUS_LEDGER_MISMATCH
        ) from err
    if actual != entry["sha256"]:
        raise RecordError(
            f"{path} is not the previous ledger the manifest pins ({entry['path']})", PREVIOUS_LEDGER_MISMATCH
        )
    return Path(path)


# --- recording --------------------------------------------------------------------------


def record_return(
    review_path: Path | None,
    *,
    manifest_path: Path,
    ledger_path: Path | None = None,
    task_id: str,
    document_path: Path | None = None,
    previous_ledger_path: Path | None = None,
    repo_root: Path | None = None,
    db_path: Path | None = None,
    tasks_dir: Path | None = None,
    writer_record_dir: Path | None = None,
    review_id: str | None = None,
    attempt_id: str | None = None,
    seed_id: str | None = None,
    second: bool = False,
    failure: str | None = None,
    now: str | None = None,
) -> Outcome:
    """Record one attempt (a return, or with ``failure`` a review that returned none). See the module docstring."""
    root = Path(repo_root if repo_root is not None else REPO_ROOT).resolve()
    manifest, manifest_sha = _load_manifest(manifest_path)
    kind, level, slug = manifest["kind"], manifest["level"], manifest["slug"]
    lesson_n = manifest["lesson"] if kind == "lesson" else None
    canary = _canary_directory(root, manifest_path, manifest)
    directory = canary or fixloop.state_dir(root, level, slug)
    if kind == "lesson" and canary is None and seed_id is None and os.getenv("LEARN_UKRAINIAN_DISPATCH_TASK_ID"):
        shared_db = findings_db.db_path(level, root)
        resolved_shared_db = shared_db.resolve()
        scratch = os.getenv("LU_TASK_SCRATCH")
        if (db_path is not None and db_path.resolve() != resolved_shared_db) or (
            scratch and resolved_shared_db.is_relative_to(Path(scratch).resolve())
        ):
            raise RecordError(
                "dispatched lesson recording requires the configured shared findings database. "
                "Omit --db and check the durable state binding",
                FINDINGS_DB_NOT_SHARED,
            )
        db_path = shared_db
    writer_directory = directory
    if writer_record_dir is not None:
        writer_directory = writer_record_dir.resolve()
        if canary is None or writer_directory.is_relative_to(root):
            raise RecordError("a canary writer record must stay outside the review checkout", "canary_writer_path_invalid")
    moment = now or findings_db.now_iso()

    data = b""
    echoed: dict[str, Any] = {}
    if failure is None:
        if review_path is None or ledger_path is None:
            raise RecordError("a review return needs the review file and --ledger")
        data = Path(review_path).read_bytes()
        try:
            loaded = _load_yaml_bytes(extract_review_yaml(data))
        except ReviewReturnError as exc:
            raise RecordError(str(exc), exc.code) from exc
        attempt_block = loaded.get("attempt") if isinstance(loaded, dict) else None
        echoed = attempt_block if isinstance(attempt_block, dict) else {}
        previous_ledger_path = _previous_ledger(manifest, previous_ledger_path)
    ids = {"review_id": review_id or echoed.get("review_id"), "attempt_id": attempt_id or echoed.get("attempt_id")}
    for name, value in ids.items():
        if not isinstance(value, str) or not TOKEN_RE.fullmatch(value):
            raise RecordError(f"{name} is missing or not a safe token: pass --{name.replace('_', '-')}")
    review_id, attempt_id = ids["review_id"], ids["attempt_id"]

    tasks_root = Path(tasks_dir) if tasks_dir else findings_db.batch_root(root) / "batch_state" / "tasks"
    task_record, task_record_file = _read_dispatch_record(task_id, tasks_root)
    identity = identity_from_record(task_record, task_id, record_path=task_record_file)
    identity["access"] = task_record.get("review_access", "isolated")
    if canary:
        from scripts.review.prompts.eligibility import pin_refusals

        refusals = pin_refusals(manifest, root)
        if refusals:
            raise RecordError(str(refusals[0]), refusals[0].code)
        if seed_id is not None or second:
            raise RecordError("canary recording supports first-seat attempts only", "canary_review_role_invalid")
        if identity["access"] == "full" and writer_record_dir is None:
            raise RecordError("full canary recording requires --writer-record-dir", "canary_writer_path_invalid")
        local_db = canary / "review-findings.sqlite"
        if db_path is not None and Path(os.path.abspath(db_path)) != local_db:
            raise RecordError("canary recording requires its local findings database", "canary_db_path_invalid")
        db_files = (Path(f"{local_db}{suffix}") for suffix in ("", "-journal", "-wal", "-shm"))
        for path in (*db_files, writer_directory / f"lesson-{lesson_n}.writer.yaml"):
            if path.resolve() != path:
                raise RecordError(f"canary recording requires a local {path.name}", "canary_review_layout_invalid")
        db_path = local_db
    if failure is None:
        data = attested_return(
            data,
            task_id=task_id,
            tasks_dir=tasks_root,
            manifest_path=manifest_path,
            root=root,
            review_id=review_id,
            attempt_id=attempt_id,
            manifest_sha256=manifest_sha,
        )
    params = findings_db.load_parameters()
    if second and kind != "lesson":
        raise RecordError("a second seat reviews lessons, not plans")
    if seed_id is not None:
        if kind != "lesson":
            raise RecordError("a measurement attempt reviews a lesson; plan measurement is not built", SEED_UNSUPPORTED)
        if second:
            raise RecordError("a measurement attempt is a first-seat attempt", SEED_UNSUPPORTED)
        if not (seed_manifest.SEED_ID_RE.fullmatch(seed_id) or seed_manifest.CLEAN_ID_RE.fullmatch(seed_id)):
            raise RecordError(
                f"--seed-id {seed_id!r} must be {seed_manifest.SEED_PREFIX}<token> or {seed_manifest.CLEAN_PREFIX}<token>",
                SEED_ID_UNRECOGNISED,
            )
    conn = findings_db.connect(db_path or findings_db.db_path(level, root))
    try:
        existing = findings_db.get_attempt(conn, review_id, attempt_id)
        if failure is not None:
            if existing is None and seed_id is not None:
                _check_seed_identity(
                    conn,
                    root,
                    seed_id,
                    (level, slug, lesson_n),
                    _writer_family(writer_directory, lesson_n),
                    identity["family"],
                )
            return _record_failure(
                conn,
                review_id,
                attempt_id,
                kind,
                level,
                slug,
                lesson_n,
                manifest_sha,
                identity,
                task_id,
                failure,
                params,
                seed_id,
                second,
                moment,
            )
        writer = None
        if existing is None and kind == "lesson":
            writer = _writer_family(writer_directory, lesson_n)
        if existing is None and seed_id is not None:
            _check_seed_identity(conn, root, seed_id, (level, slug, lesson_n), writer, identity["family"])
        name = f"lesson-{lesson_n}.review.{attempt_id}.yaml" if kind == "lesson" else f"plan-review.{attempt_id}.yaml"
        saved, return_sha = _reserve_return(root, directory, name, data, canary_dir=canary)
        verify_saved = functools.partial(_require_saved, saved, return_sha, name)
        if existing is not None:
            return _replay(conn, root, directory, existing, return_sha, saved, kind, lesson_n, moment, canary_dir=canary)
        first = None
        preset: list[str] = []
        same_family = writer is not None and identity["family"] == writer
        second_seat_pending = second and not same_family
        if same_family:
            preset.append(SAME_FAMILY_REVIEW)  # the seat is the writer's own family: it may not review the lesson
        elif second_seat_pending:
            try:
                # a cheap early refusal only (fails fast before validation); it is never the basis of
                # acceptance or pairing, which are decided again inside the write transaction below,
                # against the latest accepted first attempt read under the write lock
                second_seat.check_eligible(
                    conn,
                    level=level,
                    slug=slug,
                    lesson_n=lesson_n,
                    manifest_sha256=manifest_sha,
                    first_attempt=None,
                    second_family=identity["family"],
                    writer=writer,
                    params=params,
                )
            except second_seat.SecondSeatError as error:
                raise RecordError(str(error)) from error
        terminal_budget = None
        budgeted = kind == "lesson" and seed_id is None and not second
        codes = list(
            dict.fromkeys(
                [
                    *preset,
                    *_rejection_codes(
                        root,
                        manifest,
                        manifest_sha,
                        kind,
                        name,
                        data,
                        manifest_path,
                        document_path,
                        ledger_path,
                        previous_ledger_path,
                        echoed,
                        ids,
                        identity["access"],
                    ),
                ]
            )
        )
        review = _load_yaml_bytes(data)
        verdict = "REJECTED" if codes else review_verdict(review)
        row = {
            "review_id": review_id,
            "attempt_id": attempt_id,
            "kind": kind,
            "level": level,
            "slug": slug,
            "lesson_n": lesson_n,
            "manifest_sha256": manifest_sha,
            "reviewer_model": identity["model"],
            "reviewer_family": identity["family"],
            "harness": identity["harness"],
            "access": identity["access"],
            "prompt_sha256": (review.get("reviewer") or {}).get("prompt_sha256")
            if isinstance(review, dict) and not codes
            else None,
            "verdict": verdict,
            "validated_at": moment,
            "rejection_codes_json": findings_db.dumps(codes) if codes else None,
            "task_id": task_id,
            "role": "second" if second else "first",
            "seed_id": seed_id,
            "writer_family": writer,
            "return_sha256": return_sha,
        }
        try:
            with findings_db.transaction(conn):  # the budget check, the attempt row and the increment are one write
                if second_seat_pending:  # eligibility and pairing, decided now, against the latest accepted first
                    try:
                        first = second_seat.check_eligible(
                            conn,
                            level=level,
                            slug=slug,
                            lesson_n=lesson_n,
                            manifest_sha256=manifest_sha,
                            first_attempt=None,
                            second_family=identity["family"],
                            writer=writer,
                            params=params,
                        )
                    except second_seat.SecondSeatError as error:
                        raise RecordError(str(error)) from error
                if budgeted:  # the only budget read that decides the outcome: it sees every committed decision
                    terminal_budget = _terminal_budget(conn, root, level, slug, lesson_n, manifest_sha, params)
                    if terminal_budget is not None:
                        codes = list(dict.fromkeys([BUDGET_TERMINAL, *codes]))
                        row.update(
                            verdict="REJECTED", prompt_sha256=None, rejection_codes_json=findings_db.dumps(codes)
                        )
                if codes:
                    findings_db.insert_attempt(conn, row)
                    verify_saved()  # what is stored is what was validated and hashed, or nothing is recorded
                    outcome = Outcome(
                        False,
                        "REJECTED",
                        review_id,
                        attempt_id,
                        kind,
                        rejection_codes=codes,
                        saved_return=_rel(root, saved),
                        seed_id=seed_id,
                        next=(
                            f"{terminal_budget}; the operator decides: python -m scripts.review.fixloop budget-decision"
                            f" {level} {slug} {lesson_n} --decision ... --decided-by ..."
                            if BUDGET_TERMINAL in codes
                            else f"count it as a failed review: record --failure rejected_return --review-id {review_id} --attempt-id {attempt_id}"
                        ),
                    )
                else:
                    outcome = _persist_accepted(
                        conn, root, directory, review, row, seed_id, second, first, moment, verify_saved
                    )
            if not outcome.accepted:
                return outcome
        except sqlite3.IntegrityError:  # a concurrent recorder committed this attempt first
            existing = findings_db.get_attempt(conn, review_id, attempt_id)
            if existing is None:
                raise
            return _replay(conn, root, directory, existing, return_sha, saved, kind, lesson_n, moment, canary_dir=canary)
        outcome.saved_return = _rel(root, saved)
        if seed_id is None and not second:
            _publish(outcome, conn, root, level, slug, kind, lesson_n, canary_dir=canary)
            outcome.terminal = _terminal_now(conn, level, slug, lesson_n, params)
        return outcome
    finally:
        conn.close()


def _terminal_budget(
    conn: SQLiteConnection,
    root: Path,
    level: str,
    slug: str,
    lesson_n: int,
    manifest_sha: str,
    params: dict[str, Any],
) -> str | None:
    """Why a new first-seat attempt of the lesson is past a terminal budget (the operator has not decided), or None.

    The REVISE budget is the lesson's own: past it, every attempt is refused. The regeneration budget is the
    module's: once spent, a lesson still REVISE on the manifest under review cannot be regenerated, so a
    review of that same manifest only cycles; a review of a new manifest (the last regeneration's) stays open.
    """
    if findings_db.revise_budget_terminal(conn, level, slug, lesson_n, params):
        return (
            f"lesson {lesson_n}: REVISE round {findings_db.module_budgets(conn, level, slug)[lesson_n]['revise_rounds']}"
            f" exceeds {params['max_revise_rounds']}; no further round is allowed"
        )
    latest = findings_db.latest_accepted(conn, level, slug, "lesson", lesson_n)
    if latest is None or latest["verdict"] != "REVISE" or latest["manifest_sha256"] != manifest_sha:
        return None
    try:
        lesson_count = len(fixloop.plan_lessons(root, level, slug))
    except fixloop.FixLoopError as error:
        raise RecordError(
            f"the module's lessons are unknown ({error}); the regeneration budget cannot be checked"
        ) from error
    if findings_db.regeneration_budget_terminal(conn, level, slug, lesson_count, params):
        return (
            f"the regeneration budget of {level}/{slug} is spent and lesson {lesson_n} is still REVISE on this manifest"
        )
    return None


def review_verdict(review: Any) -> str:
    """The verdict of an accepted return, recomputed from its findings exactly as the validator does."""
    from scripts.review.validate.validate import _verdict

    return _verdict(review["findings"])[0]


def _rejection_codes(
    root: Path,
    manifest: dict[str, Any],
    manifest_sha: str,
    kind: str,
    name: str,
    data: bytes,
    manifest_path: Path,
    document_path: Path | None,
    ledger_path: Path,
    previous_ledger_path: Path | None,
    echoed: dict[str, Any],
    ids: dict[str, Any],
    review_access: str = "isolated",
) -> list[str]:
    codes: list[str] = []
    for name in ("review_id", "attempt_id"):
        if echoed.get(name) not in (None, ids[name]):
            codes.append(ATTEMPT_IDENTITY_MISMATCH)
    if kind == "lesson" and _stale_message(root, manifest) is not None:
        codes.append(MANIFEST_INPUTS_STALE)
    result = _validate_private_copy(
        name,
        data,
        manifest_path=Path(manifest_path),
        document_path=document_path,
        ledger_path=Path(ledger_path),
        previous_ledger_path=previous_ledger_path,
        repo_root=root,
        review_access=review_access,
    )
    codes += [item.code for item in result.rejections]
    if result.ok and result.verdict == "APPROVE":
        codes += _missing_approval_sources(Path(ledger_path), ids, manifest_sha)
    return list(dict.fromkeys(codes))


def _missing_approval_sources(ledger_path: Path, ids: dict[str, Any], manifest_sha: str) -> list[str]:
    """``required_source_missing_<tool>`` for each required operation with no successful receipt of this attempt.

    A receipt counts when it is bound to this review, attempt and manifest, the call succeeded and its
    recorded outcome is neither an error nor unavailable evidence. An unreadable ledger proves nothing.
    """
    try:
        receipts = receipt_ledger.records(ledger_path)
    except (OSError, ValueError, receipt_ledger.LedgerError):
        receipts = []

    def succeeded(receipt: dict[str, Any], tool: str) -> bool:
        facts = receipt.get("outcome_facts")
        return (
            receipt.get("tool") == tool
            and receipt.get("review_id") == ids["review_id"]
            and receipt.get("attempt_id") == ids["attempt_id"]
            and receipt.get("manifest_sha256") == manifest_sha
            and receipt.get("status") == "ok"
            and isinstance(facts, dict)
            and facts.get("status") != "error"
            and not facts.get("unavailable", True)
        )

    return [
        f"{REQUIRED_SOURCE_MISSING}{tool}"
        for tool in REQUIRED_APPROVAL_SOURCES
        if not any(succeeded(receipt, tool) for receipt in receipts)
    ]


def _persist_accepted(
    conn: Any,
    root: Path,
    directory: Path,
    review: dict[str, Any],
    row: dict[str, Any],
    seed_id: str | None,
    second: bool,
    first: Any,
    moment: str,
    verify_saved: Callable[[], None],
) -> Outcome:
    kind, level, slug, lesson_n = row["kind"], row["level"], row["slug"], row["lesson_n"]
    findings = review["findings"]
    provenance = None
    if kind == "lesson" and seed_id is None:
        try:
            provenance = fixloop.load_provenance(directory, lesson_n)
        except fixloop.ProvenanceError:
            provenance = None
    opened: list[int] = []
    moot: list[int] = []
    moot_note = None
    agreement = None
    findings_db.insert_attempt(conn, row)
    verify_saved()  # what is stored is what was validated and hashed, or nothing is recorded
    for finding in findings:
        layer = None if seed_id is not None else fixloop.layer_for_finding(finding, provenance, kind=kind)
        findings_db.insert_finding(conn, row["review_id"], row["attempt_id"], finding, layer=layer, seed_id=seed_id)
        if seed_id is None and finding["status"] == "active" and "unsupported_by_source" in finding:
            opened.append(
                findings_db.open_settle_item(
                    conn,
                    ref=findings_db.finding_ref(row["review_id"], row["attempt_id"], finding["id"]),
                    kind="unsupported_by_source",
                    level=level,
                    slug=slug,
                    lesson_n=lesson_n,
                    manifest_sha256=row["manifest_sha256"],
                    opened_at=moment,
                )
            )
    if seed_id is None and not second:
        moot, moot_note = _close_moot(conn, root, directory, level, slug, kind, lesson_n, moment)
        opened = [item for item in opened if item not in moot]
    stored = findings_db.count_findings(conn, row["review_id"], row["attempt_id"])
    if stored != len(findings):  # no finding may be dropped between the validator and the database
        raise RecordError(f"{len(findings)} findings validated but {stored} stored; nothing was recorded")
    if seed_id is None and not second and kind == "lesson" and row["verdict"] == "REVISE":
        findings_db.bump_budget(conn, level, slug, lesson_n, "revise_rounds")
    if second:
        agreement = second_seat.record_agreement(
            conn, first, findings_db.get_attempt(conn, row["review_id"], row["attempt_id"]), opened_at=moment
        )
        opened += agreement.pop("settle_items")
    return Outcome(
        True,
        row["verdict"],
        row["review_id"],
        row["attempt_id"],
        kind,
        findings=len(findings),
        settle_items=opened,
        agreement=agreement,
        seed_id=seed_id,
        moot_items=moot,
        moot_note=moot_note,
    )


def _close_moot(
    conn: SQLiteConnection,
    root: Path,
    directory: Path,
    level: str,
    slug: str,
    kind: str,
    lesson_n: int | None,
    moment: str,
) -> tuple[list[int], str | None]:
    """The moot-close step (``fixloop.close_moot_items``) and, when it could not decide, the note saying so."""
    closed, current = fixloop.close_moot_items(conn, root, directory, level, slug, kind, lesson_n, moment=moment)
    if current.digest is not None:
        return closed, None
    return closed, (
        f"the current manifest of {fixloop.projection_name(kind, lesson_n)} cannot be established "
        f"({current.hold}: {current.detail}); older settle items were not closed. "
        f"python -m scripts.review.fixloop verdict {level} {slug} --repair-projections "
        "(or recording the same attempt again) closes them once it is"
    )


def _terminal_now(
    conn: Any, level: str, slug: str, lesson_n: int | None, params: dict[str, Any]
) -> list[dict[str, Any]]:
    """The terminal transitions the counters of ``lesson_n`` (or the plan) imply right now."""
    target = lesson_n if lesson_n is not None else findings_db.PLAN_LESSON_N
    budget = findings_db.module_budgets(conn, level, slug).get(target)
    if budget is None:
        return []
    where = f"lesson {lesson_n}" if lesson_n is not None else "the plan review"
    found = []
    if findings_db.revise_budget_terminal(conn, level, slug, target, params):
        found.append(
            {
                "transition": fixloop.TERMINAL,
                "reason": fixloop.REASON_REVISE,
                "detail": f"{where}: REVISE round {budget['revise_rounds']} exceeds {params['max_revise_rounds']}; no further round is allowed",
            }
        )
    if fixloop.review_failure_terminal(conn, level, slug, target, params):
        found.append(
            {
                "transition": fixloop.TERMINAL,
                "reason": fixloop.REASON_REVIEW_FAILURE,
                "detail": f"{where}: {budget['review_failures']} failed reviews",
            }
        )
    return found


def _replay(
    conn: SQLiteConnection,
    root: Path,
    directory: Path,
    existing: Any,
    return_sha: str,
    saved: Path,
    kind: str,
    lesson_n: int | None,
    moment: str,
    *,
    canary_dir: Path | None = None,
) -> Outcome:
    """The same return recorded again: change no attempt or finding, close what is moot, re-project the latest attempt.

    The verdict file is rewritten from the latest accepted attempt of the target, never from ``existing``:
    replaying an older attempt cannot bring back a verdict a newer one replaced.
    """
    if existing["return_sha256"] != return_sha:
        raise RecordError(
            f"attempt {existing['attempt_id']} of review {existing['review_id']} was recorded with a different return",
            ATTEMPT_RETURN_CONFLICT,
        )
    outcome = Outcome(
        existing["verdict"] in ("APPROVE", "REVISE"),
        existing["verdict"],
        existing["review_id"],
        existing["attempt_id"],
        kind,
        rejection_codes=json.loads(existing["rejection_codes_json"] or "[]"),
        saved_return=_rel(root, saved),
        replay=True,
        seed_id=existing["seed_id"],
    )
    if outcome.accepted and existing["role"] == "first" and existing["seed_id"] is None:
        with findings_db.transaction(conn):
            outcome.moot_items, outcome.moot_note = _close_moot(
                conn, root, directory, existing["level"], existing["slug"], kind, lesson_n, moment
            )
        _publish(outcome, conn, root, existing["level"], existing["slug"], kind, lesson_n, canary_dir=canary_dir)
    return outcome


def _record_failure(
    conn: Any,
    review_id: str,
    attempt_id: str,
    kind: str,
    level: str,
    slug: str,
    lesson_n: int | None,
    manifest_sha: str,
    identity: dict[str, str],
    task_id: str,
    reason: str,
    params: dict[str, Any],
    seed_id: str | None,
    second: bool,
    moment: str,
) -> Outcome:
    """Count one failed review, once. The attempt is read, decided on and written in one write transaction."""
    budget_n = lesson_n if lesson_n is not None else findings_db.PLAN_LESSON_N
    counted = seed_id is None and not second
    replayed: Outcome | None = None
    with findings_db.transaction(conn):
        existing = findings_db.get_attempt(conn, review_id, attempt_id)
        if existing is None:
            findings_db.insert_attempt(
                conn,
                {
                    "review_id": review_id,
                    "attempt_id": attempt_id,
                    "kind": kind,
                    "level": level,
                    "slug": slug,
                    "lesson_n": lesson_n,
                    "manifest_sha256": manifest_sha,
                    "reviewer_model": identity["model"],
                    "reviewer_family": identity["family"],
                    "harness": identity["harness"],
                    "access": identity["access"],
                    "verdict": "FAILED",
                    "validated_at": moment,
                    "task_id": task_id,
                    "role": "second" if second else "first",
                    "seed_id": seed_id,
                    "failure_reason": reason,
                },
            )
        # a rejected return is counted by a later --failure on its own attempt; anything else is refused
        elif existing["failure_reason"] is not None:
            replayed = Outcome(
                False, existing["verdict"], review_id, attempt_id, kind, replay=True, seed_id=existing["seed_id"]
            )
        elif existing["verdict"] != "REJECTED" or existing["manifest_sha256"] != manifest_sha:
            raise RecordError(
                f"attempt {attempt_id} of review {review_id} was already recorded as {existing['verdict']}"
            )
        else:
            counted = existing["seed_id"] is None and existing["role"] == "first"
            conn.execute(
                "UPDATE attempts SET failure_reason = ? WHERE review_id = ? AND attempt_id = ?",
                (reason, review_id, attempt_id),
            )
        if replayed is None and counted:
            findings_db.bump_budget(conn, level, slug, budget_n, "review_failures")
    if replayed is not None:
        return replayed
    outcome = Outcome(False, "FAILED", review_id, attempt_id, kind, seed_id=seed_id)
    if counted:
        outcome.terminal = _terminal_now(conn, level, slug, lesson_n, params)
    return outcome


def _rel(root: Path, path: Path | None) -> str | None:
    return path.resolve().relative_to(root).as_posix() if path is not None else None


# --- CLI --------------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.review.record",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Record one review attempt of the fresh build: validate the return with the active validator, save it,\n"
            "and on acceptance write the attempts and findings rows, then project the verdict file the landing reads,\n"
            "settle items and budgets in the configured shared batch_state/review-findings/<level>.sqlite (#8430).\n"
            "Use once per attempt, after the review seat returns. With --failure, record a review that returned\n"
            "nothing (timeout, crash, no deliverable) or count a rejected return as a failed review.\n"
            "Do NOT use it to judge a review: it re-implements no rejection of scripts.review.validate."
        ),
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.review.record review.yaml --manifest lesson-2.manifest.yaml \\\n"
            "    --lesson lesson-2.expanded.yaml --ledger batch_state/review-receipts/R/A.jsonl --task-id review-a1-m-2\n"
            "  .venv/bin/python -m scripts.review.record plan-review.return.yaml --manifest plan-review.manifest.yaml \\\n"
            "    --ledger batch_state/review-receipts/R/A.jsonl --task-id plan-review-a1-m\n"
            "  .venv/bin/python -m scripts.review.record --failure timeout --manifest lesson-2.manifest.yaml \\\n"
            "    --review-id R --attempt-id A --task-id review-a1-m-2\n"
            "\nOutputs: one JSON object on stdout. Writes the saved return, the findings database and, after the commit,\n"
            "the verdict file (a projection of the latest accepted first-seat attempt). Exit codes: 0 accepted or\n"
            "failure recorded; 1 rejected; 3 accepted or recorded and a terminal transition (operator) is reached;\n"
            "2 not recorded (error on stderr), or recorded but the verdict file could not be written (projection_error).\n"
            "Related: scripts.review.prompts.render; scripts.review.validate; "
            "docs/runbooks/formal-review-attempt-isolation.md; #9025."
        ),
    )
    parser.add_argument("review", type=Path, nargs="?", help="the reviewer's review.yaml (omit with --failure)")
    parser.add_argument(
        "--manifest",
        type=Path,
        required=True,
        help="the attempt manifest (plan-review.manifest.yaml or lesson-<n>.manifest.yaml)",
    )
    parser.add_argument(
        "--document",
        "--lesson",
        dest="document",
        type=Path,
        default=None,
        help="the expanded lesson the quotes are checked in (lesson reviews); for a plan review the plan (default: the manifest's)",
    )
    parser.add_argument("--ledger", type=Path, default=None, help="this attempt's receipt ledger")
    parser.add_argument(
        "--previous-ledger",
        type=Path,
        default=None,
        help="the previous attempt's ledger (re-reviews); default: the manifest's previous_attempt.ledger in the "
        "receipt store, whose pinned bytes it must hold",
    )
    parser.add_argument(
        "--task-id",
        required=True,
        help=(
            "dispatch task id, e.g. review-a1-m-2: identity is read from its task record; "
            "a formal return must match that done task's saved result bytes and recorded result_sha256"
        ),
    )
    parser.add_argument("--review-id", default=None, help="needed only when the return does not state it (--failure)")
    parser.add_argument("--attempt-id", default=None, help="needed only when the return does not state it (--failure)")
    parser.add_argument(
        "--seed-id",
        default=None,
        help=(
            "the attempt reviews a measurement lesson (R3): seed-<id> (a seeded lesson) or clean-<id> (meant to be clean). "
            "Recorded apart, never enters the fix loop; refused unless its identities (writer, reviewer and, for a "
            "linguistic seed, planter and gold checker, from the scoring manifest) are known and independent"
        ),
    )
    parser.add_argument(
        "--second-seat",
        action="store_true",
        help="the attempt is the second-seat review of a sampled lesson (third family, same manifest)",
    )
    parser.add_argument(
        "--failure",
        metavar="REASON",
        default=None,
        help="record a review that returned nothing (or count a rejected return) and add one review failure",
    )
    parser.add_argument("--repo-root", type=Path, default=None, help="repository root (default: this repository)")
    parser.add_argument(
        "--db", type=Path, default=None,
        help=(
            "findings database (default: batch_state/review-findings/<level>.sqlite under the configured state root, "
            "or review-findings.sqlite beside a canary manifest). Dispatched lesson reviews of record require the "
            "shared database (findings_db_not_shared)"
        ),
    )
    parser.add_argument("--tasks-dir", type=Path, default=None, help="dispatch records (default: batch_state/tasks)")
    parser.add_argument(
        "--writer-record-dir", type=Path, default=None,
        help="canary-only directory with lesson-<n>.writer.yaml, outside the review checkout; required for full access",
    )
    return parser


def _absolute(path: Path | None) -> Path | None:
    return Path(os.path.abspath(path)) if path is not None else None


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        # against the caller's working directory, before --repo-root can re-base a relative path (#9130)
        outcome = record_return(
            _absolute(args.review),
            manifest_path=_absolute(args.manifest),
            ledger_path=_absolute(args.ledger),
            task_id=args.task_id,
            document_path=_absolute(args.document),
            previous_ledger_path=_absolute(args.previous_ledger),
            repo_root=args.repo_root,
            db_path=args.db,
            tasks_dir=args.tasks_dir,
            writer_record_dir=args.writer_record_dir,
            review_id=args.review_id,
            attempt_id=args.attempt_id,
            seed_id=args.seed_id,
            second=args.second_seat,
            failure=args.failure,
        )
    except (RecordError, findings_db.FindingsDbError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(outcome.payload(), indent=2, sort_keys=True, ensure_ascii=False))
    if outcome.moot_note:
        print(f"note: {outcome.moot_note}", file=sys.stderr)
    if outcome.projection_error:
        print(f"error: {outcome.projection_error}", file=sys.stderr)
        return 2
    if outcome.terminal:
        return 3
    return 0 if outcome.accepted or args.failure is not None else 1


if __name__ == "__main__":
    sys.exit(main())
