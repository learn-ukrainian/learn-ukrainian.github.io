import copy
import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from scripts.audit import lint_opsec_leaks as opsec_linter
from scripts.audit.lint_opsec_leaks import check_content, current_publication_pr

SEED_PATH = "docs/citation-seeds/example.json"
LAB_ADDRESS = "10." + "23.45.67"
LAB_TEXT = f"start\nservice: {LAB_ADDRESS}\r\nend\n"
LAB_REPO = "example/project"
LAB_PROOF = "scripts/labs/proofs/example.json"
LAB_URI = f"lab-run://51/{LAB_PROOF}/b7s3/stdout"


@pytest.fixture
def lab_seed(monkeypatch, pushed_range):
    """Synthetic lab-pilot archive and GitHub responses, independent of the scanned copy."""
    git, _, _ = pushed_range
    git("remote", "add", "origin", f"https://github.com/{LAB_REPO}.git")

    def build(text=LAB_TEXT, stream="stdout", *, duplicate=False, both_streams=False):
        opsec_linter._hosted_artifact.cache_clear()
        def digest(data):
            return hashlib.sha256(data).hexdigest()

        def output(value):
            return {"text": value, "sha256": digest(value.encode())}

        observation = {"command": "example", "exit_status": 0, "stdout": output(""), "stderr": output("")}
        observation[stream] = output(text)
        if both_streams:
            observation["stderr"] = output(text)
        row = json.dumps(observation).encode()
        workflow = ".github/workflows/lab-pilot.yml"
        index = {
            "schema": "kubedojo.lab_run.v1", "repository": LAB_REPO, "run_id": 41,
            "workflow_path": workflow, "run_attempt": 2, "job_id": 31,
            "proof": LAB_PROOF, "statements": {"b7s3": digest(row)},
        }
        index_bytes = json.dumps(index).encode()
        manifest = f"{digest(index_bytes)}  example/index.json\n"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("manifest.sha256", manifest)
            archive.writestr("example/index.json", index_bytes)
            archive.writestr("example/b7s3.json", row)
            if duplicate:
                with pytest.warns(UserWarning, match="Duplicate name"):
                    archive.writestr("example/b7s3.json", row)
        raw = buf.getvalue()
        archive_digest = f"sha256:{digest(raw)}"
        uri = LAB_URI.removesuffix("stdout") + stream
        seed = {
            "schema_version": 2,
            "lab_runs": {"51": {"archive_digest": archive_digest, "manifest": manifest, "proofs": {LAB_PROOF: index}}},
            "sources": {uri: {
                "retrieval_uri": uri,
                "lab_run": {"artifact_id": 51, "proof": LAB_PROOF, "statement": "b7s3", "scope": stream},
                "observation": observation,
            }},
        }
        repo = {"id": 21, "full_name": LAB_REPO, "private": False, "visibility": "public", "default_branch": "main"}
        responses = {
            "": repo,
            "/actions/artifacts/51": {
                "id": 51, "name": f"lab-run-v1-2-31-{digest(manifest.encode())}",
                "expired": False, "size_in_bytes": len(raw), "digest": archive_digest,
                "workflow_run": {"id": 41, "repository_id": 21, "head_repository_id": 21, "head_branch": "main"},
            },
            "/actions/runs/41/attempts/2": {
                "id": 41, "path": workflow, "conclusion": "success", "run_attempt": 2,
                "repository": repo.copy(), "head_repository": repo.copy(), "event": "push", "head_branch": "main",
            },
            "/actions/jobs/31": {
                "id": 31, "run_id": 41, "run_attempt": 2, "conclusion": "success",
                "runner_group_id": 0, "runner_group_name": "GitHub Actions",
            },
            "/actions/artifacts/51/zip": raw,
        }

        def fetch(endpoint):
            assert endpoint.startswith(f"repos/{LAB_REPO}")
            result = responses[endpoint.removeprefix(f"repos/{LAB_REPO}")]
            if isinstance(result, Exception):
                raise result
            return result if isinstance(result, bytes) else json.dumps(result).encode()

        monkeypatch.setattr(opsec_linter, "_lab_api", fetch)
        return seed, responses

    yield build
    opsec_linter._hosted_artifact.cache_clear()


