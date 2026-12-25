"""The decision and ADR counts of the ``governance`` section of ``GET /api/orient``."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import lu_machinery.api.main as api_main
import yaml
from lu_machinery.api.monitor_context import fixture_context

from scripts.audit import check_adrs
from scripts.project_api.governance_summary import collect_governance_summary


def _write(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")


def _write_decisions(root: Path) -> None:
    """One decision per class: stale, expiring soon, far off, and stale but not active."""
    today = date.today()
    expiries = {
        "dec-stale": ("active", today),
        "dec-soon": ("active", today + timedelta(days=30)),
        "dec-far": ("active", today + timedelta(days=31)),
        "dec-superseded": ("superseded", today),
    }
    rows = [
        {"id": name, "status": status, "expires": expires.isoformat()}
        for name, (status, expires) in expiries.items()
    ]
    _write(root / "docs" / "decisions" / "decisions.yaml", yaml.safe_dump({"decisions": rows}))


def test_fixture_context_counts_its_own_decisions_and_no_production_adrs(tmp_path: Path) -> None:
    """Defect classes: a wrong expiry boundary, and a fixture that reads the production tree."""
    _write_decisions(tmp_path)

    assert check_adrs.ADR_DIR.is_dir()
    assert collect_governance_summary(fixture_context(tmp_path)) == {
        "decisions_total": 4,
        "decisions_stale": 1,
        "decisions_approaching_expiry": 1,
        "adrs_total": 0,
        "adrs_warnings": 0,
        "adrs_errors": 0,
    }


def test_production_context_counts_adr_errors(tmp_path: Path, monkeypatch) -> None:
    """Defect class: an ADR that lacks a required field is not counted as an error."""
    adr_dir = tmp_path / "docs" / "architecture" / "adr"
    _write(adr_dir / "adr-001-fixture.md", "# ADR-001: Fixture ADR\n\n**Status**: Accepted\n")
    monkeypatch.setattr(check_adrs, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(check_adrs, "ADR_DIR", adr_dir)
    monkeypatch.setattr(check_adrs, "README_PATH", adr_dir / "README.md")
    ctx = api_main.app.state.ctx.with_roots(project_root=tmp_path)

    summary = collect_governance_summary(ctx)

    assert summary["decisions_total"] == 0
    assert summary["adrs_total"] == 1
    assert summary["adrs_errors"] >= 1
