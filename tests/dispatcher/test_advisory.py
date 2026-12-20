"""Bounded workers must pass sealed-envelope admission before any paid launch."""

import json
import os
import subprocess
from unittest.mock import Mock

import pytest
from lu_machinery.agent_runtime import bounded_advisory as advisory
from lu_machinery.dispatcher import checks, cli, git, host_admission, providers, store, worker
from lu_machinery.fleet import credit_lane


@pytest.fixture
def launch(tmp_path, monkeypatch):
    (tmp_path / "docs").mkdir()
    monkeypatch.setenv("LU_TASKS_DIR", str(tmp_path / "tasks"))
    monkeypatch.setattr(git, "resolve_repo", lambda _: (tmp_path, dict(key="public", github="example/public")))
    monkeypatch.setattr(git, "worktree_plan", lambda *a: (tmp_path, "codex/worker", "a" * 40))
    monkeypatch.setattr(git, "create_worktree", Mock())
    monkeypatch.setattr(checks, "check_resources", lambda _: None)
    # Credit-lane admission fails closed without a Monitor routing snapshot (machinery 0.1.38); these
    # tests assert advisory admission, so the credit lane is out of scope here.
    monkeypatch.setattr(credit_lane, "dispatch_refusal", lambda *_a, **_k: None)
    # Subscription-meter admission fails closed on spend_down pools without a live Monitor budget
    # snapshot (agentic-machinery/machinery#3009); meter admission is out of scope here.
    monkeypatch.setattr(host_admission, "_meter_budget", lambda *_a, **_k: (None, None, None))
    monkeypatch.setattr(worker, "start", Mock(side_effect=lambda spec, record, prompt, _: store.create(
        {**record, "pid": os.getpid(), "process_start": worker._identity(os.getpid())}, prompt,
    )))
    return ["dispatch", "--agent", "sol", "--model", "gpt-6-luna", "--task-id", "worker",
            "--prompt", "Inspect the assigned document", "--owned-path", "docs/example.md"]


@pytest.mark.parametrize("model", ["gpt-6-luna", "openai/gpt-6-luna-high"])
def test_missing_envelope_refuses_before_side_effects(launch, capsys, tmp_path, model):
    """Defect class: bounded catalog routes bypass advice and start paid execution."""
    launch[launch.index("--model") + 1] = model
    assert cli.main(launch) == 2
    assert "BOUNDED_ENVELOPE_REQUIRED" in capsys.readouterr().err
    worker.start.assert_not_called()
    git.create_worktree.assert_not_called()
    # Since machinery 0.1.41 (#892) a refusal leaves one never-started record under a fresh id, never
    # the requested id, so the refused launch is auditable and its task id stays reusable.
    assert not store.record_path("worker").exists()
    records = [json.loads(path.read_text()) for path in (tmp_path / "tasks").glob("*.json")]
    assert records
    assert all(r["status"] == "failed" and r["never_started_reason"] and r["requested_task_id"] == "worker"
               for r in records)


