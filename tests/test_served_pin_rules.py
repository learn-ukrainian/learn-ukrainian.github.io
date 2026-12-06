"""Main's served-pin rules as main's build, CI check and settle apply them (atlas site split v10 §6).

Each test names the defect class it can catch. The rule tables themselves live in
``scripts/deploy/atlas_settlement.py``; these tests drive U2's wiring: which file a
build reads, which base and record the rule sees, which context CI passes, and
whether an L2 build or settle reaches Atlas at all.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import subprocess
import urllib.parse
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from scripts.deploy import atlas_settlement as settlement
from scripts.deploy import main_atlas_serving as serving
from scripts.deploy import main_pages_settle as settle_mod

PIN = {
    "source_repo": "learn-ukrainian/atlas",
    "source_sha": "1" * 40,
    "asset_id": 4242,
    "asset_sha256": "a" * 64,
    "data_version": "atlas-v1-0123456789abcdef",
    "manifest_sha256": "b" * 64,
}
OTHER_PIN = {**PIN, "asset_id": 4343, "asset_sha256": "e" * 64}
BINDING = {"commit": "9" * 40, "run_id": 7, "run_attempt": 1, "pages_deployment_id": 70}
ADVERTISED = frozenset({"slovo", "mova"})
WHEN = dt.datetime(2026, 12, 1, tzinfo=dt.UTC)


class Forbidden:
    """An API or Atlas client that fails the test on any use."""

    def __getattr__(self, name: str) -> Any:
        raise AssertionError(f"Atlas or the GitHub API was contacted ({name})")


def _served(mode: str, pin: Mapping[str, Any] = PIN, *, atlas: Mapping[str, Any] | None = None) -> bytes:
    doc = {**pin, "mode": mode, "tree_digest": "c" * 64, "atlas": None if atlas is None else dict(atlas)}
    return (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8")


LOCAL = _served("local")
LOCAL_OTHER = _served("local", OTHER_PIN)
REMOTE = _served("remote", atlas=BINDING)


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


class Repo:
    """A throwaway git history of deploy/atlas-site/served-pin.json."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        self._git("init", "-q", "-b", "main")

    def _git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        return result.stdout.strip()

    def commit(self, served: bytes | None, message: str) -> str:
        path = self.root / serving.SERVED_PIN_PATH
        if served is None:
            path.unlink(missing_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(served)
        (self.root / "content.txt").write_text(message, encoding="utf-8")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", message)
        return self._git("rev-parse", "HEAD")


def _record(
    sha: str,
    mode: str,
    served: bytes | None,
    *,
    pin: Mapping[str, Any] = PIN,
    l2_fallback_sha: str | None = None,
    deployment_id: int = 500,
) -> settlement.Record:
    payload = {
        "schema": 1,
        "site": "main",
        "mode": mode,
        **pin,
        "served_pin_sha256": None if served is None else _sha256(served),
        "l2_fallback_sha": l2_fallback_sha,
        "run_id": 11,
        "run_attempt": 1,
        "pages_deployment_id": deployment_id - 1,
    }
    deployment = settlement.Deployment(deployment_id, sha, "settled", WHEN, "github-actions[bot]", payload)
    return settlement.Record(deployment, payload)


def _plan(repo: Repo, head: str, records: list[settlement.Record], **kwargs: Any) -> serving.Plan:
    args = {"main_rev": head, "l2_fallback_sha": "", "bootstrap_asset_id": "", "bootstrap_asset_sha256": ""}
    args.update(kwargs)
    return serving.plan_build(repo.root, head=head, records=records, **args)


def _atlas(
    monkeypatch: pytest.MonkeyPatch,
    *,
    s_pin: Mapping[str, Any] = PIN,
    settled: bool = True,
    in_flight: bool = False,
) -> None:
    """Atlas, read through the settlement helpers: S binds BINDING and serves ``s_pin``."""
    payload = {"site": "atlas", **s_pin, **{k: BINDING[k] for k in ("run_id", "run_attempt", "pages_deployment_id")}}
    s_dep = settlement.Deployment(BINDING["pages_deployment_id"], BINDING["commit"], "github-pages", WHEN, "a", None)
    s_record = settlement.Record(settlement.Deployment(900, BINDING["commit"], "settled", WHEN, "b", payload), payload)
    newest = s_dep if settled else settlement.Deployment(71, "8" * 40, "github-pages", WHEN, "a", None)
    state = settlement.SiteState("atlas", settlement.ATLAS_REPO, newest, s_dep, s_record, [s_dep], [])
    monkeypatch.setattr(settlement, "read_site_state", lambda api, site: state)
    monkeypatch.setattr(settlement, "atlas_pins_since_s", lambda api, st: [{"pin": dict(s_pin)}])
    monkeypatch.setattr(settlement, "record_for_binding", lambda api, binding: s_record)
    monkeypatch.setattr(settlement, "runs_in_flight", lambda api, repo: [5] if in_flight else [])
    monkeypatch.setattr(serving, "T3_WAIT_SECONDS", 0)


def _check_remote(plan: serving.Plan, newest: settlement.Record | None) -> None:
    serving.check_remote(plan, ADVERTISED, object(), newest=newest, routes_for=lambda pin: ADVERTISED)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# An L2 build contacting Atlas
# ---------------------------------------------------------------------------


def test_l2_build_serves_the_fallback_file_locally_and_defers_no_atlas_rule(tmp_path: Path) -> None:
    """Defect class: an L2 build reads the checkout's (remote) file or defers Atlas rules to emit."""
    repo = Repo(tmp_path)
    fallback = repo.commit(REMOTE, "C4 remote, settled")
    head = repo.commit(_served("remote", OTHER_PIN, atlas=BINDING), "a later remote change")
    plan = _plan(repo, head, [_record(fallback, "remote", REMOTE)], l2_fallback_sha=fallback)
    assert (plan.mode, plan.base, plan.install_dir) == ("local", "/atlas-main", "atlas-main")
    assert (plan.served_pin_sha256, plan.l2_fallback_sha, plan.pin) == (_sha256(REMOTE), fallback, PIN)
    assert plan.remote_change is None


def test_l2_emit_and_settle_make_no_atlas_request(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: an L2 build's emit or settle requests /atlas/ or calls the GitHub API for Atlas."""
    repo = Repo(tmp_path / "repo")
    fallback = repo.commit(REMOTE, "C4 remote, settled")
    head = repo.commit(_served("remote", OTHER_PIN, atlas=BINDING), "a later remote change")
    plan = _plan(repo, head, [_record(fallback, "remote", REMOTE)], l2_fallback_sha=fallback)
    monkeypatch.setattr(settlement, "GitHubApi", Forbidden)

    dist = tmp_path / "dist"
    (dist / "atlas-main").mkdir(parents=True)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan.to_json()), encoding="utf-8")
    metrics_path = tmp_path / "metrics.json"
    metrics = {"tree_digest": "c" * 64, "route_set_sha256": "d" * 64, "install_dir": "atlas-main"}
    metrics_path.write_text(json.dumps(metrics), encoding="utf-8")
    argv = ["emit", str(dist), "--plan", str(plan_path), "--metrics", str(metrics_path)]
    assert serving.main([*argv, "--sha", head, "--run-id", "11", "--run-attempt", "1"]) == 0

    marker_body = (dist / ".well-known" / serving.marker_name(head)).read_bytes()
    pointer_body = (dist / serving.ATLAS_BASE_FILE).read_bytes()
    requested: list[str] = []

    def fetch(url: str) -> tuple[int, bytes]:
        path = urllib.parse.unquote(urllib.parse.urlsplit(url).path)
        requested.append(path)
        if path == f"/.well-known/{serving.marker_name(head)}":
            return 200, marker_body
        if path == f"/{serving.ATLAS_BASE_FILE}":
            return 200, pointer_body
        return 404, b""

    trees: list[str] = []
    monkeypatch.setattr(settle_mod, "check_live_tree", lambda live, base, marker: trees.append(base) or {})
    live = settle_mod.Live("https://example.invalid", 11, 1, fetch=fetch)
    marker, detail = settle_mod.check_live(live, Forbidden(), repo.root, head, 11, 1, routes_for=Forbidden())  # type: ignore[arg-type]
    assert (marker["mode"], marker["l2_fallback_sha"], trees) == ("local", fallback, ["/atlas-main"])
    assert not [path for path in requested if path == "/atlas" or path.startswith("/atlas/")]
    assert detail["atlas"].startswith("L2:")


