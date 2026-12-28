"""Teacher readings must bind to what the reader saw, and settled points must read as settled."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.review import teacher_read as tr

# The shapes of real answers for lessons 10 to 16: a MUST as one sentence with its quotations at the end, and quotations
# that join several places of the page.
OLD_PAGE = (
    "From the other chair: For the pen, Nina says there. Ask a friend to choose a pen or a pencil. "
    "Is this a pen? Top line — next line. Another Top line. Goodbye [correct] "
    "Q: Which one? - Here [correct] Q: Which other? - There [correct]"
)
SENTENCE = (
    'Section 5. A wrong guess: "Is this a pen?" needs a later form. '
    'Quote: "Ask a friend to choose a pen or a pencil." / "Is this a pen?" / "Is this a tax?"'
)
CHOICE = "Ask a friend to choose a pen or a pencil."
CHAIR = ["From the other chair", "For the pen, Nina says there."]
REPAIRED = {"place": "Section 5", "status": "repaired", "proof": "Changed the instruction in entry.json:5."}


def _record_and_recheck(
    root: Path, point: object, dispositions: list[dict[str, object]], new_page: str
) -> tuple[dict[str, object], list[str]]:
    """Record a reading of OLD_PAGE and a rereading, then check the record again as CI does, without the old page."""
    from tests.review.test_teacher_read import _answer, _write_bio

    page = "bio/test-person"
    _write_bio(root, text=OLD_PAGE)
    before = tr.extract_page_content(page, root=root)
    snapshot = tr._save_read_text(root, before, OLD_PAGE)
    first = _answer(root, page, [point])  # type: ignore[list-item]
    _write_bio(root, text=new_page)
    try:
        path, faults = tr.record_reading(
            page, model="gemini-4-neon", tutor_sha256="a" * 64, date_str="2026-12-25", could_count=0, must=dispositions,
            before_fingerprint=before.fingerprint, before_text=[snapshot], response=first + "\n" + _answer(root, page),
            step_timestamps={"teacher_reread": "2026-12-25T10:00:00Z"}, recorded_at="2026-12-25T09:00:00Z", root=root,
        )
    except ValueError as exc:
        return {}, [str(exc)]
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["response"].startswith(first)
    return record, faults + tr._check_answers(page, record, root, tr.extract_page_content(page, root=root))


@pytest.mark.parametrize("item", [
    {**REPAIRED, "quote": [CHOICE]},
    {**REPAIRED, "quote": ["Is this a pen?"], "status": "declined", "proof": "plan.md:12 asks for this question."},
], ids=["repaired", "declined"])
def test_must_in_one_sentence_is_recorded_unchanged(tmp_path: Path, item: dict[str, object]) -> None:
    """Defect class: an answer that gives a MUST as a sentence is refused, so somebody rewrites the reader's words."""
    record, faults = _record_and_recheck(
        tmp_path, SENTENCE, [{**item, "issue": SENTENCE}], OLD_PAGE.replace(CHOICE, "Ask for a pencil.")
    )
    assert faults == []
    assert record["must_count"] == 1


