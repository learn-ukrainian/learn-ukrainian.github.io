import re
from pathlib import Path

import pytest

from scripts.a1_course import check, course
from scripts.a1_course.immersion import immersion_step, immersion_steps, word_counts
from tests.a1_course.test_check import island
from tests.a1_course.test_teaching import page_at


def test_vocabulary_steps_agree_with_the_outline() -> None:
    text = (course.COURSE / "outline.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+–\d+) \| from ([\d,]+) \| (\d+(?:–\d+)?) % \| (.+) \|$", text, re.M)
    steps = immersion_steps()
    assert rows == [(step.lessons, f"{step.words_met:,}", step.share.rstrip("%"), step.guidance) for step in steps]
    words = course.tables().table("words.tsv")
    for step in steps:
        assert step.words_met == sum(row["lesson"] < step.first_lesson for row in words)
        if step.first_lesson > 10:
            assert immersion_step(step.first_lesson, step.words_met - 1).first_lesson < step.first_lesson
    for lesson in range(10, 115):
        number_met = sum(row["lesson"] < lesson for row in words)
        step = immersion_step(lesson, number_met)
        assert step.first_lesson <= lesson <= step.last_lesson


def test_immersion_steps_cannot_be_delayed_dropped_or_lowered() -> None:
    approved = [(10, 45, 60), (18, 55, 70), (27, 65, 80), (47, 75, 90), (65, 85, 95), (84, 100, 100)]
    for step, (first, low, high) in zip(immersion_steps(), approved, strict=True):
        assert step.first_lesson <= first
        assert step.minimum >= low and step.maximum >= high
        assert step.minimum <= step.maximum <= 100


def test_share_counts_words_visible_before_the_answer(tmp_path: Path) -> None:
    # Four Cyrillic words and four Latin ones including a word split by inline formatting.
    body = (
        "<p>Jáne, ма́<b>ма</b>, ім’я. https://example.com/Latin /a1/lesson-10/</p>"
        '<figure><img alt="picture description"><figcaption>Picture description</figcaption></figure>'
        "<footer>Audio and image credits</footer><p hidden>Hidden words</p>"
        + island(
            "Quiz",
            {"why": "English feedback comes later", "answer": "ма́ма"},
            '<div data-activity="quiz"><p>Choose here</p><button>ми</button><button>я</button>'
            '<small><a href="/source">Image credit</a></small><div class="_clipCredit_example_1">Audio credit</div>'
            "</div><template>after answer</template>",
        )
    )
    assert word_counts(page_at(tmp_path, 10, body)) == (4, 4)


def test_immersion_command_prints_curve_and_advisory_for_built_lessons(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "index.html").touch()
    for number, content in [(9, "English"), (10, "English"), (18, "ми")]:
        path = tmp_path / f"a1/lesson-{number:02d}/index.html"
        path.parent.mkdir(parents=True)
        path.write_text(f"<main><p>{content}</p></main>", encoding="utf-8")
    assert check.main(["--immersion", "--dist", str(tmp_path), "--data", str(tmp_path)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    early, *lines = lines
    assert early.startswith("lesson 9:") and "0 Ukrainian, 1 English" in early
    assert "NOTE" not in early
    for line, step, share, outside in zip(
        lines, ["10–17", "18–26"], ["45–60%", "55–70%"], ["below", "above"], strict=True
    ):
        assert step in line and share in line and outside in line
        assert "NOTE" in line and "record why" in line
    assert "0 Ukrainian, 1 English" in lines[0]
    assert "1 Ukrainian, 0 English" in lines[1]
