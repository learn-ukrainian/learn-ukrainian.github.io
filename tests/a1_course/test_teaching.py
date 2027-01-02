"""Lesson checks must follow the teaching plan even when the page itself omits the material."""

from pathlib import Path

import pytest

from scripts.a1_course import course, text, ukrainian
from scripts.a1_course.page import Page, plain, read_page
from tests.a1_course.test_check import ALL_LETTERS, PARTS, TABLE, entry, fact, facts, island, run, said
from tests.a1_course.test_check import lesson as built_lesson
from tests.test_stress import sentence_stress_db  # noqa: F401  (a fixture)


def lesson(number: int) -> dict:
    return course.tables().table("lessons.tsv")[number - 1]


def test_course_never_silently_drops_a_kind_or_a_closed_set_member() -> None:
    data = course.tables()
    rows = data.table("lessons.tsv")
    words = data.table("words.tsv")
    plans = [course.teaching(row) for row in rows]
    assert len(plans) == 114
    assert sum(bool({"letters", "handwriting"} & plan.keys()) for plan in plans) == 7
    assert sum("review" in plan for plan in plans) == 14
    assert sum("closed set" in plan for plan in plans) == 7
    for row, plan in zip(rows, plans, strict=True):
        if "closed set" in plan:
            known = {w["word"] for w in words if w["lesson"] <= row["lesson"]}
            assert set(plan["closed set"].split(", ")) <= known
    for bad in ("", "grammer: number", "grammar", "grammar: a; grammar: b", "review", "closed set"):
        with pytest.raises(ValueError):
            course.teaching({**lesson(29), "teaches": bad})


def test_teacher_gets_only_applicable_questions_and_the_whole_review_unit() -> None:
    rows = course.tables().table("lessons.tsv")
    meal = course.teacher_questions(lesson(29), rows)
    photo = course.teacher_questions(lesson(26), rows)
    assert "accusative" in meal and "reply" in meal and "italics" not in meal
    assert "vocative" in photo and rows[17]["title"] in photo and "accusative" not in photo
    assert "italics" in course.teacher_questions(lesson(8), rows)
    # “вода́” of lesson 27 stands with its meaning in the alphabet of lesson 1: no fault there, but one in lesson 29.
    assert "shown with its meaning" in course.teacher_questions(lesson(1), rows)
    assert "shown with its meaning" not in meal
    assert lesson(50)["closed_set"] in course.teacher_questions(lesson(50), rows)


def test_a_known_phrase_of_one_lesson_cannot_make_the_plans_of_its_neighbours_stale() -> None:
    def plans(phrases: str) -> dict[int, str]:
        rows = [{**row, "teaches": "review; conversation" + phrases} if row["lesson"] == 9 else row
                for row in course.tables().table("lessons.tsv")]  # fmt: skip
        return {row["lesson"]: course.teacher_questions(row, rows) for row in rows[:10]}

    before, after = plans(""), plans("; known phrases: Ось, Ду́же приє́мно!")
    assert "Ось, Ду́же приє́мно!" in after.pop(9) and "Ось" not in before.pop(9)
    assert after == before


def page_at(tmp_path: Path, number: int, body: str) -> Page:
    path = tmp_path / "lesson.html"
    path.write_text(f"<main><h1>Title</h1>{body}</main>", encoding="utf-8")
    return read_page(path, number)


@pytest.mark.parametrize(
    ("unit", "low", "high"), [(3, 15, 40), (4, 40, 70), (9, 70, 100), (10, 100, 150), (14, 150, 200)]
)
def test_passage_limits_ignore_glosses_headings_and_exercises(tmp_path: Path, unit: int, low: int, high: int) -> None:
    def faults(n: int) -> list:
        body = f'<section id="main-text"><h2>Read / Ми</h2><p>{"я " * n} gloss</p></section><p>Ми</p>'
        return text.unit_faults(page_at(tmp_path, 10, body), unit)

    assert faults(low - 1) and faults(high + 1)
    assert not faults(low) and not faults(high)
    assert text.unit_faults(page_at(tmp_path, 10, "<p>text</p>"), unit)


def test_the_reader_judges_heading_and_instruction_language_in_new_editions(tmp_path: Path) -> None:
    passage = f'<p id="main-text">{"ми " * 70}</p>'
    for unit, text_to_read in [(4, "<h2>Only English</h2>"), (7, island("Quiz", {"instruction": "Choose one."}))]:
        assert not text.unit_faults(page_at(tmp_path, 29, passage + text_to_read), unit)


