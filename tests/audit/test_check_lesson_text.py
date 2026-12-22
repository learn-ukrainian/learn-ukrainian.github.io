"""The pre-review text check: certain mistakes block, suspicions warn, untouched lines stay quiet (#14258)."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.audit import check_lesson_text as check
from scripts.audit import check_no_internal_ids

ENTRY = Path("/repo/site/src/data/bio/entries/someone/entry.json")
DRAFT = Path("/repo/plans/history-drafts/someone/draft.md")
PLAN = Path("/repo/curriculum/l2-uk-en/plans/bio/someone.yaml")


@pytest.mark.parametrize(
    ("line", "problem", "repair"),
    [
        ("Гельсінських угод 1975 pоку", "Latin letters inside «pоку»", "року"),
        ("Прислів'я Аlіа", "Cyrillic letters inside «Аlіа»", "Alia"),
        ("Людовик V\u0406", "Cyrillic letters inside", "VI"),
        ("«Бои\u0306ко»", "«й» is stored as two characters", "single letter й"),
        ("за лю\u00adдину", "U+00AD", "check the word"),
        ("Джерело: 68ba0555_c0442", "68ba0555_c0442", "remove it"),
    ],
)
def test_mistakes_that_blocked_real_reviews_are_errors(line: str, problem: str, repair: str) -> None:
    """Fails when a certain mistake a reviewer had to find is missed or loses its repair."""
    [finding] = check.scan_text(line, DRAFT)
    assert finding.level == "error"
    assert problem in finding.problem
    assert repair in finding.repair


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ("Їй каже: «Можеш бути вояком!» А на запитання відповідає.", "no full stop"),
        ("Йоа- сафа і під- писанням", "looks cut"),
        ("слово вра\u0301зли\u0301вість", "two stress marks"),
        ("журнал «НейроNEWS», 2018", "mixes Latin and Cyrillic"),
        ("том\u00a01", "non-breaking space"),
        ("його арест", "possible Russianism"),
        ("За ВЕСУМ обидва слова правильні", "tool name"),
        ("PULS — «родич» і «приятель».", "tool name"),
        ("у виданні дослівно «[Z\u0406]», тобто 17", "Cyrillic letters inside"),
    ],
)
def test_suspicions_warn_and_never_block(line: str, problem: str) -> None:
    """Fails when a suspicion is missed, or is raised to an error that would block an author."""
    findings = check.scan_text(line, DRAFT)
    assert {f.level for f in findings} == {"warning"}
    assert any(problem in f.problem for f in findings)


@pytest.mark.parametrize(
    "line",
    [
        "Їй каже: «Можеш бути вояком!». А на запитання відповідає.",
        "Леонід Махновець 1989 «Де є друзі наші?» Ольга відповідає.",
        "X-променів, B1-помилки, XIX століття, одно- та двоскладові слова",
        "[посилання](https://example.org/cтаття) і `cлово`",
        "му\u0301зика",
    ],
)
def test_correct_text_is_not_reported(line: str) -> None:
    """Fails when a rule grows a false alarm on text that reviewers accepted."""
    assert check.scan_text(line, DRAFT) == []


def test_plan_may_name_source_identifiers() -> None:
    """Fails when working notes of a plan are blocked as if a learner read them."""
    assert check.scan_text("chunk 484d0ffb_c0578, за VESUM", PLAN) == []


def test_json_escapes_and_tags_do_not_hide_or_invent_mistakes() -> None:
    """Fails when an escape such as \\n is read as a Latin letter glued to a Ukrainian word."""
    line = r'"html": "<p class=\"a\">Перше\nДруге</p>\n<p>Гукав: «Василю, здоров!»</p>",'
    [finding] = check.scan_text(line, ENTRY)
    assert "no full stop" in finding.problem


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=repo, check=True, timeout=30
    )


def test_only_new_and_changed_lines_are_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Fails when accepted lines are reported, or a changed line or a new uncommitted draft is skipped."""
    monkeypatch.setattr(check, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(check_no_internal_ids, "PROJECT_ROOT", tmp_path)
    page = tmp_path / "site/src/content/docs/b1/page.mdx"
    page.parent.mkdir(parents=True)
    page.write_text("cтаре\nдруге\nтретє\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "accepted")

    page.write_text("cтаре\nдруге\nтретє, його арест\n", encoding="utf-8")
    assert check.main(["--changed-vs-base", "main"]) == 0
    out = capsys.readouterr().out
    assert "page.mdx:3: warning: possible Russianism" in out
    assert "page.mdx:1" not in out

    draft = tmp_path / "plans/history-drafts/new/draft.md"
    draft.parent.mkdir(parents=True)
    draft.write_text("\nнoве\n", encoding="utf-8")
    assert check.main(["--changed-vs-base", "main"]) == 1
    assert "plans/history-drafts/new/draft.md:2: error: Latin letters inside «нoве»" in capsys.readouterr().out

    draft.unlink()
    (draft.parent / "fact-check.md").write_text("S001: chunk 6cadb199_c0192, за ВЕСУМ\n", encoding="utf-8")
    assert check.main(["--changed-vs-base", "main"]) == 0, "working papers beside a draft are not learner text"


@pytest.mark.parametrize("setting", ["diff.noprefix=true", "diff.mnemonicPrefix=true", "diff.interHunkContext=9"])
def test_diff_settings_and_plus_signs_do_not_hide_changed_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, setting: str
) -> None:
    """Fails when a personal git setting or an added line that starts with ++ hides a change or adds old lines."""
    monkeypatch.setattr(check, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(check_no_internal_ids, "PROJECT_ROOT", tmp_path)
    page = tmp_path / "site/src/content/docs/b1/page.mdx"
    page.parent.mkdir(parents=True)
    page.write_text("один\n-- два\nтри\nчотири\nп'ять\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", *setting.split("="))
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "accepted")

    page.write_text("один\n++ примітка\nтри\nчотири\nшість\n", encoding="utf-8")
    assert check.changed_lines("main") == {"site/src/content/docs/b1/page.mdx": {2, 5}}


def test_unreadable_base_is_not_reported_as_clean(capsys: pytest.CaptureFixture[str]) -> None:
    """Fails when git cannot answer and the check still reports success."""
    assert check.main(["--changed-vs-base", "no-such-ref-14258"]) == 2
    assert "no-such-ref-14258" in capsys.readouterr().err
