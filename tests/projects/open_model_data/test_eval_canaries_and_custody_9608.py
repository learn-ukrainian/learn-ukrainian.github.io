"""Evaluator canaries (AC3) and lock-safe custody ledger (AC4) of #9608."""

from __future__ import annotations

import errno
import fcntl
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from scripts.projects.open_model_data import eval_canaries, eval_custody
from scripts.projects.open_model_data.eval_canaries import CanaryError, run_evaluator_canaries
from scripts.projects.open_model_data.eval_custody import CustodyError
from scripts.projects.open_model_data.review_build import output
from scripts.projects.ua_open_weight_eval import response_integrity, suite_cli

REPO_ROOT = Path(__file__).resolve().parents[3]
SHA = "a" * 64
WORKERS = 10
EVENTS_PER_WORKER = 5


# --- AC3: the mutants below break the deployed evaluator, not a test double ---


def test_canaries_pass_deterministically_in_the_stated_directions():
    """Fails when the deployed evaluator scores or gates clean and corrupt output wrongly."""
    summary = run_evaluator_canaries()
    assert summary == run_evaluator_canaries()
    assert summary["status"] == "passed"
    assert summary["scores"] == {
        "gold": {"error": 1.0, "correct_control": 1.0, "protected": 1.0},
        "echo": {"error": 0.0, "correct_control": 1.0, "protected": 1.0},
        "empty": {"error": 0.0, "correct_control": 0.0, "protected": 0.0},
    }


def test_scorer_that_rewards_echo_on_corrections_is_caught(monkeypatch):
    """Defect: a scorer that gives an unchanged wrong sentence credit for a correction."""
    gold_of = {case["source"]: case["expected"]["accepted_texts"][0] for case in eval_canaries.CASES.values()}
    monkeypatch.setattr(suite_cli, "_normalized_text", lambda value: gold_of.get(value, value))
    with pytest.raises(CanaryError) as caught:
        run_evaluator_canaries()
    assert caught.value.canary == "echo"


def test_scorer_that_rewards_empty_output_is_caught(monkeypatch):
    """Defect: a scorer that counts an empty answer as an accepted text."""
    accepted = eval_canaries.CASES[suite_cli.request_item_id(1)]["expected"]["accepted_texts"][0]
    monkeypatch.setattr(suite_cli, "_normalized_text", lambda value: value or accepted)
    with pytest.raises(CanaryError) as caught:
        run_evaluator_canaries()
    assert caught.value.canary == "empty"


@pytest.mark.parametrize(
    ("attribute", "broken", "canary"),
    [
        ("MODEL_ARTIFACT_PATTERN", re.compile(r"\[multimodal\]|</thought>"), "marker_unused"),
        ("MODEL_ARTIFACT_PATTERN", re.compile(r"<unused\d+>|</thought>"), "marker_multimodal"),
        ("MODEL_ARTIFACT_PATTERN", re.compile(r"<unused\d+>|\[multimodal\]"), "marker_thought"),
        ("NON_WHITESPACE_C0", frozenset(), "control_c0"),
    ],
)
def test_gate_blind_to_one_corruption_is_caught(monkeypatch, attribute, broken, canary):
    """Defect: an integrity gate that stops seeing one marker family or C0 control bytes."""
    monkeypatch.setattr(response_integrity, attribute, broken)
    with pytest.raises(CanaryError) as caught:
        run_evaluator_canaries()
    assert caught.value.canary == canary


@pytest.mark.parametrize("action", ["preserve", "abstain"])
def test_gate_that_ignores_a_copy_violation_is_caught(monkeypatch, action):
    """Defect: a gate that lets ``preserve`` or ``abstain`` change the source text."""
    real = response_integrity.response_integrity_summary

    def blind(*, sources, responses):
        seen = {
            key: {**row, "action": "correct"} if row.get("action") == action else row for key, row in responses.items()
        }
        return real(sources=sources, responses=seen)

    monkeypatch.setattr(response_integrity, "response_integrity_summary", blind)
    with pytest.raises(CanaryError) as caught:
        run_evaluator_canaries()
    assert caught.value.canary == f"copy_{action}"


