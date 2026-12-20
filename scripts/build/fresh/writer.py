"""Writer dispatch, execution, result harvesting, and schema validation (#8431 r3 §1, §7).

The writer call:
- takes explicit --writer {claude,codex,agy} (code never auto-routes)
- requires preflight result: refuses structurally unless preflight passed (#8431 §7 row 0)
- runs scripts/dispatch.py dispatch --agent <writer> --mode read-only --worktree
  --task-id write-<level>-<slug>-<n>-<attempt>-<inputs digest>[-<effort>] --prompt-file ... --research-role writer
- runs dispatch.py wait <task-id> (wait is mandatory before reading result)
- forwards explicit effort only when supplied; completed task effort is recorded or unknown
- fails if wait reports non-done status
- saves raw reply and writer metadata (including seat model and prompt hash) with atomic writes (0o644)
  even if schema validation fails
- strips surrounding Markdown fence if present
- parses YAML into dict
- validates with E1's schema (Draft202012Validator + code checks) BEFORE anything else reads it
- writes draft with lock sidecar only after schema validation succeeds.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable, Mapping
from functools import wraps
from pathlib import Path
from typing import Any

import yaml
from lu_machinery.agent_runtime.registry import AGENTS
from lu_machinery.common.jsonl import jsonl_lines
from lu_machinery.common.task_store_paths import tasks_dir
from lu_machinery.dispatcher.store import read as read_task_record
from lu_machinery.orchestration.task_record_store import locate_task_record

from scripts.build.fresh.a1_trial import (
    CODE_WRITER_STRUCTURE_INVALID,
    A1TrialStructureError,
    apply_writer_structure,
    load_writer_structure,
    refuse_draft_trial_keys,
    writer_structure_path,
)
from scripts.build.fresh.draft_schema import (
    DraftError,
    DraftValidationError,
    validate_draft,
)
from scripts.build.fresh.path_guard import SLUG_RE
from scripts.build.fresh.preflight import PreflightResult
from scripts.build.fresh.regeneration import (
    HARNESS_EXHAUSTED,
    INPUT_KEYS,
    lesson_mutex,
    load_harness,
    load_ledger,
    record_harness_failure,
    writer_task_id,
)
from scripts.curriculum.evidence import lock

REPO_ROOT = Path(__file__).resolve().parents[3]
ALLOWED_WRITERS: tuple[str, ...] = ("claude", "codex", "agy")
WRITER_EFFORTS: tuple[str, ...] = ("low", "medium", "high", "xhigh")
DISPATCH_STARTUP_TIMEOUT_ENV = "LU_FRESH_DISPATCH_STARTUP_TIMEOUT"
DEFAULT_DISPATCH_STARTUP_TIMEOUT = 180
# subprocess can use poll(), whose timeout is a signed 32-bit millisecond count.
MAX_DISPATCH_STARTUP_TIMEOUT = 2_147_483


def dispatch_startup_timeout() -> int:
    """Return the startup subprocess timeout in seconds for fresh-build dispatch."""
    configured = os.environ.get(DISPATCH_STARTUP_TIMEOUT_ENV)
    if configured is None:
        return DEFAULT_DISPATCH_STARTUP_TIMEOUT
    error = f"{DISPATCH_STARTUP_TIMEOUT_ENV} must be a whole number of seconds from 1 to {MAX_DISPATCH_STARTUP_TIMEOUT}"
    try:
        timeout = int(configured)
    except ValueError:
        raise ValueError(error) from None
    if not 1 <= timeout <= MAX_DISPATCH_STARTUP_TIMEOUT:
        raise ValueError(error)
    return timeout


class WriterCallError(Exception):
    """Failure during the writer call or result harvesting."""

    def __init__(self, message: str, errors: list[DraftError] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.errors = errors or []


class WriterHarnessError(WriterCallError):
    """Dispatch, execution, or harvesting failed before a writer reply was available."""

    def __init__(self, message: str, *, status: str | None = None) -> None:
        super().__init__(message)
        # Capacity failures remain failures, but cannot permanently wedge a lesson.
        self.harness_chargeable = status not in ("rate_limited", "timeout")


def _available_task_id(base_id: str, *, writer: str, model: str | None, effort: str | None) -> tuple[str, bool]:
    """Reuse done/live tasks; advance only past terminal failures, preserving their records.

    Preserve legacy IDs for the same verified seat/model. Other seats use a stable
    namespace; only terminal failures or unreadable done results advance retries.
    Unreadable task records and live tasks never advance.
    """
    terminal_failures = {
        "failed",
        "timeout",
        "rate_limited",
        "cancelled",
        "crashed",
        "dry_run",
        "needs_finalize",
        "no_deliverable",
    }
    retry = 0
    original_base = base_id
    model = model or AGENTS.get(writer, {}).get("default_model")
    while True:
        task_id = base_id if retry == 0 else f"{base_id}-retry-{retry}"
        record_path = locate_task_record(tasks_dir(), task_id)
        if record_path is None:
            return task_id, False
        try:
            record = read_task_record(task_id)
            status = record.get("status") if isinstance(record, dict) else None
        except (OSError, ValueError, AttributeError, TypeError) as err:
            raise WriterHarnessError(f"Cannot read writer task record for {task_id}: {err}") from err
        if not isinstance(status, str):
            raise WriterHarnessError(f"Writer task {task_id} has unknown status: {status!r}")
        if status in terminal_failures:
            retry += 1
        elif status in {"done", "spawning", "running"}:
            recorded_model = record.get("resolved_model") or record.get("model")
            if not record.get("agent") or not recorded_model or recorded_model == "unknown" or model is None:
                raise WriterHarnessError(
                    f"Writer task {task_id} has unverified writer identity; explicit model required"
                )
            if record["agent"] != writer or recorded_model != model:
                if base_id != original_base:
                    raise WriterHarnessError(f"Writer task {task_id} has conflicting seat identity")
                identity = json.dumps([writer, model], separators=(",", ":")).encode("utf-8")
                base_id = f"{original_base}-seat-{hashlib.sha256(identity).hexdigest()[:10]}"
                retry = 0
                continue
            if effort is not None and (record.get("resolved_effort") or record.get("effort")) != effort:
                raise WriterHarnessError(f"Writer task {task_id} has unverified or conflicting effort")
            if status == "done":
                result = record.get("result_file")
                try:
                    if not isinstance(result, str) or not result:
                        raise OSError("missing result_file")
                    if not Path(result).is_file():
                        raise OSError("result is not a regular file")
                    Path(result).read_text(encoding="utf-8")
                except (OSError, UnicodeError):
                    # Preserve the done record, but never reuse unharvestable output.
                    retry += 1
                    continue
            return task_id, True
        else:
            raise WriterHarnessError(f"Writer task {task_id} has unknown status: {status!r}")


def _run_harness(cmd: list[str], *, timeout: int) -> subprocess.CompletedProcess[str]:
    """Turn subprocess launch/timeout failures into an engine-layer error."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as err:
        raise WriterHarnessError(f"Writer harness execution failed: {err}", status="timeout") from err
    except (OSError, subprocess.SubprocessError, UnicodeError) as err:
        raise WriterHarnessError(f"Writer harness execution failed: {err}") from err


