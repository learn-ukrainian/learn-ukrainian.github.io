# Local API Server

The playground API is a local development service, not a production web
service. It still needs guardrails because the dashboards poll multiple heavy
filesystem and SQLite endpoints from one browser session.

## Mac Notebook Path

On macOS, `./services.sh` runs in the `notebook` role and never spawns a
local uvicorn or launchd agent. Every action execs the private writer
launcher (`ops/writer-notebook.sh` in the sibling private checkout), which
owns the SSH tunnel to the writer host. If that launcher is missing, the
script fails closed with a hint; set `LU_SERVICES_ROLE=local` to run services
on the Mac itself. Remote delegation has no public defaults — set both
`LU_SERVICES_SSH_HOST` and `LU_SERVICES_REMOTE_ROOT` explicitly.

## Process Model

Normal API commands launch uvicorn in dev-reload mode:

```bash
.venv/bin/python -m uvicorn lu_machinery.api.main:app \
  --host 127.0.0.1 \
  --port 8765 \
  --reload \
  --log-config "$(.venv/bin/python -I -c 'import importlib.util as u; print(u.find_spec("lu_machinery").submodule_search_locations[0])')/api/logging.json"
```

`npm run api` and `npm run api:bg` use this shape. `npm run api:reload`
is an alias for backward compatibility.

`./services.sh start api` and `./services.sh restart api` are the persistent
Monitor API path. They use the immutable release snapshot model (not reload
mode) under a per-user macOS LaunchAgent:

- The managed Python child runs with `-B` and
  `PYTHONDONTWRITEBYTECODE=1`. The environment setting is inherited by
  subprocesses that preserve their parent environment, so runtime imports
  cannot add `__pycache__` files that invalidate the release manifest.
