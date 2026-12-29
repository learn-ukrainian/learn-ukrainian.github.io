"""
Tests for status cache correctness.

- #539: Plan mtime populated for seminar-track paths
- #539: Freshness invalidation when meta/activities/vocabulary change
- #561: Shared status cache access layer (read_status, StatusResult, get_source_paths)
"""

import json
import os
import shutil
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import pytest

pytestmark = pytest.mark.reads_content

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.audit.report import save_status_cache
from scripts.audit.status_cache import StatusResult, get_source_paths, read_status
from scripts.generate_mdx import generate_level_status
from scripts.generate_mdx.generate_level_status import get_json_cache

# =============================================================================
# Fix 1: Plan path uses track directory, not level_code
# =============================================================================

def test_status_finds_current_module_layout(tmp_path, monkeypatch):
    monkeypatch.setattr(generate_level_status, "ROOT", tmp_path)
    module = tmp_path / "curriculum/l2-uk-en/a2/topic/module.md"
    module.parent.mkdir(parents=True)
    module.write_text("# Topic")
    assert generate_level_status.find_md_file("a2", "topic") == module
    status_file = module.parent / "status/module.json"
    status_file.parent.mkdir()
    status_file.write_text(json.dumps({
        "overall": {"status": "pass"},
        "gates": {"lesson": {"message": "12 words (informational only)"}},
    }))
    result = get_json_cache("a2", "topic", module)
    assert result is not None
    assert result["status"] == "✅ PASS"
    assert result["actual_words"] == 12


class TestPlanMtimePopulated:
    """Verify plan mtime is populated for seminar-like track paths."""

    def setup_method(self):
        """Create temp directory mimicking curriculum/l2-uk-en/hist/."""
        self.tmpdir = tempfile.mkdtemp()
        # Simulate: curriculum/l2-uk-en/hist/
        self.l2_dir = Path(self.tmpdir) / "curriculum" / "l2-uk-en"
        self.track_dir = self.l2_dir / "hist"
        self.track_dir.mkdir(parents=True)
        (self.track_dir / "status").mkdir()

        # Create plans directory at sibling level
        self.plans_dir = self.l2_dir / "plans" / "hist"
        self.plans_dir.mkdir(parents=True)

        # Create a plan file (bare slug, no numeric prefix)
        self.plan_file = self.plans_dir / "bohdan-khmelnytskyi.yaml"
        self.plan_file.write_text("title: Bohdan Khmelnytskyi\n")

        # Create the module .md file (with numeric prefix)
        self.md_file = self.track_dir / "05-bohdan-khmelnytskyi.md"
        self.md_file.write_text("# Bohdan Khmelnytskyi\nContent here.")

    def teardown_method(self):
        shutil.rmtree(self.tmpdir)

    def test_plan_mtime_populated_for_seminar_track(self):
        """Plan mtime should NOT be null when plan exists under plans/hist/."""
        path = save_status_cache(
            str(self.md_file), "B2", "05-bohdan-khmelnytskyi",
            results={}, has_critical_failure=False,
            critical_failure_reasons=[],
        )
        with open(path) as f:
            data = json.load(f)

        assert data["source_mtimes"]["plan"] is not None, \
            "Plan mtime should be populated for seminar tracks"

    def test_plan_mtime_null_when_no_plan_exists(self):
        """Plan mtime should be null when no plan file exists."""
        # Remove the plan file
        self.plan_file.unlink()

        path = save_status_cache(
            str(self.md_file), "B2", "05-bohdan-khmelnytskyi",
            results={}, has_critical_failure=False,
            critical_failure_reasons=[],
        )
        with open(path) as f:
            data = json.load(f)

        assert data["source_mtimes"]["plan"] is None

    def test_plan_path_resolves_for_core_track(self):
        """Plan mtime works for core tracks too (e.g., a1)."""
        # Create a1 structure
        a1_dir = self.l2_dir / "a1"
        a1_dir.mkdir(parents=True)
        (a1_dir / "status").mkdir()

        plans_a1 = self.l2_dir / "plans" / "a1"
        plans_a1.mkdir(parents=True)
        plan = plans_a1 / "01-basics.yaml"
        plan.write_text("title: Basics\n")

        md = a1_dir / "01-basics.md"
        md.write_text("# Basics\nContent.")

        path = save_status_cache(
            str(md), "A1", "01-basics",
            results={}, has_critical_failure=False,
            critical_failure_reasons=[],
        )
        with open(path) as f:
            data = json.load(f)

        assert data["source_mtimes"]["plan"] is not None


# =============================================================================
# Fix 2: Multi-file freshness in get_json_cache()
# =============================================================================

