"""Module scanning and track aggregation helpers for the dashboard API router.

Contains functions for scanning tracks, building module info and computing
track stats.
"""

import sys
import time
from pathlib import Path
from typing import Any

import yaml
from lu_machinery.api.monitor_context import MonitorContext

from .config import SEMINAR_TRACK_IDS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lu_machinery.api.state_helpers import ctx_cache_scope
from lu_machinery.research.research_quality import get_rubric

from .curriculum_state import (
    detect_pipeline_version,
    get_plan_slugs,
    monitor_surface,
    safe_join_or_none,
)
from .review_parsing import extract_plan_verdict

# Names stay on this module so existing tests can patch them. The functions
# are the product ones, reached through the wrapper state_helpers loads once.
get_source_paths: Any = monitor_surface.get_source_paths
read_status: Any = monitor_surface.read_status

_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _track_cache_key(track_id: str, ctx: MonitorContext) -> str:
    return f"{ctx_cache_scope(ctx)}:{track_id}"


def load_manifest(ctx: MonitorContext) -> dict:
    """Load the curriculum manifest YAML file."""
    manifest_path = ctx.roots.curriculum_root / "curriculum.yaml"
    if not manifest_path.exists():
        return {}
    with open(manifest_path) as f:
        return yaml.load(f, Loader=_YAML_LOADER) or {}


def parse_slug(entry) -> str:
    """Extract slug from a manifest entry, stripping comments."""
    if isinstance(entry, str):
        return entry.split("#")[0].strip()
    return str(entry)


def extract_review_info(track_dir: Path, slug: str) -> dict:
    """Check for content reviews and read the plan review verdict."""
    info: dict = {
        "has_review": False,
        "has_final_review": False,
        "has_plan_review": False,
        "plan_review_verdict": None,
    }

    review_file = safe_join_or_none(track_dir, "review", f"{slug}-review.md")
    final_review_file = safe_join_or_none(track_dir, "review", f"{slug}-final-review.md")
    info["has_review"] = bool(review_file and review_file.exists())
    info["has_final_review"] = bool(final_review_file and final_review_file.exists())

    plan_review_file = safe_join_or_none(track_dir, "audit", f"{slug}-plan-review.md")
    info["has_plan_review"] = bool(plan_review_file and plan_review_file.exists())
    if plan_review_file and plan_review_file.exists():
        try:
            text = plan_review_file.read_text(errors="replace")
            info["plan_review_verdict"] = extract_plan_verdict(text)
        except Exception:
            pass

    return info


def present_module_count(
    *,
    total: int,
    generated_md: int,
    published_mdx: int,
    scan_present: int = 0,
) -> int:
    """Count modules that have some content (generated, published, or scan-found).

    Published MDX is presence, not audit pass. Callers must not copy this
    onto ``stats.pass``.
    """
    present = max(int(generated_md or 0), int(published_mdx or 0), int(scan_present or 0))
    bounded_total = int(total or 0)
    if bounded_total:
        return min(bounded_total, present)
    return present


def stats_from_state_summary(summary_stats: dict, *, is_seminar: bool) -> dict:
    """Map cached ``/api/state/summary`` counts onto overview track stats.

    This is the cheap request-path shape: no per-module status/orchestration
    walk. ``fail`` and plan-review verdicts are not in the
    summary snapshot, so they stay 0 until a background full scan fills
    last-good. Research totals follow the same seminar-vs-core key as
    ``overview()`` historically used.

    ``missing`` subtracts published MDX as well as generated markdown so a
    bounce where ``generated_md=0`` but ``published_mdx>0`` is not a wall of
    zeros. ``pass`` stays ``audit_passing`` — never spoofed from published.
    """
    total = int(summary_stats.get("total") or 0)
    generated_md = int(summary_stats.get("generated_md") or 0)
    published_mdx = int(summary_stats.get("published_mdx") or 0)
    audit_passing = int(summary_stats.get("audit_passing") or 0)
    audit_stale = int(summary_stats.get("audit_stale") or 0)
    content_done = int(summary_stats.get("content_done") or 0)
    research_total_key = "dossier_done" if is_seminar else "research_done"
    present = present_module_count(
        total=total,
        generated_md=generated_md,
        published_mdx=published_mdx,
    )
    return {
        "pass": audit_passing,
        "content_complete": content_done,
        "fail": 0,
        "unaudited": max(0, generated_md - audit_passing - audit_stale),
        "missing": max(0, total - present),
        "reviewed": int(summary_stats.get("reviewed") or 0),
        "final_review": int(summary_stats.get("final_review_done") or 0),
        "plan_reviewed": int(summary_stats.get("prompt_reviewed") or 0),
        "plan_pass": 0,
        "plan_needs_fixes": 0,
        "plan_fail": 0,
        "stale_status": audit_stale,
        "published_mdx": published_mdx,
        "research": {
            "total": int(summary_stats.get(research_total_key) or 0),
            "docs": int(summary_stats.get("dossier_docs") or 0),
            "curriculum": int(summary_stats.get("dossier_curriculum") or 0),
        },
    }


