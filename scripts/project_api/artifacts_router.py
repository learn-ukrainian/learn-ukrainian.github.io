"""Report browser listing: ``GET /api/artifacts/html``, read by the product page ``/artifacts/``."""

from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, Query, Response
from lu_machinery.api.docs_router import collect_html_artifacts
from lu_machinery.api.monitor_context import MonitorContext, get_ctx, resolve_context
from lu_machinery.api.state_helpers import cache_read_swr, ctx_scoped_ttl_key, reports_failure, snapshot_headers

router = APIRouter(tags=["artifacts"])

# Dashboard polls share one tree walk. Direct collector calls stay uncached so
# a caller that just wrote a file still sees it.
_ARTIFACT_LIST_TTL_S = 15.0


@router.get("/html")
async def html_artifacts(
    response: Response,
    class_: str | None = Query(None, alias="class"),
    date_from: str | None = Query(None),
    status: str | None = Query(None),
    author: str | None = Query(None),
    q: str | None = Query(None),
    type_: str | None = Query(None, alias="type", pattern="^(html|md)$"),
    limit: int | None = Query(None, ge=1, le=500),
    offset: int = Query(0, ge=0),
    ctx: MonitorContext = Depends(get_ctx),
):
    """List authored artifacts (HTML + MD) with parsed report metadata.

    Query params:
        type: Filter to 'html' or 'md'. Omit for both.
        class: Filter by artifact class.
        date_from: ISO date lower bound.
        status: Filter by status.
        author: Filter by author.
        q: Case-insensitive text search over title, path, summary, author, and class.
        limit: Optional page size (1..500); omit for the full legacy payload.
        offset: Optional zero-based match offset (newest first).
    """
    types: tuple[str, ...]
    if type_ == "html":
        types = ("html",)
    elif type_ == "md":
        types = ("md",)
    else:
        types = ("html", "md")

    resolved = resolve_context(ctx)
    paged = limit is not None or offset > 0 or q is not None
    if not paged and any(value is not None for value in (class_, date_from, status, author)):
        return await asyncio.to_thread(
            collect_html_artifacts,
            class_filter=class_,
            date_from=date_from,
            status=status,
            author=author,
            types=types,
            ctx=resolved,
        )

    # Resolve the cache key on the event loop so fresh and active-stale reads
    # never queue behind a saturated default executor before hitting the cache.
    cache_key = ctx_scoped_ttl_key(resolved, "swr", "artifacts-html", repr(resolved.roots), f"type_={type_!r}")
    value, age, stored = await cache_read_swr(
        cache_key,
        _ARTIFACT_LIST_TTL_S,
        lambda: collect_html_artifacts(
            class_filter=None,
            date_from=None,
            status=None,
            author=None,
            types=types,
            ctx=resolved,
        ),
        storable=lambda payload: not reports_failure(payload),
    )
    response.headers.update(snapshot_headers(age, _ARTIFACT_LIST_TTL_S, unavailable=not stored))
    if not paged:
        return value

    all_items: list[dict[str, Any]] = list(value.get("artifacts") or [])
    facets = {
        "classes": sorted({item["class"] for item in all_items if item.get("class")}),
        "authors": sorted({item["author"] for item in all_items if item.get("author")}),
        "statuses": sorted(
            {
                item["status"]
                for item in all_items
                if item.get("status") and str(item["status"]).lower() != "unknown"
            }
        ),
    }
    needle = (q or "").strip().lower()
    matched = [
        item
        for item in all_items
        if (not class_ or item.get("class") == class_)
        and (not status or item.get("status") == status)
        and (not author or item.get("author") == author)
        and (not date_from or str(item.get("date") or "") >= date_from)
        and (
            not needle
            or needle
            in " ".join(
                str(item.get(field) or "") for field in ("title", "path", "kpi_summary", "author", "class")
            ).lower()
        )
    ]
    raw_total = value.get("total")
    index_total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) else len(all_items)
    return {
        "generated_at": value.get("generated_at"),
        "total": len(matched),
        "index_total": index_total,
        "limit": limit,
        "offset": offset,
        "facets": facets,
        "artifacts": matched[offset : None if limit is None else offset + limit],
    }
