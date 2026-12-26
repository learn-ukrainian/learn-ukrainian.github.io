"""PR-tier route-wide OPSEC invariant for the Monitor API and dashboards."""

from __future__ import annotations

import asyncio
import fnmatch
import importlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import tomllib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, NoReturn
from urllib.parse import parse_qs, unquote, urlparse

import pytest
from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from lu_machinery.api import (
    delegate_router,
    epics_router,
    fleet_workers_router,
    git_hygiene_router,
    issues_router,
    ops_router,
    opsec_scan,
    route_contracts,
    state_helpers,
)
from lu_machinery.api import main as api_main
from lu_machinery.api.monitor_context import fixture_context
from lu_machinery.docs import catalogue as docs_catalogue
from lu_machinery.fleet_comms import message_plane
from lu_machinery.session_streams.db import SessionStreamDatabase
from starlette.requests import Request

from scripts.project_api import dashboard_helpers
from scripts.wiki import sources_db

from . import mutation_recipes, registry, tracking_issues
from .mutation_recipes import LOOPBACK_BASE_URL, LOOPBACK_CLIENT, MutationEnv

pytestmark = pytest.mark.repo_invariant

KNOWN_LEAKS_PATH = Path(__file__).with_name("known_leaks.toml")
REPO_ROOT = Path(__file__).resolve().parents[3]
# #8542's burn-down is complete: no production known-leak row should exist
# (see known_leaks.toml's header). The sentinel id "opsec-sweep-test-row"
# exists solely so test_known_leak_table_rejects_unmatched_dead_and_expired_rows
# can exercise _validate_known_leaks without pointing at a real emitter
# regression. #13082 removed the temporary model-stats row with lu-machinery
# 0.1.24.
FROZEN_IDS = frozenset({"opsec-sweep-test-row"})
# No production approved exemption exists since the machinery pages left this
# checkout (dashboards/work.html carried the only one). This sentinel id exists
# solely so the exemption tests can exercise _validate_approved_exemptions.
FROZEN_EXEMPTION_IDS = frozenset({"opsec-sweep-test-exemption"})
PATH_CANARY = "opsec-fixture-canary"
HOST_ALIAS_CANARY = "opsec-host-alias"
# The real host name an operator's MONITOR_OCCUPANCY_HOST_IDS mapping stands
# for. HOST_ID_CANARY (below) is the opaque label real dashboards are
# designed to echo publicly, so it is deliberately never a scan canary; only
# HOST_ALIAS_CANARY is treated as a leak everywhere in this sweep.
HOST_ID_CANARY = "opsec-host-id"
MAX_SWEEP_SECONDS = 60.0
# Captured at import, before ``isolated_fixture`` patches ``sqlite3.connect``:
# the alias a module-local ``from sqlite3 import connect`` would hold.
_CAPTURED_SQLITE_CONNECT = sqlite3.connect


@dataclass(frozen=True)
class IsolatedFixture:
    root: Path
    canaries: tuple[str, ...]


def _request_scope(path: str = "/") -> dict[str, Any]:
    return {
        "type": "http",
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "headers": [],
        "server": ("testserver", 80),
        "client": ("testclient", 123),
        "root_path": "",
        "state": {},
    }


def _deny_subprocess(*_args: Any, **_kwargs: Any) -> None:
    raise AssertionError("OPSEC sweep fixture forbids subprocess execution")


def _deny_network(*_args: Any, **_kwargs: Any) -> None:
    raise AssertionError("OPSEC sweep fixture forbids network execution")


def _sqlite_database_path(database: Any, *, uri: bool) -> Path | None:
    """Resolve a sqlite database argument to a filesystem path when it has one."""
    if isinstance(database, os.PathLike):
        database = os.fspath(database)
    if isinstance(database, bytes):
        database = os.fsdecode(database)
    if not isinstance(database, str):
        return None
    # ``""`` is SQLite's private, delete-on-close temporary database.
    if database in {"", ":memory:"}:
        return None
    if uri and database.startswith("file:"):
        parsed = urlparse(database)
        if parsed.path == ":memory:" or "memory" in parse_qs(parsed.query).get("mode", []):
            return None
        if parsed.path:
            database = unquote(parsed.path)
    return Path(database).expanduser().resolve()


def _deny_real_database_connect(root: Path, original_connect: Any) -> Any:
    def connect(database: Any, *args: Any, **kwargs: Any) -> Any:
        uri = kwargs.get("uri", args[6] if len(args) > 6 else False)
        database_path = _sqlite_database_path(database, uri=bool(uri))
        if database_path is not None and root not in (database_path, *database_path.parents):
            raise AssertionError("OPSEC sweep fixture forbids real database access")
        return original_connect(database, *args, **kwargs)

    return connect


_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_PATH_MUTATION_EVENTS = {
    # audit event -> indexes of the path arguments it mutates
    "os.chmod": (0,),
    "os.chown": (0,),
    "os.link": (0, 1),
    "os.mkdir": (0,),
    "os.remove": (0,),
    "os.rename": (0, 1),
    "os.rmdir": (0,),
    "os.symlink": (0, 1),
    "os.truncate": (0,),
    "os.utime": (0,),
    "shutil.copyfile": (1,),
    "shutil.copytree": (1,),
    "shutil.move": (0, 1),
    "shutil.rmtree": (0,),
}
_SPAWN_EVENTS = frozenset(
    {"os.exec", "os.fork", "os.forkpty", "os.posix_spawn", "os.spawn", "os.system", "subprocess.Popen"}
)