def compute_track_stats(modules: list, track_id: str) -> dict:
    """Aggregate per-module data into track-level stats."""
    stats: dict[str, Any] = {
        "pass": sum(1 for m in modules if m["status"] == "pass"),
        "content_complete": sum(1 for m in modules if m["status"] == "content-complete"),
        "fail": sum(1 for m in modules if m["status"] == "fail"),
        "unaudited": sum(1 for m in modules if m["status"] == "unaudited"),
        "missing": sum(1 for m in modules if m["status"] == "missing"),
        "reviewed": sum(1 for m in modules if m.get("has_review")),
        "final_review": sum(1 for m in modules if m.get("has_final_review")),
        "plan_reviewed": sum(1 for m in modules if m.get("has_plan_review")),
        "plan_pass": sum(1 for m in modules if m.get("plan_review_verdict") == "PASS"),
        "plan_needs_fixes": sum(1 for m in modules if m.get("plan_review_verdict") == "NEEDS FIXES"),
        "plan_fail": sum(1 for m in modules if m.get("plan_review_verdict") == "FAIL"),
        "stale_status": sum(
            1 for m in modules if m.get("is_fresh") is False and m.get("status") not in {"missing", "unaudited"}
        ),
    }

    rubric_name = get_rubric(track_id)
    research_total = sum(1 for m in modules if m.get("research", {}).get("exists"))
    research_stats: dict = {"total": research_total, "profile": rubric_name}
    if rubric_name:
        for label in ["exemplary", "solid", "adequate", "thin", "stub"]:
            research_stats[label] = sum(1 for m in modules if m.get("research", {}).get("quality") == label)
    stats["research"] = research_stats
    return stats


def build_module_summary(track_dir: Path, slug: str, idx: int) -> dict:
    """Build a lightweight summary for a module — no research, no plan data, no gates detail."""
    num = idx + 1

    sp = get_source_paths(track_dir, slug) if track_dir.exists() else {}
    has_md = sp.get("md") and sp["md"].exists() if sp else False

    status_file = safe_join_or_none(track_dir, "status", f"{slug}.json")
    result = read_status(status_file, source_paths=sp) if status_file and status_file.exists() else None

    overall_status = "missing"
    if result and result.data:
        overall_status = result.data.get("overall", {}).get("status", "fail")
    elif has_md:
        overall_status = "unaudited"

    orch_dir = safe_join_or_none(track_dir, "orchestration", slug)
    pipeline_version = detect_pipeline_version(orch_dir) if orch_dir and orch_dir.exists() else "unbuilt"
    review_info = extract_review_info(track_dir, slug)
    return {
        "slug": slug,
        "num": num,
        "status": overall_status,
        "pipeline_version": pipeline_version,
        "has_review": review_info["has_review"],
        "has_final_review": review_info["has_final_review"],
        "has_plan_review": review_info["has_plan_review"],
        "plan_review_verdict": review_info["plan_review_verdict"],
    }


# Simple TTL cache for track summary results — keyed by context scope + track_id
_summary_cache: dict[str, tuple[float, dict]] = {}
_SUMMARY_CACHE_TTL = 60.0  # seconds


def scan_track_summary_cached(
    track_id: str,
    track_path: str,
    manifest_modules: list,
    ctx: MonitorContext,
) -> dict:
    """Cached wrapper around scan_track_summary."""
    key = _track_cache_key(track_id, ctx)
    entry = _summary_cache.get(key)
    if entry and (time.time() - entry[0]) < _SUMMARY_CACHE_TTL:
        return entry[1]
    result = scan_track_summary(track_id, track_path, manifest_modules, ctx=ctx)
    _summary_cache[key] = (time.time(), result)
    return result


def scan_track_summary(
    track_id: str,
    track_path: str,
    manifest_modules: list,
    ctx: MonitorContext,
) -> dict:
    """Lightweight track scan — only status/badges per module, no research or full detail."""
    curriculum_root = ctx.roots.curriculum_root
    track_dir = safe_join_or_none(curriculum_root, track_path)
    if not track_dir:
        return {
            "track_id": track_id,
            "track_path": track_path,
            "module_count": 0,
            "is_seminar": track_id in SEMINAR_TRACK_IDS,
            "modules": [],
        }

    module_entries = manifest_modules or [
        slug
        for _num, slug in get_plan_slugs(
            track_id, curriculum_root=curriculum_root, plans_root=curriculum_root / "plans"
        )
    ]
    modules = [
        build_module_summary(track_dir, parse_slug(m_entry), idx)
        for idx, m_entry in enumerate(module_entries)
    ]

    return {
        "track_id": track_id,
        "track_path": track_path,
        "is_seminar": track_id in SEMINAR_TRACK_IDS,
        "module_count": len(modules),
        "modules": modules,
    }
