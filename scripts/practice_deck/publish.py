#!/usr/bin/env python3
"""Publish hydrated Atlas practice deck shards as one release asset."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
# Keep the documented script-style invocation working (`make practice-deck-publish` runs
# `$(PYTHON) scripts/practice_deck/publish.py`): the lazy `scripts.practice_deck.io` import
# inside expected_deck_version() needs the repo root on sys.path — same bootstrap as
# scripts/audit/generate_practice_deck.py (and the #4529 lazy-absolute-self-import lesson).
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import scripts  # noqa: F401  (binds the product roots for the installed release)

# isort: split
from lu_machinery.common import github_client
from lu_machinery.opsec.prepublish import publication_boundary, publication_cli
from lu_machinery.publish.github import Asset, Request, request_run
from lu_machinery.storage.topology import StoreId, StoreRefusal, resolve_store, unavailable_store_path

REGISTRY_ROOT = Path(__file__).resolve().parents[2] / "registry"

DEFAULT_PRACTICE_DIR = ROOT / "site" / "public" / "lexicon"
DEFAULT_POINTER = ROOT / "site" / "src" / "data" / "lexicon-practice-deck.pointer.json"
DEFAULT_GZIP = ROOT / "site" / "src" / "data" / "lexicon-practice-deck.json.gz"
DEFAULT_ATLAS_DB = ROOT / "data" / "atlas.db"
DEFAULT_CLOZE_SOURCES = ROOT / "site" / "src" / "data" / "lexicon-practice-cloze-sources.json"
DEFAULT_SENTENCE_INVENTORY = ROOT / "site" / "src" / "data" / "lexicon-sentence-inventory.json"
DEFAULT_HERITAGE_PAIRS = REGISTRY_ROOT / "lexicon" / "heritage_pairs.yaml"
DEFAULT_PARONYM_PAIRS = REGISTRY_ROOT / "lexicon" / "paronym_pairs.yaml"
DEFAULT_ANTONYM_PAIRS = REGISTRY_ROOT / "lexicon" / "antonym_pairs.yaml"
DEFAULT_HOMONYM_PAIRS = REGISTRY_ROOT / "lexicon" / "homonym_pairs.yaml"
DEFAULT_SYNONYM_VERDICTS = REGISTRY_ROOT / "lexicon" / "synonym_pair_verdicts.yaml"
DEFAULT_CURATED_MEMBERSHIP = ROOT / "site" / "src" / "data" / "lexicon-teacher-curated-membership.json"
DEFAULT_RELEASE_TAG = "atlas-practice-deck"
DEFAULT_REPO = "learn-ukrainian/learn-ukrainian.github.io"
ASSET_NAME = "lexicon-practice-deck.json.gz"
LEVELS = ("A1", "A2", "B1", "B2", "C1")
# The exact published source of the #9160 withdrawal ledger. Never transform
# an arbitrary package or silently use a different release as this source.
WITHDRAWAL_SOURCE_VERSION = "atlas-practice-v1-f1e1cf95470ce319"
WITHDRAWAL_SOURCE_GZ_SHA256 = "d01ed4b4cf10d8f587de214d0e3dd7f4039f4bafe5549d6bed7145bc34e55b19"
GH_RELEASE_VIEW_TIMEOUT_SECONDS = 30.0
GH_RELEASE_CREATE_TIMEOUT_SECONDS = 60.0
GH_RELEASE_ASSET_TIMEOUT_SECONDS = 180.0
KINDS = {
    "index": ("practice-index.{level}.json", "atlas-practice-index"),
    "lexemes": ("practice-lexemes.{level}.json", "atlas-practice-lexemes"),
    "cloze": ("practice-cloze.{level}.json", "atlas-practice-cloze"),
    "stress": ("practice-stress.{level}.json", "atlas-practice-stress"),
    "classify": ("practice-classify.{level}.json", "atlas-practice-classify"),
    "paradigm": ("practice-paradigm.{level}.json", "atlas-practice-paradigm"),
    "synonym": ("practice-synonym.{level}.json", "atlas-practice-synonym"),
    "heritage": ("practice-heritage.{level}.json", "atlas-practice-heritage"),
    "paronym": ("practice-paronym.{level}.json", "atlas-practice-paronym"),
    "antonym": ("practice-antonym.{level}.json", "atlas-practice-antonym"),
    "homonym": ("practice-homonym.{level}.json", "atlas-practice-homonym"),
    "imperative": ("practice-imperative.{level}.json", "atlas-practice-imperative"),
}


class PracticeDeckPublishError(RuntimeError):
    """Raised when the practice deck release asset cannot be built."""


def _store_path(store: StoreId, explicit: Path | None) -> Path:
    """The given path, else the store as every reader resolves it; a refused store is a missing path."""
    if explicit is not None:
        return explicit
    resolved = resolve_store(store, ROOT)
    return unavailable_store_path(store) if isinstance(resolved, StoreRefusal) else resolved.path


def _called_process_error_from_timeout(exc: subprocess.TimeoutExpired) -> subprocess.CalledProcessError:
    return subprocess.CalledProcessError(
        returncode=124,
        cmd=exc.cmd,
        output=exc.output,
        stderr=exc.stderr,
    )


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _asset_url(repo: str, release_tag: str, asset_name: str = ASSET_NAME) -> str:
    return f"https://github.com/{repo}/releases/download/{release_tag}/{quote(asset_name)}"


def versioned_asset_name(deck_version: str) -> str:
    return f"lexicon-practice-deck-{deck_version}.json.gz"


def expected_deck_version(
    atlas_db_path: Path = DEFAULT_ATLAS_DB,
    *,
    heritage_pairs_path: Path | None = DEFAULT_HERITAGE_PAIRS,
    paronym_pairs_path: Path | None = DEFAULT_PARONYM_PAIRS,
    antonym_pairs_path: Path | None = DEFAULT_ANTONYM_PAIRS,
    homonym_pairs_path: Path | None = DEFAULT_HOMONYM_PAIRS,
    synonym_verdicts_path: Path | None = DEFAULT_SYNONYM_VERDICTS,
    cloze_sources_path: Path | None = DEFAULT_CLOZE_SOURCES,
    sentence_inventory_path: Path | None = DEFAULT_SENTENCE_INVENTORY,
    curated_membership_path: Path | None = None,
    ulif_db_path: Path | None = None,
) -> str:
    if not atlas_db_path.exists():
        raise PracticeDeckPublishError(
            f"Atlas DB file {atlas_db_path} is missing. "
            "Please build the atlas DB (e.g., run `npm --prefix site run atlas:build-db`) first."
        )
    try:
        from scripts.audit.generate_practice_deck import (
            SCHEMA_VERSION,
            read_antonym_pairs,
            read_atlas_db,
            read_cloze_sources,
            read_heritage_pairs,
            read_homonym_pairs,
            read_paronym_pairs,
            read_sentence_inventory,
            read_synonym_verdicts,
            read_ulif_synonym_groups,
            ulif_synonym_evidence_payload,
        )
        from scripts.lexicon.curated_membership import apply_membership, read_membership
        from scripts.practice_deck.io import compute_deck_version

        entries = read_atlas_db(atlas_db_path)
        if curated_membership_path is not None:
            entries, _membership_report = apply_membership(entries, read_membership(curated_membership_path))
        heritage_pairs = read_heritage_pairs(heritage_pairs_path)
        paronym_pairs = read_paronym_pairs(paronym_pairs_path)
        antonym_pairs = read_antonym_pairs(antonym_pairs_path)
        homonym_pairs = read_homonym_pairs(homonym_pairs_path)
        synonym_verdicts = read_synonym_verdicts(synonym_verdicts_path)
        cloze_sources = [
            *read_cloze_sources(cloze_sources_path),
            *read_sentence_inventory(sentence_inventory_path),
        ]
        return compute_deck_version(
            entries,
            heritage_pairs,
            paronym_pairs,
            synonym_verdicts,
            cloze_sources,
            SCHEMA_VERSION,
            antonym_pairs=antonym_pairs,
            homonym_pairs=homonym_pairs,
            synonym_evidence=ulif_synonym_evidence_payload(
                read_ulif_synonym_groups(_store_path("sources", ulif_db_path), synonym_verdicts)
            ),
        )
    except Exception as exc:
        raise PracticeDeckPublishError(
            f"Failed to calculate expected deck version from atlas DB projection: {exc}"
        ) from exc


def _read_json_bytes(path: Path) -> tuple[bytes, dict[str, Any]]:
    data = path.read_bytes()
    payload = json.loads(data.decode("utf-8"))
    if not isinstance(payload, dict):
        raise PracticeDeckPublishError(f"{path} must contain a JSON object")
    return data, payload


def _shard_metadata(path: Path, *, kind: str, level: str, deck_version: str | None) -> tuple[dict[str, Any], str]:
    data, payload = _read_json_bytes(path)
    from scripts.audit.generate_practice_deck import SYNONYM_MODE_ENABLED, validate_meaning_withdrawal

    errors = validate_meaning_withdrawal(kind, payload)
    if errors:
        raise PracticeDeckPublishError(f"{path}: {'; '.join(errors)}")

    if not SYNONYM_MODE_ENABLED:
        if kind == "synonym" and payload.get("synonym") != []:
            raise PracticeDeckPublishError(f"synonym mode disabled but {path} contains cards")
        if kind == "index" and (
            any("synonym" in item.get("modes", []) for item in payload.get("items", []))
            or payload.get("counts", {}).get("modeCounts", {}).get("synonym", 0)
        ):
            raise PracticeDeckPublishError(f"synonym mode disabled but {path} advertises cards")
    expected_schema = KINDS[kind][1]
    if payload.get("schema") != expected_schema:
        raise PracticeDeckPublishError(f"{path} schema {payload.get('schema')!r} != {expected_schema!r}")
    if payload.get("schemaVersion") != 1:
        raise PracticeDeckPublishError(f"{path} schemaVersion must be 1")
    if payload.get("level") != level:
        raise PracticeDeckPublishError(f"{path} level {payload.get('level')!r} != {level!r}")
    shard_version = payload.get("deckVersion")
    if not isinstance(shard_version, str) or not shard_version:
        raise PracticeDeckPublishError(f"{path} missing deckVersion")
    if deck_version is not None and shard_version != deck_version:
        raise PracticeDeckPublishError(f"{path} deckVersion {shard_version!r} != {deck_version!r}")

    metadata: dict[str, Any] = {
        "path": path.name,
        "kind": kind,
        "level": level,
        "schema": expected_schema,
        "bytes": len(data),
        "sha256": _sha256(data),
    }
    counts = payload.get("counts")
    if kind == "index" and isinstance(counts, dict):
        metadata["counts"] = {
            "lexemes": counts.get("lexemes"),
            "cloze": counts.get("cloze"),
            "clozeEligibleLexemes": counts.get("clozeEligibleLexemes"),
            "clozeCoverage": counts.get("clozeCoverage"),
        }
    return metadata, shard_version


def collect_shards(
    practice_dir: Path = DEFAULT_PRACTICE_DIR, *, kinds: dict[str, tuple[str, str]] = KINDS,
) -> tuple[str, list[dict[str, Any]], list[dict[str, str]]]:
    deck_version: str | None = None
    pointer_files: list[dict[str, Any]] = []
    package_files: list[dict[str, str]] = []
    for level in LEVELS:
        for kind, (template, _schema) in kinds.items():
            path = practice_dir / template.format(level=level)
            if not path.exists():
                raise PracticeDeckPublishError(f"{path} is missing")
            metadata, shard_version = _shard_metadata(path, kind=kind, level=level, deck_version=deck_version)
            if deck_version is None:
                deck_version = shard_version
            content = path.read_text(encoding="utf-8")
            pointer_files.append(metadata)
            package_files.append({"path": path.name, "content": content})
    if deck_version is None:
        raise PracticeDeckPublishError("practice deck has no shards")
    return deck_version, pointer_files, package_files


def build_package(deck_version: str, files: list[dict[str, str]]) -> bytes:
    package = {
        "schema": "atlas-practice-deck-package",
        "schemaVersion": 1,
        "deckVersion": deck_version,
        "files": files,
    }
    return json.dumps(package, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def withdraw_meanings_from_pinned_package(
    source_gzip: Path, source_pointer: dict[str, Any], practice_dir: Path,
) -> str:
    """Withdraw all legacy meanings, preserving the pinned lexemes and drills.

    This contains the defect without changing unrelated cards while the full
    rebuild is blocked by unresolved curated Atlas routes. The normal publish
    shard checks still apply here. The caller must run the linguistic gate
    separately before any upload; this helper does not publish the result.
    """
    from scripts.audit.generate_practice_deck import WITHDRAWN_MEANING_MODES, _json_bytes, _size_budget
    from scripts.practice_deck.io import _decode_package

    if (source_pointer.get("deck_version") != WITHDRAWAL_SOURCE_VERSION or
            source_pointer.get("gz_sha256") != WITHDRAWAL_SOURCE_GZ_SHA256):
        raise PracticeDeckPublishError("withdrawal source is not the pinned #9160 deck")
    compressed = source_gzip.read_bytes()
    if _sha256(compressed) != WITHDRAWAL_SOURCE_GZ_SHA256:
        raise PracticeDeckPublishError("withdrawal source gzip hash mismatch")
    files = _decode_package(gzip.decompress(compressed), source_pointer)
    version_seed = f"{source_pointer['package_sha256']}:9160-meanings-withdrawn-v1".encode()
    deck_version = f"atlas-practice-v1-{_sha256(version_seed)[:16]}"
    source_kind_names = {name.split(".", 1)[0].removeprefix("practice-") for name, _data in files}
    permitted = (set(KINDS), set(KINDS) - {"imperative"})
    if source_kind_names not in permitted or len(files) != len(LEVELS) * len(source_kind_names):
        raise PracticeDeckPublishError("withdrawal source shard count is incomplete")
    source_kinds = {kind: definition for kind, definition in KINDS.items() if kind in source_kind_names}

    transformed: list[tuple[str, bytes]] = []
    for name, raw in files:
        payload = json.loads(raw)
        payload["deckVersion"] = deck_version
        if name.startswith("practice-lexemes."):
            for item in payload["lexemes"]:
                item.update(gloss="", glossClean="", meaningMcEligible=False)
        elif name.startswith("practice-index."):
            for item in payload["items"]:
                item["modes"] = [mode for mode in item["modes"] if mode not in WITHDRAWN_MEANING_MODES]
            for mode in WITHDRAWN_MEANING_MODES:
                payload["counts"].setdefault("modeCounts", {})[mode] = 0
                payload["counts"].setdefault("modeCoverage", {})[mode] = 0.0
        budget = payload.pop("sizeBudget")
        payload["sizeBudget"] = _size_budget(payload, budget["rawLimitBytes"], budget["gzipLimitBytes"])
        if not payload["sizeBudget"]["ok"]:
            raise PracticeDeckPublishError(f"withdrawn shard exceeds size budget: {name}")
        transformed.append((name, _json_bytes(payload)))

    practice_dir.mkdir(parents=True, exist_ok=True)
    for name, data in transformed:
        (practice_dir / name).write_bytes(data)
    collect_shards(practice_dir, kinds=source_kinds)
    return deck_version


def build_pointer(
    *,
    deck_version: str,
    pointer_files: list[dict[str, Any]],
    package_bytes: bytes,
    gzip_bytes: bytes,
    release_tag: str = DEFAULT_RELEASE_TAG,
    repo: str = DEFAULT_REPO,
) -> dict[str, Any]:
    return {
        "asset_url": _asset_url(repo, release_tag, versioned_asset_name(deck_version)),
        "release_tag": release_tag,
        "deck_version": deck_version,
        "package_schema_version": 1,
        "gz_sha256": _sha256(gzip_bytes),
        "package_sha256": _sha256(package_bytes),
        "gz_bytes": len(gzip_bytes),
        "package_bytes": len(package_bytes),
        "file_count": len(pointer_files),
        "files": pointer_files,
        "note": (
            "Pins GitHub Release asset practice deck for #3796; hydrate it build/test time instead of "
            "committing shards. Deck versions fingerprint public atlas DB entries, heritage pairs, "
            "synonym verdicts, and cloze sources; the first publish after that input expansion mints "
            "a new versioned asset by design."
        ),
    }


def write_pointer(pointer_path: Path, payload: dict[str, Any]) -> None:
    pointer_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = pointer_path.with_suffix(f"{pointer_path.suffix}.tmp")
    temp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp_path.replace(pointer_path)


@publication_boundary(PracticeDeckPublishError)
def ensure_release(
    release_tag: str,
    repo: str,
    *,
    title: str = "Atlas practice deck",
    notes: str = "Release asset storage for generated Atlas practice deck shards.",
) -> None:
    try:
        existing = request_run(
            ["gh", "release", "view", release_tag, "--repo", repo],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=GH_RELEASE_VIEW_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise PracticeDeckPublishError(f"Timed out checking whether GitHub release {release_tag!r} exists") from exc
    if existing.returncode == 0:
        return
    try:
        request_run(
            Request("release-create", tag=release_tag, repo=repo, title=title, notes=notes),
            check=True,
            timeout=GH_RELEASE_CREATE_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise _called_process_error_from_timeout(exc) from exc


@publication_boundary(PracticeDeckPublishError)
def upload_release_asset(
    gzip_path: Path,
    *,
    asset_name: str = ASSET_NAME,
    release_tag: str = DEFAULT_RELEASE_TAG,
    repo: str = DEFAULT_REPO,
    clobber: bool = True,
) -> None:
    ensure_release(release_tag, repo)
    command = Request(
        "release-upload", tag=release_tag, assets=[Asset(gzip_path, asset_name)], repo=repo, clobber=clobber
    )
    try:
        request_run(command, check=True, timeout=GH_RELEASE_ASSET_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as exc:
        raise _called_process_error_from_timeout(exc) from exc


def _release_asset_names(*, release_tag: str = DEFAULT_RELEASE_TAG, repo: str = DEFAULT_REPO) -> set[str]:
    try:
        result = github_client.run(
            ["gh", "release", "view", release_tag, "--repo", repo, "--json", "assets"],
            check=True,
            capture_output=True,
            text=True,
            timeout=GH_RELEASE_VIEW_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise _called_process_error_from_timeout(exc) from exc
    payload = json.loads(result.stdout)
    assets = payload.get("assets", [])
    if not isinstance(assets, list):
        raise PracticeDeckPublishError("gh release view returned malformed assets payload")
    return {asset["name"] for asset in assets if isinstance(asset, dict) and isinstance(asset.get("name"), str)}


def _download_release_asset(
    asset_name: str,
    *,
    release_tag: str = DEFAULT_RELEASE_TAG,
    repo: str = DEFAULT_REPO,
) -> bytes:
    try:
        result = github_client.run(
            ["gh", "release", "download", release_tag, "-p", asset_name, "-O", "-", "--repo", repo],
            check=True,
            capture_output=True,
            timeout=GH_RELEASE_ASSET_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise _called_process_error_from_timeout(exc) from exc
    return result.stdout


def verify_existing_release_asset(
    asset_name: str,
    *,
    expected_gz_bytes: bytes,
    release_tag: str = DEFAULT_RELEASE_TAG,
    repo: str = DEFAULT_REPO,
) -> None:
    existing = _download_release_asset(asset_name, release_tag=release_tag, repo=repo)
    if existing != expected_gz_bytes:
        raise PracticeDeckPublishError(
            f"Existing Atlas practice deck release asset {asset_name} does not match local gzip bytes"
        )


def upload_practice_deck_assets(
    gzip_path: Path,
    pointer: dict[str, Any],
    *,
    release_tag: str = DEFAULT_RELEASE_TAG,
    repo: str = DEFAULT_REPO,
) -> None:
    """Upload immutable + canonical assets; prune old versioned assets manually when the release gets heavy."""
    versioned_name = versioned_asset_name(pointer["deck_version"])
    gzip_bytes = gzip_path.read_bytes()
    if versioned_name in _release_asset_names(release_tag=release_tag, repo=repo):
        verify_existing_release_asset(
            versioned_name,
            expected_gz_bytes=gzip_bytes,
            release_tag=release_tag,
            repo=repo,
        )
    else:
        upload_release_asset(
            gzip_path,
            asset_name=versioned_name,
            release_tag=release_tag,
            repo=repo,
            clobber=False,
        )
    upload_release_asset(gzip_path, asset_name=ASSET_NAME, release_tag=release_tag, repo=repo, clobber=True)


def run_linguistic_gate(
    practice_dir: Path = DEFAULT_PRACTICE_DIR,
    *,
    vesum_db_path: Path | None = None,
    cloze_sources_path: Path | None = DEFAULT_CLOZE_SOURCES,
    sentence_inventory_path: Path | None = DEFAULT_SENTENCE_INVENTORY,
) -> None:
    """Refuse publish when the mechanical linguistic pack finds errors.

    Runs before package construction / gzip / upload / pointer writes.
    """
    vesum_db_path = _store_path("vesum", vesum_db_path)
    if not vesum_db_path.exists():
        raise PracticeDeckPublishError(
            f"VESUM database {vesum_db_path} is missing. "
            "Practice publish requires VESUM for the linguistic quality gate."
        )
    audit_dir = ROOT / "scripts" / "audit"
    if str(audit_dir) not in sys.path:
        sys.path.insert(0, str(audit_dir))
    from generate_practice_deck import (
        RealVesumVerifier,
        read_cloze_sources,
        read_sentence_inventory,
    )
    from practice_linguistic import (
        LINGUISTIC_GATE_VERSION,
        audit_practice_payloads,
        format_findings,
        index_from_generator_candidates,
    )

    verifier = RealVesumVerifier(vesum_db_path)
    source_rows: list[dict[str, Any]] = []
    if sentence_inventory_path and sentence_inventory_path.exists():
        source_rows.extend(read_sentence_inventory(sentence_inventory_path))
    if cloze_sources_path and cloze_sources_path.exists():
        source_rows.extend(read_cloze_sources(cloze_sources_path))
    source_index = index_from_generator_candidates(source_rows)

    cloze_items: list[dict[str, Any]] = []
    stress_items: list[dict[str, Any]] = []
    paradigm_items: list[dict[str, Any]] = []
    heritage_items: list[dict[str, Any]] = []
    paronym_items: list[dict[str, Any]] = []
    antonym_items: list[dict[str, Any]] = []
    homonym_items: list[dict[str, Any]] = []
    classify_items: list[dict[str, Any]] = []
    imperative_items: list[dict[str, Any]] = []
    lexeme_plain_by_id: dict[str, str] = {}
    body_keys = {
        "cloze": ("cloze", cloze_items),
        "stress": ("stress", stress_items),
        "paradigm": ("paradigm", paradigm_items),
        "heritage": ("heritage", heritage_items),
        "paronym": ("paronym", paronym_items),
        "antonym": ("antonym", antonym_items),
        "homonym": ("homonym", homonym_items),
        "classify": ("classify", classify_items),
        "imperative": ("imperative", imperative_items),
    }
    for level in LEVELS:
        lexeme_path = practice_dir / f"practice-lexemes.{level}.json"
        if lexeme_path.exists():
            payload = json.loads(lexeme_path.read_text(encoding="utf-8"))
            for lexeme in payload.get("lexemes") or []:
                if isinstance(lexeme, dict) and isinstance(lexeme.get("lemmaId"), str):
                    lemma_id = lexeme["lemmaId"]
                    lemma = lexeme.get("lemma") or lexeme.get("lemmaPlain") or lemma_id
                    lexeme_plain_by_id[lemma_id] = str(lemma)
        for kind, (body_key, bucket) in body_keys.items():
            path = practice_dir / f"practice-{kind}.{level}.json"
            if not path.exists():
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            rows = payload.get(body_key)
            if isinstance(rows, list):
                bucket.extend(item for item in rows if isinstance(item, dict))

    findings = audit_practice_payloads(
        cloze_items=cloze_items,
        stress_items=stress_items,
        paradigm_items=paradigm_items,
        heritage_items=heritage_items,
        paronym_items=paronym_items,
        antonym_items=antonym_items,
        homonym_items=homonym_items,
        classify_items=classify_items,
        imperative_items=imperative_items,
        verifier=verifier,
        source_index=source_index,
        lexeme_plain_by_id=lexeme_plain_by_id,
    )
    if findings:
        raise PracticeDeckPublishError(
            f"Practice linguistic gate v{LINGUISTIC_GATE_VERSION} failed ({len(findings)}): {format_findings(findings)}"
        )


def publish_practice_deck(
    *,
    practice_dir: Path = DEFAULT_PRACTICE_DIR,
    gzip_path: Path = DEFAULT_GZIP,
    pointer_path: Path = DEFAULT_POINTER,
    atlas_db_path: Path = DEFAULT_ATLAS_DB,
    vesum_db_path: Path | None = None,
    heritage_pairs_path: Path | None = DEFAULT_HERITAGE_PAIRS,
    paronym_pairs_path: Path | None = DEFAULT_PARONYM_PAIRS,
    antonym_pairs_path: Path | None = DEFAULT_ANTONYM_PAIRS,
    homonym_pairs_path: Path | None = DEFAULT_HOMONYM_PAIRS,
    synonym_verdicts_path: Path | None = DEFAULT_SYNONYM_VERDICTS,
    cloze_sources_path: Path | None = DEFAULT_CLOZE_SOURCES,
    sentence_inventory_path: Path | None = DEFAULT_SENTENCE_INVENTORY,
    curated_membership_path: Path | None = None,
    ulif_db_path: Path | None = None,
    release_tag: str = DEFAULT_RELEASE_TAG,
    repo: str = DEFAULT_REPO,
    dry_run: bool = False,
) -> dict[str, Any]:
    # Linguistic pack must run before gzip/upload/pointer side effects.
    run_linguistic_gate(
        practice_dir,
        vesum_db_path=vesum_db_path,
        cloze_sources_path=cloze_sources_path,
        sentence_inventory_path=sentence_inventory_path,
    )
    deck_version, pointer_files, package_files = collect_shards(practice_dir)
    expected_version = expected_deck_version(
        atlas_db_path,
        heritage_pairs_path=heritage_pairs_path,
        paronym_pairs_path=paronym_pairs_path,
        antonym_pairs_path=antonym_pairs_path,
        homonym_pairs_path=homonym_pairs_path,
        synonym_verdicts_path=synonym_verdicts_path,
        cloze_sources_path=cloze_sources_path,
        sentence_inventory_path=sentence_inventory_path,
        curated_membership_path=curated_membership_path,
        ulif_db_path=ulif_db_path,
    )
    if deck_version != expected_version:
        raise PracticeDeckPublishError(
            f"Practice deck version on disk {deck_version!r} does not match expected "
            f"version {expected_version!r} from the public atlas DB and curated deck inputs. "
            "Please rebuild the practice deck (e.g., run `make practice-deck`) before publishing."
        )
    package_bytes = build_package(deck_version, package_files)
    gzip_bytes = gzip.compress(package_bytes, compresslevel=9, mtime=0)
    gzip_path.parent.mkdir(parents=True, exist_ok=True)
    gzip_path.write_bytes(gzip_bytes)
    pointer = build_pointer(
        deck_version=deck_version,
        pointer_files=pointer_files,
        package_bytes=package_bytes,
        gzip_bytes=gzip_bytes,
        release_tag=release_tag,
        repo=repo,
    )
    if dry_run:
        return pointer
    upload_practice_deck_assets(gzip_path, pointer, release_tag=release_tag, repo=repo)
    write_pointer(pointer_path, pointer)
    return pointer


@publication_cli(PracticeDeckPublishError)
def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build and publish the hash-pinned Atlas practice deck release asset.\n"
            "Use after rebuilding the practice shards; use --dry-run to validate without publishing."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python scripts/practice_deck/publish.py --dry-run\n"
            "  .venv/bin/python scripts/practice_deck/publish.py "
            "--release-tag atlas-practice-deck --repo learn-ukrainian/learn-ukrainian.github.io\n\n"
            "Outputs: writes the gzip asset and pointer locally; without --dry-run, uploads GitHub Release assets.\n"
            "Exit codes: 0 on success; non-zero when validation, GitHub, or filesystem work fails.\n"
            "Related: practice-deck generation and timeout guard for issue #7213."
        ),
    )
    parser.add_argument(
        "--practice-dir", type=Path, default=DEFAULT_PRACTICE_DIR, help="Shard directory (default: %(default)s)."
    )
    parser.add_argument(
        "--gzip", type=Path, default=DEFAULT_GZIP, help="Output gzip package path (default: %(default)s)."
    )
    parser.add_argument(
        "--pointer", type=Path, default=DEFAULT_POINTER, help="Output pointer JSON path (default: %(default)s)."
    )
    parser.add_argument(
        "--atlas-db", type=Path, default=DEFAULT_ATLAS_DB, help="Public Atlas DB input (default: %(default)s)."
    )
    parser.add_argument(
        "--vesum-db", type=Path, help="VESUM DB for linguistic gate (default: the resolved vesum store)."
    )
    parser.add_argument(
        "--cloze-sources",
        type=Path,
        default=DEFAULT_CLOZE_SOURCES,
        help="Cloze-source JSON input (default: %(default)s).",
    )
    parser.add_argument(
        "--sentence-inventory",
        type=Path,
        default=DEFAULT_SENTENCE_INVENTORY,
        help="Sentence-inventory JSON input (default: %(default)s).",
    )
    parser.add_argument(
        "--heritage-pairs",
        type=Path,
        default=DEFAULT_HERITAGE_PAIRS,
        help="Heritage-pair YAML input (default: %(default)s).",
    )
    parser.add_argument(
        "--paronym-pairs",
        type=Path,
        default=DEFAULT_PARONYM_PAIRS,
        help="Paronym-pair YAML input (default: %(default)s).",
    )
    parser.add_argument(
        "--antonym-pairs",
        type=Path,
        default=DEFAULT_ANTONYM_PAIRS,
        help="Antonym-pair YAML input (default: %(default)s).",
    )
    parser.add_argument(
        "--homonym-pairs",
        type=Path,
        default=DEFAULT_HOMONYM_PAIRS,
        help="Homonym-pair YAML input (default: %(default)s).",
    )
    parser.add_argument(
        "--synonym-verdicts",
        type=Path,
        default=DEFAULT_SYNONYM_VERDICTS,
        help="Synonym-verdict YAML input (default: %(default)s).",
    )
    parser.add_argument(
        "--curated-membership", type=Path, help="Optional curated-membership JSON input (default: none)."
    )
    parser.add_argument("--release-tag", default=DEFAULT_RELEASE_TAG, help="GitHub Release tag (default: %(default)s).")
    parser.add_argument(
        "--repo", default=DEFAULT_REPO, help="GitHub repository in OWNER/REPO form (default: %(default)s)."
    )
    parser.add_argument(
        "--ulif-db",
        type=Path,
        help="sources.db with the ULIF synonym groups the deck was built from (default: the resolved sources store).",
    )
    parser.add_argument("--dry-run", action="store_true", help="Build metadata without uploading/writing pointer")
    args = parser.parse_args()
    pointer = publish_practice_deck(
        practice_dir=args.practice_dir,
        gzip_path=args.gzip,
        pointer_path=args.pointer,
        atlas_db_path=args.atlas_db,
        vesum_db_path=args.vesum_db,
        heritage_pairs_path=args.heritage_pairs,
        paronym_pairs_path=args.paronym_pairs,
        antonym_pairs_path=args.antonym_pairs,
        homonym_pairs_path=args.homonym_pairs,
        synonym_verdicts_path=args.synonym_verdicts,
        curated_membership_path=args.curated_membership,
        cloze_sources_path=args.cloze_sources,
        sentence_inventory_path=args.sentence_inventory,
        ulif_db_path=args.ulif_db,
        release_tag=args.release_tag,
        repo=args.repo,
        dry_run=args.dry_run,
    )
    print(
        "Atlas practice deck pointer "
        f"{'would publish' if args.dry_run else 'published'}: "
        f"{pointer['deck_version']} {pointer['file_count']} shards"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
