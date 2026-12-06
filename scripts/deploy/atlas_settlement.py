#!/usr/bin/env python3
"""Atlas site-split settlement records and route rules (site split design v10).

One shared library for both Pages sites, ``main`` (this repository) and
``atlas`` (the ``learn-ukrainian/atlas`` project site):

* the settlement **record writer** (§4.2): the last step of a site's ``settle``
  job creates one deployment in the ``settled`` environment of its own
  repository, with the record payload, then one ``success`` status;
* the **record reader** (§4.2): record validity, the latest settled deployment
  S, settled versus uncertain, and L2 records;
* the **route rules** (§6.3): the atlas publish rule ((a) additive,
  (b) authorized narrowing) and the main rule (r1, r2, the base comparison,
  the L2-period clause, the L2 exit waiver, bootstrap exit, the C1 revert and
  t1 to t4);
* the read probes of the two-repository dry run (§6.5 DR1, DR2) and the drift
  check of the copy vendored into the atlas repository.

The module is standard-library only and has no imports from this repository,
because the atlas repository vendors it byte for byte; ``drift`` proves the
copy unchanged. It must also run on a runner's system Python (3.11 or newer).
Never write a multi-type ``except``: the repository's Python 3.14 formatter
removes its parentheses, which older interpreters reject as a SyntaxError. Every gate reads only public REST GETs on the two public
repositories (deployments and their statuses, contents at a SHA and the
attempt jobs API) with the job's ``GITHUB_TOKEN``. Route sets are computed by
the closed-world verifier (U1c ``route_set(tree)``) and passed in; this module
never derives routes itself.
"""

from __future__ import annotations

import argparse
import base64
import dataclasses
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

SCHEMA = 1
API_ROOT = "https://api.github.com"
API_VERSION = "2022-11-28"
PAGE_SIZE = 100
USER_AGENT = "learn-ukrainian-atlas-settlement/1"

MAIN_REPO = "learn-ukrainian/learn-ukrainian.github.io"
ATLAS_REPO = "learn-ukrainian/atlas"
SITES = ("main", "atlas")
MAIN_MODES = ("bootstrap", "local", "remote")
SERVED_PIN_MODES = ("local", "remote")

ENV_PAGES = "github-pages"
ENV_SETTLED = "settled"
# Read only by the U3 dry run (§4.2); never a record, never S.
ENV_DRY_RUN = "dry-run"
RECORD_CREATOR = "github-actions[bot]"

# Display names the attempt jobs API reports. The deploy and settle jobs of
# each site's workflow must keep exactly these names.
SITE_JOBS: Mapping[str, Mapping[str, str]] = {
    "main": {
        "workflow": "Deploy to GitHub Pages",
        "deploy": "Deploy to GitHub Pages",
        "settle": "Settle Pages deployment",
    },
    "atlas": {
        "workflow": "Atlas deploy",
        "deploy": "deploy",
        "settle": "settle",
    },
}
SITE_REPOS: Mapping[str, str] = {"main": MAIN_REPO, "atlas": ATLAS_REPO}

# §6.3 (b): main's settled records must have named local mode with the pin for
# at least this long (HTML max-age=600 cache drain).
NARROWING_HOLD = dt.timedelta(minutes=15)
# §6.1 (v10): the retired-bootstrap check's fixed failure message.
RETIRED_BOOTSTRAP_MESSAGE = "served-pin.json absent: bootstrap retired"
ATLAS_PIN_PATH = "atlas-pin.json"
# The Atlas pin (design v5/v6 ``atlas-pin.json``); served-pin.json and every
# record payload carry these fields at top level.
PIN_FIELDS = ("source_repo", "source_sha", "asset_id", "asset_sha256", "data_version", "manifest_sha256")
# served-pin.json ``atlas``: the atlas run that settled the pin (§6.1).
BINDING_FIELDS = ("commit", "run_id", "run_attempt", "pages_deployment_id")

PAYLOAD_KEYS: Mapping[str, tuple[str, ...]] = {
    "atlas": (
        "schema",
        "site",
        "run_id",
        "run_attempt",
        "settle_run_id",
        "settle_run_attempt",
        "pages_deployment_id",
        *PIN_FIELDS,
        "tree_digest",
        "route_set_sha256",
        "proven_at",
    ),
    "main": (
        "schema",
        "site",
        "mode",
        "run_id",
        "run_attempt",
        "settle_run_id",
        "settle_run_attempt",
        "pages_deployment_id",
        *PIN_FIELDS,
        "served_pin_sha256",
        "l2_fallback_sha",
        "tree_digest",
        "route_set_sha256",
        "proven_at",
    ),
}

_SHA_RE = re.compile(r"[0-9a-f]{40}")
_HEX64_RE = re.compile(r"[0-9a-f]{64}")
_JOB_URL_RE = re.compile(r"/actions/runs/(?P<run>\d+)/job/(?P<job>\d+)(?:[/?#]|$)")


class SettlementError(RuntimeError):
    """A gate cannot decide; the caller fails closed."""


class ApiError(SettlementError):
    """A GitHub REST call failed."""

    def __init__(self, method: str, url: str, status: int | None, detail: str) -> None:
        super().__init__(f"{method} {url} -> {status if status is not None else 'no response'}: {detail}")
        self.method = method
        self.url = url
        self.status = status


# ---------------------------------------------------------------------------
# Canonical forms
# ---------------------------------------------------------------------------