@pytest.mark.parametrize(("item", "fault"), [
    pytest.param(None, "must_count differs", id="no-disposition"),
    pytest.param({"status": "open"}, "is open", id="open"),
    pytest.param({"quote": []}, "needs in 'quote'", id="empty-list"),
    pytest.param({"quote": CHOICE}, "needs in 'quote'", id="no-list"),
    pytest.param({"quote": [CHOICE, "For the pen"]}, "needs in 'quote'", id="only-on-the-page"),
    pytest.param({"quote": ["a friend"]}, "needs in 'quote'", id="part-of-a-quotation"),
    pytest.param({"quote": ["Section 5"]}, "needs in 'quote'", id="not-quoted"),
    pytest.param({"quote": [CHOICE, "Is this a tax?"]}, "with the original quote", id="never-on-the-page"),
    pytest.param({"quote": ["Is this a pen?"]}, "no change to the quoted text", id="unchanged"),
    pytest.param({"quote": ["Is this a pen?"], "added": "for a pencil"}, "no change to the quoted text", id="unchanged-but-added"),
    pytest.param({"issue": "Section 5 is wrong."}, "does not match the reader's finding", id="other-words"),
    pytest.param({"quote": ["Is this a tax?"], "status": "declined"}, "with the original quote", id="declined"),
    pytest.param({"quote": ["Is this a tax?"], "added": "pencil"}, "with the original quote", id="added"),
])
def test_must_in_one_sentence_needs_its_own_proof(tmp_path: Path, item: dict[str, object] | None, fault: str) -> None:
    """Defect class: a MUST given as a sentence passes without a disposition or with a quotation that proves nothing."""
    dispositions = [] if item is None else [{**REPAIRED, "issue": SENTENCE, "quote": [CHOICE], **item}]
    _, faults = _record_and_recheck(tmp_path, SENTENCE, dispositions, OLD_PAGE.replace(CHOICE, "Ask for a pencil."))
    assert any(fault in found for found in faults), faults


def test_must_in_one_sentence_cannot_go_without_pieces(tmp_path: Path) -> None:
    """Defect class: nobody can tell which quotation of a sentence is proved."""
    _, faults = _record_and_recheck(tmp_path, SENTENCE, [{**REPAIRED, "issue": SENTENCE}], OLD_PAGE.replace(CHOICE, ""))
    assert any("needs in 'quote'" in fault for fault in faults), faults


def test_quotations_marked_as_the_quote_come_before_the_others(tmp_path: Path) -> None:
    """Defect class: a word that the reader quotes in passing replaces the text that the reader named as the quote."""
    sentence = f'The word "Goodbye" is new. Quote: "{CHOICE}"'
    _, faults = _record_and_recheck(
        tmp_path, sentence, [{**REPAIRED, "issue": sentence, "quote": ["Goodbye"]}], OLD_PAGE.replace("Goodbye", "Bye")
    )
    assert any("needs in 'quote'" in fault for fault in faults), faults


@pytest.mark.parametrize(("quoted", "piece", "accepted"), [
    ("“Top line “pen” ends.”", "Top line “pen” ends.", True),
    ("“Top line “pen” ends.”", "Top line “pen", False),
    ("“Top line “pen” ends.”", "pen", False),
    ("“Top “line “pen” ends” now.”", "line “pen” ends", False),
    ("«Top line «pen» ends.»", "Top line «pen» ends.", True),
    ('“Top line "pen" ends.”', 'Top line "pen" ends.', True),
    ('"«Різні „редактори“ дописували дати»"', "«Різні „редактори“ дописували дати»", True),
    ('"«Різні „редактори“ дописували дати»"', "редактори", False),
    ("“Різні „редактори“ дописували дати”", "Різні „редактори“ дописували дати", True),
    ("“Різні „редактори“ дописували дати”", "редактори", False),
    ("“Goodbye” / “Quote: Top line”", "Goodbye", True),
    ("“Goodbye” / “Quote: Top line”", "Quote: Top line", True),
    ('"Top line!"/"[Goodbye]","вона́" ("– pen")', "Top line!", True),
    ('"Top line!"/"[Goodbye]","вона́" ("– pen")', "[Goodbye]", True),
    ('"Top line!"/"[Goodbye]","вона́" ("– pen")', "вона́", True),
    ('"Top line!"/"[Goodbye]","вона́" ("– pen")', "– pen", True),
    ('"Top line!"/"[Goodbye]"', 'Top line!"/"[Goodbye]', False),
    ('"Top line "pen" ends.', "pen", False),
])
def test_only_a_whole_quotation_of_the_sentence_counts(quoted: str, piece: str, accepted: bool) -> None:
    """Defect class: a mark or a label inside a quotation cuts it, so a part passes and the whole is refused."""
    assert bool(tr._named_pieces(f"The word “new” is new. Quote: {quoted}", [piece])) is accepted