class _MutationSideEffectGuard:
    """Process-wide audit hook that confines mutation requests to the fixture.

    ``sys.addaudithook`` sees every ``open``/rename/remove/spawn/connect and
    every ``sqlite3.connect``, including calls through module-local aliases
    (``from subprocess import Popen``, a ``sqlite3.connect`` captured before
    the fixture patched it) that attribute monkeypatches miss. It is inert until
    :meth:`confine` arms it, and a hook cannot be removed, so it is installed
    once per process.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._root: Path | None = None
        self.violations: list[str] = []

    def __call__(self, event: str, args: tuple[Any, ...]) -> None:
        root = self._root
        if root is None:
            return
        if event == "open":
            path, mode, flags = args
            writing = isinstance(mode, str) and any(char in mode for char in "wax+")
            if writing or (isinstance(flags, int) and flags & _WRITE_FLAGS):
                self._check_path(event, path, root)
        elif event in _PATH_MUTATION_EVENTS:
            for index in _PATH_MUTATION_EVENTS[event]:
                if index < len(args):
                    self._check_path(event, args[index], root)
        elif event in _SPAWN_EVENTS:
            self._deny(f"{event} spawned a process")
        elif event == "sqlite3.connect":
            self._check_database(args[0], root)
        elif event == "socket.connect":
            sock, address = args
            if getattr(sock, "family", None) in {socket.AF_INET, socket.AF_INET6}:
                self._deny(f"socket.connect to {address!r}")

    def _check_path(self, event: str, path: Any, root: Path) -> None:
        if isinstance(path, int) or path is None:
            return
        try:
            resolved = Path(os.fsdecode(path)).expanduser().resolve()
        except (TypeError, ValueError):
            return
        if resolved != root and root not in resolved.parents:
            self._deny(f"{event} outside the fixture root: {resolved}")

    def _check_database(self, database: Any, root: Path) -> None:
        # The audit event carries the database argument but not the ``uri``
        # flag, so a ``file:`` name is read as the URI SQLite would open.
        if isinstance(database, os.PathLike):
            database = os.fspath(database)
        if isinstance(database, bytes):
            database = os.fsdecode(database)
        if not isinstance(database, str):
            self._deny(f"sqlite3.connect with an unrecognized database argument: {type(database).__name__}")
        database_path = _sqlite_database_path(database, uri=database.startswith("file:"))
        if database_path is not None and database_path != root and root not in database_path.parents:
            self._deny(f"sqlite3.connect outside the fixture root: {database_path}")

    def _deny(self, message: str) -> NoReturn:
        self.violations.append(message)
        raise PermissionError(f"OPSEC mutation guard: {message}")

    @contextmanager
    def confine(self, root: Path) -> Iterator[list[str]]:
        with self._lock:
            self.violations = []
            self._root = root
            try:
                yield self.violations
            finally:
                self._root = None


_SIDE_EFFECT_GUARD = _MutationSideEffectGuard()
sys.addaudithook(_SIDE_EFFECT_GUARD)


def _fixture_completed_process(
    args: Any,
    *,
    returncode: int = 0,
    stdout: str = "",
    stderr: str = "",
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=args,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


def _fixture_run_command(args: Any, **_kwargs: Any) -> subprocess.CompletedProcess[str]:
    """Return bounded, non-sensitive results for route-local command seams."""
    # Read-only git calls carry --no-optional-locks (#8874); match the subcommand.
    argv = [str(value) for value in args if value != "--no-optional-locks"]
    if argv[:3] == ["git", "rev-parse", "HEAD"]:
        return _fixture_completed_process(args, stdout=("0" * 40) + "\n")
    if argv[:2] == ["git", "rev-parse"] and any("short" in value for value in argv):
        return _fixture_completed_process(args, stdout=("0" * 9) + "\n")
    if argv[:3] == ["git", "branch", "--show-current"]:
        return _fixture_completed_process(args, stdout="opsec-fixture\n")
    if argv[:1] == ["ps"]:
        return _fixture_completed_process(args, stdout="PID STATE COMMAND\n")
    return _fixture_completed_process(args)


def _fixture_catalogue_git(repo: Path, *args: str) -> NoReturn:
    """Fail exactly as real Git does in the fixture root, which is not a repository."""
    raise subprocess.CalledProcessError(128, ["git", "-C", str(repo), *args])


@pytest.fixture
def isolated_fixture(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> IsolatedFixture:
    """Redirect existing API seams into a canary-planted disposable tree."""
    # pytest may expose a symlinked tmp_path on macOS and a worker-specific
    # ``/tmp/.../popen-gwN`` path on Linux. Resolve once, then use this same
    # canonical root for every fixture seam.
    root = (tmp_path / PATH_CANARY).resolve()
    root.mkdir()
    for relative in ("batch_state", "stores", "curriculum", "dashboards", "data", "logs"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    # The release resolves only the checkout's executable interpreter (no
    # sys.executable fallback); the sweep still denies running it below.
    interpreter = root / ".venv" / "bin" / "python"
    interpreter.parent.mkdir(parents=True)
    interpreter.write_text("", encoding="utf-8")
    interpreter.chmod(0o755)

    # The API cache is process-global, while pytest-xdist gives each worker a
    # different fixture root. Replace the mutable stores rather than allowing
    # a prior test (or a background projection build) to replay another root's
    # logical work ids into this sweep.
    monkeypatch.setattr(state_helpers, "_ttl_cache", {})
    dashboard_helpers._track_cache.clear()
    dashboard_helpers._summary_cache.clear()
    fixture_ctx = fixture_context(root)
    monkeypatch.setattr(api_main.app.state, "ctx", fixture_ctx)
    session_connection = fixture_ctx.stores.session_streams_database.connect()
    session_connection.close()
    session_database = SessionStreamDatabase(root / "stores" / "session-streams.sqlite3")
    legacy_connection = session_database.connect()
    legacy_connection.close()
    handoff_path = root / "batch_state" / "session-handoff.md"
    handoff_path.write_text("fixture handoff\n", encoding="utf-8")
    (root / "scripts" / "config").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "config" / "issue_streams.yaml").write_text(
        "schema_version: issue-streams.v1\nstreams: {}\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("MONITOR_OCCUPANCY_HOST_IDS", f"{HOST_ALIAS_CANARY}={HOST_ID_CANARY}")
    monkeypatch.setenv("LU_MONITOR_HOST_ID", HOST_ID_CANARY)
    monkeypatch.setenv("AGENT_NO_TELEMETRY_FOOTER", "1")
    monkeypatch.setenv("ATLAS_JOB_REGISTRY", str(root / "batch_state" / "atlas-jobs"))

    monkeypatch.setattr(subprocess, "run", _deny_subprocess)
    monkeypatch.setattr(subprocess, "Popen", _deny_subprocess)
    monkeypatch.setattr(socket, "create_connection", _deny_network)

    # These routes intentionally expose read-only local diagnostics, but the
    # sweep must not execute their git/gh/process seams. Return bounded fixture
    # values at the seam so the route exercises its normal response shaping.
    # project_state_collect._git needs no fixture seam of its own: a denied
    # subprocess call raises AssertionError, which
    # project_state_router._collect_missing_local_document's existing broad
    # except already treats as a failed collection, so the route degrades to
    # its documented "unknown" shape without a route-specific stub.
    # NOTE (#7269 step 8): git_hygiene_router._run_git and
    # worktree_containment.primary_checkout_dirty_status are gone. Hygiene
    # routes treat the global denied-subprocess AssertionError as
    # git-unavailable; core_router's
    # existing except around primary_checkout_dirty_status already
    # degrades that collector.
    # A coming machinery release drops GET /api/issues/map together with
    # ``_run_gh`` (machinery #3334), hence ``raising=False``. Delete this stub
    # once that release is adopted.
    monkeypatch.setattr(
        issues_router,
        "_run_gh",
        lambda *_args, **_kwargs: (127, "", "fixture gh unavailable"),
        raising=False,
    )
    # GET /api/ops/v1/alerts reads the host's loopback Alertmanager. The sweep
    # never opens a socket, so the seam returns the route's own unreachable
    # reading and the route still shapes and caches it normally.
    monkeypatch.setattr(
        ops_router,
        "_alerts_reading",
        lambda: {
            "status": "unknown",
            "reason_code": "alertmanager_unreachable",
            "observed_at": "2026-01-01T00:00:00Z",
            "heartbeat": None,
            "alerts": [],
        },
    )
    # GET /api/git/pull-requests reads GitHub through ``gh``; return its own
    # unavailable reading at the seam, as for ``issues_router._run_gh``.
    # Machinery #413 passes the dispatcher task store so a branch suffix is
    # shown only when a record stores that same id. This seam still returns
    # the unavailable reading and does not read the store.
    monkeypatch.setattr(
        git_hygiene_router,
        "compute_pull_requests",
        lambda _project_root, *, tasks_dir=None: git_hygiene_router._unknown_pull_requests(
            "github_unavailable", "2026-01-01T00:00:00Z"
        ),
    )
    # NOTE (#7413): epics graph audit sidecars and spawn workers are isolated
    # so the sweep never reads/writes host cache or spawns refresh jobs.
    _idle_refresh = {
        "schema_version": 1,
        "run_id": None,
        "phase": "idle",
        "requested_at": None,
        "started_at": None,
        "last_outcome": "none",
        "last_outcome_at": None,
        "failure_code": None,
        "cooldown_until": None,
    }
    monkeypatch.setattr(epics_router.audit, "read_cache", lambda max_age_s: None)
    monkeypatch.setattr(epics_router.audit, "schedule_refresh", lambda force=False: dict(_idle_refresh))
    monkeypatch.setattr(epics_router.audit, "read_refresh_state", lambda: dict(_idle_refresh))
    # GET /api/knowledge/find reads Git's index of the live repository root;
    # the fixture root has none, so the route takes its typed-503 path.
    monkeypatch.setattr(docs_catalogue, "git", _fixture_catalogue_git)
    monkeypatch.setattr(api_main, "build_repository_authority", lambda **_kwargs: None)

    # The route sweep also traverses diagnostics that import their own local
    # stores outside ``lu_machinery.api``. Repoint those module-level paths before
    # installing the global guard, so missing fixture state is handled by each
    # route's documented empty/read-only envelope instead of as a 500.
    importlib.import_module("wiki.state")
    for module_name, module in tuple(sys.modules.items()):
        if module is None or not module_name.startswith(("lu_machinery.telemetry", "wiki")):
            continue
        for name, value in tuple(vars(module).items()):
            if not isinstance(value, Path) or not value.is_absolute():
                continue
            if not any(token in name.upper() for token in ("DB", "PROGRESS", "STATE")):
                continue
            replacement = root / "stores" / module_name.replace(".", "_") / name.lower()
            replacement.parent.mkdir(parents=True, exist_ok=True)
            if value.is_dir() or value.suffix == "":
                replacement.mkdir(parents=True, exist_ok=True)
            monkeypatch.setattr(module, name, replacement)

    # This is the fixture-level backstop for any future search entry point that
    # misses a module-local path seam. Connections inside the disposable root
    # remain valid for the other isolated stores.
    monkeypatch.setattr(
        sqlite3,
        "connect",
        _deny_real_database_connect(root, sqlite3.connect),
    )

    dashboards_root = root / "dashboards"

    # Facade/status readers retain imported references to the resolver;
    # redirect every such reference into the disposable tree instead of
    # consulting the retired local plane. The resolver's own module global
    # no longer needs a setattr seam (#7269 step 5): default_plane_root
    # honors the documented FLEET_COMMS_ROOT operator override, which the
    # migrated comms routes and every still-unmigrated internal caller
    # (read_plane_status in fleet/runtime routers) resolve through.
    isolated_plane_root = root / "stores" / "fleet-comms"
    isolated_plane_root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("FLEET_COMMS_ROOT", str(isolated_plane_root))

    def isolated_plane_resolver(repo_root: Path | None = None) -> Path:
        del repo_root
        return isolated_plane_root

    for module_name, module in tuple(sys.modules.items()):
        if not module_name.startswith(("lu_machinery.api", "scripts.project_api")) or module is None:
            continue
        if "default_plane_root" in vars(module):
            monkeypatch.setattr(module, "default_plane_root", isolated_plane_resolver)
        if "build_repository_authority" in vars(module):
            monkeypatch.setattr(module, "build_repository_authority", lambda **_kwargs: None)

    dashboards_root.mkdir(parents=True, exist_ok=True)
    for filename in ("index.html", "artifacts.html"):
        (dashboards_root / filename).write_text("<html><body>synthetic artifacts</body></html>\n", encoding="utf-8")
    # The product pages live in the product package (C-4687); scan them.
    shutil.copytree(
        Path(__file__).resolve().parents[3] / "scripts" / "project_api" / "static",
        dashboards_root,
        dirs_exist_ok=True,
    )

    # Snapshot routes serve only what the lifespan writer collected; the sweep's
    # TestClient runs no lifespan, so collect once here and scan real payloads
    # instead of the "snapshot not ready" 503.
    for snapshot in (
        delegate_router.active_snapshot(fixture_ctx),
        delegate_router.recent_snapshot(fixture_ctx),
        fleet_workers_router.workers_snapshot(fixture_ctx),
    ):
        snapshot.refresh()

    # The source and the injected seams must both carry the planted canary
    # before any response is considered safe to scan.
    assert root == fixture_ctx.roots.project_root
    assert HOST_ALIAS_CANARY in os.environ["MONITOR_OCCUPANCY_HOST_IDS"]
    assert os.environ["LU_MONITOR_HOST_ID"] == HOST_ID_CANARY
    assert PATH_CANARY in str(fixture_ctx.roots.project_root)
    assert PATH_CANARY in str(fixture_ctx.roots.effective_roots["audit"])
    assert PATH_CANARY in str(message_plane.default_plane_root())

    return IsolatedFixture(
        root=root,
        canaries=(PATH_CANARY, HOST_ALIAS_CANARY),
    )


def _load_known_leaks() -> list[dict[str, str]]:
    payload = tomllib.loads(KNOWN_LEAKS_PATH.read_text(encoding="utf-8"))
    rows = payload.get("known_leaks", [])
    assert isinstance(rows, list), "known_leaks.toml must contain [[known_leaks]] rows"
    return rows


def _matches(value: str, pattern: str) -> bool:
    """Match glob rows while preserving literal JSON path brackets."""
    return value == pattern or fnmatch.fnmatchcase(value, pattern)


def _validate_known_leaks(rows: list[dict[str, str]], findings: list[opsec_scan.Finding]) -> None:
    ids = [row.get("id") for row in rows]
    assert all(isinstance(row_id, str) and row_id for row_id in ids), "every known leak needs a non-empty id"
    assert len(ids) == len(set(ids)), "known leak ids must be unique"
    assert set(ids) <= FROZEN_IDS, "adding a known leak requires editing FROZEN_IDS in the same diff"

    matches: dict[str, list[opsec_scan.Finding]] = {row_id: [] for row_id in ids if row_id is not None}
    unmatched: list[opsec_scan.Finding] = []
    for finding in findings:
        row_matches = [
            row
            for row in rows
            if _matches(finding.operation, row.get("operation", ""))
            and _matches(finding.field_path, row.get("field", ""))
        ]
        if not row_matches:
            unmatched.append(finding)
            continue
        for row in row_matches:
            matches[row["id"]].append(finding)

    assert not unmatched, "unhandled OPSEC findings: " + json.dumps(
        [finding.as_dict() for finding in unmatched], sort_keys=True
    )
    dead = [row_id for row_id, row_findings in matches.items() if not row_findings]
    assert not dead, f"known leak rows no longer match findings: {sorted(dead)}"

    today = date.today()
    latest_allowed = today + timedelta(days=30)
    tracking = tracking_issues.load_tracking_issues()
    for row in rows:
        expiry = date.fromisoformat(row["expiry"])
        assert expiry > today, f"known leak row expired: {row['id']}"
        assert expiry <= latest_allowed, f"known leak expiry exceeds 30 days: {row['id']}"
        assert row.get("owner"), f"known leak row has no owner: {row['id']}"
        assert row.get("operation"), f"known leak row has no operation: {row['id']}"
        assert row.get("field"), f"known leak row has no field: {row['id']}"
        tracking_issues.assert_cites_open_issue(
            f"known leak row {row['id']}", row.get("issue"), row["expiry"], tracking
        )


def _load_approved_exemptions() -> list[dict[str, str]]:
    payload = tomllib.loads(KNOWN_LEAKS_PATH.read_text(encoding="utf-8"))
    rows = payload.get("approved_exemptions", [])
    assert isinstance(rows, list), "known_leaks.toml must contain [[approved_exemptions]] rows"
    return rows


def _validate_approved_exemptions(
    rows: list[dict[str, str]], findings: list[opsec_scan.Finding]
) -> list[opsec_scan.Finding]:
    """Filter out findings covered by a still-valid, ADR-backed exemption.

    Unlike a ``known_leaks`` row, an approved exemption never expires: it
    stays valid only as long as its cited ADR file still exists and the
    finding it excuses still matches. Anything left over is passed on to
    ``_validate_known_leaks`` for the ordinary burn-down accounting.

    ``operation``/``field`` alone identify a whole response leaf (a dashboard
    file is scanned as one ``body`` leaf), so a row must also pin the exact
    scanner ``kind`` and ``token`` it excuses via plain equality, never a
    glob. Any other finding sharing that operation/field — a new leak, or the
    cited leak's token replaced with a different one — is left in
    ``remaining`` and must be caught by ``_validate_known_leaks`` instead.
    """
    ids = [row.get("id") for row in rows]
    assert all(isinstance(row_id, str) and row_id for row_id in ids), "every approved exemption needs a non-empty id"
    assert len(ids) == len(set(ids)), "approved exemption ids must be unique"
    assert set(ids) <= FROZEN_EXEMPTION_IDS, (
        "adding an approved exemption requires editing FROZEN_EXEMPTION_IDS in the same diff"
    )

    remaining: list[opsec_scan.Finding] = []
    matched: dict[str, int] = dict.fromkeys(ids, 0)
    for finding in findings:
        row_matches = [
            row
            for row in rows
            if _matches(finding.operation, row.get("operation", ""))
            and _matches(finding.field_path, row.get("field", ""))
            and finding.kind == row.get("kind")
            and finding.token == row.get("token")
        ]
        if not row_matches:
            remaining.append(finding)
            continue
        for row in row_matches:
            matched[row["id"]] += 1

    for row in rows:
        assert row.get("adr"), f"approved exemption row has no adr citation: {row['id']}"
        assert row.get("reason"), f"approved exemption row has no reason: {row['id']}"
        assert row.get("operation"), f"approved exemption row has no operation: {row['id']}"
        assert row.get("field"), f"approved exemption row has no field: {row['id']}"
        assert row.get("kind"), f"approved exemption row has no kind: {row['id']}"
        assert row.get("token"), f"approved exemption row has no token: {row['id']}"
        adr_path = REPO_ROOT / row["adr"]
        assert adr_path.is_file(), f"approved exemption {row['id']} cites a missing ADR: {row['adr']}"
        assert matched[row["id"]], f"approved exemption row no longer matches a finding: {row['id']}"

    return remaining


def _path_for_record(record: registry.ExerciseRecord) -> str:
    path = record.path_template
    for name, value in record.path_params().items():
        path = path.replace("{" + name + "}", value)
    return path


def _response_payload(response: Any) -> Any:
    content_type = response.headers.get("content-type", "")
    if "json" in content_type:
        try:
            return response.json()
        except ValueError:
            pass
    try:
        return response.text
    except UnicodeDecodeError:
        return response.content


def _scan_response(
    record: registry.ExerciseRecord, response: Any, canaries: tuple[str, ...]
) -> list[opsec_scan.Finding]:
    payload = _response_payload(response)
    return opsec_scan.scan_response(
        record.key,
        body=payload,
        headers=dict(response.headers),
        canaries=canaries,
    )


def _assert_unlisted_schema_hidden_route_fails_the_denominator(monkeypatch: pytest.MonkeyPatch) -> None:
    """A new schema-hidden APIRoute fails until it is swept or explicitly exempt.

    The probe is mounted through ``include_router``, the same way the app
    serves its APIRoutes. Restoring ``router.routes`` drops it again.
    """
    path = "/opsec-schema-hidden-probe"
    key = f"GET {path}"
    original_exempt = registry.FRAMEWORK_EXEMPT_OPERATIONS
    original_routes = list(api_main.app.router.routes)
    probe = APIRouter()

    @probe.get(path, include_in_schema=False)
    def opsec_schema_hidden_probe() -> dict[str, bool]:
        return {"ok": True}

    api_main.app.include_router(probe)
    try:
        hidden = {operation.key for operation in registry.enumerate_schema_hidden_api_operations(api_main.app)}
        swept = {operation.key for operation in registry.enumerate_http_operations(api_main.app)}
        assert key in hidden
        assert key in swept
        with pytest.raises(AssertionError, match="opsec-schema-hidden-probe"):
            registry.assert_frozen_denominator(api_main.app)

        monkeypatch.setattr(
            registry,
            "FRAMEWORK_EXEMPT_OPERATIONS",
            (*original_exempt, registry.Operation("GET", path)),
        )
        swept_after = {operation.key for operation in registry.enumerate_http_operations(api_main.app)}
        exempt_after = {operation.key for operation in registry.enumerate_framework_exemptions(api_main.app)}
        assert key not in swept_after
        assert key in exempt_after
        registry.assert_frozen_denominator(api_main.app)
        records = registry.build_registry(api_main.app)
        assert key not in {record.key for record in records}
    finally:
        monkeypatch.setattr(registry, "FRAMEWORK_EXEMPT_OPERATIONS", original_exempt)
        api_main.app.router.routes[:] = original_routes

    registry.assert_frozen_denominator(api_main.app)


def _assert_hidden_methods_outside_openapi_fail_the_denominator() -> None:
    """HEAD, OPTIONS, TRACE, CONNECT, and PROPFIND stay in the HTTP inventory."""
    methods = ("HEAD", "OPTIONS", "TRACE", "CONNECT", "PROPFIND")
    original_routes = list(api_main.app.router.routes)
    probe = APIRouter()
    for method in methods:
        probe.add_api_route(
            f"/opsec-hidden-{method.lower()}",
            lambda: {"ok": True},
            methods=[method],
            include_in_schema=False,
        )
    api_main.app.include_router(probe)
    try:
        swept = {operation.key for operation in registry.enumerate_http_operations(api_main.app)}
        for method in methods:
            key = f"{method} /opsec-hidden-{method.lower()}"
            assert key in swept
        with pytest.raises(AssertionError, match="opsec-hidden-head"):
            registry.assert_frozen_denominator(api_main.app)
    finally:
        api_main.app.router.routes[:] = original_routes

    registry.assert_frozen_denominator(api_main.app)


def _assert_mounted_hidden_route_keeps_the_mount_prefix() -> None:
    """A hidden route under a mount is inventoried at the path the app serves."""
    mount_path = "/opsec-review-mount"
    key = f"GET {mount_path}/docs"
    original_routes = list(api_main.app.router.routes)
    child = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    probe = APIRouter()

    @probe.get("/docs", include_in_schema=False)
    def opsec_mounted_hidden_docs() -> dict[str, bool]:
        return {"ok": True}

    child.include_router(probe)
    api_main.app.mount(mount_path, child)
    try:
        hidden = {operation.key for operation in registry.enumerate_schema_hidden_api_operations(api_main.app)}
        swept = {operation.key for operation in registry.enumerate_http_operations(api_main.app)}
        exempt = {operation.key for operation in registry.enumerate_framework_exemptions(api_main.app)}
        assert key in hidden
        assert key in swept
        assert key not in exempt
        with pytest.raises(AssertionError, match="opsec-review-mount/docs"):
            registry.assert_frozen_denominator(api_main.app)
    finally:
        api_main.app.router.routes[:] = original_routes

    registry.assert_frozen_denominator(api_main.app)


def _assert_filtered_walk_still_fails_the_denominator(monkeypatch: pytest.MonkeyPatch) -> None:
    """Dropping schema-hidden kinds from the sweep walk leaves the denominator red."""
    path = "/opsec-schema-hidden-filter-probe"
    key = f"GET {path}"
    original_routes = list(api_main.app.router.routes)
    real_walk = registry._walk_routes
    probe = APIRouter()

    @probe.get(path, include_in_schema=False)
    def opsec_schema_hidden_filter_probe() -> dict[str, bool]:
        return {"ok": True}

    def drop_schema_hidden(node: Any, prefix: str = "") -> Any:
        for kind, operation in real_walk(node, prefix):
            if kind != "http-schema-hidden":
                yield kind, operation

    api_main.app.include_router(probe)
    monkeypatch.setattr(registry, "_walk_routes", drop_schema_hidden)
    try:
        swept = {operation.key for operation in registry.enumerate_http_operations(api_main.app)}
        census = {operation.key for operation in registry.census_schema_hidden_api_operations(api_main.app)}
        assert key not in swept
        assert key in census
        with pytest.raises(AssertionError, match="opsec-schema-hidden-filter-probe"):
            registry.assert_frozen_denominator(api_main.app)
    finally:
        monkeypatch.setattr(registry, "_walk_routes", real_walk)
        api_main.app.router.routes[:] = original_routes

    registry.assert_frozen_denominator(api_main.app)


def test_route_registry_matches_openapi_and_classifies_every_operation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    records = registry.build_registry(api_main.app)
    matched = registry.accepted_denominator(
        registry.enumerate_http_operations(api_main.app),
        registry.enumerate_websocket_routes(api_main.app),
    )
    assert len(records) == matched.http_count + matched.websocket_count
    assert registry.unrecorded_operations(api_main.app, records) == []
    assert registry.enumerate_framework_exemptions(api_main.app) == tuple(sorted(registry.FRAMEWORK_EXEMPT_OPERATIONS))
    assert "GET /metrics" in {operation.key for operation in registry.FRAMEWORK_EXEMPT_OPERATIONS}
    hidden = set(registry.enumerate_schema_hidden_api_operations(api_main.app))
    swept = set(registry.enumerate_http_operations(api_main.app))
    exempt = set(registry.FRAMEWORK_EXEMPT_OPERATIONS)
    assert hidden == set(registry.census_schema_hidden_api_operations(api_main.app))
    assert hidden <= swept | exempt
    assert not (swept & exempt)
    _assert_unlisted_schema_hidden_route_fails_the_denominator(monkeypatch)
    _assert_hidden_methods_outside_openapi_fail_the_denominator()
    _assert_mounted_hidden_route_keeps_the_mount_prefix()
    _assert_filtered_walk_still_fails_the_denominator(monkeypatch)
    assert {record.classification for record in records} >= {"read", "mutation", "stream"}
    by_key = {record.key: record for record in records}
    assert {"GET /api/sources/search_text"} == registry.FIXTURE_EMPTY_ROUTE_KEYS
    for key in registry.FIXTURE_EMPTY_ROUTE_KEYS:
        assert by_key[key].fixture == "isolated"
        assert by_key[key].expected_statuses == (200,)
    find_record = by_key["GET /api/knowledge/find"]
    assert find_record.expected_statuses == (503,)
    assert find_record.expected_detail == {"code": "CalledProcessError", "message": "request rejected"}
    assert find_record.reason
    assert (
        route_contracts.contract_for_route("/api/session-streams/v1/status/{stream_id}").response_schema_version
        == "session-streams.v3"
    )
    assert route_contracts.contract_for_route("/api/orient").response_schema_version == "orient.v2"
    for record in records:
        if record.fixture == "skip":
            assert record.owner and record.reason and record.expiry


def test_adoption_snapshot_refresh_requires_explicit_generation(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Defect class: ordinary tests regenerate a stale snapshot or accept malformed snapshot JSON."""
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert isinstance(pyproject, dict)
    tool_cfg = pyproject.get("tool")
    assert isinstance(tool_cfg, dict)
    machinery_cfg = tool_cfg.get("lu-machinery")
    assert isinstance(machinery_cfg, dict)
    adoption_snapshot = machinery_cfg.get("adoption-snapshot")
    assert isinstance(adoption_snapshot, dict)
    assert adoption_snapshot == {
        "module": "tests.api.opsec_sweep.registry",
        "output": "tests/api/opsec_sweep/route_snapshot.json",
    }
    committed_snapshot = REPO_ROOT / adoption_snapshot["output"]
    assert committed_snapshot == registry.ROUTE_SNAPSHOT_PATH
    committed_denominator = registry.load_route_snapshot(committed_snapshot)
    assert committed_denominator == registry.measure_route_snapshot(api_main.app)
    rendered = registry.render_route_snapshot(api_main.app)

    # Malformed or non-regular snapshot files must fail closed.
    missing = tmp_path / "missing.json"
    with pytest.raises(AssertionError, match="not a regular file"):
        registry.load_route_snapshot(missing)
    symlink_target = tmp_path / "target.json"
    symlink_target.write_text(rendered, encoding="utf-8")
    symlink_snapshot = tmp_path / "link.json"
    symlink_snapshot.symlink_to(symlink_target)
    with pytest.raises(AssertionError, match="not a regular file"):
        registry.load_route_snapshot(symlink_snapshot)
    for bad_name, bad_text, pattern in (
        ("bad_json.json", "{not json", "unreadable"),
        ("deep_json.json", "[" * 20 + "]" * 20, "unreadable"),
        ("list_top.json", "[]", "must be a JSON object"),
        ("missing_key.json", json.dumps({"http_count": 1, "websocket_count": 0}), "must be a JSON object"),
        ("dup_key.json", '{"http_count": 1, "http_count": 2, "websocket_count": 0, "sha256": "' + "0" * 64 + '"}', "unreadable"),
        ("extra_key.json", json.dumps({"http_count": 1, "websocket_count": 0, "sha256": "0" * 64, "extra": 1}), "must be a JSON object"),
        ("bool_count.json", json.dumps({"http_count": True, "websocket_count": 0, "sha256": "0" * 64}), "http_count"),
        ("neg_ws.json", json.dumps({"http_count": 1, "websocket_count": -1, "sha256": "0" * 64}), "websocket_count"),
        ("bad_sha.json", json.dumps({"http_count": 1, "websocket_count": 0, "sha256": "not-a-sha"}), "sha256"),
    ):
        bad_file = tmp_path / bad_name
        bad_file.write_text(bad_text, encoding="utf-8")
        with pytest.raises(AssertionError, match=pattern):
            registry.load_route_snapshot(bad_file)

    fixture_snapshot = tmp_path / "route_snapshot.json"
    fixture_snapshot.write_text(rendered, encoding="utf-8")
    initial_bytes = fixture_snapshot.read_bytes()
    initial_denominator = registry.load_route_snapshot(fixture_snapshot)
    monkeypatch.setattr(registry, "ROUTE_SNAPSHOT_PATH", fixture_snapshot)

    original_routes = list(api_main.app.router.routes)
    original_schema = api_main.app.openapi_schema
    probe = APIRouter()

    @probe.get("/api/opsec-adoption-snapshot-probe")
    def opsec_adoption_snapshot_probe() -> dict[str, bool]:
        return {"ok": True}

    api_main.app.include_router(probe)
    api_main.app.openapi_schema = None
    try:
        with pytest.raises(AssertionError, match="Monitor API route denominator is not a reviewed snapshot"):
            registry.assert_frozen_denominator(api_main.app)
        # Ordinary guard failure must never rewrite the snapshot file.
        assert fixture_snapshot.read_bytes() == initial_bytes

        capsys.readouterr()
        assert registry.main() == 0
        generated = capsys.readouterr().out
        # Explicit generator writes only to stdout and leaves files untouched.
        assert fixture_snapshot.read_bytes() == initial_bytes
        parsed = json.loads(generated)
        assert isinstance(parsed, dict)
        assert set(parsed) == {"http_count", "websocket_count", "sha256"}
        assert parsed["http_count"] == initial_denominator.http_count + 1
        assert parsed["websocket_count"] == initial_denominator.websocket_count
        assert parsed["sha256"] != initial_denominator.sha256

        fixture_snapshot.write_text(generated, encoding="utf-8")
        registry.assert_frozen_denominator(api_main.app)
    finally:
        api_main.app.router.routes[:] = original_routes
        api_main.app.openapi_schema = original_schema

    registry.assert_frozen_denominator(api_main.app, snapshot_path=committed_snapshot)