- Label: `com.learn-ukrainian.monitor-api`
- launchd `Program` is `/bin/bash` plus
  `lu_machinery/api/run_monitor_api_supervisor.sh`, which execs the primary
  `.venv/bin/python -m lu_machinery.api.launchd_supervisor`. Binding `Program` to
  the venv interpreter is the LWCR exit-78 trap (#6937, #6941).
- Restart policy: `KeepAlive.SuccessfulExit=false`; the foreground runner turns
  any unexpected API exit, including an unexpected zero exit, into a failed
  launch-agent run.
- Crash-loop protection: `ThrottleInterval=30`, so `launchd` cannot respawn a
  repeatedly failing server faster than once every 30 seconds.
- Operator stop: `./services.sh stop api` disables and unloads the agent before
  the listener is signalled. Because `launchctl bootout` completes
  asynchronously, the supervisor waits up to 12 seconds for launchd to confirm
  removal before reporting a stop failure. The API remains stopped across
  terminal close and login; only a later `start` or `restart` enables it again.

The normal start path installs or reconciles the plist automatically. To
inspect or remove it explicitly, run these commands from the merged primary
checkout (the plist stores an absolute checkout path):

```bash
./services.sh supervise api install
./services.sh supervise api status
./services.sh supervise api uninstall
```

If an older, unsupervised API is already healthy when this change is first
installed, use `./services.sh restart api` once to move it under `launchd`.
`start api` intentionally preserves its existing no-op behavior for a healthy
listener.

Unexpected exits persist a durable record at `.pids/api-last-crash.json` with
the UTC timestamp, normalized exit code, signal when applicable, and the tail
of stderr. It is not cleared by the next start. Runtime logs are:

```text
logs/api.log
logs/api.stderr.log
logs/api.launchd.stdout.log
logs/api.launchd.stderr.log
```

Use `launchctl print "gui/$(id -u)/com.learn-ukrainian.monitor-api"` for
low-level launchd readback. The plist, crash record, and logs are local runtime
state; they must not be committed.

### Recovering a Bytecode-Contaminated Release

Prevention does not make an already-altered release reusable. If the crash
record reports `release manifest verification failed`, first confirm that the
exact failed release contains runtime-created `__pycache__` or `.pyc` files.
Then:

1. Run `./services.sh stop api` and confirm port 8765 has no listener.
2. Confirm that no process has its current working directory inside the exact
   failed SHA directory with `lsof -nP -d cwd`.
3. Move only that exact generated SHA directory out of
   `.runtime/api/releases/` into a recoverable quarantine location. Do not
   delete the release root, weaken verification, or automate deletion after a
   verification failure.
4. Run `./services.sh start api` to build a clean release from `HEAD`.
5. Check `/api/health`, confirm the new release contains no `.pyc` files, and
   run `verify_release()` against the published release.

`dispatch.py dispatch` intentionally warns rather than blocks if the Monitor
API health probe is unreachable. File-based dispatch fallbacks still work and
may be needed to repair the API; the warning names `services.sh status api` and
the crash record as recovery steps.

The FastAPI app also installs `lu_machinery/api/resilience.py` middleware:

- `API_REQUEST_TIMEOUT_S` defaults to 10 seconds and returns 504 on timeout.
- `API_MAX_CONCURRENCY` defaults to 16 in-flight requests per worker and
  returns 503 with `Retry-After` when saturated.
- `API_SLOW_REQUEST_MS` defaults to 500 ms and logs slow HTTP requests.
- `API_SLOW_SQL_MS` defaults to 500 ms and logs slow SQLite calls made through
  `connect_sqlite()`.
- `/api/health` exposes in-flight, saturation, timeout, slow-request, and
  slow-SQL telemetry, plus `instance.host` (the opaque host id from
  `occupancy_local.resolve_launcher_host_id()` — `LU_MONITOR_HOST_ID` when it
  is a valid opaque id; a *set but non-opaque* `LU_MONITOR_HOST_ID` returns
  `"local"` immediately and does not fall through to the driver id or the
  occupancy host-id mapping; only when the variable is unset does resolution
  fall through to the driver id, then the mapping, else `"local"`; never a
  raw hostname) and `instance.git_sha` (exact git HEAD) so SSH-tunneled VPS
  hosts are distinguishable from a local Mac Monitor.
- `agents_extensions/shared/hooks/tool-timing.sh` serializes hook data with
  `jq` and posts it to `/api/telemetry/tool-timings`. The endpoint keeps its
  strict `ToolTimingIngest` schema; malformed hook input is discarded locally
  instead of generating repeated 422 requests.

## Architecture Overview

Routers are mounted by domain from `lu_machinery/api/main.py`. The product half comes
from the configured product entry (`scripts/project_api/entry.py`, C-4687) and is
mounted ahead of the machinery routers; the static catch-all stays last:

- Curriculum state and dashboards (product, `scripts/project_api/`):
  `state_router.py` (curriculum half), `dashboard_router.py`,
  `dashboard_helpers.py`, `state_*`, `batch_progress.py`.
- Agent communication (machinery, `lu_machinery/api/`): `comms_router.py`, with legacy
  broker routes marked deprecated and channel routes as the current surface.
- Operational dashboards: `runtime_router.py`, `delegate_router.py` and
  `telemetry_router.py` (machinery); `admin_router.py`, `build_events_router.py`,
  `cost_router.py` and `module_builds.py` (product).
- Content tooling (product): `wiki_router.py`, `images_router.py`,
  `sources_router.py`, `consultation_router.py`, `artifacts_router.py`.
- Agent bootstrap: `rules_router.py`, `session_router.py`, `/api/orient`, and
  `/api/state/manifest`.
- Older compatibility endpoints: `agent_router.py`,
  `reviewer_ghosts_router.py`.

The full route and playground consumer inventory lives in
`docs/api-endpoint-consumer-map-2026-05-06.md`.

## Endpoint Design Rules

- Dashboard polling endpoints must be bounded by `limit`, `tail`, `page`, or a
  short TTL cache.
- SQLite tables used by polling paths need indexes matching their `WHERE` and
  `ORDER BY` clauses.
- Use `connect_sqlite()` from `lu_machinery/api/resilience.py` for SQLite inside
  API code so slow queries are visible in logs and `/api/health`.
- Endpoints that depend on optional local services or stores (such as the
  Sources MCP server or local SQLite databases) must fail fast when unavailable.
- Filesystem scans that aggregate all tracks should use summary data when the
  UI only needs counts.
- Log readers should read bounded tails unless the endpoint is explicitly an
  export operation.
- Heavy sync work inside async handlers should move to `asyncio.to_thread()` or
  a sync FastAPI handler so it runs in the threadpool.

## Adding An Endpoint

1. Add the route to the domain router that already owns the data. Avoid adding
   new router files unless the endpoint is a new operational domain.
2. Decide whether the endpoint is for polling, user action, or export. Polling
   endpoints need a bound and a smoke-test budget under 500 ms.
3. Use structured parsers and existing helper APIs rather than ad hoc string
   scans.
4. If the endpoint reads SQLite, use `connect_sqlite()` and add an index for the
   query shape before wiring a dashboard to it.
5. Add a focused test for failure behavior and include the endpoint in
   `tests/test_playground_api_stability.py` if a playground loads it.
6. Update `docs/MONITOR-API.md` only after the route is stable enough for
   external agent use.

## Deprecating An Endpoint

1. Prove the endpoint has no active consumer with `rg` across `dashboards/`,
   `scripts/` (including the product pages in `scripts/project_api/static/`), and `docs/`.
2. Mark the FastAPI route `deprecated=True` and add a response header or docs
   pointer to the replacement when compatibility clients still exist.
3. Remove or hide the playground consumer first; do not delete a router section
   while a dashboard still calls it.
4. Add the candidate to the endpoint consumer map with LOC, deletion risk, and
   required user signoff.
5. Delete in a separate PR after the user approves the specific file or route
   group.

## Operational Checks

Use these while exercising dashboards:

```bash
pid=$(pgrep -f 'uvicorn lu_machinery.api.main:app' | head -1)
ps -o rss= -p "$pid"
lsof -p "$pid" | wc -l
curl -s -w '%{time_total}\n' -o /dev/null http://127.0.0.1:8765/api/health
```

Healthy local expectations:

- `/api/health` stays under 200 ms while dashboards are being opened.
- RSS should stabilize after warm caches; it should not climb on every poll.
- File descriptors should remain roughly flat after PDF and SQLite caches warm.
