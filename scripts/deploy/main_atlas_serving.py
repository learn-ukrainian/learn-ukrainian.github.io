"""Main site's Atlas serving mode (atlas site split v10, unit U2).

Main serves Atlas runtime data in one of three modes (design §2, §6.1):

- ``bootstrap`` — ``deploy/atlas-site/served-pin.json`` is absent. Main vendors the
  ``ATLAS_TREE_*`` tree at the Atlas site base, as before the split, and reads
  nothing from the ``atlas`` repo.
- ``local`` — main vendors the served pin's tree under its own base.
- ``remote`` — main serves no tree; the ``atlas`` project site serves it.

L2 (§6.4): while the repo variable ``ATLAS_FALLBACK_PIN_SHA`` is set, every main
build reads the served pin from that SHA, forces ``local`` and builds no Atlas
reader at all.

The §6.3 decisions (base comparison, L2-period clause, L2 exit waiver, C1 revert,
"bootstrap may be left only for local", t1–t4, r1–r2) live in the shared
library ``scripts/deploy/atlas_settlement.py`` (unit U3). This module gathers the
facts those decisions read: the served-pin file at the checkout, the file the
change starts from, its git history, the replay guard, main's settlement
records and, for remote states only, Atlas's state and route sets. It then
plans the build and writes the marker and ``/atlas-base.json``.

The bases are configured once, in :data:`ATLAS_SITE_BASE` and
:data:`MAIN_LOCAL_BASE`; the workflow and scripts take them from here.

Commands (``--help`` on each):

- ``plan``  — before the site build: decide mode and pin, enforce the rules that
  need no route set, write the plan and step outputs.
- ``emit``  — after vendoring: check the vendored tree against the served pin,
  run the remote rules with A, write the marker and ``/atlas-base.json``.
- ``check-change`` — PR or merge-group CI: evaluate a served-pin change.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.deploy import atlas_settlement as settlement

SERVED_PIN_PATH = "deploy/atlas-site/served-pin.json"

# Site bases (§2): the Atlas project site's base, which main also uses in
# bootstrap, and main's own base for its local copy (D4).
ATLAS_SITE_BASE = "/atlas"
MAIN_LOCAL_BASE = "/atlas-main"
MAIN_SITE_ORIGIN = "https://learn-ukrainian.github.io"

MODES = ("bootstrap", "local", "remote")
# GitHub event name -> the change rule's context in atlas_settlement.
CI_CONTEXTS = {"pull_request": "pr", "merge_group": "merge_group"}
SHA_RE = re.compile(r"[0-9a-f]{40}")
HEX64_RE = re.compile(r"[0-9a-f]{64}")

# §6.3 t3: wait up to 30 minutes for atlas deploy.yml runs to finish.
T3_WAIT_SECONDS = 30 * 60
T3_POLL_SECONDS = 30

# Marker (§4.1): the six fields the design names, plus the record inputs settle
# needs to write the §4.2 payload from the live attempt alone.
MARKER_FILE_PREFIX = "learn-ukrainian-deployment-"
MARKER_KEYS = frozenset(
    {
        "sha",
        "run_id",
        "run_attempt",
        "served_pin_sha256",
        "mode",
        "tree_digest",
        "route_set_sha256",
        "l2_fallback_sha",
        "pin",
    }
)
ATLAS_BASE_FILE = "atlas-base.json"


class ServingRefused(Exception):
    """This evaluation is refused. ``code`` is stable; the message carries the rule's text."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def base_for_mode(mode: str) -> str:
    """The site base that serves Atlas data in ``mode`` (§2)."""
    if mode not in MODES:
        raise ValueError(f"unknown mode {mode!r}")
    return MAIN_LOCAL_BASE if mode == "local" else ATLAS_SITE_BASE


def install_dir_for_mode(mode: str) -> str:
    """The ``dist`` directory the tree installs into; empty when main serves no tree."""
    return "" if mode == "remote" else base_for_mode(mode).strip("/")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(doc: Mapping[str, Any]) -> bytes:
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


# ---------------------------------------------------------------------------
# Git facts
# ---------------------------------------------------------------------------


GIT_TIMEOUT_SECONDS = 120


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args], capture_output=True, check=False, timeout=GIT_TIMEOUT_SECONDS
        )
    except subprocess.TimeoutExpired as exc:
        raise ServingRefused("git_timeout", f"git {' '.join(args)} did not finish in {GIT_TIMEOUT_SECONDS} s") from exc


