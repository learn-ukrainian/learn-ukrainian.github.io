"""One take of a conversation becomes the files of a lesson. The takes are made here: a buzz for each letter, and beside it
what the model would answer. Each test plants one fault that a learner would hear."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy
import pytest

from scripts.a1_course import takes
from scripts.a1_course.takes import FRAME, HEARING, QUIET, RATE, STEP, Take, letters
from scripts.a1_course.vowels import _score

SIGNS = {sign: i for i, sign in enumerate(["[PAD]", "|", "'", "-", *"абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"])}
LETTER = 0.07  # seconds
MAN, WOMAN = (110, 0.75), (220, 0.93)  # pitch, and how slowly the overtones fade: the colour of the voice
VOICES = {"Andrii": "Puck", "Olena": "Leda", "Boy": "Puck"}
ASKS, SAYS = "Як спра́ви?", "До́бре. А ти як?"

Said = tuple[str, tuple[int, float]]


class Studio:
    """Records takes and answers as the model does. It knows a take by its length, so each one gets its own."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.known = folder, {}

    def record(self, name: str, *script: Said | float, slow: float = 1) -> None:
        """A number in the script is a pause in seconds, a pair is a text and a voice."""
        random = numpy.random.default_rng(1)
        sound, spoken, now = [], [], 0.0
        for item in (0.3, *script, 0.3 + 0.01 * len(self.known)):
            if isinstance(item, float):
                sound.append(numpy.zeros(round(item * RATE)))
                now += item
                continue
            text, (pitch, fade) = item
            for letter in letters(text):
                time = numpy.arange(round(LETTER * slow * RATE)) / RATE + now
                buzz = sum(fade**k * numpy.sin(2 * math.pi * pitch * k * time) for k in range(1, 30))
                sound.append(buzz / buzz.std())
                spoken.append((now + LETTER * slow / 2, "|" if letter == " " else letter))
                now += LETTER * slow
        samples = numpy.concatenate(sound)
        samples = 0.3 * samples / numpy.abs(samples).max() + random.normal(0, 1e-4, len(samples))
        self.folder.mkdir(exist_ok=True)
        takes.encode(samples, self.folder / f"{name}.mp3")
        (self.folder / f"{name}.mp3").rename(self.folder / f"{name}.wav")  # PyAV reads what is in it, not its name
        answers = numpy.full((round((now + 2 * QUIET) / STEP), len(SIGNS)), 1e-4)
        answers[:, 0] = 1
        for moment, sign in spoken:
            row = answers[round((moment + QUIET) / STEP)]
            row[0], row[SIGNS[sign]] = 1e-4, 1
        self.known[now] = numpy.log(answers)

    def hear(self, samples: Any) -> tuple[Any, dict[str, int], int]:
        length = min(self.known, key=lambda seconds: abs(seconds - len(samples) / HEARING))
        assert abs(length - len(samples) / HEARING) < 0.005
        return self.known[length], SIGNS, 0


@pytest.fixture
def studio(tmp_path: Path) -> Studio:
    return Studio(tmp_path / "takes")


def job(name: str = "talk", *lines: tuple[str, str]) -> dict[str, Any]:
    said = lines or (("Andrii", ASKS), ("Olena", SAYS))
    rows = [{"file": f"{name}-{i}", "speaker": who, "text": text, "style": f"Way {i}."} for i, (who, text) in enumerate(said, 1)]
    return {"name": name, "lesson": "04", "voices": {who: VOICES[who] for who, _ in said}, "scene": "A street.", "lines": rows}


def cut(studio: Studio, out: Path, *jobs: dict[str, Any], **by_hand: int) -> list[Take]:
    return takes.run([*(jobs or [job()])], studio.folder, out, studio.hear, by_hand)


def seconds(path: Path) -> float:
    from faster_whisper import decode_audio

    return len(decode_audio(str(path), sampling_rate=RATE)) / RATE


def test_the_cut_lies_between_the_lines_and_not_in_the_longer_pause_inside_one(studio: Studio, tmp_path: Path) -> None:
    """Defect class: a line with two sentences is cut in the middle, because its own pause is the longest."""
    studio.record("talk-1", (ASKS, MAN), 0.3, ("До́бре.", WOMAN), 0.9, ("А ти як?", WOMAN))
    [take] = cut(studio, tmp_path)
    assert take.faults == []
    end = 0.3 + LETTER * len(letters(ASKS))
    assert take.cuts == [pytest.approx(end + 0.15, abs=0.03)]
    # 60 ms before and 200 ms after each line, from the take itself.
    whole = LETTER * len(letters("Добре") + letters("А ти як")) + 0.9
    assert seconds(tmp_path / "lesson-04/talk-2.mp3") == pytest.approx(whole + 0.26, abs=0.05)
    assert {path.name for path in tmp_path.glob("lesson-04/*")} == {"talk-1.mp3", "talk-2.mp3", "conversation-talk.mp3"}