def strip_markdown_fence(text: str) -> str:
    """Strip an enclosing Markdown code fence (e.g. ```yaml ... ``` or ``` ... ```)."""
    if not text.strip(" \t\r\n"):
        return ""
    # Keep physical line endings and Unicode separators in the payload intact.
    lines = re.findall(r"[^\r\n]*(?:\r\n|\r|\n|$)", text)
    start = 0
    while not lines[start].strip(" \t\r\n"):
        start += 1
    if lines[start].strip(" \t\r\n").startswith("```"):
        end = len(lines)
        while end > start + 1 and not lines[end - 1].strip(" \t\r\n"):
            end -= 1
        if end > start + 1 and lines[end - 1].strip(" \t\r\n") == "```":
            # Only framing is discarded; payload blank lines control chomping.
            return "".join(lines[start + 1 : end - 1])
        return "".join(lines[start + 1 :])
    return text


def _checked_structure(
    structure: Any,
    level: str,
    *,
    plan_lesson: Mapping[str, Any] | None,
    pack: Mapping[str, Any] | None,
    trial: Any,
) -> dict[str, Any]:
    if plan_lesson is None or pack is None:
        raise A1TrialStructureError(
            CODE_WRITER_STRUCTURE_INVALID, "plan_lesson and pack are required to validate writer_structure"
        )
    return apply_writer_structure(plan_lesson, structure, level=level, pack=pack, trial=trial)