def file_at(repo: Path, rev: str, path: str = SERVED_PIN_PATH) -> bytes | None:
    """``path`` at ``rev``: its exact bytes, or ``None`` when absent."""
    if _git(repo, "cat-file", "-e", f"{rev}^{{commit}}").returncode != 0:
        raise ServingRefused("git_missing_revision", f"revision {rev} is not in the checkout")
    spec = f"{rev}:{path}"
    if _git(repo, "cat-file", "-e", spec).returncode != 0:
        return None
    shown = _git(repo, "show", spec)
    if shown.returncode != 0:
        raise ServingRefused("git_read_failed", f"cannot read {spec}: {shown.stderr.decode(errors='replace').strip()}")
    return shown.stdout


def newest_touch(repo: Path, rev: str, path: str = SERVED_PIN_PATH) -> str | None:
    """The newest commit reachable from ``rev`` that changed ``path``."""
    log = _git(repo, "log", "-1", "--format=%H", rev, "--", path)
    if log.returncode != 0:
        raise ServingRefused("git_log_failed", f"git log failed: {log.stderr.decode(errors='replace').strip()}")
    return log.stdout.decode().strip() or None


def first_parent(repo: Path, sha: str) -> str | None:
    parent = _git(repo, "rev-parse", "--verify", "--quiet", f"{sha}^1")
    if parent.returncode != 0:
        return None
    return parent.stdout.decode().strip() or None


def added_from_absent(repo: Path, rev: str, path: str = SERVED_PIN_PATH) -> bool:
    """Whether the newest commit on ``rev`` that touched ``path`` added it to an absent state."""
    touch = newest_touch(repo, rev, path)
    if touch is None or file_at(repo, touch, path) is None:
        return False
    parent = first_parent(repo, touch)
    return parent is None or file_at(repo, parent, path) is None


@dataclass(frozen=True)
class ChangeFacts:
    """The served-pin change under evaluation and its history.

    ``base`` is the file the change starts from: the PR or merge-group base, or,
    in main's build, see :func:`build_change`. ``base_unchanged_since_creation``:
    the newest commit that touched the path on the base added it to an absent
    state (C1-revert clause).
    """

    new: bytes | None
    base: bytes | None
    base_unchanged_since_creation: bool


def is_ancestor(repo: Path, older: str, newer: str) -> bool:
    result = _git(repo, "merge-base", "--is-ancestor", older, newer)
    if result.returncode not in (0, 1):
        raise ServingRefused(
            "git_ancestry_failed", f"cannot order {older} and {newer}: {result.stderr.decode(errors='replace').strip()}"
        )
    return result.returncode == 0


def build_change(repo: Path, head: str, new: bytes | None, newest: settlement.Record | None) -> ChangeFacts:
    """Main's build: the base of the served-pin change ``head`` deploys (§6.3).

    When the file has not changed since the ref of main's newest valid record,
    the base is the file at that ref: the deployed state's own file. After an L2
    record it differs from the record's served pin, which is when the L2 exit
    waiver applies, and an unchanged file keeps the base comparison (§6.5 L2-4).
    When the file changed after that ref, the base is the file before the newest
    change, so two undeployed changes in a row fail the base comparison
    ("changes are deployed one at a time"). A ref missing from the checkout fails
    closed in ``file_at``.
    """
    touch = newest_touch(repo, head)
    if newest is not None and (touch is None or is_ancestor(repo, touch, newest.deployment.sha)):
        ref = newest.deployment.sha
        return ChangeFacts(new, file_at(repo, ref), added_from_absent(repo, ref))
    parent = first_parent(repo, touch) if touch is not None else None
    if parent is None:
        return ChangeFacts(new, None, False)
    return ChangeFacts(new, file_at(repo, parent), added_from_absent(repo, parent))


def ci_change(repo: Path, base_rev: str, head: str) -> ChangeFacts:
    """PR or merge-group CI: the change is ``base_rev`` -> ``head``."""
    return ChangeFacts(file_at(repo, head), file_at(repo, base_rev), added_from_absent(repo, base_rev))


def replay_guard(checkout: bytes | None, main_file: bytes | None) -> None:
    """A deployable build reads the checkout's file only if it equals refs/heads/main's (§6.1)."""
    if checkout != main_file:
        raise ServingRefused(
            "replay_guard",
            f"replay guard: the checkout's {SERVED_PIN_PATH} differs from the one at refs/heads/main",
        )