def test_each_file_is_one_unbroken_piece_with_the_same_gain(studio: Studio, tmp_path: Path) -> None:
    """Defect class: a file is joined, stretched or faded, or one person is made louder than the other."""
    studio.record("talk-1", (ASKS, MAN), 0.3, (SAYS, WOMAN))
    [take] = cut(studio, tmp_path)
    take.samples = numpy.arange(len(take.samples)) / len(take.samples)  # each sample tells its place
    whole, lines = takes.pieces(take)
    steps = numpy.concatenate([numpy.diff(part) for part in (whole, *lines)])
    assert len(lines) == 2
    assert numpy.allclose(steps, steps[0], rtol=1e-3)


TWICE, LOST = "is there twice", "is missing"


@pytest.mark.parametrize(
    ("script", "why"),
    [
        (((ASKS, MAN), 0.3), f"line 2 «{letters(SAYS)}» {LOST}"),
        ((0.3, (SAYS, WOMAN)), f"line 1 «{letters(ASKS)}» {LOST}"),
        (((ASKS, MAN), 0.3, ("До́бре.", WOMAN)), "line 2 lacks «а ти як»"),
        (((ASKS, MAN), 0.4, (ASKS, MAN), 0.3, (SAYS, WOMAN)), f"line 1 {TWICE}"),
        (((ASKS, MAN), 0.3, (SAYS, WOMAN), 0.3, (SAYS, WOMAN)), f"line 2 {TWICE}"),
        ((("А", MAN), 0.1, (ASKS, MAN), 0.3, (SAYS, WOMAN)), "line 1 has more than its text: «а»"),
        (((ASKS, MAN), 0.05, (SAYS, WOMAN)), "no real quiet between lines 1 and 2: 50 ms"),
        (((ASKS, MAN),), "too few lines: "),
    ],
    ids=["last line", "first line", "sentence", "first twice", "last twice", "extra word", "no quiet", "short"],
)
def test_a_take_that_does_not_hold_its_lines_is_refused(
    studio: Studio, tmp_path: Path, script: tuple[Said | float, ...], why: str
) -> None:
    """Defect class: a lost, doubled or wrong line, or a cut in the sound, reaches the lesson."""
    lines = job() if why != "too few lines: " else job("talk", ("Andrii", ASKS), *[("Olena", SAYS), ("Andrii", ASKS)] * 9)
    studio.record("talk-1", *script)
    [take] = cut(studio, tmp_path, lines)
    assert any(fault.startswith(why) for fault in take.faults), take.faults
    assert take.report()["result"] == "refused"
    assert not [*tmp_path.glob("lesson-04/*")]


@pytest.mark.parametrize(("said", "faults"), [("Дя́кую!", []), ("Приві́т!", ["line 1 is another text"])])
def test_a_phrase_of_one_word_must_be_that_word(studio: Studio, tmp_path: Path, said: str, faults: list[str]) -> None:
    """Defect class: another word than the printed one reaches the lesson. A phrase needs no file of a conversation."""
    studio.record("thanks-1", (said, WOMAN))
    [take] = cut(studio, tmp_path, job("thanks", ("Olena", "Дя́кую!")))
    assert take.faults == faults
    assert [path.name for path in tmp_path.glob("lesson-04/*")] == ([] if faults else ["thanks-1.mp3"])


def test_a_line_that_takes_far_too_long_is_refused(studio: Studio, tmp_path: Path) -> None:
    """Defect class: a drawled line, whose words are all there, reaches the lesson."""
    studio.record("talk-1", (ASKS, MAN), 0.3, (SAYS, WOMAN), slow=5)
    [take] = cut(studio, tmp_path)
    assert [fault.split(":")[0] for fault in take.faults] == ["line 1 is much too long", "line 2 is much too long"]


