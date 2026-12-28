"""Explicit exercise records for the Monitor API OPSEC sweep.

The live FastAPI tree is the denominator. ``route_snapshot.json`` holds the
reviewed snapshot of that tree for the installed machinery release.
Ordinary test execution compares against that checked-in JSON and never
regenerates it; running this module as ``__main__`` explicitly prints the
measured JSON snapshot to stdout for release adoption.
A tree that does not match fails. Adding or removing an HTTP or WebSocket
route changes the fingerprint and fails the sweep until the snapshot is
explicitly refreshed.
A schema-hidden APIRoute is part of that HTTP inventory, so the sweep
exercises every method it serves, unless ``FRAMEWORK_EXEMPT_OPERATIONS``
lists that method and path. A mount prefix stays on the path before
exemption matching. An exemption added for that purpose states its reason
in the comment beside the entry.
Included routers and mounts are walked through their public ``routes`` and
``original_router``/``include_context`` attributes; no private FastAPI route
class is part of the walker contract.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Literal

from fastapi.routing import APIRoute
from lu_machinery.common import json_depth
from starlette.routing import Mount, Route, WebSocketRoute

from . import tracking_issues
from .mutation_recipes import (
    PAGE_PARAMS,
    PAGE_REQUESTS,
    RECIPES,
    REFUSAL_RECIPES,
    RETIRING_ROUTE_KEYS,
    MutationEnv,
    MutationRecipe,
    Prepared,
    prepare_page_store,
)

HTTP_METHODS = frozenset({"DELETE", "GET", "PATCH", "POST", "PUT"})
MUTATION_METHODS = frozenset({"DELETE", "PATCH", "POST", "PUT"})
RouteClass = Literal["read", "read-side-effect", "mutation", "stream"]
FixtureKind = Literal["isolated", "skip"]

ROUTE_SNAPSHOT_PATH = Path(__file__).resolve().parent / "route_snapshot.json"
_SNAPSHOT_KEYS = frozenset({"http_count", "websocket_count", "sha256"})
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class FrozenDenominator:
    """One reviewed method/template snapshot of the mounted Monitor tree."""

    http_count: int
    websocket_count: int
    sha256: str


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    document: dict[str, Any] = {}
    for key, value in pairs:
        if key in document:
            raise ValueError(f"duplicate key {key!r}")
        document[key] = value
    return document


def load_route_snapshot(path: Path | None = None) -> FrozenDenominator:
    """Load and validate the checked-in route denominator snapshot, failing closed."""
    target = ROUTE_SNAPSHOT_PATH if path is None else path
    try:
        is_regular = not target.is_symlink() and target.is_file()
    except OSError as exc:
        raise AssertionError(f"OPSEC route snapshot is not a regular file: {target.name}") from exc
    if not is_regular:
        raise AssertionError(f"OPSEC route snapshot is not a regular file: {target.name}")
    try:
        payload = json_depth.loads(
            target.read_text(encoding="utf-8"),
            max_depth=8,
            object_pairs_hook=_unique_json_object,
        )
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise AssertionError(f"OPSEC route snapshot {target.name} is unreadable: {exc}") from exc
    if not isinstance(payload, dict) or set(payload) != _SNAPSHOT_KEYS:
        raise AssertionError(
            f"OPSEC route snapshot {target.name} must be a JSON object with keys {sorted(_SNAPSHOT_KEYS)}"
        )
    http_count = payload["http_count"]
    websocket_count = payload["websocket_count"]
    sha256 = payload["sha256"]
    if type(http_count) is not int or http_count < 0:
        raise AssertionError(f"OPSEC route snapshot {target.name} http_count must be a non-negative int")
    if type(websocket_count) is not int or websocket_count < 0:
        raise AssertionError(f"OPSEC route snapshot {target.name} websocket_count must be a non-negative int")
    if type(sha256) is not str or _SHA256_RE.fullmatch(sha256) is None:
        raise AssertionError(f"OPSEC route snapshot {target.name} sha256 must be a 64-char lowercase hex digest")
    return FrozenDenominator(http_count=http_count, websocket_count=websocket_count, sha256=sha256)

# The OpenAPI document records the successful response for most operations,
# while the isolated fixture deliberately exercises empty stores, denied
# subprocess seams, and invalid synthetic identifiers. Read records must not
# silently bless a server error: an exercised 5xx needs a route-specific
# record reason and explicit expected status.
DOCUMENTED_EXERCISE_STATUSES = frozenset({200, 400, 401, 403, 404, 409, 410, 422, 500, 503})
FIXTURE_EMPTY_ROUTE_KEYS = frozenset({"GET /api/sources/search_text"})


@dataclass(frozen=True)
class MutationSkip:
    """A mutation that genuinely cannot run against disposable stores.

    ``issue`` must be an open GitHub issue in ``tracking_issues.toml``; the
    registry fails once that issue closes or the 30-day expiry passes.
    """

    owner: str
    reason: str
    expiry: str
    issue: int


# Every Monitor mutation route has a disposable-store recipe (#8542). Add an
# entry here only for a route that cannot be exercised safely, citing its
# open tracking issue.
MUTATION_SKIPS: dict[str, MutationSkip] = {}

EXERCISED_READ_5XX_REASONS: dict[str, str] = {
    "GET /api/comms/by-module/{track}/{slug}": "isolated fixture has no broker module rows",
    "GET /api/comms/channels/{name}": "isolated fixture has no broker channel store",
    "GET /api/comms/channels/{name}/deliveries": "isolated fixture has no broker delivery store",
    "GET /api/comms/channels/{name}/messages": "isolated fixture has no broker message store",
    "GET /api/comms/channels/{name}/threads/{thread_id}": "isolated fixture has no broker thread store",
    "GET /api/rules": "isolated fixture has no deployed rule files",
}


@dataclass(frozen=True)
class ExactReadOutcome:
    """The one status and typed error ``detail`` a read must return in the fixture.

    Unlike ``EXERCISED_READ_5XX_REASONS`` (which opens the generic documented
    allowance, 500 included), an exact outcome accepts nothing else, so an
    unhandled failure on the route's typed error path fails the sweep.
    ``detail`` is ``None`` only for a bodiless status such as 204.
    """

    status: int
    detail: Mapping[str, str] | None
    reason: str


EXACT_READ_OUTCOMES: dict[str, ExactReadOutcome] = {
    "GET /api/knowledge/find": ExactReadOutcome(
        status=503,
        # ``code`` is the exception type real Git raises in a non-repository
        # root; the global handler replaces the message, so no path escapes.
        detail={"code": "CalledProcessError", "message": "request rejected"},
        reason="isolated fixture root is not a Git repository, so the locator returns its typed 503",
    ),
    # lu-machinery 0.1.97 (machinery #2097) answers a browser's own favicon probe with a bodiless
    # 204; the route is schema-hidden, so it documents no status of its own.
    "GET /favicon.ico": ExactReadOutcome(
        status=204,
        detail=None,
        reason="pages declare an inline icon, so the browser's favicon probe gets an empty 204",
    ),
}

_CONVERTER_RE = re.compile(r"\{(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?::[^}]+)?\}")
_PATH_PARAM_RE = re.compile(r"\{(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?::[^}]+)?\}")


@dataclass(frozen=True, order=True)
class Operation:
    """One HTTP method/template pair or one WebSocket template."""

    method: str
    path_template: str

    @property
    def key(self) -> str:
        return f"{self.method} {self.path_template}"


# Served paths outside the OpenAPI operation count. The FastAPI entries are
# ``include_in_schema=False`` framework routes. ``GET /metrics`` is
# ``PrometheusMetricsMiddleware.METRICS_PATH``, listed with them so the
# inventory names every such path the operation walk does not.
# An APIRoute left out of the schema is swept with the frozen HTTP inventory
# unless its method and path are listed here. State the reason beside that entry.
FRAMEWORK_EXEMPT_OPERATIONS = (
    Operation("GET", "/docs"),
    Operation("GET", "/docs/oauth2-redirect"),
    Operation("GET", "/metrics"),
    Operation("GET", "/openapi.json"),
    Operation("GET", "/redoc"),
)


@dataclass(frozen=True)
class ExerciseRecord:
    """Bounded request recipe for one denominator operation."""

    method: str
    path_template: str
    classification: RouteClass
    fixture: FixtureKind
    path_values: Mapping[str, str] = field(default_factory=dict)
    query: Mapping[str, Any] = field(default_factory=dict)
    headers: Mapping[str, str] = field(default_factory=dict)
    body_factory: Callable[[], Any] | None = None
    ws_script: tuple[Mapping[str, Any], ...] = ()
    owner: str | None = None
    reason: str | None = None
    expiry: str | None = None
    issue: int | None = None
    expected_statuses: tuple[int, ...] = ()
    expected_detail: Mapping[str, str] | None = None
    setup: Callable[[MutationEnv], Prepared | None] | None = field(default=None, compare=False)
    verify: Callable[[MutationEnv, Any], None] | None = field(default=None, compare=False)
    loopback: bool = False
    store: str | None = None

    @property
    def key(self) -> str:
        return f"{self.method} {self.path_template}"

    def path_params(self) -> Mapping[str, str]:
        return self.path_values

    def body(self) -> Any:
        """Build the bounded request body, if this operation has one."""
        return self.body_factory() if self.body_factory is not None else None

    @property
    def class_name(self) -> str:
        """Compatibility alias for callers that avoid the Python keyword."""
        return self.classification

    def as_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "path_template": self.path_template,
            "class": self.classification,
            "fixture": self.fixture,
            "path_params": dict(self.path_values),
            "query": dict(self.query),
            "headers": dict(self.headers),
            "body": self.body_factory,
            "ws_script": list(self.ws_script),
            "skip": (
                {"owner": self.owner, "reason": self.reason, "expiry": self.expiry, "issue": self.issue}
                if self.fixture == "skip"
                else None
            ),
        }


def _join_path(prefix: str, path: str) -> str:
    if path == "/":
        return prefix.rstrip("/") + "/" if prefix else "/"
    if not prefix:
        return path or "/"
    return prefix.rstrip("/") + "/" + path.lstrip("/")


def normalize_path_template(path: str) -> str:
    """Normalize Starlette converters to OpenAPI-style ``{name}`` tokens."""
    normalized = _CONVERTER_RE.sub(lambda match: "{" + match.group("name") + "}", path)
    if not normalized.startswith("/"):
        normalized = "/" + normalized
    return normalized


def _walk_routes(node: Any, prefix: str = "") -> Iterable[tuple[str, Operation]]:
    """Yield routes from an app/router/mount using public route attributes.

    The sweep's public entry point. The denominator's hidden-route census
    calls ``_iter_route_operations`` directly so a wrapper here cannot drop
    schema-hidden APIRoutes and stay green.
    """
    yield from _iter_route_operations(node, prefix)


def _iter_route_operations(node: Any, prefix: str = "") -> Iterable[tuple[str, Operation]]:
    """Walk one node. Recursive calls stay on this function, not ``_walk_routes``."""
    effective_contexts = getattr(node, "effective_route_contexts", None)
    if callable(effective_contexts):
        for context in effective_contexts():
            original_route = getattr(context, "original_route", context)
            context_path = getattr(context, "path", None)
            if not context_path:
                # FastAPI's included-router context currently leaves the
                # synthetic path blank for WebSocket routes while retaining
                # the correctly prefixed Starlette route.
                starlette_route = getattr(context, "starlette_route", None)
                context_path = getattr(starlette_route, "path", None)
            path = _prefixed_path(prefix, context_path or getattr(original_route, "path", "/"))
            if isinstance(original_route, WebSocketRoute):
                yield "websocket", Operation("WEBSOCKET", path)
            elif isinstance(original_route, APIRoute):
                yield from _api_route_operations(
                    path,
                    getattr(context, "methods", ()),
                    include_in_schema=bool(getattr(context, "include_in_schema", True)),
                )
        return

    original_router = getattr(node, "original_router", None)
    if original_router is not None:
        context = getattr(node, "include_context", None)
        included_prefix = getattr(context, "prefix", "") if context is not None else ""
        yield from _iter_route_operations(original_router, _join_path(prefix, included_prefix))
        return

    if isinstance(node, Mount):
        mount_prefix = _join_path(prefix, getattr(node, "path", ""))
        for child in getattr(node, "routes", ()):
            yield from _iter_route_operations(child, mount_prefix)
        return

    if isinstance(node, WebSocketRoute):
        path = normalize_path_template(_join_path(prefix, node.path))
        yield "websocket", Operation("WEBSOCKET", path)
        return

    if isinstance(node, APIRoute):
        path = normalize_path_template(_join_path(prefix, node.path))
        yield from _api_route_operations(
            path,
            getattr(node, "methods", ()),
            include_in_schema=bool(getattr(node, "include_in_schema", True)),
        )
        return

    routes = getattr(node, "routes", None)
    if routes is not None:
        node_prefix = prefix
        if node_prefix == "" and node is not None and not hasattr(node, "openapi"):
            node_prefix = _join_path(prefix, getattr(node, "prefix", ""))
        for child in routes:
            yield from _iter_route_operations(child, node_prefix)


def _prefixed_path(prefix: str, path: str) -> str:
    """Join a mount or include prefix onto one route template."""
    return normalize_path_template(_join_path(prefix, path) if prefix else path)


def _api_route_operations(
    path: str, methods: Iterable[str] | None, *, include_in_schema: bool
) -> Iterable[tuple[str, Operation]]:
    """Yield one HTTP operation per method on an APIRoute.

    Schema-visible routes keep ``HTTP_METHODS`` so the OpenAPI cross-check
    stays aligned with the methods OpenAPI records. Every other method on a
    served APIRoute, and every method on a schema-hidden APIRoute, is
    ``http-schema-hidden``: the sweep exercises it unless
    ``FRAMEWORK_EXEMPT_OPERATIONS`` lists that method and path.
    """
    raw = set(methods or ())
    if include_in_schema:
        for method in sorted(raw & HTTP_METHODS):
            yield "http", Operation(method, path)
        hidden_methods = raw - HTTP_METHODS
    else:
        hidden_methods = raw
    for method in sorted(hidden_methods):
        yield "http-schema-hidden", Operation(method, path)


def _schema_hidden_from(walk: Iterable[tuple[str, Operation]]) -> tuple[Operation, ...]:
    operations = {operation for kind, operation in walk if kind == "http-schema-hidden"}
    return tuple(sorted(operations))


def enumerate_schema_hidden_api_operations(app: Any) -> tuple[Operation, ...]:
    """Return APIRoute operations the sweep walk sees outside the OpenAPI schema."""
    return _schema_hidden_from(_walk_routes(app))


def census_schema_hidden_api_operations(app: Any) -> tuple[Operation, ...]:
    """Return schema-hidden APIRoutes from the route tree, not from ``_walk_routes``.

    ``assert_frozen_denominator`` uses this census. Filtering ``http-schema-hidden``
    out of ``_walk_routes`` still leaves those routes unaccounted.
    """
    return _schema_hidden_from(_iter_route_operations(app))


def enumerate_http_operations(app: Any) -> tuple[Operation, ...]:
    """Enumerate the HTTP denominator from the app's route tree.

    Schema-hidden APIRoutes are included so the sweep exercises them, except
    those named by ``FRAMEWORK_EXEMPT_OPERATIONS``.
    """
    exempt = set(FRAMEWORK_EXEMPT_OPERATIONS)
    operations = {
        operation
        for kind, operation in _walk_routes(app)
        if kind == "http" or (kind == "http-schema-hidden" and operation not in exempt)
    }
    return tuple(sorted(operations))


def enumerate_websocket_routes(app: Any) -> tuple[Operation, ...]:
    """Enumerate WebSocket templates separately from OpenAPI operations."""
    operations = {operation for kind, operation in _walk_routes(app) if kind == "websocket"}
    return tuple(sorted(operations))


def _schema_excluded_operations(node: Any, prefix: str = "") -> Iterable[Operation]:
    """Yield GET/POST-style operations FastAPI serves outside the OpenAPI count.

    Framework routes are Starlette ``Route`` objects with
    ``include_in_schema=False``. The operation walk skips them because they
    are not ``APIRoute`` entries.
    """
    original_router = getattr(node, "original_router", None)
    if original_router is not None:
        context = getattr(node, "include_context", None)
        included_prefix = getattr(context, "prefix", "") if context is not None else ""
        yield from _schema_excluded_operations(original_router, _join_path(prefix, included_prefix))
        return

    if isinstance(node, Mount):
        mount_prefix = _join_path(prefix, getattr(node, "path", ""))
        for child in getattr(node, "routes", ()):
            yield from _schema_excluded_operations(child, mount_prefix)
        return

    if isinstance(node, APIRoute):
        # Schema-hidden APIRoutes are named by the operation walk: swept, or
        # listed in FRAMEWORK_EXEMPT_OPERATIONS. This walk only sees Starlette
        # routes FastAPI mounts outside APIRoute.
        return

    if isinstance(node, Route) and not getattr(node, "include_in_schema", True):
        path = normalize_path_template(_join_path(prefix, node.path))
        methods = getattr(node, "methods", None) or set()
        for method in sorted(methods & HTTP_METHODS):
            yield Operation(method, path)
        return

    routes = getattr(node, "routes", None)
    if routes is None:
        return
    for child in routes:
        yield from _schema_excluded_operations(child, prefix)


def _middleware_metric_operations(app: Any) -> Iterable[Operation]:
    """Yield ``GET`` paths served by middleware that publishes ``METRICS_PATH``."""
    for middleware in getattr(app, "user_middleware", ()):
        # The metrics middleware registers its bound ``wrap`` hook (lu-machinery 0.1.33), so the
        # class that publishes ``METRICS_PATH`` is the hook's instance; a plain class is its own owner.
        entry = getattr(middleware, "cls", None)
        path = getattr(getattr(entry, "__self__", entry), "METRICS_PATH", None)
        if isinstance(path, str) and path.startswith("/"):
            yield Operation("GET", normalize_path_template(path))


def enumerate_framework_exemptions(app: Any) -> tuple[Operation, ...]:
    """Return the served paths the OpenAPI operation count does not include."""
    operations = set(_schema_excluded_operations(app))
    operations.update(_middleware_metric_operations(app))
    exempt = set(FRAMEWORK_EXEMPT_OPERATIONS)
    operations.update(operation for operation in enumerate_schema_hidden_api_operations(app) if operation in exempt)
    return tuple(sorted(operations))


def openapi_operations(app: Any) -> tuple[Operation, ...]:
    """Return OpenAPI's method/template denominator for the cross-check."""
    operations: set[Operation] = set()
    for path, item in app.openapi().get("paths", {}).items():
        for method in item:
            if method.upper() in HTTP_METHODS:
                operations.add(Operation(method.upper(), normalize_path_template(path)))
    return tuple(sorted(operations))