def test_every_mutation_has_a_recipe_or_a_cited_skip() -> None:
    records = registry.build_registry(api_main.app)
    mutations = {record.key: record for record in records if record.classification == "mutation"}
    skipped = {key for key, record in mutations.items() if record.fixture == "skip"}
    assert skipped == set(registry.MUTATION_SKIPS)
    recipes = registry.required_recipes(api_main.app)
    assert set(recipes) | skipped == set(mutations)
    for key, recipe in recipes.items():
        record = mutations[key]
        assert record.fixture == "isolated" and record.store == recipe.store
        assert record.expected_statuses and not any(500 <= status < 600 for status in record.expected_statuses)
    assert set(mutation_recipes.REFUSAL_RECIPES) <= set(mutation_recipes.RECIPES)
    for key, refusals in mutation_recipes.REFUSAL_RECIPES.items():
        for refusal in registry.refusal_records(mutations[key]):
            assert refusal.key == key and refusal.store == mutations[key].store
            assert refusal.expected_statuses and all(400 <= status < 500 for status in refusal.expected_statuses)
        assert len(registry.refusal_records(mutations[key])) == len(refusals)
    report = mutations["POST /api/fleet/projects/v1/report"]
    assert report.expected_statuses == (200,)
    assert [refusal.expected_statuses for refusal in registry.refusal_records(report)] == [(400,)]
    page_key = f"POST {mutation_recipes.PAGE_REQUESTS}"
    page_routes = {record.method: record for record in records if record.path_template == mutation_recipes.PAGE_REQUESTS}
    if page_routes:
        assert set(page_routes) == {"GET", "POST"}
        assert page_routes["GET"].classification == "read" and page_routes["GET"].expected_statuses == (200,)
        assert mutations[page_key].expected_statuses == (200,)
        assert [r.expected_statuses for r in registry.refusal_records(mutations[page_key])] == [(403,), (422,), (429,)]