class TestMultiFileFreshness:
    """Verify cache invalidation when meta/activities/vocabulary change."""

    def setup_method(self):
        """Create temp directory with status cache and source files."""
        self.tmpdir = tempfile.mkdtemp()
        # Wrap in a parent dir so plans/ is a sibling of the level dir
        self.l2_dir = Path(self.tmpdir) / "l2-uk-en"
        self.level_dir = self.l2_dir / "b1"
        self.level_dir.mkdir(parents=True)
        (self.level_dir / "status").mkdir()
        (self.level_dir / "meta").mkdir()
        (self.level_dir / "activities").mkdir()
        (self.level_dir / "vocabulary").mkdir()

        # Create plan file
        self.plans_dir = self.l2_dir / "plans" / "b1"
        self.plans_dir.mkdir(parents=True)
        self.plan_file = self.plans_dir / "06-test-module.yaml"
        self.plan_file.write_text("title: Test Module\n")

        # Create source files with old timestamps
        self.md_file = self.level_dir / "06-test-module.md"
        self.md_file.write_text("# Test\nContent here.")

        self.meta_file = self.level_dir / "meta" / "06-test-module.yaml"
        self.meta_file.write_text("word_target: 3000\n")

        self.activities_file = self.level_dir / "activities" / "06-test-module.yaml"
        self.activities_file.write_text("- type: quiz\n  title: Test\n")

        self.vocab_file = self.level_dir / "vocabulary" / "06-test-module.yaml"
        self.vocab_file.write_text("- word: тест\n")

        # Create a valid cache file with a recent audit timestamp
        self.cache_file = self.level_dir / "status" / "06-test-module.json"
        self.audit_time = datetime.now()
        cache_data = {
            "module": "06-test-module",
            "level": "B1",
            "plan_version": "2.0",
            "last_audit": self.audit_time.isoformat() + "Z",
            "source_mtimes": {
                "md": "2026-01-01T00:00:00Z",
                "meta": "2026-01-01T00:00:00Z",
                "activities": "2026-01-01T00:00:00Z",
                "vocabulary": "2026-01-01T00:00:00Z",
                "plan": None,
            },
            "gates": {
                "meta": {"status": "pass", "violations": 0, "message": ""},
                "lesson": {"status": "pass", "violations": 0, "message": "3000/3000"},
                "activities": {"status": "pass", "violations": 0, "message": "5/3"},
                "vocabulary": {"status": "pass", "violations": 0, "message": "25/20"},
                "naturalness": {"status": "pass", "violations": 0, "message": "9/10"},
                "review": {"status": "skipped", "violations": 0, "message": ""},
            },
            "overall": {
                "status": "pass",
                "blocking_issues": [],
                "pass_count": 5,
                "fail_count": 0,
            },
        }
        self.cache_file.write_text(json.dumps(cache_data, indent=2))

    def teardown_method(self):
        shutil.rmtree(self.tmpdir)

    def test_cache_fresh_when_all_sources_older(self):
        """Cache should be used when all source files are older than audit."""
        result = get_json_cache("b1", "06-test-module", self.md_file)
        assert result is not None
        assert result["cached"] is True

    @pytest.mark.parametrize(("message", "overall", "expected"), [
        ("12/3000", "pass", "✅ PASS"),
        ("12 words (informational only)", "content-complete", "🔄 PROSE"),
        ("", "fail", "❌ FAIL"),
    ])
    def test_short_or_missing_counts_cannot_override_cached_verdict(self, message, overall, expected):
        data = json.loads(self.cache_file.read_text())
        data["gates"]["lesson"]["message"] = message
        data["overall"]["status"] = overall
        self.cache_file.write_text(json.dumps(data))

        result = get_json_cache("b1", "06-test-module", self.md_file)
        assert result["status"] == expected

    def test_length_failure_in_old_cache_requires_current_audit(self):
        data = json.loads(self.cache_file.read_text())
        data["gates"]["lesson"].update(status="fail", message="12/3000")
        data["overall"].update(status="fail", blocking_issues=["Word count too low"])
        self.cache_file.write_text(json.dumps(data))
        assert get_json_cache("b1", "06-test-module", self.md_file) is None

    @pytest.mark.parametrize(("output", "expected", "issues"), [
        ("✅ AUDIT PASSED\nWords ℹ️ 15 words (informational only)", "✅ PASS", ["-"]),
        ("✅ AUDIT PASSED\nWords ✅ 300/3000", "✅ PASS", ["-"]),
        ("Missing required activity types", "❌ FAIL", ["activities"]),
    ])
    def test_uncached_audit_keeps_verdict_and_practice_issues(self, monkeypatch, output, expected, issues):
        self.cache_file.unlink()
        completed = generate_level_status.subprocess.CompletedProcess([], 0, output, "")
        monkeypatch.setattr(generate_level_status.subprocess, "run", lambda *args, **kwargs: completed)
        row = generate_level_status.audit_module(self.md_file)
        assert row["status"] == expected
        assert row["issues"] == issues

    def test_cache_stale_when_md_is_newer(self):
        """Cache should be stale when .md file is newer than last_audit."""
        # Touch md file to make it newer
        time.sleep(0.05)
        self.md_file.write_text("# Updated\nNew content.")
        result = get_json_cache("b1", "06-test-module", self.md_file)
        assert result is None

    def test_cache_fresh_when_missing_source_files(self):
        """Cache should still be valid when optional source files don't exist."""
        # Remove meta, activities, vocabulary (they're optional for cache validity)
        self.meta_file.unlink()
        self.activities_file.unlink()
        self.vocab_file.unlink()
        result = get_json_cache("b1", "06-test-module", self.md_file)
        assert result is not None
        assert result["cached"] is True

    def test_cache_stale_when_plan_is_newer(self):
        """Cache should be stale when plan yaml changes after audit."""
        time.sleep(0.05)
        self.plan_file.write_text("title: Updated Plan\nword_target: 4000\n")
        result = get_json_cache("b1", "06-test-module", self.md_file)
        assert result is None