def canonical_json(value: Any) -> bytes:
    """Byte-stable JSON used for every digest and equality in this module."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pin_id(pin: Mapping[str, Any]) -> str:
    """Identity of a pin: sha256 of its canonical JSON. Two pins are equal iff their ids are."""
    return sha256_hex(canonical_json(dict(pin)))


def route_set_sha256(routes: Iterable[str]) -> str:
    """Digest of a route set: sha256 of the sorted routes, one per line."""
    ordered = sorted(set(routes))
    return sha256_hex("".join(f"{route}\n" for route in ordered).encode("utf-8"))


def parse_time(value: str) -> dt.datetime:
    """Parse a GitHub ISO-8601 timestamp (``Z`` suffix) to an aware datetime."""
    if not isinstance(value, str) or not value:
        raise SettlementError(f"missing timestamp: {value!r}")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SettlementError(f"not an ISO-8601 timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise SettlementError(f"timestamp has no UTC offset: {value!r}")
    return parsed


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def format_time(value: dt.datetime) -> str:
    return value.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------------------
# GitHub REST transport
# ---------------------------------------------------------------------------

Transport = Callable[[str, str, Mapping[str, str], bytes | None], tuple[int, Mapping[str, str], bytes]]


def _urllib_transport(
    method: str, url: str, headers: Mapping[str, str], body: bytes | None
) -> tuple[int, Mapping[str, str], bytes]:
    request = urllib.request.Request(url, data=body, method=method, headers=dict(headers))
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, dict(response.headers.items()), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers.items()) if exc.headers else {}, exc.read()


@dataclasses.dataclass
class Evidence:
    """One REST call: method, path, HTTP status and a parsed-body summary (§4.2 dry-run evidence)."""

    method: str
    path: str
    status: int | None
    summary: Any = None


class GitHubApi:
    """Minimal GitHub REST client: public GETs plus the two record-writer POSTs."""

    def __init__(
        self,
        token: str | None = None,
        *,
        transport: Transport | None = None,
        api_root: str = API_ROOT,
    ) -> None:
        self._token = token if token is not None else (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
        self._transport = transport or _urllib_transport
        self._api_root = api_root.rstrip("/")
        self.evidence: list[Evidence] = []

    def _headers(self, has_body: bool) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        if has_body:
            headers["Content-Type"] = "application/json"
        return headers

    def _url(self, path: str, params: Mapping[str, Any] | None) -> str:
        if path.startswith("https://"):
            if not path.startswith(self._api_root + "/"):
                raise SettlementError(f"refusing a non-API URL: {path}")
            url = path
        else:
            url = f"{self._api_root}/{path.lstrip('/')}"
        if params:
            url = f"{url}?{urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})}"
        return url

    def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        body: Mapping[str, Any] | None = None,
        allow_404: bool = False,
    ) -> tuple[Any, Mapping[str, str]]:
        url = self._url(path, params)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        try:
            status, headers, raw = self._transport(method, url, self._headers(data is not None), data)
        except OSError as exc:
            self.evidence.append(Evidence(method, url, None, str(exc)))
            raise ApiError(method, url, None, str(exc)) from exc
        if status == 404 and allow_404:
            self.evidence.append(Evidence(method, url, status, None))
            return None, headers
        if status < 200 or status >= 300:
            detail = raw[:300].decode("utf-8", errors="replace")
            self.evidence.append(Evidence(method, url, status, detail))
            raise ApiError(method, url, status, detail)
        try:
            parsed = json.loads(raw) if raw else None
        except json.JSONDecodeError as exc:
            self.evidence.append(Evidence(method, url, status, "unparseable body"))
            raise ApiError(method, url, status, f"unparseable JSON: {exc}") from exc
        self.evidence.append(Evidence(method, url, status, _summarize(parsed)))
        return parsed, headers

    def get(self, path: str, *, params: Mapping[str, Any] | None = None, allow_404: bool = False) -> Any:
        return self.request("GET", path, params=params, allow_404=allow_404)[0]

    def post(self, path: str, body: Mapping[str, Any]) -> Any:
        return self.request("POST", path, body=body)[0]

    def first_page(self, path: str, *, params: Mapping[str, Any] | None = None) -> list[Any]:
        """The newest page only (probes that need one example, never a gate's full read)."""
        items = self.get(path, params={**(params or {}), "per_page": PAGE_SIZE})
        if not isinstance(items, list):
            raise SettlementError(f"{path}: expected a JSON list")
        return items

    def get_pages(self, path: str, *, params: Mapping[str, Any] | None = None, max_pages: int = 20) -> Iterator[Any]:
        """Yield list items across ``Link: rel="next"`` pages; more than ``max_pages`` fails closed."""
        url: str | None = path
        query: Mapping[str, Any] | None = {**(params or {}), "per_page": PAGE_SIZE}
        for _ in range(max_pages):
            assert url is not None
            items, headers = self.request("GET", url, params=query)
            if not isinstance(items, list):
                raise SettlementError(f"{path}: expected a JSON list")
            yield from items
            url = _next_link(headers)
            query = None
            if url is None:
                return
        raise SettlementError(f"{path}: more than {max_pages} pages; refusing a partial read")


def _next_link(headers: Mapping[str, str]) -> str | None:
    link = next((value for key, value in headers.items() if key.lower() == "link"), "")
    for part in link.split(","):
        match = re.search(r'<([^>]+)>\s*;\s*rel="next"', part)
        if match:
            return match.group(1)
    return None


def _summarize(parsed: Any) -> Any:
    """Small parsed-body summary kept as evidence (ids, states, SHAs; never contents)."""
    if isinstance(parsed, list):
        return [_summarize_item(item) for item in parsed[:20]]
    if isinstance(parsed, dict) and "jobs" in parsed:
        return {"total_count": parsed.get("total_count"), "jobs": [_summarize_item(j) for j in parsed["jobs"]]}
    return _summarize_item(parsed)


def _summarize_item(item: Any) -> Any:
    if not isinstance(item, dict):
        return item
    keep = (
        "id",
        "sha",
        "ref",
        "environment",
        "state",
        "name",
        "status",
        "conclusion",
        "run_id",
        "run_attempt",
        "head_sha",
        "path",
        "type",
        "created_at",
        "log_url",
    )
    out = {key: item[key] for key in keep if key in item}
    creator = item.get("creator")
    if isinstance(creator, dict):
        out["creator"] = creator.get("login")
    return out


# ---------------------------------------------------------------------------
# Records: payload, writer and reader (§4.2)
# ---------------------------------------------------------------------------


def build_payload(site: str, **fields: Any) -> dict[str, Any]:
    """Return a validated record payload for ``site``; raise on any problem."""
    payload = {"schema": SCHEMA, "site": site, **fields}
    problems = payload_problems(payload, site)
    if problems:
        raise SettlementError("invalid settlement payload: " + "; ".join(problems))
    return {key: payload[key] for key in PAYLOAD_KEYS[site]}


def payload_problems(payload: Any, site: str) -> list[str]:
    """Why ``payload`` is not a well-formed record payload of ``site`` (empty when it is)."""
    if site not in SITES:
        return [f"unknown site {site!r}"]
    if not isinstance(payload, dict):
        return ["payload is not an object"]
    problems: list[str] = []
    expected = set(PAYLOAD_KEYS[site])
    if set(payload) != expected:
        missing = sorted(expected - set(payload))
        extra = sorted(set(payload) - expected)
        problems.append(f"payload keys differ (missing {missing}, unexpected {extra})")
    if payload.get("schema") != SCHEMA:
        problems.append(f"schema must be {SCHEMA}")
    if payload.get("site") != site:
        problems.append(f"site must be {site!r}")
    for key in ("run_id", "run_attempt", "settle_run_id", "settle_run_attempt", "pages_deployment_id"):
        value = payload.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            problems.append(f"{key} must be a positive integer")
    for key in ("tree_digest", "route_set_sha256"):
        if not (isinstance(payload.get(key), str) and _HEX64_RE.fullmatch(payload[key])):
            problems.append(f"{key} must be 64 lowercase hex")
    try:
        parse_time(payload.get("proven_at", ""))
    except SettlementError:
        problems.append("proven_at must be an ISO-8601 UTC timestamp")
    if site == "main":
        mode = payload.get("mode")
        if mode not in MAIN_MODES:
            problems.append(f"mode must be one of {MAIN_MODES}")
        served = payload.get("served_pin_sha256")
        l2_sha = payload.get("l2_fallback_sha")
        if mode == "bootstrap":
            if served is not None:
                problems.append("served_pin_sha256 must be null in bootstrap")
            if l2_sha is not None:
                problems.append("l2_fallback_sha must be null in bootstrap")
        elif not (isinstance(served, str) and _HEX64_RE.fullmatch(served)):
            problems.append("served_pin_sha256 must be 64 lowercase hex outside bootstrap")
        if l2_sha is not None:
            if not (isinstance(l2_sha, str) and _SHA_RE.fullmatch(l2_sha)):
                problems.append("l2_fallback_sha must be null or a 40-hex commit SHA")
            elif mode != "local":
                problems.append("an L2 record must be mode local")
    problems.extend(pin_problems({key: payload.get(key) for key in PIN_FIELDS}))
    return problems


def pin_problems(pin: Mapping[str, Any]) -> list[str]:
    """Why ``pin`` is not a well-formed Atlas pin (empty when it is)."""
    problems: list[str] = []
    if set(pin) != set(PIN_FIELDS):
        problems.append(f"pin fields must be exactly {PIN_FIELDS}")
    repo = pin.get("source_repo")
    if not (isinstance(repo, str) and re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)):
        problems.append("source_repo must be owner/name")
    if not (isinstance(pin.get("source_sha"), str) and _SHA_RE.fullmatch(pin["source_sha"])):
        problems.append("source_sha must be a 40-hex commit SHA")
    asset_id = pin.get("asset_id")
    if not isinstance(asset_id, int) or isinstance(asset_id, bool) or asset_id <= 0:
        problems.append("asset_id must be a positive integer")
    for key in ("asset_sha256", "manifest_sha256"):
        if not (isinstance(pin.get(key), str) and _HEX64_RE.fullmatch(pin[key])):
            problems.append(f"{key} must be 64 lowercase hex")
    version = pin.get("data_version")
    if not (isinstance(version, str) and version and version == version.strip() and "/" not in version):
        problems.append("data_version must be a non-empty path-safe string")
    return problems


def parse_pin(raw: bytes, where: str) -> dict[str, Any]:
    """Parse ``atlas-pin.json`` bytes; raise on any problem."""
    try:
        pin = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SettlementError(f"{where}: not JSON: {exc}") from exc
    if not isinstance(pin, dict):
        raise SettlementError(f"{where}: a pin must be a JSON object")
    problems = pin_problems(pin)
    if problems:
        raise SettlementError(f"{where}: " + "; ".join(problems))
    return pin


