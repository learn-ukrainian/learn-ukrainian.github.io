"""Pin how ci.yml reacts to each event and how CI Gate decides (#8505).

Safety invariant under test: no event path may make the required "CI Gate"
check green or skipped without every job required by the event tier running.

- ci.yml runs the same admission checks for opened/synchronize/reopened, never
  `edited`. pr-publication-scan.yml scans publication fields on title and body
  edits. The negated-closing-reference body guard lives in pr-body-guard.yml.
- Exactly one job in any workflow is named "CI Gate". It uses `if: always()`
  and fails when a required job was cancelled or skipped unexpectedly;
  GitHub treats a skipped required job as success.

Job conditions, names and the concurrency group are GitHub expressions. The
evaluator below implements the subset ci.yml uses, with GitHub semantics
(case-insensitive string equality, `&&`/`||` return an operand), so the tests
evaluate the real YAML against every event shape instead of grepping it.
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from importlib.resources import files
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.ci import frontend_parts

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKFLOWS = _REPO_ROOT / ".github" / "workflows"


def _load(name: str) -> dict:
    workflow = yaml.safe_load((_WORKFLOWS / name).read_text(encoding="utf-8"))
    assert isinstance(workflow, dict), f"{name} did not parse to a mapping"
    return workflow


def _triggers(workflow: dict) -> dict:
    # PyYAML (YAML 1.1) parses the bare ``on:`` key as the boolean True.
    raw = workflow.get("on", workflow.get(True))
    assert isinstance(raw, dict), "workflow has no `on:` mapping"
    return raw


def _pr_types(workflow: dict) -> set[str]:
    pull_request = _triggers(workflow).get("pull_request")
    if pull_request is None:
        return set()
    if isinstance(pull_request, dict):
        return set(pull_request.get("types") or [])
    return {"opened", "synchronize", "reopened"}  # default type set


# --- GitHub Actions expression subset -------------------------------------

_TOKEN = re.compile(
    r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<op>&&|\|\||==|!=|[!(),])"
    r"|(?P<num>\d+(?:\.\d+)?)|(?P<ident>[A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*)*))"
)
_STATUS_FUNCTIONS = re.compile(r"\b(?:always|success|failure|cancelled)\s*\(")


def _truthy(value: Any) -> bool:
    if isinstance(value, float) and math.isnan(value):
        return False
    return value not in (None, False, 0, "")


def _equal(left: Any, right: Any) -> bool:
    if isinstance(left, str) and isinstance(right, str):
        return left.casefold() == right.casefold()
    return left == right


def _tokens(expression: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    position = 0
    stripped = expression.rstrip()
    while position < len(stripped):
        match = _TOKEN.match(stripped, position)
        assert match and match.end() > position, f"unsupported expression: {expression!r}"
        kind = match.lastgroup
        assert kind is not None
        out.append((kind, match.group(kind)))
        position = match.end()
    return out


def _evaluate(expression: str, context: dict[str, Any]) -> Any:
    tokens = _tokens(expression)
    index = 0

    def peek() -> str | None:
        return tokens[index][1] if index < len(tokens) else None

    def take(expected: str | None = None) -> tuple[str, str]:
        nonlocal index
        token = tokens[index]
        assert expected is None or token[1] == expected, (expected, token, expression)
        index += 1
        return token

    def or_expr() -> Any:
        value = and_expr()
        while peek() == "||":
            take()
            right = and_expr()
            value = value if _truthy(value) else right
        return value

    def and_expr() -> Any:
        value = comparison()
        while peek() == "&&":
            take()
            right = comparison()
            value = right if _truthy(value) else value
        return value

    def comparison() -> Any:
        value = unary()
        if peek() in {"==", "!="}:
            op = take()[1]
            right = unary()
            same = _equal(value, right)
            return same if op == "==" else not same
        return value

    def unary() -> Any:
        if peek() == "!":
            take()
            return not _truthy(unary())
        return primary()

    def primary() -> Any:
        kind, text = take()
        if text == "(":
            value = or_expr()
            take(")")
            return value
        if kind == "str":
            return text[1:-1].replace("''", "'")
        if kind == "num":
            return float(text)
        assert kind == "ident", (kind, text, expression)
        if peek() == "(":
            take("(")
            args: list[Any] = []
            while peek() != ")":
                args.append(or_expr())
                if peek() == ",":
                    take(",")
            take(")")
            return _call(text, args, context)
        if text in {"true", "false", "null"}:
            return {"true": True, "false": False, "null": None}[text]
        value: Any = context
        for part in text.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        return value

    result = or_expr()
    assert index == len(tokens), f"trailing tokens in {expression!r}"
    return result


def _call(name: str, args: list[Any], context: dict[str, Any]) -> Any:
    if name == "always":
        return True
    # Step status functions read the job status so far (``job.status``):
    # success until a step fails, cancelled once the run is cancelled.
    status = context.get("job", {}).get("status", "success")
    if name in {"success", "failure", "cancelled"}:
        assert not args, name
        return status == name
    if name == "format":
        text = str(args[0])
        for number, arg in enumerate(args[1:]):
            text = text.replace("{" + str(number) + "}", _render(arg))
        return text
    raise AssertionError(f"unsupported function {name}()")


def _render(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _interpolate(template: Any, context: dict[str, Any]) -> str:
    return re.sub(r"\$\{\{(.*?)\}\}", lambda m: _render(_evaluate(m.group(1), context)), str(template))


def _condition(raw: Any, context: dict[str, Any]) -> bool:
    text = str(raw).strip()
    if text.startswith("${{") and text.endswith("}}"):
        text = text[3:-2]
    return _truthy(_evaluate(text, context))


@pytest.mark.parametrize(
    "mode,budget", [(None, 5), ("bounded", 5), ("full-history-audit", 60), ("", 5), ("garbage", 5)]
)
@pytest.mark.parametrize("event", ["workflow_dispatch", "pull_request", "merge_group", "push", "schedule"])
def test_secret_scan_audit_budget_cannot_widen_other_events(event: str, mode: str | None, budget: int) -> None:
    """Only a manual audit gets extra time. Both scan paths must use the reviewed action."""
    workflow = _load("ci.yml")
    dispatch = _triggers(workflow)["workflow_dispatch"]["inputs"]["secret_scan_mode"]
    assert dispatch["type"] == "choice"
    assert dispatch["default"] == "bounded"
    assert dispatch["options"] == ["bounded", "full-history-audit"]
    scan = workflow["jobs"]["secret-scan"]
    context = {
        "github": {"event_name": event, "token": "read-token"},
        "inputs": {} if mode is None else {"secret_scan_mode": mode},
        "needs": {"reuse": {"outputs": {"reuse": "false"}}},
    }
    assert _interpolate(scan["timeout-minutes"], context) == str(budget if event == "workflow_dispatch" else 5)
    assert _condition(scan["if"], context)
    scope = next(step for step in scan["steps"] if step.get("id") == "secret-scan-scope")
    assert _interpolate(scope["env"]["DISPATCH_SCAN_MODE"], context) == (mode or "")
    assert _interpolate(scope["env"]["GH_TOKEN"], context) == ("read-token" if event == "schedule" else "")
    assert "if" not in scope
    scanner = next(
        step for step in scan["steps"] if str(step.get("uses", "")).startswith("trufflesecurity/trufflehog@")
    )
    assert "if" not in scanner
    assert scanner["uses"] == "trufflesecurity/trufflehog@1b6c76a75e7c73c7b84fab503cc15fe4d3b1a821"
    queue_steps = workflow["jobs"]["queue-metadata-scan"]["steps"]
    assert any(step.get("uses") == scanner["uses"] for step in queue_steps)
    assert scanner["with"]["image"] == "ghcr.io/trufflesecurity/trufflehog@sha256"
    assert re.fullmatch(r"[0-9a-f]{64}", scanner["with"]["version"])

    # Artifact publication is the coverage receipt. It follows a successful
    # scanner and is unavailable to PRs, queue runs, branches and bounded dispatch.
    record = next(step for step in scan["steps"] if step.get("name") == "Record successfully scanned head")
    upload = next(step for step in scan["steps"] if step.get("name") == "Save successfully scanned head")
    assert scan["steps"].index(scanner) < scan["steps"].index(record) < scan["steps"].index(upload)
    assert record["env"]["SCANNED_HEAD"] == "${{ steps.secret-scan-scope.outputs.trufflehog_head }}"
    assert upload["with"]["name"] == "secret-scan-covered-head-v1"
    for branch in ("main", "feature"):
        for status in ("success", "failure", "cancelled"):
            context["github"].update(ref=f"refs/heads/{branch}", event={"repository": {"default_branch": "main"}})
            context["job"] = {"status": status}
            expected = (
                status == "success"
                and branch == "main"
                and (event == "schedule" or (event == "workflow_dispatch" and mode == "full-history-audit"))
            )
            assert _condition(record["if"], context) is expected
            assert _condition(upload["if"], context) is expected


# --- ci.yml job simulation -------------------------------------------------


def _github(event_name: str, event: dict[str, Any], ref: str = "refs/pull/7/merge") -> dict[str, Any]:
    return {"workflow": "CI", "event_name": event_name, "event": event, "ref": ref}


def _pr_event(action: str) -> dict[str, Any]:
    return _github(
        "pull_request",
        {"action": action, "pull_request": {"number": 7, "head": {"sha": "a" * 40}, "labels": []}},
    )


_EVENTS = {
    "opened": _pr_event("opened"),
    "synchronize": _pr_event("synchronize"),
    "reopened": _pr_event("reopened"),
    "edited": _pr_event("edited"),
    "merge_group": _github(
        "merge_group",
        {"action": "checks_requested", "merge_group": {"head_sha": "b" * 40}},
        ref="refs/heads/gh-readonly-queue/main/pr-7-" + "c" * 40,
    ),
    "schedule": _github("schedule", {"schedule": "30 3 * * *"}, ref="refs/heads/main"),
    "workflow_dispatch": _github("workflow_dispatch", {}, ref="refs/heads/main"),
}


def _simulate(
    github: dict[str, Any],
    *,
    failures: set[str] | None = None,
    full_suite: str = "false",
    site_built: str = "true",
) -> tuple[dict[str, str], dict[str, str]]:
    """Return (job id -> success|skipped, job id -> evaluated check name) for ci.yml.

    Follows GitHub's rule: a job whose `if` has no status function carries an
    implicit success() and is skipped when any `needs` job did not succeed.
    Every job that runs is assumed to succeed unless a failure is injected.
    A pr-scope job that succeeds reports ``full-suite=<full_suite>`` and a frontend
    job ``run=<site_built>``; a skipped one has no outputs.
    """
    outputs = {"pr-scope": {"full-suite": full_suite}, "frontend": {"run": site_built}}
    results: dict[str, str] = {}
    names: dict[str, str] = {}
    for job_id, job in _load("ci.yml")["jobs"].items():
        needs = job.get("needs") or []
        needs = [needs] if isinstance(needs, str) else needs
        context = {
            "github": github,
            "matrix": {},
            "needs": {
                need: {
                    "result": results[need],
                    "outputs": outputs.get(need, {}) if results[need] == "success" else {},
                }
                for need in needs
            },
        }
        condition = job.get("if")
        explicit_status = condition is not None and _STATUS_FUNCTIONS.search(str(condition))
        if not explicit_status and any(results[need] != "success" for need in needs):
            ran = False
        else:
            ran = True if condition is None else _condition(condition, context)
        results[job_id] = ("failure" if failures and job_id in failures else "success") if ran else "skipped"
        names[job_id] = _interpolate(job.get("name", job_id), context)
    return results, names


def _concurrency_group(github: dict[str, Any]) -> str:
    return _interpolate(_load("ci.yml")["concurrency"]["group"], {"github": github})


def test_metadata_edits_cannot_bypass_code_or_publication_checks() -> None:
    workflows = {name: _load(name) for name in ("ci.yml", "pr-publication-scan.yml", "pr-body-guard.yml")}
    assert _pr_types(workflows["ci.yml"]) == {"opened", "synchronize", "reopened"}
    expected = {
        "opened": [("ci.yml", "secret-scan")],
        "synchronize": [("ci.yml", "secret-scan")],
        "reopened": [("ci.yml", "secret-scan")],
        "edited": [("pr-publication-scan.yml", "pr-publication")],
        "merge_group": [("ci.yml", "ci-gate")],
        "push": [("pr-body-guard.yml", "push-publication")],
        "schedule": [],
        "workflow_dispatch": [],
    }
    for name, github in {**_EVENTS, "push": _github("push", {}, ref="refs/heads/main")}.items():
        event = github["event_name"]
        scans = []
        for filename, workflow in workflows.items():
            if event not in _triggers(workflow) or (event == "pull_request" and name not in _pr_types(workflow)):
                continue
            for job_id, job in workflow["jobs"].items():
                for step in job.get("steps", []):
                    if 'scripts/audit/lint_opsec_leaks.py --event-file "$GITHUB_EVENT_PATH"' not in step.get("run", ""):
                        continue
                    if all(_condition(item.get("if", "true"), {"github": github}) for item in (job, step)):
                        scans.append((filename, job_id))
                        assert ("GH_TOKEN" in step.get("env", {})) == (event != "push")
        assert scans == expected[name], name
    assert "reuse" not in workflows["ci.yml"]["jobs"]


def test_publication_workflows_do_not_log_submitted_fields(tmp_path: Path) -> None:
    guard = _load("pr-body-guard.yml")
    assert "push" in _triggers(guard)
    push = guard["jobs"]["push-publication"]
    assert push["if"] == "github.event_name == 'push'"
    assert push["steps"][0]["with"]["fetch-depth"] == 0
    assert '--event-file "$GITHUB_EVENT_PATH"' in push["steps"][-1]["run"]
    step = guard["jobs"]["closing-references"]["steps"][-1]
    assert "env" not in step
    marker = "synthetic-submitted-field"
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"body": f"{marker}\nDoes not close #123"}}))
    result = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=_REPO_ROOT,
                            env={**os.environ, "GITHUB_EVENT_PATH": str(event)},
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    assert marker not in result.stdout + result.stderr
    assert result.stdout == "PR body contains a negated closing reference; use Refs #N instead\n"


@pytest.mark.parametrize("full_suite", ["false", "true"])
@pytest.mark.parametrize("event", sorted(_EVENTS))
def test_every_event_runs_every_job(event: str, full_suite: str) -> None:
    # pr-scope full-suite=true (a PR changing pytest infrastructure) runs the shards on the PR.
    results, names = _simulate(_EVENTS[event], full_suite=full_suite)
    skipped = {job for job, result in results.items() if result != "success"}
    expected = set() if event == "merge_group" else {"queue-metadata-scan"}
    if event in {"opened", "synchronize", "reopened", "edited"}:
        if full_suite == "false":
            expected |= {"refresh-pytest-durations", "pytest", "pytest-report"}
    else:
        expected.add("pr-invariants")
    assert skipped == expected
    assert names["ci-gate"] == "CI Gate"
    # Only the site's own tests go when the diff cannot reach the site.
    unbuilt, _ = _simulate(_EVENTS[event], full_suite=full_suite, site_built="false")
    assert unbuilt == {**results, "frontend-tests": "skipped"}


def test_merge_queue_always_executes_full_suite() -> None:
    results, _ = _simulate(_EVENTS["merge_group"])
    assert results.pop("pr-invariants") == "skipped"
    assert results["pr-scope"] == "success"
    assert all(result == "success" for result in results.values())
    assert "reuse" not in results


def assert_pr_record_prerequisite(job: dict) -> None:
    """Only cancellation or unsuccessful PR records may suppress this job."""
    assert "pr-scope" in job["needs"]
    for event in ("opened", "merge_group", "schedule", "workflow_dispatch"):
        for result in ("success", "failure", "cancelled", "skipped", ""):
            context = {"github": _EVENTS[event], "needs": {"pr-scope": {"result": result}}}
            assert _condition(job["if"], context) == (event != "opened" or result == "success")
            assert not _condition(job["if"], {**context, "job": {"status": "cancelled"}})


def test_record_failure_stops_expensive_pr_jobs_but_keeps_queue_coverage() -> None:
    """A missing record must neither spend a full PR run nor suppress a queue check."""
    pr, _ = _simulate(_EVENTS["synchronize"], failures={"pr-scope"}, full_suite="true")
    for job in ("checks", "mdx-compiler", "frontend", "frontend-tests", "pr-invariants",
                "pr-affected", "fleet-security", "pytest", "pytest-report"):
        assert pr[job] == "skipped", job
    assert pr["ci-gate"] == pr["secret-scan"] == "success"  # simulator reports whether they ran
    jobs = _load("ci.yml")["jobs"]
    scope = jobs["pr-scope"]
    decision = next(step for step in scope["steps"] if "--pr-scope" in step.get("run", ""))
    assert scope["outputs"]["full-suite"] == "${{ steps." + decision["id"] + ".outputs.full-suite }}"
    for event in ("opened", "merge_group", "schedule", "workflow_dispatch"):
        assert _condition(decision["if"], {"github": _EVENTS[event]}) == (event == "opened")
    for name in ("fleet-security", "mdx-compiler", "pr-affected"):
        assert_pr_record_prerequisite(jobs[name])
    for event in ("merge_group", "schedule", "workflow_dispatch"):
        green, _ = _simulate(_EVENTS[event])
        failed, _ = _simulate(_EVENTS[event], failures={"pr-scope"})
        assert failed == {**green, "pr-scope": "failure"}


def test_pr_runs_share_one_group_per_pr_number() -> None:
    # A push cancels the in-flight run for the previous SHA of the PR.
    groups = {_concurrency_group(_EVENTS[name]) for name in ("opened", "synchronize", "reopened")}
    assert groups == {"CI-pull_request-7"}
    assert _concurrency_group(_EVENTS["merge_group"]).startswith("CI-merge_group-refs/heads/gh-readonly-queue/")


def test_exactly_one_ci_gate_job_across_workflows() -> None:
    carriers = []
    for path in sorted(_WORKFLOWS.glob("*.yml")):
        for job_id, job in (_load(path.name).get("jobs") or {}).items():
            if "ci gate" in str(job.get("name", "")).casefold():
                carriers.append((path.name, job_id))
    assert carriers == [("ci.yml", "ci-gate")]
    assert _load("ci.yml")["jobs"]["ci-gate"]["name"] == "CI Gate"


def _ci_gate_job() -> dict:
    return _load("ci.yml")["jobs"]["ci-gate"]


def _gate_script() -> str:
    aggregation_steps = [step for step in _ci_gate_job()["steps"] if step.get("name") == "Require every job"]
    assert len(aggregation_steps) == 1
    script = aggregation_steps[0]["run"]
    assert isinstance(script, str)
    return script


def test_ci_gate_needs_every_other_job() -> None:
    jobs = set(_load("ci.yml")["jobs"])
    assert set(_ci_gate_job()["needs"]) == jobs - {"ci-gate"}


def test_ci_gate_runs_after_cancel() -> None:
    # A skipped required check is success on GitHub. The Gate must run after a
    # concurrency cancel (`always()`) and fail in the step.
    condition = str(_ci_gate_job()["if"])
    assert condition == "always()"
    assert _condition(condition, {"github": _EVENTS["synchronize"], "needs": {}}) is True
    assert "required job was cancelled" in files("lu_machinery.ci").joinpath("gate.py").read_text()


_GREEN = {
    "SECRET_SCAN": "success",
    "HYDRATE": "success",
    "CHECKS": "success",
    "PR_SCOPE": "success",
    "PR_AFFECTED": "success",
    "REPO_INVARIANTS": "success",
    "FRONTEND": "success",
    "FRONTEND_TESTS": "success",
    "MDX_COMPILER": "success",
    "FLEET_SECURITY": "success",
    "DEPENDENCY_AUDIT": "success",
    "PYTEST": "success",
    "PYTEST_REPORT": "success",
}


def _run_gate(
    event: str, *, action: str = "opened", full_suite: str = "false", site_built: str | None = "true", **results: str
) -> subprocess.CompletedProcess[str]:
    # Candidate identity and ancestry belong to this fixture, not the source
    # checkout, which may contain only HEAD in a real queue shard.
    with tempfile.TemporaryDirectory(dir=os.environ["TMPDIR"]) as directory:
        repo = Path(directory) / "candidate"
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True, timeout=30)
        commits = []
        for message in ("base", "candidate"):
            subprocess.run(
                ["git", "-C", str(repo), "-c", "user.name=CI fixture", "-c", "user.email=ci@example.invalid",
                 "commit", "--allow-empty", "-qm", message],
                check=True, capture_output=True, timeout=30,
            )
            commits.append(subprocess.check_output(
                ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True, timeout=30,
            ).strip())
        base, actual = commits
        payload = {"repository": {"default_branch": "main"}}
        ref = "refs/heads/main"
        if event == "pull_request":
            payload.update(action=action, pull_request={"number": 7, "base": {"sha": "b" * 40}, "head": {"sha": "a" * 40}})
            ref = "refs/pull/7/merge"
        elif event == "merge_group":
            ref = "refs/heads/gh-readonly-queue/main/pr-7-" + "d" * 40
            payload.update(action="checks_requested", merge_group={"base_sha": base, "base_ref": "refs/heads/main", "head_sha": actual, "head_ref": ref})
        elif event == "schedule":
            payload["schedule"] = "30 3 * * *"
        elif event == "workflow_dispatch":
            payload["ref"] = "refs/heads/main"
        jobs = {**_GREEN, "REFRESH": "success", "METADATA_SCAN": "success" if event == "merge_group" else "skipped"}
        if event == "pull_request":
            if full_suite != "true":
                jobs.update({name: "skipped" for name in ("REFRESH", "PYTEST", "PYTEST_REPORT")})
        else:
            jobs.update(REPO_INVARIANTS="skipped")
        # Existing test bodies can corrupt the real entry-point event and candidate.
        overrides = {key: results.pop(key) for key in list(results) if key.startswith("GITHUB_") or key == "NEEDS_JSON"}
        raw_payload = overrides.pop("GITHUB_EVENT_JSON", json.dumps(payload))
        extra_scope = results.pop("SCOPE_OUTPUT", None)
        jobs.update(results)
        mapping = {
            "REPO_INVARIANTS": "pr-invariants",
            "PR_AFFECTED": "pr-affected",
            "SECRET_SCAN": "secret-scan",
            "HYDRATE": "hydrate-release-assets",
            "CHECKS": "checks",
            "FRONTEND": "frontend",
            "FRONTEND_TESTS": "frontend-tests",
            "MDX_COMPILER": "mdx-compiler",
            "FLEET_SECURITY": "fleet-security",
            "DEPENDENCY_AUDIT": "dependency-audit",
            "REFRESH": "refresh-pytest-durations",
            "PYTEST": "pytest",
            "PYTEST_REPORT": "pytest-report",
            "METADATA_SCAN": "queue-metadata-scan",
            "PR_SCOPE": "pr-scope",
        }
        needs = {mapping.get(name, name): {"result": value} for name, value in jobs.items()}
        if event == "pull_request" and needs["pr-scope"]["result"] == "success":
            needs["pr-scope"]["outputs"] = {"full-suite": full_suite}
        elif extra_scope is not None:
            needs["pr-scope"]["outputs"] = {"full-suite": extra_scope}
        needs["frontend"]["outputs"] = {} if site_built is None else {"run": site_built}
        event_path = Path(directory) / "event.json"
        event_path.write_text(raw_payload)
        result = subprocess.run(
            ["bash", "-e", "-c", _gate_script()], cwd=_REPO_ROOT, check=False, capture_output=True, text=True,
            env={**os.environ, "GIT_DIR": str(repo / ".git"), "GIT_WORK_TREE": str(repo), "PYTHON_BIN": sys.executable, "EVENT_NAME": event, "GITHUB_EVENT_PATH": str(event_path), "GITHUB_SHA": actual, "GITHUB_REF": ref, "GITHUB_STEP_SUMMARY": str(Path(directory) / "summary"), "NEEDS_JSON": json.dumps(needs), **overrides}, timeout=30,
        )
        if result.returncode == 0:
            summary = (Path(directory) / "summary").read_text()
            assert ("ran on this head" in summary) == (event == "pull_request")
        return result



@pytest.mark.parametrize("action", ["opened", "edited"])
def test_gate_passes_a_green_pull_request_run(action: str) -> None:
    result = _run_gate("pull_request", action=action)
    assert result.returncode == 0, result.stdout
    assert "CI Gate green" in result.stdout
    assert "ran on this head" in result.stdout


@pytest.mark.parametrize(
    "overrides",
    [
        {"PYTEST": "failure"}, {"PYTEST": "success"}, {"PYTEST_REPORT": "success"},
        {"CHECKS": "cancelled"}, {"SECRET_SCAN": ""}, {"FRONTEND": "failure"}, {"FRONTEND": "skipped"},
        {"DEPENDENCY_AUDIT": "failure"}, {"DEPENDENCY_AUDIT": "skipped"},
        {"REFRESH": "success"}, {"METADATA_SCAN": "success"},
        {"PR_SCOPE": "failure"}, {"PR_SCOPE": "skipped"}, {"PR_SCOPE": "cancelled"},
    ],
)
def test_gate_fails_a_pull_request_run_missing_any_job(overrides: dict[str, str]) -> None:
    result = _run_gate("pull_request", **overrides)
    assert result.returncode != 0, result.stdout


@pytest.mark.parametrize("event", ["pull_request", "merge_group"])
def test_gate_refuses_skipped_or_cancelled_record_checks_and_dependents(event: str) -> None:
    """A skipped required check counts as green on GitHub unless the gate refuses it."""
    for job in ("PR_SCOPE", "CHECKS", "FRONTEND"):
        for status in ("skipped", "cancelled", "failure"):
            result = _run_gate(event, **{job: status})
            assert result.returncode != 0, (job, status, result.stdout)
    assert _run_gate(event).returncode == 0


def test_gate_requires_the_shards_when_pr_scope_reports_full_suite() -> None:
    """Defect class: an infrastructure PR lands without its own pytest shards.

    pr-scope full-suite=false keeps today's admission tier (shards skipped); true
    requires refresh-pytest-durations, pytest and pytest-report to succeed, and a
    missing or unknown decision fails closed.
    """
    assert _run_gate("pull_request", full_suite="false").returncode == 0
    result = _run_gate("pull_request", full_suite="true")
    assert result.returncode == 0, result.stdout
    assert "full pytest suite" in result.stdout
    for key in ("REFRESH", "PYTEST", "PYTEST_REPORT"):
        for status in ("skipped", "failure", "cancelled"):
            result = _run_gate("pull_request", full_suite="true", **{key: status})
            assert result.returncode != 0, (key, status, result.stdout)
    for decision in ("", "yes", "TRUE"):
        assert _run_gate("pull_request", full_suite=decision).returncode != 0, decision


@pytest.mark.parametrize("event", ["pull_request", "merge_group", "schedule", "workflow_dispatch"])
def test_gate_requires_the_mdx_compiler_job(event: str) -> None:
    """Defect class: a failing MDX check lands because the gate ignores its job.

    The installed gate does not know this job, so the workflow step must check it.
    """
    assert _run_gate(event).returncode == 0
    for status in ("failure", "cancelled", "skipped", ""):
        result = _run_gate(event, MDX_COMPILER=status)
        assert result.returncode != 0, (event, status, result.stdout)
        assert f"mdx-compiler: {status}, expected success" in result.stderr
    # The tests behind the job: one unconditional step that can fail it.
    job = _load("ci.yml")["jobs"]["mdx-compiler"]
    steps = [step for step in job["steps"] if "-m site_toolchain" in str(step.get("run", ""))]
    assert len(steps) == 1
    assert "if" not in steps[0]
    assert not steps[0].get("continue-on-error") and not job.get("continue-on-error")


@pytest.mark.parametrize("event", ["pull_request", "merge_group", "schedule", "workflow_dispatch"])
def test_gate_requires_the_site_tests_of_every_built_site(event: str) -> None:
    """Defect class: a red or missing site test lands because the gate ignores its job.

    The site's tests may be absent only when Frontend itself reports that it built
    nothing; a missing or unknown report counts as built.
    """
    assert _run_gate(event).returncode == 0
    assert _run_gate(event, site_built="false", FRONTEND_TESTS="skipped").returncode == 0
    for built in ("true", None, "", "unknown"):
        for status in ("failure", "cancelled", "skipped", ""):
            result = _run_gate(event, site_built=built, FRONTEND_TESTS=status)
            assert result.returncode != 0, (event, built, status, result.stdout)
            assert f"frontend-tests: {status}, expected success" in result.stderr
    # A result nobody expected is a wiring fault, not a pass.
    assert _run_gate(event, site_built="false", FRONTEND_TESTS="success").returncode != 0


def test_site_test_parts_cover_the_whole_browser_suite(tmp_path: Path) -> None:
    """A missing or repeated file, part or command must not pass the site gate."""
    jobs = _load("ci.yml")["jobs"]
    job = jobs["frontend-tests"]
    parts = job["strategy"]["matrix"]["part"]
    count = frontend_parts.PARTS
    assert parts == [f"{part}/{count}" for part in range(1, count + 1)]
    suite = [step for step in job["steps"] if "playwright test" in str(step.get("run", ""))]
    assert len(suite) == 1
    assert "if" not in suite[0]
    assert suite[0]["env"]["PART"] == "${{ matrix.part }}"
    command = suite[0]["run"]
    assert "playwright test --workers=2 --forbid-only" in command
    assert '--test-list="$plan/part-${PART%/*}.txt"' in command
    assert 'frontend_parts.py "$plan" "${PART%/*}" "$PLAYWRIGHT_JSON_OUTPUT_FILE"' in command
    files = [f"file-{i}.spec.ts" for i in range(17)]
    frontend_parts.write_plan(tmp_path, files, frontend_parts.partition(files, Counter(), 0))
    assigned = [
        file for part in parts
        for file in (tmp_path / f"part-{part.split('/')[0]}.txt").read_text().splitlines()
    ]
    assert sorted(assigned) == sorted(files)

    # Source units start beside the build. The same four conditional readers are
    # excluded there and selected once here, after the artifact verification.
    early = [step for step in jobs["mdx-compiler"]["steps"] if "vitest run" in step.get("run", "")]
    assert len(early) == 1 and early[0]["if"] == "steps.scope.outputs.run == 'true'"
    assert not early[0].get("continue-on-error")
    unit = [step for step in job["steps"] if "test:unit:ci" in str(step.get("run", ""))]
    assert len(unit) == 1
    assert [part for part in parts if unit[0]["if"] == f"matrix.part == '{part}'"] == ["1/4"]
    assert unit[0]["env"]["DIST_TESTS"] == early[0]["env"]["DIST_TESTS"]
    assert 'npm run test:unit:ci -- "${built[@]}"' in unit[0]["run"]
    assert 'exclude+=(--exclude "$file")' in early[0]["run"]
    assert 'npm run test:built-output' in unit[0]["run"]
    phone = [step for item in jobs.values() for step in item.get("steps", []) if "tests/performance/phone.mjs" in step.get("run", "")]
    assert len(phone) == 1 and phone[0] in job["steps"] and phone[0]["if"] == unit[0]["if"]
    # They read origin/main, which only a full-history checkout has.
    checkout = job["steps"][0]["with"]
    assert _interpolate(checkout["fetch-depth"], {"matrix": {"part": "1/4"}}) == "0"
    # Only the first try at the checkout may fail (tests/test_ci_checkout_retry.py).
    assert not job.get("continue-on-error") and not any(step.get("continue-on-error") for step in job["steps"][1:])


def test_gate_requires_real_event_and_candidate_identity() -> None:
    for event in ("pull_request", "merge_group", "schedule", "workflow_dispatch"):
        assert _run_gate(event).returncode == 0
        for status in ("failure", "skipped", "cancelled", "unknown"):
            fleet = _run_gate(event, FLEET_SECURITY=status)
            assert fleet.returncode != 0
            assert f"fleet-security: {status}, expected success" in fleet.stderr
        missing_records = _run_gate(event, NEEDS_JSON="{}")
        assert missing_records.returncode != 0
        assert "Reading records: None, expected success" in missing_records.stderr
        missing_fleet = _run_gate(event, NEEDS_JSON='{"pr-scope":{"result":"success"}}')
        assert missing_fleet.returncode != 0
        assert "fleet-security: None, expected success" in missing_fleet.stderr
        for key in ("SECRET_SCAN", "CHECKS", "DEPENDENCY_AUDIT", "PYTEST", "PYTEST_REPORT", "REFRESH", "FRONTEND", "REPO_INVARIANTS"):
            assert _run_gate(event, **{key: "unknown"}).returncode != 0
        for corruption in ({"GITHUB_EVENT_JSON": "{}"}, {"GITHUB_EVENT_JSON": "{"}, {"GITHUB_SHA": "f" * 40}, {"GITHUB_REF": "refs/heads/wrong\n$(false)"}):
            result = _run_gate(event, **corruption)
            assert result.returncode != 0, (event, corruption, result.stdout)
    # GitHub's primary webhook fixture uses a fully qualified dispatch ref;
    # API branch names normalize to the same candidate, never another tier.
    for ref in ("main", "refs/heads/main"):
        payload = {"repository": {"default_branch": "main"}, "ref": ref, "inputs": None}
        assert _run_gate("workflow_dispatch", GITHUB_EVENT_JSON=json.dumps(payload)).returncode == 0
    for event in ("", "push", "pull_request_target", "unknown", "merge_group\n$(false)"):
        assert _run_gate(event).returncode != 0


@pytest.mark.parametrize(
    "overrides",
    [
        {"PYTEST": "skipped"}, {"PYTEST_REPORT": "skipped"}, {"CHECKS": "failure"},
        {"SECRET_SCAN": "cancelled"}, {"FRONTEND": "skipped"}, {"PYTEST": ""},
        {"REFRESH": "failure"}, {"REFRESH": "cancelled"}, {"REFRESH": "skipped"},
        {"METADATA_SCAN": "skipped"}, {"METADATA_SCAN": "failure"}, {"METADATA_SCAN": "cancelled"},
        {"SCOPE_OUTPUT": "true"},
    ],
)
def test_gate_fails_closed_in_the_merge_queue(overrides: dict[str, str]) -> None:
    result = _run_gate("merge_group", **overrides)
    assert result.returncode != 0, result.stdout


def test_gate_passes_a_full_merge_queue_run() -> None:
    result = _run_gate("merge_group")
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("failed_job", ["checks"])
def test_pytest_runs_after_lint_failure(failed_job: str) -> None:
    results, _ = _simulate(_EVENTS["workflow_dispatch"], failures={failed_job})
    assert results[failed_job] == "failure"
    assert results["pytest"] == "success"


@pytest.mark.parametrize(("job", "name"), [
    ("pr-scope", "Page version records"),
    ("pr-scope", "Teacher read records"),
    ("checks", "Verify flake quarantine admissions"),
    ("checks", "Lint and content contracts"),
    ("frontend", "Teacher reads"),
    ("ci-gate", "Check large files guard"),
], ids=["page-versions", "teacher-records", "quarantine", "word-atlas", "teacher-reads", "large-files"])
def test_ci_record_steps_exclude_changes_already_on_main(tmp_path: Path, job: str, name: str) -> None:
    """The base handed to each checker must exclude a README change made after the PR opened."""
    from tests.review.test_teacher_read import _git, _init_git_repo

    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)
    _git(repo, "commit", "--allow-empty", "-m", "initial main")
    stale = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-qb", "pr")
    (repo / "exercise.json").write_text("{}")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "repair exercise")
    _git(repo, "checkout", "-q", "main")
    (repo / "README.md").write_text("new on main")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "main advances")
    _git(repo, "checkout", "-q", "--detach", "main")
    _git(repo, "merge", "-q", "--no-ff", "-m", "tested merge", "pr")

    # Capture the actual command-line base, including the argument built inside checks.sh.
    python = repo / ".venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/bin/bash\nwhile (($#)); do\n'
                      '  case "$1" in --base-ref|--changed-vs-base) echo "$2" ;; esac\n  shift\ndone\n')
    python.chmod(0o755)
    ctx: dict[str, Any] = {
        "github": {"event_name": "pull_request", "event": {"pull_request": {"base": {"sha": stale}}}},
        "steps": {"setup-python-gate": {"outputs": {"python-path": str(python)}}},
    }
    steps = _load("ci.yml")["jobs"][job]["steps"]
    target = next(step for step in steps if step.get("name") == name)
    output = tmp_path / "outputs"

    def run(step: dict) -> str:
        env = {k: _interpolate(v, ctx) for k, v in step["env"].items()}
        return subprocess.run(
            ["bash", "-e", "-c", step["run"]], cwd=repo, text=True, capture_output=True, check=True, timeout=30,
            env={**os.environ, **env, "GITHUB_OUTPUT": str(output), "PATH": f"{python.parent}:{os.environ['PATH']}"},
        ).stdout

    resolver = next(step for step in steps[:steps.index(target)] if step.get("id") == "record-base")
    run(resolver)
    ctx["steps"][resolver["id"]] = {"outputs": dict(line.split("=", 1) for line in output.read_text().splitlines())}
    if name == "Lint and content contracts":
        # Run just the real Word Atlas function, without installing packages or running unrelated checks.
        npm = python.with_name("npm")
        npm.write_text("#!/bin/bash\nexit 0\n")
        npm.chmod(0o755)
        checks = repo / "scripts/ci/checks.sh"
        checks.parent.mkdir(parents=True)
        source = (_REPO_ROOT / "scripts/ci/checks.sh").read_text()
        start = source.index("word_atlas_ratchet() {")
        checks.write_text(source[start:source.index("\n}", start) + 2] + "\nword_atlas_ratchet\n")

    base = run(target).splitlines()[-1]
    assert _git(repo, "diff", "--name-only", f"{base}...HEAD") == "exercise.json"
    assert base == _git(repo, "rev-parse", "HEAD^1")


def test_ci_gate_guard_step_order_and_event_conditions() -> None:
    steps = _ci_gate_job()["steps"]
    step_names = [step.get("name") for step in steps]
    assert "Require every job" in step_names
    assert "Check large files guard" in step_names

    guard_idx = step_names.index("Check large files guard")
    aggregation_idx = step_names.index("Require every job")
    assert guard_idx < aggregation_idx

    # Record tested commit runs first on pull_request before checkout/guard; checkout, setup and release install run for every event.
    # Step 2 is the second try at the checkout.
    guard_steps = steps[:aggregation_idx]
    assert len(guard_steps) == 8
    assert guard_steps[6].get("id") == "record-base"
    assert guard_idx == 7
    record_step = guard_steps[0]
    assert record_step.get("name") == "Record tested commit"
    record_cond = record_step.get("if")
    assert record_cond is not None
    assert _condition(record_cond, {"github": _EVENTS["opened"]}) is True
    assert _condition(record_cond, {"github": _EVENTS["synchronize"]}) is True
    assert _condition(record_cond, {"github": _EVENTS["reopened"]}) is True
    assert _condition(record_cond, {"github": _EVENTS["merge_group"]}) is False
    assert _condition(record_cond, {"github": _EVENTS["schedule"]}) is False
    assert _condition(record_cond, {"github": _EVENTS["workflow_dispatch"]}) is False

    for step in guard_steps[6:]:
        cond = step.get("if")
        assert cond is not None, f"Step {step.get('name')} missing condition"
        # Test against all defined events
        assert _condition(cond, {"github": _EVENTS["opened"]}) is True
        assert _condition(cond, {"github": _EVENTS["synchronize"]}) is True
        assert _condition(cond, {"github": _EVENTS["reopened"]}) is True
        assert _condition(cond, {"github": _EVENTS["merge_group"]}) is True
        assert _condition(cond, {"github": _EVENTS["schedule"]}) is False
        assert _condition(cond, {"github": _EVENTS["workflow_dispatch"]}) is False

    # Check checkout step configuration and expression bindings
    assert all("if" not in step for step in (guard_steps[1], *guard_steps[3:6]))
    checkout_step = steps[1]
    assert checkout_step.get("uses", "").startswith("actions/checkout@")
    assert checkout_step["with"]["fetch-depth"] == 0
    assert checkout_step["with"]["persist-credentials"] is False

    pr_ctx = {
        "github": {
            "event_name": "pull_request",
            "event": {"pull_request": {"base": {"sha": "pr_base_sha_abc"}}},
        }
    }
    mg_ctx = {
        "github": {
            "event_name": "merge_group",
            "event": {"merge_group": {"head_sha": "mg_head_sha_def", "base_sha": "mg_base_sha_123"}},
        }
    }

    # Evaluate checkout ref binding
    ref_template = checkout_step["with"]["ref"]
    assert _interpolate(ref_template, pr_ctx) == ""
    assert _interpolate(ref_template, mg_ctx) == "mg_head_sha_def"

    # Only the resolver reads the event base. The guard must use its output for both events.
    base_template = guard_steps[6]["env"]["BASE_SHA"]
    assert _interpolate(base_template, pr_ctx) == ""
    assert _interpolate(base_template, mg_ctx) == "mg_base_sha_123"
    outputs = {"record-base": {"outputs": {"sha": "tested_base"}}}
    for ctx in (pr_ctx, mg_ctx):
        assert _interpolate(steps[guard_idx]["env"]["BASE_SHA"], {**ctx, "steps": outputs}) == "tested_base"


def test_ci_gate_guard_step_missing_sha_fails(tmp_path: Path) -> None:
    steps = _ci_gate_job()["steps"]
    guard_step = next(s for s in steps if s.get("name") == "Check large files guard")
    resolver = next(s for s in steps if s.get("id") == "record-base")

    # A linear checkout has no tested PR base, even if the event supplies a stale SHA.
    from tests.review.test_teacher_read import _git, _init_git_repo

    _init_git_repo(tmp_path)
    _git(tmp_path, "commit", "--allow-empty", "-m", "linear checkout")
    stale = _git(tmp_path, "rev-parse", "HEAD")
    res_pr = subprocess.run(
        ["bash", "-e", "-c", resolver["run"]],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={**os.environ, "EVENT_NAME": "pull_request", "BASE_SHA": stale, "GITHUB_OUTPUT": str(tmp_path / "output")},
        check=False,
        timeout=30,
    )
    assert res_pr.returncode != 0
    assert "::error::" in res_pr.stderr

    # A missing resolver output must not turn into a different comparison.
    missing_base = subprocess.run(
        ["bash", "-e", "-c", guard_step["run"]],
        capture_output=True, text=True, check=False, timeout=30,
        env={**os.environ, "EVENT_NAME": "pull_request", "BASE_SHA": "", "PYTHON_BIN": "true"},
    )
    assert missing_base.returncode != 0
    assert "::error::" in missing_base.stdout + missing_base.stderr

    # In merge_group event with missing HEAD_SHA:
    res_mg = subprocess.run(
        ["bash", "-e", "-c", guard_step["run"]],
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "EVENT_NAME": "merge_group",
            "HEAD_SHA": "",
            "BASE_SHA": "some_base",
        },
        check=False,
        timeout=30,
    )
    assert res_mg.returncode != 0
    assert "Missing merge_group head_sha" in (res_mg.stdout + res_mg.stderr)


def test_ci_gate_guard_steps_lack_continue_on_error() -> None:
    steps = _ci_gate_job()["steps"]
    step_names = [step.get("name") for step in steps]
    aggregation_idx = step_names.index("Require every job")
    guard_steps = steps[:aggregation_idx]
    assert len(guard_steps) == 8
    # Only the first try at the checkout may fail (tests/test_ci_checkout_retry.py).
    for step in (guard_steps[0], *guard_steps[2:]):
        assert "continue-on-error" not in step or not step["continue-on-error"], (
            f"Step {step.get('name')!r} must not have continue-on-error"
        )

@pytest.mark.parametrize("mypy,boundary", [(0, 0), (1, 0), (0, 1), (2, 3)])
def test_a_red_ratchet_beside_the_other_checks_fails_the_job(tmp_path: Path, mypy: int, boundary: int) -> None:
    """Defect class: a check started in the background fails and nobody reads its result."""
    steps = {step.get("name"): step for step in _load("ci.yml")["jobs"]["checks"]["steps"]}
    start = steps["Start the mypy and package boundary ratchets"]
    finish = steps["Mypy and package boundary ratchets"]
    python = tmp_path / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text(
        "#!/usr/bin/env bash\necho \"ran $2\"\n"
        f"case $2 in lu_machinery.lint.mypy_ratchet) sleep 1; exit {mypy};; "
        f"lu_machinery.lint.boundary_ratchet) exit {boundary};; esac\nexit 9\n"
    )
    python.chmod(0o755)
    env = {**os.environ, "RUNNER_TEMP": str(tmp_path)}
    for step in (start, finish):
        assert "if" not in step and not step.get("continue-on-error")
        result = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=tmp_path, env=env, check=False,
                                capture_output=True, text=True, timeout=30)
        if step is start:
            assert result.returncode == 0, result.stderr
    assert result.returncode == (1 if mypy or boundary else 0), result.stdout
    assert "ran lu_machinery.lint.mypy_ratchet" in result.stdout
    assert "ran lu_machinery.lint.boundary_ratchet" in result.stdout
    assert ("The mypy ratchet failed" in result.stdout) == bool(mypy)
    assert ("The boundary ratchet failed" in result.stdout) == bool(boundary)


def test_pr_affected_checks_are_required_and_defer_truthfully() -> None:
    """Missing or non-success changed-test proof must never admit a PR."""
    job = _load('ci.yml')['jobs']['pr-affected']
    assert job['timeout-minutes'] == 40
    assert job['needs'] == ['hydrate-release-assets', 'pr-scope']
    assert 'continue-on-error' not in job
    assert 'pr-affected' in _ci_gate_job()['needs']
    checkout = next(s for s in job['steps'] if str(s.get('uses', '')).startswith('actions/checkout@'))
    assert checkout['with'] == {
        'persist-credentials': False,
        'fetch-depth': 0,
        'filter': "${{ github.event_name != 'pull_request' && 'blob:none' || '' }}",
    }
    setup = next(s for s in job['steps'] if s.get('name') == 'Set up bubblewrap')
    assert setup['if'] == "github.event_name == 'pull_request'"
    assert setup['run'] == 'bash "$(.venv/bin/python -I -c \'from lu_machinery.common.repo_root import machinery_path; print(machinery_path("ci/setup_bubblewrap.sh"))\')"'
    assert not setup.get('continue-on-error', False)
    step = next(s for s in job['steps'] if s.get('name') == 'Run changed test files and guards')
    assert job['steps'].index(setup) < job['steps'].index(step)
    assert '.venv/bin/python -m lu_machinery.ci.pr_affected_tests' in step['run'].replace('scripts.', 'lu_machinery.')
    assert '"$EVENT_NAME" = pull_request' in step['run']
    invariant_job = _load('ci.yml')['jobs']['pr-invariants']
    assert invariant_job['needs'] == job['needs']
    assert 'pr-invariants' in _ci_gate_job()['needs']
    invariants = next(s for s in invariant_job['steps'] if s.get('name') == 'Run repository invariants')
    assert invariants['run'].replace('scripts.', 'lu_machinery.') == '.venv/bin/python -m lu_machinery.ci.pr_affected_tests --repo-wide'
    assert not any(s.get('name') == 'Run repository invariants' for s in job['steps'])
    for event, status, expected in [('pull_request', 'success', True), ('pull_request', 'failure', True),
                                    ('pull_request', 'cancelled', False), ('merge_group', 'success', False)]:
        context = {'github': {'event_name': event}, 'job': {'status': status}, 'needs': {'pr-scope': {'result': 'success'}}}
        assert _condition(invariant_job['if'], context) is expected
        assert _condition(invariants['if'], {'github': {'event_name': event}, 'job': {'status': status}}) is expected
    assert not invariants.get('continue-on-error', False)
    for status in ('failure', 'skipped', 'cancelled', '', 'unknown'):
        for key in ('PR_AFFECTED', 'REPO_INVARIANTS'):
            result = _run_gate('pull_request', **{key: status})
            assert result.returncode == 1, result.stdout
    result = _run_gate('pull_request', PR_AFFECTED='success')
    assert result.returncode == 0
    assert 'ran on this head' in result.stdout
    # An absent dependency is distinct from a present dependency with no result.
    from lu_machinery.ci.gate import COMMON
    assert 'pr-affected' in COMMON
    needs = {name: {'result': 'success'} for name in COMMON - {'pr-affected'}}
    needs.update({name: {'result': 'skipped'} for name in ('queue-metadata-scan', 'frontend', 'refresh-pytest-durations', 'pytest', 'pytest-report')})
    assert _run_gate('pull_request', NEEDS_JSON=json.dumps(needs)).returncode == 1
    result = _run_gate('pull_request', UNEXPECTED='success')
    assert result.returncode == 1