def denominator_digest(http_operations: Iterable[Operation], websocket_routes: Iterable[Operation]) -> str:
    lines = [operation.key for operation in sorted(http_operations)]
    lines.extend(f"WS {operation.path_template}" for operation in sorted(websocket_routes))
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def denominator_diff(app: Any) -> dict[str, list[str]]:
    """Return route-tree/OpenAPI differences for a useful failure message.

    Schema-hidden APIRoutes are absent from OpenAPI by design. They show up
    as ``schema_hidden_swept`` when the sweep exercises them, or as
    ``schema_hidden_unaccounted`` when they are neither swept nor exempt.
    """
    walked = set(enumerate_http_operations(app))
    openapi = set(openapi_operations(app))
    hidden = set(enumerate_schema_hidden_api_operations(app))
    census = set(census_schema_hidden_api_operations(app))
    exempt = set(FRAMEWORK_EXEMPT_OPERATIONS)
    visible = walked - hidden
    websockets = {operation.path_template for operation in enumerate_websocket_routes(app)}
    return {
        "missing_from_openapi": sorted(operation.key for operation in visible - openapi),
        "missing_from_route_tree": sorted(operation.key for operation in openapi - visible),
        "schema_hidden_swept": sorted(operation.key for operation in walked & hidden),
        "schema_hidden_unaccounted": sorted(operation.key for operation in census - walked - exempt),
        "websockets": sorted(websockets),
    }


