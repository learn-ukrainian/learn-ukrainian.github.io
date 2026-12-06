"""Settle one main Pages attempt: bind, prove live, record (atlas site split v10 §4, §4.1, §4.2).

For run attempt R of ``deploy-pages.yml`` on main:

1. R's ``Deploy to GitHub Pages`` job completed with ``success`` and exactly one
   ``github-pages`` deployment binds to it (``atlas_settlement.bind_pages_deployment``).
   On a ``settle`` dispatch that deployment must still be main's newest
   ``github-pages`` deployment, else the run fails ``superseded``.
2. Live check (§4.1, direct, cache-busted): the marker names R; ``/atlas-base.json``
   names the mode's base; then by mode the served tree's digest and route set
   under its base, and the other base's ``current.json`` is 404. An L2 attempt
   (marker ``l2_fallback_sha`` set) makes no ``/atlas/`` request and no atlas API
   call. The marker's served pin is cross-checked against git.
3. Write the settlement record (environment ``settled``). This is the last step.

The result JSON goes to the step output ``result`` for the evidence job, which
no gate reads.
"""

from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import secrets
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.deploy import atlas_settlement as settlement
from scripts.deploy import main_atlas_serving as serving
from scripts.deploy.atlas_settlement import route_set_sha256
from scripts.deploy.verify_atlas_tree import route_set, tree_digest

LIVE_LIMIT_SECONDS = 20 * 60
LIVE_POLL_SECONDS = 20
FETCH_WORKERS = 16
FETCH_RETRIES = 3
USER_AGENT = "learn-ukrainian-pages-settle/1"
ATLAS_DEPLOY_FILE = "deploy.json"


class SettleError(Exception):
    """Settlement failed; ``code`` names the failed check."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------------------
# Live HTTP
# ---------------------------------------------------------------------------

Fetch = Callable[[str], tuple[int, bytes]]


def http_fetch(url: str) -> tuple[int, bytes]:
    """GET ``url`` past caches; return ``(status, body)``. Network errors raise ``OSError``."""
    request = urllib.request.Request(
        url,
        headers={"Cache-Control": "no-cache", "Pragma": "no-cache", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return int(response.status), response.read()
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.read()


class Live:
    """Cache-busted reads of main's live site for one attempt (``?r=<run>.<attempt>.<nonce>.<n>``).

    ``n`` counts requests, so a poll never reuses a URL a CDN may have cached on an earlier poll.
    """

    def __init__(self, origin: str, run_id: int, run_attempt: int, *, fetch: Fetch = http_fetch) -> None:
        self.origin = origin.rstrip("/")
        self.tag = f"{run_id}.{run_attempt}.{secrets.token_hex(8)}"
        self._seq = itertools.count(1)
        self._fetch = fetch
        self.requests: list[dict[str, Any]] = []

    def get(self, path: str) -> tuple[int, bytes]:
        if not path.startswith("/"):
            raise ValueError(f"site path must be absolute: {path!r}")
        query = urllib.parse.urlencode({"r": f"{self.tag}.{next(self._seq)}"})
        url = f"{self.origin}{urllib.parse.quote(path)}?{query}"
        last: OSError | None = None
        for attempt in range(FETCH_RETRIES):
            try:
                status, body = self._fetch(url)
                self.requests.append({"path": path, "status": status})
                return status, body
            except OSError as exc:
                last = exc
                time.sleep(2**attempt)
        raise SettleError("live_fetch", f"GET {path} failed: {last}")


def wait_for_marker(
    live: Live,
    sha: str,
    run_id: int,
    run_attempt: int,
    *,
    limit: float = LIVE_LIMIT_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    """Poll the marker until it names this attempt (limit 20 minutes)."""
    path = f"/.well-known/{serving.marker_name(sha)}"
    deadline = time.monotonic() + limit
    last = "no response"
    while True:
        status, body = live.get(path)
        if status == 200:
            try:
                doc = serving.parse_deployment_marker(body, sha=sha)
            except ValueError as exc:
                last = f"marker invalid: {exc}"
            else:
                if (doc["run_id"], doc["run_attempt"]) == (run_id, run_attempt):
                    return doc
                last = f"marker names run {doc['run_id']} attempt {doc['run_attempt']}"
        else:
            last = f"HTTP {status}"
        if time.monotonic() >= deadline:
            raise SettleError("marker_not_live", f"{path} never named run {run_id} attempt {run_attempt}: {last}")
        sleep(LIVE_POLL_SECONDS)


def wait_for_base_pointer(
    live: Live,
    expected: Mapping[str, Any],
    *,
    limit: float = LIVE_LIMIT_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Poll ``/atlas-base.json`` until it is exactly this attempt's pointer."""
    path = f"/{serving.ATLAS_BASE_FILE}"
    deadline = time.monotonic() + limit
    want = serving.canonical_json(expected)
    last = "no response"
    while True:
        status, body = live.get(path)
        if status == 200 and body == want:
            return
        last = f"HTTP {status}: {body[:200]!r}"
        if time.monotonic() >= deadline:
            raise SettleError("base_pointer_not_live", f"{path} is not {want!r}: {last}")
        sleep(LIVE_POLL_SECONDS)