def test_one_download_for_repeated_artifact_still_checks_each_stream(lab_seed, monkeypatch):
    seed, _ = lab_seed(both_streams=True)
    other = LAB_URI.replace("stdout", "stderr")
    source = seed["sources"][other] = copy.deepcopy(seed["sources"][LAB_URI])
    source["retrieval_uri"] = other
    source["lab_run"]["scope"] = "stderr"
    fetch = opsec_linter._lab_api
    requests = []

    def counted(endpoint):
        requests.append(endpoint)
        return fetch(endpoint)

    monkeypatch.setattr(opsec_linter, "_lab_api", counted)
    # Each source names one stream. The other stream in each observation remains refused.
    findings = check_content(json.dumps(seed), SEED_PATH)
    assert [r for _, _, r in findings] == ["RFC 1918 Private IPv4 address (invalid stream reference)"] * 2
    source["observation"]["stderr"]["text"] += "changed"
    assert any("stream bytes differ" in r for _, _, r in check_content(json.dumps(seed), SEED_PATH))
    assert requests.count(f"repos/{LAB_REPO}/actions/artifacts/51/zip") == 1
    assert len(requests) == len(set(requests))


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_identical_hosted_stream_passes_commit_range(lab_seed, pushed_range, stream):
    seed, _ = lab_seed(stream=stream)
    git, path, base = pushed_range
    target = path.parents[1] / SEED_PATH
    target.parent.mkdir()
    target.write_text(json.dumps(seed, indent=2))
    git("add", SEED_PATH)
    git("commit", "-m", "record lab")
    assert opsec_linter.main(["--commit-range", f"{base}..HEAD"]) == 0


@pytest.mark.parametrize(("altered", "reason"), [
    pytest.param(LAB_TEXT.replace("start", "other"), "stream bytes differ", id="altered-stream"),
    pytest.param(LAB_TEXT.rstrip(), "stream bytes differ", id="partial-prefix"),
    pytest.param(LAB_TEXT.removeprefix("start"), "stream bytes differ", id="partial-suffix"),
    pytest.param(LAB_TEXT + "more", "stream bytes differ", id="partial-extra-output"),
    pytest.param(LAB_TEXT.replace("\r\n", "\n"), "stream bytes differ", id="newline-normalization"),
])
def test_refuse_altered_or_partial_stream_even_with_updated_local_hash(lab_seed, altered, reason):
    seed, _ = lab_seed()
    out = seed["sources"][LAB_URI]["observation"]["stdout"]
    out.update(text=altered, sha256=hashlib.sha256(altered.encode()).hexdigest())
    assert check_content(json.dumps(seed), SEED_PATH) == [
        (1, LAB_ADDRESS, f"RFC 1918 Private IPv4 address ({reason})")
    ]


def test_refuse_address_outside_stream_even_when_identical_on_same_line(lab_seed):
    seed, _ = lab_seed()
    seed["sources"]["copied"] = {"text": LAB_TEXT}
    seed["notes"] = [LAB_ADDRESS, {"text": LAB_TEXT}]
    assert check_content(json.dumps(seed), SEED_PATH) == [
        (1, LAB_ADDRESS, "RFC 1918 Private IPv4 address (outside recorded stream)")
    ] * 3


def test_refuse_valid_record_copied_to_another_checkout(lab_seed, pushed_range):
    seed, _ = lab_seed()
    git, _, _ = pushed_range
    git("remote", "set-url", "origin", "git@github.com:example/different.git")
    assert check_content(json.dumps(seed), SEED_PATH) == [
        (1, LAB_ADDRESS, "RFC 1918 Private IPv4 address (another repository)")
    ]


@pytest.mark.parametrize(("field", "reason"), [
    ("statement", "invalid stream reference"),
    ("manifest", "invalid lab manifest"),
    ("run_id", "invalid lab statement"),
    ("command", "observation differs"),
])
def test_refuse_stream_rebound_to_different_evidence(lab_seed, field, reason):
    seed, _ = lab_seed()
    source = seed["sources"][LAB_URI]
    run = seed["lab_runs"]["51"]
    if field == "statement":
        source["lab_run"][field] = "b1s2"
    elif field == "manifest":
        run[field] = ""
    elif field == "run_id":
        run["proofs"][LAB_PROOF][field] = 42
    else:
        source["observation"][field] = "another command"
    assert check_content(json.dumps(seed), SEED_PATH) == [
        (1, LAB_ADDRESS, f"RFC 1918 Private IPv4 address ({reason})")
    ]