def measure_route_snapshot(app: Any) -> FrozenDenominator:
    """Measure the live Monitor route tree into one denominator snapshot."""
    http_operations = enumerate_http_operations(app)
    websocket_routes = enumerate_websocket_routes(app)
    return FrozenDenominator(
        http_count=len(http_operations),
        websocket_count=len(websocket_routes),
        sha256=denominator_digest(http_operations, websocket_routes),
    )


def render_route_snapshot(app: Any) -> str:
    """Serialize the measured Monitor route denominator as one JSON object."""
    snapshot = measure_route_snapshot(app)
    return (
        json.dumps(
            {
                "http_count": snapshot.http_count,
                "websocket_count": snapshot.websocket_count,
                "sha256": snapshot.sha256,
            },
            indent=2,
        )
        + "\n"
    )


def accepted_denominator(
    http_operations: Iterable[Operation],
    websocket_routes: Iterable[Operation],
    *,
    differences: Mapping[str, list[str]] | None = None,
    snapshot_path: Path | None = None,
) -> FrozenDenominator:
    """Return the reviewed snapshot this live tree matches, or fail closed."""
    http = tuple(http_operations)
    websockets = tuple(websocket_routes)
    digest = denominator_digest(http, websockets)
    snapshot = load_route_snapshot(snapshot_path)
    if (
        len(http) == snapshot.http_count
        and len(websockets) == snapshot.websocket_count
        and digest == snapshot.sha256
    ):
        return snapshot
    accepted = [(snapshot.http_count, snapshot.websocket_count, snapshot.sha256)]
    detail = f" diff={differences}" if differences is not None else ""
    raise AssertionError(
        "Monitor API route denominator is not a reviewed snapshot: "
        f"route_tree={len(http)} websockets={len(websockets)} sha256={digest} "
        f"accepted={accepted}{detail}"
    )


