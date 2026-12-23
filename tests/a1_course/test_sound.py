"""Each sound check must catch the fault it is there for, on small sound files made here."""

from __future__ import annotations

import wave
from collections.abc import Callable
from pathlib import Path

import numpy
import pytest

from scripts.a1_course import sound
from scripts.a1_course.page import read_page

ANNA = "https://www.ukrainianlessons.com/ph-places/"
FILE = "https://commons.wikimedia.org/wiki/File:Uk-кава.ogg"
PAGE = """<main><h1>Hello!</h1><p><button data-say="/audio/a1/lesson-01/kava.mp3">ка́ва</button> coffee
<button data-say="/audio/a1/lesson-01/voda.mp3">вода́</button> water {more}</p>
<footer>Anna Ohoiko <a href="https://commons.wikimedia.org/wiki/File:Uk-%D0%BA%D0%B0%D0%B2%D0%B0.ogg">coffee</a>
<a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a></footer></main>"""

OTHER_WORD = '<button data-say="/audio/a1/lesson-01/voda.mp3">ка́ва</button>'
OTHER_FILE = (
    """<astro-island opts='{"name":"Quiz"}' props='{"sound":[0,{"url":[0,"/audio/chai.ogg"]}]}'></astro-island>"""
)


def tone(path: Path, wait: float = 0.05, volume: float = 0.2, end: float = 0.1) -> None:
    """A tone of 0.6 seconds that rises and falls, with silence around it."""
    t = numpy.arange(int(0.6 * sound.RATE)) / sound.RATE
    shape = numpy.minimum(1, t / 0.05) * (numpy.minimum(1, (0.6 - t) / 0.1) if end else 1)
    silence = [numpy.zeros(int(seconds * sound.RATE)) for seconds in (wait, end)]
    samples = numpy.concatenate([silence[0], volume * shape * numpy.sin(2 * numpy.pi * 300 * t), silence[1]])
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, sound.RATE, 0, "NONE", ""))
        out.writeframes((samples * 32767).astype("<i2").tobytes())


def faults(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, more: str = "", **kava: object) -> str:
    """The faults of a lesson with two good recordings, after ``kava`` changed what is known about one of them."""
    (tmp_path / "index.html").write_text(PAGE.format(more=more), encoding="utf-8")
    page = read_page(tmp_path / "index.html", 1)
    monkeypatch.setattr(sound, "_sources", lambda *_: {"kava": FILE, "voda": ANNA, "sut": ANNA})
    monkeypatch.setattr(sound, "_hear", lambda paths: [{"kava": "Кава."}.get(path.stem, "Вода!") for path in paths])
    facts = sound.listen(page, tmp_path, tmp_path, tmp_path, {})
    if kava:
        facts["/audio/a1/lesson-01/kava.mp3"].update(kava)
    return "\n".join(map(str, sound.sound_faults(page, tmp_path, facts)))


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    for name in ("kava", "voda"):
        tone(tmp_path / f"audio/a1/lesson-01/{name}.mp3")
    return tmp_path / "audio/a1/lesson-01"


def test_good_recordings_pass(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a check that fails on a whole recording with a source."""
    assert faults(tmp_path, monkeypatch) == ""
    tone(folder / "sut.mp3")
    play = '<button data-say="/audio/a1/lesson-01/sut.mp3"'  # the first button does not say which word it plays
    assert faults(tmp_path, monkeypatch, f'{play} aria-label="Play the word">▶</button> {play}>сир</button>') == ""


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"volume": 0.0}, "is silent or empty"),
        ({"wait": 0.7}, "seconds of silence"),
        ({"volume": 0.8}, "+12 dB beside the other recordings"),
        ({"end": 0.0}, "is cut"),
    ],
)
def test_a_bad_recording_is_caught(
    change: dict[str, float], reason: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a silent, late, cut or much louder recording reaches the reader."""
    tone(folder / "sut.mp3")
    tone(folder / "kava.mp3", **change)
    more = '<button data-say="/audio/a1/lesson-01/sut.mp3">вода́</button>'
    assert reason in faults(tmp_path, monkeypatch, more)


@pytest.mark.parametrize(
    ("change", "more", "reason"),
    [
        (lambda folder: (folder / "kava.mp3").write_bytes(b""), "", "kava.mp3: is silent or empty"),
        (
            lambda folder: (folder / "kava.mp3").write_bytes(b"<html>Not found</html>"),
            "",
            "kava.mp3: is silent or empty",
        ),
        (lambda folder: (folder / "kava.mp3").unlink(), "", "kava.mp3: the file is not on the site"),
        (lambda folder: tone(folder / "chai.mp3"), "", "chai.mp3: is on the site, but nothing on the page plays it"),
        (lambda _: None, "сир", "“сир” has no recording"),
        (lambda _: None, OTHER_WORD, "voda.mp3: one recording for different words: “вода́ | ка́ва”"),
        (lambda _: None, OTHER_FILE, "/audio/chai.ogg: the file is not on the site"),
    ],
)
def test_a_missing_recording_is_caught(
    change: Callable[[Path], object],
    more: str,
    reason: str,
    tmp_path: Path,
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: a word without a sound, or a sound without a word."""
    change(folder)
    assert reason in faults(tmp_path, monkeypatch, more)


@pytest.mark.parametrize(
    ("known", "reason"),
    [
        ({"source": ""}, "has no source we may use"),
        ({"source": "https://example.org/kava.mp3"}, "has no source we may use"),
        ({"source": FILE.replace("кава", "чай")}, "its source or licence is not named on the page"),
        ({"sha256": "0"}, "nobody has checked this recording"),
        ({"text": "чай"}, "nobody has checked this recording"),
    ],
)
def test_an_unknown_recording_is_caught(
    known: dict[str, str], reason: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a recording without a source, or one that was replaced after the check."""
    assert reason in faults(tmp_path, monkeypatch, **known)


def test_what_the_recogniser_doubts_goes_to_a_person() -> None:
    """Defect class: a wrong word is lost, or the machine decides alone."""
    facts = {"/a.mp3": {"text": "кит", "heard": "Кіт."}, "/b.mp3": {"text": "Приві́т!", "heard": "Привіт."}}
    assert sound.sound_doubts(facts) == ["/a.mp3 should say “кит”, the recogniser hears “Кіт.”"]
    facts["/a.mp3"]["listened"] = "yes"
    assert sound.sound_doubts(facts) == []