@pytest.mark.parametrize(("endpoint", "replacement", "reason"), [
    pytest.param("", {"private": True}, "repository is not public", id="private-repository"),
    pytest.param("", {"visibility": "internal"}, "repository is not public", id="internal-repository"),
    pytest.param("/actions/runs/41/attempts/2", {"repository": {"id": 22}},
                 "run from another or private repository", id="other-repository"),
    pytest.param("/actions/runs/41/attempts/2", {"head_repository": {"id": 22}},
                 "run from another or private repository", id="fork"),
    pytest.param("/actions/runs/41/attempts/2", {"head_branch": "topic"},
                 "untrusted lab workflow ref or event", id="branch-run"),
    pytest.param("/actions/runs/41/attempts/2", {"event": "workflow_dispatch"},
                 "untrusted lab workflow ref or event", id="manual-run"),
    pytest.param("/actions/jobs/31", {"runner_group_id": 4}, "unverified hosted lab job", id="self-hosted"),
    pytest.param("/actions/jobs/31", {"run_id": 42}, "unverified hosted lab job", id="other-run"),
    pytest.param("/actions/artifacts/51", {"expired": True}, "expired artifact", id="expired-artifact"),
    pytest.param("/actions/artifacts/51", {"id": 52}, "wrong artifact", id="wrong-artifact"),
    pytest.param("/actions/artifacts/51", subprocess.CalledProcessError(1, ["gh"]),
                 "artifact missing or unavailable", id="missing-artifact"),
    pytest.param("/actions/artifacts/51/zip", subprocess.TimeoutExpired(["gh"], 15),
                 "hosted proof unavailable", id="network-timeout"),
    pytest.param("/actions/artifacts/51/zip", b"truncated", "artifact digest mismatch", id="bad-download"),
    pytest.param("/actions/jobs/31", b"{}", "invalid hosted proof", id="missing-job-data"),
])
def test_refuse_unproven_lab_artifact(lab_seed, endpoint, replacement, reason):
    seed, responses = lab_seed()
    if isinstance(replacement, dict):
        responses[endpoint].update(replacement)
    else:
        responses[endpoint] = replacement
    assert check_content(json.dumps(seed), SEED_PATH) == [
        (1, LAB_ADDRESS, f"RFC 1918 Private IPv4 address ({reason})")
    ]


def test_refuse_duplicate_archive_member_and_ambiguous_json(lab_seed):
    seed, _ = lab_seed(duplicate=True)
    assert "ambiguous archive" in check_content(json.dumps(seed), SEED_PATH)[0][2]
    seed, _ = lab_seed()
    ambiguous = '{"sources": {}, ' + json.dumps(seed)[1:]
    assert check_content(ambiguous, SEED_PATH) == [(1, LAB_ADDRESS, "RFC 1918 Private IPv4 address")]


def test_verified_stream_still_scans_other_rules_and_unrelated_paths(lab_seed):
    raw = "44." + "45.46.47"
    seed, _ = lab_seed(LAB_TEXT + "address: " + raw + " passwordless " + "SSH")
    content = json.dumps(seed)
    assert [r for _, _, r in check_content(content, SEED_PATH)] == [
        "Raw IPv4 address", "Raw SSH auth method disclosure",
    ]
    assert len(check_content(content, "docs/runbooks/publication.txt")) == 3


def test_invalid_utf8_cannot_disappear_before_proof(lab_seed, pushed_range):
    seed, _ = lab_seed()
    git, path, base = pushed_range
    target = path.parents[1] / SEED_PATH
    target.parent.mkdir()
    target.write_bytes(json.dumps(seed).encode().replace(b"start", b"st\xffart"))
    git("add", SEED_PATH)
    git("commit", "-m", "malformed stream")
    assert opsec_linter.main(["--commit-range", f"{base}..HEAD"]) == 1


@pytest.fixture
def pushed_range(monkeypatch, tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True, timeout=30).strip()

    git("init", "--initial-branch=main")
    git("config", "user.email", "ci@example.invalid")
    git("config", "user.name", "ci")
    path = tmp_path / "docs/push-scan.md"
    path.parent.mkdir()
    path.write_text("clean base\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD")
    monkeypatch.setattr(opsec_linter, "REPO_ROOT", tmp_path)
    return git, path, base


@pytest.mark.parametrize("ending", ["reverted", "deleted"])
def test_push_range_refuses_sensitive_value_removed_before_head(pushed_range, monkeypatch, capsys, ending):
    git, path, base = pushed_range
    marker = "-----BEGIN " + "PRIVATE KEY-----"
    path.write_text(marker + "\n", encoding="utf-8")
    git("commit", "-am", "introduce synthetic sentinel")
    if ending == "deleted":
        path.unlink()
    else:
        path.write_text("clean base\n", encoding="utf-8")
    git("commit", "-am", "remove synthetic sentinel")
    monkeypatch.setenv("PRE_COMMIT_FROM_REF", base)
    monkeypatch.setenv("PRE_COMMIT_TO_REF", git("rev-parse", "HEAD"))

    assert opsec_linter.main([]) == 1
    output = capsys.readouterr()
    assert marker not in output.out + output.err
    assert "Private Key Header" in output.out


def test_clean_multi_commit_push_range_passes(pushed_range, monkeypatch):
    git, path, base = pushed_range
    for content in ("first clean version\n", "clean base\n"):
        path.write_text(content, encoding="utf-8")
        git("commit", "-am", "clean change")
    monkeypatch.setenv("PRE_COMMIT_FROM_REF", base)
    monkeypatch.setenv("PRE_COMMIT_TO_REF", git("rev-parse", "HEAD"))

    assert opsec_linter.main([]) == 0