def assert_frozen_denominator(app: Any, *, snapshot_path: Path | None = None) -> None:
    """Fail closed when a new route has not received a reviewed record."""
    http_operations = enumerate_http_operations(app)
    openapi = openapi_operations(app)
    websockets = enumerate_websocket_routes(app)
    differences = denominator_diff(app)
    assert not differences["schema_hidden_unaccounted"], (
        "schema-hidden API route is neither swept nor exempt: "
        + ", ".join(differences["schema_hidden_unaccounted"])
        + "; accept it in the frozen HTTP inventory so the sweep exercises it, "
        + "or list it in FRAMEWORK_EXEMPT_OPERATIONS with a reason"
    )
    accepted_denominator(http_operations, websockets, differences=differences, snapshot_path=snapshot_path)
    swept_hidden = len(differences["schema_hidden_swept"])
    assert len(openapi) == len(http_operations) - swept_hidden, (
        "OpenAPI operation count does not match the schema-visible route tree: "
        f"openapi={len(openapi)} schema_visible={len(http_operations) - swept_hidden} "
        f"diff={differences}"
    )
    assert not differences["missing_from_openapi"] and not differences["missing_from_route_tree"], (
        f"route tree/OpenAPI operation diff: {differences}"
    )
    exemptions = enumerate_framework_exemptions(app)
    expected_exemptions = tuple(sorted(FRAMEWORK_EXEMPT_OPERATIONS))
    assert exemptions == expected_exemptions, (
        "Monitor API framework-path inventory changed: "
        f"got={[operation.key for operation in exemptions]} "
        f"expected={[operation.key for operation in expected_exemptions]}"
    )


