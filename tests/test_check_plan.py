"""Tests for plan-type handling in check_plan."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.reads_content

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from audit.check_plan import _check_module_plan, check_plan, check_russicisms, main  # noqa: I001


REPO_ROOT = Path(__file__).resolve().parent.parent


def test_check_plan_accepts_module_level_plan(tmp_path: Path) -> None:
    plan_path = tmp_path / "module-plan.yaml"
    plan_path.write_text(
        """
module: test-001
slug: test-module
version: "1.0"
level: A2
sequence: 1
title: Test Module
word_target: 10
phase: A2.1
content_outline:
  - section: Intro
    words: 10
    points:
      - Simple module plan.
vocabulary_hints: []
""".lstrip(),
        "utf-8",
    )

    assert check_plan(plan_path) == []


def test_check_plan_accepts_b2_without_legacy_phase_or_vocabulary_hints(
    tmp_path: Path,
) -> None:
    plan_path = tmp_path / "b2-module-plan.yaml"
    plan_path.write_text(
        """
module: b2-001
slug: b2-module
version: "1.0"
level: B2
sequence: 1
title: B2 Module
word_target: 10
content_outline:
- section: Intro
  words: 10
  points:
  - Simple B2 module plan.
""".lstrip(),
        "utf-8",
    )

    assert check_plan(plan_path) == []


def test_check_plan_requires_phase_and_vocabulary_hints_outside_b2(
    tmp_path: Path,
) -> None:
    plan_path = tmp_path / "a2-module-plan.yaml"
    plan_path.write_text(
        """
module: a2-001
slug: a2-module
version: "1.0"
level: A2
sequence: 1
title: A2 Module
word_target: 10
content_outline:
- section: Intro
  words: 10
  points:
  - Simple A2 module plan.
""".lstrip(),
        "utf-8",
    )

    messages = [issue.message for issue in check_plan(plan_path)]
    assert "Missing required field: vocabulary_hints" in messages
    assert "Missing required field: phase" in messages


def test_russicism_check_allows_toy_samyi_phrase() -> None:
    issues = check_russicisms(
        {
            "title": "Добірка текстів про один і той самий інноваційний проект",
            "subtitle": "Той самий інноваційний проект у різних регістрах",
        }
    )

    assert not issues


def test_russicism_check_rejects_samyi_superlative() -> None:
    issues = check_russicisms({"title": "самий кращий варіант"})

    assert any(issue.check == "RUSSICISM" for issue in issues)


def test_check_plan_accepts_track_level_plan_ruth() -> None:
    plan_path = REPO_ROOT / "curriculum" / "l2-uk-en" / "plans" / "ruth.yaml"

    assert check_plan(plan_path) == []


def test_check_plan_clearly_rejects_unknown_schema(tmp_path: Path, capsys) -> None:
    plan_path = tmp_path / "unknown-plan.yaml"
    plan_path.write_text(
        """
title: Unknown Plan
notes: Missing expected markers.
""".lstrip(),
        "utf-8",
    )

    exit_code = main([str(plan_path)])
    output = capsys.readouterr().out

    assert exit_code == 1
    assert "Unknown plan schema" in output
    assert "notes, title" in output
    assert "phases" in output
    assert "module" in output


def test_core_a1_refused(tmp_path: Path, capsys) -> None:
    """Defect class: a legacy tool reads obsolete core A1 input."""
    from scripts.build.v7_build import core_a1_refusal

    for bad_level in ("a1", "A1", "a1-v1", "folk/../a1"):
        rc = main([bad_level])
        assert rc == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        expected = core_a1_refusal(bad_level, "all", tool="check_plan")
        assert expected is not None
        assert captured.err.strip() == expected

    a1_plan = tmp_path / "plans" / "a1" / "my-morning.yaml"
    a1_plan.parent.mkdir(parents=True)
    a1_plan.write_text("module: a1-001\nlevel: A1\ntitle: Demo\n", encoding="utf-8")
    a2_dir = tmp_path / "plans" / "a2"
    a2_dir.mkdir(parents=True)
    meta_a1 = tmp_path / "arbitrary.yaml"
    meta_a1.write_text("module: a1-002\nlevel: A1\ntitle: Demo\n", encoding="utf-8")
    multi_a1 = tmp_path / "bundle.yaml"
    multi_a1.write_text("modules:\n  - module: a1-003\n    level: A1\n", encoding="utf-8")

    for cli_target in (
        str(a1_plan),
        str(a2_dir / ".." / "a1" / "my-morning.yaml"),
        "curriculum/l2-uk-en/plans/a1/my-morning.yaml",
        str(meta_a1),
        str(multi_a1),
    ):
        rc = main([cli_target])
        assert rc == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        assert "check_plan: refused" in captured.err

    for path in (a1_plan, meta_a1, multi_a1):
        with pytest.raises(ValueError, match="check_plan: refused"):
            check_plan(path)
    with pytest.raises(ValueError, match="check_plan: refused"):
        _check_module_plan({"level": "A1", "module": "a1-001"})

    a2_plan = a2_dir / "aspect-concept.yaml"
    a2_plan.write_text(
        'module: a2-001\nslug: aspect-concept\nversion: "1.0"\nlevel: A2\nsequence: 1\n'
        "title: Aspect\nword_target: 10\nphase: A2.1\n"
        "content_outline:\n  - section: Intro\n    words: 10\n    points:\n      - Valid.\n"
        "vocabulary_hints: []\n",
        encoding="utf-8",
    )
    assert main([str(a2_plan)]) == 0
    assert "module-level plan validated" in capsys.readouterr().out
