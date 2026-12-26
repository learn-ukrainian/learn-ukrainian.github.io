#!/usr/bin/env python3
"""Read-only audit proving learner textbooks stay out of open datasets (#13291).

Compares every private/owned/learner textbook source in the active Sources store
(and ``registry/sources/owned-rights.yaml``) against the open-dataset manifests
and named datasets under ``registry/projects/open_model_data`` and
``data/projects/open_model_data``.

Read-only: opens SQLite via ``lu_machinery.lib.readonly_sqlite.open_readonly``,
never writes repository or database state, and makes zero network requests.

Exit codes:
    0 — scan complete and zero learner textbooks found in any open dataset;
    1 — one or more learner textbooks found in an open dataset artifact or manifest;
    2 — usage error or required store/manifest input unavailable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

try:
    import scripts  # binds the product roots for the installed release
except ModuleNotFoundError:  # run by path: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    import scripts  # noqa: F401  (binds the product roots for the installed release)

from learn_ukrainian_v4_runtime.inventory_existing_assets import PRIVATE_TEXTBOOK_SOURCES
from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

REPO_ROOT = Path(__file__).resolve().parents[3]
PRIVATE_PREFIXES = ("owned-", "private-", "ulp-", "anna-ohoiko-")

# Subdirectories under data/projects/open_model_data holding non-dataset metadata/study artifacts.
# All other subdirectories (including dataset/, release/, export/, archive/, etc.) are scanned.
EXCLUDED_DATA_SUBDIRS: frozenset[str] = frozenset(
    {
        "custody",
        "detector",
        "evidence",
        "inventory",
        "profiles",
        "provenance",
        "reference",
        "soviet_candidates",
        "study",
        "trajectories",
    }
)

# Subdirectories under registry/projects/open_model_data containing dataset/release manifests.
DATASET_MANIFEST_SUBDIRS: tuple[str, ...] = (
    "dataset",
    "release",
    "components",
    "archive",
    "model_views",
    "splits",
    "silver",
    "admission",
    "profiles",
    "sources",
    "canary",
    "pilot",
    "decolonization",
    "language",
    "extraction",
)

# Registry subdirectories holding schema definitions, documentation, or non-dataset audits.
EXCLUDED_REGISTRY_SUBDIRS: frozenset[str] = frozenset({"contracts", "quarantine"})
NON_DATASET_SUFFIXES: frozenset[str] = frozenset({".md", ".sha256", ".txt", ".py", ".csv", ".tsv"})


@dataclass(frozen=True)
class LearnerTextbookRecord:
    """One private/owned/learner textbook inventoried from Sources or owned-rights.yaml."""

    source_file: str
    category: str
    rights: str
    textbooks_rows: int
    textbook_sections_rows: int
    chunk_ids_sha256: str
    present_in_sources_db: bool


@dataclass(frozen=True)
class FileComparisonRecord:
    """Comparison outcome and checksum for one inspected manifest or dataset file."""

    path: str
    kind: str
    tombstoned: bool
    bytes: int
    sha256: str
    rows_scanned: int
    matches: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class ExcludedFileRecord:
    """File skipped from dataset comparison, with its reason and checksum."""

    path: str
    reason: str
    bytes: int
    sha256: str


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 digest of ``path`` without loading it all at once."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_lines(items: Iterable[str]) -> str:
    digest = hashlib.sha256()
    for item in items:
        digest.update(item.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def _classify_textbook(source_file: str, rights_entry: Mapping[str, Any] | None) -> str:
    if source_file in PRIVATE_TEXTBOOK_SOURCES:
        return "private_textbook_source"
    if source_file.startswith("owned-teacher-") or source_file.startswith("private-teacher-"):
        return "private_teacher_material"
    if source_file.startswith("owned-"):
        return "owned_reference"
    if rights_entry is not None:
        return str(rights_entry.get("rights") or "owned_cite_only")
    return "private_other"


def load_owned_rights(repo_root: Path) -> dict[str, dict[str, Any]]:
    """Read ``registry/sources/owned-rights.yaml`` and fail closed if missing or malformed."""
    path = repo_root / "registry" / "sources" / "owned-rights.yaml"
    if not path.is_file():
        raise ValueError(f"Required owned-rights registry missing: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Malformed owned-rights registry (expected mapping): {path}")
    sources = data.get("sources")
    if not isinstance(sources, dict):
        raise ValueError(f"Malformed owned-rights registry (missing sources mapping): {path}")
    return {str(k): (v if isinstance(v, dict) else {}) for k, v in sources.items()}


def collect_learner_textbooks(
    sources_db: Path,
    owned_rights: Mapping[str, Mapping[str, Any]],
) -> tuple[list[LearnerTextbookRecord], set[str], set[str], dict[str, int]]:
    """Query the active Sources SQLite store (read-only) for all learner/private textbooks.

    Returns ``(records, chunk_ids, section_ids, store_stats)``.
    """
    conn = open_readonly(sources_db)
    try:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        has_textbooks = "textbooks" in tables
        has_sections = "textbook_sections" in tables
        if not has_textbooks:
            raise ValueError(f"Sources database lacks 'textbooks' table: {sources_db.name}")

        total_tb_rows = int(conn.execute("SELECT COUNT(*) FROM textbooks").fetchone()[0])
        total_tb_files = int(conn.execute("SELECT COUNT(DISTINCT source_file) FROM textbooks").fetchone()[0])
        total_sec_rows = (
            int(conn.execute("SELECT COUNT(*) FROM textbook_sections").fetchone()[0])
            if has_sections
            else 0
        )

        # Find all distinct source_files in textbooks matching private/owned/learner criteria.
        all_rows = conn.execute(
            "SELECT source_file, COALESCE(subject, ''), COUNT(*) "
            "FROM textbooks GROUP BY source_file ORDER BY source_file"
        ).fetchall()
        tb_counts: dict[str, int] = {}
        candidate_files: set[str] = set(PRIVATE_TEXTBOOK_SOURCES) | set(owned_rights.keys())
        for source_file, subject, count in all_rows:
            sf = str(source_file)
            tb_counts[sf] = int(count)
            if (
                sf in candidate_files
                or sf.startswith(PRIVATE_PREFIXES)
                or str(subject) == "owned_reference"
            ):
                candidate_files.add(sf)

        sec_counts: dict[str, int] = {}
        if has_sections:
            for source_file, count in conn.execute(
                "SELECT source_file, COUNT(*) FROM textbook_sections GROUP BY source_file"
            ).fetchall():
                sec_counts[str(source_file)] = int(count)

        records: list[LearnerTextbookRecord] = []
        all_chunk_ids: set[str] = set()
        all_section_ids: set[str] = set()

        for sf in sorted(candidate_files):
            present = sf in tb_counts or sf in sec_counts
            cids: list[str] = []
            if sf in tb_counts:
                cids = [
                    str(r[0])
                    for r in conn.execute(
                        "SELECT chunk_id FROM textbooks WHERE source_file = ? ORDER BY chunk_id",
                        (sf,),
                    ).fetchall()
                    if r[0]
                ]
                all_chunk_ids.update(cids)
            if has_sections and sf in sec_counts:
                sids = [
                    str(r[0])
                    for r in conn.execute(
                        "SELECT section_id FROM textbook_sections WHERE source_file = ? ORDER BY section_id",
                        (sf,),
                    ).fetchall()
                    if r[0]
                ]
                all_section_ids.update(sids)

            rights_entry = owned_rights.get(sf)
            rights = (
                str(rights_entry.get("rights", "unknown"))
                if rights_entry is not None
                else ("private_permission" if sf.startswith("private-") else "private_unlisted")
            )
            records.append(
                LearnerTextbookRecord(
                    source_file=sf,
                    category=_classify_textbook(sf, rights_entry),
                    rights=rights,
                    textbooks_rows=tb_counts.get(sf, 0),
                    textbook_sections_rows=sec_counts.get(sf, 0),
                    chunk_ids_sha256=_sha256_lines(cids),
                    present_in_sources_db=present,
                )
            )
    finally:
        conn.close()

    stats = {
        "total_textbooks_rows": total_tb_rows,
        "total_textbooks_source_files": total_tb_files,
        "total_textbook_sections_rows": total_sec_rows,
        "learner_textbooks_in_db": sum(1 for r in records if r.present_in_sources_db),
        "learner_textbooks_registry_only": sum(1 for r in records if not r.present_in_sources_db),
    }
    return records, all_chunk_ids, all_section_ids, stats


def _has_tombstone(path: Path, stop_at: Path) -> bool:
    """Return True if ``path`` or any ancestor up to ``stop_at`` has a TOMBSTONE.md or QUARANTINE_NOTICE.md."""
    cur = path.parent
    while True:
        if (cur / "TOMBSTONE.md").is_file() or (cur / "QUARANTINE_NOTICE.md").is_file():
            return True
        if cur == stop_at or cur.parent == cur:
            return False
        cur = cur.parent


def _extract_named_dataset_paths(payload: Any) -> list[str]:
    """Collect repo-relative ``data/projects/open_model_data/...`` strings named inside a manifest."""
    found: list[str] = []

    def walk(value: Any) -> None:
        if isinstance(value, str):
            if value.startswith("data/projects/open_model_data/"):
                found.append(value)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(payload)
    return sorted(set(found))


def _scan_jsonl_for_targets(
    path: Path,
    target_source_files: Sequence[str],
    target_chunk_ids: set[str],
    target_section_ids: set[str],
) -> tuple[int, list[dict[str, Any]]]:
    """Scan one JSONL dataset file for any learner textbook source_file, chunk_id, or section_id."""
    rows_scanned = 0
    hits: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for lineno, line in enumerate(handle, 1):
            if not line.strip():
                continue
            rows_scanned += 1
            for sf in target_source_files:
                if sf in line:
                    hits.append({"line": lineno, "source_file": sf, "match_kind": "source_file"})
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Malformed JSONL row at {path.name}:{lineno}: {exc}") from exc
            if isinstance(row, dict):
                candidates = [
                    row.get("chunk_id"),
                    row.get("section_id"),
                    row.get("source_file"),
                    row.get("source_book"),
                ]
                meta = row.get("source_metadata")
                if isinstance(meta, dict):
                    candidates.extend(
                        [meta.get("chunk_id"), meta.get("section_id"), meta.get("source_book"), meta.get("source_file")]
                    )
                for val in candidates:
                    if not isinstance(val, str):
                        continue
                    if val in target_chunk_ids:
                        hits.append({"line": lineno, "value": val, "match_kind": "chunk_id"})
                    elif val in target_section_ids:
                        hits.append({"line": lineno, "value": val, "match_kind": "section_id"})
    return rows_scanned, hits


def _strip_exclude_blocks(value: Any) -> Any:
    """Return a copy of JSON/YAML data with explicit ``exclude`` subtrees omitted."""
    if isinstance(value, dict):
        return {k: _strip_exclude_blocks(v) for k, v in value.items() if k != "exclude"}
    if isinstance(value, list):
        return [_strip_exclude_blocks(item) for item in value]
    return value


def _scan_manifest_for_targets(
    path: Path,
    text: str,
    payload: Any,
    target_source_files: Sequence[str],
    *,
    is_exclusion_config: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Scan one manifest for learner textbook inclusion vs explicit exclusion config.

    Returns ``(inclusion_hits, config_observations)``.
    """
    inclusion_hits: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []

    if is_exclusion_config:
        # Profiles / holdings configs may legitimately name excluded sources inside
        # explicit exclusion blocks or provenance-only holdings with components=[].
        if path.name == "public_external_full_corpus_v1.json" and isinstance(payload, dict):
            for src in payload.get("sources", []):
                if not isinstance(src, dict) or src.get("source_family") != "public_textbooks":
                    continue
                excluded = set(src.get("adapter", {}).get("exclude", {}).get("values", []))
                missing = sorted(sf for sf in target_source_files if sf not in excluded)
                if missing:
                    observations.append(
                        {
                            "path": path.name,
                            "kind": "incomplete_profile_exclude_list",
                            "excluded_count": len(excluded),
                            "missing_from_exclude": missing,
                        }
                    )
            non_excluded_text = json.dumps(_strip_exclude_blocks(payload), ensure_ascii=False)
            for sf in target_source_files:
                if sf in non_excluded_text:
                    inclusion_hits.append({"source_file": sf, "match_kind": "profile_non_excluded_reference"})
            return inclusion_hits, observations

        if path.name == "holdings_manifest.yaml" and isinstance(payload, dict):
            for item in payload.get("holdings", []):
                if not isinstance(item, dict):
                    continue
                if item.get("id") == "textbook_sections":
                    selection = str(item.get("selection") or "")
                    if "WHERE" not in selection.upper():
                        observations.append(
                            {
                                "path": path.name,
                                "kind": "unfiltered_textbook_sections_selection",
                                "selection": selection,
                            }
                        )
                # Holdings with active components must never reference a learner textbook.
                components = item.get("components")
                if components:
                    item_text = json.dumps(item, ensure_ascii=False)
                    for sf in target_source_files:
                        if sf in item_text:
                            inclusion_hits.append(
                                {
                                    "source_file": sf,
                                    "holding_id": item.get("id"),
                                    "components": list(components),
                                    "match_kind": "active_holding_reference",
                                }
                            )
            return inclusion_hits, observations

        # Other profile/source configs: strip explicit exclude blocks, scan everything else.
        scan_text = (
            json.dumps(_strip_exclude_blocks(payload), ensure_ascii=False)
            if payload is not None
            else text
        )
        for sf in target_source_files:
            if sf in scan_text:
                inclusion_hits.append({"source_file": sf, "match_kind": "config_non_excluded_reference"})
        return inclusion_hits, observations

    for sf in target_source_files:
        if sf in text:
            inclusion_hits.append({"source_file": sf, "match_kind": "manifest_reference"})
    return inclusion_hits, observations


