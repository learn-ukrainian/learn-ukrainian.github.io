from __future__ import annotations

from pathlib import Path

import pytest

from scripts.validate import validate_plan_ordering

pytestmark = pytest.mark.reads_content


def _write_plan(path: Path, slug: str, *, intentional: bool = False) -> None:
    marker = "slug_intentional: true\n" if intentional else ""
    path.write_text(f"slug: {slug}\n{marker}", encoding="utf-8")


def test_unmarked_slug_filename_mismatch_errors(tmp_path: Path, monkeypatch) -> None:
    plan_dir = tmp_path / "plans" / "lit"
    plan_dir.mkdir(parents=True)
    _write_plan(plan_dir / "english-title.yaml", "ukrainian-title")
    monkeypatch.setattr(validate_plan_ordering, "PLANS_DIR", tmp_path / "plans")

    issues, fixes = validate_plan_ordering.validate_track("lit", ["english-title"])

    assert fixes == 0
    assert issues == [
        "[lit] english-title.yaml: slug='ukrainian-title', expected='english-title'; "
        "add slug_intentional: true if this mismatch is canonical"
    ]


def test_marked_slug_filename_mismatch_passes(tmp_path: Path, monkeypatch) -> None:
    plan_dir = tmp_path / "plans" / "lit"
    plan_dir.mkdir(parents=True)
    _write_plan(plan_dir / "english-title.yaml", "ukrainian-title", intentional=True)
    monkeypatch.setattr(validate_plan_ordering, "PLANS_DIR", tmp_path / "plans")

    issues, fixes = validate_plan_ordering.validate_track("lit", ["english-title"])

    assert fixes == 0
    assert issues == []


def test_bio_priority_a_pending_plan_boundary_prevents_missing_plan_regressions(tmp_path: Path, monkeypatch) -> None:
    """Defect class: false missing-plan failures on Priority A bio roster rows (seq 411..457)
    or silent exemption of adjacent seq 410 / unregistered seq 458 in validate_track."""
    assert validate_plan_ordering._is_intentionally_missing_plan("bio", "kniaz-oleh", 411) is True
    assert validate_plan_ordering._is_intentionally_missing_plan("bio", "oleksii-yukov", 457) is True
    assert validate_plan_ordering._is_intentionally_missing_plan("bio", "marusia-churai", 410) is False
    assert validate_plan_ordering._is_intentionally_missing_plan("bio", "unregistered-future-bio", 458) is False
    assert validate_plan_ordering._is_intentionally_missing_plan("lit", "kniaz-oleh", 411) is False

    plan_dir = tmp_path / "plans" / "bio"
    plan_dir.mkdir(parents=True)
    monkeypatch.setattr(validate_plan_ordering, "PLANS_DIR", tmp_path / "plans")
    slugs = [f"bio-{i}" for i in range(1, 410)] + [
        "marusia-churai",
        "kniaz-oleh",
        *[f"priority-a-{i}" for i in range(412, 457)],
        "oleksii-yukov",
        "unregistered-future-bio",
    ]
    issues, fixes = validate_plan_ordering.validate_track("bio", slugs)

    assert fixes == 0
    assert "[bio] MISSING: marusia-churai.yaml (seq 410) has no plan file" in issues
    assert "[bio] MISSING: unregistered-future-bio.yaml (seq 458) has no plan file" in issues
    assert not any(f"(seq {seq})" in issue for seq in range(411, 458) for issue in issues)

    lit_dir = tmp_path / "plans" / "lit"
    lit_dir.mkdir(parents=True)
    lit_issues, lit_fixes = validate_plan_ordering.validate_track("lit", slugs[:411])

    assert lit_fixes == 0
    assert "[lit] MISSING: kniaz-oleh.yaml (seq 411) has no plan file" in lit_issues