def fetch_live_tree(live: Live, base: str, dest: Path) -> int:
    """Download the tree served at ``base`` into ``dest``, file by file, from its packaging manifest."""
    status, body = live.get(f"{base}/tree-manifest.json")
    if status != 200:
        raise SettleError("tree_missing", f"{base}/tree-manifest.json returned HTTP {status}")
    try:
        manifest = json.loads(body)
        files = [(str(entry["path"]), int(entry["bytes"])) for entry in manifest["files"]]
    except (ValueError, KeyError, TypeError) as exc:
        raise SettleError("tree_manifest", f"{base}/tree-manifest.json is malformed: {exc}") from exc

    def one(item: tuple[str, int]) -> None:
        archive_path, size = item
        parts = archive_path.split("/")
        if parts[0] != "atlas" or len(parts) < 2 or any(p in {"", ".", ".."} for p in parts) or "\\" in archive_path:
            raise SettleError("tree_manifest", f"unsafe tree path {archive_path!r}")
        rel = "/".join(parts[1:])
        file_status, data = live.get(f"{base}/{rel}")
        if file_status != 200 or len(data) != size:
            raise SettleError("tree_file", f"{base}/{rel}: HTTP {file_status}, {len(data)} bytes, expected {size}")
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    with ThreadPoolExecutor(max_workers=FETCH_WORKERS) as pool:
        list(pool.map(one, files))
    return len(files)


def check_live_tree(live: Live, base: str, marker: Mapping[str, Any]) -> dict[str, Any]:
    """The tree under ``base`` hashes to the marker's tree_digest and route set (§4.1)."""
    with tempfile.TemporaryDirectory(prefix="pages-settle-tree-") as tmp:
        root = Path(tmp)
        count = fetch_live_tree(live, base, root)
        digest = tree_digest(root)
        routes = route_set(root)
    if digest != marker["tree_digest"]:
        raise SettleError(
            "tree_digest", f"live tree under {base} has digest {digest}, marker names {marker['tree_digest']}"
        )
    routes_sha = route_set_sha256(routes)
    if routes_sha != marker["route_set_sha256"]:
        raise SettleError(
            "route_set", f"live tree under {base} has route set {routes_sha}, marker names {marker['route_set_sha256']}"
        )
    return {"base": base, "files": count, "tree_digest": digest, "routes": len(routes)}


def require_404(live: Live, path: str) -> None:
    status, _ = live.get(path)
    if status != 404:
        raise SettleError("not_404", f"{path} returned HTTP {status}, expected 404")


# ---------------------------------------------------------------------------
# Served pin cross-check (git)
# ---------------------------------------------------------------------------


def check_served_pin(repo: Path, sha: str, marker: Mapping[str, Any]) -> None:
    """The marker's served pin is the file the build read: at the deployed SHA, or at the L2 fallback."""
    mode = marker["mode"]
    if mode == "bootstrap":
        if serving.file_at(repo, sha) is not None:
            raise SettleError("served_pin", f"bootstrap marker, but {serving.SERVED_PIN_PATH} exists at {sha}")
        return
    source = marker["l2_fallback_sha"] or sha
    raw = serving.file_at(repo, source)
    if raw is None or serving.sha256_hex(raw) != marker["served_pin_sha256"]:
        raise SettleError("served_pin", f"{serving.SERVED_PIN_PATH} at {source} is not the marker's served pin")
    served = serving.parse_served(raw, f"{serving.SERVED_PIN_PATH}@{source}")
    assert served is not None
    if dict(served.pin) != marker["pin"]:
        raise SettleError("served_pin", "the marker's pin differs from the served-pin file")
    # The marker arrives over the live transport; its tree digest must be the one Git pins.
    if served.tree_digest != marker["tree_digest"]:
        raise SettleError("served_pin", "the marker's tree_digest differs from the served-pin file")
    if marker["l2_fallback_sha"] is None and served.mode != mode:
        raise SettleError("served_pin", f"marker mode {mode} differs from the served-pin file's {served.mode}")


