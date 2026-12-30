"""Installed Monitor must compose fleet and product drill routes in one process.

The child inspects the very app it serves, before starting uvicorn. No public
origin-debug endpoint exists. Only the context is replaced with fixture stores;
routers and handlers are the configured installed app's real contribution.
Lifespan is disabled to avoid background refreshes and external services.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

import pytest

pytestmark = pytest.mark.reads_content

# Packet step 7: fleet routes first, then the product contribution.
ROUTES = {
    "/api/comms/health": ("lu_machinery.api.comms_router", {"db_exists": bool, "queue_depth": int}),
    "/api/fleet/health": ("lu_machinery.api.fleet_router", {"observer": str, "read_only": bool}),
    "/api/delegate/tasks": ("lu_machinery.api.delegate_router", {"tasks": list}),
    "/api/rules": ("lu_machinery.api.rules_router", {}),
    "/api/dashboard/overview": ("scripts.project_api.dashboard_router", {"tracks": list, "totals": dict}),
}

# Machinery 752 unmounts this GET. The installed release still serves it, so the
# child reports absence from the live route table instead of failing the pin.
UNMOUNTED_BY_MACHINERY_752 = frozenset({"/api/comms/health"})

RETIRED_ROUTES = (
    ("GET", "/api/artifacts/html"),
    ("GET", "/api/batch/active"),
    ("GET", "/api/dashboard/track/a1"),
    ("GET", "/api/dashboard/module/a1/hello"),
    ("GET", "/api/telemetry/module-builds"),
    ("GET", "/api/telemetry/module-builds/a1/hello"),
    ("POST", "/api/telemetry/module-builds"),
    ("GET", "/api/site/deployments"),
    ("GET", "/api/sources/search_text?q=hello"),
    ("GET", "/api/state/summary"),
)

_CHILD = """
import inspect
import json
import sys
from pathlib import Path

import uvicorn
from lu_machinery import host_context

# The subprocess must resolve its fixture roots without loading a host binding.
host_context.DEFAULT_PATH = Path(sys.argv[1]) / "absent-host-context.json"

from lu_machinery.api.main import app
from lu_machinery.api.monitor_context import fixture_context

ctx = fixture_context(Path(sys.argv[1]))
app.state.ctx = ctx.with_roots(dashboards_dir=app.state.ctx.roots.dashboards_dir)
paths = json.loads(sys.argv[4])
optional = set(json.loads(sys.argv[5]))
# FastAPI wraps each include_router in an included router whose own entry has
# no path; its effective route contexts carry the full path and the endpoint.
routes = []
for top in app.router.routes:
    contexts = top.effective_route_contexts() if hasattr(top, 'effective_route_contexts') else [top]
    for context in contexts:
        route = getattr(context, 'original_route', context)
        routes.append((getattr(context, 'path', None) or getattr(route, 'path', None), route))
origins = {}
for path in paths:
    matches = [route for route_path, route in routes
               if route_path == path and 'GET' in (getattr(route, 'methods', None) or ())]
    if len(matches) == 0 and path in optional:
        origins[path] = {'absent': True}
        continue
    assert len(matches) == 1, (path, len(matches))
    endpoint = inspect.unwrap(matches[0].endpoint)
    origins[path] = {'module': endpoint.__module__, 'file': inspect.getfile(endpoint)}