# ---------------------------------------------------------------------------
# The L2 exit waiver
# ---------------------------------------------------------------------------


def _after_l2(tmp_path: Path, new: bytes) -> tuple[Repo, str, settlement.Record]:
    """Main settled in L2 on P0 while its checkout held P1; the head moves the file on to ``new``.

    The L2 record's ref is the commit the L2 build ran at (file P1); its served
    pin is the fallback file P0, so the base comparison fails there.
    """
    repo = Repo(tmp_path)
    fallback = repo.commit(LOCAL, "P0 local")
    l2_ref = repo.commit(LOCAL_OTHER, "P1 local, merged during L2")
    head = repo.commit(new, "Px")
    return repo, head, _record(l2_ref, "local", LOCAL, l2_fallback_sha=fallback)


def test_l2_exit_waiver_admits_the_first_local_build_after_l2(tmp_path: Path) -> None:
    """Defect class: the L2 exit waiver fails to admit the local file that ends L2 (control)."""
    repo, head, l2_record = _after_l2(tmp_path, _served("local", {**PIN, "asset_id": 4444}))
    plan = _plan(repo, head, [l2_record])
    assert "rule l2-exit-waiver: admitted" in plan.log


def test_l2_exit_waiver_never_admits_a_non_local_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the L2 exit waiver admits a remote file."""
    repo, head, l2_record = _after_l2(tmp_path, REMOTE)
    _atlas(monkeypatch)
    plan = _plan(repo, head, [l2_record])
    with pytest.raises(serving.ServingRefused, match="base comparison"):
        _check_remote(plan, l2_record)


def test_l2_exit_waiver_lapses_once_a_non_l2_record_settles(tmp_path: Path) -> None:
    """Defect class: the waiver still applies after a non-L2 record is main's newest.

    The non-L2 record keeps the L2 record's ref and served pin, so only ``is_l2`` differs.
    """
    repo, head, l2_record = _after_l2(tmp_path, _served("local", {**PIN, "asset_id": 4444}))
    settled_exit = _record(l2_record.deployment.sha, "local", LOCAL, deployment_id=600)
    with pytest.raises(serving.ServingRefused, match="base comparison"):
        _plan(repo, head, [settled_exit, l2_record])


@pytest.mark.parametrize("event", ["pull_request", "merge_group"])
def test_l2_exit_waiver_never_applies_in_pr_or_queue_ci(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], event: str
) -> None:
    """Defect class: PR or merge-group CI applies the build-only L2 exit waiver."""
    repo, head, l2_record = _after_l2(tmp_path, _served("local", {**PIN, "asset_id": 4444}))
    base = repo._git("rev-parse", "HEAD~1")
    monkeypatch.delenv("ATLAS_FALLBACK_PIN_SHA", raising=False)
    monkeypatch.setattr(settlement, "GitHubApi", Forbidden)
    monkeypatch.setattr(serving, "valid_main_records", lambda api: [l2_record])
    argv = ["check-change", "--repo", str(repo.root), "--context", event, "--base", base, "--head", head]
    assert serving.main(argv) == 1
    assert "base comparison" in capsys.readouterr().out


def test_l2_exit_to_the_unchanged_remote_file_keeps_the_base_comparison(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: main's build compares the change against a base other than the file at the ref
    of main's newest valid record, refusing the L2 exit to an unchanged remote file (§6.5 L2-4)."""
    repo = Repo(tmp_path)
    repo.commit(LOCAL, "C1 local")
    remote_ref = repo.commit(REMOTE, "C4 remote")
    l2_ref = repo.commit(REMOTE, "content push, built under L2")
    head = repo.commit(REMOTE, "content push after the variable is unset")
    l2_record = _record(l2_ref, "local", REMOTE, l2_fallback_sha=remote_ref)
    _atlas(monkeypatch)
    plan = _plan(repo, head, [l2_record])
    _check_remote(plan, l2_record)
    assert "rule base-comparison: admitted" in plan.log
    assert "rule remote-build: admitted" in plan.log


