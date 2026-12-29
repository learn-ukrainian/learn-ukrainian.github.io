"""Two people of one conversation must sound like two people. The known scenes are measured numbers, not sounds: the owner
heard one woman in three of them on 29 December 2026 and accepted the guest book."""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy
import pytest

from scripts.a1_course import pairs
from scripts.a1_course.pairs import Line
from scripts.a1_course.sound import GEMINI, RATE
from tests.a1_course import test_check
from tests.a1_course.test_lesson import built, play, row

# The pitch of each line in the order of the scene, N for Nina or the editor (Gacrux) and M for the other woman (Leda), and
# the middle colour of each. The distance of two voices needs only that middle.
SCENES = {
    "photo": (
        "N171 M177 N190 M182 N196 M192 M176 N172 M187 N189 M187",
        (11.28, 3.11, 0.15, 1.34, -0.23, 0.90, -0.60, 1.06, -0.40, -0.40, -1.07, 1.01, -0.61, -0.46, -0.40, -0.87, -0.35, -0.16, -0.53, -0.11),
        (12.36, 5.08, 2.50, 0.78, -0.47, 1.53, -0.95, 0.36, -1.29, -0.57, -0.98, 0.30, -0.40, -0.69, -0.60, -0.88, -0.29, -0.09, -0.35, -0.02),
    ),
    "magazine": (
        "N208 M235 N198 M209 N187 M188 N173 M185 N198",
        (11.80, 4.43, 2.78, 0.51, -0.05, 1.13, -0.49, 0.91, -0.01, -1.04, -0.54, 0.05, -0.55, -0.48, -0.98, -0.76, -0.78, -0.16, -0.91, -0.37),
        (11.57, 5.70, 4.23, 0.46, -0.08, 1.53, -1.10, 0.55, -0.41, -1.21, -0.76, -0.09, -0.49, -0.27, -1.09, -0.67, -0.96, -0.29, -1.03, -0.27),
    ),
    "loose card": (
        "N194 M181 N205 M174 N154 N151 M165 N163 M253 M154 N162",
        (8.92, 4.33, 3.19, 1.44, 0.21, -0.00, -0.82, 0.20, -0.13, 0.55, -1.23, 1.18, 0.36, -0.70, 0.22, -0.50, -0.33, 0.10, -0.37, -0.37),
        (10.21, 3.67, 3.91, 0.95, 0.37, -0.23, -0.24, -0.01, -0.27, 0.43, -1.66, 0.76, 0.17, -0.96, -0.47, -0.63, -0.71, -0.13, -0.74, -0.28),
    ),
    "glass of juice": (
        "M231 N164 M192 N166 N155 M178",
        (8.78, 5.75, 5.10, 2.05, 1.14, 1.72, -0.60, 0.15, -0.30, -0.20, -0.68, 1.32, 0.79, -0.40, 0.39, -0.33, -0.46, -0.16, -0.53, -0.22),
        (5.22, 7.06, 2.73, -0.30, -0.99, 1.82, -2.60, 0.84, -1.69, -1.15, -0.98, 0.24, 0.42, -0.70, 0.43, -1.11, -0.70, -0.68, -0.75, -0.06),
    ),
    "next, Pavlo": (
        "N137 M191",
        (13.79, 6.07, -1.07, 1.38, -0.84, 1.48, 1.02, 0.64, -1.01, 0.40, -0.70, 1.62, 0.26, -0.97, 0.02, 0.02, -0.42, 0.11, -0.28, 0.17),
        (13.69, 3.66, 2.03, -2.23, -1.11, 2.13, -1.93, 1.67, -0.44, -1.50, -0.32, 0.01, -0.83, -0.62, -0.12, -1.03, -0.43, -0.55, -0.43, 0.11),
    ),
    "girl": (
        "M264 N196 M265 N143",
        (16.33, 5.18, 1.02, 1.39, 1.42, 2.36, -0.77, 0.97, -1.12, -1.43, -0.38, -0.00, 0.38, -0.50, -0.85, -0.81, -0.08, -0.85, -0.75, -0.67),
        (13.10, -1.63, -1.89, -2.19, 1.63, -0.24, -1.86, 1.50, -3.31, -1.60, -2.18, -2.54, -1.25, -1.78, -1.39, -0.64, 0.23, -0.62, -1.03, -0.86),
    ),
}  # fmt: skip
GUEST_BOOK = "M206 N181 M174 N188 M185 N133 M209 N179 M223 N137 M181"
OLD, OTHER = "Gacrux", "Leda"


def scene(pitches: str, low: object = None, high: object = None, voices: tuple[str, str] = (OLD, OTHER)) -> list[Line]:
    return [
        Line(*(("Nina", voices[0]) if said[0] == "N" else ("Mariia", voices[1])), "Так.", float(said[1:]), low if said[0] == "N" else high)
        for said in pitches.split()
    ]