def parse_served(raw: bytes | None, where: str) -> settlement.ServedPin | None:
    if raw is None:
        return None
    try:
        return settlement.ServedPin.parse(raw)
    except settlement.SettlementError as exc:
        raise ServingRefused("malformed_served_pin", f"{where}: {exc}") from exc


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------


@dataclass
class Plan:
    """What one main build serves, and the rules still to run once A is known."""

    mode: str
    pin: dict[str, Any] | None
    served_pin_sha256: str | None
    l2_fallback_sha: str | None
    expected_tree_digest: str | None
    # The served-pin file bytes this build serves (None in bootstrap).
    served_raw: bytes | None
    # Deferred rule inputs for a remote state (A is the served tree's route set).
    remote_change: dict[str, Any] | None = None
    log: list[str] = field(default_factory=list)

    @property
    def base(self) -> str:
        return base_for_mode(self.mode)

    @property
    def install_dir(self) -> str:
        return install_dir_for_mode(self.mode)

    @property
    def asset(self) -> tuple[str, str] | None:
        if self.pin is None:
            return None
        return str(self.pin["asset_id"]), str(self.pin["asset_sha256"])

    def to_json(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "base": self.base,
            "install_dir": self.install_dir,
            "pin": self.pin,
            "served_pin_sha256": self.served_pin_sha256,
            "l2_fallback_sha": self.l2_fallback_sha,
            "expected_tree_digest": self.expected_tree_digest,
            "served_raw": None if self.served_raw is None else self.served_raw.decode("utf-8"),
            "remote_change": self.remote_change,
            "log": self.log,
        }

    @classmethod
    def from_json(cls, doc: Mapping[str, Any]) -> Plan:
        raw = doc["served_raw"]
        return cls(
            mode=doc["mode"],
            pin=doc["pin"],
            served_pin_sha256=doc["served_pin_sha256"],
            l2_fallback_sha=doc["l2_fallback_sha"],
            expected_tree_digest=doc["expected_tree_digest"],
            served_raw=None if raw is None else raw.encode("utf-8"),
            remote_change=doc["remote_change"],
            log=list(doc["log"]),
        )


def _bootstrap_pin(asset_id: str, asset_sha256: str) -> dict[str, Any] | None:
    """The bootstrap pin from ATLAS_TREE_*; completed from the vendored tree at emit time."""
    if not asset_id and not asset_sha256:
        return None
    if not re.fullmatch(r"[1-9][0-9]*", asset_id) or not HEX64_RE.fullmatch(asset_sha256):
        raise ServingRefused("malformed_bootstrap_pin", "ATLAS_TREE_ASSET_ID and ATLAS_TREE_SHA256 are malformed")
    return {"asset_id": int(asset_id), "asset_sha256": asset_sha256}


def _plan_from_served(served: settlement.ServedPin, raw: bytes, *, l2_fallback_sha: str | None) -> Plan:
    return Plan(
        mode=served.mode,
        pin=dict(served.pin),
        served_pin_sha256=served.sha256,
        l2_fallback_sha=l2_fallback_sha,
        expected_tree_digest=served.tree_digest,
        served_raw=raw,
    )


def main_newest_record(api: settlement.GitHubApi) -> settlement.Record | None:
    """S for main: the newest valid record, read by U3's bounded walk (§6.3)."""
    return settlement.read_site_state(api, "main").record


def valid_main_records(api: settlement.GitHubApi) -> list[settlement.Record]:
    """Every valid main settlement record, newest first.

    Only L2 needs this full walk (the fallback SHA's record may be any of them);
    every other caller reads S through ``main_newest_record``.
    """
    index = settlement.RecordIndex(api, settlement.MAIN_REPO, "main")
    records: list[settlement.Record] = []
    for pages in settlement.pages_deployments(api, settlement.MAIN_REPO):
        records.extend(index.valid_records(pages))
    records.sort(key=lambda r: (r.deployment.created_at, r.deployment.id), reverse=True)
    return records


