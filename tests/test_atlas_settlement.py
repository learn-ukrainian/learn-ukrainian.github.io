"""Settlement records and route rules of the Atlas site split (design v10 §4.2, §6.3).

Each test names the defect class it can catch (CTO grant, atlas-u3): a
``dry-run`` deployment counted as a record or as a Pages deployment; a record
bound to another attempt or not created by a successful job; a record judged
invalid because the ``evidence`` job failed; and the §6.3 rule classes the
library enforces (narrowing, leaving local, bootstrap exit, the L2 period and
exit waiver, the C1 revert and retirement).

GitHub is replaced by an in-memory model that answers the exact REST paths the
library reads and writes.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import urllib.parse
from collections.abc import Mapping
from typing import Any

import pytest

from scripts.deploy import atlas_settlement as st

MAIN = st.MAIN_REPO
ATLAS = st.ATLAS_REPO
SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_C = "c" * 40
T0 = dt.datetime(2026, 12, 6, 12, 0, tzinfo=dt.UTC)


def _pin(version: str = "v1") -> dict[str, Any]:
    return {
        "source_repo": MAIN,
        "source_sha": "d" * 40,
        "asset_id": 101,
        "asset_sha256": "1" * 64,
        "data_version": version,
        "manifest_sha256": "2" * 64,
    }


def _ts(minutes: float) -> str:
    return st.format_time(T0 + dt.timedelta(minutes=minutes))


class FakeGitHub:
    """Deployments, statuses, attempt jobs and contents of several repositories."""

    def __init__(self) -> None:
        self.deployments: dict[str, list[dict[str, Any]]] = {}
        self.statuses: dict[int, list[dict[str, Any]]] = {}
        self.jobs: dict[tuple[str, int, int], list[dict[str, Any]]] = {}
        self.contents: dict[tuple[str, str, str], bytes] = {}
        self.compare_status: dict[tuple[str, str, str], str] = {}
        self.calls: list[tuple[str, str]] = []
        self._next_id = 1000
        self.clock = 0.0

    def _id(self) -> int:
        self._next_id += 1
        return self._next_id

    def deployment(
        self,
        repo: str,
        env: str,
        sha: str,
        *,
        minutes: float,
        creator: str = st.RECORD_CREATOR,
        payload: Any = None,
        log_url: str | None = None,
        state: str = "success",
    ) -> int:
        dep_id = self._id()
        self.deployments.setdefault(repo, []).append(
            {
                "id": dep_id,
                "sha": sha,
                "ref": sha,
                "environment": env,
                "created_at": _ts(minutes),
                "creator": {"login": creator},
                "payload": payload if payload is not None else {},
            }
        )
        self.statuses[dep_id] = [{"id": self._id(), "state": state, "log_url": log_url or ""}]
        return dep_id

    def job(
        self,
        repo: str,
        run_id: int,
        attempt: int,
        name: str,
        workflow: str,
        sha: str,
        conclusion: str = "success",
        *,
        minutes: float = 0.0,
    ) -> int:
        job_id = self._id()
        self.jobs.setdefault((repo, run_id, attempt), []).append(
            {
                "id": job_id,
                "name": name,
                "workflow_name": workflow,
                "run_id": run_id,
                "run_attempt": attempt,
                "head_sha": sha,
                "status": "completed",
                "conclusion": conclusion,
                "created_at": _ts(minutes),
                "started_at": _ts(minutes + 0.2),
                "completed_at": _ts(minutes + 1),
            }
        )
        return job_id

    def transport(
        self, method: str, url: str, headers: Mapping[str, str], body: bytes | None
    ) -> tuple[int, Mapping[str, str], bytes]:
        parsed = urllib.parse.urlsplit(url)
        query = dict(urllib.parse.parse_qsl(parsed.query))
        path = parsed.path.removeprefix("/")
        self.calls.append((method, path))
        match = re.fullmatch(r"repos/([^/]+/[^/]+)/(.*)", path)
        assert match, path
        repo, rest = match.groups()
        if method == "POST":
            return self._post(repo, rest, json.loads(body or b"{}"))
        if rest == "deployments":
            items = [
                d
                for d in self.deployments.get(repo, [])
                if query.get("environment", d["environment"]) == d["environment"]
                and query.get("sha", d["sha"]) == d["sha"]
            ]
            items.sort(key=lambda d: (d["created_at"], d["id"]), reverse=True)
            return 200, {}, json.dumps(items).encode()
        if m := re.fullmatch(r"deployments/(\d+)", rest):
            found = [d for d in self.deployments.get(repo, []) if d["id"] == int(m.group(1))]
            return (200, {}, json.dumps(found[0]).encode()) if found else (404, {}, b"{}")
        if m := re.fullmatch(r"deployments/(\d+)/statuses", rest):
            return 200, {}, json.dumps(list(reversed(self.statuses.get(int(m.group(1)), [])))).encode()
        if m := re.fullmatch(r"actions/runs/(\d+)/attempts/(\d+)/jobs", rest):
            jobs = self.jobs.get((repo, int(m.group(1)), int(m.group(2))))
            if jobs is None:
                return 404, {}, b"{}"
            return 200, {}, json.dumps({"total_count": len(jobs), "jobs": jobs}).encode()
        if m := re.fullmatch(r"compare/([0-9a-f]{40})\.\.\.(.+)", rest):
            found = self.compare_status.get((repo, m.group(1), urllib.parse.unquote(m.group(2))))
            return (200, {}, json.dumps({"status": found}).encode()) if found else (404, {}, b"{}")
        if m := re.fullmatch(r"contents/(.+)", rest):
            raw = self.contents.get((repo, urllib.parse.unquote(m.group(1)), query.get("ref", "")))
            if raw is None:
                return 404, {}, b"{}"
            import base64

            body_doc = {"type": "file", "encoding": "base64", "content": base64.b64encode(raw).decode()}
            return 200, {}, json.dumps(body_doc).encode()
        raise AssertionError(f"unexpected read {method} {path}")

    def _post(self, repo: str, rest: str, body: dict[str, Any]) -> tuple[int, Mapping[str, str], bytes]:
        if rest == "deployments":
            dep_id = self.deployment(
                repo, body["environment"], body["ref"], minutes=self.clock, payload=body["payload"]
            )
            self.statuses[dep_id] = []
            return 201, {}, json.dumps({"id": dep_id}).encode()
        if m := re.fullmatch(r"deployments/(\d+)/statuses", rest):
            status = {"id": self._id(), "state": body["state"], "log_url": ""}
            self.statuses[int(m.group(1))].append(status)
            return 201, {}, json.dumps(status).encode()
        raise AssertionError(f"unexpected write {rest}")

    def api(self) -> st.GitHubApi:
        return st.GitHubApi("test-token", transport=self.transport)


def _settle(
    gh: FakeGitHub,
    site: str,
    *,
    sha: str,
    run_id: int,
    minutes: float,
    pin: Mapping[str, Any] | None = None,
    mode: str | None = None,
    l2_fallback_sha: str | None = None,
    record_run_attempt: int = 1,
    deploy_conclusion: str = "success",
    settle_conclusion: str = "success",
    evidence_conclusion: str = "success",
) -> tuple[int, int]:
    """One deploy run (attempt 1) with its Pages deployment, settle job and record."""
    repo = st.SITE_REPOS[site]
    names = st.SITE_JOBS[site]
    deploy_job = gh.job(repo, run_id, 1, names["deploy"], names["workflow"], sha, deploy_conclusion, minutes=minutes)
    gh.job(repo, run_id, 1, names["settle"], names["workflow"], sha, settle_conclusion, minutes=minutes + 1)
    gh.job(repo, run_id, 1, "evidence", names["workflow"], sha, evidence_conclusion, minutes=minutes + 2)
    pages = gh.deployment(
        repo,
        st.ENV_PAGES,
        sha,
        minutes=minutes,
        creator="operator",
        log_url=f"https://github.com/{repo}/actions/runs/{run_id}/job/{deploy_job}",
    )
    fields: dict[str, Any] = {
        "run_id": run_id,
        "run_attempt": record_run_attempt,
        "settle_run_id": run_id,
        "settle_run_attempt": 1,
        "pages_deployment_id": pages,
        **(pin or _pin()),
        "tree_digest": "3" * 64,
        "route_set_sha256": "4" * 64,
        "proven_at": _ts(minutes + 1),
    }
    if site == "main":
        fields.update(
            mode=mode or "local",
            served_pin_sha256=None if mode == "bootstrap" else "5" * 64,
            l2_fallback_sha=l2_fallback_sha,
        )
    payload = {"schema": st.SCHEMA, "site": site, **fields}
    record = gh.deployment(repo, st.ENV_SETTLED, sha, minutes=minutes + 1.5, payload=payload)
    return pages, record


# ---------------------------------------------------------------------------
# Reader: dry-run deployments, attempt binding, job conclusions
# ---------------------------------------------------------------------------


def test_dry_run_deployment_is_never_a_record_or_pages_deployment() -> None:
    """Defect class: the seeded ``dry-run`` deployment counted as a settlement record or as a Pages deployment."""
    gh = FakeGitHub()
    payload = {"schema": 1, "site": "atlas", "pages_deployment_id": 1}
    gh.deployment(ATLAS, st.ENV_DRY_RUN, SHA_A, minutes=0, payload=payload)
    state = st.read_site_state(gh.api(), "atlas")
    assert state.settled and state.s is None and state.empty_route_set
    assert state.newest_pages is None and state.rejected == []

    main_gh = FakeGitHub()
    main_gh.deployment(MAIN, st.ENV_DRY_RUN, SHA_A, minutes=0)
    main_state = st.read_site_state(main_gh.api(), "main")
    assert main_state.s is None and not main_state.settled


def test_record_bound_to_another_attempt_is_invalid() -> None:
    """Defect class: a record whose payload names a run attempt that has no successful deploy job is accepted."""
    gh = FakeGitHub()
    _settle(gh, "atlas", sha=SHA_A, run_id=7, minutes=0, record_run_attempt=2)
    state = st.read_site_state(gh.api(), "atlas")
    assert state.s is None and not state.settled
    assert state.rejected and "attempt 2" in state.rejected[0]["problems"][0]

    # A record whose run deployed another SHA: run 8's deploy job ran at SHA_B.
    other = FakeGitHub()
    _settle(other, "atlas", sha=SHA_B, run_id=8, minutes=0)
    _, record = _settle(other, "atlas", sha=SHA_A, run_id=9, minutes=5)
    payload = next(d for d in other.deployments[ATLAS] if d["id"] == record)["payload"]
    payload["run_id"] = 8
    state = st.read_site_state(other.api(), "atlas")
    assert state.s is not None and state.s.sha == SHA_B and not state.settled


@pytest.mark.parametrize(
    ("deploy", "settle", "creator"),
    [
        ("failure", "success", st.RECORD_CREATOR),
        ("success", "failure", st.RECORD_CREATOR),
        ("success", "success", "someone"),
    ],
)
def test_record_not_created_by_successful_jobs_is_invalid(deploy: str, settle: str, creator: str) -> None:
    """Defect class: a record accepted although its deploy or settle job failed, or a non-bot created it."""
    gh = FakeGitHub()
    _, record = _settle(gh, "atlas", sha=SHA_A, run_id=7, minutes=0, deploy_conclusion=deploy, settle_conclusion=settle)
    if creator != st.RECORD_CREATOR:
        next(d for d in gh.deployments[ATLAS] if d["id"] == record)["creator"] = {"login": creator}
    state = st.read_site_state(gh.api(), "atlas")
    assert state.s is None and not state.settled


def test_failed_evidence_job_does_not_invalidate_a_record() -> None:
    """Defect class: a record judged invalid because the ``evidence`` job (or the run conclusion) failed."""
    gh = FakeGitHub()
    pages, _ = _settle(gh, "atlas", sha=SHA_A, run_id=7, minutes=0, evidence_conclusion="failure")
    state = st.read_site_state(gh.api(), "atlas")
    assert state.settled and state.s is not None and state.s.id == pages


def test_newer_unsettled_pages_deployment_makes_site_uncertain() -> None:
    """Defect class: a site reported settled while its newest Pages deployment has no valid record."""
    gh = FakeGitHub()
    pages, _ = _settle(gh, "atlas", sha=SHA_A, run_id=7, minutes=0)
    gh.deployment(ATLAS, st.ENV_PAGES, SHA_B, minutes=10, creator="operator")
    state = st.read_site_state(gh.api(), "atlas")
    assert state.s is not None and state.s.id == pages
    assert not state.settled
    assert [d.sha for d in state.since_s] == [SHA_B, SHA_A]


def test_written_record_reads_back_and_becomes_s() -> None:
    """Defect class: the writer's deployment fails the reader's own validity rules (payload round trip)."""
    gh = FakeGitHub()
    names = st.SITE_JOBS["main"]
    deploy_job = gh.job(MAIN, 9, 1, names["deploy"], names["workflow"], SHA_A, minutes=0)
    gh.job(MAIN, 9, 1, names["settle"], names["workflow"], SHA_A, minutes=1)
    pages = gh.deployment(
        MAIN,
        st.ENV_PAGES,
        SHA_A,
        minutes=0,
        creator="operator",
        log_url=f"https://github.com/{MAIN}/actions/runs/9/job/{deploy_job}",
    )
    payload = st.build_payload(
        "main",
        mode="bootstrap",
        run_id=9,
        run_attempt=1,
        settle_run_id=9,
        settle_run_attempt=1,
        pages_deployment_id=pages,
        **_pin(),
        served_pin_sha256=None,
        l2_fallback_sha=None,
        tree_digest="3" * 64,
        route_set_sha256="4" * 64,
        proven_at=_ts(1),
    )
    gh.clock = 2
    result = st.write_record(gh.api(), MAIN, SHA_A, payload)
    assert result["payload_equal"]
    state = st.read_site_state(gh.api(), "main")
    assert state.settled and state.record is not None and state.record.mode == "bootstrap"
    assert not state.record.is_l2


def test_bind_requires_success_status_naming_the_deploy_job() -> None:
    """Defect class: settle binds a Pages deployment of another job or attempt."""
    gh = FakeGitHub()
    names = st.SITE_JOBS["atlas"]
    job = gh.job(ATLAS, 5, 2, names["deploy"], names["workflow"], SHA_A, minutes=0)
    other = gh.job(ATLAS, 5, 1, names["deploy"], names["workflow"], SHA_A, minutes=-5)
    gh.deployment(ATLAS, st.ENV_PAGES, SHA_A, minutes=-5, log_url=f"https://x/actions/runs/5/job/{other}")
    mine = gh.deployment(ATLAS, st.ENV_PAGES, SHA_A, minutes=0, log_url=f"https://x/actions/runs/5/job/{job}")
    binding = st.bind_pages_deployment(gh.api(), ATLAS, "atlas", 5, 2)
    assert binding["pages_deployment_id"] == mine and binding["binding"] == "log_url"

    failed = FakeGitHub()
    job = failed.job(ATLAS, 5, 1, names["deploy"], names["workflow"], SHA_A, minutes=0)
    failed.deployment(
        ATLAS, st.ENV_PAGES, SHA_A, minutes=0, log_url=f"https://x/actions/runs/5/job/{job}", state="failure"
    )
    with pytest.raises(st.SettlementError):
        st.bind_pages_deployment(failed.api(), ATLAS, "atlas", 5, 1)


# ---------------------------------------------------------------------------
# §6.3 atlas publish rule
# ---------------------------------------------------------------------------


def _main_local(gh: FakeGitHub, pin: Mapping[str, Any], *, minutes: float) -> None:
    _settle(gh, "main", sha=SHA_C, run_id=40, minutes=minutes, pin=pin, mode="local")


@pytest.mark.parametrize(("held_minutes", "allowed"), [(10, False), (20, True)])
def test_narrowing_needs_main_local_at_that_pin_for_fifteen_minutes(held_minutes: float, allowed: bool) -> None:
    """Defect class: a narrowing publish without main settled local at that pin for 15 minutes."""
    gh = FakeGitHub()
    narrow = _pin("v0")
    _main_local(gh, narrow, minutes=0)
    api = gh.api()
    main = st.read_site_state(api, "main")
    since = st.main_local_hold_start(api, narrow)
    decision = st.atlas_publish_decision(
        pin=narrow,
        pin_routes=frozenset({"common", "removed"}),
        s_pin_routes=frozenset({"common", "added"}),
        main_newest=main.newest_pages,
        main_record=main.record,
        main_settled=main.settled,
        main_local_since=since,
        now=T0 + dt.timedelta(minutes=1.5 + held_minutes),
    )
    assert decision.allowed is allowed
    assert decision.rule == ("b-authorized-narrowing" if allowed else "refused")


def test_narrowing_refused_when_main_local_on_another_pin() -> None:
    """Defect class: a narrowing authorized against main's older local pin."""
    gh = FakeGitHub()
    _main_local(gh, _pin("v-other"), minutes=0)
    api = gh.api()
    main = st.read_site_state(api, "main")
    decision = st.atlas_publish_decision(
        pin=_pin("v0"),
        pin_routes=frozenset({"common"}),
        s_pin_routes=frozenset({"common", "added"}),
        main_newest=main.newest_pages,
        main_record=main.record,
        main_settled=main.settled,
        main_local_since=st.main_local_hold_start(api, _pin("v0")),
        now=T0 + dt.timedelta(hours=1),
    )
    assert not decision.allowed