def test_commit_range_fails_closed_when_selected_blob_is_unreadable(pushed_range, monkeypatch, capsys):
    git, path, base = pushed_range
    path.write_text("clean change\n", encoding="utf-8")
    git("commit", "-am", "change")
    monkeypatch.setattr(opsec_linter, "get_git_content", lambda path, rev: None)

    assert opsec_linter.main(["--commit-range", f"{base}..HEAD"]) == 1
    assert "unreadable selected blob" in capsys.readouterr().err


def test_commit_range_named_staged_reads_committed_blobs(pushed_range):
    git, path, base = pushed_range
    path.write_text("-----BEGIN " + "PRIVATE KEY-----\n", encoding="utf-8")
    git("commit", "-am", "introduce synthetic sentinel")
    git("branch", "staged-publication")
    path.write_text("clean base\n", encoding="utf-8")
    git("add", str(path.relative_to(path.parents[1])))

    assert opsec_linter.main(["--commit-range", f"{base}..staged-publication"]) == 1


@pytest.fixture
def publication(pushed_range, monkeypatch, tmp_path):
    git, _path, base = pushed_range
    git("commit", "--allow-empty", "-m", "clean publication")
    pr = {"number": 1, "title": "clean title", "body": None,
          "head": {"ref": "topic", "sha": git("rev-parse", "HEAD")}, "base": {"sha": base}}
    live = copy.deepcopy(pr)
    monkeypatch.setattr(opsec_linter, "current_publication_pr", lambda repo, number: live)
    event_file = tmp_path / "event.json"

    def run(payload, event="pull_request"):
        event_file.write_text(json.dumps(payload))
        monkeypatch.setenv("GITHUB_EVENT_NAME", event)
        return opsec_linter.main(["--event-file", str(event_file)])

    payload = {"repository": {"full_name": "example/project"}, "action": "edited", "pull_request": pr}
    return run, payload, live, git


@pytest.mark.parametrize("field", ["title", "body", "branch", "commit"])
@pytest.mark.parametrize("source", ["event", "live"])
def test_publication_scans_every_pr_field_without_erasing_event_evidence(publication, capsys, field, source):
    run, payload, live, git = publication
    assert run(payload) == 0
    marker = "10." + "23.45.67"
    pr = payload["pull_request"] if source == "event" else live
    if field == "branch":
        pr["head"]["ref"] = marker
    elif field == "commit":
        git("commit", "--allow-empty", "-m", "ordinary subject", "-m", marker)
        pr["head"]["sha"] = git("rev-parse", "HEAD")
    else:
        pr[field] = marker
    assert run(payload) == 1
    output = capsys.readouterr()
    assert marker not in output.out + output.err
    assert f"publication: {field} " in output.out


@pytest.mark.parametrize("field", ["title", "body", "head", "base"])
def test_incomplete_live_enrichment_fails_closed(publication, capsys, field):
    run, payload, live, _git = publication
    del live[field]
    assert run(payload) == 1
    assert capsys.readouterr().err == f"OPSEC publication: required input unavailable or invalid: live PR fetch (KeyError: {field!r})\n"


@pytest.mark.parametrize("stage", [
    "event parse", "live PR fetch", "git verify base", "git verify head",
    "git fetch base", "git fetch head", "commit-message read", "queue-chain read",
])
def test_publication_input_failure_names_stage_without_disclosing_content(publication, monkeypatch, capsys, stage):
    """Opaque input failures must identify their stage and still block publication."""
    run, payload, _live, _git = publication
    private = "synthetic-private-field-content"
    monkeypatch.setenv("PUBLICATION_TEST_SECRET", private)
    error = OSError(private)
    if stage.startswith("git fetch"):
        error = subprocess.CalledProcessError(1, [private], output=private, stderr=private)
    elif stage == "commit-message read":
        error = subprocess.TimeoutExpired([private], 30, output=private, stderr=private)
    elif stage == "live PR fetch":
        error = RuntimeError(private)

    def fail(*args, **kwargs):
        raise error

    event = "pull_request"
    if stage == "event parse":
        monkeypatch.setattr(Path, "read_text", fail)
    elif stage == "live PR fetch":
        monkeypatch.setattr(opsec_linter, "current_publication_pr", fail)
    else:
        real_git = opsec_linter.publication_git
        pr = payload["pull_request"]
        target = pr["base" if stage.endswith("base") else "head"]["sha"]
        verifications = 0

        def git(*args):
            nonlocal verifications
            if args == ("cat-file", "-e", f"{target}^{{commit}}"):
                verifications += 1
                if stage.startswith("git verify"):
                    raise error
                if stage.startswith("git fetch") and verifications == 2:
                    raise subprocess.CalledProcessError(1, [private])
            if ((stage.startswith("git fetch") and args[0] == "fetch")
                    or (stage == "commit-message read" and args[0] == "log")
                    or (stage == "queue-chain read" and args[0] == "rev-list")):
                raise error
            return real_git(*args)

        monkeypatch.setattr(opsec_linter, "publication_git", git)
        if stage == "queue-chain read":
            event = "merge_group"
            payload = {"repository": payload["repository"], "action": "checks_requested",
                       "merge_group": {"base_sha": pr["base"]["sha"], "head_sha": pr["head"]["sha"],
                                       "head_ref": "refs/heads/gh-readonly-queue/main/pr-1-" + "a" * 40}}

    assert run(payload, event) == 1
    output = capsys.readouterr()
    assert output.out == ""
    detail = ": [REDACTED_SECRET]" if stage == "live PR fetch" else ""
    assert output.err == f"OPSEC publication: required input unavailable or invalid: {stage} ({type(error).__name__}{detail})\n"
    assert private not in output.out + output.err