Path(sys.argv[2]).write_text(json.dumps(origins), encoding='utf-8')
uvicorn.run(app, fd=int(sys.argv[3]), lifespan='off', log_level='warning')
"""


def test_installed_monitor_does_not_drop_or_shadow_drill_routes(tmp_path: Path, record_property) -> None:
    """Catch missing product mounts and checkout machinery shadowing the release."""
    try:
        release = distribution("lu-machinery")
    except PackageNotFoundError:
        if os.environ.get("CI"):
            pytest.fail("CI must install the locked lu-machinery release for this integration test")
        pytest.skip("requires the installed lu-machinery release")

    checkout = Path(__file__).resolve().parents[2]
    # A fresh primary checkout as the state fixture, not a clone or linked worktree. The
    # release refuses a configured primary whose .git is not a real Git directory (0.1.6).
    state = tmp_path / "state"
    subprocess.run(
        ["git", "init", "-q", str(state)],
        check=True,
        env={key: value for key, value in os.environ.items() if not key.startswith("GIT_")},
        timeout=30,
    )
    origins_path = tmp_path / "origins.json"
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("LEARN_UK", "LU_", "PYTHON", "BACKUP_", "AB_DB_"))
    }
    env.update(
        {
            "LU_PRODUCT_ROOT": str(checkout),
            "LEARN_UKRAINIAN_PRIMARY_REPO_ROOT": str(state),
            "LEARN_UKRAINIAN_STATE_ROOT": str(state),
            "LEARN_UKRAINIAN_CP_AUTHORITY": "sqlite",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    opener = build_opener(ProxyHandler({}))
    with socket.socket() as listener, (tmp_path / "server.log").open("w+") as log:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        port = listener.getsockname()[1]
        assert port != 8765
        child = subprocess.Popen(
            [
                sys.executable,
                "-P",
                "-c",
                _CHILD,
                str(state),
                str(origins_path),
                str(listener.fileno()),
                json.dumps(list(ROUTES)),
                json.dumps(sorted(UNMOUNTED_BY_MACHINERY_752)),
            ],
            cwd=tmp_path,
            env=env,
            pass_fds=(listener.fileno(),),
            stdout=log,
            stderr=log,
        )
        try:
            deadline = time.monotonic() + 60
            while True:
                if child.poll() is not None:
                    log.seek(0)
                    pytest.fail(f"installed Monitor exited before readiness:\n{log.read()}")
                try:
                    with opener.open(f"http://127.0.0.1:{port}/api/fleet/health", timeout=1):
                        break
                except (URLError, TimeoutError):
                    if time.monotonic() >= deadline:
                        pytest.fail("installed Monitor did not become ready within 60 seconds")
                    time.sleep(0.1)

            origins = json.loads(origins_path.read_text(encoding="utf-8"))
            installed_files = {Path(release.locate_file(path)).resolve() for path in release.files or ()}
            for path, (module, shape) in ROUTES.items():
                origin = origins[path]
                if origin.get("absent"):
                    assert path in UNMOUNTED_BY_MACHINERY_752, path
                    record_property(f"origin:{path}", json.dumps({"absent": True}))
                    continue
                assert origin["module"] == module, (path, origin)
                source = Path(origin["file"]).resolve()
                if module.startswith("lu_machinery."):
                    assert source in installed_files, (path, origin)
                    # Not the checkout's in-tree copy; a venv inside the checkout (CI) is the release.
                    assert not source.is_relative_to(checkout / "scripts"), (path, origin)
                else:
                    assert source == checkout / Path(*module.split(".")).with_suffix(".py"), (path, origin)
                record_property(f"origin:{path}", json.dumps(origin, sort_keys=True))
                with opener.open(f"http://127.0.0.1:{port}{path}", timeout=20) as response:
                    assert response.status == 200, path
                    if path == "/api/rules":
                        assert response.headers["X-Rules-Scope"] == "core"
                        assert response.headers["Content-Type"].startswith("text/markdown")
                        assert response.read().decode("utf-8").strip()
                        continue
                    body = json.load(response)
                assert isinstance(body, dict), path
                if path == "/api/fleet/health":
                    assert body["observer"] == "fleet-comms-v1"
                    assert body["read_only"] is True
                for key, expected_type in shape.items():
                    assert key in body and isinstance(body[key], expected_type), (path, key, body)

            for method, path in RETIRED_ROUTES:
                # The empty POST is invalid on the legacy route and cannot create a record.
                data = b"{}" if method == "POST" else None
                headers = {"Content-Type": "application/json"} if data else {}
                request = Request(f"http://127.0.0.1:{port}{path}", data=data, headers=headers, method=method)
                try:
                    with opener.open(request, timeout=20) as response:
                        status = response.status
                except HTTPError as exc:
                    status = exc.code
                    exc.close()
                assert status == 404, (method, path, status)
                record_property(f"retired:{method}:{path}", status)

            pages = {}
            for path in ("/", "/machinery", "/api/health"):
                with opener.open(f"http://127.0.0.1:{port}{path}", timeout=20) as response:
                    assert response.status == 200, path
                    pages[path] = response.read()
                record_property(f"live:{path}", 200)
            assert pages["/"] == pages["/machinery"]
        finally:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)
