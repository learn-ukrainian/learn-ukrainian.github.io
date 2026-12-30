"""A check may order a recording only when its own numbers carry it, and a list only with a proven fault in each line."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from scripts.a1_course import hearing
from scripts.a1_course.hearing import RIGHT, UNSURE, WRONG

COMMENT = "https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/15075#issuecomment-1"
FILE = "audio/a1/lesson-02/guest.mp3"


def clip(name: str, wrong: bool, voice: str = "person") -> dict[str, str]:
    return {"id": name, "wrong": "yes" if wrong else "no", "voice": voice, "kind": "stress", "place": "alone", "sex": "woman"}


def heard(**ways: str) -> dict[str, list[str]]:
    return {way: [said] * hearing.REPEATS[way] for way, said in ways.items()}


def trial(false: int, right: int, found: int, wrong: int) -> tuple[list[dict[str, str]], hearing.Answers]:
    """A test set in which only the listening model says something."""
    clips = [clip(f"r{i}", False) for i in range(right)] + [clip(f"w{i}", True) for i in range(wrong)]
    answers = {f"r{i}": heard(listener=WRONG if i < false else RIGHT) for i in range(right)}
    answers |= {f"w{i}": heard(listener=WRONG if i < found else RIGHT) for i in range(wrong)}
    return clips, answers


GOOD = trial(0, 100, 100, 100)
NONE = trial(10, 100, 100, 100)


@pytest.mark.parametrize("said", [[WRONG] * 3 + [RIGHT], [WRONG] * 3, [], [UNSURE] * 4])
def test_repeats_that_differ_or_are_missing_are_not_sure(said: list[str]) -> None:
    assert hearing.verdict("listener", said) == UNSURE
    assert hearing.verdict("listener", [WRONG] * 4) == WRONG
    assert hearing.verdict("measure", [WRONG]) == WRONG


def test_two_ways_together_decide_only_what_both_say() -> None:
    way = ("listener", "measure")
    assert hearing.together(heard(listener=WRONG, measure=WRONG), way) == WRONG
    assert hearing.together(heard(listener=WRONG, measure=RIGHT), way) == UNSURE
    assert hearing.together(heard(listener=WRONG), way) == UNSURE


@pytest.mark.parametrize(
    ("numbers", "counts"),
    [((2, 100, 95, 100), True), ((3, 100, 100, 100), False), ((0, 100, 94, 100), False), ((0, 19, 100, 100), False)],
)
def test_a_way_counts_only_within_both_limits_and_with_enough_clips(numbers: tuple[int, ...], counts: bool) -> None:
    assert (("listener",) in hearing.trusted(*trial(*numbers), "stress")) is counts


def test_a_computer_clip_counts_only_when_every_other_way_hears_the_same() -> None:
    ordered = clip("c", True, "computer")
    alone = {"c": heard(listener=WRONG, measure=RIGHT, model=RIGHT)}
    assert hearing.count([ordered], alone, ("listener",))["wrong"] == 0  # it cannot confirm itself
    assert hearing.count([ordered], {"c": heard(listener=WRONG)}, ("listener",))["wrong"] == 0
    assert hearing.count([ordered], alone, ("measure",))["wrong"] == 0  # the others contradict each other
    both = {"c": heard(listener=WRONG, measure=RIGHT, model=WRONG)}
    assert hearing.count([ordered], both, ("measure",)) == {
        "right": 0, "false": 0, "right_open": 0, "wrong": 1, "found": 0, "wrong_open": 0,
    }  # fmt: skip
    assert hearing.count([clip("c", True)], alone, ("listener",))["found"] == 1  # what a person said is known


def test_the_interval_is_wide_for_few_clips() -> None:
    low, high = hearing.interval(0, 20)
    assert low == 0 and high == pytest.approx(0.161, abs=0.001)
    assert hearing.interval(5, 100) == pytest.approx((0.0215, 0.1118), abs=0.0005)


def test_not_sure_and_an_unproven_way_never_say_wrong() -> None:
    ways = hearing.trusted(*GOOD, "stress")
    assert hearing.decide(heard(listener=WRONG), ways) == WRONG
    assert hearing.decide({"listener": [WRONG, WRONG, WRONG, RIGHT]}, ways) == UNSURE
    assert hearing.trusted(*NONE, "stress") == []
    assert hearing.decide(heard(listener=WRONG, measure=WRONG, model=WRONG), []) == UNSURE
    assert hearing.decide(heard(listener=RIGHT, model=RIGHT), []) == RIGHT


def job(line: dict[str, Any], lesson: str = "02") -> list[dict[str, Any]]:
    return [{"name": "lesson-02-guest", "lesson": lesson, "lines": [{"file": "guest", "text": "Це Окса́на?", **line}]}]


def fault(proof: Any, wrong: str | None = "the stress is on the first syllable", file: str = FILE) -> dict[str, Any]:
    return {"fault": {"file": file, "wrong": wrong, "proof": proof}}


def answered(*said: str) -> dict[str, Any]:
    return {"kind": "stress", "sha256": "0" * 64, "answers": {"listener": list(said)}}


@pytest.mark.parametrize(
    "line",
    [
        {},
        {"never_recorded": " "},
        fault(None),
        fault({"owner": "the owner said so"}),
        fault({"owner": COMMENT}, wrong=""),
        fault({"owner": COMMENT}, wrong=None),
        fault({"owner": COMMENT}, file="guest.mp3"),
        fault({"owner": COMMENT}) | {"never_recorded": "new line"},
        fault(answered(WRONG, WRONG, WRONG, RIGHT)),
        fault(answered(RIGHT, RIGHT, RIGHT, RIGHT)),
        fault({**answered(*[WRONG] * 4), "sha256": ""}),
        fault({"check": "scripts.a1_course.vowels", "says": "the stress sounds like “о́лена”"}),
        fault({"check": "scripts.a1_course.takes", "says": "line 1: the stress sounds like “о́лена”"}, wrong="other word"),
        fault({"check": "scripts.a1_course.takes", "says": ""}, wrong="a word is missing"),
        fault({"check": "scripts.a1_course.takes", "says": None}, wrong="a word is missing"),
    ],
)
def test_a_line_without_a_proven_fault_is_refused(line: dict[str, Any]) -> None:
    faults, lessons = hearing.order_faults(job(line), *GOOD)
    assert len(faults) == 1 and "guest" in faults[0]
    assert not sum(lessons["02"].values())


def test_lessons_after_99_have_recordings_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a proven fault in lesson 100 or later is refused, or its recording counts as new."""
    assert hearing.proof_fault(fault({"owner": COMMENT}, file="audio/a1/lesson-114/guest.mp3")["fault"], *GOOD) is None
    (tmp_path / "lesson-114").mkdir()
    (tmp_path / "lesson-114/recordings.tsv").write_text("file\naudio/a1/lesson-114/guest.mp3\n", encoding="utf-8")
    monkeypatch.setattr(hearing, "LESSONS", tmp_path)
    assert hearing.on_file("114") == {"guest"}