@pytest.mark.parametrize("event,payload", [("unknown", {}), ("push", {}), ("pull_request", []),
                                         ("pull_request", {}), ("merge_group", {})])
def test_unrecognized_or_incomplete_publication_events_never_pass(publication, event, payload):
    run, *_ = publication
    assert run(payload, event) == 1


@pytest.mark.parametrize("invalid", [False, True])
def test_push_scans_complete_git_history_instead_of_truncated_payload(publication, capsys, invalid):
    run, payload, _live, git = publication
    marker = "-----BEGIN " + "PRIVATE KEY-----"
    git("commit", "--allow-empty", "-m", "first subject", "-m", marker)
    git("commit", "--allow-empty", "-m", "clean tip")
    push = {"ref": "refs/heads/topic", "before": payload["pull_request"]["base"]["sha"],
            "after": git("rev-parse", "HEAD"), "commits": [{"message": "clean tip"}]}
    if invalid:
        push["before"] = "f" * 40
    assert run(push, "push") == 1
    output = capsys.readouterr()
    assert marker not in output.out + output.err
    assert ("required input" in output.err) if invalid else ("publication: commit " in output.out)


def test_new_branch_scans_complete_delta_and_shallow_history_is_rejected(publication):
    run, payload, _live, git = publication
    git("update-ref", "refs/remotes/origin/main", payload["pull_request"]["base"]["sha"])
    push = {"ref": "refs/heads/topic", "before": "0" * 40, "after": git("rev-parse", "HEAD"),
            "repository": {"default_branch": "main"}}
    assert run(push, "push") == 0
    git_dir = Path(git("rev-parse", "--absolute-git-dir"))
    (git_dir / "shallow").write_text(push["after"] + "\n")
    assert run(push, "push") == 1


@pytest.mark.parametrize("planted", [False, True])
def test_force_push_with_missing_before_scans_merge_base_to_after(publication, capsys, planted):
    run, payload, _live, git = publication
    marker = "10." + "23.45.67"
    git("update-ref", "refs/remotes/origin/main", payload["pull_request"]["base"]["sha"])
    git("commit", "--allow-empty", "-m", "subject", "-m", marker if planted else "clean body")
    git("commit", "--allow-empty", "-m", "clean tip")
    push = {"ref": "refs/heads/topic", "before": "c" * 40, "after": git("rev-parse", "HEAD"),
            "repository": {"default_branch": "main"}}
    assert run(push, "push") == int(planted)
    output = capsys.readouterr()
    assert marker not in output.out + output.err
    assert ("publication: commit " in output.out) is planted


@pytest.mark.parametrize("kind", ["topic", "initial", "unresolved"])
def test_new_push_never_omits_earlier_commit_messages(publication, capsys, kind):
    run, payload, _live, git = publication
    marker = "10." + "23.45.67"
    git("update-ref", "refs/remotes/origin/main", payload["pull_request"]["base"]["sha"])
    git("commit", "--allow-empty", "-m", "subject", "-m", marker)
    git("commit", "--allow-empty", "-m", "clean tip")
    if kind == "unresolved":
        git("update-ref", "-d", "refs/remotes/origin/main")
    push = {"ref": "refs/heads/main" if kind == "initial" else "refs/heads/topic", "before": "0" * 40,
            "after": git("rev-parse", "HEAD"), "repository": {"default_branch": "main"}, "commits": []}
    assert run(push, "push") == 1
    output = capsys.readouterr()
    assert marker not in output.out + output.err
    assert ("required input" in output.err) if kind == "unresolved" else ("publication: commit " in output.out)


def test_direct_push_branch_is_scanned_even_when_commit_payload_is_empty(publication, capsys):
    run, payload, _live, git = publication
    marker = "10." + "23.45.67"
    push = {"ref": "refs/heads/" + marker, "before": payload["pull_request"]["base"]["sha"],
            "after": git("rev-parse", "HEAD"), "commits": []}
    assert run(push, "push") == 1
    output = capsys.readouterr()
    assert "publication: branch " in output.out
    assert marker not in output.out + output.err


