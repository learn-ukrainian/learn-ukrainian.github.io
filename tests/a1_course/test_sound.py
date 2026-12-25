"""Each sound check must catch the fault it is there for, on small sound files made here."""

from __future__ import annotations

import wave
from collections.abc import Callable
from pathlib import Path

import numpy
import pytest

from scripts.a1_course import sound
from scripts.a1_course.page import read_page

SITE = Path(__file__).resolve().parents[2] / "site"
ANNA = "https://www.ukrainianlessons.com/ph-places/"
FILE = "https://commons.wikimedia.org/wiki/File:Uk-кава.ogg"
PAGE = """<main><h1>Hello!</h1><p><button data-say="/audio/a1/lesson-01/kava.mp3">ка́ва</button> coffee
<button data-say="/audio/a1/lesson-01/voda.mp3">вода́</button> water {more}</p>
<footer>Anna Ohoiko <a href="https://commons.wikimedia.org/wiki/File:Uk-%D0%BA%D0%B0%D0%B2%D0%B0.ogg">coffee</a>
<a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a></footer></main>"""

CHEESE = '<a href="https://commons.wikimedia.org/wiki/File:Uk-сир.ogg">cheese</a>'
UNLICENSED = [  # the recording is linked, but the licence belongs to a picture, or it is no licence
    f'<ul><li>{CHEESE}</li><li>Picture: <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC</a></li></ul>',
    f'<footer><div>{CHEESE}</div><div><a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a></div></footer>',
    f'<div>{CHEESE} <a href="https://creativecommons.org/about/">Creative Commons</a></div>',
]
OTHER_WORD = '<button data-say="/audio/a1/lesson-01/voda.mp3">ка́ва</button>'
OTHER_FILE = (
    """<astro-island opts='{"name":"Quiz"}' props='{"sound":[0,{"url":[0,"/audio/chai.ogg"]}]}'></astro-island>"""
)


def tone(path: Path, wait: float = 0.05, volume: float = 0.2, end: float = 0.1) -> None:
    """A tone of 0.6 seconds that rises and falls, with silence around it. Each file has its own pitch."""
    pitch = 300 + 10 * (sum(path.stem.encode()) % 20)
    t = numpy.arange(int(0.6 * sound.RATE)) / sound.RATE
    shape = numpy.minimum(1, t / 0.05) * (numpy.minimum(1, (0.6 - t) / 0.1) if end else 1)
    silence = [numpy.zeros(int(seconds * sound.RATE)) for seconds in (wait, end)]
    samples = numpy.concatenate([silence[0], volume * shape * numpy.sin(2 * numpy.pi * pitch * t), silence[1]])
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, sound.RATE, 0, "NONE", ""))
        out.writeframes((samples * 32767).astype("<i2").tobytes())


def faults(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    more: str = "",
    source: str = FILE,
    table: list[dict] | None = None,
    **kava: object,
) -> str:
    """The faults of a lesson with two good recordings, after ``kava`` changed what is known about one of them."""
    (tmp_path / "index.html").write_text(PAGE.format(more=more), encoding="utf-8")
    page = read_page(tmp_path / "index.html", 1)
    monkeypatch.setattr(sound, "_hear", lambda paths: [{"kava": "Кава."}.get(path.stem, "Вода!") for path in paths])
    facts = sound.listen(page, tmp_path, {})
    if kava:
        facts["/audio/a1/lesson-01/kava.mp3"].update(kava)
    source_of = {"kava": source, "voda": ANNA, "sut": ANNA, "ya": ANNA}
    return "\n".join(map(str, sound.sound_faults(page, tmp_path, facts, source_of, table or [])))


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
        *(
            ({"source": FILE.replace("кава", "сир"), "more": more}, "its source or licence is not")
            for more in UNLICENSED
        ),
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


COURSE = "https://podorozhiua.com/1-0/1-3m/"
COURSE_CREDIT = (
    f'<p><a href="{COURSE}">PodorozhiUA</a> <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/">CC</a></p>'
)


def publish(monkeypatch: pytest.MonkeyPatch, path: Path) -> None:
    """From now on this file is the one the publisher gives."""
    monkeypatch.setattr(sound, "PODOROZHI_WHOLE", {sound._sha256(path)})


