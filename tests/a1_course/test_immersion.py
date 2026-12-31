import re
from pathlib import Path

import pytest

from scripts.a1_course import check, course
from scripts.a1_course.immersion import immersion_line, immersion_step, immersion_steps, word_counts
from tests.a1_course.test_check import island
from tests.a1_course.test_teaching import page_at


def test_vocabulary_steps_use_the_table_named_in_the_outline() -> None:
    """Defect class: the outline loses its table or bilingual plan links, or a lesson gets the wrong vocabulary step."""
    text = (course.COURSE / "outline.md").read_text(encoding="utf-8")
    assert re.search(r"\[[^]]+\]\(immersion\.tsv\)", text)
    assert re.search(r"\[[^]]+\]\(immersion-plan\.en\.md\)", text)
    assert re.search(r"\[[^]]+\]\(immersion-plan\.uk\.md\)", text)
    en_plan = (course.COURSE / "immersion-plan.en.md").read_text(encoding="utf-8")
    uk_plan = (course.COURSE / "immersion-plan.uk.md").read_text(encoding="utf-8")
    assert "(immersion-plan.uk.md)" in en_plan
    assert "(immersion-plan.en.md)" in uk_plan
    steps = immersion_steps()
    words = course.tables().table("words.tsv")
    for step in steps:
        assert step.words_met == sum(row["lesson"] < step.first_lesson for row in words)
        if step.first_lesson > 10:
            assert immersion_step(step.first_lesson, step.words_met - 1).first_lesson < step.first_lesson
    for lesson in range(10, 115):
        number_met = sum(row["lesson"] < lesson for row in words)
        step = immersion_step(lesson, number_met)
        assert step.first_lesson <= lesson <= step.last_lesson


def test_immersion_steps_match_approved_limits_and_never_climb_to_100(tmp_path: Path) -> None:
    """Defect class: a step lowers, delays, drops, adds an upper cap, ignores reviews, climbs to 100%, or accepts a stale header."""
    # Only the project owner may lower a range, delay a step or drop a step (approved 2026-12-30).
    approved_steps = [
        (10, 11, 47),
        (12, 17, 57),
        (18, 26, 63),
        (27, 114, 58),
    ]
    approved_reviews = {17, 26, 36, 46, 55, 64, 74, 83, 93, 100, 107, 111, 114}
    steps = immersion_steps()
    assert len(steps) == len(approved_steps)
    for step, (first, last, low) in zip(steps, approved_steps, strict=True):
        assert step.first_lesson == first and step.last_lesson == last
        assert step.minimum == low
        assert step.review_minimum == 75
        assert step.minimum < 100 and step.review_minimum < 100
        assert not hasattr(step, "maximum")

    tables = course.tables()
    words = tables.table("words.tsv")
    lessons = {row["lesson"]: row["kind"] for row in tables.table("lessons.tsv")}
    seen_reviews: set[int] = set()
    for number in range(10, 115):
        kind = lessons[number]
        step = immersion_step(number, sum(row["lesson"] < number for row in words))
        limit = step.limit(kind)
        assert limit < 100
        if kind == "review":
            seen_reviews.add(number)
            assert limit == 75
        else:
            expected = next(low for first, last, low in approved_steps if first <= number <= last)
            assert limit == expected
    assert seen_reviews == approved_reviews

    with pytest.raises(ValueError, match="Unknown lesson kind"):
        steps[0].limit("workshop")

    # A stale 6-column table with the old `maximum` header must fail closed rather than read maximum as review_minimum.
    stale = tmp_path / "immersion.tsv"
    stale.write_text(
        "first_lesson\tlast_lesson\twords_met_before\tminimum\tmaximum\tguidance\n"
        "10\t12\t80\t25\t40\told\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unexpected header"):
        immersion_steps(tmp_path)


def test_share_counts_words_visible_before_the_answer(tmp_path: Path) -> None:
    """Defect class: hidden feedback, credits or addresses inflate the count, or exercise options are missed."""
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
            '<div data-activity="feedback">More feedback</div></div><template>after answer</template>',
        )
    )
    assert word_counts(page_at(tmp_path, 10, body)) == (4, 4)


def test_immersion_command_prints_curve_with_review_limit_and_no_upper_cap(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: the curve omits a lesson, uses the lesson limit for a review, flags a high share, or turns a low share into a fault."""
    (tmp_path / "index.html").touch()
    # Lesson 17 (review) at 60% Ukrainian is above step 2's lesson limit (57%) but below the review limit (75%).
    # Lesson 18 at 100% Ukrainian must emit no note because there is no upper limit.
    # Lesson 26 (review) at 80% Ukrainian meets the 75% review limit with no note.
    cases = [
        (9, "English"),
        (10, "English"),
        (17, "ми я ви тут там дім one two three four"),
        (18, "ми"),
        (26, "ми я ви тут там дім сад кіт one two"),
    ]
    for number, content in cases:
        path = tmp_path / f"a1/lesson-{number:02d}/index.html"
        path.parent.mkdir(parents=True)
        path.write_text(f"<main><p>{content}</p></main>", encoding="utf-8")
    assert check.main(["--immersion", "--dist", str(tmp_path), "--data", str(tmp_path)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 5

    l9, l10, l17, l18, l26 = lines
    assert l9.startswith("lesson 9:") and "0 Ukrainian, 1 English" in l9 and "NOTE" not in l9

    assert l10.startswith("lesson 10:") and "0 Ukrainian, 1 English" in l10
    assert "step 10–11 (at least 47%)" in l10 and "NOTE: below the lower limit" in l10 and "record why" in l10

    assert l17.startswith("lesson 17:") and "60.0% Ukrainian words" in l17
    assert "step 12–17, review (at least 75%)" in l17 and "NOTE: below the lower limit" in l17

    assert l18.startswith("lesson 18:") and "100.0% Ukrainian words" in l18
    assert "step 18–26 (at least 63%)" in l18 and "NOTE" not in l18 and "above" not in l18

    assert l26.startswith("lesson 26:") and "80.0% Ukrainian words" in l26
    assert "step 18–26, review (at least 75%)" in l26 and "NOTE" not in l26

    # Direct immersion_line calls also read review kind from lessons.tsv when kind is omitted.
    words = course.tables().table("words.tsv")
    direct = immersion_line(page_at(tmp_path, 17, "<p>ми я ви тут там дім one two three four</p>"), words)
    assert "step 12–17, review (at least 75%)" in direct and "NOTE: below the lower limit" in direct