@pytest.mark.parametrize("quoted", [
    'Top line "pen" ends.', '"Pen" is "new"', 'Top line ["pen"] ends.', 'Top line—"pen" ends.', 'Top line:"pen" ends.',
    'Top line "..." ends.', 'Top line:"[pen]".', 'Top line ("-ти") ends.', 'Top line:"| pen |"| ends |', 'Top line—"—pen,"—ends.',
])
def test_straight_marks_inside_straight_marks_are_refused_as_a_whole(tmp_path: Path, quoted: str) -> None:
    """Defect class: a part of a quotation passes for the whole, because nobody can tell which straight mark opens one."""
    sentence = f'Wrong word. Quote: "Goodbye" / "{quoted}"'
    parts = [part for part in re.split('"', quoted) if re.search(r"\w", part)]
    for piece in ["Goodbye", quoted, *parts, *(part.strip() for part in parts)]:
        assert tr._named_pieces(sentence, [piece]) == [], piece
    _, faults = _record_and_recheck(tmp_path, sentence, [{**REPAIRED, "issue": sentence, "quote": [quoted]}], "Bye.")
    assert any("the reader has to put curved marks" in fault for fault in faults), faults


def test_many_quoted_words_do_not_stop_the_reading_of_a_sentence() -> None:
    """Defect class: a quotation without its last mark doubles the work with each word quoted inside it."""
    script = (
        "from scripts.review import teacher_read as tr\n"
        "assert not tr._named_pieces('Quote: \"' + 'a \"b\" ' * 2000, ['b'])"
    )
    subprocess.run([sys.executable, "-c", script], cwd=tr.ROOT, check=True, timeout=30)


@pytest.mark.parametrize(("option", "status", "new_page", "accepted"), [
    ("Here", "repaired", OLD_PAGE.replace("Here [correct]", "Here"), True),
    ("Here", "declined", OLD_PAGE, True),
    ("Here", "declined", OLD_PAGE + " A new line.", True),
    ("There", "repaired", OLD_PAGE.replace("Here [correct]", "Here"), False),
    ("There", "declined", OLD_PAGE, False),
    ("There", "declined", OLD_PAGE + " A new line.", False),
], ids=["repaired", "declined", "declined-later", "other-repaired", "other-declined", "other-declined-later"])
def test_marked_quiz_answer_in_a_sentence_is_proved_with_its_question(
    tmp_path: Path, option: str, status: str, new_page: str, accepted: bool
) -> None:
    """Defect class: a sentence that joins a question to its marked answer is refused, or passes with another answer."""
    piece = f"Which one? — {option} [correct]"
    sentence = f'Wrong answer. Quote: "{piece}"'
    item = {**REPAIRED, "issue": sentence, "status": status, "quote": [piece]}
    _, faults = _record_and_recheck(tmp_path, sentence, [item], new_page)
    assert (faults == []) is accepted, faults


@pytest.mark.parametrize("point", ["", "  ", 5, [SENTENCE], None])
def test_must_without_words_is_refused(point: object) -> None:
    """Defect class: an unreadable MUST is skipped instead of refused."""
    with pytest.raises(ValueError, match="each reader point"):
        tr._read_answers(json.dumps({"must": [point]}))


