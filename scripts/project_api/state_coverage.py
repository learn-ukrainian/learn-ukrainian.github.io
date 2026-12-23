"""The full project snapshot behind ``/api/state/summary``.

``compute_summary`` is synchronous. The route passes it to
``cache_get_or_compute_async``, which runs a miss on a worker and serves a
warm hit on the event loop.
"""

from __future__ import annotations

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

from lu_machinery.api import config
from lu_machinery.path_safety import trusted_join

from .config import LEVELS, SEMINAR_TRACK_IDS
from .curriculum_state import (
    PROFILE_MAP,
    build_content_file_index,
    find_content_file,
    get_audit_status,
    get_plan_slugs,
    is_content_done,
    load_curriculum,
    load_module_state,
    parse_phase_status_from_state,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lu_machinery.research.research_quality import find_research_path


def compute_summary(
    *,
    curriculum_root: Path | None = None,
    project_root: Path | None = None,
    plans_root: Path | None = None,
) -> dict:
    """Synchronous summary computation for the state-summary cache."""
    if curriculum_root is None:
        curriculum_root = config.CURRICULUM_ROOT
    if project_root is None:
        project_root = config.PROJECT_ROOT
    generated_at = datetime.now(UTC).isoformat()
    module_sources = _module_sources_by_track(curriculum_root=curriculum_root)
    tracks_out = {}
    totals = {
        "total": 0,
        "research_done": 0,
        "content_done": 0,
        "audit_passing": 0,
        "reviewed": 0,
        "final_review_done": 0,
        "prompt_reviewed": 0,
        "content_reviewed": 0,
        "generated_md": 0,
        "published_mdx": 0,
        "dossier_done": 0,
        "dossier_docs": 0,
        "dossier_curriculum": 0,
        "audit_stale": 0,
    }

    for level_cfg in LEVELS:
        track_id = level_cfg["id"]
        plan_slugs = get_plan_slugs(track_id, curriculum_root=curriculum_root, plans_root=plans_root)
        if not plan_slugs:
            continue

        track_dir = curriculum_root / level_cfg["path"]
        profile = PROFILE_MAP.get(track_id, "core")
        counts = _count_summary_for_track(track_dir, track_id, plan_slugs, project_root=project_root)

        tracks_out[track_id] = {
            "total": len(plan_slugs),
            "profile": profile,
            "is_seminar": track_id in SEMINAR_TRACK_IDS,
            "module_source": module_sources.get(track_id, "plans-fallback"),
            **counts,
        }

        for key in totals:
            if key == "total":
                totals["total"] += len(plan_slugs)
            elif key in counts:
                totals[key] += counts[key]

    return {
        "generated_at": generated_at,
        "tracks": tracks_out,
        "totals": totals,
        "sources": {
            "module_catalog": "curriculum.yaml with plans/{track}/*.yaml fallback",
            "build_state": "curriculum/l2-uk-en/{track}/orchestration/{slug}/state.json",
            "generated_md": "curriculum/l2-uk-en/{track}/{slug}.md",
            "published_mdx": "site/src/content/docs/{track}/{slug}.mdx",
            "audit": "curriculum/l2-uk-en/{track}/status/{slug}.json",
            "review": "curriculum/l2-uk-en/{track}/review/{slug}-review.md",
            "dossier": [
                "curriculum/l2-uk-en/{track}/research/{slug}-research.md",
                "curriculum/l2-uk-en/{track}/research/{slug}-knowledge-packet.md",
                "docs/research/{track}/{slug}.md",
            ],
        },
    }


def _module_sources_by_track(*, curriculum_root: Path | None = None) -> dict[str, str]:
    """Describe which catalog source get_plan_slugs will use per track."""
    if curriculum_root is None:
        curriculum_root = config.CURRICULUM_ROOT
    data = load_curriculum(curriculum_root=curriculum_root)
    levels = data.get("levels", {})
    return {
        level_cfg["id"]: ("curriculum.yaml" if levels.get(level_cfg["id"], {}).get("modules", []) else "plans-fallback")
        for level_cfg in LEVELS
    }


def _count_summary_for_track(track_dir, track_id, plan_slugs, *, project_root: Path | None = None):
    """Count research/content/audit/review stats for a single track."""
    research_done = content_done = audit_passing = 0
    reviewed = final_review_done = prompt_reviewed = content_reviewed = 0
    generated_md = published_mdx = dossier_done = 0
    dossier_docs = dossier_curriculum = audit_stale = 0

    orchestration_dir = track_dir / "orchestration"
    status_dir = track_dir / "status"
    review_dir = track_dir / "review"
    audit_dir = track_dir / "audit"
    published_dir = _published_mdx_path(track_id, "", project_root=project_root).parent
    orchestration_names = _directory_names(orchestration_dir)
    status_names = _directory_names(status_dir)
    review_names = _directory_names(review_dir)
    audit_names = _directory_names(audit_dir)
    published_names = _directory_names(published_dir)
    content_index = build_content_file_index(track_dir)
    for _num, slug in plan_slugs:
        # trusted_join: slug from repo plan config, per-module scan hot loop (#4931 perf).
        state = {}
        if _indexed_exists(orchestration_dir, orchestration_names, slug):
            orch_dir = trusted_join(orchestration_dir, slug)
            state = load_module_state(track_id, slug, orch_dir)

        research_path = find_research_path(track_dir, slug)
        if research_path:
            dossier_done += 1
            research_parts = research_path.parts
            if "docs" in research_parts and "research" in research_parts:
                dossier_docs += 1
            else:
                dossier_curriculum += 1

        research_phase = parse_phase_status_from_state(state, "research")
        if research_phase.get("status") == "complete" or research_path:
            research_done += 1
        if is_content_done(state):
            content_done += 1
        if find_content_file(track_dir, slug, content_index=content_index):
            generated_md += 1
        if _indexed_exists(published_dir, published_names, f"{slug}.mdx"):
            published_mdx += 1

        if _indexed_exists(status_dir, status_names, f"{slug}.json"):
            audit = get_audit_status(track_dir, slug, content_index=content_index)
            if audit["status"] == "pass":
                audit_passing += 1
            if audit["status"] == "stale":
                audit_stale += 1

        if _indexed_exists(review_dir, review_names, f"{slug}-review.md"):
            reviewed += 1
        if _indexed_exists(review_dir, review_names, f"{slug}-final-review.md"):
            final_review_done += 1
        if _indexed_exists(audit_dir, audit_names, f"{slug}-prompt-review.md"):
            prompt_reviewed += 1
        if _indexed_exists(audit_dir, audit_names, f"{slug}-content-review.md"):
            content_reviewed += 1

    return {
        "research_done": research_done,
        "content_done": content_done,
        "audit_passing": audit_passing,
        "reviewed": reviewed,
        "final_review_done": final_review_done,
        "prompt_reviewed": prompt_reviewed,
        "content_reviewed": content_reviewed,
        "generated_md": generated_md,
        "published_mdx": published_mdx,
        "dossier_done": dossier_done,
        "dossier_docs": dossier_docs,
        "dossier_curriculum": dossier_curriculum,
        "audit_stale": audit_stale,
    }


def _directory_names(directory: Path) -> set[str]:
    """Snapshot existing entries once instead of issuing per-module stat calls."""
    try:
        with os.scandir(directory) as entries:
            return {entry.name for entry in entries if not entry.is_symlink() or Path(entry.path).exists()}
    except OSError:
        return set()


def _indexed_exists(directory: Path, names: set[str], name: str) -> bool:
    # Legacy catalogs can contain nested paths, outside a one-level snapshot.
    return (directory / name).exists() if "/" in name else name in names


def _published_mdx_path(track_id: str, slug: str, *, project_root: Path | None = None) -> Path:
    if project_root is None:
        project_root = config.PROJECT_ROOT
    return project_root / "site" / "src" / "content" / "docs" / track_id / f"{slug}.mdx"