def test_a_new_lesson_can_use_the_ukrainian_title_on_the_page(tmp_path: Path) -> None:
    """Defect class: the outline's English title prevents a new lesson from using a Ukrainian title."""
    preview = tmp_path / "lesson-11.html"
    preview.write_text(
        f'<main><p>Lesson 11</p><h1>Звідки ти?</h1><p id="main-text">{"ми " * 15}</p></main>',
        encoding="utf-8",
    )
    assert not course.course_faults(read_page(preview, 11), lesson(11), [], [])


def test_review_accepts_only_the_words_of_earlier_phrases_named_in_its_plan(tmp_path: Path) -> None:
    """Defect class: the check refuses phrases already taught whole or lets other later words through."""
    page = page_at(tmp_path, 9, "<p>Як вас зва́ти? Ду́же приє́мно! Ось.</p>")
    receipt = facts(page.path)
    receipt["words"]["вас"]["lemmas"] = ["ви"]
    table = course.tables().table("words.tsv")
    without = {"lesson": 9, "kind": "review", "closed_set": "", "teaches": "review; conversation"}
    row = {**without, "teaches": "review; conversation; known phrases: Як вас зва́ти?, Ду́же приє́мно!, Ось"}
    assert not ukrainian.ukrainian_faults(page, receipt, row, table)
    faults = ukrainian.ukrainian_faults(page, receipt, without, table)
    assert len(faults) == 3
    assert all(any(word in fault.reason for fault in faults) for word in ("вас", "приємно", "ось"))

    page = page_at(tmp_path, 9, "<p>Ви.</p>")
    assert ukrainian.ukrainian_faults(page, facts(page.path), row, table)


def test_future_gloss_and_review_day_additions_do_not_count_as_known(tmp_path: Path) -> None:
    table = course.tables().table("words.tsv")
    word = next(w for w in table if w["lesson"] == 30)
    for n in (26, 29):
        page = page_at(tmp_path, n, f"<li><button>{word['stressed']}</button> gloss</li>")
        row = {**word, "lesson": 26 if n == 26 else 30}
        found = ukrainian.ukrainian_faults(page, facts(page.path), lesson(n), [row])
        assert any(plain(word["word"]) in fault.reason for fault in found)
        unlisted = ukrainian.ukrainian_faults(page, facts(page.path), lesson(n), [])
        assert any("not in the word table" in fault.reason for fault in unlisted)


def test_closed_set_needs_each_answer_written_and_heard_even_if_already_known(tmp_path: Path) -> None:
    row = lesson(13)
    members = course.teaching(row)["closed set"].split(", ")
    table = [w for w in course.tables().table("words.tsv") if w["word"] in members]
    items = [{"answers": [w["stressed"]], "sound": {"url": "/audio/x.mp3", "text": w["stressed"]}} for w in table]

    def missing() -> list:
        page = page_at(tmp_path, 13, "<h2>Exercise 1</h2>" + island("TypeWords", {"items": items}))
        return [f for f in ukrainian.ukrainian_faults(page, facts(page.path), row, table) if f.place == "closed set"]

    assert not missing()
    items[0]["sound"] = {}
    assert any("ear" in f.reason for f in missing())
    items.pop(0)
    assert any("writ" in f.reason for f in missing())


def test_exercise_instructions_cannot_pad_a_short_dialogue(tmp_path: Path) -> None:
    def faults(n: int) -> list:
        talk = island("DialogueBox", {"exchanges": [{"text": "ми " * n, "translationEn": "one"}]}, "ми")
        body = f'<div id="main-text"><h2>Read</h2><p>м<b>и</b></p><div data-exercise="1"><h3>Exercise 1</h3><p class="task">ми</p>{talk}</div></div>'
        return text.unit_faults(page_at(tmp_path, 26, body), 3)

    assert not faults(14)
    assert faults(13)