def test_build_refuses_a_second_change_while_the_first_is_undeployed(tmp_path: Path) -> None:
    """Defect class: main's build admits a second served-pin change while the first is merged but
    undeployed (§6.3: changes are deployed one at a time)."""
    repo = Repo(tmp_path)
    c1 = repo.commit(LOCAL, "C1 local, settled")
    first = repo.commit(LOCAL_OTHER, "first change, merged, never deployed")
    second = repo.commit(_served("local", {**PIN, "asset_id": 4444}), "second change")
    newest = _record(c1, "local", LOCAL)
    assert "rule base-comparison: admitted" in _plan(repo, first, [newest]).log
    with pytest.raises(serving.ServingRefused, match="base comparison"):
        _plan(repo, second, [newest])


# ---------------------------------------------------------------------------
# The C1 revert
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("settled_c1", [False, True], ids=["c1-unsettled", "c1-settled"])
def test_c1_revert_is_admitted_before_retirement(tmp_path: Path, settled_c1: bool) -> None:
    """Defect class: the exact C1 revert is refused while the bootstrap path exists."""
    repo = Repo(tmp_path)
    c0 = repo.commit(None, "C0 bootstrap")
    c1 = repo.commit(LOCAL, "C1 local")
    head = repo.commit(None, "revert C1")
    newest = _record(c1, "local", LOCAL) if settled_c1 else _record(c0, "bootstrap", None)
    plan = _plan(repo, head, [newest], bootstrap_asset_id="77", bootstrap_asset_sha256="f" * 64)
    assert plan.mode == "bootstrap"
    assert "rule c1-revert: admitted" in plan.log