@pytest.mark.parametrize("status", ["repaired", "declined"])
@pytest.mark.parametrize(("quote", "pieces"), [
    (" — ".join(CHAIR), CHAIR),
    ("Is this a pen? — Goodbye [correct] / Top line (feedback: Nina says there.)",
     ["Is this a pen?", "Goodbye [correct]", "Top line", "Nina says there."]),
    ("Is this a pen? | From the other chair | Goodbye |", ["Is this a pen?", "From the other chair", "Goodbye"]),
    ("From the other chair (feedback: d)", ["From the other chair", "d"]),
    ("Is this a pen? [choice: Goodbye / Top line]", ["Is this a pen?", "Goodbye", "Top line"]),
], ids=["dash", "options-and-feedback", "table", "feedback-repeats-its-label", "choice"])
def test_places_that_the_reader_joined_are_proved_piece_by_piece(
    tmp_path: Path, quote: str, pieces: list[str], status: str
) -> None:
    """Defect class: a quotation that joins several places of the page cannot be recorded."""
    item = {**REPAIRED, "issue": "one chair", "status": status, "quote": pieces}
    new_page = OLD_PAGE.replace("From the other chair", "Beside the table").replace("Goodbye", "Bye")
    _, faults = _record_and_recheck(tmp_path, {"place": "Section 5", "issue": "one chair", "quote": quote}, [item], new_page)
    assert faults == []


@pytest.mark.parametrize(("quote", "pieces", "fault"), [
    pytest.param(" — ".join(CHAIR), None, "with the original quote", id="no-pieces"),
    pytest.param(" — ".join(CHAIR), [], "needs in 'quote'", id="empty-list"),
    pytest.param(" — ".join(CHAIR), CHAIR[:1], "needs in 'quote'", id="last-piece-left-out"),
    pytest.param(" — ".join(CHAIR), CHAIR[1:], "needs in 'quote'", id="first-piece-left-out"),
    pytest.param(" — ".join(CHAIR), CHAIR[::-1], "needs in 'quote'", id="other-order"),
    pytest.param(" — ".join(CHAIR), ["From the", "other chair", CHAIR[1]], "needs in 'quote'", id="cut-between-words"),
    pytest.param("Nina says there, Top line", ["Nina says there", "Top line"], "needs in 'quote'", id="cut-at-a-comma"),
    pytest.param("Is this a pen? — Top line [correct]", ["Is this a pen?", "Top line"], "needs in 'quote'", id="mark-left-out"),
    pytest.param(f"{CHAIR[0]} — For the tax", [CHAIR[0], "For the tax"], "with the original quote", id="one-never-there"),
    pytest.param("Top line — next line.", ["Top line", "next line."], "the whole quotation stood", id="whole-stood"),
    pytest.param("Is this a pen? — next line.", ["Is this a pen?", "next line."], "no change to the quoted text", id="unchanged"),
])
def test_named_pieces_do_not_loosen_the_proof(tmp_path: Path, quote: str, pieces: list[str] | None, fault: str) -> None:
    """Defect class: a record cuts a quotation so that a text which never stood on the page or did not change passes."""
    item = {**REPAIRED, "issue": "wrong"} | ({} if pieces is None else {"quote": pieces})
    new_page = OLD_PAGE.replace("Another Top line. ", "").replace("From the other chair", "Beside the table")
    _, faults = _record_and_recheck(tmp_path, {"place": "Section 5", "issue": "wrong", "quote": quote}, [item], new_page)
    assert any(fault in found for found in faults), faults


@pytest.mark.parametrize(("quote", "pieces", "fault"), [
    (f"{CHAIR[0]} — For the tax", [CHAIR[0], "For the tax"], r"a piece that is not on this page|with the original quote"),
    ("Top line — next line.", ["Top line", "next line."], r"the whole quotation (stands|stood)"),
], ids=["one-never-there", "whole-stands"])
@pytest.mark.parametrize("new_page", [OLD_PAGE, OLD_PAGE + " For the tax."], ids=["same-page", "later-page"])
def test_declined_point_needs_every_piece_on_the_page(
    tmp_path: Path, quote: str, pieces: list[str], fault: str, new_page: str
) -> None:
    """Defect class: a point is declined with a quotation of which one piece never stood on the page."""
    item = {**REPAIRED, "issue": "wrong", "status": "declined", "quote": pieces}
    _, faults = _record_and_recheck(tmp_path, {"place": "Section 5", "issue": "wrong", "quote": quote}, [item], new_page)
    assert any(re.search(fault, found) for found in faults), faults