def _is_marked_not_present_in_checkout(payload: Any, rel_path: str) -> bool:
    """Return True if a manifest's payload_availability marks ``rel_path`` as not_present_in_checkout."""
    if not isinstance(payload, dict):
        return False
    availability = payload.get("payload_availability")
    if not isinstance(availability, dict):
        return False
    for entry in availability.values():
        if (
            isinstance(entry, dict)
            and entry.get("logical_path") == rel_path
            and entry.get("state") == "not_present_in_checkout"
        ):
            return True
    return False


def _resolve_repo_roots(repo_root: Path) -> tuple[Path, Path]:
    """Return ``(registry_base, data_base)`` handling sparse worktrees via git common dir."""
    reg = repo_root / "registry" / "projects" / "open_model_data"
    data = repo_root / "data" / "projects" / "open_model_data"
    if reg.is_dir() and data.is_dir():
        return repo_root, repo_root
    # Sparse worktree fallback: check the primary checkout root when available.
    git_entry = repo_root / ".git"
    if git_entry.is_file():
        text = git_entry.read_text(encoding="utf-8").strip()
        if text.startswith("gitdir:"):
            gitdir = Path(text.split(":", 1)[1].strip())
            if not gitdir.is_absolute():
                gitdir = (repo_root / gitdir).resolve()
            commondir_file = gitdir / "commondir"
            if commondir_file.is_file():
                common = (gitdir / commondir_file.read_text(encoding="utf-8").strip()).resolve()
                primary = common.parent
                return (
                    primary if not reg.is_dir() and (primary / "registry" / "projects" / "open_model_data").is_dir() else repo_root,
                    primary if not data.is_dir() and (primary / "data" / "projects" / "open_model_data").is_dir() else repo_root,
                )
    return repo_root, repo_root