def plan_l2(repo: Path, fallback_sha: str, records: Sequence[settlement.Record]) -> Plan:
    """§6.4 steps 1–4: serve the fallback file locally. Reads only main's own records."""
    if not SHA_RE.fullmatch(fallback_sha):
        raise ServingRefused("l2_malformed", "ATLAS_FALLBACK_PIN_SHA must be a full lowercase commit SHA")
    raw = file_at(repo, fallback_sha)
    if raw is None:
        raise ServingRefused(
            "l2_bootstrap_fallback",
            f"ATLAS_FALLBACK_PIN_SHA {fallback_sha} has no {SERVED_PIN_PATH}: a bootstrap SHA is not an L2 fallback",
        )
    bound = next(
        (r for r in records if r.deployment.sha == fallback_sha and r.mode in ("local", "remote")),
        None,
    )
    if bound is None:
        raise ServingRefused(
            "l2_unsettled_fallback",
            f"ATLAS_FALLBACK_PIN_SHA {fallback_sha} is not the ref of a valid local or remote settlement record",
        )
    if sha256_hex(raw) != bound.payload.get("served_pin_sha256"):
        raise ServingRefused(
            "l2_fallback_mismatch",
            f"served-pin.json at {fallback_sha} does not match record {bound.deployment.id}'s served_pin_sha256",
        )
    served = parse_served(raw, f"{SERVED_PIN_PATH}@{fallback_sha}")
    assert served is not None
    plan = _plan_from_served(served, raw, l2_fallback_sha=fallback_sha)
    plan.mode = "local"
    plan.log.append(
        f"L2: serving {SERVED_PIN_PATH} from {fallback_sha} (record {bound.deployment.id}) at {plan.base}; "
        "the checkout file is ignored and no Atlas request is made"
    )
    return plan


def plan_build(
    repo: Path,
    *,
    head: str,
    main_rev: str | None,
    l2_fallback_sha: str,
    bootstrap_asset_id: str,
    bootstrap_asset_sha256: str,
    records: Sequence[settlement.Record],
) -> Plan:
    """Decide main's build (§6.1): L2, else the checkout's served pin under the rules.

    ``records`` are main's valid settlement records, newest first; the build
    reads nothing else remotely before the site build.
    """
    if l2_fallback_sha:
        return plan_l2(repo, l2_fallback_sha, records)

    checkout = file_at(repo, head)
    if main_rev is not None:
        replay_guard(checkout, file_at(repo, main_rev))
    new = parse_served(checkout, SERVED_PIN_PATH)
    newest = records[0] if records else None
    change = build_change(repo, head, checkout, newest)
    plan = (
        Plan("bootstrap", _bootstrap_pin(bootstrap_asset_id, bootstrap_asset_sha256), None, None, None, None)
        if new is None or checkout is None
        else _plan_from_served(new, checkout, l2_fallback_sha=None)
    )
    plan.log.append(
        f"newest valid main record: {newest.deployment.id if newest else 'none'} "
        f"({newest.mode if newest else 'n/a'}); served pin: {plan.served_pin_sha256 or 'absent (bootstrap)'}"
    )
    _decide_change(plan, change, newest, context="build", l2_set=False)
    return plan


def _decide_change(
    plan: Plan,
    change: ChangeFacts,
    newest: settlement.Record | None,
    *,
    context: str,
    l2_set: bool,
) -> None:
    """Run the §6.3 change rule now, or defer it to ``emit`` when the new state is remote."""
    new = parse_served(change.new, SERVED_PIN_PATH)
    base = parse_served(change.base, f"{SERVED_PIN_PATH} (base)")
    facts = {
        "context": context,
        "base_raw": None if change.base is None else change.base.decode("utf-8"),
        "new_raw": None if change.new is None else change.new.decode("utf-8"),
        "l2_set": l2_set,
        "base_unchanged_since_creation": change.base_unchanged_since_creation,
    }
    if new is not None and new.mode == "remote":
        plan.remote_change = facts
        plan.log.append("remote state: the change rule and r1-r2 run once A is known")
        return
    decision = settlement.main_served_pin_change_decision(
        context=context,
        base=base,
        new=new,
        newest_record=newest,
        l2_set=l2_set,
        bootstrap_path_present=True,
        base_unchanged_since_creation=change.base_unchanged_since_creation,
        new_advertised=frozenset(),
        atlas=None,
    )
    _require(decision, plan.log)


def _require(decision: settlement.Decision, log: list[str]) -> None:
    if not decision.allowed:
        raise ServingRefused(decision.rule, "; ".join(decision.reasons) or decision.rule)
    log.append(f"rule {decision.rule}: admitted")


# ---------------------------------------------------------------------------
# Remote rules (t1–t4, r1–r2), given A
# ---------------------------------------------------------------------------