def test_registry_refuses_a_mutation_without_a_recipe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delitem(mutation_recipes.RECIPES, "POST /api/telemetry/module-builds")
    with pytest.raises(AssertionError, match="no disposable-store recipe: POST /api/telemetry/module-builds"):
        registry.build_registry(api_main.app)


def _skip_module_builds(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    state: str,
    checked_on: date,
) -> None:
    tracking = tmp_path / "tracking_issues.toml"
    tracking.write_text(f'checked_on = "{checked_on.isoformat()}"\n[issues]\n8542 = "{state}"\n', encoding="utf-8")
    monkeypatch.setattr(tracking_issues, "TRACKING_ISSUES_PATH", tracking)
    monkeypatch.delitem(mutation_recipes.RECIPES, "POST /api/telemetry/module-builds")
    monkeypatch.setitem(
        registry.MUTATION_SKIPS,
        "POST /api/telemetry/module-builds",
        registry.MutationSkip(
            owner="monitor-telemetry",
            reason="synthetic skip for the closed-issue forcing function",
            expiry=(date.today() + timedelta(days=7)).isoformat(),
            issue=8542,
        ),
    )


def test_registry_accepts_a_skip_citing_an_open_issue(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _skip_module_builds(monkeypatch, tmp_path, state="open", checked_on=date.today())
    records = {record.key: record for record in registry.build_registry(api_main.app)}
    assert records["POST /api/telemetry/module-builds"].fixture == "skip"
    assert records["POST /api/telemetry/module-builds"].as_dict()["skip"]["issue"] == 8542


def test_registry_fails_a_skip_citing_a_closed_issue(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _skip_module_builds(monkeypatch, tmp_path, state="closed", checked_on=date.today())
    with pytest.raises(AssertionError, match="cites closed issue #8542"):
        registry.build_registry(api_main.app)


def test_registry_fails_a_skip_renewed_without_refreshing_issue_states(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _skip_module_builds(monkeypatch, tmp_path, state="open", checked_on=date.today() - timedelta(days=40))
    with pytest.raises(AssertionError, match="refresh_opsec_tracking_issues"):
        registry.build_registry(api_main.app)


def test_tracking_issues_list_exactly_the_cited_issues() -> None:
    cited = {skip.issue for skip in registry.MUTATION_SKIPS.values()}
    cited.update(int(row["issue"]) for row in _load_known_leaks())
    tracking = tracking_issues.load_tracking_issues()
    tracking_issues.assert_no_dead_entries(cited, tracking)
    assert cited <= set(tracking.states)


def test_mutation_guard_confines_writes_spawns_and_connects(tmp_path: Path) -> None:
    root = (tmp_path / "fixture-root").resolve()
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    with _SIDE_EFFECT_GUARD.confine(root) as violations:
        (root / "inside.txt").write_text("ok", encoding="utf-8")
        (root / "inside.txt").rename(root / "moved.txt")
        with pytest.raises(PermissionError, match="outside the fixture root"):
            (outside / "escaped.txt").write_text("no", encoding="utf-8")
        with pytest.raises(PermissionError, match="outside the fixture root"):
            (root / "moved.txt").rename(outside / "moved.txt")
        with pytest.raises(PermissionError, match="spawned a process"):
            os.system("true")
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            with pytest.raises(PermissionError, match=r"socket\.connect"):
                probe.connect(("127.0.0.1", 9))
        finally:
            probe.close()
        assert (root / "moved.txt").read_text(encoding="utf-8") == "ok"
    assert len(violations) == 4
    assert not (outside / "escaped.txt").exists()
    # Disarmed outside ``confine``: ordinary test code is unaffected.
    (outside / "after.txt").write_text("ok", encoding="utf-8")


def test_mutation_guard_confines_sqlite_through_a_captured_alias(
    isolated_fixture: IsolatedFixture, tmp_path: Path
) -> None:
    # The fixture's ``sqlite3.connect`` patch cannot see a previously captured
    # alias; only the ``sqlite3.connect`` audit event does.
    assert sqlite3.connect is not _CAPTURED_SQLITE_CONNECT
    root = isolated_fixture.root
    outside = tmp_path / "outside.db"
    assert root not in outside.resolve().parents

    class _BytesPath:
        def __fspath__(self) -> bytes:
            return os.fsencode(outside)

    escapes: tuple[tuple[Any, dict[str, Any]], ...] = (
        (outside, {}),
        (str(outside), {}),
        (os.fsencode(outside), {}),
        (_BytesPath(), {}),
        (outside.as_uri() + "?mode=rwc", {"uri": True}),
        (f"file:{outside}?cache=shared", {"uri": True}),
    )
    with _SIDE_EFFECT_GUARD.confine(root) as violations:
        for database, kwargs in escapes:
            with pytest.raises(PermissionError, match=r"sqlite3\.connect outside the fixture root"):
                _CAPTURED_SQLITE_CONNECT(database, **kwargs)
        with pytest.raises(PermissionError, match=r"sqlite3\.connect outside the fixture root"):
            sqlite3.Connection(str(outside))
        inside = root / "stores" / "guard-probe.sqlite3"
        for database, kwargs in (
            (inside, {}),
            (f"{Path(inside).resolve().as_uri()}?mode=ro", {"uri": True}),
            (":memory:", {}),
            ("", {}),
            ("file:guard-probe?mode=memory&cache=shared", {"uri": True}),
        ):
            connection = _CAPTURED_SQLITE_CONNECT(database, **kwargs)
            try:
                connection.execute("SELECT 1")
            finally:
                connection.close()
    assert len(violations) == len(escapes) + 1
    assert not outside.exists()
    assert inside.is_file()


def test_exercised_read_registry_refuses_unexplained_5xx() -> None:
    records = registry.build_registry(api_main.app)
    unexplained = [
        record.key
        for record in records
        if record.fixture != "skip"
        and record.classification in {"read", "read-side-effect"}
        and any(500 <= status < 600 for status in record.expected_statuses)
        and not record.reason
    ]
    assert unexplained == []


def test_find_exact_outcome_code_matches_real_git_in_a_non_repository(tmp_path: Path) -> None:
    outcome = registry.EXACT_READ_OUTCOMES["GET /api/knowledge/find"]
    with pytest.raises(subprocess.CalledProcessError) as real:
        docs_catalogue.git(tmp_path, "ls-files")
    with pytest.raises(subprocess.CalledProcessError) as fixture:
        _fixture_catalogue_git(tmp_path, "ls-files")
    assert real.value.returncode == fixture.value.returncode == 128
    assert type(real.value).__name__ == type(fixture.value).__name__ == outcome.detail["code"]
    assert outcome.status == 503


def test_family_one_fixture_reaches_orient_git_happy_path(
    isolated_fixture: IsolatedFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api_main, "_run_command", _fixture_run_command)
    client = TestClient(api_main.app, raise_server_exceptions=False)

    orient = client.get("/api/orient", params={"sections": "git"})
    assert orient.status_code == 200
    git_payload = orient.json()["git"]
    assert git_payload["primary_checkout"] == {
        "role": "primary",
        "head_sha": "0" * 40,
        # The fixture denies the status subprocess: unknown, never a clean count.
        "dirty_count": None,
    }
    assert git_payload["cwd_role"] in {"primary", "worktree", "other"}
    encoded = json.dumps(git_payload)
    assert "main_root" not in encoded
    assert "checked_cwd" not in encoded
    assert "data_checkout" not in encoded
    assert isolated_fixture.root.name == PATH_CANARY


def test_registry_reports_a_removed_operation() -> None:
    records = registry.build_registry(api_main.app)
    missing = registry.unrecorded_operations(api_main.app, records[:-1])
    assert missing == [records[-1].key]


def test_known_leak_table_rejects_unmatched_dead_and_expired_rows() -> None:
    row = {
        "id": "opsec-sweep-test-row",
        "operation": "GET /synthetic",
        "field": "body.value",
        "owner": "test-owner",
        "expiry": "2026-09-23",
        "issue": 8542,
    }
    finding = opsec_scan.Finding(
        operation="GET /other",
        field_path="body.value",
        kind="canary",
        token="synthetic",
        start=0,
        end=9,
    )
    with pytest.raises(AssertionError, match="unhandled OPSEC findings"):
        _validate_known_leaks([row], [finding])
    with pytest.raises(AssertionError, match="no longer match"):
        _validate_known_leaks([row], [])

    expired = dict(row)
    expired.update(
        operation="GET /api/synthetic",
        field="body.hosts.opsec-sweep-test-row.host_id",
        expiry=(date.today() - timedelta(days=1)).isoformat(),
    )
    matching = opsec_scan.Finding(
        operation="GET /api/synthetic",
        field_path="body.hosts.opsec-sweep-test-row.host_id",
        kind="canary",
        token="synthetic",
        start=0,
        end=9,
    )
    with pytest.raises(AssertionError, match="expired"):
        _validate_known_leaks([expired], [matching])


def test_approved_exemption_requires_a_matching_finding_and_an_existing_adr() -> None:
    finding = opsec_scan.Finding(
        operation="dashboard:sample.html",
        field_path="body",
        kind="ipv4",
        token="127.0.0.1:8769",
        start=0,
        end=14,
    )

    undeclared = {
        "id": "not-a-frozen-exemption-id",
        "operation": "dashboard:sample.html",
        "field": "body",
        "kind": "ipv4",
        "token": "127.0.0.1:8769",
        "adr": "docs/decisions/ADR-019-work-control-plane.md",
        "reason": "test",
    }
    with pytest.raises(AssertionError, match="FROZEN_EXEMPTION_IDS"):
        _validate_approved_exemptions([undeclared], [finding])

    missing_adr = {
        "id": "opsec-sweep-test-exemption",
        "operation": "dashboard:sample.html",
        "field": "body",
        "kind": "ipv4",
        "token": "127.0.0.1:8769",
        "adr": "docs/decisions/ADR-0000-does-not-exist.md",
        "reason": "test",
    }
    with pytest.raises(AssertionError, match="missing ADR"):
        _validate_approved_exemptions([missing_adr], [finding])

    stale = dict(missing_adr, adr="docs/decisions/ADR-019-work-control-plane.md")
    with pytest.raises(AssertionError, match="no longer matches"):
        _validate_approved_exemptions([stale], [])

    valid = dict(stale)
    unrelated = opsec_scan.Finding(
        operation="GET /other", field_path="body.value", kind="canary", token="x", start=0, end=1
    )
    remaining = _validate_approved_exemptions([valid], [finding, unrelated])
    assert remaining == [unrelated]


def test_approved_exemption_does_not_absorb_a_second_loopback_token_in_the_same_body() -> None:
    """A row pinned to one token must not excuse a different finding sharing its operation/field.

    `dashboard:sample.html` / `body` covers the whole dashboard file as one
    scanned leaf. Before this row pinned `kind`/`token`, any second loopback
    (a new leak, or the cited ADR URL swapped for a different one) sharing
    that operation and field was silently absorbed by the same row.
    """
    known = opsec_scan.Finding(
        operation="dashboard:sample.html",
        field_path="body",
        kind="ipv4",
        token="127.0.0.1:8769",
        start=0,
        end=14,
    )
    second_loopback = opsec_scan.Finding(
        operation="dashboard:sample.html",
        field_path="body",
        kind="ipv4",
        token="127.0.0.1:9769",
        start=200,
        end=214,
    )
    row = {
        "id": "opsec-sweep-test-exemption",
        "operation": "dashboard:sample.html",
        "field": "body",
        "kind": "ipv4",
        "token": "127.0.0.1:8769",
        "adr": "docs/decisions/ADR-019-work-control-plane.md",
        "reason": "test",
    }
    remaining = _validate_approved_exemptions([row], [known, second_loopback])
    assert remaining == [second_loopback]


def test_isolated_fixture_denies_network_and_subprocess(isolated_fixture: IsolatedFixture) -> None:
    del isolated_fixture
    with pytest.raises(AssertionError, match="forbids subprocess"):
        subprocess.run(["git", "status"], timeout=1)
    with pytest.raises(AssertionError, match="forbids subprocess"):
        subprocess.Popen(["git", "status"])
    with pytest.raises(AssertionError, match="forbids network"):
        socket.create_connection(("127.0.0.1", 8765))


def test_isolated_fixture_denies_real_database_access(isolated_fixture: IsolatedFixture) -> None:
    real_db_path = Path(__file__).resolve().parents[3] / "data" / "sources.db"
    assert real_db_path.resolve() not in (
        isolated_fixture.root,
        *isolated_fixture.root.parents,
    )
    connection: sqlite3.Connection | None = None
    try:
        with pytest.raises(PermissionError, match=r"sources\.db"):
            connection = sources_db._open_conn(real_db_path)
    finally:
        if connection is not None:
            connection.close()

    class _BytesPath:
        def __fspath__(self) -> bytes:
            return os.fsencode(real_db_path)

    outside_databases = (
        (real_db_path.as_uri() + "?mode=ro", {"uri": True}),
        (os.fsencode(real_db_path), {}),
        (_BytesPath(), {}),
        ("file::memory:outside.db", {"uri": True}),
    )
    for database, kwargs in outside_databases:
        with pytest.raises(AssertionError, match="forbids real database access"):
            sqlite3.connect(database, **kwargs)

    with sqlite3.connect(":memory:") as connection:
        connection.execute("SELECT 1")
    with sqlite3.connect("file:fixture-memory?mode=memory&cache=shared", uri=True) as connection:
        connection.execute("SELECT 1")


def _exercise_mutations(
    records: tuple[registry.ExerciseRecord, ...],
    isolated_fixture: IsolatedFixture,
    monkeypatch: pytest.MonkeyPatch,
    findings: list[opsec_scan.Finding],
    failures: list[str],
) -> None:
    """Run every mutation recipe against disposable stores, confined to the fixture."""
    client = TestClient(api_main.app, raise_server_exceptions=False)
    loopback_client = TestClient(
        api_main.app,
        base_url=LOOPBACK_BASE_URL,
        raise_server_exceptions=False,
        client=LOOPBACK_CLIENT,
    )
    ctx = api_main.app.state.ctx
    exercised: list[tuple[str, tuple[int, ...]]] = []
    with _SIDE_EFFECT_GUARD.confine(isolated_fixture.root) as violations:
        for primary in records:
            if primary.classification != "mutation" or primary.fixture == "skip":
                continue
            # Refusals first: they assert the fixture's own policy, which a
            # primary recipe's setup may widen for the rest of the sweep.
            for record in (*registry.refusal_records(primary), primary):
                exercised.append((record.key, record.expected_statuses))
                env = MutationEnv(root=isolated_fixture.root, ctx=ctx, monkeypatch=monkeypatch)
                prepared = record.setup(env) if record.setup is not None else None
                if prepared is not None and prepared.body is not None:
                    body, send_body = prepared.body, True
                else:
                    body, send_body = record.body(), record.body_factory is not None
                query = {**record.query, **(prepared.query if prepared is not None else {})}
                response = (loopback_client if record.loopback else client).request(
                    record.method,
                    _path_for_record(record),
                    params=query,
                    headers=dict(record.headers),
                    json=body if send_body else None,
                )
                if response.status_code not in record.expected_statuses:
                    failures.append(f"{record.key} status={response.status_code}")
                elif record.verify is not None:
                    try:
                        record.verify(env, response)
                    except AssertionError as exc:
                        failures.append(f"{record.key} store not mutated as expected: {exc}")
                findings.extend(_scan_response(record, response, isolated_fixture.canaries))
    failures.extend(f"side effect escaped the fixture: {violation}" for violation in violations)
    expected = {(key, recipe.expected_statuses) for key, recipe in registry.required_recipes(api_main.app).items()}
    expected.update(
        (key, recipe.expected_statuses)
        for key, recipes in mutation_recipes.REFUSAL_RECIPES.items()
        for recipe in recipes
    )
    unexercised = sorted(expected - set(exercised))
    failures.extend(f"{key} recipe expecting {statuses} was never exercised" for key, statuses in unexercised)


def _drop_routes(keys: frozenset[str]) -> None:
    """Replace each included router that serves one of ``keys`` with a copy that does not."""
    routes = api_main.app.router.routes
    for index, included in enumerate(list(routes)):
        router = getattr(included, "original_router", None)
        if router is None:
            continue
        prefix = included.include_context.prefix
        kept = [
            route
            for route in router.routes
            if keys.isdisjoint(operation.key for _kind, operation in registry._walk_routes(route, prefix))
        ]
        if len(kept) != len(router.routes):
            api_main.app.include_router(APIRouter(routes=kept), prefix=prefix)
            routes[index] = routes.pop()
    api_main.app.openapi_schema = None


def test_only_retiring_routes_may_leave_the_app_before_their_recipes(
    isolated_fixture: IsolatedFixture, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Defect class: the sweep refuses a release that removed a retiring route, or accepts any other stale recipe."""
    retiring = mutation_recipes.RETIRING_ROUTE_KEYS
    other = "POST /api/telemetry/module-builds"
    assert retiring < set(mutation_recipes.RECIPES) and other not in retiring
    snapshot = tmp_path / "route_snapshot.json"
    monkeypatch.setattr(registry, "ROUTE_SNAPSHOT_PATH", snapshot)
    served = {operation.key for operation in registry.enumerate_http_operations(api_main.app)}
    original_routes = list(api_main.app.router.routes)
    original_schema = api_main.app.openapi_schema
    try:
        _drop_routes(retiring)
        left = {operation.key for operation in registry.enumerate_http_operations(api_main.app)}
        assert left == served - retiring
        snapshot.write_text(registry.render_route_snapshot(api_main.app), encoding="utf-8")
        test_every_mutation_has_a_recipe_or_a_cited_skip()
        failures: list[str] = []
        _exercise_mutations(registry.build_registry(api_main.app), isolated_fixture, monkeypatch, [], failures)
        assert not failures

        _drop_routes(frozenset({other}))
        snapshot.write_text(registry.render_route_snapshot(api_main.app), encoding="utf-8")
        with pytest.raises(AssertionError, match=f"operations the app no longer has: \\['{other}'\\]"):
            registry.build_registry(api_main.app)
    finally:
        api_main.app.router.routes[:] = original_routes
        api_main.app.openapi_schema = original_schema


def test_opsec_route_sweep_isolated_and_bounded(
    isolated_fixture: IsolatedFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = time.perf_counter()
    records = registry.build_registry(api_main.app)
    client = TestClient(api_main.app, raise_server_exceptions=False)
    findings: list[opsec_scan.Finding] = []
    failures: list[str] = []

    # Reads see the pristine fixture; mutations run afterwards so a write can
    # never change what a read record expects.
    for record in records:
        if record.fixture == "skip" or record.classification == "mutation":
            continue
        if record.method == "WEBSOCKET":
            try:
                with client.websocket_connect(_path_for_record(record)) as websocket:
                    payload = websocket.receive_json()
                    findings.extend(
                        opsec_scan.scan_response(
                            record.key,
                            body=payload,
                            headers=dict(websocket.extra_headers),
                            canaries=isolated_fixture.canaries,
                        )
                    )
            except Exception as exc:
                failures.append(f"{record.key} error={type(exc).__name__}")
            continue

        path = _path_for_record(record)
        body = record.body()
        with monkeypatch.context() as read_patch:
            if record.setup is not None:
                record.setup(MutationEnv(root=isolated_fixture.root, ctx=api_main.app.state.ctx, monkeypatch=read_patch))
            reader = client
            if record.loopback:
                reader = TestClient(
                    api_main.app, base_url=LOOPBACK_BASE_URL, client=LOOPBACK_CLIENT, raise_server_exceptions=False
                )
            response = reader.request(
                record.method,
                path,
                params=dict(record.query),
                headers=dict(record.headers),
                json=body if record.body_factory is not None else None,
            )
        if record.expected_statuses and response.status_code not in record.expected_statuses:
            failures.append(f"{record.key} status={response.status_code}")
        if record.key == f"GET {mutation_recipes.PAGE_REQUESTS}":
            assert response.json() == {"schema_version": "page-requests.v1", "orders": []}
        if record.expected_detail is not None:
            payload = _response_payload(response)
            detail = payload.get("detail") if isinstance(payload, dict) else None
            if detail != record.expected_detail:
                failures.append(f"{record.key} detail={detail!r}")
            if str(isolated_fixture.root) in response.text:
                failures.append(f"{record.key} leaked the fixture root path")
        if record.key in registry.FIXTURE_EMPTY_ROUTE_KEYS and response.status_code >= 500:
            failures.append(f"{record.key} real-database failure status={response.status_code}")
        if record.key in registry.FIXTURE_EMPTY_ROUTE_KEYS and response.status_code == 200:
            assert _response_payload(response) == [], f"{record.key} did not return its empty fixture envelope"
        findings.extend(_scan_response(record, response, isolated_fixture.canaries))

    _exercise_mutations(records, isolated_fixture, monkeypatch, findings, failures)

    dashboard_root = isolated_fixture.root / "dashboards"
    for dashboard in sorted(path for path in dashboard_root.rglob("*") if path.is_file()):
        relative = dashboard.relative_to(dashboard_root).as_posix()
        findings.extend(
            opsec_scan.scan_response(
                f"dashboard:{relative}",
                body=dashboard.read_text(encoding="utf-8"),
                headers={},
                canaries=isolated_fixture.canaries,
            )
        )

    elapsed = time.perf_counter() - started
    assert elapsed < MAX_SWEEP_SECONDS, f"OPSEC route sweep exceeded {MAX_SWEEP_SECONDS:.0f}s: {elapsed:.2f}s"
    assert not failures, "exercised route failures: " + ", ".join(sorted(failures))

    # The alias stands for the real host name behind MONITOR_OCCUPANCY_HOST_IDS
    # and must never leave the API, unlike its opaque host_id counterpart
    # (HOST_ID_CANARY, deliberately not a canary here) which dashboards are
    # designed to show. No known-leak or exemption row may excuse this.
    alias_leaks = [finding for finding in findings if finding.token == HOST_ALIAS_CANARY]
    assert not alias_leaks, "host alias canary leaked into a public response: " + json.dumps(
        [finding.as_dict() for finding in alias_leaks], sort_keys=True
    )

    findings = _validate_approved_exemptions(_load_approved_exemptions(), findings)
    _validate_known_leaks(_load_known_leaks(), findings)

    print(
        "opsec sweep: "
        f"records={len(records)} dashboards={len(list(dashboard_root.rglob('*')))} "
        f"findings={len(findings)} known_leaks={len(_load_known_leaks())} elapsed_s={elapsed:.2f}"
    )


def test_error_handlers_do_not_echo_raw_exception_text() -> None:
    raw = "/Users/private/opsec-secret/traceback-value"
    request = Request(_request_scope("/api/opsec-error"))
    server_error = asyncio.run(api_main.global_exception_handler(request, RuntimeError(raw)))
    body = json.loads(server_error.body)
    assert server_error.status_code == 500
    assert body["error"] == "internal_server_error"
    assert body["detail"] == "internal server error"
    assert body["error_id"]
    assert raw not in server_error.body.decode()

    client_error = asyncio.run(
        api_main.http_exception_handler(
            request,
            HTTPException(status_code=400, detail="safe validation message"),
        )
    )
    body = json.loads(client_error.body)
    assert client_error.status_code == 400
    assert body == {
        "error": "http_error",
        "error_id": body["error_id"],
        "detail": "safe validation message",
    }


def test_error_handler_redacts_exception_shaped_http_details() -> None:
    request = Request(_request_scope("/api/opsec-error"))
    response = asyncio.run(
        api_main.http_exception_handler(
            request,
            HTTPException(status_code=500, detail="status_failed: /tmp/opsec-fixture-canary"),
        )
    )
    body = json.loads(response.body)
    assert response.status_code == 500
    assert body["detail"] == "request rejected"
    assert "opsec-fixture-canary" not in response.body.decode()


def test_validation_handler_drops_submitted_values_and_context() -> None:
    request = Request(_request_scope("/api/opsec-validation"))
    error = RequestValidationError(
        [
            {
                "type": "value_error",
                "loc": ("body", "path"),
                "msg": "Value error, /tmp/opsec-fixture-canary",
                "input": "/Users/private/submitted-value",
                "ctx": {"error": ValueError("/Users/private/raw-error")},
            }
        ]
    )
    response = asyncio.run(api_main.request_validation_exception_handler(request, error))
    body = json.loads(response.body)
    assert response.status_code == 422
    assert body["error"] == "validation_error"
    assert body["detail"][0]["msg"] == "request rejected"
    assert "input" not in body["detail"][0]
    assert "ctx" not in body["detail"][0]
    assert "opsec-fixture-canary" not in response.body.decode()
