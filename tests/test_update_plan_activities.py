"""Tests for scripts/tools/update_plan_activities.py.

Covers the deterministic plan-activity-hints updater delivered for
issue #1148. The test suite exercises the shipping API (``update_plan``
+ ``build_activity_hints``); a richer API (backup tracking,
normalize_activity_hints with custom-hint preservation, etc.) is a
follow-up concern and not currently implemented.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from tools import update_plan_activities as updater

# ---------------------------------------------------------------------------
# build_activity_hints — shape of generated hints
# ---------------------------------------------------------------------------

def test_build_activity_hints_from_mock_profile():
    profile = {
        "inline": [
            {
                "type": "quiz",
                "after_section": "Конфліктна карта",
                "focus": "Перевірка розуміння дебатів",
            },
            {
                "type": "reading",
                "after_section": "Читання",
                "focus": "Розуміння тексту",
            },
        ],
        "workbook": [
            {"type": "comparative-study", "focus": "Порівняння інтерпретацій"},
            {"type": "essay-response", "focus": "Есе про значення теми"},
        ],
    }
    plan = {"title": "Назва модуля"}
    hints = updater.build_activity_hints(profile, plan)

    # Shape checks. _contextualize_focus appends "(title)" to
    # comparative-study and essay-response focuses, so we check the
    # prefix rather than equality for those two entries.
    assert len(hints) == 4
    assert hints[0] == {
        "type": "quiz",
        "placement": "inline",
        "after_section": "Конфліктна карта",
        "focus": "Перевірка розуміння дебатів",
        "items": 5,
    }
    assert hints[1] == {
        "type": "reading",
        "placement": "inline",
        "after_section": "Читання",
        "focus": "Розуміння тексту",
    }
    assert hints[2]["type"] == "comparative-study"
    assert hints[2]["placement"] == "workbook"
    assert "Порівняння інтерпретацій" in hints[2]["focus"]
    assert "Назва модуля" in hints[2]["focus"]
    assert hints[3]["type"] == "essay-response"
    assert hints[3]["placement"] == "workbook"
    assert "Есе про значення теми" in hints[3]["focus"]


# ---------------------------------------------------------------------------
# update_plan — file I/O + idempotency
# ---------------------------------------------------------------------------

def test_update_plan_replaces_broken_hints(tmp_path):
    """A plan with forbidden fill-in hints gets rewritten."""
    profile = {
        "inline": [
            {"type": "quiz", "after_section": "Конфліктна карта", "focus": "qf"},
            {"type": "reading", "after_section": "Читання", "focus": "rf"},
        ],
        "workbook": [
            {"type": "critical-analysis", "focus": "cf"},
            {"type": "essay-response", "focus": "ef"},
        ],
    }
    plan = {
        "title": "Test plan",
        "slug": "test",
        "activity_hints": [
            {"type": "fill-in", "focus": "legacy"},
            {"type": "note", "focus": "legacy"},
            {"type": "quiz", "focus": "legacy"},
        ],
    }
    plan_path = tmp_path / "test.yaml"
    plan_path.write_text(yaml.safe_dump(plan, allow_unicode=True), encoding="utf-8")

    changed = updater.update_plan(plan_path, profile, dry_run=False)
    assert changed is True

    # Reload and verify the new hints don't contain any forbidden types
    reloaded = yaml.safe_load(plan_path.read_text(encoding="utf-8"))
    new_types = {h["type"] for h in reloaded["activity_hints"]}
    assert new_types.isdisjoint(updater.FORBIDDEN_TYPES)
    assert "quiz" in new_types
    assert "reading" in new_types
    assert "essay-response" in new_types


def test_update_plan_skips_already_compliant_plans(tmp_path):
    """A plan with 5+ hints that already uses valid seminar types is
    left alone — re-running the updater must be idempotent."""
    profile = {
        "inline": [
            {"type": "quiz", "after_section": "Конфліктна карта", "focus": "qf"},
            {"type": "reading", "after_section": "Читання", "focus": "rf"},
        ],
        "workbook": [
            {"type": "source-evaluation", "focus": "sf"},
            {"type": "comparative-study", "focus": "cf"},
            {"type": "critical-analysis", "focus": "crf"},
            {"type": "essay-response", "focus": "ef"},
        ],
    }
    plan = {
        "title": "Clean plan",
        "slug": "clean",
        "activity_hints": updater.build_activity_hints(profile, {"title": "Clean plan"}),
    }
    plan_path = tmp_path / "clean.yaml"
    plan_path.write_text(yaml.safe_dump(plan, allow_unicode=True), encoding="utf-8")
    before = plan_path.read_text(encoding="utf-8")

    changed = updater.update_plan(plan_path, profile, dry_run=False)
    assert changed is False  # nothing to change
    after = plan_path.read_text(encoding="utf-8")
    assert before == after  # file untouched


def test_update_plan_dry_run_does_not_write(tmp_path):
    """Dry-run mode returns True when a change would occur but
    leaves the file unchanged."""
    profile = {
        "inline": [
            {"type": "quiz", "after_section": "X", "focus": "q"},
        ],
        "workbook": [
            {"type": "essay-response", "focus": "e"},
        ],
    }
    plan = {
        "title": "T",
        "activity_hints": [{"type": "fill-in", "focus": "old"}],
    }
    plan_path = tmp_path / "t.yaml"
    plan_path.write_text(yaml.safe_dump(plan, allow_unicode=True), encoding="utf-8")
    before = plan_path.read_text(encoding="utf-8")

    would_change = updater.update_plan(plan_path, profile, dry_run=True)
    assert would_change is True
    assert plan_path.read_text(encoding="utf-8") == before


# ---------------------------------------------------------------------------
# Profile loading from the YAML template
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Production sanity: the 16 canonical tracks each produce valid hints
# ---------------------------------------------------------------------------

def test_every_track_produces_valid_hints():
    """For each canonical track, building hints from the real profile
    must produce at least 5 entries and zero forbidden types."""
    profiles = updater.load_activity_profiles()
    plan = {"title": "Sample", "content_outline": []}
    for track in updater.ALL_SEMINAR_TRACKS:
        profile = updater.get_profile(profiles, track)
        assert profile, f"no profile for {track}"
        hints = updater.build_activity_hints(profile, plan)
        assert len(hints) >= 5, f"{track} produced only {len(hints)} hints"
        types = {h["type"] for h in hints}
        forbidden_present = types & updater.FORBIDDEN_TYPES
        assert not forbidden_present, f"{track} has forbidden types: {forbidden_present}"
        # Every track should have at least quiz + essay-response
        assert "quiz" in types, f"{track} missing quiz"
        assert "essay-response" in types, f"{track} missing essay-response"


def test_core_a1_refused(tmp_path: Path, capsys) -> None:
    """Defect class: a legacy tool reads obsolete core A1 input."""
    from scripts.build.v7_build import core_a1_refusal

    for bad_track in ("a1", "A1", "a1-v1", "folk/../a1"):
        rc = updater.main(["--track", bad_track, "--dry-run"])
        assert rc == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        expected = core_a1_refusal(bad_track, "all", tool="update_plan_activities")
        assert expected is not None
        assert captured.err.strip() == expected

    with pytest.raises(ValueError, match="update_plan_activities: refused"):
        updater.get_profile({"folk": {}}, "a1")

    a1_plan = tmp_path / "plans" / "a1" / "demo.yaml"
    a1_plan.parent.mkdir(parents=True)
    a1_plan.write_text("title: Demo\nactivity_hints: [{type: fill-in, focus: x}]\n", encoding="utf-8")
    a2_dir = tmp_path / "plans" / "a2"
    a2_dir.mkdir(parents=True)
    traversal_plan = a2_dir / ".." / "a1" / "demo.yaml"
    meta_a1_plan = tmp_path / "misc.yaml"
    meta_a1_plan.write_text("level: A1\nmodule: a1-001\ntitle: Demo\n", encoding="utf-8")
    bundle_a1_plan = tmp_path / "bundle.yaml"
    bundle_a1_plan.write_text("modules:\n  - level: A1\n    module: a1-003\n", encoding="utf-8")

    profile = {"inline": [{"type": "quiz", "after_section": "X", "focus": "q"}], "workbook": []}
    for path in (a1_plan, traversal_plan, meta_a1_plan, bundle_a1_plan):
        with pytest.raises(ValueError, match="update_plan_activities: refused"):
            updater.update_plan(path, profile, dry_run=True)