def test_command_checks_unit_even_without_dictionary_receipts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An incomplete preview must report length faults alongside missing receipts."""
    from scripts.a1_course import check

    folder = tmp_path / "preview/a1-lesson-29"
    folder.mkdir(parents=True)
    (tmp_path / "index.html").write_text("")
    (folder / "index.html").write_text(
        "<main><p>Lesson 29</p><h1>What are we eating?</h1><p id='main-text'>ми</p></main>"
    )
    assert check.main(["29", "--dist", str(tmp_path), "--data", str(tmp_path), "--receipt-dir", str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert "needs at least 40" in output and "receipt" in output and "% Ukrainian words" in output


def test_english_directions_glossary_labels_and_credits_are_not_lesson_headings(tmp_path: Path) -> None:
    body = (
        f'<section id="main-text"><h2>Read / Ми</h2><p>{"ми " * 40}</p></section>'
        '<section><h2>Practice / Ми</h2><h3>Exercise 1. Answer</h3><p class="task">Choose one.</p></section>'
        '<section id="words"><h2>Words / Ми</h2><h3>Words to use</h3></section>'
        "<footer><h2>Credits</h2></footer>"
    )
    assert not text.unit_faults(page_at(tmp_path, 10, body), 4)
    bad = body.replace("Read / Ми", "Read")
    assert len(text.unit_faults(page_at(tmp_path, 10, bad), 4)) == 1


@pytest.mark.parametrize(
    ("sentences", "reason"),
    [
        ("У мене́ кіт.", "in “у мене” the stress of “мене́” is wrong: ме́не"),
        ("Мене́ зва́ти кіт. У мене кіт.", "“у мене” needs a stress mark, and the lesson never prints ме́не"),
        ("У ме́не кіт. У мене кіт. Мене́ зва́ти кіт.", None),
        ("Кіт у ___ мене́ зва́ти.", None),
        ("Ме́не зва́ти кіт. У ме́не кіт.", "the stress of “Ме́не” is wrong: мене́"),
        ("Кіт і 'у ме́не' кіт.", None),
    ],
)
def test_the_command_refuses_a_stress_that_the_phrase_makes_wrong(
    sentences: str, reason: str | None, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect: “у мене́” passes, or an unmarked “у мене” does; or the right “у ме́не” is refused, because ULIF has only
    “мене́” for the word alone."""
    html, only_alone = built_lesson(PARTS, letters=ALL_LETTERS, text=f"<p>{sentences}</p>"), fact("мене", stress=["мене́"])
    code, out = run(tmp_path, capsys, html, change=only_alone, table=[*TABLE, entry("мене́", 0)])
    assert (code, (reason or "0 fault(s)") in out) == (1 if reason else 0, True), out


@pytest.mark.parametrize(
    ("sentence", "faults"),
    [
        ("Два брати́.", ["in “два брати” the stress of “брати́” is wrong: бра́ти"]),
        ("Дві сестри.", ["“дві сестри” needs a stress mark, and the lesson never prints сестри́"]),
        ("Два бра́ти. Два брати.", []),
    ],
)
def test_a_noun_after_a_numeral_is_checked_with_the_dictionaries(
    sentence: str,
    faults: list[str],
    sentence_stress_db: object,  # noqa: F811
    tmp_path: Path,
) -> None:
    """Defect: “два брати́” passes, because “брати́” is right without the numeral."""
    page = page_at(tmp_path, 18, f"<p>{sentence}</p>")
    assert ukrainian.phrase_stress(page)["phrases"] == [["Title", fault] for fault in faults]


def fill_in(sentence: str, answer: str, options: list[str], heard: str) -> dict:
    item = {"sentence": sentence, "answer": answer, "options": options, "sound": said(heard), "explanation": "Why."}
    return {"englishOnly": True, "items": [item]}