@pytest.mark.parametrize("model", ["gpt-6-luna"])
@pytest.mark.parametrize("defect,reason", [
    (None, None), ("incomplete", "ADVISORY_ENVELOPE_INCOMPLETE"),
    ("binding", "ADVISORY_BINDING_MISMATCH"), ("seal", "ADVISORY_SEAL_MISMATCH"),
    ("paths", "ADVISORY_OWNED_PATHS_MISMATCH"),
])
def test_sealed_envelope_admission_and_record(launch, capsys, tmp_path, defect, reason, model):
    """Defect classes: incomplete, foreign, edited or scope-mismatched envelopes are accepted."""
    launch[launch.index("--model") + 1] = model
    assert cli.main([*launch, "--print-advisory-binding"]) == 0
    binding = capsys.readouterr().out.strip()
    worker.start.assert_not_called()
    git.create_worktree.assert_not_called()
    assert not (tmp_path / "tasks").exists()
    envelope = dict(task_contract="Inspect one document", owned_paths=["docs/example.md"],
                    acceptance_evidence=["Report findings"], constraints=["Escalate scope changes"],
                    risk_boundaries=["Do not edit code"], escalation_triggers=["Ambiguous scope"],
                    max_changed_files=1, max_non_test_loc=20, dispatch_args_sha256=binding)
    if defect == "incomplete":
        del envelope["acceptance_evidence"]
    if defect == "paths":
        envelope["owned_paths"] = ["docs/other.md"]
    result = "```advisory-envelope\n" + json.dumps(envelope) + "\n```\n"
    path = store.record_path("advisor")
    path.parent.mkdir()
    path.with_suffix(".result").write_text(result)
    policy = advisory.bounded_execution_policy()
    path.write_text(json.dumps(dict(
        task_id="advisor", status="done", mode="read-only", model=policy.advisor_model_id,
        advisory_role=policy.advisor_role, advisory_route=policy.advisor_route,
        advisory_binding_sha256=binding, result_file=str(path.with_suffix(".result")), run_nonce="advisor-run",
        advisory_seal=advisory.seal_advisor_result(
            result, model=policy.advisor_model_id, run_nonce="advisor-run", fence=policy.advisor_fence
        ),
    )))
    if defect == "binding":
        launch[launch.index("--prompt") + 1] = "Different instructions"
    if defect == "seal":
        path.with_suffix(".result").write_text(result + "changed")
    assert cli.main([*launch, "--advisory-task", "advisor"]) == (2 if reason else 0)
    if reason:
        assert reason in capsys.readouterr().err
        worker.start.assert_not_called()
        git.create_worktree.assert_not_called()
        assert not store.record_path("worker").exists()
    else:
        record = store.read("worker")
        assert record["advisory_envelope"]["advisor_task_id"] == "advisor"
        assert record["advisory_envelope"]["dispatch_args_sha256"] == binding
        assert record["advisory_envelope"]["owned_paths"] == ["docs/example.md"]
        worker.start.assert_called_once()


@pytest.mark.parametrize("model", ["gpt-6.2-sol", "gemini-4-hydrogen-medium"])
def test_non_bounded_model_needs_no_advisory(launch, capsys, model):
    """Defect class: bounded admission refuses Sol, or Gemini without an advisory task."""
    launch[launch.index("--model") + 1] = model
    launch = launch[:-2]  # owned paths on a read-only non-review task are refused (#12141)
    assert cli.main(launch) == 0
    assert "advisory_envelope" not in store.read("worker")
    if model == "gemini-4-hydrogen-medium":
        refused = launch.copy()
        refused[refused.index("--task-id") + 1] = "worker-flag"
        assert cli.main([*refused, "--advisory-task", "advisor"]) == 2
        assert "ADVISORY_FLAG_CONFLICT" in capsys.readouterr().err
        assert not store.record_path("worker-flag").exists()


@pytest.mark.parametrize("mode,profile,family,path,admitted", [
    ("read-only", "ukrainian", "ukrainian-review", "scripts/audit/generate_practice_deck.py", True),
    ("read-only", "ukrainian", "practice", "docs/example.md", True),
    ("workspace-write", "ukrainian", "ukrainian-review", "scripts/audit/generate_practice_deck.py", True),
    ("read-only", "code", "practice", "scripts/audit/generate_practice_deck.py", True),
])
def test_gemini_ukrainian_review_of_record_is_admitted_only_read_only(
    launch, capsys, tmp_path, monkeypatch, mode, profile, family, path, admitted,
):
    """Defect class: a read-only review of record is refused for its family or for naming code paths.

    Ukrainian and code read-only reviews stay admitted. A workspace-write Gemini
    launch is a general worker and is admitted without an advisory task.
    """
    (tmp_path / "scripts/audit").mkdir(parents=True)
    if mode == "workspace-write":
        # Model a configured AGY installation without consulting the runner's home.
        monkeypatch.setattr(providers, "has_ambient_sources_config", lambda agent, **_: agent == "agy")
        # Owned-path writes require a canonical origin. The envelope is not that gate.
        subprocess.run(["git", "-C", str(tmp_path), "init", "--initial-branch=main"], check=True, capture_output=True, timeout=30)
        subprocess.run(
            ["git", "-C", str(tmp_path), "remote", "add", "origin", "https://github.com/example/public.git"],
            check=True, capture_output=True, timeout=30,
        )
    # Since machinery 0.1.88 a Gemini Ukrainian seat is the AGY route (catalog: gemini-4-neon-high -> agy);
    # dispatching it through another route is refused as UKRAINIAN_REVIEW_SEAT_REFUSED.
    launch[launch.index("--agent") + 1] = "agy"
    launch[launch.index("--model") + 1] = "gemini-4-neon-high"
    launch[launch.index("--owned-path") + 1] = path
    launch += ["--mode", mode, "--review-profile", profile, "--research-task-family", family]
    assert cli.main(launch) == (0 if admitted else 2)
    if admitted:
        assert "advisory_envelope" not in store.read("worker")
    else:
        assert "BOUNDED_ENVELOPE_REQUIRED" in capsys.readouterr().err
        worker.start.assert_not_called()


