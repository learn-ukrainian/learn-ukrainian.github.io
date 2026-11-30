"""Tests for scripts/tools/upgrade_activity_hints.py — hint classification and YAML parsing."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

# Add scripts/ to path
scripts_dir = str(Path(__file__).resolve().parent.parent / "scripts")
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)

from tools import upgrade_activity_hints
from tools.upgrade_activity_hints import (
    parse_agy_response,
)

# --- is_hint_vague ---


# --- count_vague_hints ---


# --- parse_agy_response ---


class TestParseAgyResponse:
    def test_plain_yaml(self):
        response = """\
- type: quiz
  focus: "Що ми чуємо? (звуки | літери)"
  items: 6
- type: match-up
  focus: "Match pairs"
  pairs:
  - "привіт ↔ hello"
"""
        result = parse_agy_response(response)
        assert result is not None
        assert len(result) == 2
        assert result[0]["type"] == "quiz"
        assert result[1]["type"] == "match-up"

    def test_fenced_yaml(self):
        response = """\
```yaml
- type: fill-in
  focus: "Я {люблю|подобається} читати."
  items: 4
```
"""
        result = parse_agy_response(response)
        assert result is not None
        assert len(result) == 1
        assert result[0]["type"] == "fill-in"

    def test_not_a_list(self):
        response = "type: quiz\nfocus: test\n"
        result = parse_agy_response(response)
        assert result is None

    def test_missing_required_fields(self):
        response = "- items: 6\n  something: else\n"
        result = parse_agy_response(response)
        assert result is None


# --- build_agy_prompt ---


def test_core_a1_refused(tmp_path: Path, capsys) -> None:
    """Defect class: a legacy tool reads obsolete core A1 input."""
    from scripts.build.v7_build import core_a1_refusal

    cli_cases = [
        (["a1", "sounds-letters-and-hello", "--dry-run"], "a1", "sounds-letters-and-hello"),
        (["a1", "--all", "--dry-run"], "a1", "all"),
        (["A1", "--all"], "A1", "all"),
        (["a1-v1", "--all"], "a1-v1", "all"),
        (["folk/../a1", "--all"], "folk/../a1", "all"),
        (["a2", "../a1/sounds-letters-and-hello", "--dry-run"], "a2", "../a1/sounds-letters-and-hello"),
    ]
    with patch.object(upgrade_activity_hints, "call_agy") as mock_agy:
        for argv, level, slug in cli_cases:
            rc = upgrade_activity_hints.main(argv)
            assert rc == 2
            captured = capsys.readouterr()
            assert captured.out == ""
            expected = core_a1_refusal(level, slug, tool="upgrade_activity_hints")
            assert expected is not None
            assert captured.err.strip() == expected

        with pytest.raises(ValueError, match="upgrade_activity_hints: refused"):
            upgrade_activity_hints.get_all_plan_paths("a1")

        a1_plan = tmp_path / "plans" / "a1" / "demo.yaml"
        a1_plan.parent.mkdir(parents=True)
        a1_plan.write_text("level: A1\nactivity_hints: [{type: quiz, focus: vague}]\n", encoding="utf-8")
        meta_a1 = tmp_path / "other.yaml"
        meta_a1.write_text("module: a1-001\nactivity_hints: [{type: quiz, focus: vague}]\n", encoding="utf-8")
        bundle_a1 = tmp_path / "bundle.yaml"
        bundle_a1.write_text(
            "modules:\n  - level: A1\nactivity_hints: [{type: quiz, focus: vague}]\n",
            encoding="utf-8",
        )

        for path in (a1_plan, meta_a1, bundle_a1):
            with pytest.raises(ValueError, match="upgrade_activity_hints: refused"):
                upgrade_activity_hints.upgrade_plan(path, dry_run=True)

        for bad_plan in (
            {"level": "A1", "activity_hints": [{"type": "quiz", "focus": "vague"}]},
            {"modules": [{"level": "A1"}], "activity_hints": [{"type": "quiz", "focus": "vague"}]},
        ):
            with pytest.raises(ValueError, match="upgrade_activity_hints: refused"):
                upgrade_activity_hints.build_agy_prompt(bad_plan, "level: A1\n")

        mock_agy.assert_not_called()

        a2_plan = tmp_path / "plans" / "a2" / "demo.yaml"
        a2_plan.parent.mkdir(parents=True)
        a2_plan.write_text("level: A2\nactivity_hints: [{type: quiz, focus: vague}]\n", encoding="utf-8")
        n, changes = upgrade_activity_hints.upgrade_plan(a2_plan, dry_run=True)
        assert n == 1
        assert len(changes) == 1