@pytest.mark.parametrize("sentence", ["У ___ кіт.", "**У** ___ кіт."])  # the exercise shows bold without its marks
@pytest.mark.parametrize(("key", "right"), [("ме́не", True), ("мене́", False)])
def test_a_key_with_a_wrong_stress_is_refused_in_its_sentence(
    key: str, right: bool, sentence: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect: the key of an exercise makes “у мене́”; the recording says “у ме́не”, and nothing reads the whole sentence."""
    part = fill_in(sentence, key, ["мене́", "ме́не"], "У ме́не кіт.")
    part["items"] += PARTS["FillIn"]["items"]
    html = built_lesson({**PARTS, "FillIn": part}, letters=ALL_LETTERS)
    code, out = run(tmp_path, capsys, html, change=fact("мене", stress=["мене́"]))
    assert (code, "in “у мене” the stress of “мене́” is wrong: ме́не" in out) == (0 if right else 1, not right), out


def test_broken_exercise_data_does_not_stop_the_command(tmp_path: Path) -> None:
    """Defect: an exercise with data of another shape ends the check, before the exercise rule can name it."""
    page = page_at(tmp_path, 18, "<p>У мене́ кіт.</p>" + island("FillIn", {"items": ["x", {"sentence": "У ___"}]}))
    assert len(ukrainian.phrase_stress(page)["phrases"]) == 1


def test_a_receipt_does_not_excuse_the_next_key(tmp_path: Path) -> None:
    """Defect: “ме́не” was right only in a phrase; the key of another exercise changes to it, and the old receipt passes."""
    pages = []
    for key in ("мене́", "ме́не"):
        parts = fill_in("У ___ кіт.", "ме́не", ["мене́", "ме́не"], "У ме́не кіт.")
        parts["items"] += fill_in("___ зва́ти кіт.", key, ["мене́", "ме́не"], "Мене зва́ти кіт.")["items"]
        pages.append(page_at(tmp_path, 18, island("FillIn", parts)))
    receipt = facts(pages[0].path) | ukrainian.phrase_stress(pages[0]) | {"sha256": ukrainian.digest(pages[0])}
    assert ukrainian.phrase_stress(pages[0])["right"] == ["ме́не"]
    assert ukrainian.phrase_stress(pages[1])["right"] == []
    found = [str(fault) for fault in ukrainian.ukrainian_faults(pages[1], receipt, lesson(18), [])]
    assert len(found) == 1 and "receipt is old" in found[0]


@pytest.mark.parametrize(("sentence", "right"), [("Дві сім’ї́.", True), ("Дві сімʼї́.", True), ("Дві сі́м’ї.", False)])
def test_every_apostrophe_is_a_letter_of_its_word(
    sentence: str,
    right: bool,
    sentence_stress_db: object,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Defect: the right “дві сім’ї́” is refused, because the word is cut at the apostrophe of the page. ULIF: сім'ї́ is the
    genitive singular, сі́м'ї the plural."""
    monkeypatch.setattr("scripts.verification.stress._expected_numeral_noun_indices", lambda *_: {4})
    faults = ukrainian.phrase_stress(page_at(tmp_path, 18, f"<p>{sentence}</p>"))["phrases"]
    assert faults == ([] if right else [["Title", "in “дві сім'ї” the stress of “сі́м'ї” is wrong: сім'ї́"]])


def test_another_key_after_a_numeral_needs_a_new_receipt(
    sentence_stress_db: object,  # noqa: F811
    tmp_path: Path,
) -> None:
    """Defect: the key changes from “дві сестри́” to “дві се́стри”, and the old receipt still says that all is well."""
    pages = [
        page_at(tmp_path, 18, island("FillIn", fill_in("Дві ___.", key, ["се́стри", "сестри́"], "Дві сестри́.")))
        for key in ("сестри́", "се́стри")
    ]
    good, bad = (ukrainian.phrase_stress(page) for page in pages)
    assert good == {"phrases": [], "right": ["сестри́"]}
    assert bad["phrases"] == [["Title", "in “дві сестри” the stress of “се́стри” is wrong: сестри́"]]
    assert ukrainian.digest(pages[0]) != ukrainian.digest(pages[1])


@pytest.mark.parametrize("known", [None, [["talk", "wrong stress"]], []])
def test_ci_does_not_pass_a_numeral_that_no_dictionary_has_seen(known: list | None, tmp_path: Path) -> None:
    """Defect: CI has no dictionaries, so an old receipt or one with a fault would let “два брати́” through."""
    page = page_at(tmp_path, 18, "<p>Два брати́.</p>")
    receipt = facts(page.path) | ({} if known is None else {"phrases": known})
    found = [str(f) for f in ukrainian.ukrainian_faults(page, receipt, lesson(18), [])]
    assert any("older than the check of stress" in f for f in found) == (known is None)
    assert any("wrong stress" in f for f in found) == bool(known)


def test_receipts_are_not_written_when_the_stress_check_is_blind(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect: without a complete ULIF the sentence check says nothing, and its silence is stored as a pass."""
    monkeypatch.setattr("scripts.verification.stress.check_sentence_stress", lambda _: [])
    with pytest.raises(ValueError, match="misses a known fault"):
        ukrainian.ask_dictionaries(page_at(tmp_path, 18, "<p>Два брати́.</p>"))
