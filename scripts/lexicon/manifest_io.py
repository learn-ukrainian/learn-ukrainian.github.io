"""Hydrate and load the release-pinned Atlas lexicon manifest."""

from __future__ import annotations

import gzip
import hashlib
import http.client
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from contextlib import suppress
from datetime import datetime
from pathlib import Path
from typing import Any

from lu_machinery.common import github_client

from scripts.lib.request_identity import build_user_agent

USER_AGENT = build_user_agent("learn-ukrainian-atlas-manifest-hydrate")

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = ROOT / "site" / "src" / "data" / "lexicon-manifest.json"
DEFAULT_POINTER = ROOT / "site" / "src" / "data" / "lexicon-manifest.pointer.json"
RECOVERY_COMMAND = (
    "gh release download atlas-manifest -p lexicon-manifest.json.gz -O - "
    "| gunzip -c > site/src/data/lexicon-manifest.json"
)
STALE_POINTER_HINT = (
    "If your branch predates the latest manifest publish, its committed pointer is stale — "
    "update the branch from origin/main (gh pr update-branch <N> / git merge origin/main). "
    "Re-downloading cannot fix a stale pointer."
)
REQUIRED_POINTER_KEYS = (
    "asset_url",
    "release_tag",
    "gz_sha256",
    "json_sha256",
    "gz_bytes",
    "json_bytes",
)
DOWNLOAD_ATTEMPTS = 3
FORCE_HYDRATE_ENV = "ATLAS_MANIFEST_FORCE_HYDRATE"
# Content-addressed hydrate cache. The gitignored worktree file is a hardlink
# (or a same-bytes copy across filesystems) onto this inode, so each dispatch
# does not keep its own 269MB decompressed manifest.
MANIFEST_CACHE_ENV = "LU_LEXICON_MANIFEST_CACHE"
# Immutable cache bytes: the owning user may read. No write bit, and no
# group or other access. Hydrate readers are that same user.
_CACHE_FILE_MODE = 0o400

# Per-section gate-provenance outcomes for the #5077 preserve-vs-retract contract.
# Recorded in an entry's ``gate_provenance`` map so offline preserves and gate-ran
# retractions are auditable at release time. Shared here (a stdlib-only module both
# enrich_manifest and verify_manifest already import) so neither has to depend on the
# other. ``confirmed`` is the default outcome and is intentionally never recorded, so
# a normal full run leaves the manifest diff minimal.
GATE_CONFIRMED = "confirmed"  # gate ran; kept or added items (default — not recorded)
GATE_REJECTED = "rejected"  # gate ran and dropped item(s): a quality win (allowed to shrink)
SOURCE_WITHDRAWN_UNVERIFIED = "source-withdrawn-unverified"  # disallowed evidence removed; replacement gate unverified
GATE_SKIPPED_OFFLINE = "skipped-offline"  # gate could not run; existing section preserved
GATE_ANNOTATIONS_CARRIED = "annotations-carried-offline"  # #5121: item membership recomputed
# from local sources, but a section's SECONDARY annotation source (e.g. СУМ-20/ВТС antonym
# pointers via the per-lemma slovnyk cache) was not consultable, so its published annotation
# pointers were carried forward per-item. Recorded on a distinct ``<section>_annotations`` key
# so it sits alongside — never clobbers — the membership outcome and is invisible to the
# item-count shrink gate (which only consults real section names).


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _repo_path(path: Path | str) -> Path:
    resolved = Path(path)
    if not resolved.is_absolute():
        resolved = ROOT / resolved
    return resolved


def _is_default_manifest(path: Path) -> bool:
    return path.resolve() == DEFAULT_MANIFEST.resolve()


def _load_pointer() -> dict[str, Any]:
    pointer = json.loads(DEFAULT_POINTER.read_text(encoding="utf-8"))
    if not isinstance(pointer, dict):
        raise ValueError(f"{DEFAULT_POINTER} must contain a JSON object")
    missing = [key for key in REQUIRED_POINTER_KEYS if key not in pointer]
    if missing:
        raise ValueError(f"{DEFAULT_POINTER} missing required keys: {', '.join(missing)}")
    return pointer