def run_exclusion_audit(
    *,
    sources_db: Path,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    """Run the complete read-only learner textbook exclusion audit."""
    reg_root, data_root = _resolve_repo_roots(repo_root)
    owned_rights = load_owned_rights(reg_root)
    records, chunk_ids, section_ids, store_stats = collect_learner_textbooks(sources_db, owned_rights)
    in_db_sources = [r.source_file for r in records if r.present_in_sources_db]
    all_target_sources = [r.source_file for r in records]

    reg_dir = reg_root / "registry" / "projects" / "open_model_data"
    data_dir = data_root / "data" / "projects" / "open_model_data"
    if not reg_dir.is_dir() or not data_dir.is_dir():
        raise ValueError(
            "Both registry/projects/open_model_data and data/projects/open_model_data must exist under repo root"
        )

    compared: list[FileComparisonRecord] = []
    excluded: list[ExcludedFileRecord] = []
    config_observations: list[dict[str, Any]] = []
    # Map logical data/ path -> list of (manifest_rel, tombstoned, marked_not_present_in_checkout)
    named_data_refs: dict[str, list[tuple[str, bool, bool]]] = {}
    seen_all_rel: set[str] = set()

    # 1. Inspect registry/projects/open_model_data manifests
    if reg_dir.is_dir():
        for path in sorted(reg_dir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(reg_root).as_posix()
            seen_all_rel.add(rel)
            top_sub = path.relative_to(reg_dir).parts[0] if path.relative_to(reg_dir).parts else ""
            if top_sub in EXCLUDED_REGISTRY_SUBDIRS:
                excluded.append(
                    ExcludedFileRecord(
                        path=rel,
                        reason=f"non_dataset_registry_subdir:{top_sub}",
                        bytes=path.stat().st_size,
                        sha256=sha256_file(path),
                    )
                )
                continue
            if path.suffix.lower() in NON_DATASET_SUFFIXES:
                excluded.append(
                    ExcludedFileRecord(
                        path=rel,
                        reason=f"non_manifest_artifact:{path.suffix.lower()}",
                        bytes=path.stat().st_size,
                        sha256=sha256_file(path),
                    )
                )
                continue
            if top_sub not in DATASET_MANIFEST_SUBDIRS and path.parent != reg_dir:
                excluded.append(
                    ExcludedFileRecord(
                        path=rel,
                        reason=f"upstream_audit_or_metadata_subdir:{top_sub}",
                        bytes=path.stat().st_size,
                        sha256=sha256_file(path),
                    )
                )
                continue

            if path.suffix.lower() == ".jsonl":
                rows_scanned, hits = _scan_jsonl_for_targets(path, all_target_sources, chunk_ids, section_ids)
                tombstoned = _has_tombstone(path, reg_dir)
                compared.append(
                    FileComparisonRecord(
                        path=rel,
                        kind="dataset_jsonl",
                        tombstoned=tombstoned,
                        bytes=path.stat().st_size,
                        sha256=sha256_file(path),
                        rows_scanned=rows_scanned,
                        matches=tuple(hits),
                    )
                )
                continue

            raw_text = path.read_text(encoding="utf-8", errors="replace")
            payload: Any = None
            try:
                if path.suffix.lower() == ".json":
                    payload = json.loads(raw_text)
                elif path.suffix.lower() in {".yaml", ".yml"}:
                    payload = yaml.safe_load(raw_text)
            except (json.JSONDecodeError, yaml.YAMLError) as exc:
                raise ValueError(f"Unreadable or malformed manifest {rel}: {exc}") from exc

            tombstoned = _has_tombstone(path, reg_dir)
            if payload is not None:
                for named_rel in _extract_named_dataset_paths(payload):
                    marked_absent = _is_marked_not_present_in_checkout(payload, named_rel)
                    named_data_refs.setdefault(named_rel, []).append((rel, tombstoned, marked_absent))

            is_exclusion_config = top_sub in {"profiles", "sources"}
            hits, obs = _scan_manifest_for_targets(
                path,
                raw_text,
                payload,
                all_target_sources,
                is_exclusion_config=is_exclusion_config,
            )
            config_observations.extend(obs)
            compared.append(
                FileComparisonRecord(
                    path=rel,
                    kind="upstream_config_manifest" if is_exclusion_config else "dataset_manifest",
                    tombstoned=tombstoned,
                    bytes=path.stat().st_size,
                    sha256=sha256_file(path),
                    rows_scanned=0,
                    matches=tuple(hits),
                )
            )

    # 2. Inspect exported dataset JSONL files under data/projects/open_model_data
    #    plus any dataset file explicitly named in the manifests.
    if data_dir.is_dir():
        for path in sorted(data_dir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(data_root).as_posix()
            seen_all_rel.add(rel)
            top_sub = path.relative_to(data_dir).parts[0] if path.relative_to(data_dir).parts else ""
            if top_sub in EXCLUDED_DATA_SUBDIRS:
                excluded.append(
                    ExcludedFileRecord(
                        path=rel,
                        reason=f"upstream_index_or_study_subdir:{top_sub}",
                        bytes=path.stat().st_size,
                        sha256=sha256_file(path),
                    )
                )
                continue
            suffix_low = path.suffix.lower()
            if suffix_low not in {".jsonl", ".json"}:
                excluded.append(
                    ExcludedFileRecord(
                        path=rel,
                        reason=f"non_dataset_data_file:{suffix_low or 'none'}",
                        bytes=path.stat().st_size,
                        sha256=sha256_file(path),
                    )
                )
                continue

            reg_counterpart = reg_dir / path.relative_to(data_dir)
            tombstoned = _has_tombstone(path, data_dir) or (
                reg_counterpart.parent.is_dir() and _has_tombstone(reg_counterpart, reg_dir)
            )
            if suffix_low == ".jsonl":
                rows_scanned, hits = _scan_jsonl_for_targets(path, all_target_sources, chunk_ids, section_ids)
                kind = "dataset_jsonl"
            else:
                raw_text = path.read_text(encoding="utf-8", errors="replace")
                rows_scanned = 0
                hits = [
                    {"source_file": sf, "match_kind": "dataset_json_reference"}
                    for sf in all_target_sources
                    if sf in raw_text
                ]
                kind = "dataset_json"
            compared.append(
                FileComparisonRecord(
                    path=rel,
                    kind=kind,
                    tombstoned=tombstoned,
                    bytes=path.stat().st_size,
                    sha256=sha256_file(path),
                    rows_scanned=rows_scanned,
                    matches=tuple(hits),
                )
            )

    # 3. Account for any manifest-named data files not already scanned (resolving
    #    logical ``data/projects/open_model_data/`` paths to ``registry/`` too).
    missing_named_paths: list[str] = []
    for rel in sorted(named_data_refs):
        mapped_reg = "registry/" + rel.removeprefix("data/")
        if rel in seen_all_rel or mapped_reg in seen_all_rel:
            continue
        candidate_data = data_root / rel
        candidate_reg = reg_root / mapped_reg
        if candidate_data.is_dir() or candidate_reg.is_dir():
            continue
        if not candidate_data.is_file() and not candidate_reg.is_file():
            refs = named_data_refs[rel]
            if all(tomb for _, tomb, _ in refs):
                excluded.append(
                    ExcludedFileRecord(
                        path=rel,
                        reason="tombstoned_manifest_path_not_on_disk",
                        bytes=0,
                        sha256="",
                    )
                )
            elif all(tomb or marked_absent for _, tomb, marked_absent in refs):
                excluded.append(
                    ExcludedFileRecord(
                        path=rel,
                        reason="marked_not_present_in_checkout",
                        bytes=0,
                        sha256="",
                    )
                )
            else:
                missing_named_paths.append(rel)

    if missing_named_paths:
        raise ValueError(
            "Manifest-named dataset path(s) missing on disk: " + ", ".join(missing_named_paths)
        )
    if not compared:
        raise ValueError("No manifest or dataset files found to compare")

    violations = [
        {"path": rec.path, "kind": rec.kind, "tombstoned": rec.tombstoned, "matches": list(rec.matches)}
        for rec in compared
        if rec.matches
    ]

    summary = {
        "schema_version": "learner-textbook-exclusion-report.v1",
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sources_store_name": sources_db.name,
        "store_stats": store_stats,
        "learner_textbooks_count": len(records),
        "learner_textbooks_in_db_count": len(in_db_sources),
        "files_compared_count": len(compared),
        "dataset_jsonl_compared_count": sum(1 for c in compared if c.kind == "dataset_jsonl"),
        "dataset_json_compared_count": sum(1 for c in compared if c.kind == "dataset_json"),
        "manifests_compared_count": sum(
            1 for c in compared if c.kind in {"dataset_manifest", "upstream_config_manifest"}
        ),
        "rows_scanned_total": sum(c.rows_scanned for c in compared),
        "files_excluded_count": len(excluded),
        "violations_count": len(violations),
        "clean": len(violations) == 0,
        "learner_textbooks": [asdict(r) for r in records],
        "violations": violations,
        "upstream_config_observations": config_observations,
        "compared_files": [asdict(c) for c in compared],
        "excluded_files": [asdict(e) for e in excluded],
    }
    canonical = json.dumps(
        {k: v for k, v in summary.items() if k != "generated_at_utc"},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    summary["report_sha256"] = hashlib.sha256(canonical).hexdigest()
    return summary


def format_text_report(report: Mapping[str, Any]) -> str:
    """Render a concise, human-readable summary of the exclusion audit."""
    lines = [
        f"Learner Textbook Exclusion Audit (#13291) — {'CLEAN' if report['clean'] else 'VIOLATION FOUND'}",
        f"Sources store: {report['sources_store_name']} "
        f"(total textbooks rows={report['store_stats']['total_textbooks_rows']}, "
        f"source_files={report['store_stats']['total_textbooks_source_files']})",
        f"Learner/private textbooks inventoried: {report['learner_textbooks_count']} "
        f"({report['learner_textbooks_in_db_count']} in active Sources DB, "
        f"{report['store_stats']['learner_textbooks_registry_only']} registry-only)",
        f"Files compared: {report['files_compared_count']} "
        f"({report['dataset_jsonl_compared_count']} dataset JSONL / {report['rows_scanned_total']} rows, "
        f"{report.get('dataset_json_compared_count', 0)} dataset JSON, "
        f"{report['manifests_compared_count']} manifests)",
        f"Files excluded: {report['files_excluded_count']}",
        f"Violations: {report['violations_count']}",
        f"Report SHA-256: {report['report_sha256']}",
    ]
    if report["violations"]:
        lines.append("\nALERT — Learner textbook match(es) found in open dataset(s):")
        for v in report["violations"]:
            lines.append(f"  - {v['path']} ({v['kind']}): {len(v['matches'])} match(es)")
    if report["upstream_config_observations"]:
        lines.append("\nUpstream exclusion-config observations (no dataset contamination):")
        for obs in report["upstream_config_observations"]:
            lines.append(f"  - {obs['path']}: {obs['kind']}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sources-db",
        type=Path,
        default=None,
        help="Read-only path to sources.db (default: active store via topology resolver).",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root containing registry/ and data/ open_model_data trees.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the full JSON report including per-file SHA-256 checksums.",
    )
    args = parser.parse_args(argv)

    sources_db = args.sources_db
    if sources_db is None:
        resolved = resolve_store("sources")
        if isinstance(resolved, StoreRefusal):
            print(f"ERROR: active sources store unavailable: {resolved}", file=sys.stderr)
            return 2
        sources_db = resolved.path

    if not sources_db.is_file():
        print(f"ERROR: sources database not found: {sources_db.name}", file=sys.stderr)
        return 2

    try:
        report = run_exclusion_audit(sources_db=sources_db, repo_root=args.repo_root.resolve())
    except (OSError, ValueError, sqlite3.Error, yaml.YAMLError) as exc:
        print(f"ERROR: audit failed: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_text_report(report))
    return 0 if report["clean"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