def test_additive_pin_is_allowed_without_main() -> None:
    """Defect class: an additive publish (or a republish) refused because main is not local."""
    decision = st.atlas_publish_decision(
        pin=_pin(),
        pin_routes=frozenset({"common", "added"}),
        s_pin_routes=frozenset({"common"}),
        main_newest=None,
        main_record=None,
        main_settled=False,
        main_local_since=None,
        now=T0,
    )
    assert decision.allowed and decision.rule == "a-additive"


# ---------------------------------------------------------------------------
# §6.3 main rule
# ---------------------------------------------------------------------------


def _served(mode: str, pin: Mapping[str, Any] | None = None, atlas: Mapping[str, Any] | None = None) -> st.ServedPin:
    doc = {**(pin or _pin()), "mode": mode, "tree_digest": "3" * 64, "atlas": atlas}
    return st.ServedPin.parse(json.dumps(doc, sort_keys=True).encode())


def _record(
    site: str,
    *,
    mode: str | None,
    pin: Mapping[str, Any] | None = None,
    served: st.ServedPin | None = None,
    l2: str | None = None,
    run_id: int = 1,
    pages_id: int = 11,
    sha: str = SHA_A,
) -> st.Record:
    payload: dict[str, Any] = {
        "schema": 1,
        "site": site,
        "run_id": run_id,
        "run_attempt": 1,
        "settle_run_id": run_id,
        "settle_run_attempt": 1,
        "pages_deployment_id": pages_id,
        **(pin or _pin()),
        "tree_digest": "3" * 64,
        "route_set_sha256": "4" * 64,
        "proven_at": _ts(0),
    }
    if site == "main":
        payload.update(mode=mode, served_pin_sha256=served.sha256 if served else None, l2_fallback_sha=l2)
    assert st.payload_problems(payload, site) == []
    deployment = st.Deployment(900 + run_id, sha, st.ENV_SETTLED, T0, st.RECORD_CREATOR, payload)
    return st.Record(deployment, payload)