def _safe_extract_atlas(archive: Path, dest: Path) -> Path:
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            name = info.filename
            parts = name.split("/")
            if name.startswith("/") or "\\" in name or ".." in parts or parts[0] != "atlas":
                raise ServingRefused("unsafe_archive", f"unsafe archive member {name!r}")
        zf.extractall(dest)
    return dest / "atlas"


def routes_of_pin(pin: Mapping[str, Any], *, archive: Path | None = None) -> frozenset[str]:
    """A pin's route set, from its integrity-checked release asset (or a local copy)."""
    from scripts.deploy.vendor_atlas_tree import download_release_asset, verify_archive_digest
    from scripts.deploy.verify_atlas_tree import route_set

    with tempfile.TemporaryDirectory(prefix="atlas-pin-routes-") as tmp:
        path = Path(tmp) / "pin.zip"
        if archive is not None and archive.is_file():
            data = archive.read_bytes()
        else:
            data = download_release_asset(str(pin["asset_id"]), repo=str(pin["source_repo"]))
        verify_archive_digest(data, str(pin["asset_sha256"]))
        path.write_bytes(data)
        return route_set(_safe_extract_atlas(path, Path(tmp) / "x"))


def wait_for_atlas_idle(api: settlement.GitHubApi, *, sleep: Callable[[float], None] = time.sleep) -> bool:
    """t3: whether an atlas deploy.yml run is still queued or in progress after 30 minutes."""
    deadline = time.monotonic() + T3_WAIT_SECONDS
    while True:
        if not settlement.runs_in_flight(api, settlement.ATLAS_REPO):
            return False
        if time.monotonic() >= deadline:
            return True
        sleep(T3_POLL_SECONDS)


def atlas_view(
    api: settlement.GitHubApi,
    served: settlement.ServedPin,
    advertised: frozenset[str],
    *,
    routes_for: Callable[[Mapping[str, Any]], frozenset[str]],
    check_in_flight: bool,
) -> settlement.AtlasView:
    """Read what main's remote rules need from atlas (§6.3).

    t3's wait runs first, so the records read below include any atlas run that settled while waiting.
    """
    run_in_flight = wait_for_atlas_idle(api) if check_in_flight else False
    state = settlement.read_site_state(api, "atlas")
    served_id = settlement.pin_id(served.pin)

    def routes(pin: Mapping[str, Any]) -> frozenset[str]:
        return advertised if settlement.pin_id(pin) == served_id else routes_for(pin)

    s_routes = routes(state.record.pin) if state.record is not None else frozenset()
    since = settlement.atlas_pins_since_s(api, state) if state.record is not None else []
    binding = settlement.record_for_binding(api, served.atlas) if served.atlas is not None else None
    return settlement.AtlasView(
        settled=state.settled,
        s_record=state.record,
        binding_record=binding,
        s_pin_routes=s_routes,
        pins_since_s_routes=tuple(routes(item["pin"]) for item in since),
        run_in_flight=run_in_flight,
    )


def check_remote(
    plan: Plan,
    advertised: frozenset[str],
    api: settlement.GitHubApi,
    *,
    newest: settlement.Record | None,
    routes_for: Callable[[Mapping[str, Any]], frozenset[str]],
) -> None:
    """Every remote build (r1, r2) plus, for a transition into remote, t1–t4."""
    if plan.mode != "remote" or plan.served_raw is None or plan.remote_change is None:
        raise ServingRefused("remote_checks_not_remote", "remote checks apply only to a remote served pin")
    served = parse_served(plan.served_raw, SERVED_PIN_PATH)
    assert served is not None
    change = plan.remote_change
    base_raw = change["base_raw"]
    new_raw = change["new_raw"]
    base = parse_served(None if base_raw is None else base_raw.encode("utf-8"), f"{SERVED_PIN_PATH} (base)")
    new = parse_served(None if new_raw is None else new_raw.encode("utf-8"), SERVED_PIN_PATH)
    # t3 waits for atlas runs only when the deployed state is not already this remote file.
    unchanged = (
        newest is not None
        and newest.payload.get("served_pin_sha256") == served.sha256
        and newest.mode == served.mode
        and not change["l2_set"]
    )
    view = atlas_view(api, served, advertised, routes_for=routes_for, check_in_flight=not unchanged)
    decision = settlement.main_served_pin_change_decision(
        context=change["context"],
        base=base,
        new=new,
        newest_record=newest,
        l2_set=bool(change["l2_set"]),
        bootstrap_path_present=True,
        base_unchanged_since_creation=bool(change["base_unchanged_since_creation"]),
        new_advertised=advertised,
        atlas=view,
    )
    _require(decision, plan.log)
    if change["context"] == "build":
        _require(settlement.main_remote_build_decision(served, advertised, view), plan.log)