@pytest.mark.parametrize("item", [{}, {"added": "A new note."}, {"status": "declined"}], ids=["repaired", "added", "declined"])
def test_ci_needs_the_old_counts_of_named_pieces(tmp_path: Path, item: dict[str, object]) -> None:
    """Defect class: a record whose counts are lost or do not fit its pieces passes in CI, where nobody has the old page."""
    record, faults = _record_and_recheck(
        tmp_path, SENTENCE, [{**REPAIRED, "issue": SENTENCE, "quote": [CHOICE], **item}],
        OLD_PAGE.replace(CHOICE, "Ask. A new note."),
    )
    assert faults == []
    content = tr.extract_page_content("bio/test-person", root=tmp_path)
    del record["must"][0]["excerpt_counts"]
    for counts in ({}, {"excerpt_counts": []}, {"excerpt_counts": [[1, 1], [1, 1]]}, {"excerpt_counts": [[0, 0]]}):
        record["must"][0].update(counts)
        found = tr._check_answers("bio/test-person", record, tmp_path, content)
        assert any("original counts for every excerpt" in fault for fault in found), (counts, found)


@pytest.mark.parametrize(("task", "accepted"), [
    (["read-1"], True), (["read-1", "read-2"], True), ([], False), (["read-1", "read-2", "read-3"], False),
    ("read-1", False), ([""], False), ([5], False),
])
def test_record_names_the_runs_of_its_answers(task: object, accepted: bool) -> None:
    """Defect class: the record of a reading cannot name its runs, or names more runs than it has answers."""
    faults = tr.validate_record_data("a1/lesson-17", {"response": '{"must": []}\n{"must": []}\n', "task": task})
    assert not any("unknown field" in fault for fault in faults), faults
    assert any("'task' must list" in fault for fault in faults) is not accepted, faults


def test_record_command_keeps_the_names_of_the_runs(tmp_path: Path) -> None:
    """Defect class: the command drops the run names, so somebody writes them into the record by hand."""
    from tests.review.test_teacher_read import _answer, _write_bio

    page = "bio/test-person"
    _write_bio(tmp_path)
    tutor = tmp_path / "tutor.md"
    tutor.write_text("Tutor")
    answer = tmp_path / "answer.jsonl"
    answer.write_text(_answer(tmp_path, page) + "\n" + _answer(tmp_path, page))
    tr.main([
        "record", page, "--model", "gemini-4-neon", "--read-fingerprint", tr.extract_page_content(page, root=tmp_path).fingerprint,
        "--tutor", str(tutor), "--response-file", str(answer), "--task", "read-1", "--task", "read-2",
    ], root=tmp_path)
    assert json.loads(tr.record_path(page, tmp_path).read_text(encoding="utf-8"))["task"] == ["read-1", "read-2"]


def test_a2_check_accepts_explicit_plan_until_yaml_changes(tmp_path: Path) -> None:
    page = "a2/aspect-concept"
    plan = tmp_path / "curriculum/l2-uk-en/plans/a2/aspect-concept.yaml"
    plan.parent.mkdir(parents=True)
    plan.write_text("# Keep comments and spacing\nmodule: 8\n\n", encoding="utf-8")
    pin = tmp_path / "docs/workflow/tutor.sha256"
    pin.parent.mkdir(parents=True)
    pin.write_text("a" * 64, encoding="ascii")

    packet = tr.build_plan_packet(page, root=tmp_path, extra_plan=plan)
    assert packet == plan.read_text(encoding="utf-8")
    answer = {
        "fingerprint": "b" * 64,
        "tutor_sha256": "a" * 64,
        "plan_sha256": tr.sha256_bytes(packet.encode()),
        "must": [],
    }
    record = {**answer, "response": json.dumps(answer), "must_count": 0}
    assert tr._check_answers(page, record, tmp_path, None) == []

    plan.write_text("module: 9\n", encoding="utf-8")
    assert any("plan_sha256" in fault for fault in tr._check_answers(page, record, tmp_path, None))