def _change(**kwargs: Any) -> st.Decision:
    defaults: dict[str, Any] = {
        "context": "pr",
        "base": None,
        "new": None,
        "newest_record": None,
        "l2_set": False,
        "bootstrap_path_present": True,
        "base_unchanged_since_creation": True,
        "new_advertised": frozenset({"common"}),
        "atlas": None,
    }
    return st.main_served_pin_change_decision(**{**defaults, **kwargs})


def _atlas_view(
    *,
    settled: bool = True,
    s_routes: frozenset[str] = frozenset({"common"}),
    in_flight: bool = False,
    s_record: st.Record | None = None,
) -> st.AtlasView:
    return st.AtlasView(settled, s_record, s_record, s_routes, (s_routes,), in_flight)


def test_bootstrap_may_be_left_only_for_local() -> None:
    """Defect class: bootstrap left for remote (C0-3)."""
    c0 = _record("main", mode="bootstrap")
    remote = _served("remote", atlas={"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30})
    refused = _change(new=remote, newest_record=c0, atlas=_atlas_view())
    assert not refused.allowed and refused.reasons == ("bootstrap may be left only for local",)
    assert _change(new=_served("local"), newest_record=c0).allowed


@pytest.mark.parametrize(
    ("deployed_pin", "settled", "in_flight", "reason"),
    [
        (_pin("v-old"), True, False, "t1"),
        (_pin(), False, False, "t2"),
        (_pin(), True, True, "t3"),
    ],
)
def test_leaving_local_needs_same_pin_settled_atlas_and_no_run(
    deployed_pin: dict[str, Any], settled: bool, in_flight: bool, reason: str
) -> None:
    """Defect class: main leaving local with a changed pin, or while atlas is uncertain or has a run in flight."""
    base = _served("local", pin=deployed_pin)
    deployed = _record("main", mode="local", pin=deployed_pin, served=base)
    s = _record("atlas", mode=None, run_id=3, pages_id=30, sha=SHA_B)
    binding = {"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30}
    new = _served("remote", atlas=binding)
    decision = _change(
        base=base, new=new, newest_record=deployed, atlas=_atlas_view(settled=settled, in_flight=in_flight, s_record=s)
    )
    assert not decision.allowed
    assert any(r.startswith(reason) for r in decision.reasons)


def test_leaving_local_with_same_pin_and_s_binding_is_allowed() -> None:
    """Defect class: a correct local -> remote transition (t1 to t4 all hold) is refused."""
    base = _served("local")
    deployed = _record("main", mode="local", served=base)
    s = _record("atlas", mode=None, run_id=3, pages_id=30, sha=SHA_B)
    new = _served("remote", atlas={"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30})
    assert _change(base=base, new=new, newest_record=deployed, atlas=_atlas_view(s_record=s)).allowed


def test_l2_period_accepts_only_local_changes() -> None:
    """Defect class: a remote served-pin change accepted while ATLAS_FALLBACK_PIN_SHA is set (L2-3)."""
    deployed = _record("main", mode="local", served=_served("local"), l2=SHA_C)
    remote = _served("remote", atlas={"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30})
    assert not _change(base=_served("local", pin=_pin("x")), new=remote, newest_record=deployed, l2_set=True).allowed
    local = _change(
        base=_served("local", pin=_pin("x")), new=_served("local", pin=_pin("y")), newest_record=deployed, l2_set=True
    )
    assert local.allowed and local.rule == "l2-period-local"


@pytest.mark.parametrize("context", ["pr", "merge_group", "build"])
def test_l2_exit_waiver_only_in_build_for_local_file_after_l2_record(context: str) -> None:
    """Defect class: the L2 exit waiver applied in PR or merge-group CI, or refused in main's build."""
    f_file = _served("local", pin=_pin("p0"))
    l2_record = _record("main", mode="local", pin=_pin("p0"), served=f_file, l2=SHA_C)
    exit_file = _served("local", pin=_pin("px"))
    base = _served("local", pin=_pin("p1"))
    decision = _change(context=context, base=base, new=exit_file, newest_record=l2_record)
    assert decision.allowed is (context == "build")
    if context == "build":
        assert decision.rule == "l2-exit-waiver"


def test_l2_exit_waiver_refuses_non_local_file_and_lapses_after_non_l2_record() -> None:
    """Defect class: the waiver admits a non-local file, or still applies after a non-L2 record settled."""
    f_file = _served("local", pin=_pin("p0"))
    l2_record = _record("main", mode="local", pin=_pin("p0"), served=f_file, l2=SHA_C)
    remote = _served(
        "remote", pin=_pin("px"), atlas={"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30}
    )
    assert not _change(
        context="build", base=_served("local", pin=_pin("p1")), new=remote, newest_record=l2_record, atlas=_atlas_view()
    ).allowed
    settled_exit = _record("main", mode="local", pin=_pin("px"), served=_served("local", pin=_pin("px")))
    after = _change(
        context="build",
        base=_served("local", pin=_pin("p1")),
        new=_served("local", pin=_pin("pz")),
        newest_record=settled_exit,
    )
    assert not after.allowed


def test_c1_revert_admitted_before_retirement_settled_or_not() -> None:
    """Defect class: a C1 revert refused before retirement, whether or not C1 settled (C1-2, C1-4)."""
    c1_file = _served("local")
    c0 = _record("main", mode="bootstrap")
    c1 = _record("main", mode="local", served=c1_file)
    assert _change(base=c1_file, new=None, newest_record=c0).rule == "c1-revert"
    assert _change(base=c1_file, new=None, newest_record=c1).rule == "c1-revert"


def test_absent_file_refused_after_retirement_or_after_file_changed() -> None:
    """Defect class: an absent file admitted after retirement, or after the file changed since creation."""
    c1_file = _served("local")
    c1 = _record("main", mode="local", served=c1_file)
    retired = _change(base=c1_file, new=None, newest_record=c1, bootstrap_path_present=False)
    assert not retired.allowed and retired.reasons == (st.RETIRED_BOOTSTRAP_MESSAGE,)
    changed = _change(base=c1_file, new=None, newest_record=c1, base_unchanged_since_creation=False)
    assert not changed.allowed


def test_base_comparison_refuses_second_undeployed_change() -> None:
    """Defect class: two served-pin changes deployed at once (base differs from main's newest record)."""
    deployed = _record("main", mode="local", served=_served("local", pin=_pin("p0")))
    decision = _change(
        base=_served("local", pin=_pin("p1")), new=_served("local", pin=_pin("p2")), newest_record=deployed
    )
    assert not decision.allowed and decision.reasons[0].startswith("base comparison")


def test_remote_build_requires_bound_settled_record_and_routes_since_s() -> None:
    """Defect class: a remote build whose binding is not a valid settled atlas run (r1) or whose routes shrank since S (r2)."""
    binding = {"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30}
    served = _served("remote", atlas=binding)
    record = _record("atlas", mode=None, run_id=3, pages_id=30, sha=SHA_B)
    good = st.AtlasView(True, record, record, frozenset({"a", "b"}), (frozenset({"a", "b"}),), False)
    assert st.main_remote_build_decision(served, frozenset({"a"}), good).allowed
    shrunk = st.AtlasView(True, record, record, frozenset({"a"}), (frozenset({"b"}), frozenset({"a"})), False)
    assert not st.main_remote_build_decision(served, frozenset({"a"}), shrunk).allowed
    unbound = st.AtlasView(True, record, None, frozenset({"a"}), (frozenset({"a"}),), False)
    assert not st.main_remote_build_decision(served, frozenset({"a"}), unbound).allowed


def test_reverting_to_the_deployed_file_still_needs_base_comparison_and_t2_to_t4() -> None:
    """Defect class: a change back to the deployed file skips the base comparison and t2 to t4 (round-1 F1)."""
    binding = {"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30}
    deployed_file = _served("remote", atlas=binding)
    deployed = _record("main", mode="remote", served=deployed_file)
    undeployed_base = _served("local", pin=_pin("p1"))
    view = _atlas_view(settled=False, in_flight=True)
    revert = _change(base=undeployed_base, new=deployed_file, newest_record=deployed, atlas=view)
    assert not revert.allowed and revert.reasons[0].startswith("base comparison")

    fallback = _served("local", pin=_pin("p0"))
    l2_record = _record("main", mode="local", pin=_pin("p0"), served=fallback, l2=SHA_C)
    for context in ("pr", "merge_group"):
        back = _change(context=context, base=_served("local", pin=_pin("p1")), new=fallback, newest_record=l2_record)
        assert not back.allowed


def test_unchanged_file_is_no_change_in_pr_and_unchanged_in_build() -> None:
    """Defect class: a PR that does not touch served-pin.json is refused, or an unchanged deployed file is."""
    deployed_file = _served("local")
    deployed = _record("main", mode="local", served=deployed_file)
    stale = _record("main", mode="local", served=_served("local", pin=_pin("other")))
    assert _change(base=deployed_file, new=deployed_file, newest_record=stale).rule == "no-change"
    built = _change(context="build", base=deployed_file, new=deployed_file, newest_record=deployed)
    assert built.allowed and built.rule == "unchanged"


def test_r2_refuses_without_s() -> None:
    """Defect class: r2 passes vacuously when atlas has no S or no deployment was checked (round-1 F2)."""
    binding = {"commit": SHA_B, "run_id": 3, "run_attempt": 1, "pages_deployment_id": 30}
    served = _served("remote", atlas=binding)
    record = _record("atlas", mode=None, run_id=3, pages_id=30, sha=SHA_B)
    no_s = st.AtlasView(True, None, record, frozenset(), (), False)
    decision = st.main_remote_build_decision(served, frozenset({"a"}), no_s)
    assert not decision.allowed and any(r.startswith("r2") for r in decision.reasons)
    gh = FakeGitHub()
    with pytest.raises(st.SettlementError):
        st.atlas_pins_since_s(gh.api(), st.read_site_state(gh.api(), "atlas"))


def test_no_deletion_while_l2_is_set_and_l2_record_is_not_c1() -> None:
    """Defect class: served-pin.json deleted while ATLAS_FALLBACK_PIN_SHA is set, or an L2 record taken as C1 (round-1 F3)."""
    c1_file = _served("local")
    c1 = _record("main", mode="local", served=c1_file)
    assert not _change(base=c1_file, new=None, newest_record=c1, l2_set=True).allowed
    l2_record = _record("main", mode="local", served=c1_file, l2=SHA_C)
    assert not _change(base=c1_file, new=None, newest_record=l2_record).allowed


def test_hold_start_uses_only_matching_records_and_stops_once_held() -> None:
    """Defect class: the 15-minute hold counted from a record of another mode or pin, or an unbounded walk (round-1 F4)."""
    gh = FakeGitHub()
    narrow = _pin("v0")
    _settle(gh, "main", sha=SHA_A, run_id=40, minutes=0, pin=narrow, mode="local")
    pages, _ = _settle(gh, "main", sha=SHA_C, run_id=41, minutes=30, pin=narrow, mode="local")
    names = st.SITE_JOBS["main"]
    gh.job(MAIN, 42, 1, names["settle"], names["workflow"], SHA_C, minutes=10)
    older = {**_pin("other"), "schema": 1, "site": "main", "mode": "remote", "run_id": 41, "run_attempt": 1}
    older.update(settle_run_id=42, settle_run_attempt=1, pages_deployment_id=pages, tree_digest="3" * 64)
    older.update(route_set_sha256="4" * 64, proven_at=_ts(10), served_pin_sha256="5" * 64, l2_fallback_sha=None)
    gh.deployment(MAIN, st.ENV_SETTLED, SHA_C, minutes=31, payload=older)
    api = gh.api()
    assert st.main_local_hold_start(api, narrow) == T0 + dt.timedelta(minutes=1.5)
    # Held since 31.5 at 2 h: the walk stops at the newest deployment.
    assert st.main_local_hold_start(api, narrow, now=T0 + dt.timedelta(hours=2)) == T0 + dt.timedelta(minutes=31.5)


class PagedFakeGitHub(FakeGitHub):
    """FakeGitHub whose list endpoints honour ``per_page``/``page`` and send ``Link: rel="next"``."""

    def transport(
        self, method: str, url: str, headers: Mapping[str, str], body: bytes | None
    ) -> tuple[int, Mapping[str, str], bytes]:
        status, out_headers, raw = super().transport(method, url, headers, body)
        parts = urllib.parse.urlsplit(url)
        query = dict(urllib.parse.parse_qsl(parts.query))
        doc = json.loads(raw) if raw else None
        if method != "GET" or not isinstance(doc, list) or "per_page" not in query:
            return status, out_headers, raw
        per_page, page = int(query["per_page"]), int(query.get("page", "1"))
        link: dict[str, str] = {}
        if page * per_page < len(doc):
            next_query = urllib.parse.urlencode({**query, "page": str(page + 1)})
            link["Link"] = f'<{urllib.parse.urlunsplit(parts._replace(query=next_query))}>; rel="next"'
        return status, link, json.dumps(doc[(page - 1) * per_page : page * per_page]).encode()


def test_long_settlement_history_neither_fails_nor_hides_s() -> None:
    """Defect class: more records than the pagination cap make the reader fail or miss S, or read every record (round-1 F5)."""
    gh = PagedFakeGitHub()
    s_pages, _ = _settle(gh, "atlas", sha=SHA_A, run_id=7, minutes=0)
    for i in range(2500):
        gh.deployment(ATLAS, st.ENV_SETTLED, SHA_B, minutes=5 + i / 1000, payload={"pages_deployment_id": 999})
    gh.deployment(ATLAS, st.ENV_PAGES, SHA_B, minutes=10, creator="operator")
    state = st.read_site_state(gh.api(), "atlas")
    assert state.s is not None and state.s.id == s_pages and not state.settled
    settled_reads = [path for method, path in gh.calls if method == "GET" and path.endswith("/deployments")]
    assert len(settled_reads) <= 4, settled_reads


def _site(pin: dict[str, Any], *, deploy: dict[str, Any]) -> tuple[dict[str, Any], dict[str, bytes]]:
    shard, deck = b"\x1f\x8bshard", b"\x1f\x8bdeck"
    manifest = {
        "entries": {"shards": {"00": {"url": "entries/00.json.gz", "sha256": st.sha256_hex(shard)}}},
        "decks": {"levels": {"a1": {"parts": {"p1": {"url": "decks/a1.json.gz", "sha256": st.sha256_hex(deck)}}}}},
    }
    raw = json.dumps(manifest).encode()
    pin = {**pin, "manifest_sha256": st.sha256_hex(raw)}
    files = {
        "deploy.json": json.dumps({**pin, **deploy}).encode(),
        "current.json": json.dumps(
            {"dataVersion": pin["data_version"], "manifestUrl": "versions/v1/manifest.json"}
        ).encode(),
        "versions/v1/manifest.json": raw,
        "versions/v1/entries/00.json.gz": shard,
        "versions/v1/decks/a1.json.gz": deck,
    }
    return pin, files


def _fetcher(files: dict[str, bytes]) -> Any:
    def fetch(url: str) -> tuple[int, bytes]:
        path = urllib.parse.urlsplit(url).path.removeprefix("/atlas/")
        return (200, files[path]) if path in files else (404, b"")

    return fetch


def test_live_check_refuses_stale_deploy_json_and_changed_files() -> None:
    """Defect class (a): a live check that accepts a stale deploy.json or a served file whose sha256 differs."""
    r = {"pin_commit": SHA_A, "run_id": 5, "run_attempt": 2}
    pin, files = _site(_pin("v1"), deploy=r)
    kwargs = {"base_url": "https://x/atlas", "pin": pin, "pin_commit": SHA_A, "run_id": 5, "fetch": _fetcher(files)}
    assert st.live_check(run_attempt=2, **kwargs)["ok"]

    ticks = iter(range(0, 100_000, 300))
    stale = st.live_check(run_attempt=3, sleep=lambda _s: None, monotonic=lambda: next(ticks), **kwargs)
    assert not stale["ok"] and stale["failures"][0].startswith("deploy.json")

    files["versions/v1/decks/a1.json.gz"] = b"changed"
    changed = st.live_check(run_attempt=2, **kwargs)
    assert not changed["ok"] and changed["failures"] == ["versions/v1/decks/a1.json.gz: sha256 mismatch"]


def test_pin_with_unreachable_or_foreign_source_is_refused(tmp_path: Any) -> None:
    """Defect class (b): a pin whose source_sha is unreachable from the source main, or names another repo, is accepted."""
    gh = FakeGitHub()
    pin = _pin("v1")
    gh.compare_status[(MAIN, pin["source_sha"], "main")] = "diverged"
    assert not st.source_reachable(gh.api(), MAIN, pin["source_sha"], "main")
    gh.compare_status[(MAIN, pin["source_sha"], "main")] = "ahead"
    assert st.source_reachable(gh.api(), MAIN, pin["source_sha"], "main")

    foreign = tmp_path / "pin.json"
    foreign.write_text(json.dumps({**pin, "source_repo": "someone/else"}), encoding="utf-8")
    assert st.main(["pin", "--file", str(foreign), "--source-repo", MAIN]) == 1


@pytest.mark.parametrize(
    ("mode", "held_minutes", "allowed"), [("local", 20, True), ("local", 5, False), ("remote", 60, False)]
)
def test_deploy_narrowing_recheck(mode: str, held_minutes: float, allowed: bool) -> None:
    """Defect class (c): deploy's narrowing re-check passes after main left local or before the 15-minute hold."""
    narrow = _pin("v0")
    record = _record("main", mode=mode, pin=narrow, served=_served(mode if mode == "local" else "local", pin=narrow))
    reasons = st.narrowing_reasons(
        pin=narrow,
        main_newest=record.deployment,
        main_record=record,
        main_settled=True,
        main_local_since=T0,
        now=T0 + dt.timedelta(minutes=held_minutes),
    )
    assert (not reasons) is allowed