# Haiku takes no implementation work from machinery #2643 on, so only its refusal holds across releases.
@pytest.mark.parametrize("model,complete", [
    ("gpt-6-luna", False), ("gpt-6-luna", True), ("claude-haiku-5-5", False), ("haiku", False),
])
def test_driver_brief_exception_requires_acceptance_command(launch, complete, capsys, tmp_path, model):
    """Defect class: concrete or alias models bypass brief validation or reject valid bounded implementation."""
    if model != "gpt-6-luna":
        launch[launch.index("--agent") + 1] = "claude"
    launch[launch.index("--model") + 1] = model
    launch += ["--research-role", "implementation", "--research-task-family", "bounded_implementation",
               "--mode", "workspace-write"]
    if complete:
        (tmp_path / "docs/example.md").write_text("Assigned document")
        for command in (("init",), ("remote", "add", "origin", "git@github.com:example/public.git"),
                        ("-c", "user.name=Stub", "-c", "user.email=stub@example.invalid",
                                    "commit", "--allow-empty", "-m", "fixture")):
            subprocess.run(["git", "-C", str(tmp_path), *command], check=True, capture_output=True, timeout=30)
        launch += ["--verify-command", "test -f docs/example.md"]
    assert cli.main(launch) == (0 if complete else 2)
    if complete:
        assert store.read("worker")["driver_brief"]["owned_paths"] == ["docs/example.md"]
    else:
        assert "BOUNDED_DRIVER_BRIEF_REFUSED" in capsys.readouterr().err
        worker.start.assert_not_called()


@pytest.mark.parametrize("flags,reason", [
    (["--advisory-role", "bounded_advisory_envelope"], "required together"),
    (["--advisory-binding", "e" * 64], "required together"),
    (["--advisory-role", "consequential_advisory", "--advisory-binding", "e" * 64], "not a catalog advisory_roles"),
    (["--advisory-role", "bounded_advisory_envelope", "--advisory-binding", "E" * 64], "lowercase sha256"),
    (["--advisory-role", "bounded_advisory_envelope", "--advisory-binding", "e" * 64, "--mode", "workspace-write"],
     "runs read-only"),
])
def test_advisory_role_dispatch_refuses_unbound_or_writable_decisions(launch, capsys, flags, reason):
    """Defect class: an advisory decision runs unbound, writable, or under a role the catalog does not define."""
    launch[launch.index("--model") + 1] = "gpt-6.2-sol"
    assert cli.main([*launch[:-2], *flags]) == 2
    assert reason in capsys.readouterr().err
    worker.start.assert_not_called()


def test_advisory_role_dispatch_runs_only_on_a_native_harness(launch, capsys):
    """Defect: a runtime-reported harness seals the requested model, not the one that ran (review F1)."""
    launch[launch.index("--agent") + 1] = "agy"
    launch[launch.index("--model") + 1] = "gemini-4-neon-high"
    assert cli.main([*launch[:-2], "--advisory-role", "bounded_advisory_envelope", "--advisory-binding", "e" * 64]) == 2
    assert "native harness" in capsys.readouterr().err
    worker.start.assert_not_called()