# ---------------------------------------------------------------------------
# Marker and base pointer (§4.1, §3 U7)
# ---------------------------------------------------------------------------


def marker_name(sha: str) -> str:
    return f"{MARKER_FILE_PREFIX}{sha}.txt"


def marker_document(
    *,
    sha: str,
    run_id: int,
    run_attempt: int,
    plan: Plan,
    tree_digest: str,
    route_set_sha256: str,
) -> dict[str, Any]:
    return {
        "sha": sha,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "served_pin_sha256": plan.served_pin_sha256,
        "mode": plan.mode,
        "tree_digest": tree_digest,
        "route_set_sha256": route_set_sha256,
        "l2_fallback_sha": plan.l2_fallback_sha,
        "pin": plan.pin,
    }


def parse_deployment_marker(body: bytes, *, sha: str) -> dict[str, Any]:
    """Return the marker document if ``body`` is its exact canonical encoding for ``sha``."""
    try:
        doc = json.loads(body.decode("ascii"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"marker body is not ASCII JSON: {exc}") from exc
    if not isinstance(doc, dict) or set(doc) != MARKER_KEYS:
        raise ValueError(f"marker keys must be exactly {sorted(MARKER_KEYS)}")
    if canonical_json(doc) != body:
        raise ValueError("marker body is not canonical JSON followed by one newline")
    if doc["sha"] != sha:
        raise ValueError("marker sha is not the deployed commit")
    for name in ("run_id", "run_attempt"):
        value = doc[name]
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"marker {name} must be a positive integer")
    if doc["mode"] not in MODES:
        raise ValueError("marker mode must be bootstrap, local or remote")
    for name in ("tree_digest", "route_set_sha256"):
        if not isinstance(doc[name], str) or not HEX64_RE.fullmatch(doc[name]):
            raise ValueError(f"marker {name} must be 64 lowercase hex characters")
    served = doc["served_pin_sha256"]
    if (doc["mode"] == "bootstrap") != (served is None):
        raise ValueError("marker served_pin_sha256 is null exactly in bootstrap")
    if served is not None and (not isinstance(served, str) or not HEX64_RE.fullmatch(served)):
        raise ValueError("marker served_pin_sha256 must be null or 64 lowercase hex characters")
    fallback = doc["l2_fallback_sha"]
    if fallback is not None and (
        doc["mode"] != "local" or not isinstance(fallback, str) or not SHA_RE.fullmatch(fallback)
    ):
        raise ValueError("marker l2_fallback_sha must be null, or a full commit SHA in local mode")
    problems = settlement.pin_problems(doc["pin"]) if isinstance(doc["pin"], dict) else ["pin is not an object"]
    if problems:
        raise ValueError("marker pin: " + "; ".join(problems))
    return doc


def atlas_base_document(*, sha: str, plan: Plan) -> dict[str, Any]:
    return {"base": plan.base, "sha": sha, "served_pin_sha256": plan.served_pin_sha256}


def write_site_identity(
    dist: Path,
    *,
    sha: str,
    run_id: int,
    run_attempt: int,
    plan: Plan,
    tree_digest: str,
    route_set_sha256: str,
) -> tuple[Path, Path]:
    """Write the marker and ``/atlas-base.json`` into ``dist``."""
    body = canonical_json(
        marker_document(
            sha=sha,
            run_id=run_id,
            run_attempt=run_attempt,
            plan=plan,
            tree_digest=tree_digest,
            route_set_sha256=route_set_sha256,
        )
    )
    parse_deployment_marker(body, sha=sha)
    marker = dist / ".well-known" / marker_name(sha)
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_bytes(body)
    pointer = dist / ATLAS_BASE_FILE
    pointer.write_bytes(canonical_json(atlas_base_document(sha=sha, plan=plan)))
    return marker, pointer