@pytest.mark.parametrize(
    ("name", "semitones", "voices", "like_one"),
    [
        ("photo", 0.4, -0.8, True), ("magazine", 0.0, -0.6, True), ("loose card", 1.1, -0.8, True),
        ("glass of juice", 2.7, 6.2, False), ("next, Pavlo", 5.8, 14.6, False), ("girl", 7.7, 6.8, False),
    ],
)  # fmt: skip
def test_the_scenes_that_the_owner_heard(name: str, semitones: float, voices: float, like_one: bool) -> None:
    """Defect class: the learner hears one woman, or a scene with two clear women is stopped."""
    lines = scene(*SCENES[name])
    [pair] = pairs.compare(lines)
    assert (pair.apart, pair.voices) == (pytest.approx(semitones, abs=0.1), pytest.approx(voices, abs=0.1))
    assert pair.like_one() is like_one
    assert bool(pairs.take_faults(lines)[0]) is like_one


def test_the_accepted_guest_book_is_a_good_take() -> None:
    """Defect class: the limits for a new take refuse what the owner accepted."""
    pair = next(pairs.compare(scene(GUEST_BOOK)))
    assert pair.apart is not None and pair.apart >= pairs.CLOSE_IN_A_TAKE
    assert pairs.ALIKE_IN_A_TAKE <= 0.368, "the distance of its voices, measured on the files"
    faults, hints = pairs.take_faults(scene(GUEST_BOOK, *SCENES["girl"][1:]))
    assert faults == [] and any("“Nina”, the lower voice, speaks higher" in hint for hint in hints)


def test_one_computer_voice_for_two_people_fails_at_any_pitch() -> None:
    """Defect class: one voice reads two people and passes because one of them is asked to speak high."""
    lines = scene("N140 M220", *SCENES["next, Pavlo"][1:], voices=(OTHER, OTHER))
    assert next(pairs.compare(lines)).like_one() and pairs.take_faults(lines)[0]


@pytest.mark.parametrize("voices", [("Puck", "Leda"), ("dad", "olena")])
def test_a_man_and_a_woman_are_not_compared(voices: tuple[str, str]) -> None:
    """Defect class: a man who reads as high as the woman stops the lesson. Older voices are known by the person."""
    lines = [Line("Dad", voices[0], "Так.", 200, None), Line("Olena", voices[1], "Ні.", 200, None)]
    assert [*pairs.compare(lines)] == []


@pytest.mark.parametrize(
    ("pitches", "why"),
    [("N180 M193 N180 M193", "semitones apart"), ("N120 M260 N180 M260", "jumps by"), ("N0 M193", "no measured pitch")],
)
def test_a_new_take_has_the_stricter_limits(pitches: str, why: str) -> None:
    """Defect class: a take that the course check would just let through, or nobody can measure, goes to the listener."""
    lines = scene(pitches, *SCENES["girl"][1:])
    assert not next(pairs.compare(lines)).like_one()
    faults, _ = pairs.take_faults(lines)
    assert len(faults) == 1 and why in faults[0]