def _path_value(name: str) -> str:
    if name in {"stream_id", "epic"}:
        return "epic:9999"
    if name in {"page_num", "num", "number", "message_id", "image_id", "start", "end", "upload_seq"}:
        return "1"
    if name in {"filename"}:
        return "missing-opsec-fixture.json"
    if name in {"path", "pdf_stem", "record_id", "conversation_id", "task_id", "job_id", "dec_id"}:
        return "opsec-synthetic-missing"
    if name in {"track", "track_id", "level"}:
        return "a1"
    if name in {"slug"}:
        return "opsec-synthetic-missing"
    if name in {"name", "scope"}:
        return "opsec-synthetic"
    return "opsec-synthetic"


def _query_for(path_template: str) -> dict[str, Any]:
    # Explicitly force side-effect-shaped flags to their read-only values.
    if path_template == "/api/orient":
        return {"lean": "true", "sections": "health"}
    if path_template == "/api/knowledge/find":
        return {"q": "opsec synthetic", "limit": "1"}
    if path_template == "/api/sources/search_text":
        return {"q": "opsec synthetic", "limit": "1"}
    if path_template == "/api/comms/inbox":
        return {"agent": "codex", "limit": "1"}
    return {}


def _record_for(operation: Operation, openapi_by_key: Mapping[str, Any]) -> ExerciseRecord:
    if operation.method == "WEBSOCKET":
        return ExerciseRecord(
            method=operation.method,
            path_template=operation.path_template,
            classification="stream",
            fixture="isolated",
            ws_script=({"expect": "heartbeat"},),
            expected_statuses=(),
        )

    path_values = {
        match.group("name"): _path_value(match.group("name"))
        for match in _PATH_PARAM_RE.finditer(operation.path_template)
    }
    operation_spec = openapi_by_key.get(operation.key, {})
    statuses = tuple(int(status) for status in operation_spec.get("responses", {}) if str(status).isdigit())
    statuses = tuple(sorted(set(statuses) | DOCUMENTED_EXERCISE_STATUSES))
    explicit_5xx_reason = EXERCISED_READ_5XX_REASONS.get(operation.key)
    if explicit_5xx_reason is None:
        statuses = tuple(status for status in statuses if not 500 <= status < 600)

    if operation.key in FIXTURE_EMPTY_ROUTE_KEYS:
        return ExerciseRecord(
            method=operation.method,
            path_template=operation.path_template,
            classification="read",
            fixture="isolated",
            path_values=path_values,
            query=_query_for(operation.path_template),
            reason="fixture-local corpus is absent, so the documented empty envelope is expected",
            expected_statuses=(200,),
        )

    if operation.method in MUTATION_METHODS:
        return _mutation_record(operation, path_values, statuses)

    if operation.key == f"GET {PAGE_REQUESTS}":
        return ExerciseRecord(
            method=operation.method,
            path_template=operation.path_template,
            classification="read",
            fixture="isolated",
            path_values=PAGE_PARAMS,
            reason="reads receipts from an empty fixture Fleet inbox",
            setup=prepare_page_store,
            loopback=True,
            expected_statuses=(200,),
        )

    exact = EXACT_READ_OUTCOMES.get(operation.key)
    if exact is not None:
        return ExerciseRecord(
            method=operation.method,
            path_template=operation.path_template,
            classification="read",
            fixture="isolated",
            path_values=path_values,
            query=_query_for(operation.path_template),
            reason=exact.reason,
            expected_statuses=(exact.status,),
            expected_detail=exact.detail,
        )

    return ExerciseRecord(
        method=operation.method,
        path_template=operation.path_template,
        classification="read",
        fixture="isolated",
        path_values=path_values,
        query=_query_for(operation.path_template),
        reason=explicit_5xx_reason,
        expected_statuses=statuses,
    )