def complete_bootstrap_pin(
    pin: Mapping[str, Any], tree_root: Path, *, repo: str, api: settlement.GitHubApi
) -> dict[str, Any]:
    """Fill a bootstrap pin's remaining fields from the vendored tree and its release.

    ``data_version`` and ``manifest_sha256`` come from the tree's CURRENT
    generation; ``source_sha`` is the commit of the release tag that holds the
    asset, in main's own repo (never the atlas repo).
    """
    current = json.loads((tree_root / "current.json").read_bytes())
    manifest = (tree_root / current["manifestUrl"]).read_bytes()
    asset = api.get(f"repos/{repo}/releases/assets/{int(pin['asset_id'])}")
    tag = str(asset["browser_download_url"]).split("/releases/download/", 1)[1].split("/", 1)[0]
    ref = api.get(f"repos/{repo}/git/ref/tags/{tag}")
    obj = ref["object"]
    while obj["type"] == "tag":
        obj = api.get(f"repos/{repo}/git/tags/{obj['sha']}")["object"]
    if obj["type"] != "commit":
        raise ServingRefused("bootstrap_pin_source", f"release tag {tag} does not name a commit")
    completed = {
        "source_repo": repo,
        "source_sha": obj["sha"],
        "asset_id": int(pin["asset_id"]),
        "asset_sha256": pin["asset_sha256"],
        "data_version": current["dataVersion"],
        "manifest_sha256": sha256_hex(manifest),
    }
    problems = settlement.pin_problems(completed)
    if problems:
        raise ServingRefused("bootstrap_pin_source", "bootstrap pin: " + "; ".join(problems))
    return completed


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _write_outputs(path: Path | None, outputs: Mapping[str, str]) -> None:
    if path is None:
        return
    with path.open("a", encoding="utf-8") as handle:
        for key, value in outputs.items():
            if "\n" in value or "\r" in value:
                raise ValueError(f"output {key} must be one line")
            handle.write(f"{key}={value}\n")


def _print_log(lines: Sequence[str]) -> None:
    for line in lines:
        print(f"atlas-serving: {line}")


