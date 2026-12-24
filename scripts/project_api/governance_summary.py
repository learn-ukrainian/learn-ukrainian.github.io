"""Decision and ADR counts for the ``governance`` section of ``GET /api/orient`` (#1523)."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import yaml
from lu_machinery.api.monitor_context import MonitorContext, resolve_context

from .curriculum_state import monitor_surface

APPROACHING_EXPIRY_DAYS = 30


def _load_decisions(ctx: MonitorContext) -> list[dict[str, Any]]:
    path = ctx.roots.project_root / "docs" / "decisions" / "decisions.yaml"
    if not path.exists():
        return []
    payload = yaml.safe_load(path.read_text("utf-8")) or {}
    decisions = payload.get("decisions") or []
    return decisions if isinstance(decisions, list) else []


def _active_expiry(decision: dict[str, Any]) -> date | None:
    """The expiry date of an active decision, or None when it has no readable one."""
    value = decision.get("expires")
    if decision.get("status") != "active" or value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip('"'))
    except ValueError:
        return None


def _adr_summary(ctx: MonitorContext) -> dict[str, int]:
    """Count product ADRs unless the context owns an isolated fixture tree."""
    if ctx.root is not None:
        return {"adrs_total": 0, "adrs_warnings": 0, "adrs_errors": 0}
    summary: dict[str, int] = monitor_surface.collect_adr_governance_summary()
    return summary


def collect_governance_summary(ctx: MonitorContext) -> dict[str, int]:
    resolved_ctx = resolve_context(ctx)
    today = date.today()
    decisions = _load_decisions(resolved_ctx)
    expiries = [expiry for decision in decisions if (expiry := _active_expiry(decision)) is not None]
    adrs = _adr_summary(resolved_ctx)
    return {
        "decisions_total": len(decisions),
        "decisions_stale": sum(expiry <= today for expiry in expiries),
        "decisions_approaching_expiry": sum(
            today < expiry <= today + timedelta(days=APPROACHING_EXPIRY_DAYS) for expiry in expiries
        ),
        "adrs_total": int(adrs["adrs_total"]),
        "adrs_warnings": int(adrs["adrs_warnings"]),
        "adrs_errors": int(adrs["adrs_errors"]),
    }