def _recipe_record(
    method: str, path_template: str, path_values: Mapping[str, str], recipe: MutationRecipe
) -> ExerciseRecord:
    return ExerciseRecord(
        method=method,
        path_template=path_template,
        classification="mutation",
        fixture="isolated",
        path_values={**path_values, **recipe.path_values},
        query=recipe.query,
        headers=recipe.headers,
        body_factory=recipe.body_factory,
        reason=recipe.reason,
        expected_statuses=recipe.expected_statuses,
        setup=recipe.setup,
        verify=recipe.verify,
        loopback=recipe.loopback,
        store=recipe.store,
    )


def refusal_records(record: ExerciseRecord) -> tuple[ExerciseRecord, ...]:
    """Records for the expected refusals exercised alongside ``record``."""
    return tuple(
        _recipe_record(record.method, record.path_template, record.path_values, recipe)
        for recipe in REFUSAL_RECIPES.get(record.key, ())
    )


def _mutation_record(operation: Operation, path_values: Mapping[str, str], statuses: tuple[int, ...]) -> ExerciseRecord:
    recipe = RECIPES.get(operation.key)
    skip = MUTATION_SKIPS.get(operation.key)
    assert recipe is None or skip is None, f"mutation has both a recipe and a skip: {operation.key}"
    if recipe is not None:
        return _recipe_record(operation.method, operation.path_template, path_values, recipe)
    assert skip is not None, (
        f"mutation route has no disposable-store recipe: {operation.key}; add one to "
        "mutation_recipes.RECIPES (or a MUTATION_SKIPS entry citing an open issue)"
    )
    return ExerciseRecord(
        method=operation.method,
        path_template=operation.path_template,
        classification="mutation",
        fixture="skip",
        path_values=path_values,
        owner=skip.owner,
        reason=skip.reason,
        expiry=skip.expiry,
        issue=skip.issue,
        expected_statuses=statuses,
    )


