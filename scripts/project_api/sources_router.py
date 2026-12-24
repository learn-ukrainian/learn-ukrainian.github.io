"""Textbook text search backed by the SQLite source helpers."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from lu_machinery.api.monitor_context import MonitorContext, get_ctx

from .context import sources_db
from .curriculum_state import monitor_surface

router = APIRouter(tags=["sources"])


@router.get("/search_text")
def search_text(
    q: str = Query(..., description="Search query in Ukrainian"),
    grade: int | None = Query(None, description="Filter by grade (1-11)"),
    subject: str | None = Query(None, description="Filter by subject"),
    trust_tier: int | None = Query(None, description="Trust tier"),
    limit: int = Query(5, ge=1, le=20),
    ctx: MonitorContext = Depends(get_ctx),
):
    return monitor_surface.search_sources_text(
        sources_db(ctx), q, grade=grade, subject=subject, trust_tier=trust_tier, limit=limit
    )