@pytest.mark.parametrize("member,field", [(1, "title"), (1, "body"), (2, "branch"), (2, "commit"), (1, "clean")])
def test_queue_scans_each_members_current_fields_and_original_commit_bodies(publication, monkeypatch, capsys, member, field):
    run, payload, live, git = publication
    marker = "10." + "23.45.67"
    prs = {1: copy.deepcopy(live), 2: copy.deepcopy(live)}
    queue_base = queue_head = payload["pull_request"]["head"]["sha"]
    for number in (1, 2):
        git("commit", "--allow-empty", "-m", f"member (#{number})", "-m", marker if (number, field) == (member, "commit") else "clean body")
        prs[number]["number"] = number
        prs[number]["head"]["sha"] = git("rev-parse", "HEAD")
        queue_head = git("commit-tree", "HEAD^{tree}", "-p", queue_head, "-m", f"member (#{number})")
    if field == "branch":
        prs[member]["head"]["ref"] = marker
    elif field not in {"commit", "clean"}:
        prs[member][field] = marker
    monkeypatch.setattr(opsec_linter, "current_publication_pr", lambda repo, number: prs[number])
    group = {"base_sha": queue_base, "head_sha": queue_head,
             "head_ref": "refs/heads/gh-readonly-queue/main/pr-2-" + "a" * 40}
    assert run({"repository": payload["repository"], "action": "checks_requested", "merge_group": group}, "merge_group") == (0 if field == "clean" else 1)
    output = capsys.readouterr()
    assert marker not in output.out + output.err
    if field != "clean":
        assert f"publication: {field} " in output.out


