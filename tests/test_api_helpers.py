"""
Tests for decomposed API helper modules.

Covers:
  1. review_parsing.py: score and verdict extraction
  2. curriculum_state.py: content lookup, pipeline detection, audit status, module order
  3. dashboard_helpers.py: scan_track_cached
"""

import json
import os
import time

import pytest

pytestmark = pytest.mark.reads_content

# ==================== review_parsing ====================


class TestExtractReviewScore:
    """extract_review_score parses various score formats."""

    def test_bold_overall_score(self):
        from scripts.project_api.review_parsing import extract_review_score

        text = "Some text\n**Overall Score:** 8.5/10\nMore text"
        assert extract_review_score(text) == 8.5

    def test_no_score_returns_none(self):
        from scripts.project_api.review_parsing import extract_review_score

        assert extract_review_score("No score here") is None


class TestExtractReviewVerdict:
    """extract_review_verdict parses PASS/FAIL."""

    def test_pass_verdict(self):
        from scripts.project_api.review_parsing import extract_review_verdict

        assert extract_review_verdict("**Status:** PASS") == "PASS"

    def test_no_verdict(self):
        from scripts.project_api.review_parsing import extract_review_verdict

        assert extract_review_verdict("No verdict here") is None


class TestExtractPlanVerdict:
    """extract_plan_verdict parses plan review verdicts."""

    def test_pass(self):
        from scripts.project_api.review_parsing import extract_plan_verdict

        assert extract_plan_verdict("**Verdict:** PASS") == "PASS"

    def test_no_verdict(self):
        from scripts.project_api.review_parsing import extract_plan_verdict

        assert extract_plan_verdict("no verdict") is None


# ==================== curriculum_state ====================


def test_content_index_preserves_lookup_precedence_and_naming_variants(tmp_path):
    """Bulk lookup must not select another file or lose numbered/glob matches."""
    from pathlib import Path

    from scripts.project_api.curriculum_state import build_content_file_index, find_content_file

    for name in (
        "01-direct.md", "direct.md", "02-numbered.md", "003-long-prefix.md",
        "4-5-nested-prefix.md", "unprefixed.md", "01-collision.md", "02-collision.md",
        "01-title # comment.md", "01-spaced .md", "UPPER.md", ".hidden.md", ".md",
        "not-markdown.mdx", "wrong-case.MD", "invalid:name.md",
    ):
        (tmp_path / name).write_text("content", encoding="utf-8")
    (tmp_path / "directory.md").mkdir()
    (tmp_path / "linked.md").symlink_to(tmp_path / "unprefixed.md")
    (tmp_path / "dangling.md").symlink_to(tmp_path / "absent")
    (tmp_path / "nested").mkdir()
    (tmp_path / "nested" / "child.md").write_text("nested", encoding="utf-8")

    expected_names = {
        "direct": "direct.md", "01-direct": "01-direct.md", "numbered": "02-numbered.md",
        "long-prefix": "003-long-prefix.md", "5-nested-prefix": "4-5-nested-prefix.md",
        "unprefixed": "unprefixed.md", "title": "01-title # comment.md",
        "spaced": "01-spaced .md", "UPPER": "UPPER.md", ".hidden": ".hidden.md",
        ".md": ".md", "directory": "directory.md", "linked": "linked.md",
        "dangling": "dangling.md", "nested/child": "child.md",
        "missing": None, "not-markdown": None, "wrong-case": None,
        "invalid:name": None, "../escape": None,
    }
    # glob order is the original tie-breaker, rather than numeric or lexical order.
    expected_names["collision"] = next(tmp_path.glob("*-collision.md")).name
    for track_dir in (tmp_path, Path(os.path.relpath(tmp_path))):
        index = build_content_file_index(track_dir)
        for slug, expected in expected_names.items():
            original = find_content_file(track_dir, slug)
            indexed = find_content_file(track_dir, slug, content_index=index)
            assert indexed == original, slug
            assert (indexed.name if indexed is not None else None) == expected, slug

    assert build_content_file_index(tmp_path / "missing-track") == {}


