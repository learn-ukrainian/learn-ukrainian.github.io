import json
import re
from pathlib import Path

import pytest

from scripts.a1_course import check, course
from scripts.a1_course.immersion import (
    immersion_line,
    immersion_step,
    immersion_step_for,
    immersion_steps,
    uses_legacy_immersion,
    word_counts,
)
from scripts.a1_course.page import read_page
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


@pytest.mark.parametrize(
    ("version", "expected_legacy"),
    [
        ("0.9", True),
        ("1.0", True),
        ("1.2", True),
        ("1.3", True),
        ("draft of 1.3", True),
        ("draft of 2.0", False),
        ("2.0", False),
        ("2.1", False),
        ("draft of 3.0", False),
    ],
)
def test_uses_legacy_immersion_selects_rules_by_edition_threshold(
    tmp_path: Path, version: str, expected_legacy: bool
) -> None:
    """Defect class: edition 2.0+ or draft of 2.0+ stays on legacy rules, or editions below 2.0 escape them."""
    idx = tmp_path / "site/page-versions/a1/lesson-01/index.json"
    idx.parent.mkdir(parents=True)
    idx.write_text(
        json.dumps({
            "schema": "page-versions.v1",
            "page": "a1/lesson-01",
            "selected": {"version": version, "date": "2026-12-31", "change": "Test.", "sha256": "a" * 64},
            "kept": [],
        }),
        encoding="utf-8",
    )
    errors: list[str] = []
    assert uses_legacy_immersion(1, root=tmp_path, errors=errors) is expected_legacy
    assert errors == []
    assert uses_legacy_immersion(1, edition=version, errors=errors) is expected_legacy
    assert errors == []
    # Lessons 11+ never use legacy rules and never require an edition file.
    assert uses_legacy_immersion(11, root=tmp_path, errors=errors) is False
    assert errors == []


@pytest.mark.parametrize(
    "case", ["missing", "invalid-json", "wrong-schema", "wrong-page", "bad-version", "huge-version", "symlink"]
)
def test_uses_legacy_immersion_fails_closed_on_unreadable_edition_record(tmp_path: Path, case: str) -> None:
    """Defect class: a missing, broken, wrong-page or linked edition file silently grants new rules."""
    idx = tmp_path / "site/page-versions/a1/lesson-01/index.json"
    if case != "missing":
        idx.parent.mkdir(parents=True)
    if case == "invalid-json":
        idx.write_text("{broken", encoding="utf-8")
    elif case == "wrong-schema":
        idx.write_text(
            json.dumps({"schema": "other.v1", "page": "a1/lesson-01", "selected": {"version": "2.0"}, "kept": []}),
            encoding="utf-8",
        )
    elif case == "wrong-page":
        idx.write_text(
            json.dumps({"schema": "page-versions.v1", "page": "a1/lesson-10", "selected": {"version": "2.0"}, "kept": []}),
            encoding="utf-8",
        )
    elif case == "bad-version":
        idx.write_text(
            json.dumps({"schema": "page-versions.v1", "page": "a1/lesson-01", "selected": {"version": "2.0-beta"}, "kept": []}),
            encoding="utf-8",
        )
    elif case == "huge-version":
        idx.write_text(
            json.dumps({"schema": "page-versions.v1", "page": "a1/lesson-01", "selected": {"version": "9" * 5000 + ".0"}, "kept": []}),
            encoding="utf-8",
        )
    elif case == "symlink":
        target = tmp_path / "other.json"
        target.write_text(
            json.dumps({"schema": "page-versions.v1", "page": "a1/lesson-01", "selected": {"version": "2.0"}, "kept": []}),
            encoding="utf-8",
        )
        idx.symlink_to(target)

    errors: list[str] = []
    assert uses_legacy_immersion(1, root=tmp_path, errors=errors) is True
    assert len(errors) == 1 and "could not read" in errors[0]


def test_immersion_step_fails_closed_below_first_row_and_adopts_future_1_to_9_rows(tmp_path: Path) -> None:
    """Defect class: lessons 1–9 silently get step 10–11, or ignore rows for lessons 1–9 once added to immersion.tsv."""
    assert immersion_step_for(1, 0) is None
    assert immersion_step_for(9, 80) is None
    with pytest.raises(ValueError, match="no step for lesson 1"):
        immersion_step(1, 0)
    assert immersion_step(10, 80).first_lesson == 10

    # When immersion.tsv adds a row covering lessons 1–9, both immersion_step_for and immersion_line use it for edition 2.0+.
    for name in ("lessons.tsv", "immersion.tsv"):
        (tmp_path / name).write_bytes((course.COURSE / name).read_bytes())
    tsv = (tmp_path / "immersion.tsv").read_text(encoding="utf-8").splitlines()
    row_1_9 = "1\t9\t0\t20\t35\tUse Ukrainian for greetings."
    (tmp_path / "immersion.tsv").write_text("\n".join([*tsv[:3], row_1_9, *tsv[3:]]) + "\n", encoding="utf-8")

    step = immersion_step_for(1, 0, tmp_path)
    assert step is not None and step.first_lesson == 1 and step.minimum == 20

    words = course.tables().table("words.tsv")
    html = tmp_path / "lesson-01.html"
    html.write_text("<main><p>ми один два three four five six seven eight nine</p></main>", encoding="utf-8")
    line_new = immersion_line(read_page(html, 1, edition="draft of 2.0"), words, course=tmp_path)
    assert "step 1–9 (at least 20%)" in line_new
    line_old = immersion_line(read_page(html, 1, edition="1.2"), words, course=tmp_path)
    assert "step 1–9" not in line_old