def test_advisory_role_dispatch_records_role_route_and_binding(launch):
    """Defect: dispatch v2 records no advisory role or binding, so no consumer can find a bound decision."""
    launch[launch.index("--model") + 1] = "gpt-6.2-sol"
    digest = "e" * 64
    assert cli.main([*launch[:-2], "--advisory-role", "bounded_advisory_envelope", "--advisory-binding", digest]) == 0
    record = store.read("worker")
    assert (record["advisory_role"], record["advisory_route"], record["advisory_binding_sha256"]) == (
        "bounded_advisory_envelope", "advisory_roles.bounded_advisory_envelope", digest,
    )


def test_worker_seals_an_advisory_decision_as_written(tmp_path):
    """Defect: the finish-time seal was lost with the legacy launcher, so every advisory result reads as unsealed."""
    result = tmp_path / "advisor.result"
    text = 'Decision follows.\n\n```advisory-envelope\n{"decision": "APPROVE"}\n```\n'
    result.write_text(text)
    record = dict(advisory_role="bounded_advisory_envelope", model="gpt-6.2-sol", run_nonce="advisor-run")
    worker._seal_advisory_result(record, result)
    assert record[advisory.SEAL_FIELD] == advisory.seal_advisor_result(
        text, model="gpt-6.2-sol", run_nonce="advisor-run", fence="advisory-envelope",
    )
    assert record[advisory.SEAL_FIELD]["envelope_sha256"] == advisory.canonical_sha256({"decision": "APPROVE"})
    # A role the catalog no longer defines leaves the result unsealed, never the record unsettled.
    unknown = dict(advisory_role="retired_role", model="gpt-6.2-sol", run_nonce="advisor-run")
    worker._seal_advisory_result(unknown, result)
    assert advisory.SEAL_FIELD not in unknown and unknown["advisory_seal_error"].startswith("KeyError")


def test_envelope_role_is_dispatched_sealed_and_admits_a_bounded_worker(launch, capsys):
    """Defect: the catalog dropped the role the envelope loader needs, so the documented advisor dispatch was refused.

    The advisor is dispatched with the documented flags, its worker seals the result it wrote, and
    a bounded Luna dispatch is admitted with ``--advisory-task``. Gemini 3.8 Flash High is not on
    this route (#12291). Dispatch, seal and load all read the one catalog ``advisory_roles`` entry.
    """
    assert cli.main([*launch, "--print-advisory-binding"]) == 0
    binding = capsys.readouterr().out.strip()
    role = "bounded_advisory_envelope"
    advisor = ["dispatch", "--agent", "codex", "--model", "gpt-6.2-sol", "--mode", "read-only", "--task-id", "advisor",
               "--prompt", advisory.advisor_prompt_block(binding), "--advisory-role", role,
               "--advisory-binding", binding]
    assert cli.main([*advisor, "--dry-run"]) == 0
    assert cli.main(advisor) == 0
    record = store.read("advisor")
    policy = advisory.bounded_execution_policy()
    assert (record["advisory_role"], record["advisory_route"]) == (role, policy.advisor_route)
    assert policy.advisor_route == f"advisory_roles.{role}"
    envelope = dict(task_contract="Inspect one document", owned_paths=["docs/example.md"],
                    acceptance_evidence=["Report findings"], constraints=["Escalate scope changes"],
                    risk_boundaries=["Do not edit code"], escalation_triggers=["Ambiguous scope"],
                    max_changed_files=1, max_non_test_loc=20, dispatch_args_sha256=binding)
    result_path = store.record_path("advisor").with_suffix(".result")
    result_path.write_text(f"```{policy.advisor_fence}\n{json.dumps(envelope)}\n```\n")
    record.update(status="done", result_file=str(result_path))
    worker._seal_advisory_result(record, result_path)
    assert record[advisory.SEAL_FIELD]["envelope_sha256"] == advisory.canonical_sha256(envelope)
    store.record_path("advisor").write_text(json.dumps(record))
    assert cli.main([*launch, "--advisory-task", "advisor"]) == 0
    assert store.read("worker")["advisory_envelope"]["advisor_task_id"] == "advisor"