def _cmd_plan(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    api = settlement.GitHubApi()
    l2_fallback_sha = os.environ.get("ATLAS_FALLBACK_PIN_SHA", "").strip()
    if l2_fallback_sha:
        records = valid_main_records(api)
    else:
        newest = main_newest_record(api)
        records = [newest] if newest is not None else []
    plan = plan_build(
        repo,
        head=args.head,
        main_rev=args.main_rev if args.deployable else None,
        l2_fallback_sha=l2_fallback_sha,
        bootstrap_asset_id=os.environ.get("ATLAS_TREE_ASSET_ID", "").strip(),
        bootstrap_asset_sha256=os.environ.get("ATLAS_TREE_SHA256", "").strip(),
        records=records,
    )
    if args.deployable:
        plan.log.insert(0, "deployable build: replay guard passed against refs/heads/main")
    else:
        plan.log.insert(0, "proof build: the checkout's served pin is read; nothing deploys")
    _print_log(plan.log)
    args.plan_out.write_text(json.dumps(plan.to_json(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    asset = plan.asset
    _write_outputs(
        args.github_output,
        {
            "mode": plan.mode,
            "base": plan.base,
            "install-dir": plan.install_dir,
            "asset-id": asset[0] if asset else "",
            "asset-sha256": asset[1] if asset else "",
            "served-pin-sha256": plan.served_pin_sha256 or "",
            "l2-fallback-sha": plan.l2_fallback_sha or "",
        },
    )
    return 0


def _cmd_emit(args: argparse.Namespace) -> int:
    plan = Plan.from_json(json.loads(args.plan.read_text(encoding="utf-8")))
    metrics = json.loads(args.metrics.read_text(encoding="utf-8"))
    if metrics.get("skipped"):
        raise ServingRefused("no_tree", "the Atlas tree was not vendored: every mode serves or verifies one tree")
    digest = metrics["tree_digest"]
    routes_sha = metrics["route_set_sha256"]
    if plan.expected_tree_digest is not None and digest != plan.expected_tree_digest:
        raise ServingRefused(
            "tree_digest_mismatch",
            f"the vendored tree's digest {digest} is not the served pin's tree_digest {plan.expected_tree_digest}",
        )
    if metrics.get("install_dir", "") != plan.install_dir:
        raise ServingRefused("install_dir_mismatch", "the tree was not installed where the mode serves it")
    api = settlement.GitHubApi()
    if plan.mode == "remote":
        archive = args.archive if args.archive and args.archive.is_file() else None
        assert plan.pin is not None
        advertised = routes_of_pin(plan.pin, archive=archive)
        if settlement.route_set_sha256(advertised) != routes_sha:
            raise ServingRefused("route_set_mismatch", "A differs between the vendoring and the remote checks")
        check_remote(plan, advertised, api, newest=main_newest_record(api), routes_for=routes_of_pin)
    if plan.mode == "bootstrap":
        assert plan.pin is not None
        plan.pin = complete_bootstrap_pin(
            plan.pin,
            args.dist / plan.install_dir,
            repo=os.environ.get("GITHUB_REPOSITORY", settlement.MAIN_REPO),
            api=api,
        )
    marker, pointer = write_site_identity(
        args.dist,
        sha=args.sha,
        run_id=args.run_id,
        run_attempt=args.run_attempt,
        plan=plan,
        tree_digest=digest,
        route_set_sha256=routes_sha,
    )
    _print_log(plan.log)
    print(
        f"atlas-serving: wrote {marker.relative_to(args.dist)} and {pointer.relative_to(args.dist)} (mode {plan.mode})"
    )
    return 0


def _cmd_check_change(args: argparse.Namespace) -> int:
    repo = Path(args.repo).resolve()
    change = ci_change(repo, args.base, args.head)
    if change.new == change.base:
        print(f"atlas-serving: {SERVED_PIN_PATH} unchanged between base and head; no served-pin rule applies")
        return 0
    api = settlement.GitHubApi()
    newest = main_newest_record(api)
    new = parse_served(change.new, SERVED_PIN_PATH)
    plan = (
        Plan("bootstrap", None, None, None, None, None)
        if new is None or change.new is None
        else _plan_from_served(new, change.new, l2_fallback_sha=None)
    )
    l2_set = bool(os.environ.get("ATLAS_FALLBACK_PIN_SHA", "").strip())
    _decide_change(plan, change, newest, context=CI_CONTEXTS[args.context], l2_set=l2_set)
    if plan.remote_change is not None:
        if l2_set:
            raise ServingRefused("refused", "while ATLAS_FALLBACK_PIN_SHA is set only mode local passes")
        assert plan.pin is not None
        check_remote(plan, routes_of_pin(plan.pin), api, newest=newest, routes_for=routes_of_pin)
    _print_log(plan.log)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Main site's Atlas serving mode and served-pin rules (atlas site split v10, U2).",
        epilog="Settlement records and the §6.3 decisions come from scripts/deploy/atlas_settlement.py.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="Decide main's build mode and pin before the site build.")
    plan.add_argument("--repo", default=".", help="Repository checkout (default: .)")
    plan.add_argument("--head", required=True, help="The commit being built (normally $GITHUB_SHA).")
    plan.add_argument("--deployable", action="store_true", help="This build can deploy: apply the replay guard.")
    plan.add_argument("--main-rev", default="refs/remotes/origin/main", help="refs/heads/main as fetched now.")
    plan.add_argument("--plan-out", type=Path, required=True, help="Write the plan JSON here (outside site/dist).")
    plan.add_argument("--github-output", type=Path, default=None, help="Append step outputs to this file.")
    plan.set_defaults(func=_cmd_plan)

    emit = sub.add_parser("emit", help="Check the vendored tree and remote rules; write the marker and base pointer.")
    emit.add_argument("dist", type=Path, help="The built site directory.")
    emit.add_argument("--plan", type=Path, required=True, help="The plan JSON from `plan`.")
    emit.add_argument("--metrics", type=Path, required=True, help="vendor_atlas_tree.py's metrics JSON.")
    emit.add_argument("--archive", type=Path, default=None, help="The served pin's archive, if already local.")
    emit.add_argument("--sha", required=True, help="The deployed commit SHA.")
    emit.add_argument("--run-id", type=int, required=True, help="This run's id.")
    emit.add_argument("--run-attempt", type=int, required=True, help="This run's attempt.")
    emit.set_defaults(func=_cmd_emit)

    check = sub.add_parser("check-change", help="PR or merge-group CI: evaluate a served-pin change.")
    check.add_argument("--repo", default=".", help="Repository checkout (default: .)")
    check.add_argument("--context", choices=tuple(CI_CONTEXTS), required=True, help="The GitHub event name.")
    check.add_argument("--base", required=True, help="Base commit SHA.")
    check.add_argument("--head", required=True, help="Head commit SHA.")
    check.set_defaults(func=_cmd_check_change)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ServingRefused as exc:
        print(f"::error title=Atlas serving refused ({exc.code})::{exc}")
        return 1
    except settlement.SettlementError as exc:
        print(f"::error title=Atlas serving failed::{exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
