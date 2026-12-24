"""Product half of the State API: the curriculum summary.

Mounted at /api/state/ by the product entry, next to the machinery
``lu_machinery.api.state_router`` (routing and GitHub budgets, manifest).

``GET /api/state/summary`` is the full project snapshot. It is async: a warm
``cache_get_or_compute_async`` hit is served on the event loop. The result is
cached in memory for 60 seconds.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from lu_machinery.api.monitor_context import MonitorContext, get_ctx
from lu_machinery.api.state_helpers import (
    cache_get,
    cache_get_or_compute,
    cache_get_or_compute_async,
    cache_get_with_age,
    cache_invalidate,
    ctx_scoped_ttl_key,
)

from .state_coverage import compute_summary

router = APIRouter(tags=["state"])

STATE_SUMMARY_TTL_S = 60.0


def _ctx_cache_key(ctx: MonitorContext, *parts: object) -> str:
    """Cache key scoped to one MonitorContext root (process-global TTL cache)."""
    return ctx_scoped_ttl_key(ctx, *parts)


def _isoformat_z(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def warm_state_scans(ctx: MonitorContext) -> None:
    """Populate the state summary cache after process start.

    Runs in the machinery state-scan warmup thread, after the routing-budget
    warm (``lu_machinery.api.state_router.schedule_state_scan_warmup``).
    """
    try:
        cache_get_or_compute(
            _ctx_cache_key(ctx, "summary"),
            STATE_SUMMARY_TTL_S,
            lambda: compute_summary(
                curriculum_root=ctx.roots.curriculum_root,
                project_root=ctx.roots.project_root,
                plans_root=ctx.roots.plans_root,
            ),
        )
    except Exception as exc:
        logging.getLogger("state_router").warning("State scan warmup failed: %s", exc)


def _with_state_meta(
    result: dict[str, Any],
    *,
    source: str,
    stale_after_s: float,
    cache: str,
    age_s: float | None = None,
) -> dict[str, Any]:
    """Attach freshness metadata without mutating the cached payload."""
    payload = dict(result)
    generated_at = str(payload.get("generated_at") or _isoformat_z(datetime.now(UTC)))
    meta: dict[str, Any] = {
        "generated_at": generated_at,
        "source": source,
        "cache": cache,
        "stale_after_s": stale_after_s,
        "stale": False,
    }
    if age_s is not None:
        meta["age_s"] = round(age_s, 3)
    payload["meta"] = meta
    return payload


@router.get("/summary")
async def state_summary(fresh: bool = Query(False), ctx: MonitorContext = Depends(get_ctx)):
    """Full project snapshot. One call replaces 5 bash scripts at session start."""
    cache_key = _ctx_cache_key(ctx, "summary")
    if fresh:
        cache_invalidate(cache_key)
    was_warm = (not fresh) and cache_get(cache_key, STATE_SUMMARY_TTL_S) is not None
    result = await cache_get_or_compute_async(
        cache_key,
        STATE_SUMMARY_TTL_S,
        lambda: compute_summary(
            curriculum_root=ctx.roots.curriculum_root,
            project_root=ctx.roots.project_root,
            plans_root=ctx.roots.plans_root,
        ),
        force=fresh,
    )
    aged = cache_get_with_age(cache_key, STATE_SUMMARY_TTL_S)
    return _with_state_meta(
        result,
        source="fs:plans+orchestration+artifacts+research",
        stale_after_s=STATE_SUMMARY_TTL_S,
        cache="hit" if was_warm else "miss",
        age_s=0.0 if aged is None else aged[1],
    )