def _decode_manifest(data: bytes, source: Path | str) -> dict[str, Any]:
    manifest = json.loads(data.decode("utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError(f"{source} must contain a JSON object")
    from scripts.atlas.word_card_certification import guard_card_inventory

    guard_card_inventory(manifest)
    return manifest


def _read_local(path: Path) -> dict[str, Any]:
    return _decode_manifest(path.read_bytes(), path)


def _entry_count(manifest: dict[str, Any]) -> int:
    entries = manifest.get("entries")
    return len(entries) if isinstance(entries, list) else 0


def _generated_at(manifest: dict[str, Any]) -> tuple[str | None, datetime | None]:
    value = manifest.get("generated_at")
    if not isinstance(value, str):
        return None, None
    try:
        return value, datetime.fromisoformat(value)
    except ValueError:
        return value, None


def _refuse_richer_local(path: Path, release_manifest: dict[str, Any]) -> None:
    """Refuse a release hydrate that would replace provably richer local work."""
    if os.environ.get(FORCE_HYDRATE_ENV) == "1" or not path.exists():
        return

    try:
        local_manifest = _read_local(path)
    except (OSError, ValueError):
        return

    local_entries = _entry_count(local_manifest)
    release_entries = _entry_count(release_manifest)
    local_generated_at, local_timestamp = _generated_at(local_manifest)
    release_generated_at, release_timestamp = _generated_at(release_manifest)
    try:
        local_is_newer = (
            local_timestamp is not None
            and release_timestamp is not None
            and local_timestamp > release_timestamp
        )
    except TypeError:
        local_is_newer = False

    if local_entries > release_entries or local_is_newer:
        raise ValueError(
            f"refusing to hydrate {path}: local manifest has {local_entries} entries "
            f"(generated_at={local_generated_at or '<missing>'}); release target has "
            f"{release_entries} entries (generated_at={release_generated_at or '<missing>'}). "
            "The local file looks like in-flight intake work. Publish it with make "
            f"atlas-publish, or force the restore with {FORCE_HYDRATE_ENV}=1."
        )


def _write_atomic(path: Path, data: bytes) -> None:
    """Replace ``path`` via a temp file in the same directory.

    ``os.replace`` swaps the directory entry. A hardlink at ``path`` (the
    shared manifest cache) is unlinked from this name and left untouched;
    an in-place ``open(path, "w")`` would instead mutate that shared inode.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f"{path.name}.tmp")
    try:
        tmp_path.write_bytes(data)
        os.replace(tmp_path, path)
    finally:
        with suppress(FileNotFoundError):
            tmp_path.unlink()


def _manifest_cache_dir() -> Path:
    """Directory for ``<gz_sha256>.json`` cache files, outside the repo."""
    override = os.environ.get(MANIFEST_CACHE_ENV)
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".cache"
    return base / "learn-ukrainian" / "lexicon-manifest"


def _cache_file_for(gz_sha256: str) -> Path:
    return _manifest_cache_dir() / f"{gz_sha256}.json"


def _read_verified_cache(gz_sha256: str, json_sha256: str) -> bytes | None:
    path = _cache_file_for(gz_sha256)
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if _sha256(data) != json_sha256:
        return None
    return data


def _write_cache_readonly(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        tmp_path.write_bytes(data)
        os.chmod(tmp_path, _CACHE_FILE_MODE)
        os.replace(tmp_path, path)
        os.chmod(path, _CACHE_FILE_MODE)
    finally:
        with suppress(FileNotFoundError):
            tmp_path.unlink()


def _publish_cached_file(cache_path: Path, dest: Path) -> None:
    """Point ``dest`` at ``cache_path`` without mutating the cache inode.

    Hardlink when both paths share a filesystem. Copy when ``os.link`` fails
    (cross-device). Either way the destination directory entry is replaced
    atomically, so a previous hardlink is not opened for in-place write.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest.with_name(f".{dest.name}.{os.getpid()}.linktmp")
    try:
        with suppress(FileNotFoundError):
            tmp_path.unlink()
        try:
            os.link(cache_path, tmp_path)
        except OSError:
            shutil.copyfile(cache_path, tmp_path)
            os.chmod(tmp_path, _CACHE_FILE_MODE)
        os.replace(tmp_path, dest)
    finally:
        with suppress(FileNotFoundError):
            tmp_path.unlink()


def serialize_manifest(manifest: dict[str, Any]) -> bytes:
    """Return the canonical UTF-8 serialization for a lexicon manifest."""
    return (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_manifest(path: Path | str, manifest: dict[str, Any]) -> None:
    """Atomically write a manifest using its canonical serialization."""
    _write_atomic(_repo_path(path), serialize_manifest(manifest))


def _download_url(pointer: dict[str, Any], attempt: int) -> str:
    asset_url = pointer["asset_url"]
    if attempt == 0:
        return asset_url

    split = urllib.parse.urlsplit(asset_url)
    query = urllib.parse.parse_qsl(split.query, keep_blank_values=True)
    query.extend(
        [
            ("atlas_manifest_sha256", pointer["gz_sha256"]),
            ("atlas_manifest_attempt", str(attempt)),
        ]
    )
    return urllib.parse.urlunsplit(split._replace(query=urllib.parse.urlencode(query)))


def download_release_asset(url: str, *, timeout: int = 60) -> bytes:
    """Download GitHub releases through the binary API, using the shared client."""
    asset_url = urllib.parse.urlsplit(url)
    parts = asset_url.path.split("/")
    if (
        asset_url.scheme == "https"
        and asset_url.netloc == "github.com"
        and len(parts) == 7
        and parts[3:5] == ["releases", "download"]
    ):
        try:
            client = github_client.GitHubClient()
            root = f"repos/{'/'.join(parts[1:3])}/releases"
            release = client.request("GET", f"{root}/tags/{parts[5]}", fresh=True, timeout=timeout)
            if release.error and release.error != "github_rate_limited":
                raise OSError(f"release lookup failed: HTTP {release.status} {release.error}")
            name = urllib.parse.unquote(parts[6])
            asset = next((item for item in release.require_fresh()["assets"] if item["name"] == name), None)
            if asset is None:
                raise OSError(f"release asset not found: {name}")
            downloaded = client.request(
                "GET", f"{root}/assets/{asset['id']}",
                headers={"Accept": "application/octet-stream"},
                fresh=True, raw_response=True, timeout=max(timeout, 300),
            )
            if downloaded.error and downloaded.error != "github_rate_limited":
                raise OSError(f"release asset download failed: HTTP {downloaded.status} {downloaded.error}")
            data = downloaded.require_fresh()
            if not isinstance(data, bytes):
                raise OSError("release asset API returned non-binary content")
            return data
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"GitHub release request timed out after {exc.timeout}s") from exc
    # Direct CDN pointers and non-GitHub fixture URLs have no release id to resolve.
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/gzip, application/octet-stream;q=0.9, */*;q=0.1",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "User-Agent": USER_AGENT,
        },
    )
    with github_client.http_open(request, timeout=timeout) as response:
        return response.read()


def _download(pointer: dict[str, Any], *, attempt: int = 0) -> bytes:
    return download_release_asset(_download_url(pointer, attempt))


def _download_verified_json(pointer: dict[str, Any]) -> bytes:
    gz_bytes: bytes | None = None
    gz_sha = ""
    last_error: BaseException | None = None
    last_failure = ""
    for attempt in range(DOWNLOAD_ATTEMPTS):
        try:
            gz_bytes = _download(pointer, attempt=attempt)
        except (OSError, urllib.error.URLError, http.client.HTTPException) as exc:
            last_error = exc
            last_failure = "error"
            continue
        gz_sha = _sha256(gz_bytes)
        if gz_sha == pointer["gz_sha256"]:
            break
        last_failure = "mismatch"
    else:
        if last_error is not None and last_failure == "error":
            raise ValueError(
                "failed to download Atlas manifest release asset "
                f"after {DOWNLOAD_ATTEMPTS} attempts: {last_error}. "
                f"Manual recovery command: {RECOVERY_COMMAND}"
            ) from last_error
        raise ValueError(
            "gz sha256 mismatch: "
            f"expected {pointer['gz_sha256']}, got {gz_sha} "
            f"after {DOWNLOAD_ATTEMPTS} download attempts. "
            f"Manual recovery command: {RECOVERY_COMMAND}. "
            f"{STALE_POINTER_HINT}"
        )

    assert gz_bytes is not None
    json_bytes = gzip.decompress(gz_bytes)
    json_sha = _sha256(json_bytes)
    if json_sha != pointer["json_sha256"]:
        raise ValueError(
            "json sha256 mismatch after gzip decompress: "
            f"expected {pointer['json_sha256']}, got {json_sha}. "
            f"Manual recovery command: {RECOVERY_COMMAND}. "
            f"{STALE_POINTER_HINT}"
        )
    return json_bytes


def _hydrate(path: Path, pointer: dict[str, Any]) -> dict[str, Any]:
    gz_sha = str(pointer["gz_sha256"])
    json_sha = str(pointer["json_sha256"])
    json_bytes = _read_verified_cache(gz_sha, json_sha)
    cache_path = _cache_file_for(gz_sha)
    if json_bytes is None:
        json_bytes = _download_verified_json(pointer)
        manifest = _decode_manifest(json_bytes, pointer["asset_url"])
        _write_cache_readonly(cache_path, json_bytes)
        if _read_verified_cache(gz_sha, json_sha) != json_bytes:
            raise ValueError(
                f"manifest cache {cache_path} failed sha256 verification after write. "
                f"Manual recovery command: {RECOVERY_COMMAND}"
            )
    else:
        manifest = _decode_manifest(json_bytes, pointer["asset_url"])
        os.chmod(cache_path, _CACHE_FILE_MODE)

    _refuse_richer_local(path, manifest)
    _publish_cached_file(cache_path, path)
    return manifest


def load_manifest(path: Path | str = DEFAULT_MANIFEST) -> dict[str, Any]:
    """Load the Atlas manifest, hydrating the release-pinned default path if needed.

    Explicit alternate paths are treated as local fixture/override manifests to
    preserve existing CLI behavior for verification scripts.
    """

    manifest_path = _repo_path(path)
    if not _is_default_manifest(manifest_path):
        return _read_local(manifest_path)

    pointer = _load_pointer()
    if manifest_path.exists():
        data = manifest_path.read_bytes()
        if _sha256(data) == pointer["json_sha256"]:
            return _decode_manifest(data, manifest_path)

    return _hydrate(manifest_path, pointer)
