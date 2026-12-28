"""Disposable-store recipes for every Monitor mutation route (#8542).

Each recipe seeds the isolated fixture tree (``MutationEnv.root``) or the
fixture ``MonitorContext`` stores, sends a valid minimal request, and proves
the route touched its disposable store.  The route sweep runs these requests
after the read pass, under a process-wide guard that fails any write outside
the fixture root and any subprocess or network attempt.

A recipe never names a real checkout path: every store it touches is resolved
from the fixture context or the fixture root.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from lu_machinery.api import page_life, page_life_router, project_state_router, state_helpers
from lu_machinery.fleet_comms.authority import AuthorityService
from lu_machinery.session_streams.model import LeaseHolder

LOOPBACK_CLIENT = ("127.0.0.1", 50000)
LOOPBACK_BASE_URL = "http://127.0.0.1"
# Synthetic stream ids (lu_machinery/lint/lint_test_assertions.py::_SYNTHETIC_EPIC_IDS):
# the fixture epics store is empty, so no id may name a real epic.
EPIC_CLAIM_STREAM = "epic:1001"
EPIC_HANDOFF_STREAM = "epic:1002"
EPIC_HEARTBEAT_STREAM = "epic:2001"
EPIC_RELEASE_STREAM = "epic:3001"
PROJECT_REPORTER_ID = "opsec-sweep-host"
UNLISTED_REPORTER_ID = "opsec-unlisted-host"


@dataclass(frozen=True)
class MutationEnv:
    """Handles a recipe may use; every one is fixture-scoped."""

    root: Path
    ctx: Any
    monkeypatch: Any
    scratch: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Prepared:
    """Request parts that only exist after a recipe seeded its store."""

    body: Any = None
    query: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MutationRecipe:
    """How the sweep exercises one mutation route against disposable stores."""

    store: str
    expected_statuses: tuple[int, ...]
    reason: str
    path_values: Mapping[str, str] = field(default_factory=dict)
    query: Mapping[str, Any] = field(default_factory=dict)
    headers: Mapping[str, str] = field(default_factory=dict)
    body_factory: Callable[[], Any] | None = None
    setup: Callable[[MutationEnv], Prepared | None] | None = None
    verify: Callable[[MutationEnv, Any], None] | None = None
    loopback: bool = False


# ── Shared seeding helpers ───────────────────────────────────────


def _claim_epic(env: MutationEnv, stream_id: str, suffix: str) -> dict[str, Any]:
    holder = LeaseHolder(
        agent="codex",
        harness="codex-cli",
        instance_id=f"opsec-{suffix}-instance",
        process_id=1,
    )
    lease, _outcome = env.ctx.stores.epics_store.claim_remote_session(
        stream_id=stream_id,
        holder=holder,
        lineage_id=f"opsec-{suffix}-lineage",
        ttl_seconds=900,
        session_id=f"opsec-{suffix}-session",
        lease_id=f"opsec-{suffix}-lease",
    )
    return {
        "stream_id": lease.stream_id,
        "session_id": lease.session_id,
        "lease_id": lease.lease_id,
        "generation": lease.generation,
        "fencing_token": lease.fencing_token,
        "heartbeat_at": lease.heartbeat_at,
        "expires_at": lease.expires_at,
        "ttl_seconds": lease.ttl_seconds,
        "version": lease.version,
        "agent": holder.agent,
        "harness": holder.harness,
        "instance_id": holder.instance_id,
        "process_id": holder.process_id,
    }


def _epic_lease_state(env: MutationEnv, stream_id: str) -> str:
    return str(env.ctx.stores.epics_store.remote_stream_projection(stream_id)["lease"]["state"])


# ── Atlas jobs ───────────────────────────────────────────────────


# ── Epic leases (loopback-only mutations) ────────────────────────


def _claim_body() -> dict[str, Any]:
    return {
        "session_id": "opsec-claim-session",
        "lease_id": "opsec-claim-lease",
        "lineage_id": "opsec-claim-lineage",
        "agent": "codex",
        "harness": "codex-cli",
        "instance_id": "opsec-claim-instance",
        "process_id": 1,
        "ttl_seconds": 900,
    }


def _verify_claim(env: MutationEnv, response: Any) -> None:
    assert response.json()["outcome"]
    assert _epic_lease_state(env, EPIC_CLAIM_STREAM) == "active"


def _setup_epic_handoff(env: MutationEnv) -> Prepared:
    lease = _claim_epic(env, EPIC_HANDOFF_STREAM, "handoff")
    return Prepared(
        body={
            **lease,
            "type": "state",
            "body": "opsec synthetic handoff state",
            "idempotency_key": "opsec-handoff-key",
        }
    )


def _verify_epic_handoff(env: MutationEnv, response: Any) -> None:
    del env
    assert response.json()["entry"]["type"] == "state"


def _setup_epic_heartbeat(env: MutationEnv) -> Prepared:
    return Prepared(body=_claim_epic(env, EPIC_HEARTBEAT_STREAM, "heartbeat"))


def _verify_epic_heartbeat(env: MutationEnv, response: Any) -> None:
    del env
    assert response.json()["lease"]["state"] == "active"


def _setup_epic_release(env: MutationEnv) -> Prepared:
    return Prepared(body=_claim_epic(env, EPIC_RELEASE_STREAM, "release"))


def _verify_epic_release(env: MutationEnv, response: Any) -> None:
    assert response.json()["outcome"] == "released"
    assert _epic_lease_state(env, EPIC_RELEASE_STREAM) == "released"


# ── Fleet project-state report ───────────────────────────────────


def _project_report_body(host_id: str) -> dict[str, Any]:
    return {
        "host_id": host_id,
        "primary": {
            "head_sha": "0" * 40,
            "origin_main_sha": "0" * 40,
            "origin_main_age_s": 0,
            "ahead": 0,
            "behind": 0,
            "dirty_count": 0,
        },
        "worktrees": {"count": 0},
        "services": [],
        "collected_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }


def _setup_project_report(env: MutationEnv) -> None:
    """Allowlist one synthetic reporter for this fixture context only.

    A fixture context resolves no reporter ids by design (it must never read
    the real host-id environment), so the allowlist is the one seam replaced;
    peer, validation, and store-write logic stay real.
    """
    real_allowed = project_state_router.allowed_reporter_host_ids

    def fixture_allowed(ctx: Any = None) -> frozenset[str]:
        if ctx is env.ctx:
            return frozenset({PROJECT_REPORTER_ID})
        return real_allowed(ctx)

    env.monkeypatch.setattr(project_state_router, "allowed_reporter_host_ids", fixture_allowed)
    env.scratch["reports_before"] = dict(env.ctx.stores.report_store)


def _verify_project_report(env: MutationEnv, response: Any) -> None:
    payload = response.json()
    assert payload["host_id"] == PROJECT_REPORTER_ID and payload["received"] is True
    store = env.ctx.stores.report_store
    assert PROJECT_REPORTER_ID not in env.scratch["reports_before"]
    assert set(store) == {*env.scratch["reports_before"], PROJECT_REPORTER_ID}
    assert store[PROJECT_REPORTER_ID].document["host_id"] == PROJECT_REPORTER_ID


def _setup_project_report_refusal(env: MutationEnv) -> None:
    env.scratch["reports_before"] = dict(env.ctx.stores.report_store)


def _verify_project_report_refusal(env: MutationEnv, response: Any) -> None:
    assert response.json() == {"detail": "unknown host_id"}
    assert project_state_router.allowed_reporter_host_ids(env.ctx) == frozenset()
    assert env.ctx.stores.report_store == env.scratch["reports_before"]


# ── Page history requests (machinery #3647) ───────────────────────

PAGE_REQUESTS = "/api/state/page-requests/v1/{kind}/{slug}"
PAGE_PARAMS = {"kind": "bio", "slug": "opsec-page"}
_PAGE = "{kind}/{slug}".format(**PAGE_PARAMS)
_REQUEST_ID = "a" * 32


def prepare_page_store(env: MutationEnv, *, full: bool = False) -> None:
    """Keep the filled hourly budget separate from the ordinary fixture inbox."""
    root = env.root / "stores" / ("full-page-inbox" if full else "page-inbox")
    env.monkeypatch.setenv("FLEET_COMMS_MESSAGE_PLANE", "authority")
    env.monkeypatch.setattr(page_life, "default_plane_root", lambda **kwargs: root)
    with AuthorityService(root=root):
        pass


def _setup_page_request(env: MutationEnv, *, full: bool = False, size: int = 1000) -> Prepared:
    prepare_page_store(env, full=full)
    page = {"workflow_sha256": "b" * 64, "steps": []}
    snapshot = {"availability": "ok", "pages": {_PAGE: page}}
    state_helpers.cache_set(page_life_router.snapshot_cache_key(env.ctx), snapshot)
    detail = page_life.project_detail_response(snapshot, kind=PAGE_PARAMS["kind"], slug=PAGE_PARAMS["slug"])
    assert detail is not None
    revision = detail["page"]["request_revision"]
    if full:
        # Fill the real rolling budget with distinct accepted orders, without
        # replacing the limiter or waiting on a clock.
        for index in range(20):
            command = _page_command(action="fault", request_id=f"{index:032x}", revision=revision, words="Check")
            _send_page_request(env.ctx, _PAGE, command, lambda: page)
    before = _page_orders(env.ctx, _PAGE)
    assert len(before) == (20 if full else 0)
    env.scratch["before"] = before
    return Prepared(body={"action": "fault", "request_id": _REQUEST_ID, "revision": revision, "words": "x" * size})


def _verify_page_request(env: MutationEnv, response: Any) -> None:
    orders = _page_orders(env.ctx, _PAGE)
    assert response.json() == {"schema_version": "page-requests.v1", "orders": orders}
    (order,) = orders
    assert order["request_id"] == _REQUEST_ID and order["action"] == "fault"
    assert order["delivery"] == "queued" and "words" not in order


def _verify_page_refusal(env: MutationEnv, response: Any) -> None:
    assert _page_orders(env.ctx, _PAGE) == env.scratch["before"]
    payload = response.json()
    if response.status_code == 403:
        assert payload["reason"] == "invalid_origin"
    elif response.status_code == 422:
        (error,) = payload["detail"]
        assert error["loc"] == ["body", "words"] and error["type"] == "string_too_long"
    else:
        assert payload["detail"] == "hourly_limit"


# ── Observer presence ────────────────────────────────────────────


def _verify_presence(env: MutationEnv, response: Any) -> None:
    del response
    rows = env.ctx.stores.presence_store
    assert any(key[1] == "codex" for key in rows)


# ── Telemetry ────────────────────────────────────────────────────


def _telemetry_rows(env: MutationEnv, filename: str, table: str) -> int:
    path = env.root / "data" / "telemetry" / filename
    with sqlite3.connect(path) as connection:
        return int(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def _verify_tool_timing(env: MutationEnv, response: Any) -> None:
    assert response.json() == {"ok": True}
    assert _telemetry_rows(env, "tool_timings.db", "tool_timings") >= 1


def _verify_module_build(env: MutationEnv, response: Any) -> None:
    assert response.json()["run_id"] == "opsec-module-build"
    assert _telemetry_rows(env, "module_builds.db", "module_build_participants") == 1


RECIPES: dict[str, MutationRecipe] = {
    "POST /api/epics/v1/{stream_id}/claim": MutationRecipe(
        store="fixture epics session-stream DB (ctx.stores.epics_store)",
        expected_statuses=(200,),
        reason="claims a fresh epic lease from a loopback peer",
        path_values={"stream_id": EPIC_CLAIM_STREAM},
        body_factory=_claim_body,
        verify=_verify_claim,
        loopback=True,
    ),
    "POST /api/epics/v1/{stream_id}/handoff": MutationRecipe(
        store="fixture epics session-stream DB (ctx.stores.epics_store)",
        expected_statuses=(200,),
        reason="appends a state entry under a planted lease from a loopback peer",
        path_values={"stream_id": EPIC_HANDOFF_STREAM},
        setup=_setup_epic_handoff,
        verify=_verify_epic_handoff,
        loopback=True,
    ),
    "POST /api/epics/v1/{stream_id}/heartbeat": MutationRecipe(
        store="fixture epics session-stream DB (ctx.stores.epics_store)",
        expected_statuses=(200,),
        reason="renews a planted lease from a loopback peer",
        path_values={"stream_id": EPIC_HEARTBEAT_STREAM},
        setup=_setup_epic_heartbeat,
        verify=_verify_epic_heartbeat,
        loopback=True,
    ),
    "POST /api/epics/v1/{stream_id}/release": MutationRecipe(
        store="fixture epics session-stream DB (ctx.stores.epics_store)",
        expected_statuses=(200,),
        reason="releases a planted lease from a loopback peer",
        path_values={"stream_id": EPIC_RELEASE_STREAM},
        setup=_setup_epic_release,
        verify=_verify_epic_release,
        loopback=True,
    ),
    "POST /api/fleet/projects/v1/report": MutationRecipe(
        store="fixture in-memory report store (ctx.stores.report_store)",
        expected_statuses=(200,),
        reason="upserts a loopback report from a synthetic reporter allowlisted for the fixture context",
        body_factory=lambda: _project_report_body(PROJECT_REPORTER_ID),
        setup=_setup_project_report,
        verify=_verify_project_report,
        loopback=True,
    ),
    "POST /api/observer/presence": MutationRecipe(
        store="fixture in-memory presence store (ctx.stores.presence_store)",
        expected_statuses=(200,),
        reason="upserts an observer heartbeat from a loopback peer",
        body_factory=lambda: {"agent": "codex", "status": "working", "task_id": "opsec-presence"},
        verify=_verify_presence,
        loopback=True,
    ),
    "POST /api/telemetry/module-builds": MutationRecipe(
        store="fixture data/telemetry/module_builds.db",
        expected_statuses=(200,),
        reason="ingests one module-build run with one participant",
        body_factory=lambda: {
            "run_id": "opsec-module-build",
            "level": "a1",
            "slug": "opsec-module",
            "swarm_used": False,
            "swarm_note": "opsec synthetic run",
            "source": "opsec-sweep",
            "participants": [{"role": "writer", "agent": "codex"}],
        },
        verify=_verify_module_build,
    ),
    "POST /api/telemetry/tool-timings": MutationRecipe(
        store="fixture data/telemetry/tool_timings.db",
        expected_statuses=(200,),
        reason=(
            "ingests one tool timing row from a direct loopback caller; the write prunes rows "
            "older than the widest read window, so the timing is current"
        ),
        body_factory=lambda: {
            "ts": datetime.now(UTC).isoformat(),
            "tool_name": "opsec_probe",
            "duration_ms": 1,
        },
        verify=_verify_tool_timing,
        loopback=True,
    ),
}

# Routes a coming lu-machinery release removes (machinery #3334). Only these
# recipes may name a route the app no longer serves, so the sweep passes on the
# release before the removal and on the one after it. While a route is served,
# its recipe still runs. Once the removal is adopted, empty this set and delete
# its recipes.
RETIRING_ROUTE_KEYS = frozenset({"POST /api/observer/presence"})


# Expected refusals exercised alongside a route's primary recipe. Each runs
# before the primary (so the fixture's own policy is still in force), is
# scanned like any response, and must leave its store unchanged.
REFUSAL_RECIPES: dict[str, tuple[MutationRecipe, ...]] = {
    "POST /api/fleet/projects/v1/report": (
        MutationRecipe(
            store="fixture in-memory report store (ctx.stores.report_store)",
            expected_statuses=(400,),
            reason=(
                "a fixture context allowlists no reporter host ids by design, so a well-formed "
                "loopback report is refused before the store"
            ),
            body_factory=lambda: _project_report_body(UNLISTED_REPORTER_ID),
            setup=_setup_project_report_refusal,
            verify=_verify_project_report_refusal,
            loopback=True,
        ),
    ),
}


def _page_api(name: str) -> Callable[..., Any]:
    """Require the page request API once machinery supplies the command model."""
    member: object = getattr(page_life, name)
    assert callable(member)
    return member


# The pinned 0.1.153 has no page commands. Register the whole contract with
# the command model, independently of the live routes, so missing routes fail.
if hasattr(page_life, "PageRequest"):
    _page_command = page_life.PageRequest
    _send_page_request = _page_api("send_page_request")
    _page_orders = _page_api("page_orders")
    _page_request = MutationRecipe(
        store="fixture Fleet page inbox",
        expected_statuses=(200,),
        reason="queues one page fault with a note at the character limit",
        path_values=PAGE_PARAMS,
        setup=_setup_page_request,
        verify=_verify_page_request,
        loopback=True,
    )
    RECIPES[f"POST {PAGE_REQUESTS}"] = _page_request
    _refusal = replace(_page_request, verify=_verify_page_refusal)
    REFUSAL_RECIPES[f"POST {PAGE_REQUESTS}"] = (
        replace(_refusal, expected_statuses=(403,), reason="foreign origin", headers={"Origin": "https://example.org"}),
        replace(
            _refusal,
            expected_statuses=(422,),
            reason="oversized note",
            setup=lambda env: _setup_page_request(env, size=1001),
        ),
        replace(
            _refusal,
            expected_statuses=(429,),
            reason="hourly budget exhausted",
            setup=lambda env: _setup_page_request(env, full=True),
        ),
    )