def buzz(hertz: float, fade: float, seconds: float = 0.6) -> numpy.ndarray:
    """A voice-like sound; ``fade`` is its colour."""
    time = numpy.arange(int(seconds * RATE)) / RATE
    sound = sum(fade**n * numpy.sin(2 * numpy.pi * hertz * n * time) for n in range(1, 20))
    return numpy.concatenate([0.5 * sound / abs(sound).max(), numpy.zeros(RATE // 5)])


def save(path: Path, *sounds: numpy.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes((numpy.concatenate(sounds) * 32767).astype("<i2").tobytes())


ABOUT = {
    "a": {"source": GEMINI, "voice": "computer-Leda", "uk": "Хто там?"},
    "b": {"source": GEMINI, "voice": "computer-Gacrux", "uk": "Це я!"},
}
TALK = f"<table>{row('Olena', 'a', 'Хто там?')}{row('Nina', 'b', 'Це я!')}</table>"


def test_only_the_owners_ear_allows_a_scene_and_only_these_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: a row with any reason silences the fault, or goes on silencing it after a new recording."""
    files = [tmp_path / play(name, "")["url"][1:] for name in "ab"]
    for file in files:
        save(file, buzz(200, 0.8))
    [fault] = pairs.page_faults(built(tmp_path, TALK), ABOUT, tmp_path)
    assert "“Olena” and “Nina”: middle pitches 0.0 semitones apart" in fault.reason
    number = fault.reason.rpartition("scene ")[2].rstrip(")")
    for reason in ("sounds fine", "The owner heard it", "A teacher heard it on 2026-12-29"):
        monkeypatch.setattr(pairs, "HEARD", {number: reason})
        assert pairs.page_faults(built(tmp_path, TALK), ABOUT, tmp_path) == [fault]
    monkeypatch.setattr(pairs, "HEARD", {number: "The owner heard it on 2026-12-29 and knew both"})
    assert pairs.page_faults(built(tmp_path, TALK), ABOUT, tmp_path) == []
    assert "The owner heard it on 2026-12-29" in capsys.readouterr().out
    save(files[0], buzz(201, 0.8))
    assert len(pairs.page_faults(built(tmp_path, TALK), ABOUT, tmp_path)) == 1


def test_the_list_of_old_scenes_only_gets_shorter() -> None:
    """Defect class: a new recording is waved through with the scenes from before this check."""
    assert pairs.OLD_SCENES.items() <= {"074c17e7dd349544": 5, "a3eef5fe0720bcc9": 9}.items()


def test_the_course_check_uses_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: the rule exists, but the command does not run it."""
    monkeypatch.setattr(test_check, "ATTRIBUTION", test_check.ATTRIBUTION | ABOUT)
    for name in "ab":
        save(tmp_path / "dist" / play(name, "")["url"][1:], buzz(200, 0.8))
    page = test_check.lesson(test_check.PARTS, letters=test_check.ALL_LETTERS, text=TALK)
    code, out = test_check.run(tmp_path, capsys, page)
    assert code == 1 and "two people sound like one, “Olena” and “Nina”" in out


def test_the_command_judges_raw_takes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: a take is cut at the wrong place, or the command ends with 0 although a take fails."""
    lines = [{"file": f"f{i}", "speaker": who, "text": "Так."} for i, who in enumerate(("Olena", "Nina") * 2)]
    job = {"name": "talk", "lesson": "05", "voices": {"Olena": "Leda", "Nina": "Gacrux"}, "lines": lines}
    (tmp_path / "jobs.json").write_text(json.dumps([job]), encoding="utf-8")
    results = {1: "ok", 2: "ok", 3: "refused"}
    report = [json.dumps({"name": "talk", "take": n, "result": result, "cuts": [0.8, 1.6, 2.4]}) for n, result in results.items()]
    (tmp_path / "takes.jsonl").write_text("\n".join(report), encoding="utf-8")
    raw = [tmp_path / f"talk-{n}.wav" for n in results]
    save(raw[0], *[buzz(240, 0.95), buzz(160, 0.5)] * 2)
    save(raw[1], *[buzz(200, 0.8), buzz(200, 0.8)] * 2)
    save(raw[2], *[buzz(240, 0.95), buzz(160, 0.5)] * 2)

    def judge(path: Path) -> tuple[int, str]:
        code = pairs.main([str(tmp_path / "jobs.json"), str(tmp_path), str(path)])
        return code, capsys.readouterr().out

    code, out = judge(raw[0])
    assert code == 0 and out.startswith("talk-1.wav: good") and "7.0 semitones apart" in out, out
    assert judge(raw[1])[0] == 1
    code, out = judge(raw[2])
    assert code == 1 and "the cutter has no lines of this take, or refused it" in out


@pytest.mark.parametrize("speakers", [("Olena",), ("Olena", "Dad")])
@pytest.mark.parametrize("recording", ["missing", "empty", "not audio", "silent"])
def test_unheard_take_fails_even_without_a_pair_to_compare(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], speakers: tuple[str, ...], recording: str
) -> None:
    """A cutter's earlier approval must never pass a take with no sound to check for pitch jumps."""
    lines = [{"file": who, "speaker": who, "text": "Так."} for who in speakers]
    job = {"name": "talk", "lesson": "05", "voices": {"Olena": "Leda", "Dad": "Puck"}, "lines": lines}
    jobs = tmp_path / "jobs.json"
    jobs.write_text(json.dumps([job]), encoding="utf-8")
    report = {"name": "talk", "take": 1, "result": "ok", "cuts": [0.8] if len(lines) == 2 else []}
    (tmp_path / "takes.jsonl").write_text(json.dumps(report), encoding="utf-8")
    raw = tmp_path / "talk-1.wav"
    if recording == "empty":
        raw.touch()
    elif recording == "not audio":
        raw.write_bytes(b"not a recording")
    elif recording == "silent":
        save(raw, numpy.zeros(RATE))

    assert pairs.main([str(jobs), str(tmp_path), str(raw)]) == 1
    out = capsys.readouterr().out
    assert f"{raw.name}: fails" in out
    assert ("missing" if recording == "missing" else "no sound") in out


def test_a_job_without_a_take_does_not_stop_the_next_judgment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The cutter's refusal without a take number must not abort the batch with KeyError."""
    batch = [
        {
            "name": name,
            "lesson": "05",
            "voices": {"Olena": "Leda"},
            "lines": [{"file": name, "speaker": "Olena", "text": "Так."}],
        }
        for name in ("first", "next")
    ]
    jobs = tmp_path / "jobs.json"
    jobs.write_text(json.dumps(batch), encoding="utf-8")
    rows = [
        {"name": "first", "result": "refused", "why": ["there is no take"]},
        {"name": "next", "take": 1, "result": "ok", "cuts": []},
    ]
    (tmp_path / "takes.jsonl").write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    first, following = tmp_path / "first-1.wav", tmp_path / "next-1.wav"
    for raw in (first, following):
        save(raw, buzz(200, 0.8))

    assert pairs.main([str(jobs), str(tmp_path), str(first), str(following)]) == 1
    out = capsys.readouterr().out
    assert "first-1.wav: fails" in out and "no lines of this take" in out
    assert "next-1.wav: good" in out