def required_recipes(app: Any) -> dict[str, MutationRecipe]:
    """Every recipe except those for a retiring route this app no longer serves."""
    served = {operation.key for operation in enumerate_http_operations(app)}
    return {key: recipe for key, recipe in RECIPES.items() if key in served or key not in RETIRING_ROUTE_KEYS}


def build_registry(app: Any) -> tuple[ExerciseRecord, ...]:
    """Build one record per frozen operation after the denominator checks."""
    assert_frozen_denominator(app)
    openapi_by_key = {
        f"{method.upper()} {path}": operation
        for path, item in app.openapi().get("paths", {}).items()
        for method, operation in item.items()
        if method.upper() in HTTP_METHODS
    }
    operations = [*enumerate_http_operations(app), *enumerate_websocket_routes(app)]
    records = tuple(_record_for(operation, openapi_by_key) for operation in operations)
    assert len(records) == len(set(record.key for record in records)), "duplicate OPSEC exercise records"
    assert {record.key for record in records} == {operation.key for operation in operations}, (
        "an app operation has no OPSEC exercise record"
    )
    stale_recipes = sorted(set(required_recipes(app)) - {record.key for record in records})
    assert not stale_recipes, f"mutation recipes name operations the app no longer has: {stale_recipes}"
    orphan_refusals = sorted(set(REFUSAL_RECIPES) - set(RECIPES))
    assert not orphan_refusals, f"refusal recipes need a primary recipe for the same route: {orphan_refusals}"
    today = date.today()
    latest_allowed = today + tracking_issues.RENEWAL_WINDOW
    tracking = tracking_issues.load_tracking_issues()
    for record in records:
        if record.fixture != "skip":
            continue
        assert record.owner and record.reason and record.expiry, f"skip metadata missing: {record.key}"
        expiry = date.fromisoformat(record.expiry)
        assert today < expiry <= latest_allowed, f"skip expiry outside 30-day window: {record.key}"
        tracking_issues.assert_cites_open_issue(f"skip {record.key}", record.issue, record.expiry, tracking)
    return tuple(sorted(records, key=lambda record: record.key))


def unrecorded_operations(app: Any, records: Iterable[ExerciseRecord]) -> list[str]:
    """Return operations absent from a supplied registry for focused tests."""
    known = {record.key for record in records}
    current = {operation.key for operation in enumerate_http_operations(app)}
    current.update(operation.key for operation in enumerate_websocket_routes(app))
    return sorted(current - known)


def main() -> int:
    """Print the composed Monitor app's route snapshot JSON to stdout."""
    from lu_machinery.api import main as api_main

    sys.stdout.write(render_route_snapshot(api_main.app))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