# ---------------------------------------------------------------------------
# Remote (§4.1 remote)
# ---------------------------------------------------------------------------


def atlas_record_for_run(api: settlement.GitHubApi, run_id: int, run_attempt: int) -> settlement.Record | None:
    """The valid atlas settlement record of one atlas run attempt, if any."""
    index = settlement.RecordIndex(api, settlement.ATLAS_REPO, "atlas")
    for pages in settlement.pages_deployments(api, settlement.ATLAS_REPO):
        for record in index.valid_records(pages):
            if (record.payload["run_id"], record.payload["run_attempt"]) == (run_id, run_attempt):
                return record
    return None


def check_remote_live(
    live: Live,
    api: settlement.GitHubApi,
    marker: Mapping[str, Any],
    *,
    routes_for: Callable[[Mapping[str, Any]], frozenset[str]],
) -> dict[str, Any]:
    """``/atlas/deploy.json`` names an atlas run with a valid record whose routes cover A."""
    status, body = live.get(f"{serving.ATLAS_SITE_BASE}/{ATLAS_DEPLOY_FILE}")
    if status != 200:
        raise SettleError("atlas_not_live", f"{serving.ATLAS_SITE_BASE}/{ATLAS_DEPLOY_FILE} returned HTTP {status}")
    try:
        deployed = json.loads(body)
        run_id, run_attempt = int(deployed["run_id"]), int(deployed["run_attempt"])
    except (ValueError, KeyError, TypeError) as exc:
        raise SettleError("atlas_deploy_json", f"atlas {ATLAS_DEPLOY_FILE} is malformed: {exc}") from exc
    record = atlas_record_for_run(api, run_id, run_attempt)
    if record is None:
        raise SettleError("atlas_unsettled", f"atlas run {run_id} attempt {run_attempt} has no valid settlement record")
    advertised = routes_for(marker["pin"])
    if route_set_sha256(advertised) != marker["route_set_sha256"]:
        raise SettleError("route_set", "the served pin's route set is not the marker's")
    atlas_routes = (
        advertised if settlement.pin_id(record.pin) == settlement.pin_id(marker["pin"]) else routes_for(record.pin)
    )
    if not atlas_routes >= advertised:
        raise SettleError("atlas_routes", f"atlas run {run_id} attempt {run_attempt} does not serve every route of A")
    return {"atlas_run_id": run_id, "atlas_run_attempt": run_attempt, "atlas_record": record.deployment.id}


