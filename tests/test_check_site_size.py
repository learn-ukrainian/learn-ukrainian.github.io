"""Unit tests for the fail-closed deploy size gate (#5274)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.deploy.check_site_size import (
    GITHUB_PAGES_BUDGET_BYTES,
    GITHUB_PAGES_BUDGET_DENOMINATOR,
    GITHUB_PAGES_FAIL_BYTES,
    GITHUB_PAGES_HARD_CAP_BYTES,
    GITHUB_PAGES_WARN_BYTES,
    SiteSizeReport,
    apply_profile,
    build_summary_payload,
    format_report,
    main,
    resolve_profile,
    scan_dist,
)


def _write_file(path: Path, size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


def _empty_report(**overrides: object) -> SiteSizeReport:
    base = SiteSizeReport(
        total_bytes=0,
        file_count=0,
        largest_files=[],
        families={},
        lexicon_page_count=0,
        lexicon_page_bytes=0,
        projected_bytes_at_target=None,
    )
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


def test_resolve_profile_fail_closed_on_missing_or_unknown() -> None:
    with pytest.raises(ValueError, match="fail closed"):
        resolve_profile(None)
    with pytest.raises(ValueError, match="fail closed"):
        resolve_profile("")
    with pytest.raises(ValueError, match="fail closed"):
        resolve_profile("not-a-real-profile")


def test_github_pages_warn_between_70_and_90_percent() -> None:
    assert GITHUB_PAGES_BUDGET_BYTES == 1_000_000_000
    assert GITHUB_PAGES_WARN_BYTES == 700_000_000
    size = 850_000_000
    assert GITHUB_PAGES_WARN_BYTES < size < GITHUB_PAGES_FAIL_BYTES
    report = _empty_report(total_bytes=size, file_count=1)
    profile = resolve_profile("github-pages")
    apply_profile(report, profile)
    assert report.ok is True
    assert any("warn" in w and "1,000,000,000 bytes" in w for w in report.warnings)
    assert report.failures == []
    rendered = format_report(report, profile)
    assert "(90% of 1 GB)" in rendered
    assert "(70% of 1 GB)" in rendered
    assert "1,000,000,000 bytes" in rendered


def test_github_pages_fail_at_or_above_90_percent() -> None:
    assert GITHUB_PAGES_FAIL_BYTES == 900_000_000
    under = _empty_report(total_bytes=GITHUB_PAGES_FAIL_BYTES - 1, file_count=1)
    apply_profile(under, resolve_profile("github-pages"))
    assert under.ok is True
    assert any("warn" in w for w in under.warnings)

    report = _empty_report(total_bytes=GITHUB_PAGES_FAIL_BYTES, file_count=1)
    apply_profile(report, resolve_profile("github-pages"))
    assert report.ok is False
    assert any("fail" in f for f in report.failures)


def test_github_pages_hard_cap_fails() -> None:
    # Hard cap equals the 90% block (900,000,000 bytes of the 1 GB = 1,000,000,000 byte limit).
    assert GITHUB_PAGES_HARD_CAP_BYTES == 900_000_000
    assert GITHUB_PAGES_HARD_CAP_BYTES == GITHUB_PAGES_FAIL_BYTES
    report = _empty_report(total_bytes=GITHUB_PAGES_HARD_CAP_BYTES, file_count=1)
    apply_profile(report, resolve_profile("github-pages"))
    assert report.ok is False
    assert any("hard cap" in f for f in report.failures)


def test_unknown_profile_main_exits_nonzero(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dist = tmp_path / "dist"
    _write_file(dist / "index.html", 32)
    monkeypatch.delenv("DEPLOY_PROFILE", raising=False)
    assert main([str(dist), "--profile", "nope"]) == 1
    assert main([str(dist)]) == 1  # missing profile also fails closed


def test_cloudflare_file_count_caps() -> None:
    free = _empty_report(total_bytes=100, file_count=3)
    apply_profile(free, resolve_profile("cloudflare-free"))
    assert free.ok is True

    free_hit = _empty_report(total_bytes=100, file_count=20_000)
    apply_profile(free_hit, resolve_profile("cloudflare-free"))
    assert free_hit.ok is False
    assert any("file count" in f for f in free_hit.failures)

    paid_ok = _empty_report(total_bytes=100, file_count=20_000)
    apply_profile(paid_ok, resolve_profile("cloudflare-paid"))
    assert paid_ok.ok is True

    paid_hit = _empty_report(total_bytes=100, file_count=100_000)
    apply_profile(paid_hit, resolve_profile("cloudflare-paid"))
    assert paid_hit.ok is False
    assert any("file count" in f for f in paid_hit.failures)


def test_route_families_and_fixed_base_projection(tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    _write_file(dist / "index.html", 1000)  # base
    _write_file(dist / "etymology" / "index.html", 2000)
    _write_file(dist / "lexicon" / "index.html", 500)  # not a word page
    _write_file(dist / "lexicon" / "кава" / "index.html", 4000)
    _write_file(dist / "lexicon" / "вода" / "index.html", 6000)

    report = scan_dist(dist)
    assert report.families["base"].bytes == 1000
    assert report.families["etymology"].bytes == 2000
    assert report.families["lexicon"].bytes == 500 + 4000 + 6000
    assert report.lexicon_page_count == 2
    assert report.lexicon_page_bytes == 10_000
    # base = total - lexicon word pages = 13500 - 10000 = 3500
    # slope = 5000; projected @20k = 3500 + 20000*5000
    assert report.total_bytes == 13_500
    assert report.projected_bytes_at_target == 3500 + 20_000 * 5_000


def test_summary_json_file_shape_and_states(tmp_path: Path) -> None:
    """Summary-contract defect: machine-readable size summary must emit state, totals, thresholds, and largest route families."""
    dist = tmp_path / "dist"
    _write_file(dist / "index.html", 1_000)
    _write_file(dist / "etymology" / "index.html", 2_500)
    _write_file(dist / "lexicon" / "вода" / "index.html", 6_000)
    summary_path = tmp_path / "out" / "site-size-summary.json"

    assert main([str(dist), "--profile", "github-pages", "--summary-json", str(summary_path)]) == 0
    payload = json.loads(summary_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["profile"] == "github-pages"
    assert payload["state"] == "ok"
    assert payload["total_bytes"] == 9_500
    assert payload["file_count"] == 3
    assert payload["budget_bytes"] == GITHUB_PAGES_BUDGET_BYTES
    assert payload["budget_denominator"] == GITHUB_PAGES_BUDGET_DENOMINATOR
    assert payload["percent_of_budget"] == round(100.0 * 9_500 / GITHUB_PAGES_BUDGET_BYTES, 2)
    assert payload["thresholds"] == {
        "warn_bytes": 700_000_000,
        "fail_bytes": 900_000_000,
        "hard_cap_bytes": 900_000_000,
        "max_files": None,
    }
    assert payload["warnings"] == []
    assert payload["failures"] == []
    assert [fam["name"] for fam in payload["largest_route_families"]] == [
        "lexicon",
        "etymology",
        "base",
    ]
    assert payload["largest_route_families"][0]["bytes"] == 6_000
    assert payload["largest_route_families"][0]["percent_of_budget"] == round(
        100.0 * 6_000 / GITHUB_PAGES_BUDGET_BYTES, 2
    )

    profile = resolve_profile("github-pages")
    warn_report = apply_profile(_empty_report(total_bytes=850_000_000, file_count=1), profile)
    warn_payload = build_summary_payload(warn_report, profile)
    assert warn_payload["state"] == "warn"
    assert warn_payload["percent_of_budget"] == 85.0
    assert len(warn_payload["warnings"]) == 1
    assert warn_payload["failures"] == []

    fail_report = apply_profile(_empty_report(total_bytes=900_000_000, file_count=1), profile)
    fail_payload = build_summary_payload(fail_report, profile)
    assert fail_payload["state"] == "fail"
    assert fail_payload["percent_of_budget"] == 90.0
    assert len(fail_payload["failures"]) == 2

    # Empty --summary-json path must fail closed rather than targeting CWD.
    assert main([str(dist), "--profile", "github-pages", "--summary-json", ""]) == 1