def test_c1_revert_is_refused_after_the_file_changed(tmp_path: Path) -> None:
    """Defect class: a revert to bootstrap is admitted after the served-pin file changed since C1."""
    repo = Repo(tmp_path)
    repo.commit(None, "C0 bootstrap")
    repo.commit(LOCAL, "C1 local")
    changed = repo.commit(LOCAL_OTHER, "later local change")
    head = repo.commit(None, "revert to bootstrap")
    with pytest.raises(serving.ServingRefused, match="changed since it was created"):
        _plan(repo, head, [_record(changed, "local", LOCAL_OTHER)])


# ---------------------------------------------------------------------------
# The replay guard
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("main_file", [LOCAL_OTHER, None], ids=["main-differs", "main-bootstrap"])
def test_deployable_build_refuses_a_checkout_file_that_differs_from_main(
    tmp_path: Path, main_file: bytes | None
) -> None:
    """Defect class: a deployable build reads a checkout served-pin that differs from refs/heads/main's."""
    repo = Repo(tmp_path)
    main = repo.commit(main_file, "main")
    checkout = repo.commit(LOCAL, "older or foreign checkout")
    with pytest.raises(serving.ServingRefused, match="replay guard"):
        _plan(repo, checkout, [], main_rev=main)
    # A proof build reads the checkout instead and is not guarded.
    with pytest.raises(serving.ServingRefused) as refused:
        _plan(repo, checkout, [], main_rev=None)
    assert refused.value.code != "replay_guard"


# ---------------------------------------------------------------------------
# Leaving bootstrap; the L2 fallback SHA
# ---------------------------------------------------------------------------


def test_bootstrap_is_left_only_for_local(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: main leaves bootstrap straight for remote."""
    repo = Repo(tmp_path)
    c0 = repo.commit(None, "C0 bootstrap")
    head = repo.commit(REMOTE, "bootstrap to remote")
    newest = _record(c0, "bootstrap", None)
    _atlas(monkeypatch)
    plan = _plan(repo, head, [newest])
    with pytest.raises(serving.ServingRefused, match="bootstrap may be left only for local"):
        _check_remote(plan, newest)


def test_bootstrap_sha_is_never_an_l2_fallback(tmp_path: Path) -> None:
    """Defect class: an L2 build accepts a bootstrap SHA (no served-pin file) as its fallback."""
    repo = Repo(tmp_path)
    c0 = repo.commit(None, "C0 bootstrap")
    head = repo.commit(LOCAL, "C1 local")
    with pytest.raises(serving.ServingRefused) as refused:
        _plan(repo, head, [_record(c0, "bootstrap", None)], l2_fallback_sha=c0)
    assert refused.value.code == "l2_bootstrap_fallback"


# ---------------------------------------------------------------------------
# Leaving local for remote (t1-t4)
# ---------------------------------------------------------------------------


def _local_to_remote(tmp_path: Path, remote: bytes = REMOTE) -> tuple[serving.Plan, settlement.Record]:
    repo = Repo(tmp_path)
    c1 = repo.commit(LOCAL, "C1 local")
    head = repo.commit(remote, "C4 remote")
    newest = _record(c1, "local", LOCAL)
    return _plan(repo, head, [newest]), newest


def test_local_to_remote_with_the_pin_unchanged_and_atlas_settled_is_admitted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a valid local -> remote transition is refused (control for t1-t4)."""
    _atlas(monkeypatch)
    plan, newest = _local_to_remote(tmp_path)
    _check_remote(plan, newest)
    assert "rule base-comparison: admitted" in plan.log
    assert "rule remote-build: admitted" in plan.log


def test_main_never_leaves_local_with_a_changed_pin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: main leaves local for remote while changing the pin (t1)."""
    _atlas(monkeypatch, s_pin=OTHER_PIN)
    plan, newest = _local_to_remote(tmp_path, _served("remote", OTHER_PIN, atlas=BINDING))
    with pytest.raises(serving.ServingRefused, match="t1"):
        _check_remote(plan, newest)


def test_main_never_leaves_local_while_atlas_is_uncertain(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: main leaves local while atlas's newest github-pages deployment is unsettled (t2)."""
    _atlas(monkeypatch, settled=False)
    plan, newest = _local_to_remote(tmp_path)
    with pytest.raises(serving.ServingRefused, match="t2: atlas is not settled"):
        _check_remote(plan, newest)


def test_main_never_leaves_local_while_an_atlas_run_is_in_flight(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: main leaves local while an atlas deploy.yml run is queued or running (t3)."""
    _atlas(monkeypatch, in_flight=True)
    plan, newest = _local_to_remote(tmp_path)
    with pytest.raises(serving.ServingRefused, match="t3"):
        _check_remote(plan, newest)