@pytest.mark.parametrize("speaker", ["Andrii", "Boy"])
def test_a_line_in_the_voice_of_the_other_person_is_found(
    studio: Studio, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, speaker: str
) -> None:
    """Defect class: the woman says the man's line. A man who plays a boy may sound so; that is for the listener."""
    monkeypatch.setattr(takes, "write", lambda *_: None)  # the files are not the question here
    lines = [("Andrii", ASKS), ("Olena", SAYS)] * 2
    jobs = [job(f"talk{n}", *lines) for n in range(11)]
    for n in range(11):
        man, woman = ((base + n, fade) for base, fade in (MAN, WOMAN))
        studio.record(f"talk{n}-1", (ASKS, man), 0.3, (SAYS, woman), 0.3, (ASKS, man), 0.3, (SAYS, woman))
    jobs.append(job("wrong", (speaker, ASKS), ("Olena", SAYS)))
    studio.record("wrong-1", (ASKS, WOMAN), 0.3, (SAYS, WOMAN))
    *right, wrong = cut(studio, tmp_path, *jobs)
    assert [(take.faults, take.doubts) for take in right] == [([], [])] * 11
    said = [f"line 1 of {speaker} (Puck) sounds like Leda"]
    assert (wrong.faults, wrong.doubts) == ((said, []) if speaker == "Andrii" else ([], said))


def test_a_take_with_an_old_text_or_voice_is_refused(studio: Studio, tmp_path: Path) -> None:
    """Defect class: a line was rewritten after the recording, and the old words stay in the lesson."""
    studio.record("talk-1", (ASKS, MAN), 0.3, (SAYS, WOMAN))
    old = job("talk", ("Andrii", "Як ти?"), ("Olena", SAYS))
    receipt = {"file": "talk-1.wav", "voices": {"Andrii": "Puck", "Olena": "Zephyr"}, "lines": old["lines"]}
    (studio.folder / "recorded.jsonl").write_text(json.dumps(receipt) + "\n", encoding="utf-8")
    [take] = cut(studio, tmp_path)
    assert take.faults == [
        "was recorded with other lines than the job has now",
        "was recorded with the voices Puck, Zephyr, not Puck, Leda",
    ]


def test_the_better_take_is_used_unless_a_person_chooses(studio: Studio, tmp_path: Path) -> None:
    """Defect class: a refused or less sure take is used although a better one is there."""
    studio.record("talk-1", (ASKS, MAN))
    studio.record("talk-2", (ASKS, MAN), 0.12, (SAYS, WOMAN))
    studio.record("talk-3", (ASKS, MAN), 0.4, (SAYS, WOMAN))

    def used(**by_hand: int) -> list[int]:
        return [take.number for take in cut(studio, tmp_path, **by_hand) if take.chosen]

    assert used() == [3]
    assert used(talk=2) == [2]
    assert used(talk=1) == []


def test_all_texts_in_one_pass_fit_as_well_as_each_alone() -> None:
    """Defect class: the fast count differs from the count of the sound check, for which the limits were set."""
    random = numpy.random.default_rng(2)
    answers = numpy.log(random.dirichlet(numpy.ones(len(SIGNS)), 40))
    texts = ["анна", "так", "мене звати ніна"]
    alone = []
    for text in texts:
        line = [SIGNS["|" if letter == " " else letter] for letter in text]
        alone.append(max(_score(answers, line, 0), _score(answers, [*line, SIGNS["|"]], 0)))
    assert takes._fits(answers, texts, SIGNS, 0) == pytest.approx(alone)


def test_packs_keep_the_conversations_apart_and_in_order(
    studio: Studio, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: the listener hears two conversations as one, or reads the lines of another file."""
    monkeypatch.setattr(takes, "LONGEST_FILE", 2)
    monkeypatch.setattr(takes, "MOST_FILES", 1)
    jobs = [job(name) for name in ("one", "two", "three")]
    for name in ("one", "two", "three"):
        studio.record(f"{name}-1", (ASKS, MAN), 0.3, (SAYS, WOMAN))
    made = cut(studio, tmp_path, *jobs)
    takes.packs(made, tmp_path / "packs")
    alone = sum(len(takes.pieces(take)[0]) / RATE for take in made[:2])
    assert seconds(tmp_path / "packs/pack-1/l04-1.mp3") == pytest.approx(alone + 2, abs=0.05)
    text = (tmp_path / "packs/pack-1/lines.md").read_text(encoding="utf-8")
    places = [text.index(part) for part in ("l04-1.mp3", "1 of l04-1.mp3: one", "A street.", f"1. Andrii: {ASKS} (Way 1.)", "2 of l04-1.mp3: two")]
    assert places == sorted(places)
    assert "three" not in text
    assert "l04-2.mp3: three" in (tmp_path / "packs/pack-2/lines.md").read_text(encoding="utf-8")


def test_the_longest_quiet_is_found_and_not_the_first() -> None:
    """Defect class: the cut falls into the short closure before the last sound of a word, as in “кіт”."""
    quiet = numpy.array([0, 1, 1, 0, 1, 1, 1, 1, 0, 1], bool)
    assert takes.longest_quiet(quiet, 0, 0.10) == (pytest.approx(4 * FRAME), pytest.approx(8 * FRAME))
    assert takes.longest_quiet(quiet, 0, FRAME) == (0, 0)
