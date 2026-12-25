"""Compiled wiki articles per track, for the ``wiki`` section of ``GET /api/orient`` (#1171)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from lu_machinery.api.monitor_context import MonitorContext

from .config import LEVELS
from .curriculum_state import monitor_surface


def _wiki_dir(ctx: MonitorContext) -> Path:
    """The fixture's own wiki tree, or the compiler's configured one in production."""
    if ctx.root is not None:
        return ctx.roots.project_root / "wiki"
    return cast(Path, monitor_surface.wiki_dir())


def _known_tracks(ctx: MonitorContext) -> list[str]:
    plan_root = ctx.roots.curriculum_root / "plans"
    configured = tuple(level["id"] for level in LEVELS)
    cache_key = f"wiki:known_tracks:{plan_root.resolve()}:{configured!r}"

    def build() -> list[str]:
        existing = {path.name for path in plan_root.iterdir() if path.is_dir()} if plan_root.exists() else set()
        ordered = [track for track in configured if track in existing]
        extras = sorted(existing - set(configured))
        return ordered + extras

    return cast("list[str]", ctx.runtime.get_or_create_derived(cache_key, build))


def _track_slugs(track: str) -> list[str]:
    try:
        return cast("list[str]", monitor_surface.list_discovery_slugs_readonly(track))
    except Exception:
        return []


def _build_article_paths(wiki_dir: Path) -> dict[str, list[str]]:
    """Article paths by slug: those the compiler recorded, then those on disk."""
    recorded = [f"{key}.md" for key in monitor_surface.load_wiki_progress().get("articles", {})]
    on_disk = []
    for md_file in sorted(wiki_dir.rglob("*.md")):
        rel = md_file.relative_to(wiki_dir)
        if rel.name != "index.md" and not any(part.startswith(".") for part in rel.parts):
            on_disk.append(str(rel))
    by_slug: dict[str, list[str]] = {}
    for path in dict.fromkeys([*recorded, *on_disk]):
        by_slug.setdefault(Path(path).stem, []).append(path)
    return by_slug


def _article_paths(ctx: MonitorContext, wiki_dir: Path) -> dict[str, list[str]]:
    """One context-scoped snapshot of the wiki article index."""
    state_dir = monitor_surface.wiki_state_dir()
    cache_key = f"wiki:article_paths:{wiki_dir.resolve()}:{state_dir.resolve()}"
    return cast(
        "dict[str, list[str]]",
        ctx.runtime.get_or_create_derived(cache_key, lambda: _build_article_paths(wiki_dir)),
    )


def collect_wiki_coverage(ctx: MonitorContext) -> dict[str, dict[str, Any]]:
    """Compiled and total articles per track.

    The article index is built once for all tracks. Rebuilding it for every
    slug took about 7 s and ran into the 5 s orient section timeout.
    """
    wiki_dir = _wiki_dir(ctx)
    article_paths = _article_paths(ctx, wiki_dir)
    track_domains = monitor_surface.wiki_track_domains()

    by_track: dict[str, dict[str, Any]] = {}
    for track in _known_tracks(ctx):
        slugs = _track_slugs(track)
        if not slugs:
            continue
        prefixes = tuple(f"{domain}/" for domain in track_domains.get(track, []))
        compiled = 0
        for slug in slugs:
            paths = article_paths.get(slug, [])
            # An article in one of the track's own domains wins over a namesake elsewhere.
            preferred = [path for path in paths if path.startswith(prefixes)] if prefixes else paths
            candidates = preferred or paths
            if candidates and (wiki_dir / min(candidates)).exists():
                compiled += 1
        total = len(slugs)
        by_track[track] = {"compiled": compiled, "total": total, "pct": round(compiled / total * 100, 1)}
    return by_track