def check_live(
    live: Live,
    api: settlement.GitHubApi,
    repo: Path,
    sha: str,
    run_id: int,
    run_attempt: int,
    *,
    routes_for: Callable[[Mapping[str, Any]], frozenset[str]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run the §4.1 main live check for attempt R; return ``(marker, detail)``."""
    marker = wait_for_marker(live, sha, run_id, run_attempt)
    check_served_pin(repo, sha, marker)
    mode = marker["mode"]
    base = serving.base_for_mode(mode)
    wait_for_base_pointer(live, {"base": base, "sha": sha, "served_pin_sha256": marker["served_pin_sha256"]})
    detail: dict[str, Any] = {"mode": mode, "base": base}
    if mode == "bootstrap":
        detail["tree"] = check_live_tree(live, serving.ATLAS_SITE_BASE, marker)
        require_404(live, f"{serving.MAIN_LOCAL_BASE}/current.json")
    elif mode == "local":
        detail["tree"] = check_live_tree(live, serving.MAIN_LOCAL_BASE, marker)
        if marker["l2_fallback_sha"] is not None:
            detail["atlas"] = "L2: no /atlas/ request and no atlas API call"
        else:
            status, _ = live.get(f"{serving.ATLAS_SITE_BASE}/current.json")
            if status != 404:
                state = settlement.read_site_state(api, "atlas")
                if state.newest_pages is None:
                    raise SettleError(
                        "atlas_path_served", f"{serving.ATLAS_SITE_BASE}/current.json is served before atlas published"
                    )
                detail["atlas"] = f"{serving.ATLAS_SITE_BASE}/ is atlas's (published), not checked"
            else:
                detail["atlas"] = f"{serving.ATLAS_SITE_BASE}/current.json 404"
    else:
        detail["remote"] = check_remote_live(live, api, marker, routes_for=routes_for)
        require_404(live, f"{serving.MAIN_LOCAL_BASE}/current.json")
    return marker, detail


# ---------------------------------------------------------------------------
# Settle
# ---------------------------------------------------------------------------


def settle(
    *,
    api: settlement.GitHubApi,
    live: Live,
    repo: Path,
    run_id: int,
    run_attempt: int,
    settle_run_id: int,
    settle_run_attempt: int,
    routes_for: Callable[[Mapping[str, Any]], frozenset[str]] = serving.routes_of_pin,
    now: Callable[[], dt.datetime] = settlement.utc_now,
) -> dict[str, Any]:
    """Settle main run attempt R; the record write is the last step."""
    bound = settlement.bind_pages_deployment(api, settlement.MAIN_REPO, "main", run_id, run_attempt)
    sha = bound["sha"]
    if (settle_run_id, settle_run_attempt) != (run_id, run_attempt):
        newest = next(settlement.pages_deployments(api, settlement.MAIN_REPO), None)
        if newest is None or newest.id != bound["pages_deployment_id"]:
            raise SettleError(
                "superseded",
                f"pages deployment {bound['pages_deployment_id']} is no longer main's newest github-pages deployment",
            )
    marker, detail = check_live(live, api, repo, sha, run_id, run_attempt, routes_for=routes_for)
    payload = settlement.build_payload(
        "main",
        mode=marker["mode"],
        run_id=run_id,
        run_attempt=run_attempt,
        settle_run_id=settle_run_id,
        settle_run_attempt=settle_run_attempt,
        pages_deployment_id=bound["pages_deployment_id"],
        **marker["pin"],
        served_pin_sha256=marker["served_pin_sha256"],
        l2_fallback_sha=marker["l2_fallback_sha"],
        tree_digest=marker["tree_digest"],
        route_set_sha256=marker["route_set_sha256"],
        proven_at=settlement.format_time(now()),
    )
    written = settlement.write_record(api, settlement.MAIN_REPO, sha, payload)
    if not written.get("payload_equal"):
        raise SettleError("payload_round_trip", "the record's payload read back differs from the one written")
    return {
        "outcome": "settled",
        "sha": sha,
        "binding": bound,
        "live": detail,
        "record_deployment_id": written["deployment_id"],
        "payload": payload,
        "payload_read_back_equal": True,
    }


def _positive(value: str, name: str) -> int:
    if not value.isdigit() or int(value) < 1:
        raise SettleError("bad_input", f"{name} must be a positive integer, got {value!r}")
    return int(value)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-id", required=True, help="Run id of the main run R to settle.")
    parser.add_argument("--run-attempt", required=True, help="Attempt number of R.")
    parser.add_argument("--settle-run-id", required=True, help="This settle run's id.")
    parser.add_argument("--settle-run-attempt", required=True, help="This settle run's attempt.")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Repository checkout (default: .)")
    parser.add_argument("--origin", default=serving.MAIN_SITE_ORIGIN, help="Main site origin.")
    parser.add_argument("--github-output", type=Path, default=None, help="Append step outputs to this file.")
    args = parser.parse_args(argv)

    result: dict[str, Any] = {"outcome": "failed", "run_id": args.run_id, "run_attempt": args.run_attempt}
    code = 1
    try:
        run_id = _positive(args.run_id, "--run-id")
        run_attempt = _positive(args.run_attempt, "--run-attempt")
        api = settlement.GitHubApi()
        live = Live(args.origin, run_id, run_attempt)
        try:
            result = settle(
                api=api,
                live=live,
                repo=args.repo.resolve(),
                run_id=run_id,
                run_attempt=run_attempt,
                settle_run_id=_positive(args.settle_run_id, "--settle-run-id"),
                settle_run_attempt=_positive(args.settle_run_attempt, "--settle-run-attempt"),
            )
            code = 0
        finally:
            result["live_requests"] = len(live.requests)
    except SettleError as exc:
        result.update(error=exc.code, detail=str(exc))
        print(f"::error title=Settle failed ({exc.code})::{exc}")
    except (settlement.SettlementError, serving.ServingRefused) as exc:
        result.update(error=type(exc).__name__, detail=str(exc))
        print(f"::error title=Settle failed::{exc}")
    result.update(run_id=str(args.run_id), run_attempt=str(args.run_attempt))
    print(json.dumps(result, indent=2, sort_keys=True, default=str))
    if args.github_output is not None:
        with args.github_output.open("a", encoding="utf-8") as handle:
            handle.write(f"result={json.dumps(result, sort_keys=True, separators=(',', ':'), default=str)}\n")
            handle.write(f"run-id={args.run_id if str(args.run_id).isdigit() else ''}\n")
            handle.write(f"run-attempt={args.run_attempt if str(args.run_attempt).isdigit() else ''}\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
