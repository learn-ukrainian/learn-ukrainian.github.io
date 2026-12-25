"""Product sections of ``GET /api/orient``: pipeline, wiki and governance, plus a health field.

The machinery orient endpoint composes these with its own sections in the
order the response always had: ``pipeline`` after ``idle_prs``, ``wiki``
after ``rollovers`` and ``governance`` after ``wiki`` (Monitor split, C-4687).
:func:`orient_sections` reads the collectors from this module when called, so
a collector replaced here is the one that runs.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from typing import Any

from lu_machinery.api.monitor_context import MonitorContext, resolve_context
from lu_machinery.api.product_contribution import OrientSection

from . import state_router as state_api
from .context import product_roots
from .governance_summary import collect_governance_summary
from .wiki_summary import collect_wiki_coverage

GOVERNANCE_FALLBACK = {
    "decisions_total": 0,
    "decisions_stale": 0,
    "decisions_approaching_expiry": 0,
    "adrs_total": 0,
    "adrs_warnings": 0,
    "adrs_errors": 0,
}


async def collect_pipeline_orient_data(ctx: MonitorContext | None = None) -> dict:
    resolved_ctx = resolve_context(ctx)
    return {"summary": await state_api.state_summary(fresh=False, ctx=resolved_ctx)}


def collect_wiki_orient_data(ctx: MonitorContext | None = None) -> dict:
    """Per-track compiled article counts."""
    return {"by_track": collect_wiki_coverage(resolve_context(ctx))}


def collect_governance_orient_data(ctx: MonitorContext | None = None) -> dict[str, int]:
    return collect_governance_summary(ctx=resolve_context(ctx))


def orient_sections() -> Mapping[str, OrientSection]:
    """The product orient sections, built from this module's current collectors."""
    module = sys.modules[__name__]
    return {
        "pipeline": OrientSection(
            module.collect_pipeline_orient_data, {"summary": {}}, True, 0.0, "fs", after="idle_prs"
        ),
        "wiki": OrientSection(module.collect_wiki_orient_data, {"by_track": {}}, False, 120.0, "fs", after="rollovers"),
        "governance": OrientSection(
            module.collect_governance_orient_data,
            GOVERNANCE_FALLBACK,
            False,
            120.0,
            "fs",
            after="wiki",
            lean=True,
            merge_meta=True,
        ),
    }


def _readable_file(path: os.PathLike[str]) -> bool:
    return os.path.isfile(path) and os.access(path, os.R_OK)


def health_fields(ctx: MonitorContext) -> dict[str, Any]:
    """Product fields of the orient health section."""
    return {"sources_db": _readable_file(product_roots(ctx).sources_db_path)}