def test_gate_that_refuses_markers_quoted_by_the_source_is_caught(monkeypatch):
    """Defect: a gate that is no longer source-aware and refuses faithful copies."""
    real = response_integrity.response_integrity_summary

    def unaware(*, sources, responses):
        bare = {key: text.replace("[multimodal]", "") for key, text in sources.items()}
        return real(sources=bare, responses=responses)

    monkeypatch.setattr(response_integrity, "response_integrity_summary", unaware)
    with pytest.raises(CanaryError):
        run_evaluator_canaries()


# --- AC4 ---


@pytest.fixture
def root(tmp_path, monkeypatch) -> Path:
    # CI may run on overlay; the real filesystem parser has its own tests.
    monkeypatch.setattr(output, "filesystem", lambda path: "ext4")
    directory = tmp_path / "custody"
    directory.mkdir(mode=0o700)
    return directory


def event(**changes: Any) -> dict[str, Any]:
    return {
        "actor": "steward",
        "task_id": "task-1",
        "operation": "read",
        "item_counts": {"c1_final": 3},
        "digests": {"c1_final": SHA},
        **changes,
    }


def manifest(**changes: Any) -> dict[str, Any]:
    fields = event(ruler_id="c1-final.v1", **changes)
    del fields["operation"]
    return fields


@pytest.fixture(params=["event", "manifest"])
def writer(request, root):
    if request.param == "event":
        return lambda **changes: eval_custody.append_access_event(root / "access_log.jsonl", event(**changes))
    return lambda **changes: eval_custody.write_sealed_manifest(root / "sealed.json", manifest(**changes))


def refusal(call, *args) -> str:
    with pytest.raises(CustodyError) as caught:
        call(*args)
    return caught.value.code


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"text": "речення"}, "raw_text_field"),
        ({"source": "речення"}, "raw_text_field"),
        ({"target": "речення"}, "raw_text_field"),
        ({"prompt": "речення"}, "raw_text_field"),
        ({"response": "речення"}, "raw_text_field"),
        ({"digests": {"c1_final": {"Text": "речення"}}}, "raw_text_field"),
        ({"note": "речення"}, "schema_invalid"),
        ({"actor": "Ми беремо участь"}, "schema_invalid"),
        ({"digests": {"c1_final": "речення"}}, "schema_invalid"),
        ({"digests": {}}, "schema_invalid"),
        ({"item_counts": {"c1_final": True}}, "schema_invalid"),
        ({"timestamp_utc": "2020-01-01T00:00:00Z"}, "stamped_field"),
    ],
)
def test_invalid_payload_is_refused_before_the_lock_is_touched(writer, root, monkeypatch, changes, code):
    """Defect: text reaching the ledger, or payload checks done while holding the lock (``custody_busy``)."""
    monkeypatch.setattr(eval_custody.fcntl, "flock", lambda *args: pytest.fail("lock taken for an invalid payload"))
    with pytest.raises(CustodyError) as caught:
        writer(**changes)
    assert caught.value.code == code
    assert list(root.iterdir()) == []


@pytest.mark.parametrize("marker", ["directory", "worktree-file"])
def test_repository_paths_are_refused(root, marker):
    """Defect: custody files written inside a checkout, where they could be committed."""
    git = root / ".git"
    git.mkdir() if marker == "directory" else git.write_text("gitdir: elsewhere")
    nested = root / "nested"
    nested.mkdir(mode=0o700)
    assert refusal(eval_custody.append_access_event, nested / "access_log.jsonl", event()) == "repository_output"
    assert refusal(eval_custody.write_sealed_manifest, nested / "sealed.json", manifest()) == "repository_output"
    assert list(nested.iterdir()) == []


@pytest.mark.parametrize("name", ["access_log.jsonl", "sealed.json", eval_custody.LOCK_NAME])
def test_symlinked_files_are_refused(root, tmp_path, name):
    """Defect: a write that follows a planted symlink out of the custody directory."""
    victim = tmp_path / "victim"
    victim.write_bytes(b"")
    victim.chmod(0o600)
    (root / name).symlink_to(victim)
    if name != "sealed.json":
        refusal(eval_custody.append_access_event, root / "access_log.jsonl", event())
    if name != "access_log.jsonl":
        refusal(eval_custody.write_sealed_manifest, root / "sealed.json", manifest())
    assert victim.read_bytes() == b""


