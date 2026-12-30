"""The configured product entry of the Monitor API (Monitor split, C-4687).

``scripts/curriculum/monitor_paths.v1.json`` names this module as
``product_api``. The machinery loader (``lu_machinery.api.product_contribution``)
imports it through the configured entry point and calls :func:`build_api`.

Example:
  .venv/bin/python -c "from lu_machinery.api.monitor_context import production_context as c; from scripts.project_api.entry import build_api; print(len(build_api(c()).routers))"
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from lu_machinery.api.monitor_context import MonitorContext
from lu_machinery.api.product_contribution import ProductContribution, RouterMount

from . import (
    atlas_jobs_router,
    batch_progress,
    batch_router,
    dashboard_router,
    orient,
    route_contracts,
    state_router,
)

# Product modules whose import closure the startup preload warms.
PRELOAD_MODULES = (
    "scripts.project_api.state_coverage",
    "scripts.project_api.review_parsing",
    # Release modules the product routers import (machinery, not product code).
    "lu_machinery.research.research_quality",
)

_retired_ingest = APIRouter()


@_retired_ingest.post("/api/telemetry/module-builds", include_in_schema=False)
def _module_build_ingest_removed() -> None:
    # The release's GET-only static catch-all otherwise gives unknown POSTs a 405.
    raise HTTPException(status_code=404)


ROUTERS = (
    RouterMount(dashboard_router.router, "/api/dashboard"),
    RouterMount(batch_router.router),
    RouterMount(_retired_ingest),
)


def _warm_state_scans(ctx: MonitorContext) -> None:
    state_router.warm_state_scans(ctx)


def _health_fields(ctx: MonitorContext) -> dict[str, Any]:
    return orient.health_fields(ctx)


def _fleet_batches(ctx: MonitorContext | None) -> dict[str, Any]:
    return batch_progress.fleet_batch_snapshot(ctx)


def build_api(context: MonitorContext) -> ProductContribution:
    """Return the product contribution for one Monitor app.

    The contribution does not depend on ``context`` today: the product
    routes read their roots and stores from the request's context. The hooks
    look their target up when called, so a test that replaces one on its
    module is seen by the machinery caller.
    """
    return ProductContribution(
        routers=ROUTERS,
        route_contracts=route_contracts.ROUTE_CONTRACTS,
        page_contracts=route_contracts.PAGE_CONTRACTS,
        preload=PRELOAD_MODULES,
        warmup=(_warm_state_scans,),
        orient_sections=orient.orient_sections,
        health=_health_fields,
        atlas=atlas_jobs_router.ATLAS_PROVIDER,
        fleet_batches=_fleet_batches,
    )