def write_record(api: GitHubApi, repo: str, sha: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    """Create the settlement record (deployment + one success status) and read it back.

    This is the last step of ``settle``; nothing after it may fail inside that
    job. Returns ``{deployment_id, status_id, payload_read_back}``.
    """
    site = payload.get("site")
    if not isinstance(site, str) or payload_problems(dict(payload), site):
        raise SettlementError(f"refusing to write an invalid payload: {payload_problems(dict(payload), str(site))}")
    if not _SHA_RE.fullmatch(sha):
        raise SettlementError(f"record ref must be a 40-hex commit SHA, got {sha!r}")
    deployment = api.post(
        f"repos/{repo}/deployments",
        {
            "ref": sha,
            "environment": ENV_SETTLED,
            "required_contexts": [],
            "auto_merge": False,
            "production_environment": False,
            "transient_environment": False,
            "payload": dict(payload),
            "description": f"{site} settlement record",
        },
    )
    if not isinstance(deployment, dict) or not isinstance(deployment.get("id"), int):
        raise SettlementError(f"deployment create returned no id: {deployment!r}")
    status = api.post(
        f"repos/{repo}/deployments/{deployment['id']}/statuses",
        {"state": "success", "description": "settled", "auto_inactive": False},
    )
    read_back = api.get(f"repos/{repo}/deployments/{deployment['id']}")
    return {
        "deployment_id": deployment["id"],
        "status_id": status.get("id") if isinstance(status, dict) else None,
        "payload_read_back": read_back.get("payload") if isinstance(read_back, dict) else None,
        "payload_equal": isinstance(read_back, dict) and read_back.get("payload") == dict(payload),
    }


@dataclasses.dataclass(frozen=True)
class Deployment:
    """A deployment as listed by the REST API."""

    id: int
    sha: str
    environment: str
    created_at: dt.datetime
    creator: str | None
    payload: Any

    @classmethod
    def from_api(cls, item: Mapping[str, Any]) -> Deployment:
        creator = item.get("creator")
        return cls(
            id=int(item["id"]),
            sha=str(item["sha"]),
            environment=str(item.get("environment")),
            created_at=parse_time(item["created_at"]),
            creator=creator.get("login") if isinstance(creator, dict) else None,
            payload=item.get("payload"),
        )


@dataclasses.dataclass(frozen=True)
class Record:
    """A valid settlement record: its ``settled`` deployment and payload."""

    deployment: Deployment
    payload: Mapping[str, Any]

    @property
    def mode(self) -> str | None:
        return self.payload.get("mode")

    @property
    def pin(self) -> dict[str, Any]:
        return {key: self.payload[key] for key in PIN_FIELDS}

    @property
    def pin_id(self) -> str:
        return pin_id(self.pin)

    @property
    def is_l2(self) -> bool:
        """§4.2 (v9): a valid main record with a non-null ``l2_fallback_sha``."""
        return self.payload.get("site") == "main" and self.payload.get("l2_fallback_sha") is not None


class JobIndex:
    """Cached reads of ``actions/runs/{id}/attempts/{n}/jobs``."""

    def __init__(self, api: GitHubApi, repo: str) -> None:
        self._api = api
        self._repo = repo
        self._cache: dict[tuple[int, int], list[Mapping[str, Any]]] = {}

    def jobs(self, run_id: int, run_attempt: int) -> list[Mapping[str, Any]]:
        key = (run_id, run_attempt)
        if key not in self._cache:
            jobs: list[Mapping[str, Any]] = []
            url: str | None = f"repos/{self._repo}/actions/runs/{run_id}/attempts/{run_attempt}/jobs"
            params: Mapping[str, Any] | None = {"per_page": PAGE_SIZE}
            for _ in range(10):
                assert url is not None
                first_page = params is not None
                body, headers = self._api.request("GET", url, params=params, allow_404=first_page)
                if body is None:
                    # No such run attempt (first page only): no record can name it validly.
                    break
                if not isinstance(body, dict) or not isinstance(body.get("jobs"), list):
                    raise SettlementError(f"{url}: no jobs list")
                jobs.extend(body["jobs"])
                url, params = _next_link(headers), None
                if url is None:
                    break
            else:
                raise SettlementError(f"{run_id}/{run_attempt}: too many job pages")
            self._cache[key] = jobs
        return self._cache[key]

    def named_job(self, run_id: int, run_attempt: int, name: str, workflow: str) -> Mapping[str, Any] | None:
        """The one job of that attempt with ``name`` in ``workflow``, or None when absent or ambiguous."""
        matches = [
            job
            for job in self.jobs(run_id, run_attempt)
            if job.get("name") == name
            and job.get("workflow_name") == workflow
            and job.get("run_id") == run_id
            and job.get("run_attempt") == run_attempt
        ]
        return matches[0] if len(matches) == 1 else None


def record_problems(api: GitHubApi, repo: str, site: str, deployment: Deployment, jobs: JobIndex) -> list[str]:
    """Why ``deployment`` is not a valid settlement record of ``site`` (empty when valid).

    Validity (§4.2): the creator is ``github-actions[bot]``; the payload names a
    ``github-pages`` deployment of the same repo and SHA; in the attempt jobs
    API the payload's run attempt has a successful ``deploy`` job and the settle
    run attempt a successful ``settle`` job. Only those two job conclusions are
    read: never a run conclusion, never the ``evidence`` job.
    """
    if deployment.environment != ENV_SETTLED:
        return [f"environment is {deployment.environment!r}, not {ENV_SETTLED!r}"]
    if deployment.creator != RECORD_CREATOR:
        return [f"creator is {deployment.creator!r}, not {RECORD_CREATOR!r}"]
    problems = payload_problems(deployment.payload, site)
    if problems:
        return problems
    payload = deployment.payload
    pages = api.get(f"repos/{repo}/deployments/{payload['pages_deployment_id']}", allow_404=True)
    if not isinstance(pages, dict):
        return [f"pages_deployment_id {payload['pages_deployment_id']} does not exist in {repo}"]
    if pages.get("environment") != ENV_PAGES:
        return [f"pages_deployment_id {pages.get('id')} is in {pages.get('environment')!r}, not {ENV_PAGES!r}"]
    if pages.get("sha") != deployment.sha:
        return [f"pages deployment SHA {pages.get('sha')} differs from the record SHA {deployment.sha}"]
    names = SITE_JOBS[site]
    deploy_job = jobs.named_job(payload["run_id"], payload["run_attempt"], names["deploy"], names["workflow"])
    if deploy_job is None:
        return [f"run {payload['run_id']} attempt {payload['run_attempt']} has no single {names['deploy']!r} job"]
    if deploy_job.get("conclusion") != "success":
        return [f"deploy job conclusion is {deploy_job.get('conclusion')!r}"]
    if deploy_job.get("head_sha") != deployment.sha:
        return [f"deploy job head_sha {deploy_job.get('head_sha')} differs from the record SHA {deployment.sha}"]
    settle_job = jobs.named_job(
        payload["settle_run_id"], payload["settle_run_attempt"], names["settle"], names["workflow"]
    )
    if settle_job is None:
        return [
            f"run {payload['settle_run_id']} attempt {payload['settle_run_attempt']} "
            f"has no single {names['settle']!r} job"
        ]
    if settle_job.get("conclusion") != "success":
        return [f"settle job conclusion is {settle_job.get('conclusion')!r}"]
    return []


class RecordIndex:
    """A site's ``settled`` deployments, read lazily and validated on demand.

    The first page (the newest 100 records) is read once. A record is created
    after the ``github-pages`` deployment it settles, so every record of a
    deployment created after the oldest record on that page is on that page.
    Older deployments are looked up by SHA (``environment=settled&sha=``), so a
    long history never forces a full read and a gate reads only what it needs.
    """

    def __init__(self, api: GitHubApi, repo: str, site: str) -> None:
        self.api = api
        self.repo = repo
        self.site = site
        self.jobs = JobIndex(api, repo)
        self.rejected: list[dict[str, Any]] = []
        self._by_pages: dict[int, list[Deployment]] = {}
        self._seen: set[int] = set()
        self._valid: dict[int, list[Record]] = {}
        self._fetched_shas: set[str] = set()
        first = api.first_page(f"repos/{repo}/deployments", params={"environment": ENV_SETTLED})
        records = self._add(first)
        self.complete = len(first) < PAGE_SIZE
        self._floor = min((r.created_at for r in records), default=None)

    def _add(self, items: Iterable[Mapping[str, Any]]) -> list[Deployment]:
        added = []
        for item in items:
            record = Deployment.from_api(item)
            if record.environment != ENV_SETTLED:
                raise SettlementError(f"environment filter returned {record.environment!r}")
            if record.id in self._seen:
                continue
            self._seen.add(record.id)
            added.append(record)
            pages_id = record.payload.get("pages_deployment_id") if isinstance(record.payload, dict) else None
            if isinstance(pages_id, int) and not isinstance(pages_id, bool):
                bucket = self._by_pages.setdefault(pages_id, [])
                bucket.append(record)
                bucket.sort(key=lambda r: (r.created_at, r.id), reverse=True)
            else:
                self.rejected.append({"deployment_id": record.id, "problems": ["payload names no pages deployment"]})
        return added

    @property
    def pages_ids(self) -> frozenset[int]:
        """Ids of the ``github-pages`` deployments that the records read so far name."""
        return frozenset(self._by_pages)

    def candidates(self, pages: Deployment) -> list[Deployment]:
        """Every record that names ``pages``, newest first."""
        covered = self.complete or (self._floor is not None and pages.created_at > self._floor)
        if not covered and pages.sha not in self._fetched_shas:
            self._fetched_shas.add(pages.sha)
            self._add(
                self.api.get_pages(
                    f"repos/{self.repo}/deployments", params={"environment": ENV_SETTLED, "sha": pages.sha}
                )
            )
        return self._by_pages.get(pages.id, [])

    def valid_records(self, pages: Deployment) -> list[Record]:
        """Valid records bound to ``pages``, newest first."""
        if pages.id not in self._valid:
            valid: list[Record] = []
            for candidate in self.candidates(pages):
                problems = record_problems(self.api, self.repo, self.site, candidate, self.jobs)
                if problems:
                    self.rejected.append({"deployment_id": candidate.id, "problems": problems})
                else:
                    valid.append(Record(candidate, candidate.payload))
            self._valid[pages.id] = valid
        return self._valid[pages.id]

    def valid_for(self, pages: Deployment) -> Record | None:
        """The newest valid record bound to ``pages``, or None."""
        records = self.valid_records(pages)
        return records[0] if records else None


@dataclasses.dataclass
class SiteState:
    """Derived state of one site (§4.2).

    ``s`` is S, the newest ``github-pages`` deployment with a valid record, and
    ``record`` the newest valid record bound to it, which is also the site's
    newest valid settlement record. ``since_s`` lists the ``github-pages``
    deployments from S onward, newest first. Without S it lists only the
    deployments read before the walk ended; r2 refuses without S.
    """

    site: str
    repo: str
    newest_pages: Deployment | None
    s: Deployment | None
    record: Record | None
    since_s: list[Deployment]
    rejected: list[dict[str, Any]]

    @property
    def settled(self) -> bool:
        """Settled when S is the newest ``github-pages`` deployment. Atlas with none is settled (pre-C3)."""
        if self.newest_pages is None:
            return self.site == "atlas"
        return self.s is not None and self.s.id == self.newest_pages.id

    @property
    def empty_route_set(self) -> bool:
        """Atlas before its first ``github-pages`` deployment serves no route."""
        return self.site == "atlas" and self.newest_pages is None

    def to_json(self) -> dict[str, Any]:
        def dep(d: Deployment | None) -> dict[str, Any] | None:
            return None if d is None else {"id": d.id, "sha": d.sha, "created_at": format_time(d.created_at)}

        return {
            "site": self.site,
            "repo": self.repo,
            "settled": self.settled,
            "newest_pages_deployment": dep(self.newest_pages),
            "s": dep(self.s),
            "record": None
            if self.record is None
            else {
                "deployment_id": self.record.deployment.id,
                "created_at": format_time(self.record.deployment.created_at),
                "payload": dict(self.record.payload),
                "is_l2": self.record.is_l2,
            },
            "empty_route_set": self.empty_route_set,
            "since_s": [dep(d) for d in self.since_s],
            "rejected_records": self.rejected,
        }


def pages_deployments(api: GitHubApi, repo: str) -> Iterator[Deployment]:
    """``github-pages`` deployments, newest first. ``dry-run`` and other environments are never listed."""
    items = api.get_pages(f"repos/{repo}/deployments", params={"environment": ENV_PAGES})
    for item in items:
        deployment = Deployment.from_api(item)
        if deployment.environment != ENV_PAGES:
            raise SettlementError(f"environment filter returned {deployment.environment!r}")
        yield deployment


def read_site_state(api: GitHubApi, site: str, repo: str | None = None) -> SiteState:
    """Derive S, the newest valid record and settled/uncertain for ``site``.

    Walks ``github-pages`` deployments newest first until one has a valid
    record. When every record fits on the first page, the walk also ends once
    no older deployment is named by any record. Otherwise it continues (each
    older deployment costs one lookup by SHA) and a history longer than the
    pagination cap fails closed.
    """
    repo = repo or SITE_REPOS[site]
    index = RecordIndex(api, repo, site)
    remaining = set(index.pages_ids)
    since: list[Deployment] = []
    newest: Deployment | None = None
    for pages in pages_deployments(api, repo):
        newest = newest or pages
        since.append(pages)
        remaining.discard(pages.id)
        record = index.valid_for(pages)
        if record is not None:
            return SiteState(site, repo, newest, pages, record, since, index.rejected)
        if index.complete and not remaining:
            break
    return SiteState(site, repo, newest, None, None, since, index.rejected)


def valid_records_at_sha(api: GitHubApi, site: str, sha: str, repo: str | None = None) -> list[Record]:
    """Valid records of ``site`` whose ref is commit ``sha``, newest first.

    L2 planning (§6.4 step 1) uses it to find main's newest valid record at
    ``ATLAS_FALLBACK_PIN_SHA``.
    """
    if not _SHA_RE.fullmatch(sha):
        raise SettlementError(f"records are looked up by a 40-hex commit SHA, got {sha!r}")
    repo = repo or SITE_REPOS[site]
    jobs = JobIndex(api, repo)
    found = []
    for item in api.get_pages(f"repos/{repo}/deployments", params={"environment": ENV_SETTLED, "sha": sha}):
        candidate = Deployment.from_api(item)
        if candidate.environment == ENV_SETTLED and not record_problems(api, repo, site, candidate, jobs):
            found.append(Record(candidate, candidate.payload))
    return sorted(found, key=lambda r: (r.deployment.created_at, r.deployment.id), reverse=True)


def main_local_hold_start(
    api: GitHubApi,
    pin: Mapping[str, Any],
    repo: str = MAIN_REPO,
    *,
    now: dt.datetime | None = None,
    hold: dt.timedelta = NARROWING_HOLD,
) -> dt.datetime | None:
    """When main's settled records began naming ``local`` with ``pin`` without a break.

    Walks main's ``github-pages`` deployments newest first. The newest valid
    record of each must be mode ``local`` with that pin; the walk stops at the
    first that is not, including a deployment with no valid record. Returns the
    creation time of the oldest matching record in the unbroken run, or None
    when main's newest ``github-pages`` deployment is not settled local at the
    pin. With ``now``, the walk ends as soon as the run already spans ``hold``.
    """
    index = RecordIndex(api, repo, "main")
    wanted = pin_id(pin)
    start: dt.datetime | None = None
    for pages in pages_deployments(api, repo):
        records = index.valid_records(pages)
        if not records or records[0].mode != "local" or records[0].pin_id != wanted:
            break
        matching = [r for r in records if r.mode == "local" and r.pin_id == wanted]
        start = min(r.deployment.created_at for r in matching)
        if now is not None and now - start >= hold:
            break
    return start


# ---------------------------------------------------------------------------
# Binding a Pages deployment to its deploy job (settle step 2)
# ---------------------------------------------------------------------------


def job_id_from_status_url(url: Any) -> tuple[int, int] | None:
    """``(run_id, job_id)`` from a deployment status ``log_url`` (``/actions/runs/<run>/job/<job>``)."""
    if not isinstance(url, str):
        return None
    match = _JOB_URL_RE.search(url)
    return (int(match.group("run")), int(match.group("job"))) if match else None


def bind_pages_deployment(api: GitHubApi, repo: str, site: str, run_id: int, run_attempt: int) -> dict[str, Any]:
    """Bind exactly one ``github-pages`` deployment to run attempt R's deploy job.

    R's deploy job must be completed with ``success``. Primary binding (v6
    certify step 2): a deployment at the job's ``head_sha`` with a ``success``
    status whose ``log_url`` names the job id. Fallback when no status names
    any job: the successful deployments at that SHA created inside the job's
    window. The window opens at the job's ``created_at``, not ``started_at``:
    the environment deployment is created when the job is queued for it
    (main run 45300661602: deployment and job ``created_at`` both 00:56:55Z,
    job ``started_at`` 00:57:04Z). Zero or several candidates fail.
    """
    jobs = JobIndex(api, repo)
    names = SITE_JOBS[site]
    job = jobs.named_job(run_id, run_attempt, names["deploy"], names["workflow"])
    if job is None:
        raise SettlementError(f"run {run_id} attempt {run_attempt} has no single {names['deploy']!r} job")
    if job.get("status") != "completed" or job.get("conclusion") != "success":
        raise SettlementError(f"deploy job is {job.get('status')}/{job.get('conclusion')}, not completed/success")
    sha = str(job["head_sha"])
    candidates = [
        Deployment.from_api(item)
        for item in api.get_pages(f"repos/{repo}/deployments", params={"environment": ENV_PAGES, "sha": sha})
    ]
    wanted = (run_id, int(job["id"]))
    by_status: list[Deployment] = []
    succeeded: list[Deployment] = []
    any_job_named = False
    for deployment in candidates:
        statuses = list(api.get_pages(f"repos/{repo}/deployments/{deployment.id}/statuses"))
        named = {job_id_from_status_url(s.get("log_url")) for s in statuses} - {None}
        any_job_named = any_job_named or bool(named)
        success = [s for s in statuses if s.get("state") == "success"]
        if success:
            succeeded.append(deployment)
        if any(job_id_from_status_url(s.get("log_url")) == wanted for s in success):
            by_status.append(deployment)
    method = "log_url"
    bound = by_status
    if not by_status and not any_job_named:
        method = "time_window"
        window_start = parse_time(job["created_at"])
        window_end = parse_time(job["completed_at"])
        bound = [d for d in succeeded if window_start <= d.created_at <= window_end]
    if len(bound) != 1:
        raise SettlementError(f"{method} binding found {len(bound)} github-pages deployments at {sha}; need exactly 1")
    return {
        "pages_deployment_id": bound[0].id,
        "sha": sha,
        "deploy_job_id": int(job["id"]),
        "binding": method,
        "created_at": format_time(bound[0].created_at),
    }


# ---------------------------------------------------------------------------
# §6.3 route rules
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Decision:
    allowed: bool
    rule: str
    reasons: tuple[str, ...] = ()

    def to_json(self) -> dict[str, Any]:
        return {"allowed": self.allowed, "rule": self.rule, "reasons": list(self.reasons)}


def atlas_publish_decision(
    *,
    pin: Mapping[str, Any],
    pin_routes: frozenset[str],
    s_pin_routes: frozenset[str],
    main_newest: Deployment | None,
    main_record: Record | None,
    main_settled: bool,
    main_local_since: dt.datetime | None,
    now: dt.datetime,
) -> Decision:
    """Atlas publish rule (§6.3): (a) additive against S's pin, else (b) authorized narrowing.

    ``s_pin_routes`` is the route set of atlas's S pin, empty when atlas has
    no S. (b) needs main's newest ``github-pages`` deployment settled in
    ``local`` mode with served pin equal to ``pin``, continuously for at least
    15 minutes (``main_local_since`` from :func:`main_local_hold_start`).
    """
    if pin_routes >= s_pin_routes:
        return Decision(True, "a-additive")
    missing = len(s_pin_routes - pin_routes)
    reasons = narrowing_reasons(
        pin=pin,
        main_newest=main_newest,
        main_record=main_record,
        main_settled=main_settled,
        main_local_since=main_local_since,
        now=now,
    )
    if not reasons:
        return Decision(True, "b-authorized-narrowing")
    return Decision(False, "refused", (f"not additive: {missing} routes of S's pin are absent", *reasons))


def narrowing_reasons(
    *,
    pin: Mapping[str, Any],
    main_newest: Deployment | None,
    main_record: Record | None,
    main_settled: bool,
    main_local_since: dt.datetime | None,
    now: dt.datetime,
) -> list[str]:
    """Why §6.3 (b) does not authorize ``pin`` now (empty when it does).

    ``deploy`` re-evaluates exactly this predicate just before ``deploy-pages``.
    """
    if main_newest is None or not main_settled or main_record is None:
        return ["main's newest github-pages deployment is not settled"]
    if main_record.mode != "local":
        return [f"main is settled in {main_record.mode!r}, not local"]
    if main_record.pin_id != pin_id(pin):
        return ["main's settled local pin differs from this pin"]
    if main_local_since is None or now - main_local_since < NARROWING_HOLD:
        return ["main has not been settled local at this pin for 15 minutes"]
    return []


@dataclasses.dataclass(frozen=True)
class ServedPin:
    """``deploy/atlas-site/served-pin.json`` (§6.1), parsed."""

    sha256: str
    mode: str
    pin: Mapping[str, Any]
    tree_digest: str
    atlas: Mapping[str, Any] | None

    @classmethod
    def parse(cls, raw: bytes) -> ServedPin:
        try:
            doc = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise SettlementError(f"served-pin.json is not JSON: {exc}") from exc
        if not isinstance(doc, dict):
            raise SettlementError("served-pin.json must be an object")
        mode = doc.get("mode")
        if mode not in SERVED_PIN_MODES:
            raise SettlementError(f"served-pin.json mode must be one of {SERVED_PIN_MODES}")
        tree_digest = doc.get("tree_digest")
        if not (isinstance(tree_digest, str) and _HEX64_RE.fullmatch(tree_digest)):
            raise SettlementError("served-pin.json tree_digest must be 64 lowercase hex")
        expected = {*PIN_FIELDS, "mode", "tree_digest", "atlas"}
        if set(doc) != expected:
            raise SettlementError(f"served-pin.json keys must be exactly {sorted(expected)}")
        atlas = doc.get("atlas")
        if atlas is not None:
            if not isinstance(atlas, dict) or set(atlas) != set(BINDING_FIELDS):
                raise SettlementError(f"served-pin.json atlas must be null or exactly {BINDING_FIELDS}")
            if not (isinstance(atlas["commit"], str) and _SHA_RE.fullmatch(atlas["commit"])):
                raise SettlementError("served-pin.json atlas.commit must be a 40-hex commit SHA")
            for key in ("run_id", "run_attempt", "pages_deployment_id"):
                value = atlas[key]
                if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                    raise SettlementError(f"served-pin.json atlas.{key} must be a positive integer")
        if mode == "remote" and atlas is None:
            raise SettlementError("served-pin.json atlas is required in remote mode")
        pin = {key: doc[key] for key in PIN_FIELDS}
        problems = pin_problems(pin)
        if problems:
            raise SettlementError("served-pin.json: " + "; ".join(problems))
        return cls(sha256_hex(raw), mode, pin, tree_digest, atlas)


@dataclasses.dataclass(frozen=True)
class AtlasView:
    """What a main remote build or remote transition reads from atlas (§6.3)."""

    settled: bool
    s_record: Record | None
    binding_record: Record | None
    """The valid atlas record of the run the served pin's ``atlas`` binding names, if any."""
    s_pin_routes: frozenset[str]
    pins_since_s_routes: tuple[frozenset[str], ...]
    """Route sets of the pins of every atlas ``github-pages`` deployment from S onward."""
    run_in_flight: bool


def record_for_binding(api: GitHubApi, binding: Mapping[str, Any], repo: str = ATLAS_REPO) -> Record | None:
    """r1: the valid atlas record of the run a served pin's ``atlas`` binding names, or None."""
    pages = api.get(f"repos/{repo}/deployments/{int(binding['pages_deployment_id'])}", allow_404=True)
    if not isinstance(pages, dict) or pages.get("environment") != ENV_PAGES or pages.get("sha") != binding["commit"]:
        return None
    jobs = JobIndex(api, repo)
    items = api.get_pages(f"repos/{repo}/deployments", params={"environment": ENV_SETTLED, "sha": binding["commit"]})
    for item in items:
        candidate = Deployment.from_api(item)
        payload = candidate.payload if isinstance(candidate.payload, dict) else {}
        if (payload.get("pages_deployment_id"), payload.get("run_id"), payload.get("run_attempt")) != (
            binding["pages_deployment_id"],
            binding["run_id"],
            binding["run_attempt"],
        ):
            continue
        if not record_problems(api, repo, "atlas", candidate, jobs):
            return Record(candidate, payload)
    return None


def atlas_pins_since_s(api: GitHubApi, state: SiteState) -> list[dict[str, Any]]:
    """r2: the pin of every atlas ``github-pages`` deployment from S onward, from ``atlas-pin.json`` at its SHA."""
    if state.site != "atlas":
        raise SettlementError("atlas_pins_since_s needs the atlas state")
    if state.s is None:
        raise SettlementError("r2 needs atlas's S; atlas has no valid settlement record")
    pins = []
    for deployment in state.since_s:
        raw = contents_at(api, state.repo, ATLAS_PIN_PATH, deployment.sha)
        if raw is None:
            raise SettlementError(f"{ATLAS_PIN_PATH} is absent at atlas deployment {deployment.id} ({deployment.sha})")
        pin = parse_pin(raw, f"{ATLAS_PIN_PATH} at {deployment.sha}")
        pins.append({"deployment_id": deployment.id, "sha": deployment.sha, "pin": pin, "pin_id": pin_id(pin)})
    return pins


def main_remote_build_decision(served: ServedPin, advertised: frozenset[str], atlas: AtlasView) -> Decision:
    """r1 and r2 (§6.3): every remote build, including content pushes."""
    reasons: list[str] = []
    record = atlas.binding_record
    if record is None:
        reasons.append("r1: the atlas binding names no run with a valid settlement record")
    elif record.pin_id != pin_id(served.pin):
        reasons.append("r1: the bound atlas record's pin differs from the served pin")
    elif served.atlas is None or (
        record.payload["run_id"] != served.atlas["run_id"]
        or record.payload["run_attempt"] != served.atlas["run_attempt"]
        or record.payload["pages_deployment_id"] != served.atlas["pages_deployment_id"]
        or record.deployment.sha != served.atlas["commit"]
    ):
        reasons.append("r1: the bound atlas record is not the run the binding names")
    if atlas.s_record is None or not atlas.pins_since_s_routes:
        reasons.append("r2: atlas has no S, so no deployment from S onward was checked")
    short = [i for i, routes in enumerate(atlas.pins_since_s_routes) if not routes >= advertised]
    if short:
        reasons.append(f"r2: {len(short)} atlas github-pages deployments from S onward do not cover A")
    return Decision(not reasons, "remote-build" if not reasons else "refused", tuple(reasons))


def main_served_pin_change_decision(
    *,
    context: str,
    base: ServedPin | None,
    new: ServedPin | None,
    newest_record: Record | None,
    l2_set: bool,
    bootstrap_path_present: bool,
    base_unchanged_since_creation: bool,
    new_advertised: frozenset[str],
    atlas: AtlasView | None,
) -> Decision:
    """The main rule for a served-pin change (§6.3): PR CI, merge-group CI and main's build.

    ``context`` is ``pr``, ``merge_group`` or ``build``. ``newest_record`` is
    main's newest valid settlement record (the deployed state). ``base`` is
    the PR or merge-group base's file. In ``build``, when the newest commit
    that touched the path is an ancestor of ``newest_record``'s ref (the file
    has not changed since that deployment), it is the file at that ref;
    otherwise it is the file as it was before that newest change (None when
    absent then). So two undeployed changes in a row fail the base
    comparison, an L2 exit to an unchanged file C = F keeps it (§6.5 L2-4),
    and an exit file C that differs from F fails it, which is exactly when
    the L2 exit waiver applies. A PR or merge group that leaves the file
    unchanged is not a served-pin change (``no-change``).
    ``base_unchanged_since_creation`` is true when the newest commit touching
    the path on the base added it to an absent state. ``atlas`` is required
    only when the new state is remote.
    """
    if context not in ("pr", "merge_group", "build"):
        raise SettlementError(f"unknown context {context!r}")
    deployed_sha = newest_record.payload.get("served_pin_sha256") if newest_record else None
    deployed_mode = newest_record.mode if newest_record else None
    base_sha = base.sha256 if base else None
    base_matches = newest_record is not None and base_sha == deployed_sha
    reasons: list[str] = []

    if new is None and not bootstrap_path_present:
        return Decision(False, "refused", (RETIRED_BOOTSTRAP_MESSAGE,))
    same_bytes = (base is None and new is None) or (base is not None and new is not None and base.sha256 == new.sha256)
    if context != "build" and same_bytes:
        return Decision(True, "no-change")

    # While L2 is set: comparison waived, only a change to local passes (never a deletion).
    if l2_set:
        if new is None or new.mode != "local":
            return Decision(False, "refused", ("while ATLAS_FALLBACK_PIN_SHA is set only mode local passes",))
        return Decision(True, "l2-period-local")

    if new is None and base is None:
        return Decision(True, "unchanged-bootstrap")
    if (
        new is not None
        and base is not None
        and base_matches
        and base.sha256 == new.sha256
        and new.mode == deployed_mode
    ):
        # No change and no transition: base, file and mode are the deployed ones.
        # An L2 record is local, so a remote file equal to F is still local ->
        # remote (t1 to t4). Remote builds still run r1 and r2.
        return Decision(True, "unchanged")

    # Entering bootstrap: only the exact C1 revert.
    if new is None:
        if not base_unchanged_since_creation:
            reasons.append("C1 revert: the base file changed since it was created")
        if newest_record is None:
            reasons.append("C1 revert: main has no valid settlement record")
        elif deployed_mode == "bootstrap":
            pass  # C1 never settled: the base comparison is waived for this case only.
        elif deployed_mode == "local" and not newest_record.is_l2 and base_matches:
            pass  # C1 settled on this same file: the base comparison holds.
        else:
            reasons.append("C1 revert: main's newest valid record is neither C0 bootstrap nor C1 of this file")
        return Decision(not reasons, "c1-revert" if not reasons else "refused", tuple(reasons))

    rule = "base-comparison"
    if not base_matches:
        exit_waiver = context == "build" and newest_record is not None and newest_record.is_l2 and new.mode == "local"
        if exit_waiver:
            rule = "l2-exit-waiver"
        else:
            detail = "the base file differs from the served pin of main's newest settlement record"
            if newest_record is None:
                detail = "main has no valid settlement record"
            return Decision(False, "refused", (f"base comparison: {detail}",))

    if deployed_mode == "bootstrap" and new.mode != "local":
        return Decision(False, "refused", ("bootstrap may be left only for local",))

    if new.mode == "local":
        return Decision(True, rule)

    # New state is remote: t1 to t4.
    if atlas is None:
        raise SettlementError("a remote served-pin change needs the atlas view")
    if deployed_mode == "local" and (newest_record is None or newest_record.pin_id != pin_id(new.pin)):
        reasons.append("t1: leaving local requires the served pin unchanged")
    if not atlas.settled:
        reasons.append("t2: atlas is not settled")
    elif not atlas.s_pin_routes >= new_advertised:
        reasons.append("t2: routes of atlas's S pin do not cover A'")
    if atlas.run_in_flight:
        reasons.append("t3: an atlas deploy.yml run is queued or in progress")
    base_binding = base.atlas if base else None
    if new.atlas != base_binding:
        s = atlas.s_record
        if (
            s is None
            or new.atlas is None
            or (
                s.payload["run_id"] != new.atlas["run_id"]
                or s.payload["run_attempt"] != new.atlas["run_attempt"]
                or s.payload["pages_deployment_id"] != new.atlas["pages_deployment_id"]
                or s.deployment.sha != new.atlas["commit"]
            )
        ):
            reasons.append("t4: a changed binding must name atlas's S")
        elif s.pin_id != pin_id(new.pin):
            reasons.append("t4: S's pin differs from the new served pin")
    return Decision(not reasons, rule if not reasons else "refused", tuple(reasons))


# ---------------------------------------------------------------------------
# Contents, probes and drift
# ---------------------------------------------------------------------------


def contents_at(api: GitHubApi, repo: str, path: str, sha: str) -> bytes | None:
    """Raw bytes of ``path`` at commit ``sha`` (None when absent)."""
    if not _SHA_RE.fullmatch(sha):
        raise SettlementError(f"contents reads are pinned to a 40-hex SHA, got {sha!r}")
    body = api.get(f"repos/{repo}/contents/{urllib.parse.quote(path)}", params={"ref": sha}, allow_404=True)
    if body is None:
        return None
    if not isinstance(body, dict) or body.get("type") != "file" or body.get("encoding") != "base64":
        raise SettlementError(f"{repo}:{path}@{sha} is not a base64 file")
    return base64.b64decode(body["content"])


def probe(
    api: GitHubApi,
    *,
    repo: str,
    environment: str,
    expect_deployment_id: int | None,
    contents_path: str,
    contents_sha: str,
    run_id: int | None,
    run_attempt: int,
) -> dict[str, Any]:
    """The §4.2 cross-repo reads (DR1, DR2): deployments, statuses, contents at a SHA, attempt jobs.

    Without ``run_id`` the run is taken from the chosen deployment's status
    ``log_url``. Returns per-read results plus ``ok``.
    """
    checks: dict[str, Any] = {}
    deployments = [
        Deployment.from_api(d) for d in api.first_page(f"repos/{repo}/deployments", params={"environment": environment})
    ]
    if expect_deployment_id is not None:
        chosen = next((d for d in deployments if d.id == expect_deployment_id), None)
        checks["deployment"] = {
            "ok": chosen is not None,
            "expected": expect_deployment_id,
            "listed": [d.id for d in deployments],
        }
    else:
        chosen = deployments[0] if deployments else None
        checks["deployment"] = {"ok": chosen is not None, "listed": [d.id for d in deployments]}
    status_run: int | None = None
    if chosen is not None:
        statuses = api.first_page(f"repos/{repo}/deployments/{chosen.id}/statuses")
        success = [s for s in statuses if s.get("state") == "success"]
        checks["statuses"] = {
            "ok": bool(success),
            "deployment_id": chosen.id,
            "states": [s.get("state") for s in statuses],
            "log_urls": sorted({str(s.get("log_url")) for s in statuses if s.get("log_url")}),
        }
        for status in statuses:
            parsed = job_id_from_status_url(status.get("log_url"))
            if parsed:
                status_run = parsed[0]
                checks["statuses"]["job_field"] = {"field": "log_url", "run_id": parsed[0], "job_id": parsed[1]}
                break
    else:
        checks["statuses"] = {"ok": False, "detail": "no deployment to read"}
    raw = contents_at(api, repo, contents_path, contents_sha)
    checks["contents"] = {
        "ok": raw is not None,
        "path": contents_path,
        "sha": contents_sha,
        "sha256": sha256_hex(raw) if raw is not None else None,
    }
    target_run = run_id or status_run
    if target_run is None:
        checks["jobs"] = {"ok": False, "detail": "no run id given or found in a status log_url"}
    else:
        jobs = JobIndex(api, repo).jobs(target_run, run_attempt)
        checks["jobs"] = {
            "ok": bool(jobs),
            "run_id": target_run,
            "run_attempt": run_attempt,
            "jobs": [{"id": j.get("id"), "name": j.get("name"), "conclusion": j.get("conclusion")} for j in jobs],
        }
    return {"repo": repo, "ok": all(c.get("ok") for c in checks.values()), "checks": checks}


def drift_report(
    api: GitHubApi, *, source_repo: str, source_sha: str, pairs: Sequence[tuple[Path, str]], current_ref_sha: str | None
) -> dict[str, Any]:
    """Compare vendored files with their canonical copies in ``source_repo``.

    Each local file must equal the canonical file at ``source_sha``
    (provenance). With ``current_ref_sha`` (the source's ``main`` head) it must
    also equal the canonical file there (currency).
    """
    rows = []
    for local, canonical in pairs:
        local_sha = sha256_hex(local.read_bytes()) if local.is_file() else None
        pinned = contents_at(api, source_repo, canonical, source_sha)
        row: dict[str, Any] = {
            "local": str(local),
            "canonical": canonical,
            "local_sha256": local_sha,
            "source_sha256": sha256_hex(pinned) if pinned is not None else None,
        }
        row["provenance_ok"] = local_sha is not None and local_sha == row["source_sha256"]
        if current_ref_sha:
            current = contents_at(api, source_repo, canonical, current_ref_sha)
            row["current_sha256"] = sha256_hex(current) if current is not None else None
            row["current_ok"] = local_sha is not None and local_sha == row["current_sha256"]
        rows.append(row)
    return {
        "source_repo": source_repo,
        "source_sha": source_sha,
        "current_ref_sha": current_ref_sha,
        "files": rows,
        "provenance_ok": all(r["provenance_ok"] for r in rows),
        "current_ok": all(r.get("current_ok", True) for r in rows) if current_ref_sha else None,
    }


def source_reachable(api: GitHubApi, repo: str, sha: str, ref: str = "main") -> bool:
    """Verify step 1: ``sha`` is reachable from ``ref`` of the source repository (compare API)."""
    if not _SHA_RE.fullmatch(sha):
        raise SettlementError(f"source_sha must be a 40-hex commit SHA, got {sha!r}")
    body = api.get(f"repos/{repo}/compare/{sha}...{urllib.parse.quote(ref, safe='')}")
    return isinstance(body, dict) and body.get("status") in ("ahead", "identical")


Fetch = Callable[[str], tuple[int, bytes]]


def _https_fetch(url: str) -> tuple[int, bytes]:
    if not url.startswith("https://"):
        raise SettlementError(f"live checks fetch https only: {url}")
    request = urllib.request.Request(
        url, headers={"Cache-Control": "no-cache", "Pragma": "no-cache", "User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except (OSError, urllib.error.URLError) as exc:
        raise SettlementError(f"GET {url} failed: {exc}") from exc


def manifest_descriptors(manifest: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Every file the manifest names in its ``entries`` and ``decks`` families (``url`` + ``sha256``)."""
    found: list[Mapping[str, Any]] = []

    def walk(node: Any) -> None:
        if isinstance(node, Mapping):
            if isinstance(node.get("url"), str) and isinstance(node.get("sha256"), str):
                found.append(node)
                return
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for family in ("entries", "decks"):
        walk(manifest.get(family))
    return found


def live_check(
    *,
    base_url: str,
    pin: Mapping[str, Any],
    pin_commit: str,
    run_id: int,
    run_attempt: int,
    timeout: dt.timedelta = dt.timedelta(minutes=20),
    poll_seconds: float = 20.0,
    fetch: Fetch = _https_fetch,
    sleep: Callable[[float], None] = time.sleep,
    monotonic: Callable[[], float] = time.monotonic,
    workers: int = 16,
) -> dict[str, Any]:
    """§4.1 live check for atlas run attempt R.

    Every fetch carries ``?r=<run_id>.<run_attempt>.<nonce>`` and
    ``Cache-Control: no-cache``. Polls ``deploy.json`` until it equals R's pin,
    commit, run id and attempt (up to ``timeout``), then checks the sha256 of
    ``current.json``'s manifest against the pin and of every file the manifest
    names. Anything else fails.
    """
    base = base_url.rstrip("/")
    expected = {**dict(pin), "pin_commit": pin_commit, "run_id": run_id, "run_attempt": run_attempt}

    def url(path: str) -> str:
        return f"{base}/{path}?r={run_id}.{run_attempt}.{secrets.token_hex(8)}"

    def get(path: str) -> tuple[int, bytes]:
        return fetch(url(path))

    deadline = monotonic() + timeout.total_seconds()
    polls = 0
    last: Any = None
    while True:
        polls += 1
        status, body = get("deploy.json")
        try:
            last = json.loads(body) if status == 200 else status
        except json.JSONDecodeError:
            last = "unparseable"
        if last == expected:
            break
        if monotonic() >= deadline:
            return {
                "ok": False,
                "deploy_json_polls": polls,
                "checked_paths": 0,
                "failures": [f"deploy.json is {last!r}"],
            }
        sleep(poll_seconds)

    failures: list[str] = []
    status, raw = get("current.json")
    current = json.loads(raw) if status == 200 else None
    if not isinstance(current, dict) or current.get("dataVersion") != pin["data_version"]:
        return {"ok": False, "deploy_json_polls": polls, "checked_paths": 0, "failures": ["current.json mismatch"]}
    manifest_url = str(current.get("manifestUrl", ""))
    status, raw = get(manifest_url)
    if status != 200 or sha256_hex(raw) != pin["manifest_sha256"]:
        return {"ok": False, "deploy_json_polls": polls, "checked_paths": 1, "failures": ["manifest sha256 mismatch"]}
    version_dir = manifest_url.rsplit("/", 1)[0]
    descriptors = manifest_descriptors(json.loads(raw))

    def check(descriptor: Mapping[str, Any]) -> str | None:
        path = f"{version_dir}/{descriptor['url']}"
        got_status, got = get(path)
        if got_status != 200:
            return f"{path}: HTTP {got_status}"
        if sha256_hex(got) != descriptor["sha256"]:
            return f"{path}: sha256 mismatch"
        return None

    with ThreadPoolExecutor(max_workers=workers) as pool:
        failures.extend(f for f in pool.map(check, descriptors) if f)
    return {
        "ok": not failures and bool(descriptors),
        "deploy_json_polls": polls,
        "checked_paths": len(descriptors) + 2,
        "failures": failures[:50] or ([] if descriptors else ["the manifest names no files"]),
    }


def runs_in_flight(api: GitHubApi, repo: str, workflow_file: str = "deploy.yml") -> list[int]:
    """Ids of ``workflow_file`` runs that are queued, waiting or in progress (t3)."""
    ids: list[int] = []
    for status in ("queued", "waiting", "pending", "requested", "in_progress"):
        body = api.get(
            f"repos/{repo}/actions/workflows/{workflow_file}/runs", params={"status": status, "per_page": PAGE_SIZE}
        )
        ids.extend(int(run["id"]) for run in (body or {}).get("workflow_runs", []))
    return sorted(set(ids))


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _emit(doc: Mapping[str, Any], out: Path | None) -> None:
    text = json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True, default=str)
    if out is not None:
        out.write_text(text + "\n", encoding="utf-8")
    print(text)


def _evidence(api: GitHubApi) -> list[dict[str, Any]]:
    return [dataclasses.asdict(e) for e in api.evidence]


def _cmd_state(args: argparse.Namespace) -> int:
    api = GitHubApi()
    state = read_site_state(api, args.site, args.repo)
    dry_run: list[int] = []
    if args.with_dry_run:
        # Listed only to prove the reader ignores it (DR3).
        dry_run = [
            int(d["id"]) for d in api.first_page(f"repos/{state.repo}/deployments", params={"environment": ENV_DRY_RUN})
        ]
    doc = {"state": state.to_json(), "dry_run_deployment_ids": dry_run, "evidence": _evidence(api)}
    _emit(doc, args.out)
    return 0


def _cmd_bind(args: argparse.Namespace) -> int:
    api = GitHubApi()
    try:
        binding = bind_pages_deployment(
            api, args.repo or SITE_REPOS[args.site], args.site, args.run_id, args.run_attempt
        )
    except SettlementError as exc:
        _emit({"ok": False, "error": str(exc), "evidence": _evidence(api)}, args.out)
        return 1
    if args.require_newest:
        newest = next(pages_deployments(api, args.repo or SITE_REPOS[args.site]), None)
        if newest is None or newest.id != binding["pages_deployment_id"]:
            _emit({"ok": False, "error": "superseded", "binding": binding, "evidence": _evidence(api)}, args.out)
            return 1
    _emit({"ok": True, "binding": binding, "evidence": _evidence(api)}, args.out)
    return 0


def _cmd_write(args: argparse.Namespace) -> int:
    payload = json.loads(args.payload.read_text(encoding="utf-8"))
    site = payload.get("site") if isinstance(payload, dict) else None
    if site not in SITES:
        raise SettlementError(f"payload site must be one of {SITES}")
    api = GitHubApi()
    result = write_record(api, args.repo or SITE_REPOS[site], args.sha, payload)
    _emit({"ok": result["payload_equal"], "record": result}, args.out)
    return 0 if result["payload_equal"] else 1


def _read_routes(path: Path) -> frozenset[str]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    routes = doc.get("routes") if isinstance(doc, dict) else doc
    if not isinstance(routes, list) or not all(isinstance(r, str) for r in routes):
        raise SettlementError(f"{path}: expected a JSON list of routes or {{'routes': [...]}}")
    return frozenset(routes)


def _cmd_authorize(args: argparse.Namespace) -> int:
    api = GitHubApi()
    pin = parse_pin(args.pin.read_bytes(), str(args.pin))
    if args.narrowing_only:
        # deploy step 2: re-evaluate (b) against main's records just before deploy-pages.
        now = utc_now()
        main_only = read_site_state(api, "main", args.main_repo)
        held = None
        if main_only.settled and main_only.record is not None and main_only.record.mode == "local":
            held = main_local_hold_start(api, pin, args.main_repo, now=now)
        reasons = narrowing_reasons(
            pin=pin,
            main_newest=main_only.newest_pages,
            main_record=main_only.record,
            main_settled=main_only.settled,
            main_local_since=held,
            now=now,
        )
        decision = Decision(not reasons, "b-authorized-narrowing" if not reasons else "refused", tuple(reasons))
        _emit({**decision.to_json(), "pin_id": pin_id(pin), "evidence": _evidence(api)}, args.out)
        return 0 if decision.allowed else 1
    if args.pin_routes is None:
        raise SettlementError("--pin-routes is required unless --narrowing-only")
    atlas = read_site_state(api, "atlas", args.atlas_repo)
    s_pin = atlas.record.pin if atlas.record else None
    if s_pin is not None and args.s_pin_routes is None:
        _emit(
            {"allowed": False, "rule": "refused", "reasons": ["S exists; --s-pin-routes is required"], "s_pin": s_pin},
            args.out,
        )
        return 2
    s_routes = _read_routes(args.s_pin_routes) if s_pin is not None else frozenset()
    if s_pin is not None and args.s_pin_id and args.s_pin_id != pin_id(s_pin):
        raise SettlementError("--s-pin-routes was computed for a different pin than atlas's S")
    pin_routes = _read_routes(args.pin_routes)
    now = utc_now()
    main: SiteState | None = None
    since = None
    if not pin_routes >= s_routes:
        # Only a narrowing reads main (rule (b)).
        main = read_site_state(api, "main", args.main_repo)
        if main.settled and main.record is not None and main.record.mode == "local":
            since = main_local_hold_start(api, pin, args.main_repo, now=now)
    decision = atlas_publish_decision(
        pin=pin,
        pin_routes=pin_routes,
        s_pin_routes=s_routes,
        main_newest=main.newest_pages if main else None,
        main_record=main.record if main else None,
        main_settled=main.settled if main else False,
        main_local_since=since,
        now=now,
    )
    _emit(
        {
            **decision.to_json(),
            "pin_id": pin_id(pin),
            "atlas_state": atlas.to_json(),
            "main_state": main.to_json() if main else None,
            "main_local_since": format_time(since) if since else None,
            "evidence": _evidence(api),
        },
        args.out,
    )
    return 0 if decision.allowed else 1


def _cmd_pin(args: argparse.Namespace) -> int:
    pin = parse_pin(args.file.read_bytes(), str(args.file))
    problems = []
    if args.source_repo and pin["source_repo"] != args.source_repo:
        problems.append(f"source_repo is {pin['source_repo']!r}, not {args.source_repo!r}")
    reachable = None
    if args.reachable_from and not problems:
        reachable = source_reachable(GitHubApi(), pin["source_repo"], pin["source_sha"], args.reachable_from)
        if not reachable:
            problems.append(f"source_sha {pin['source_sha']} is not reachable from {args.reachable_from}")
    _emit({"ok": not problems, "pin_id": pin_id(pin), "reachable": reachable, "problems": problems}, args.out)
    return 0 if not problems else 1


def _cmd_pin_id(args: argparse.Namespace) -> int:
    print(pin_id(parse_pin(args.file.read_bytes(), str(args.file))))
    return 0


def _cmd_payload(args: argparse.Namespace) -> int:
    pin = parse_pin(args.pin.read_bytes(), str(args.pin))
    report = json.loads(args.tree_report.read_text(encoding="utf-8"))
    fields: dict[str, Any] = {
        "run_id": args.run_id,
        "run_attempt": args.run_attempt,
        "settle_run_id": args.settle_run_id,
        "settle_run_attempt": args.settle_run_attempt,
        "pages_deployment_id": args.pages_deployment_id,
        **pin,
        "tree_digest": report.get("tree_digest"),
        "route_set_sha256": report.get("route_set_sha256"),
        "proven_at": format_time(utc_now()),
    }
    if args.site == "main":
        fields.update(mode=args.mode, served_pin_sha256=args.served_pin_sha256, l2_fallback_sha=args.l2_fallback_sha)
    _emit(build_payload(args.site, **fields), args.out)
    return 0


def _cmd_live_check(args: argparse.Namespace) -> int:
    result = live_check(
        base_url=args.base_url,
        pin=parse_pin(args.pin.read_bytes(), str(args.pin)),
        pin_commit=args.pin_commit,
        run_id=args.run_id,
        run_attempt=args.run_attempt,
        timeout=dt.timedelta(minutes=args.timeout_minutes),
    )
    _emit(result, args.out)
    return 0 if result["ok"] else 1


def _cmd_probe(args: argparse.Namespace) -> int:
    api = GitHubApi()
    result = probe(
        api,
        repo=args.repo,
        environment=args.environment,
        expect_deployment_id=args.expect_deployment_id,
        contents_path=args.contents_path,
        contents_sha=args.contents_sha,
        run_id=args.run_id,
        run_attempt=args.run_attempt,
    )
    _emit({**result, "evidence": _evidence(api)}, args.out)
    return 0 if result["ok"] else 1


def _cmd_drift(args: argparse.Namespace) -> int:
    api = GitHubApi()
    pairs = []
    for spec in args.pair:
        local, _, canonical = spec.partition("=")
        if not local or not canonical:
            raise SettlementError(f"--pair must be LOCAL=CANONICAL, got {spec!r}")
        pairs.append((Path(local), canonical))
    current = None
    if args.current_ref:
        ref = api.get(f"repos/{args.source_repo}/commits/{urllib.parse.quote(args.current_ref, safe='')}")
        current = ref["sha"]
    report = drift_report(
        api, source_repo=args.source_repo, source_sha=args.source_sha, pairs=pairs, current_ref_sha=current
    )
    ok = report["provenance_ok"] and (report["current_ok"] is not False or not args.require_current)
    _emit({**report, "ok": ok, "evidence": _evidence(api)}, args.out)
    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atlas_settlement.py",
        description=(
            "Atlas site-split settlement records and route rules (design v10 §4.2, §6.3). "
            "Reads use GITHUB_TOKEN (or GH_TOKEN); only 'write' changes anything."
        ),
        epilog="Exit status: 0 allowed/ok, 1 refused or check failed, 2 usage or missing input.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    state = sub.add_parser("state", help="Print a site's derived state: S, its record, settled/uncertain.")
    state.add_argument("--site", choices=SITES, required=True)
    state.add_argument("--repo", help="Override the site's repository (owner/name).")
    state.add_argument("--with-dry-run", action="store_true", help="Also list dry-run deployments (DR3 evidence).")
    state.add_argument("--out", type=Path, help="Also write the JSON report here.")
    state.set_defaults(func=_cmd_state)

    bind = sub.add_parser("bind", help="Bind exactly one github-pages deployment to run attempt R's deploy job.")
    bind.add_argument("--site", choices=SITES, required=True)
    bind.add_argument("--repo")
    bind.add_argument("--run-id", type=int, required=True)
    bind.add_argument("--run-attempt", type=int, required=True)
    bind.add_argument("--require-newest", action="store_true", help="Fail 'superseded' unless it is the newest.")
    bind.add_argument("--out", type=Path)
    bind.set_defaults(func=_cmd_bind)

    write = sub.add_parser("write", help="Write the settlement record (settle's last step) and read it back.")
    write.add_argument("--payload", type=Path, required=True, help="Payload JSON built by build_payload.")
    write.add_argument("--sha", required=True, help="The deployed commit SHA (the record's ref).")
    write.add_argument("--repo")
    write.add_argument("--out", type=Path)
    write.set_defaults(func=_cmd_write)

    authorize = sub.add_parser("authorize", help="Evaluate the atlas publish rule for a pin.")
    authorize.add_argument("--pin", type=Path, required=True, help="The candidate pin (JSON object).")
    authorize.add_argument(
        "--pin-routes", type=Path, help="route_set of the candidate tree (required unless --narrowing-only)."
    )
    authorize.add_argument(
        "--narrowing-only",
        action="store_true",
        help="Re-evaluate only rule (b) against main's records (deploy step 2).",
    )
    authorize.add_argument("--s-pin-routes", type=Path, help="route_set of the tree of atlas's S pin.")
    authorize.add_argument("--s-pin-id", help="pin_id the S routes were computed for (checked).")
    authorize.add_argument("--atlas-repo", default=ATLAS_REPO)
    authorize.add_argument("--main-repo", default=MAIN_REPO)
    authorize.add_argument("--out", type=Path)
    authorize.set_defaults(func=_cmd_authorize)

    pin_cmd = sub.add_parser("pin", help="Validate an atlas-pin.json and check its source commit.")
    pin_cmd.add_argument("--file", type=Path, required=True)
    pin_cmd.add_argument("--source-repo", help="Require this source_repo.")
    pin_cmd.add_argument("--reachable-from", metavar="REF", help="Require source_sha reachable from REF.")
    pin_cmd.add_argument("--out", type=Path)
    pin_cmd.set_defaults(func=_cmd_pin)

    pin_id_cmd = sub.add_parser("pin-id", help="Print the pin identity (sha256 of the canonical pin).")
    pin_id_cmd.add_argument("--file", type=Path, required=True)
    pin_id_cmd.set_defaults(func=_cmd_pin_id)

    payload = sub.add_parser("payload", help="Build and validate a settlement record payload.")
    payload.add_argument("--site", choices=SITES, required=True)
    payload.add_argument("--pin", type=Path, required=True)
    payload.add_argument("--run-id", type=int, required=True)
    payload.add_argument("--run-attempt", type=int, required=True)
    payload.add_argument("--settle-run-id", type=int, required=True)
    payload.add_argument("--settle-run-attempt", type=int, required=True)
    payload.add_argument("--pages-deployment-id", type=int, required=True)
    payload.add_argument(
        "--tree-report", type=Path, required=True, help="U1c report with tree_digest, route_set_sha256."
    )
    payload.add_argument("--mode", choices=MAIN_MODES, help="main only.")
    payload.add_argument("--served-pin-sha256", help="main only; omit in bootstrap.")
    payload.add_argument("--l2-fallback-sha", help="main only; the ATLAS_FALLBACK_PIN_SHA an L2 build read.")
    payload.add_argument("--out", type=Path)
    payload.set_defaults(func=_cmd_payload)

    live = sub.add_parser("live-check", help="§4.1 live check of atlas run attempt R.")
    live.add_argument("--base-url", required=True, help="https base of the atlas project site.")
    live.add_argument("--pin", type=Path, required=True, help="R's atlas-pin.json.")
    live.add_argument("--pin-commit", required=True, help="R's commit SHA.")
    live.add_argument("--run-id", type=int, required=True)
    live.add_argument("--run-attempt", type=int, required=True)
    live.add_argument("--timeout-minutes", type=float, default=20.0)
    live.add_argument("--out", type=Path)
    live.set_defaults(func=_cmd_live_check)

    pr = sub.add_parser("probe", help="Cross-repo dry-run reads (DR1, DR2) with per-read evidence.")
    pr.add_argument("--repo", required=True)
    pr.add_argument("--environment", required=True)
    pr.add_argument("--expect-deployment-id", type=int)
    pr.add_argument("--contents-path", required=True)
    pr.add_argument("--contents-sha", required=True)
    pr.add_argument("--run-id", type=int, help="Defaults to the run in the deployment status log_url.")
    pr.add_argument("--run-attempt", type=int, default=1)
    pr.add_argument("--out", type=Path)
    pr.set_defaults(func=_cmd_probe)

    drift = sub.add_parser("drift", help="Check vendored copies against their canonical source files.")
    drift.add_argument("--source-repo", default=MAIN_REPO)
    drift.add_argument("--source-sha", required=True, help="Commit the vendored copies were taken from.")
    drift.add_argument("--pair", action="append", required=True, metavar="LOCAL=CANONICAL")
    drift.add_argument("--current-ref", help="Also compare with this source ref (e.g. heads/main).")
    drift.add_argument("--require-current", action="store_true", help="Fail when the copies are not current.")
    drift.add_argument("--out", type=Path)
    drift.set_defaults(func=_cmd_drift)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except SettlementError as exc:
        print(f"atlas_settlement: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