def test_direct_script_publication_mode_needs_no_site_packages(tmp_path):
    script = Path(opsec_linter.__file__).resolve()
    event = tmp_path / "event.json"
    event.write_text("{}")
    result = subprocess.run([sys.executable, "-S", str(script), "--event-file", str(event)],
                            env={**os.environ, "GITHUB_EVENT_NAME": "unsupported"},
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    assert result.stderr == "OPSEC publication: required input unavailable or invalid: event parse (ValueError)\n"
    # Exercise the live-metadata import closure too, without network; it imports the installed release.
    code = """
import runpy, sys
from types import SimpleNamespace
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).parents[2]))
from lu_machinery.common import github_client
github_client.run = lambda *a, **kw: SimpleNamespace(returncode=0, stdout='{}')
module = runpy.run_path(sys.argv[1])
try:
    module['current_publication_pr']('example/project', 1)
except ValueError:
    raise SystemExit(0)
raise SystemExit(1)
"""
    result = subprocess.run([sys.executable, "-c", code, str(script)],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0
    assert result.stderr == ""



def test_f002_pkcs8_unqualified_private_key_detected():
    begin = "-----BEGIN " + "PRIVATE KEY-----"
    content = f"Some header\n{begin}\nMIIEvgIBADANBgkqhkiG9w0BAQEFAASCBKgwggSkAgEAAoIBAQC...\n-----END PRIVATE KEY-----"
    findings = check_content(content, "test.pem")
    assert len(findings) > 0
    assert any("Private Key Header" in desc for _, _, desc in findings)


def test_f003_public_ip_detected_and_version_strings_allowed():
    dummy_ip = f"{185}.{220}.{101}.{5}"
    content = f"Server IP is {dummy_ip}\nVersion string 1.2.3 is safe."
    findings = check_content(content, "config.py")
    assert len(findings) == 1
    assert findings[0][1] == dummy_ip
    assert "IPv4 address" in findings[0][2]


def test_passwordless_ssh_detected():
    phrase = "passwordless" + " " + "SSH"
    content = f"Do not use {phrase} in production environments."
    findings = check_content(content, "docs/infra.md")
    assert len(findings) == 1
    assert "Raw SSH auth method disclosure" in findings[0][2]


def test_linter_scans_itself_without_blanket_exemption():
    dummy_ip = f"{185}.{220}.{101}.{5}"
    content = f"dummy = '{dummy_ip}'"
    findings = check_content(content, "scripts/audit/lint_opsec_leaks.py")
    assert len(findings) == 1
    assert findings[0][1] == dummy_ip


def test_public_ip_flagged_even_with_low_octet_numbers_unless_heading():
    ip_like = f"{185}.{220}.{101}.{5}"
    content_prose = f"The primary node is located at {ip_like} in cluster."
    findings_prose = check_content(content_prose, "doc.py")
    assert len(findings_prose) == 1

    content_heading = "### 4.1.3.1 Section Heading"
    findings_heading = check_content(content_heading, "doc.py")
    assert len(findings_heading) == 0


def test_scrubbed_personal_identifier_is_blocked_in_public_content():
    findings = check_content(
        "export const source = 'Alona';\nconst sourceUk = 'АЛЬОНА';",
        "site/src/components/LexiconPractice.tsx",
    )

    assert findings == [
        (1, "alona", "Scrubbed personal identifier"),
        (2, "альона", "Scrubbed personal identifier"),
    ]


def test_scrubbed_personal_identifier_is_not_checked_in_private_code_or_as_substring():
    code_findings = check_content("owner = 'Alona'", "scripts/private_import.py")
    substring_findings = check_content("value = 'malonated'", "docs/safety.md")

    assert code_findings == []
    assert substring_findings == []


def test_scrubbed_personal_identifier_matches_ukrainian_declensions_and_latin_stem():
    forms = ("Альона", "Альони", "Альоні", "Альону", "Альоною", "Альоно", "Alona")

    findings = check_content("\n".join(forms), "site/src/pages/index.astro")

    assert findings == [
        (1, "альона", "Scrubbed personal identifier"),
        (2, "альона", "Scrubbed personal identifier"),
        (3, "альона", "Scrubbed personal identifier"),
        (4, "альона", "Scrubbed personal identifier"),
        (5, "альона", "Scrubbed personal identifier"),
        (6, "альона", "Scrubbed personal identifier"),
        (7, "alona", "Scrubbed personal identifier"),
    ]


def test_scrubbed_personal_identifier_stem_does_not_match_embedded_words():
    findings = check_content(
        "value = 'malonated'; noun = 'батальона'",
        "docs/safety.md",
    )

    assert findings == []


def test_scrubbed_personal_identifier_scans_site_source_and_public_assets():
    source_findings = check_content("const owner = 'Alona'", "site/src/lib/owner.ts")
    asset_findings = check_content("Альони", "site/public/lexicon/owner.json")

    assert source_findings == [(1, "alona", "Scrubbed personal identifier")]
    assert asset_findings == [(1, "альона", "Scrubbed personal identifier")]


def test_public_identifier_pr_mode_scans_only_changed_public_paths(monkeypatch):
    changed_public_path = "site/src/data/changed.json"
    unchanged_public_path = "docs/unchanged.md"
    scanned_paths: list[str] = []

    monkeypatch.setattr(
        opsec_linter,
        "get_files_to_check",
        lambda diff_range, **kwargs: ([changed_public_path, "scripts/private_import.py"], "git diff", "pr-head"),
    )

    def get_content(path: str, rev: str) -> str:
        scanned_paths.append(path)
        assert rev == "pr-head"
        return "clean content"

    monkeypatch.setattr(opsec_linter, "get_git_content", get_content)

    assert opsec_linter.main(["base...pr-head", "--public-identifiers"]) == 0
    assert scanned_paths == [changed_public_path]
    assert unchanged_public_path not in scanned_paths


def test_public_identifier_pr_mode_rejects_a_leak_in_a_changed_public_path(monkeypatch):
    changed_public_path = "docs/changed.md"
    marker = opsec_linter._SCRUBBED_PERSONAL_IDENTIFIER_TOKENS[0]

    monkeypatch.setattr(
        opsec_linter,
        "get_files_to_check",
        lambda diff_range, **kwargs: ([changed_public_path], "git diff", "pr-head"),
    )
    monkeypatch.setattr(opsec_linter, "get_git_content", lambda path, rev: marker)

    assert opsec_linter.main(["base...pr-head", "--public-identifiers"]) == 1


def test_public_identifier_pr_mode_scans_public_path_with_infrastructure_skip_substring(monkeypatch):
    changed_public_path = "docs/references/external/changed.md"
    marker = opsec_linter._SCRUBBED_PERSONAL_IDENTIFIER_TOKENS[0]
    scanned_paths: list[str] = []

    monkeypatch.setattr(opsec_linter, "run_git_nul_separated", lambda cmd: [changed_public_path])

    def get_content(path: str, rev: str) -> str:
        scanned_paths.append(path)
        assert rev == "pr-head"
        return marker

    monkeypatch.setattr(opsec_linter, "get_git_content", get_content)

    assert opsec_linter.main(["base...pr-head", "--public-identifiers"]) == 1
    assert scanned_paths == [changed_public_path]


def test_infrastructure_path_filter_keeps_its_skip_list():
    skipped_path = "docs/references/external/private.md"

    assert opsec_linter.filter_rel_paths([skipped_path]) == []
    assert opsec_linter.filter_rel_paths(
        [skipped_path], apply_infrastructure_skips=False
    ) == [skipped_path]


def test_public_identifier_full_tree_mode_scans_every_public_path(monkeypatch):
    public_paths = ["site/src/data/a.json", "docs/b.md"]
    scanned_paths: list[str] = []

    monkeypatch.setattr(opsec_linter, "get_public_personal_identifier_paths", lambda revision: public_paths)

    def get_content(path: str, rev: str) -> str:
        scanned_paths.append(path)
        assert rev == "HEAD"
        return "clean content"

    monkeypatch.setattr(opsec_linter, "get_git_content", get_content)

    assert opsec_linter.main(["--public-identifiers"]) == 0
    assert scanned_paths == public_paths


def test_symmetric_diff_uses_its_head_for_blob_reads(monkeypatch):
    monkeypatch.setattr(opsec_linter, "run_git_nul_separated", lambda cmd: ["site/src/data/a.json"])

    paths, mode, revision = opsec_linter.get_files_to_check("base-sha...head-sha")

    assert paths == ["site/src/data/a.json"]
    assert mode == "git diff (base-sha...head-sha)"
    assert revision == "head-sha"


def test_commit_range_mode_keeps_union_of_touched_public_paths(monkeypatch, tmp_path):
    def git(*args: str) -> str:
        return subprocess.check_output(
            ["git", *args], cwd=tmp_path, text=True, timeout=30
        ).strip()

    git("init", "--initial-branch=main")
    git("config", "user.email", "ci@example.com")
    git("config", "user.name", "ci")
    (tmp_path / "README.md").write_text("base\n", encoding="utf-8")
    git("add", "README.md")
    git("commit", "-m", "base")
    base = git("rev-parse", "HEAD")

    public_path = tmp_path / "site/src/data/changed.json"
    public_path.parent.mkdir(parents=True)
    public_path.write_text("Alona\n", encoding="utf-8")
    git("add", str(public_path.relative_to(tmp_path)))
    git("commit", "-m", "introduce public path")

    public_path.write_text("clean\n", encoding="utf-8")
    git("commit", "-am", "revert public identifier")
    head = git("rev-parse", "HEAD")

    monkeypatch.setattr(opsec_linter, "REPO_ROOT", tmp_path)
    # Read real historical blobs: retaining the path union alone is insufficient.
    assert opsec_linter.main(["--commit-range", f"{base}..{head}", "--public-identifiers"]) == 1


def test_private_tracker_citation_detected_in_public_docs():
    sample_text = (
        "Reference issue: private #622\n"
        "Or infra-private #710.\n"
        "Or private issue #800.\n"
        "And Private tracker #5.\n"
        "private_operational_board = #622\n"
        "private operational board #622\n"
        "private board: #622\n"
        "private board (#622)\n"
        "private board [#622](https://github.com)\n"
        "private [#622](https://github.com)\n"
        "private hramatka #451–#458\n"
        "private Hramatka board #349\n"
        "private repo issue #5\n"
        "private hramatka issue #451\n"
    )
    findings = check_content(
        sample_text,
        "docs/runbooks/agent-seat-onboarding.md",
    )
    assert len(findings) == 14
    for _line_idx, _matched, desc in findings:
        assert "Private tracker citation" in desc


def test_private_tracker_citation_false_positives_prevented():
    sample_text = (
        "Documenting private methods in PR #45.\n"
        "Please keep it private per #9425.\n"
        "private quality calibration under #5254\n"
        "public issue #123\n"
        "private function helper_call()\n"
    )
    findings = check_content(
        sample_text,
        "docs/runbooks/agent-seat-onboarding.md",
    )
    assert findings == []


def test_private_tracker_citation_not_flagged_in_private_code_or_tests():
    findings = check_content(
        "Reference issue: private #622\nOr infra-private #710.",
        "tests/test_something.py",
    )
    assert findings == []


def test_live_metadata_failure_keeps_cause_but_redacts_secrets(publication, monkeypatch, capsys):
    """A fetch failure after a short rate-limit hold must still block and redact credentials."""
    from types import SimpleNamespace

    from lu_machinery.common import github_client

    run, payload, _live, _git = publication
    monkeypatch.setattr(opsec_linter, "current_publication_pr", current_publication_pr)
    secret = "synthetic-held-credential"
    monkeypatch.setenv("GH_TOKEN", secret)
    token = "ghp_" + "Ab9" * 12
    query = "unlabelled-query-value"
    header = "unlabelled-header-value"
    diagnostic = (f"request denied token={token}\n"
                  f"https://example.invalid/api?opaque={query}\n"
                  f"Authorization: Bearer {header}\nheld {secret}")
    refusal = github_client.Result(error="github_rate_limited", reset_at=1002, reason="pool_exhausted")
    responses = iter([
        SimpleNamespace(returncode=75, github_result=refusal),
        SimpleNamespace(returncode=1, stdout="", stderr=diagnostic),
    ])
    waits = []
    monkeypatch.setattr(opsec_linter, "time", SimpleNamespace(time=lambda: 1000, sleep=waits.append))
    monkeypatch.setattr(github_client, "run", lambda *a, **kw: next(responses))
    assert run(payload) == 1
    output = capsys.readouterr()
    assert waits == [3]
    assert output.out == "OPSEC publication: retrying live PR fetch after GitHub rate limit\n"
    assert "live PR fetch (ValueError: current publication metadata unavailable (exit 1): request denied" in output.err
    for value in (secret, token, query, header):
        assert value not in output.err
    assert "[REDACTED_SECRET]" in output.err
    assert "[REDACTED_URL]" in output.err
    assert "[REDACTED_HEADER]" in output.err