def test_proven_faults_pass_and_are_counted_for_each_lesson(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hearing, "on_file", lambda lesson: {"guest"} if lesson == "03" else set())
    missing = fault({"check": "scripts.a1_course.takes", "says": "line 1 lacks «це»"}, wrong="a word is missing")
    jobs = job(fault({"owner": COMMENT}, wrong="sounds sad")) + job(missing) + job(missing)
    jobs += job(fault(answered(*[WRONG] * 4))) + job({"never_recorded": "new line"}) + job({"never_recorded": "new"}, "03")
    faults, lessons = hearing.order_faults(jobs, *GOOD)
    assert faults == []
    assert lessons["02"]["a word is missing"] == 2 and lessons["02"]["sounds sad"] == 1
    assert lessons["02"][hearing.NEW] == 1 and lessons["03"] == {hearing.CHANGED: 1}


def test_without_a_proven_way_a_unanimous_complaint_still_goes_to_the_owner() -> None:
    faults, _ = hearing.order_faults(job(fault(answered(*[WRONG] * 4))), *NONE)
    assert "no way of checking is proven" in faults[0] and "owner" in faults[0]


def test_the_command_refuses_a_list_and_says_how_often_a_lesson_was_recorded_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    good, bad = tmp_path / "good.json", tmp_path / "bad.json"
    good.write_text(json.dumps(job(fault({"owner": COMMENT}, wrong="sounds sad"))), encoding="utf-8")
    bad.write_text(json.dumps(job({})), encoding="utf-8")
    assert hearing.main(["order", str(good)]) == 0
    assert "lesson 02: 1 recorded again (1 × sounds sad)" in capsys.readouterr().out
    assert hearing.main(["order", str(good), str(bad)]) == 1
    assert "refused: bad.json" in capsys.readouterr().out
    assert hearing.main(["order", str(tmp_path / "none.json")]) == 2