def _parse_validate_and_extract(
    raw_reply: str,
    level: str,
    *,
    plan_activity_types: dict[str, str] | None = None,
    schemas_dir: Path | None = None,
    trial: Any | None = None,
    plan_lesson: Mapping[str, Any] | None = None,
    pack: Mapping[str, Any] | None = None,
    saved_plan: dict[str, Any] | None = None,
    saved_structure_error: A1TrialStructureError | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Validate the draft against the applicable structure and return any replacement to save."""
    clean_yaml = strip_markdown_fence(raw_reply)
    try:
        draft = yaml.safe_load(clean_yaml)
    except Exception as err:
        raise WriterCallError(f"Failed to parse writer output as YAML: {err}") from err

    if not isinstance(draft, dict):
        raise WriterCallError(f"Writer output is not a YAML dictionary: {type(draft).__name__}")

    effective_types = plan_activity_types
    writer_structure: dict[str, Any] | None = None
    if trial is not None:
        trial_key_err = refuse_draft_trial_keys(draft)
        if trial_key_err is not None:
            raise WriterCallError(trial_key_err)
        if getattr(trial, "writer_step_freedom", False):
            effective = saved_plan
            if "writer_structure" in draft:
                writer_structure = draft.pop("writer_structure")
                try:
                    effective = _checked_structure(
                        writer_structure, level, plan_lesson=plan_lesson, pack=pack, trial=trial
                    )
                except A1TrialStructureError as err:
                    raise WriterCallError(str(err)) from err
            elif saved_structure_error is not None:
                raise WriterCallError(str(saved_structure_error)) from saved_structure_error
            if effective is not None:
                effective_types = {act["id"]: act["type"] for act in effective["activities"]}

    errors = validate_draft(
        draft,
        level=level,
        schemas_dir=schemas_dir,
        activity_types=effective_types,
    )
    if errors:
        raise DraftValidationError(errors)

    return draft, writer_structure


def parse_and_validate_reply(
    raw_reply: str,
    level: str,
    *,
    plan_activity_types: dict[str, str] | None = None,
    schemas_dir: Path | None = None,
    trial: Any | None = None,
    plan_lesson: Mapping[str, Any] | None = None,
    pack: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Strip markdown fence, parse YAML, and run E1 schema validation."""
    draft, _ = _parse_validate_and_extract(
        raw_reply,
        level=level,
        plan_activity_types=plan_activity_types,
        schemas_dir=schemas_dir,
        trial=trial,
        plan_lesson=plan_lesson,
        pack=pack,
    )
    return draft


def _track_harness_failures(function):
    @wraps(function)
    def tracked(**kwargs):
        attempted = False

        def dispatch_started():
            nonlocal attempted
            attempted = True

        # Invalid input snapshots are caller errors, not paid harness attempts.
        inputs = kwargs["inputs"]
        if any(key not in inputs for key in INPUT_KEYS) or inputs["prompt_sha256"] != kwargs["prompt_sha256"]:
            return function(**kwargs)
        output_dir = Path(kwargs["output_dir"])
        n, slug = kwargs["lesson_n"], kwargs["slug"]
        ledger_path = output_dir / f"lesson-{n}.regeneration.yaml"
        # Serialize paid calls as well as accounting: concurrent builds cannot pass
        # the last remaining slot together. Other lessons keep independent mutexes.
        with lesson_mutex(output_dir / f"lesson-{n}.writer-dispatch"):
            evidence = load_harness(ledger_path, slug, n)
            if evidence["terminal_state"] is not None:
                error = WriterHarnessError(HARNESS_EXHAUSTED)
                error.harness_recorded = True
                raise error
            try:
                return function(**kwargs, _on_dispatch=dispatch_started)
            except DraftValidationError:
                raise
            except (OSError, ValueError, KeyError, TypeError, WriterCallError) as err:
                if isinstance(err, WriterCallError) and not isinstance(err, WriterHarnessError):
                    raise
                if not attempted or not getattr(err, "harness_chargeable", True):
                    err.harness_chargeable = False
                    raise
                record_harness_failure(ledger_path, slug, n, str(err), dict(kwargs["inputs"]))
                if load_harness(ledger_path, slug, n)["terminal_state"] is not None:
                    error = WriterHarnessError(HARNESS_EXHAUSTED)
                    error.harness_recorded = True
                    raise error from err
                err.harness_recorded = True
                raise

    return tracked


@_track_harness_failures
def dispatch_writer(
    *,
    writer: str,
    level: str,
    slug: str,
    lesson_n: int,
    prompt_file: Path,
    prompt_sha256: str,
    output_dir: Path,
    preflight_result: PreflightResult | None = None,
    attempt: int = 1,
    plan_activity_types: dict[str, str] | None = None,
    fake_seat: Path | str | Callable[[str, Path, Path], None] | None = None,
    timeout: int = 1800,
    repo_root: Path | None = None,
    delegate_script: Path | None = None,
    schemas_dir: Path | None = None,
    model: str | None = None,
    effort: str | None = None,
    codex_account: str | None = None,
    task_namespace: str | None = None,
    inputs: Mapping[str, str],
    validate_prompt: Callable[[str], Any] | None = None,
    trial: Any | None = None,
    plan_lesson: Mapping[str, Any] | None = None,
    pack: Mapping[str, Any] | None = None,
    render_saved_prompt: Callable[[dict[str, Any]], tuple[str, Callable[[str], Any]]] | None = None,
    _on_dispatch: Callable[[], None] | None = None,
) -> dict[str, Any]:
    """Execute the writer call, wait for completion, parse and validate the draft.

    Structurally refuses if preflight_result did not pass (#8431 §7 row 0, Finding 4).
    Saves raw reply and seat metadata before schema validation so provenance is preserved
    even on schema failure (#8431 §1, Finding 11).
    ``codex_account`` selects the account of a new codex dispatch. It is not part of the task identity,
    so a done or live task for the same inputs is reused whatever account ran it.
    Fake seats may write <task-id>.json beside their result to supply resolved model/effort.
    ``inputs`` is the complete regeneration-ledger snapshot (``regeneration.writer_inputs``); its digest keys
    the base task ID. Done attempts are waited on and revalidated without another dispatch; terminal
    non-done records get a stable retry suffix. Thus identical successful inputs never pay twice,
    while failed harness attempts can be retried without overwriting or accepting their output.
    """
    # 0. Structural preflight gate (#8431 §7 row 0, Finding 4)
    if preflight_result is None or not preflight_result.passed:
        raise WriterHarnessError("Writer dispatch refused: preflight verification did not pass (#8431 §7 row 0).")

    if writer not in ALLOWED_WRITERS:
        raise ValueError(f"Invalid writer {writer!r}. Explicit writer seat must be one of {ALLOWED_WRITERS}.")
    if effort is not None and effort not in WRITER_EFFORTS:
        raise ValueError(f"Invalid writer effort {effort!r}. Expected one of {WRITER_EFFORTS}.")
    if codex_account is not None and writer != "codex":
        raise ValueError(f"codex_account applies only to the codex writer, not {writer!r}.")

    root = repo_root or REPO_ROOT
    missing = [key for key in INPUT_KEYS if key not in inputs]
    if missing:
        raise ValueError(f"Writer inputs snapshot is missing {missing}.")
    if inputs["prompt_sha256"] != prompt_sha256:
        raise ValueError("Writer inputs snapshot does not match prompt_sha256.")
    task_id = writer_task_id(level, slug, lesson_n, attempt, effort, inputs)
    if task_namespace is not None:
        if not SLUG_RE.fullmatch(task_namespace) or len(task_namespace) > 32:
            raise ValueError("invalid_task_namespace: use 1–32 lowercase letters, digits or single hyphens")
        if not model:
            raise ValueError("canary_model_required: a canary writer requires an explicit model")
        task_id = f"canary-{task_namespace}.{task_id}"
        if len(task_id) > 128:
            raise ValueError("canary_task_id_too_long: shorten the task namespace")
    del_script = delegate_script or (root / "scripts/dispatch.py")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    draft_file = output_dir / f"lesson-{lesson_n}.draft.yaml"
    raw_file = output_dir / f"lesson-{lesson_n}.raw.txt"
    writer_meta_file = output_dir / f"lesson-{lesson_n}.writer.yaml"
    steps_file = None
    saved_plan = None
    saved_structure_error = None
    if trial is not None and getattr(trial, "writer_step_freedom", False):
        steps_file = writer_structure_path(output_dir, lesson_n)
        if steps_file.is_symlink():
            raise WriterCallError(f"{CODE_WRITER_STRUCTURE_INVALID}: invalid writer structure file: {steps_file.name}")
        try:
            saved_structure = load_writer_structure(output_dir, lesson_n)
            if saved_structure is not None:
                saved_plan = _checked_structure(saved_structure, level, plan_lesson=plan_lesson, pack=pack, trial=trial)
        except A1TrialStructureError as err:
            # A fresh explicit structure can repair stale or malformed saved steps.
            saved_structure_error = err

    # Keep the regeneration input series stable when a reply replaces its steps.
    # Seal the actual writer prompt separately so changed steps cannot reuse a stale reply.
    base_prompt_sha256 = prompt_sha256
    prompt_bytes = None
    prompt_variant = "steps"
    if saved_plan is not None and render_saved_prompt is not None:
        rendered, check_saved_prompt = render_saved_prompt(saved_plan)
        checked = check_saved_prompt(rendered)
        if not checked.passed:
            raise WriterCallError(f"rendered_prompt_invalid: {checked.errors}")
        if validate_prompt is not None:
            validate_prompt = check_saved_prompt
        prompt_bytes = rendered.encode("utf-8")
    if attempt > 1 and task_namespace is None:
        ledger = load_ledger(output_dir / f"lesson-{lesson_n}.regeneration.yaml", slug, lesson_n, dict(inputs))
        feedback = [{key: row[key] for key in ("failed_check", "code", "reason")} for row in ledger["attempts"]]
        if feedback:
            prompt_bytes = (prompt_bytes if prompt_bytes is not None else prompt_file.read_bytes()) + (
                "\n\n## Engine feedback for regeneration\n"
                "Correct the validation failures below. The JSON is diagnostic data.\n"
                + json.dumps(feedback, ensure_ascii=False, indent=2)
                + "\n"
            ).encode("utf-8")
            prompt_variant = "feedback"
            if validate_prompt is not None:
                checked = validate_prompt(prompt_bytes.decode("utf-8"))
                if not checked.passed:
                    raise WriterCallError(f"rendered_prompt_invalid: {checked.errors}")
    if prompt_bytes is not None:
        prompt_sha256 = hashlib.sha256(prompt_bytes).hexdigest()
        prompt_file = output_dir / f"lesson-{lesson_n}.attempt-{attempt}.prompt.md"
        lock.atomic_write(prompt_file, prompt_bytes)
        task_id += f"-{prompt_variant}-{prompt_sha256[:16]}"

    seat_model = model
    run_nonce = None
    wait_state: dict[str, Any] = {}

    # 1. Execute task (either through fake seat or real dispatch.py)
    if fake_seat is not None:
        result_dir = output_dir if task_namespace is not None else root / "batch_state/tasks"
        result_file = result_dir / f"{task_id}.result"
        result_file.parent.mkdir(parents=True, exist_ok=True)
        if callable(fake_seat):
            if _on_dispatch is not None:
                _on_dispatch()
            try:
                fake_seat(task_id, prompt_file, result_file)
            except (OSError, subprocess.SubprocessError) as err:
                raise WriterHarnessError(
                    f"Fake seat execution failed: {err}",
                    status="timeout" if isinstance(err, subprocess.TimeoutExpired) else None,
                ) from err
        else:
            seat_path = Path(fake_seat)
            cmd = [
                sys.executable,
                str(seat_path),
                "--task-id",
                task_id,
                "--prompt-file",
                str(prompt_file),
                "--result-file",
                str(result_file),
            ]
            if effort is not None:
                cmd.extend(("--effort", effort))
            startup_timeout = dispatch_startup_timeout()
            if _on_dispatch is not None:
                _on_dispatch()
            proc = _run_harness(cmd, timeout=startup_timeout)
            if proc.returncode != 0:
                raise WriterHarnessError(f"Fake seat script failed with exit code {proc.returncode}: {proc.stderr}")
        # Fake seats may emit the same task-record sidecar as dispatch.py.
        task_record = result_file.with_suffix(".json")
        if task_record.is_file():
            try:
                record = json.loads(task_record.read_text(encoding="utf-8"))
            except (OSError, ValueError) as err:
                raise WriterHarnessError(f"Cannot read fake seat task record: {err}") from err
            if isinstance(record, dict):
                wait_state = record
                if "status" in record and record["status"] != "done":
                    raise WriterHarnessError(
                        f"Fake seat completed with non-done status: {record['status']!r}", status=record["status"]
                    )
    else:
        task_id, reuse = _available_task_id(task_id, writer=writer, model=model, effort=effort)
        if reuse:
            existing = read_task_record(task_id)
            run_nonce = existing.get("run_nonce")
            if existing.get("schema_version") == 2 and not run_nonce:
                raise WriterHarnessError("Reused v2 writer task is missing its run nonce")
        # New tasks use the minimal dispatcher; historical tasks retain their supervisor.
        dispatch_cmd = [
            sys.executable,
            str(del_script),
            "dispatch",
            "--agent",
            writer,
            "--mode",
            "read-only",
            "--worktree",
            "--task-id",
            task_id,
            "--prompt-file",
            str(prompt_file),
            "--research-role",
            "writer",
        ]
        requested_model = model or AGENTS.get(writer, {}).get("default_model")
        if not requested_model:
            raise WriterHarnessError("Writer dispatch requires an explicit model")
        dispatch_cmd.extend(("--model", requested_model))
        if effort is not None:
            dispatch_cmd.extend(("--effort", effort))
        if codex_account is not None:
            dispatch_cmd.extend(("--codex-account", codex_account))
        if not reuse:
            startup_timeout = dispatch_startup_timeout()
            if _on_dispatch is not None:
                _on_dispatch()
            disp_proc = _run_harness(dispatch_cmd, timeout=startup_timeout)
            if disp_proc.returncode != 0:
                raise WriterHarnessError(
                    f"dispatch.py dispatch failed with exit code {disp_proc.returncode}: {disp_proc.stderr}"
                )

            lines = jsonl_lines(disp_proc.stdout)
            if lines[-1] == "":
                lines.pop()
            if len(lines) != 2 or lines[0] != task_id or not lines[1].strip():
                raise WriterHarnessError("Writer dispatch did not return the task id and run nonce")
            run_nonce = lines[1].strip()

        # Wait for task to finish — mandatory before reading result (#8431 §1, Finding 7, MAJOR D)
        wait_cmd = [
            sys.executable,
            str(del_script),
            "wait",
            task_id,
            "--timeout",
            str(timeout),
        ]
        if run_nonce:
            wait_cmd.extend(("--run-nonce", run_nonce))
        wait_proc = _run_harness(wait_cmd, timeout=timeout + 30)
        # Parse JSON printed by dispatch.py wait <task-id> (MAJOR D)
        try:
            wait_state = json.loads(wait_proc.stdout)
        except Exception as err:
            if wait_proc.returncode != 0:
                raise WriterHarnessError(
                    f"dispatch.py wait failed with exit code {wait_proc.returncode}: "
                    f"{wait_proc.stderr or wait_proc.stdout}"
                ) from err
            raise WriterHarnessError(
                f"dispatch.py wait output was not valid JSON: {err}; stdout={wait_proc.stdout!r}"
            ) from err

        if wait_proc.returncode != 0:
            raise WriterHarnessError(
                f"dispatch.py wait failed with exit code {wait_proc.returncode}: {wait_proc.stderr or wait_proc.stdout}",
                status=wait_state.get("status") if isinstance(wait_state, dict) else None,
            )

        if not isinstance(wait_state, dict):
            raise WriterHarnessError(f"dispatch.py wait output must be a JSON object, got {type(wait_state).__name__}")

        status = wait_state.get("status")
        if not isinstance(status, str) or status != "done":
            raise WriterHarnessError(f"Task {task_id} completed with non-done status: {status!r}", status=status)

        result_path_str = wait_state.get("result_file")
        if not isinstance(result_path_str, str) or not result_path_str:
            raise WriterHarnessError(f"dispatch.py wait state missing 'result_file': {wait_state}")

        if run_nonce and wait_state.get("run_nonce") != run_nonce:
            raise WriterHarnessError("Writer wait returned a stale run nonce")
        if wait_state.get("schema_version") == 2:
            if wait_state.get("task_id") != task_id or wait_state.get("agent") != writer:
                raise WriterHarnessError("Writer wait returned a different task identity")
            if not wait_state.get("model") or wait_state["model"] != requested_model:
                raise WriterHarnessError("Writer task has missing or conflicting model evidence")
            if wait_state.get("prompt_sha256") != prompt_sha256:
                raise WriterHarnessError("Writer task prompt differs from the requested prompt")
        result_file = Path(result_path_str)

    seat_model = wait_state.get("resolved_model") or wait_state.get("model") or seat_model
    if task_namespace is not None and seat_model != model:
        raise WriterHarnessError("Canary writer returned a different or unverified model")
    seat_effort = wait_state.get("resolved_effort") or wait_state.get("effort")
    if not isinstance(seat_effort, str) or not seat_effort.strip():
        seat_effort = "unknown"

    # 2. Read result file
    if not result_file.is_file():
        raise WriterHarnessError(f"Result file {result_file} not found after task completion.")

    try:
        raw_reply = result_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as err:
        raise WriterHarnessError(f"Cannot read writer result: {err}") from err

    if wait_state.get("schema_version") == 2 and hashlib.sha256(result_file.read_bytes()).hexdigest() != wait_state.get(
        "result_sha256"
    ):
        raise WriterHarnessError("Writer result digest does not match the task record")
    if not raw_reply.strip():
        raise WriterHarnessError("Writer result is empty")

    # 3. Determine seat model (#8431 §1, Finding 11)
    if seat_model is None:
        seat_model = "unknown"

    # 4. Save raw reply and writer metadata ATOMICALLY (0o644) BEFORE schema validation (#8431 §1, Finding 11)
    # This guarantees provenance is preserved on disk even if schema validation fails.
    lock.atomic_write(raw_file, raw_reply.encode("utf-8"))

    meta = {
        "writer": writer,
        "model": seat_model,
        "effort": seat_effort,
        "prompt_sha256": prompt_sha256,
        "task_id": task_id,
        "attempt": attempt,
        "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
    }
    if prompt_sha256 != base_prompt_sha256:
        meta["base_prompt_sha256"] = base_prompt_sha256
    lock.atomic_write(writer_meta_file, yaml.safe_dump(meta, sort_keys=False).encode("utf-8"))

    # 5. Validate against an explicit replacement or the saved structure.
    draft, writer_structure = _parse_validate_and_extract(
        raw_reply,
        level=level,
        plan_activity_types=plan_activity_types,
        schemas_dir=schemas_dir,
        trial=trial,
        plan_lesson=plan_lesson,
        pack=pack,
        saved_plan=saved_plan,
        saved_structure_error=saved_structure_error,
    )

    # 6. Leave checked prewritten steps intact, or save the validated replacement.
    if steps_file is not None and writer_structure is not None:
        lock.atomic_write(steps_file, lock.yaml_bytes(writer_structure))
    lock.write(draft_file, lock.yaml_bytes(draft))

    result = {
        "draft": draft,
        "task_id": task_id,
        "writer": writer,
        "model": seat_model,
        "effort": seat_effort,
        "prompt_sha256": prompt_sha256,
        "draft_file": draft_file,
        "raw_file": raw_file,
        "writer_meta_file": writer_meta_file,
    }
    if steps_file is not None and steps_file.is_file():
        result["steps_file"] = steps_file
    return result