def test_symlinked_or_shared_or_missing_directory_is_refused(root, tmp_path):
    """Defect: a custody root other users can read, or one that is not where it claims to be."""
    link = tmp_path / "link"
    link.symlink_to(root)
    assert refusal(eval_custody.append_access_event, link / "access_log.jsonl", event()) == "symlink_output"
    assert refusal(eval_custody.append_access_event, tmp_path / "typo" / "a.jsonl", event()) == "custody_root_missing"
    root.chmod(0o750)
    assert refusal(eval_custody.append_access_event, root / "access_log.jsonl", event()) == "output_mode"


def test_readable_log_file_is_refused(root):
    """Defect: appending to a log that other users can read."""
    log = root / "access_log.jsonl"
    log.touch()
    log.chmod(0o644)
    assert refusal(eval_custody.append_access_event, log, event()) == "output_file_mode"


def test_writes_happen_while_the_exclusive_lock_is_held(writer, root, monkeypatch):
    """Defect: a ledger write outside the critical section."""
    held = []
    real_fsync = os.fsync

    def probe(fd):
        with (root / eval_custody.LOCK_NAME).open("rb") as other:
            try:
                fcntl.flock(other, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                held.append(True)
            else:
                held.append(False)
        real_fsync(fd)

    monkeypatch.setattr(os, "fsync", probe)
    writer()
    assert held and all(held)


WORKER = """
import sys
from pathlib import Path
from scripts.projects.open_model_data import eval_custody
from scripts.projects.open_model_data.review_build import output
output.filesystem = lambda path: "ext4"
log, worker, events = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
print("ready", flush=True)
for number in range(events):
    eval_custody.append_access_event(log, {
        "actor": "steward", "task_id": worker, "operation": "read",
        "item_counts": {"event": number}, "digests": {"c1_final": "a" * 64},
    })
"""


@pytest.fixture
def held_lock(root) -> Iterator[int]:
    fd = os.open(root / eval_custody.LOCK_NAME, os.O_RDWR | os.O_CREAT, 0o600)
    fcntl.flock(fd, fcntl.LOCK_EX)
    yield fd
    os.close(fd)


def test_concurrent_processes_lose_nothing_and_are_never_refused(root, held_lock):
    """Defect: ``custody_busy`` refusals, or lost or interleaved lines, under contention.

    The test holds the lock until every worker is up, so all of them contend at once.
    """
    log = root / "access_log.jsonl"
    command = [sys.executable, "-c", WORKER, str(log)]
    workers = [
        subprocess.Popen(
            [*command, f"worker-{number}", str(EVENTS_PER_WORKER)],
            cwd=REPO_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for number in range(WORKERS)
    ]
    try:
        for worker in workers:
            assert worker.stdout is not None
            assert worker.stdout.readline() == "ready\n"
        fcntl.flock(held_lock, fcntl.LOCK_UN)
        results = [(*worker.communicate(timeout=60), worker.returncode) for worker in workers]
    finally:
        for worker in workers:
            worker.kill()
            worker.wait()
    assert results == [("", "", 0)] * WORKERS

    assert eval_custody.verify_access_log(log)["events"] == WORKERS * EVENTS_PER_WORKER
    rows = [json.loads(line) for line in log.read_bytes().splitlines()]
    assert sorted((row["task_id"], row["item_counts"]["event"]) for row in rows) == [
        (f"worker-{worker}", number) for worker in range(WORKERS) for number in range(EVENTS_PER_WORKER)
    ]


@pytest.mark.parametrize("failure", ["short-write", "fsync"])
def test_failed_append_leaves_the_log_as_it_was(root, monkeypatch, failure):
    """Defect: a full disk leaves a torn line, or an event that was reported as failed."""
    log = root / "access_log.jsonl"
    eval_custody.append_access_event(log, event())
    before = log.read_bytes()
    real_write, real_fsync, calls = os.write, os.fsync, []

    def fail_once(fd):
        calls.append(fd)
        if len(calls) == 1:
            raise OSError(errno.ENOSPC, "full")
        real_fsync(fd)

    with monkeypatch.context() as patch:
        if failure == "short-write":
            patch.setattr(os, "write", lambda fd, data: real_write(fd, data[:20]))
        else:
            patch.setattr(os, "fsync", fail_once)
        refusal(eval_custody.append_access_event, log, event())
    assert log.read_bytes() == before
    eval_custody.append_access_event(log, event())
    assert eval_custody.verify_access_log(log)["events"] == 2


def test_append_after_a_torn_line_is_refused(root):
    """Defect: an append that merges a new event into a line cut off by a crash."""
    log = root / "access_log.jsonl"
    eval_custody.append_access_event(log, event())
    torn = log.read_bytes()[:-5]
    log.write_bytes(torn)
    assert refusal(eval_custody.append_access_event, log, event()) == "access_log_torn"
    assert log.read_bytes() == torn


def _without(row: dict[str, Any], key: str) -> dict[str, Any]:
    return {name: value for name, value in row.items() if name != key}


@pytest.mark.parametrize(
    ("damage", "code"),
    [
        (lambda row: eval_custody.canonical({**row, "text": "речення"}), "raw_text_field"),
        (lambda row: eval_custody.canonical(_without(row, "actor")), "schema_invalid"),
        (lambda row: eval_custody.canonical({**row, "timestamp_utc": "2027-01-02 10:00"}), "schema_invalid"),
        (lambda row: json.dumps(row).encode(), "not_canonical"),
        (lambda row: b"", "not_canonical"),
        (lambda row: b"{", "not_canonical"),
        (lambda row: None, "duplicate_event"),
    ],
    ids=["raw-text", "missing-key", "timestamp", "non-canonical", "blank", "truncated", "duplicate"],
)
def test_verification_names_the_first_bad_line(root, damage, code):
    """Defect: a log verifier that accepts damaged, text-bearing or repeated events."""
    log = root / "access_log.jsonl"
    eval_custody.append_access_event(log, event())
    first = log.read_bytes()
    bad = damage(json.loads(first))
    log.write_bytes(first + (first if bad is None else bad + b"\n"))
    with pytest.raises(CustodyError) as caught:
        eval_custody.verify_access_log(log)
    assert (caught.value.code, caught.value.line) == (code, 2)


def test_empty_log_does_not_verify(root):
    """Defect: a wiped log that passes because it has no bad line."""
    log = root / "access_log.jsonl"
    log.touch(mode=0o600)
    assert refusal(eval_custody.verify_access_log, log) == "access_log_empty"


def test_manifest_round_trip_and_interrupted_replacement(root, monkeypatch):
    """Defect: a manifest whose digest differs on re-read, or that a failed rewrite damages."""
    path = root / "sealed.json"
    sealed = eval_custody.write_sealed_manifest(path, manifest())
    read = eval_custody.verify_sealed_manifest(path)
    assert read["manifest_sha256"] == sealed["manifest_sha256"]
    assert manifest().items() <= read["manifest"].items()

    def interrupted(*args, **kwargs):
        raise OSError(errno.EIO, "interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", interrupted)
        refusal(eval_custody.write_sealed_manifest, path, manifest(digests={"c1_final": "b" * 64}))
    assert eval_custody.verify_sealed_manifest(path) == read
    assert sorted(entry.name for entry in root.iterdir()) == [eval_custody.LOCK_NAME, "sealed.json"]


def test_manifest_cannot_replace_the_log_and_needs_a_count_per_digest(root):
    """Defect: a seal that overwrites the access log, or names an artifact without its size."""
    log = root / "access_log.jsonl"
    eval_custody.append_access_event(log, event())
    before = log.read_bytes()
    assert refusal(eval_custody.write_sealed_manifest, log, manifest()) == "target_name"
    assert log.read_bytes() == before
    uncounted = manifest(item_counts={})
    assert refusal(eval_custody.write_sealed_manifest, root / "sealed.json", uncounted) == "manifest_counts_mismatch"