@pytest.mark.parametrize(
    ("word", "kind", "choices"),
    [("Оле́на", "stress", ["Оле́на", "О́лена or Олена́"]), ("приє́мно", "o", ["a rounded [o]", "an open [a]"])],
)
def test_a_question_offers_the_right_form_and_every_other_stress(word: str, kind: str, choices: list[str]) -> None:
    asked = hearing.question("q1", Path("a.mp3"), word, kind)
    assert asked["options"] == choices
    assert hearing.ACUTE not in asked["ask"]


@pytest.mark.parametrize(("word", "kind"), [("Олена", "stress"), ("кі́т", "stress"), ("О́ле́на", "stress"), ("вода́", "o")])
def test_a_word_that_cannot_be_asked_about_is_refused(word: str, kind: str) -> None:
    with pytest.raises(ValueError, match=word):
        hearing.question("q1", Path("a.mp3"), word, kind)


def reply(name: str, repeat: int, answer: str, model: str = hearing.LISTENER) -> dict[str, Any]:
    return {"id": name, "repeat": repeat, "model": model, "answer": answer}


def test_answers_come_in_the_order_of_the_repeats_and_only_from_the_tested_model() -> None:
    asked = [hearing.question("q1", Path("a.mp3"), "Оле́на", "stress")]
    said = [reply("q1", 1, "О́лена or Олена́"), reply("q1", 0, "Оле́на"), reply("q1", 2, "no idea"), reply("q1", 3, "Оле́на", "other")]
    assert hearing.replies(asked, said) == {"q1": [RIGHT, WRONG, UNSURE]}


def test_judge_prints_a_proof_that_the_order_accepts_and_leaves_the_rest_to_the_owner(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(hearing, "known", lambda: GOOD)
    words, questions, answers = (tmp_path / name for name in ("words.tsv", "q.json", "a.jsonl"))
    for name in "abc":
        (tmp_path / f"{name}.mp3").write_bytes(name.encode())
    words.write_text("a.mp3\tОле́на\tstress\nb.mp3\tНі́на\tstress\nc.mp3\tКи́їв\tstress\n", encoding="utf-8")
    assert hearing.main(["ask", str(words), str(questions)]) == 0
    asked = json.loads(questions.read_text(encoding="utf-8"))
    pick = {asked[0]["id"]: [1, 1, 1, 1], asked[1]["id"]: [0, 0, 0, 0], asked[2]["id"]: [1, 1, 0, 1]}
    lines = [reply(q["id"], n, q["options"][i]) for q in asked for n, i in enumerate(pick[q["id"]])]
    answers.write_text("\n".join(json.dumps(line, ensure_ascii=False) for line in lines), encoding="utf-8")
    capsys.readouterr()
    assert hearing.main(["judge", str(questions), str(answers)]) == 1
    wrong, right, owner, _ = capsys.readouterr().out.splitlines()
    assert wrong.startswith("wrong\tОле́на") and right.startswith("no doubt\tНі́на") and owner.startswith("for the owner’s ear\tКи́їв")
    proof = json.loads(wrong.split("\t")[-1])["proof"]
    assert hearing.order_faults(job(fault(proof)), *GOOD)[0] == []


def test_the_stored_test_set_is_whole() -> None:
    clips, answers = hearing.known()
    assert len({c["id"] for c in clips}) == len(clips)
    assert set(answers) == {c["id"] for c in clips}
    people = Counter((c["kind"], c["wrong"]) for c in clips if c["voice"] == "person")
    assert min(people["stress", "no"], people["stress", "yes"]) >= 100 and min(people["o", "no"], people["o", "yes"]) >= 20
    for c in clips:
        assert c["source"] and c["ulif"], c["id"]
        assert (c["said"] != c["claim"]) == (c["wrong"] == "yes"), c["id"]
        assert all(len(said) == hearing.REPEATS[way] for way, said in answers[c["id"]].items()), c["id"]