class TestDetectPipelineVersionHelpers:
    """detect_pipeline_version from curriculum_state."""

    def test_v5_from_state_json(self, tmp_path):
        from scripts.project_api.curriculum_state import detect_pipeline_version

        (tmp_path / "state.json").write_text('{"mode": "v5", "phases": {}}')
        assert detect_pipeline_version(tmp_path) == "v5"

    def test_v3_from_state_v3(self, tmp_path):
        from scripts.project_api.curriculum_state import detect_pipeline_version

        (tmp_path / "state-v3.json").write_text('{"phases": {}}')
        assert detect_pipeline_version(tmp_path) == "v3"

    def test_unbuilt_empty_dir(self, tmp_path):
        from scripts.project_api.curriculum_state import detect_pipeline_version

        assert detect_pipeline_version(tmp_path) == "unbuilt"

    def test_invalid_json_returns_unbuilt(self, tmp_path):
        from scripts.project_api.curriculum_state import detect_pipeline_version

        (tmp_path / "state.json").write_text("not json{{{")
        assert detect_pipeline_version(tmp_path) == "unbuilt"


class TestGetAuditStatus:
    """get_audit_status reads status JSON files."""

    def test_not_run(self, tmp_path):
        from scripts.project_api.curriculum_state import get_audit_status

        result = get_audit_status(tmp_path, "missing-slug")
        assert result["status"] == "not_run"
        assert result["word_count"] == 0

    def test_pass_status(self, tmp_path):
        from scripts.project_api.curriculum_state import get_audit_status

        (tmp_path / "status").mkdir()
        data = {
            "overall": {"status": "pass"},
            "gates": {"lesson": {"status": "pass", "message": "1200 / 1500 words"}},
        }
        (tmp_path / "status" / "test.json").write_text(json.dumps(data))
        result = get_audit_status(tmp_path, "test")
        assert result["status"] == "pass"
        assert result["word_count"] == 1200
        assert result["word_target"] == 1500

    def test_fail_status_with_blocking(self, tmp_path):
        from scripts.project_api.curriculum_state import get_audit_status

        (tmp_path / "status").mkdir()
        data = {
            "overall": {"status": "fail"},
            "gates": {
                "lesson": {"status": "fail", "message": "800 / 1200 words"},
                "activities": {"status": "fail", "message": "too few"},
            },
        }
        (tmp_path / "status" / "test.json").write_text(json.dumps(data))
        result = get_audit_status(tmp_path, "test")
        assert result["status"] == "fail"
        assert len(result["blocking_issues"]) == 2

    def test_invalid_json(self, tmp_path):
        from scripts.project_api.curriculum_state import get_audit_status

        (tmp_path / "status").mkdir()
        (tmp_path / "status" / "test.json").write_text("broken json{{{")
        result = get_audit_status(tmp_path, "test")
        assert result["status"] == "error"


# ==================== dashboard_helpers ====================


class TestScanTrackCached:
    """scan_track_cached returns cached results within TTL."""

    def test_cache_returns_same_result(self, tmp_path):
        from lu_machinery.api.monitor_context import fixture_context

        from scripts.project_api.dashboard_helpers import _track_cache, _track_cache_key, scan_track_cached

        ctx = fixture_context(tmp_path)
        # Pre-populate cache under the ctx-scoped key the lookup uses (#7494)
        cached_data = {"track_id": "test", "modules": []}
        _track_cache[_track_cache_key("test_track", ctx)] = (time.time(), cached_data)
        result = scan_track_cached("test_track", "test_path", [], ctx=ctx)
        assert result == cached_data


class TestLoadCurriculum:
    """load_curriculum parses YAML safely with mtime caching and error handling."""

    def test_load_valid_curriculum(self, tmp_path):
        from scripts.project_api.curriculum_state import load_curriculum

        yaml_file = tmp_path / "curriculum.yaml"
        yaml_file.write_text("levels:\n  a1:\n    modules:\n      - demo\n", encoding="utf-8")
        data = load_curriculum(curriculum_yaml=yaml_file)
        assert "levels" in data
        assert data["levels"]["a1"]["modules"] == ["demo"]

    def test_load_corrupted_yaml_returns_empty(self, tmp_path):
        from scripts.project_api.curriculum_state import load_curriculum

        yaml_file = tmp_path / "curriculum.yaml"
        yaml_file.write_text("broken: [unclosed list", encoding="utf-8")
        data = load_curriculum(curriculum_yaml=yaml_file)
        assert data == {}