@pytest.mark.parametrize("change", [{"volume": 0.03}, {"wait": 0.7}])
def test_a_recording_that_may_not_be_changed_is_taken_as_it_is(
    change: dict[str, float], tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: the check asks for a louder or shorter copy of a file whose licence forbids any change."""
    tone(folder / "sut.mp3")
    tone(folder / "kava.mp3", **change)
    publish(monkeypatch, folder / "kava.mp3")
    more = '<button data-say="/audio/a1/lesson-01/sut.mp3">вода́</button>' + COURSE_CREDIT
    assert faults(tmp_path, monkeypatch, more, COURSE) == ""
    assert "kava.mp3: " in faults(tmp_path, monkeypatch, more)  # any other source must be repaired


@pytest.mark.parametrize(
    ("change", "more", "reason"),
    [
        ({"volume": 0.0}, COURSE_CREDIT, "is silent or empty"),
        ({"end": 0.0}, COURSE_CREDIT, "is cut"),
        ({}, "", "its source or licence is not named on the page"),
        ({}, f'<p><a href="{COURSE}">PodorozhiUA</a></p>', "its source or licence is not named on the page"),
    ],
)
def test_a_recording_that_may_not_be_changed_must_still_be_whole_and_credited(
    change: dict[str, float], more: str, reason: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a silent, cut or uncredited file passes because its licence forbids changes."""
    tone(folder / "kava.mp3", **change)
    publish(monkeypatch, folder / "kava.mp3")
    assert f"kava.mp3: {reason}" in faults(tmp_path, monkeypatch, more, COURSE)


def test_a_copy_cut_in_a_pause_is_caught(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a copy that ends in a pause, with lines missing after it, passes once the receipts are renewed."""
    path = folder / "kava.mp3"
    tone(path, end=0.4)
    with wave.open(str(path), "rb") as line:
        shape, samples = line.getparams(), line.readframes(line.getnframes())
    for lines in (2, 1):  # the publisher's file has two lines with a pause between them, the copy only the first
        with wave.open(str(path), "wb") as out:
            out.setparams(shape)
            out.writeframes(samples * lines)
        if lines == 2:
            publish(monkeypatch, path)
            assert faults(tmp_path, monkeypatch, COURSE_CREDIT, COURSE) == ""
    assert "kava.mp3: is not the publisher's whole" in faults(tmp_path, monkeypatch, COURSE_CREDIT, COURSE)


def test_a_copied_recording_is_caught(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the file of one word was saved under the name of another."""
    (folder / "sut.mp3").write_bytes((folder / "voda.mp3").read_bytes())
    same = '<button data-say="/audio/a1/lesson-01/sut.mp3">{}</button>'
    assert "sut.mp3: is the same recording as" in faults(tmp_path, monkeypatch, same.format("сир"))
    assert faults(tmp_path, monkeypatch, same.format("Вода́!")) == ""
    tone(folder / "ya.mp3")
    (folder / "sut.mp3").write_bytes((folder / "ya.mp3").read_bytes())
    letters = '<button data-say="/audio/a1/lesson-01/ya.mp3">Я</button>' + same.format("і")
    assert "sut.mp3: is the same recording as /audio/a1/lesson-01/ya.mp3" in faults(tmp_path, monkeypatch, letters)


def test_a_word_of_one_letter_must_be_heard(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: “я” is taken for a letter of the alphabet in the lesson that teaches it as a word."""
    table = [{"lesson": 1, "word": "я", "also": ""}, {"lesson": 2, "word": "а", "also": ""}]
    assert "“я” is new in this lesson, and no recording says it" in faults(tmp_path, monkeypatch, "Я", table=table)
    tone(folder / "ya.mp3")
    sentence = '<button data-say="/audio/a1/lesson-01/ya.mp3">Я ка́ва</button>'
    assert faults(tmp_path, monkeypatch, sentence, table=table) == ""
    named = '<button data-say="/audio/a1/lesson-01/ya.mp3" aria-label="Play the word">Я</button>'
    assert faults(tmp_path, monkeypatch, named, table=table) == ""


@pytest.mark.site_toolchain
@pytest.mark.parametrize(
    ("lesson", "known"),
    [
        (f"const audio = {{kava: {{source: '{FILE}'}}, voda: {{}}, picture}};\nexport {{ audio as recordings }};", {"kava": FILE}),
        (f"const recordings = {{kava: {{source: '{FILE}'}}}};\nexport const other = [recordings, picture];", {}),
    ],
)  # fmt: skip
def test_the_source_is_read_from_the_lesson(lesson: str, known: dict, tmp_path: Path, folder: Path) -> None:
    """Defect class: a source that was taken out of the lesson still counts, or one without a source stops the check."""
    (tmp_path / "index.html").write_text(PAGE.format(more=""), encoding="utf-8")
    (tmp_path / "cat.webp").write_bytes(b"")
    page = read_page(tmp_path / "index.html", 1)
    data = tmp_path / "lesson.ts"
    assert sound.sources(page, data, SITE) == {}
    data.write_text("import picture from './cat.webp';\n" + lesson, encoding="utf-8")
    assert sound.sources(page, data, SITE) == known
    faults = "\n".join(map(str, sound.sound_faults(page, tmp_path, {}, known, [])))
    assert "voda.mp3: has no source we may use" in faults
    assert ("kava.mp3: has no source we may use" in faults) == (not known)


@pytest.mark.site_toolchain
def test_a_lesson_with_a_drawing_of_the_register_has_sources(tmp_path: Path, folder: Path) -> None:
    """Defect class: a lesson shows a scene of the art register, and the check stops instead of reading its sources."""
    (tmp_path / "index.html").write_text(PAGE.format(more=""), encoding="utf-8")
    page = read_page(tmp_path / "index.html", 1)
    data = tmp_path / "lesson.ts"
    register = SITE / "src/trail-post/art/scenes"
    data.write_text(
        f"import {{ scene }} from '{register}';\nexport const cover = scene('bird-whistles');\n"
        f"export const recordings = {{ kava: {{ source: '{FILE}' }} }};",
        encoding="utf-8",
    )
    assert sound.sources(page, data, SITE) == {"kava": FILE}


def test_what_the_recogniser_doubts_goes_to_a_person() -> None:
    """Defect class: a wrong word is lost, or the machine decides alone."""
    facts = {"/a.mp3": {"text": "кит", "heard": "Кіт."}, "/b.mp3": {"text": "Приві́т!", "heard": "Привіт."}}
    assert sound.sound_doubts(facts) == ["/a.mp3 should say “кит”, the recogniser hears “Кіт.”"]
    facts["/a.mp3"]["listened"] = "yes"
    assert sound.sound_doubts(facts) == []