# =============================================================================
# #561: Shared status cache access layer
# =============================================================================

class TestReadStatus:
    """Test read_status() — the single access point for status JSON."""

    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.status_dir = Path(self.tmpdir) / "status"
        self.status_dir.mkdir()

        # Create a status JSON
        self.status_file = self.status_dir / "test-module.json"
        self.status_data = {
            "module": "test-module",
            "level": "A1",
            "last_audit": datetime.now().isoformat() + "Z",
            "gates": {
                "meta": {"status": "pass", "violations": 0, "message": ""},
                "lesson": {"status": "pass", "violations": 0, "message": "1200/1000"},
            },
            "overall": {
                "status": "pass",
                "blocking_issues": [],
                "pass_count": 2,
                "fail_count": 0,
            },
        }
        self.status_file.write_text(json.dumps(self.status_data))

    def teardown_method(self):
        shutil.rmtree(self.tmpdir)

    def test_returns_none_for_missing_file(self):
        missing = self.status_dir / "nonexistent.json"
        assert read_status(missing) is None

    def test_returns_none_for_corrupt_json(self):
        corrupt = self.status_dir / "corrupt.json"
        corrupt.write_text("not valid json{{{")
        assert read_status(corrupt) is None

    def test_returns_data_without_source_paths(self):
        result = read_status(self.status_file)
        assert result is not None
        assert result.is_fresh is True
        assert result.status == "pass"
        assert result.module == "test-module"
        assert result.level == "A1"

    def test_fresh_when_sources_older(self):
        """Status file newer than all sources → fresh."""
        # Create source files, then touch status to be newer
        src = Path(self.tmpdir) / "source.md"
        src.write_text("old content")
        time.sleep(0.05)
        self.status_file.write_text(json.dumps(self.status_data))

        result = read_status(self.status_file, source_paths={"md": src})
        assert result.is_fresh is True
        assert result.stale_sources == []

    def test_stale_when_source_newer(self):
        """Source file newer than status → stale."""
        time.sleep(0.05)
        src = Path(self.tmpdir) / "source.md"
        src.write_text("new content")

        result = read_status(self.status_file, source_paths={"md": src})
        assert result.is_fresh is False
        assert "md" in result.stale_sources

    def test_missing_source_not_stale(self):
        """Non-existent source files don't trigger staleness."""
        missing = Path(self.tmpdir) / "does-not-exist.yaml"
        result = read_status(self.status_file, source_paths={"meta": missing})
        assert result.is_fresh is True


class TestStatusResult:
    """Test StatusResult wrapper properties."""

    def test_has_issues_stale_fail(self):
        """Stale failures are not authoritative."""
        r = StatusResult(data={"overall": {"status": "fail"}}, is_fresh=False, stale_sources=["md"])
        assert r.has_issues is False


class TestGetSourcePaths:
    """Test get_source_paths() path resolution."""

    def setup_method(self):
        self.tmpdir = tempfile.mkdtemp()
        self.track_dir = Path(self.tmpdir) / "curriculum" / "l2-uk-en" / "a1"
        self.track_dir.mkdir(parents=True)
        (self.track_dir / "meta").mkdir()
        (self.track_dir / "activities").mkdir()
        (self.track_dir / "vocabulary").mkdir()
        plans_dir = self.track_dir.parent / "plans" / "a1"
        plans_dir.mkdir(parents=True)

    def teardown_method(self):
        shutil.rmtree(self.tmpdir)

    def test_resolves_bare_slug(self):
        md = self.track_dir / "test-module.md"
        md.write_text("content")
        paths = get_source_paths(self.track_dir, "test-module")
        assert paths["md"] == md

    def test_resolves_numeric_prefix(self):
        md = self.track_dir / "05-test-module.md"
        md.write_text("content")
        paths = get_source_paths(self.track_dir, "test-module")
        assert paths["md"] == md

    def test_plan_path_correct(self):
        paths = get_source_paths(self.track_dir, "test-module")
        expected = self.track_dir.parent / "plans" / "a1" / "test-module.yaml"
        assert paths["plan"] == expected
