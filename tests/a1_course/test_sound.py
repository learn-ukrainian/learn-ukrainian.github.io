"""Each sound check must catch the fault it is there for, on small sound files made here."""

from __future__ import annotations

import hashlib
import json
import wave
from collections.abc import Callable
from html import escape
from pathlib import Path
from types import SimpleNamespace

import numpy
import pytest
from lu_machinery.ops import page_state

from scripts.a1_course import check, recordings, sound, takes
from scripts.a1_course.page import Fault, Page, read_page
from tests.a1_course.test_check import island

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


def read(tmp_path: Path, body: str) -> Page:
    (tmp_path / "index.html").write_text(f"<main><h1>Hello!</h1>{body}</main>", encoding="utf-8")
    return read_page(tmp_path / "index.html", 1)


def test_speaker_aliases_survive_a_colon_and_missing_translation(tmp_path: Path) -> None:
    """The same person in Cyrillic and Latin labels must not split into two speakers or disappear."""
    body = '<table><tr><td>Ніна:</td><td>Хто там?</td></tr><tr><td>Ніна Мельник</td><td>Це я!</td></tr></table>'
    body += island("DialogueBox", {"exchanges": [{"speaker": "Nina:", "text": "Хто там?"}]})
    talks = sound.conversations(read(tmp_path, body))
    assert [turn.speaker for _, lines in talks for turn in lines] == ["Nina", "Nina", "Nina Melnyk"]


def says(text: str, **change: object) -> dict[str, object]:
    """What the model finds in a recording that clearly says ``text``."""
    return {"said": text, "instead": "", "by": -9.0, "away": 0.0, "vowels": [], "stress": [], **change}


def tone(
    path: Path,
    wait: float = 0.05,
    volume: float = 0.2,
    end: float = 0.1,
    fade: float = 0.1,
    room: float = 0.0,
    weak: float = 0.0,
) -> None:
    """A tone of 0.6 seconds that rises and falls, with silence around it, or the noise of a ``room``. A ``weak`` second
    sound may fill the last seconds of the file. Each file has its own pitch."""
    pitch = 300 + 10 * (sum(path.stem.encode()) % 20)
    t = numpy.arange(int(0.6 * sound.RATE)) / sound.RATE
    shape = numpy.minimum(1, t / 0.05)
    if end and fade:  # decay by 50 dB over the last part of the tone
        shape *= 10 ** (-2.5 * numpy.maximum(0, t - (0.6 - fade)) / fade)
    silence = [numpy.zeros(int(seconds * sound.RATE)) for seconds in (wait, end)]
    samples = numpy.concatenate([silence[0], volume * shape * numpy.sin(2 * numpy.pi * pitch * t), silence[1]])
    samples += room * numpy.random.default_rng(1).standard_normal(len(samples))
    again = numpy.arange(int(weak * sound.RATE)) / sound.RATE
    samples[len(samples) - len(again) :] += 0.03 * volume * numpy.sin(2 * numpy.pi * pitch * again)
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
    silent: dict[str, str] | None = None,
    voice: str = "anna",
    **kava: object,
) -> str:
    """The faults of a lesson with two good recordings, after ``kava`` changed what is known about one of them."""
    (tmp_path / "index.html").write_text(PAGE.format(more=more), encoding="utf-8")
    page = read_page(tmp_path / "index.html", 1)
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (says(text) for _, text in rows))
    about = {
        name: {"source": source if name == "kava" else ANNA, "voice": voice if name == "kava" else "anna", "uk": ""}
        for name in ("kava", "voda", "sut", "ya")
    }
    facts = sound.listen(page, tmp_path, {}, about)
    if kava:
        facts["/audio/a1/lesson-01/kava.mp3"].update(kava)
    found = [
        *sound.sound_faults(page, tmp_path, facts, about, table or [], silent),
        *sound.said_faults(page, facts, about),
    ]
    return "\n".join(map(str, found))


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    for name in ("kava", "voda"):
        tone(tmp_path / f"audio/a1/lesson-01/{name}.mp3")
    return tmp_path / "audio/a1/lesson-01"


@pytest.mark.parametrize(("fade", "milliseconds", "doubt"), [(0.06, 40, True), (0.08, 50, False), (0.3, 160, False)])
def test_a_padded_cut_needs_a_listener_but_natural_and_long_fades_pass(
    fade: float, milliseconds: int, doubt: bool, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Trailing silence can conceal an abrupt end from the first/last frame check."""
    path = folder / "kava.mp3"
    tone(path, fade=fade)
    measured = sound.measure(path)
    assert measured["edge"] < sound.CUT
    assert measured["fall_ms"] == milliseconds
    assert ("a person must listen" in faults(tmp_path, monkeypatch)) is doubt
    assert faults(tmp_path, monkeypatch, listened=True, listener="listener-A") == ""


def test_a_computer_voice_may_end_fast_before_a_quiet_room(
    tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a whole line of a computer voice needs a listener because it ends fast, or a cut one passes."""
    path, computer = folder / "kava.mp3", {"source": sound.GEMINI, "voice": "computer-Leda"}
    for room, rest, voice, doubt in [
        (0.0002, 200, computer, False),  # the sound of a room
        (0.0002, 100, computer, True),  # the file ends too soon after the last sound
        (0.0, 200, computer, True),  # silence that was added after a cut
        (0.0002, 200, {}, True),  # a person
    ]:
        tone(path, end=rest / 1000, fade=0.055, room=room)
        measured = sound.measure(path)
        assert measured["fall_ms"] == 40
        assert abs(measured["rest_ms"] - (rest if room else 0)) <= 20
        assert ("may be cut off" in faults(tmp_path, monkeypatch, **voice)) is doubt
    fact = says("кава", fall_ms=40)  # a receipt from before the quiet was measured
    assert sound.vowels.judge("ка́ва", fact, None, computer=True)[1]


def test_a_weak_sound_after_a_pause_is_not_the_quiet_room(
    tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a line of a computer voice that is cut inside a weak last vowel counts as whole."""
    path = folder / "kava.mp3"
    tone(path, end=0.3, fade=0.055, room=0.0002, weak=0.05)
    measured = sound.measure(path)
    assert (measured["fall_ms"], measured["rest_ms"]) == (40, 0)
    assert measured["edge"] < sound.CUT
    assert "may be cut off" in faults(tmp_path, monkeypatch, source=sound.GEMINI, voice="computer-Leda")


@pytest.mark.parametrize("kind", ["a1_receipt", "a1_sound"])
def test_workflow_accepts_the_measured_fade_in_a_sound_receipt(folder: Path, kind: str) -> None:
    """The workflow used to reject the sound check's own fall_ms measurement."""
    clip = sound.measure(folder / "kava.mp3")
    receipt = {"sound": {"kava.mp3": clip}}
    digest = check.sound_section_sha256(receipt["sound"])
    page_state.record(kind, receipt, "a1/lesson-01", {})
    assert clip["fall_ms"] > 0
    clip.pop("fall_ms")
    assert check.sound_section_sha256(receipt["sound"]) != digest


def test_a_short_fall_only_matters_for_voiced_endings() -> None:
    """A clipped sonorant before a soft sign escapes, or a stop gets a false alarm."""
    for text, doubtful in [("Київ", True), ("день", True), ("кіт", False)]:
        fact = says(text, fall_ms=20)
        assert bool(sound.vowels.judge(text, fact, (3.0, 15.0))[1]) is doubtful


def test_good_recordings_pass(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a check that fails on a whole recording with a source."""
    assert faults(tmp_path, monkeypatch) == ""
    tone(folder / "sut.mp3")
    play = '<button data-say="/audio/a1/lesson-01/sut.mp3"'  # the first button does not say which word it plays
    assert faults(tmp_path, monkeypatch, f'{play} aria-label="Play the word">▶</button> {play}>сир</button>') == ""


@pytest.mark.parametrize("bad", [{"loudness": -180.0}, {"seconds": 0.1, "loudness": -35.0}])
def test_silent_or_short_recording_does_not_make_its_neighbour_too_loud(
    bad: dict[str, float], tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    found = faults(tmp_path, monkeypatch, **bad)
    assert "kava.mp3: is silent or empty" in found
    assert "voda.mp3:" not in found


@pytest.mark.parametrize(("word", "needs_measurement"), [("ка́ва", False), ("сир", True), ("кіт", True)])
def test_a_computer_word_requires_its_receipt_and_measures_i_or_y(
    word: str, needs_measurement: bool, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A missing open-vowel measurement alone cannot stop a word whose exact sound receipt is otherwise valid."""
    path = tmp_path / "voices.tsv"
    path.write_text(VOICES + f"kava\t{word}\tcomputer-Leda\twrong stress\t—\t—\n", encoding="utf-8")
    about = {"kava": {"source": GEMINI, "voice": "computer-Leda", "uk": word}}
    reasons = sound.word_reasons(path, about)
    page = read(tmp_path, PAGE.format(more=GEMINI_CREDIT).replace("ка́ва", word))
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (says(sound.vowels.letters(text)) for _, text in rows))
    facts = sound.listen(page, tmp_path, {}, about)
    address = "/audio/a1/lesson-01/kava.mp3"

    def rejected() -> bool:
        return any(f.place == address for f in sound.sound_faults(page, tmp_path, facts, about, [], reasons=reasons))

    assert rejected() is needs_measurement
    monkeypatch.setitem(sound.vowels.UNMEASURED, facts[address]["sha256"], sound.vowels.letters(word))
    assert not rejected()  # proven for exactly this file and word
    monkeypatch.setitem(sound.vowels.UNMEASURED, facts[address]["sha256"], "вода")
    assert rejected() is needs_measurement
    monkeypatch.delitem(sound.vowels.UNMEASURED, facts[address]["sha256"])
    facts[address]["vowels"] = [[1, 4.1, 12.0]]
    assert not rejected()
    facts[address]["word"] = word + "."  # the button has the full stop, the lesson's data has none
    assert not rejected()
    facts[address]["word"] = word.capitalize() + "!"
    assert not rejected()
    for other in ("?", "…", "..", "!!", "?!", "…."):
        facts[address]["word"] = word + other  # a question is not a statement
        assert rejected()
    facts[address]["word"] = word
    about["kava"]["uk"] = word.capitalize() + "!"  # the other way round
    assert not rejected()
    about["kava"]["uk"] = word + "?"  # the button still shows the statement
    assert rejected()
    facts[address]["word"] = word + "?!"  # one mark less would make them equal
    assert rejected()
    facts[address]["word"] = word
    about["kava"]["uk"] = word
    facts[address]["word"] = sound.vowels.letters(word) + ", " + word
    assert rejected()
    facts[address]["word"] = "вода́"
    assert rejected()
    facts[address]["word"] = word
    facts[address].update(said="мама", instead="мама", by=8.0)
    assert any(f.place == address for f in sound.said_faults(page, facts, about))
    path.write_text(VOICES + "kava\tвода́\tcomputer-Leda\twrong stress\t—\t—\n", encoding="utf-8")
    reasons = sound.word_reasons(path, about)
    assert rejected()


def conversation_take(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pause: int = 400, inside: int = 0):
    """Cut a real MP3 from synthetic speech with exact zeros at the indicated positions."""
    from tests.a1_course.test_takes import ASKS, LETTER, SAYS, WOMAN, Studio, job

    studio = Studio(tmp_path / "raw")
    name = "lesson-01-door"
    reply = [("До́бре.", WOMAN), inside / 1000, ("А ти як?", WOMAN)] if inside else [(SAYS, WOMAN)]
    studio.record(name + "-1", (ASKS, WOMAN), pause / 1000, *reply)
    raw = studio.folder / f"{name}-1.wav"
    samples = sound._samples(raw, takes.RATE)[0]
    start = round(1000 * (0.3 + LETTER * len(takes.letters(ASKS))))
    per_ms = takes.RATE // 1000
    for offset, length in [(start, pause), (start + pause + 350, inside)]:
        samples[per_ms * offset : per_ms * (offset + length)] = 0
    with wave.open(str(raw), "wb") as out:
        out.setparams((1, 2, takes.RATE, 0, "NONE", ""))
        out.writeframes((samples * 32767).astype("<i2").tobytes())
    take = job(name, ("Nina", ASKS), ("Olena", SAYS)) | {
        "lesson": "01", "file": raw.name, "sha256": hashlib.sha256(raw.read_bytes()).hexdigest(),
        "model": "voice", "way": "one take", "at": "2026-12-28",
    }
    (studio.folder / "recorded.jsonl").write_text(json.dumps(take) + "\n")
    monkeypatch.setattr(takes, "model", lambda: studio.hear)
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (says(text) for _, text in rows))
    audio = tmp_path / "audio/a1"
    [chosen] = takes.run([take], studio.folder, audio, studio.hear, {name: 1})
    assert chosen.chosen, chosen.faults
    rows, absent = recordings.take_rows(take, tmp_path)
    assert not absent
    whole = rows[-1]
    address = "/" + whole["file"]
    page = read(tmp_path, f'<button data-say="{address}">{ASKS} {SAYS}</button>')
    facts = sound.listen(page, tmp_path, {}, {})
    assert facts[address]["gap_ms"] >= 20
    return page, facts, address, whole, raw


@pytest.mark.parametrize("pause", [400, 700])
def test_pause_at_the_cut_survives_a_receipt_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pause: int) -> None:
    from tests.a1_course.test_check import ROW, TABLE, facts

    page, _, address, row, raw = conversation_take(tmp_path, monkeypatch, pause)
    folder = tmp_path / "lesson-01"
    folder.mkdir()
    public = tmp_path / "a1/lesson-01"
    public.mkdir(parents=True)
    (public / "index.html").write_bytes(page.path.read_bytes())
    (folder / recordings.REGISTER).write_bytes(recordings.register_bytes([row]))
    path = folder / "receipt.json"
    path.write_text(json.dumps({"ukrainian": {**facts(page.path), "phrases": []}}))
    course = SimpleNamespace(table={"lessons.tsv": [ROW], "words.tsv": TABLE}.__getitem__, LETTERS=[])
    monkeypatch.setattr(check, "tables", lambda: course)
    about = {Path(address).stem: {"source": sound.GEMINI, "voice": row["voice"], "uk": sound.recordings(page)[address]}}
    monkeypatch.setattr(check, "sources", lambda *_: about)
    monkeypatch.setenv("LEARN_UKRAINIAN_SERVER_ROLE", "main-server")
    root = str(tmp_path)
    args = ["1", "--dist", root, "--data", root, "--receipt-dir", root]
    check.main([*args, "--receipts", "--raw-dir", str(raw.parent)])
    saved = json.loads(path.read_text())
    assert check._has_valid_sound_check_run(1, saved)
    register = {row["file"]: row}
    receipt = saved["sound"]
    proof = receipt[address]["raw_pauses"]
    assert proof["raw_sha256"] == hashlib.sha256(raw.read_bytes()).hexdigest()
    assert proof["pauses"][0]["length_ms"] == pause
    assert sound.join_faults(page, tmp_path, receipt, register) == []
    proof["pauses"][0]["start_ms"] += pause
    assert sound.join_faults(page, tmp_path, receipt, register)


@pytest.mark.parametrize(("early", "late", "allowed"), [(5, 5, True), (10, 0, False), (0, 10, False)])
def test_a_proven_pause_may_extend_one_frame_at_each_edge(
    monkeypatch: pytest.MonkeyPatch, early: int, late: int, allowed: bool
) -> None:
    # After 50 ms of trimming, the raw pause from 150 to 550 ms falls at 100 to 500 ms in the MP3.
    samples = numpy.ones(sound.GAP_RATE)
    samples[(100 - early) * 24 : (500 + late) * 24] = 0
    monkeypatch.setattr(sound, "_samples", lambda path, rate: [samples])
    pause = {"start_ms": 150, "length_ms": 400, "cut_ms": 350}
    proof = {"raw_sha256": "raw", "trim_ms": 50, "pauses": [pause]}
    assert sound._proven_pauses(Path("conversation.mp3"), proof, "raw") is allowed


@pytest.mark.parametrize(("pause", "inside"), [(800, 0), (400, 200)], ids=["too-long", "also-inside-line"])
def test_a_cut_cannot_excuse_other_zeros(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pause: int, inside: int) -> None:
    page, facts, _, row, raw = conversation_take(tmp_path, monkeypatch, pause, inside)
    register = {row["file"]: row}
    recordings.prove_pauses(page, facts, register, raw.parent)
    assert sound.join_faults(page, tmp_path, facts, register)


@pytest.mark.parametrize("fault", ["absent", "wrong-checksum", "no-zeros"])
def test_renewal_must_reread_the_registered_raw_take(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    page, facts, address, row, raw = conversation_take(tmp_path, monkeypatch)
    register = {row["file"]: row}
    assert recordings.prove_pauses(page, facts, register, raw.parent) == []
    if fault == "absent":
        raw.rename(raw.with_suffix(".missing"))
    elif fault == "wrong-checksum":
        raw.write_bytes(raw.read_bytes() + b"extra")  # same audio, different bytes
    else:
        samples = numpy.frombuffer(raw.read_bytes(), dtype="<i2", offset=44).copy()
        samples[samples == 0] = 4
        raw.write_bytes(raw.read_bytes()[:44] + samples.tobytes())
        recorded = raw.parent / "recorded.jsonl"
        job = json.loads(recorded.read_text())
        row["raw_sha256"] = job["sha256"] = hashlib.sha256(raw.read_bytes()).hexdigest()
        recorded.write_text(json.dumps(job) + "\n")
    assert recordings.prove_pauses(page, facts, register, raw.parent)
    assert "raw_pauses" not in facts[address]
    assert sound.join_faults(page, tmp_path, facts, register)


@pytest.mark.parametrize("fault", ["no-row", "phrase", "other-raw", "other-mp3", "no-proof"])
def test_ci_requires_both_checksums_and_a_whole_conversation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fault: str) -> None:
    page, facts, address, row, raw = conversation_take(tmp_path, monkeypatch)
    register = {row["file"]: row}
    assert recordings.prove_pauses(page, facts, register, raw.parent) == []
    if fault == "no-row":
        register.clear()
    elif fault == "phrase":
        row["way"] = "phrase"
    elif fault == "other-raw":
        row["raw_sha256"] = "c" * 64
    elif fault == "other-mp3":
        row["sha256"] = "d" * 64
    else:
        del facts[address]["raw_pauses"]
    assert sound.join_faults(page, tmp_path, facts, register)


def test_internal_silence_is_measured_once_per_file(
    tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A join inside a file must fail even when the file has the same name as a previously checked whole take."""
    page = read(tmp_path, PAGE.format(more=""))
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (says(text) for _, text in rows))
    facts = sound.listen(page, tmp_path, {}, {})
    address = "/audio/a1/lesson-01/kava.mp3"
    assert facts[address]["gap_ms"] == 0
    with monkeypatch.context() as patch:
        patch.setattr(sound, "measure", lambda path: pytest.fail("decoded the same recording again"))
        assert sound.listen(page, tmp_path, facts, {}) == facts
    path = folder / "kava.mp3"
    with wave.open(str(path), "rb") as source:
        samples = source.readframes(source.getnframes())
        params = source.getparams()
    with wave.open(str(path), "wb") as target:
        target.setparams(params)
        target.writeframes(samples + samples)
    renewed = sound.listen(page, tmp_path, facts, {})
    assert renewed[address]["gap_ms"] >= 20
    assert any(f.place == address and "silence" in f.reason for f in sound.join_faults(page, tmp_path, renewed))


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
        (lambda folder: tone(folder / "chai.mp3"), "", "chai.mp3: is on the site, but no lesson plays it"),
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
    ("use", "played"),
    [
        ('<button data-say="{}">чай</button>', True),
        (island("Quiz", {"sound": {"url": "{}", "text": "чай"}}), True),
        ('<a href="{}">чай</a>', False),
        ('<button data-say="{}.mp3">чай</button>', False),
    ],
)
def test_a_recording_that_another_lesson_plays_is_in_use(
    use: str, played: bool, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a lesson is refused because a later one uses its recording, or a file that no lesson plays stays
    on the site because another page names it."""
    tone(folder / "chai.mp3")
    other = tmp_path / "a1/lesson-04/index.html"
    other.parent.mkdir(parents=True)
    body = use.replace("{}", "/audio/a1/lesson-01/chai.mp3")
    other.write_text(f"<main><h1>In the shop</h1>{body}</main>", encoding="utf-8")
    assert ("lesson-01/chai.mp3" not in faults(tmp_path, monkeypatch)) is played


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


def test_either_voice_saying_i_for_y_stops_a_conversation(tmp_path: Path) -> None:
    """A clear exchange needs no listener, but either voice saying і for и must stop the lesson."""
    address, text = "/conversation.mp3", "Ми. Ви."
    page = read(tmp_path, f'<button data-say="{address}">{text}</button>')
    about = {"conversation": {"source": GEMINI, "voice": "computer-Leda and computer-Puck"}}
    # Two и from conversation-lesson-03-your-name, then stressed і from no-this-is-nina and andrii-hi.
    for first, last, faults in [
        ((4.40, 13.74), (4.10, 12.09), 0),
        ((2.89, 16.14), (4.10, 12.09), 1),
        ((4.40, 13.74), (2.94, 14.03), 1),
        ((2.89, 16.14), (2.94, 14.03), 2),
    ]:
        heard = says(sound.vowels.letters(text), word=text, vowels=[[1, *first], [4, *last]]) | {"text": text}
        assert len(sound.said_faults(page, {address: heard}, about)) == faults


@pytest.mark.parametrize("name", ["Achird", "Umbriel", "Achernar", "Laomedeia", "Autonoe", "Aoede"])
def test_a_credited_new_voice_needs_a_listener_without_a_reference_for_i(tmp_path: Path, name: str) -> None:
    """Defect class: the course rejects the two credited voices or silently clears и without the і of the new one."""
    address, text = "/conversation.mp3", "Ми. Ви."
    voice = f"computer-{name} and computer-Gacrux"
    body = f'<button data-say="{address}">{text}</button>'
    body += f'<p>A computer-made voice from <a href="{GEMINI}">Google Gemini</a>, {name} and Gacrux.</p>'
    page = read(tmp_path, body)
    about = {"conversation": {"source": GEMINI, "voice": voice}}
    heard = says(sound.vowels.letters(text), word=text, vowels=[[1, 4.40, 13.74], [4, 4.10, 12.09]]) | {"text": text}
    assert sound._credited(page, GEMINI, voice)
    wrong, doubtful = sound.sound_verdicts(page, {address: heard}, about)
    assert not wrong and len(doubtful) == 1 and voice in doubtful[0][1]
    assert f"to measure computer-{name}, " in doubtful[0][1] and sound.vowels.MEASURE in doubtful[0][1]
    assert sound.said_faults(page, {address: heard | {"listened": True, "listener": "Olena"}}, about) == []


def test_credits_for_a_whole_conversation_name_both_voices(tmp_path: Path) -> None:
    voice = "computer-Leda and computer-Puck"
    start = f'<p>A computer-made voice from <a href="{sound.GEMINI}">Google Gemini</a>'
    assert sound._credited(read(tmp_path, f"{start}, Leda and Puck.</p>"), sound.GEMINI, voice)
    assert not sound._credited(read(tmp_path, f"{start}, Leda.</p>"), sound.GEMINI, voice)


def test_only_the_proven_file_may_begin_with_its_first_sound(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a proof for one whole take lets another file, or a new cut of it, begin in the middle of a word."""
    monkeypatch.setattr(sound, "WHOLE_STARTS", {"a" * 64: -22.4})
    fact = {"seconds": 2.0, "wait": 0.0, "loudness": -19.0, "edge": -22.4, "sha256": "a" * 64}
    assert sound.recording_faults(fact, -19.0) == []
    for other in ({"sha256": "b" * 64}, {"edge": -12.0}):
        assert sound.recording_faults(fact | other, -19.0) == ["is cut: it begins or ends in the middle of the sound"]


def test_a_voice_made_for_the_course_is_credited_as_such(tmp_path: Path) -> None:
    """Defect class: a voice without a name passes with no credit, or the page has to print its identifier."""
    voice = "computer-Achird and computer-voice_h5mqoljvmpq9"
    start = f'<p>The computer-made voices are from <a href="{sound.GEMINI}">Google Gemini</a>. Achird plays Nazar.'
    assert not sound._credited(read(tmp_path, f"{start}</p>"), sound.GEMINI, voice)
    assert sound._credited(read(tmp_path, f"{start} Olha has a voice made for this course.</p>"), sound.GEMINI, voice)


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


COMPUTER_CREDIT = (
    f'<p>A computer-made <b>voice</b> from <a href="{sound.COMPUTER}">free voices</a> '
    '<a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a></p>'
)


@pytest.mark.parametrize(
    ("text", "more", "reason"),
    [
        ("Це ка́ва.", COMPUTER_CREDIT, ""),
        ("ка́ва", COMPUTER_CREDIT, "is a single word in a computer-made voice"),
        ("Це ка́ва.", COMPUTER_CREDIT.replace("computer-made", "clear"), "its source or licence is not named"),
    ],
)
def test_a_computer_reads_only_whole_lines_and_is_named(
    text: str, more: str, reason: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a computer reads a word that a person could read, or the page does not say that it is a computer."""
    monkeypatch.setitem(globals(), "PAGE", PAGE.replace(">ка́ва<", f">{text}<"))
    found = faults(tmp_path, monkeypatch, more, sound.COMPUTER)
    assert reason in found if reason else found == ""


@pytest.mark.parametrize(("says", "alone"), [("Я з Кана́ди.", False), ("Так!", False), ("Кана́да", True), ("", True)])
def test_the_whole_answer_of_a_pair_is_known_from_the_data(says: str, alone: bool, tmp_path: Path) -> None:
    """Defect class: the right side of a pair is taken for the text of its whole answer, so that a good recording says
    two different things; or a computer voice reads a single word there."""
    address = "/audio/a1/lesson-01/ya.mp3"
    match = f"""<astro-island opts='{{"name":"MatchUpAloud"}}' props='{{"whole":[0,{{"з Кана́ди":[0,"{address}"]}}]}}'></astro-island>"""
    page = read(tmp_path, match)
    assert sound.recordings(page) == {address: ""}
    about = {"ya": {"source": sound.COMPUTER, "voice": "computer-nina", "uk": says}}
    found = "\n".join(map(str, sound.sound_faults(page, tmp_path, {}, about, [])))
    assert ("is a single word in a computer-made voice" in found) == alone
    shown = read(tmp_path, f'{match}<button data-say="{address}">Я з Кана́ди.</button>')
    assert sound.recordings(shown) == {address: "Я з Кана́ди."}


KAVA = '<button data-say="/audio/a1/lesson-01/kava.mp3">{}</button>'
GEMINI = "https://ai.google.dev/gemini-api/docs/speech-generation"
GEMINI_CREDIT = f'<p>Leda, a computer-made <b>voice</b> from <a href="{GEMINI}">Google Gemini</a></p>'


@pytest.mark.parametrize(
    ("text", "more", "reason"),
    [
        ("Це ка́ва.", GEMINI_CREDIT, ""),
        ("Це ка́ва.", GEMINI_CREDIT.replace("Leda", "Orus"), "its source or licence is not named"),
        ("ка́ва", GEMINI_CREDIT, "is a single word in a computer-made voice"),
        ("Це ка́ва.", GEMINI_CREDIT.replace("computer-made", "clear"), "its source or licence is not named"),
        ("Добра́ніч!", GEMINI_CREDIT, ""),
        ("«Добра́ніч»!", GEMINI_CREDIT, ""),
        ("До́бре.", GEMINI_CREDIT, ""),
        ("Добра́ніч", GEMINI_CREDIT, "is a single word in a computer-made voice"),
        ("вай-фа́й", GEMINI_CREDIT, "is a single word in a computer-made voice"),
        ("Добра́ніч!", f"{GEMINI_CREDIT}{KAVA.format('добра́ніч')}", "is a single word in a computer-made voice"),
    ],
)
def test_gemini_requires_the_named_computer_voice_and_a_whole_line(
    text: str, more: str, reason: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a computer reads a word that a person could read, or the page does not say that it is a computer."""
    monkeypatch.setitem(globals(), "PAGE", PAGE.replace(">ка́ва<", f">{text}<"))
    found = faults(tmp_path, monkeypatch, more, GEMINI, voice="computer-Leda")
    assert reason in found if reason else found == ""


KAVA_URL = "/audio/a1/lesson-01/kava.mp3"
TALK = f"""<astro-island opts='{{"name":"DialogueBox"}}'
  props='{{"exchanges":[1,[[0,{{"text":[0,"Так"],"audioUrl":[0,"{KAVA_URL}"]}}]]]}}'></astro-island>"""
QUOTED = f"""<astro-island opts='{{"name":"Quiz"}}' props='{{"sound":[0,{{"text":[0,"Так"],"url":[0,"{KAVA_URL}"]}}]}}'></astro-island>"""
TYPED = QUOTED.replace("Quiz", "TypeWords")
ORDERED = f"""<astro-island opts='{{"name":"Order"}}' props='{{"sounds":[0,{{"Так":[0,"{KAVA_URL}"]}}]}}'></astro-island>"""
IN_TABLE = f"<table><tr><td>Host</td><td>{KAVA.format('Так')}</td><td>Yes</td></tr></table>"


@pytest.mark.parametrize(
    ("more", "reason"),
    [
        (TALK, ""),
        (IN_TABLE, ""),
        (IN_TABLE + QUOTED, ""),
        (IN_TABLE + TYPED, ""),
        (IN_TABLE + ORDERED, ""),
        (IN_TABLE + QUOTED.replace("Quiz", "StressWords"), "is a single word"),  # an exercise about a word
        *((quote, "is a single word") for quote in (QUOTED, TYPED, ORDERED)),  # they quote nobody
        (TALK + KAVA.format("Так"), "is a single word"),  # a word card beside the conversation
        (IN_TABLE + IN_TABLE.replace("</button>", "</button> <b>ка́ва</b>"), "is a single word"),  # a part of another turn
        (IN_TABLE.replace("Host", ""), "is a single word"),  # nobody speaks
        (IN_TABLE.replace("Yes", ""), "is a single word"),
        (IN_TABLE.replace("<table>", "<table><tr><th>Word</th></tr>"), "is a single word"),  # a table of words
    ],
)
def test_a_computer_reads_one_word_only_as_a_turn_of_a_conversation(
    more: str, reason: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a whole turn without a closing mark is refused, or a single word elsewhere shares its exception."""
    monkeypatch.setitem(globals(), "PAGE", PAGE.replace(">ка́ва<", ">Так!<"))
    found = faults(tmp_path, monkeypatch, GEMINI_CREDIT + more, GEMINI, voice="computer-Leda")
    assert reason in found if reason else found == ""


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


VOICES = "file\ttext\tspeaker\toriginal\n"
EXIT = [("ви́хід", "the и sounds like і")]
BUTTON = '<button data-say="/audio/a1/lesson-01/sut.mp3"{}>{}</button>'


@pytest.mark.parametrize(
    ("rows", "words"),
    [
        ("exit\tви́хід\tno recording\tthe и sounds like і\nkava\tка́ва\tAnna Ohoiko\thttps://example.org/kava.mp3\n", EXIT),
        ("\tви́хід\tno recording\t\n", [("ви́хід", "")]),  # a row without a reason is not lost: it is a fault
        ("no recording\tви́хід\t\tthe и sounds like і\n", []),  # in another column it excuses nothing
        ('\tви́хід\tno recording\t"и" sounds like і\n', [("ви́хід", '"и" sounds like і')]),  # the file is no CSV
        ("\tви́хід\tno recording\t\n\tви́хід\tno recording\tnoisy\n", [("ви́хід", ""), ("ви́хід", "noisy")]),  # each row counts
    ],
)
def test_the_words_without_a_recording_are_read_from_the_voices_table(
    rows: str, words: list[tuple[str, str]], tmp_path: Path
) -> None:
    """Defect class: a row in the wrong form excuses a word, or a right row is not found."""
    assert sound.without_recording(tmp_path / "voices.tsv") == []
    (tmp_path / "voices.tsv").write_text(VOICES + rows, encoding="utf-8")
    assert sound.without_recording(tmp_path / "voices.tsv") == words


def test_only_a_reasoned_fileless_sentence_can_stay_in_print(tmp_path: Path) -> None:
    voices = tmp_path / "voices.tsv"
    line = "Ка́ва, вода́!"
    for file, reason, allowed in [("", "joined", True), ("joined.mp3", "joined", False), ("", " ", False)]:
        voices.write_text(VOICES + f"{file}\t{line}\tno recording\t{reason}\n", encoding="utf-8")
        quiet = sound.printed_only(sound.without_recording(voices))
        assert quiet(line) is allowed
        assert not any(map(quiet, ("Ка́ва", "вода́", "Ка́ва, вода́?", "Ка́ва, вода́! Ка́ва!")))
    assert not sound.printed_only([("Ка́ва!", "joined")])("Ка́ва!")


def test_sentence_row_allows_recorded_words_but_neither_missing_words_nor_a_stale_row(
    tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    line = "Ка́ва, вода́!"
    silent = [(line, "joined")]
    assert faults(tmp_path, monkeypatch, f"<p>{line}</p>", silent=silent) == ""
    assert faults(tmp_path, monkeypatch, "<p>Ка́ва, вода́?</p>", silent=silent)
    assert faults(tmp_path, monkeypatch, f"<p>{line}</p>", silent=silent * 2)
    assert faults(tmp_path, monkeypatch, f"<p>{line}</p>", silent=[(line, "")])
    assert "plays" in faults(tmp_path, monkeypatch, f"<p>{line}</p>" + BUTTON.format("", line), silent=silent)
    assert "“сир” has no recording" in faults(
        tmp_path, monkeypatch, "<p>Ка́ва, сир!</p>", silent=[("Ка́ва, сир!", "joined")]
    )


def test_a_shared_button_cannot_hide_playback_of_the_printed_variant(tmp_path: Path) -> None:
    """The first label for a recording can mask a different final mark on a later button."""
    path = tmp_path / "index.html"
    buttons = BUTTON.format("", "Ка́ва, вода́?") + BUTTON.format("", "Ка́ва, вода́!")
    path.write_text(f"<main><p>Ка́ва, вода́!</p>{buttons}</main>", encoding="utf-8")
    faults = sound._silent_faults(read_page(path, 1), [("Ка́ва, вода́!", "joined")], {})
    assert [place for place, _ in faults] == ["/audio/a1/lesson-01/sut.mp3"]


def test_a_word_in_the_voices_table_may_stand_without_a_recording(
    tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a word that nobody has recorded well stops the lesson, or its row excuses other words too."""
    assert "“вихід” has no recording" in faults(tmp_path, monkeypatch, "Ви́хід")
    assert faults(tmp_path, monkeypatch, "Ви́хід", silent=EXIT) == ""
    others = faults(tmp_path, monkeypatch, "Ви́хід, вхід, ви́ходу", silent=EXIT)
    assert "“вхід” has no recording" in others and "“виходу” has no recording" in others and "“вихід”" not in others
    table = [{"lesson": 1, "word": "я", "also": ""}]
    assert faults(tmp_path, monkeypatch, "Я", table=table, silent=[("я", "too short")]) == ""


@pytest.mark.parametrize(
    ("text", "silent", "missing"),
    [
        ("Я живу́ в Ки́єві", [], ["в"]),
        ("Я живу́ в Ки́єві", ["у"], ["в"]),  # the row of lesson 5 that the review tried
        ("Я живу́ в Ки́єві", ["в"], []),
        ("Живу́ в Ки́єві, у шко́лі", ["в"], ["у"]),
        ("Живу́ в Ки́єві, у шко́лі", ["в", "у"], []),
        ("Ки́їв", ["у"], ["в"]),  # the word is not on the page at all
        ("Я живу́ в Ки́єві, <button data-say='/audio/a1/lesson-01/sut.mp3'>у шко́лі</button>", [], ["в"]),
        ("Я живу́ в Ки́єві, <button data-say='/audio/a1/lesson-01/sut.mp3'>у шко́лі</button>", ["в"], []),
        *((f"Я {text} <button data-say='/audio/a1/lesson-01/sut.mp3'>у шко́лі</button>", [], ["в"])
          for text in ("в «Шко́лі»", "в “Шко́лі”", "в (нові́й) шко́лі", "<b>в</b> <i>Ки́єві</i>")),
        *((f"Я в {mark}<button data-say='/audio/a1/lesson-01/sut.mp3'>шко́лі</button>, у шко́лі "
           "<button data-say='/audio/a1/lesson-01/sut.mp3'>у шко́лі</button>", [], ["в"]) for mark in "«(["),
        ("В — вели́ка. <button data-say='/audio/a1/lesson-01/sut.mp3'>у шко́лі</button>", [], []),  # the label of a letter
        ("The letters в, г. <button data-say='/audio/a1/lesson-01/sut.mp3'>у шко́лі</button>", [], []),  # “в” is a letter here
    ],
)
def test_a_row_for_one_form_does_not_excuse_the_other(
    text: str, silent: list[str], missing: list[str], tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a row for «у», or a recording of it, excuses the «в» that the learner reads and never hears."""
    tone(folder / "sut.mp3")
    table = [{"lesson": 1, "word": "в", "also": "у"}]
    found = faults(tmp_path, monkeypatch, text, table=table, silent=[(word, "too short") for word in silent])
    assert [line for line in found.splitlines() if "word table" in line] == [
        f"lesson 1: word table: “{form}” is new in this lesson, and no recording says it" for form in missing
    ]


@pytest.mark.parametrize("button", [("", "ви́хід"), ("", "Ви́хід!"), (' aria-label="Play ви́хід"', "")])
def test_no_button_plays_a_word_without_a_recording(
    button: tuple[str, str], tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: the table says that a word has no recording, and the learner hears one that nobody approved."""
    tone(folder / "sut.mp3")
    assert faults(tmp_path, monkeypatch, BUTTON.format(*button)) == ""
    assert "sut.mp3: plays “ви́хід”, but voices.tsv says" in faults(
        tmp_path, monkeypatch, BUTTON.format(*button), silent=EXIT
    )


@pytest.mark.parametrize(("label", "uk"), [("Тут ви́хід!", ""), ("Play", "Тут ви́хід!")])
def test_a_whole_line_may_hold_a_word_without_a_recording(label: str, uk: str, tmp_path: Path) -> None:
    """Defect class: a lesson that prints a word nobody says well alone may not play any line with that word."""
    (tmp_path / "index.html").write_text(PAGE.format(more=BUTTON.format("", label)), encoding="utf-8")
    about = {"sut": {"source": ANNA, "voice": "anna", "uk": uk}}
    assert sound._silent_faults(read_page(tmp_path / "index.html", 1), EXIT, about) == []


def test_a_hidden_word_without_a_recording_is_not_played(tmp_path: Path) -> None:
    """Defect class: an exercise hides the word that its button plays, and the check looks only at the label."""
    (tmp_path / "index.html").write_text(PAGE.format(more=BUTTON.format("", "Play")), encoding="utf-8")
    page = read_page(tmp_path / "index.html", 1)
    about = {"sut": {"source": ANNA, "voice": "anna", "uk": "ви́хід"}}
    assert [place for place, _ in sound._silent_faults(page, EXIT, about)] == ["/audio/a1/lesson-01/sut.mp3"]


@pytest.mark.parametrize(
    ("silent", "reason"),
    [
        ([(f"сло́во{letter}", "no good take") for letter in "абвгде"], "6 words have no recording; a lesson may have 5"),
        ([("ви́хід", "")], "“ви́хід” has no recording, and the column “original” gives no reason"),
        ([("ви́хід тут", "no good take")], "“ви́хід тут” is not one word"),
        ([("", "no good take")], "“” is not one word"),
        ([("ви́хід", "no good take"), ("ВИ́ХІД", "no good take")], "“вихід” stands in 2 rows; each form has one"),
        ([("ви́хід", ""), ("ви́хід", "no good take")], "“ви́хід” has no recording, and the column “original” gives no reason"),
    ],
)
def test_words_without_a_recording_have_a_limit_and_a_reason(
    silent: list[tuple[str, str]], reason: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: the exception grows until the lesson is silent, or nobody can see why a word has no sound."""
    assert reason in faults(tmp_path, monkeypatch, silent=silent)
    assert faults(tmp_path, monkeypatch, silent=[(f"сло́во{letter}", "no good take") for letter in "абвгд"]) == ""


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
    found = {name: item["source"] for name, item in sound.sources(page, data, SITE).items()}
    assert found == known
    faults = "\n".join(map(str, sound.sound_faults(page, tmp_path, {}, sound.sources(page, data, SITE), [])))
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
        f"export const recordings = {{ kava: {{ source: '{FILE}', voice: 'halia', uk: 'ка́ва' }} }};",
        encoding="utf-8",
    )
    assert sound.sources(page, data, SITE) == {"kava": {"source": FILE, "voice": "halia", "uk": "ка́ва"}}


def quiz(*questions: tuple[list[str], list[tuple[str, str]]]) -> str:
    """An exercise whose questions have these options and play these recordings: (file, word)."""
    items = [
        [0, {"options": [1, [[0, {"text": [0, option]}] for option in options]], "sounds": [1, [
            [0, {"url": [0, f"/{name}.mp3"], "text": [0, word]}] for name, word in played]]}]
        for options, played in questions
    ]  # fmt: skip
    props = escape(json.dumps({"questions": [1, items]}, ensure_ascii=False), quote=True)
    return f"""<h2>Exercise 1. Words</h2><astro-island opts='{{"name":"Quiz"}}' props="{props}"></astro-island>"""


def verdicts(tmp_path: Path, more: str, voices: dict[str, str], **change: dict) -> tuple[list, list]:
    (tmp_path / "index.html").write_text(f"<main><h1>Hello!</h1>{more}</main>", encoding="utf-8")
    page = read_page(tmp_path / "index.html", 1)
    about = {name: {"source": ANNA, "voice": voice, "uk": ""} for name, voice in voices.items()}
    facts = {
        address: {"text": text, "word": text} | says(text) | change.get(Path(address).stem, {})
        for address, text in sound.recordings(page).items()
    }
    return sound.sound_verdicts(page, facts, about)


DIM, DYM, NI = ("dim", "дім"), ("dym", "дим"), ("ni", "ні")
NEAR = {"dim": {"vowels": [[1, 3.0, 15.0]]}, "dym": {"vowels": [[1, 3.0, 14.7]]}}


@pytest.mark.parametrize(
    "questions",
    [
        [(["house", "smoke"], [DYM]), (["smoke", "house"], [DIM])],  # the pictures of two questions
        [(["дім", "дим"], [DIM, DYM])],
    ],
)
def test_two_words_of_an_exercise_must_be_told_apart(questions: list, tmp_path: Path) -> None:
    """Defect class: an exercise asks which of two words is heard, and the two recordings sound the same."""
    voices = {"dim": "olia", "dym": "olia"}
    wrong, _ = verdicts(tmp_path, quiz(*questions), voices, **NEAR)
    assert wrong == [
        ("/dim.mp3", "“дім” and “дим” must be told apart by ear, but their vowels are only 0.3 Bark apart")
    ]
    apart = NEAR | {"dym": {"vowels": [[1, 3.8, 13.0]]}}
    wrong, doubtful = verdicts(tmp_path, quiz(*questions), voices, **apart)
    assert not wrong and [address for address, _ in doubtful] == ["/dym.mp3"]
    assert verdicts(tmp_path, quiz(*questions), {"dim": "anna", "dym": "anna"}, **apart) == ([], [])
    assert "one speaker does not say both" in verdicts(tmp_path, quiz(*questions), {"dim": "olia"}, **apart)[0][0][1]


def test_words_of_different_exercises_are_not_compared(tmp_path: Path) -> None:
    """Defect class: a good lesson is stopped because two speakers say “ні” and “не” in two separate exercises."""
    page = quiz((["він", "ні"], [NI])) + quiz((["не", "де"], [("ne", "не")]))
    assert verdicts(tmp_path, page, {"ni": "anna", "ne": "halia"}) == ([], [])


def test_a_person_settles_a_doubt_and_not_a_wrong_recording(tmp_path: Path) -> None:
    """Defect class: a doubt is lost, comes back after a person listened, or a wrong recording is waved through."""
    page = '<button data-say="/dim.mp3">дім</button> <button data-say="/dym.mp3">дим</button>'
    change = {"dim": {"by": 1.0, "instead": "дем"}, "dym": {"by": 6.0, "instead": "дім"}}
    wrong, doubtful = verdicts(tmp_path, page, {}, **change)
    assert wrong == [("/dym.mp3", "says “дім”, not “дим”")]
    assert doubtful == [("/dim.mp3", "says “дем”, not “дім”")]
    listened = {name: fact | {"listened": True, "listener": "listener-A"} for name, fact in change.items()}
    assert verdicts(tmp_path, page, {}, **listened) == (wrong, [])


THANKS = '<button data-say="/thanks.mp3">Дя́кую! До поба́чення!</button>'
KNOWN_FILE = next(iter(sound.vowels.MISHEARD))


@pytest.mark.parametrize(
    ("file", "stress", "heard"),
    [
        (KNOWN_FILE, [[1, 3, 24.0]], []),  # дяку́ю, the known mistake
        ("0" * 64, [[1, 3, 24.0]], ["дяку́ю до"]),  # a file put in its place, under the same name and speaker
        (KNOWN_FILE, [[1, 4, 24.0]], ["дякую́ до"]),  # another mistake in the same word
        (KNOWN_FILE, [[1, 3, 24.0], [12, 10, 5.0]], ["до по́бачення"]),  # another word of the same recording
    ],
)
def test_only_the_known_mistake_in_a_known_recording_needs_no_person(
    file: str, stress: list, heard: list[str], tmp_path: Path
) -> None:
    """Defect class: a lesson waits for a person to hear a proven recording, or the exception hides a wrong stress."""
    change = {"sha256": file, "stress": stress}
    wrong, doubtful = verdicts(tmp_path, THANKS, {"thanks": "anna"}, thanks=change)
    assert not wrong
    assert len(doubtful) == len(heard) and all(part in reason for part, (_, reason) in zip(heard, doubtful, strict=True))
    fact = {"text": "Дя́кую! До поба́чення!", "word": "Дя́кую! До поба́чення!"} | says("дякую до побачення", **change)
    assert len(sound.stress_notes({"/thanks.mp3": fact})) == len(stress) - len(heard)  # said once, never lost


@pytest.mark.parametrize(("file", "distance", "doubts"), [(None, 0.4, 0), ("0" * 64, 0.4, 1)])
def test_a_known_vowel_beside_y_needs_no_person(file: str | None, distance: float, doubts: int, tmp_path: Path) -> None:
    """Defect class: a lesson waits for a person to hear a proven «и» beside «й», or another file passes in its place."""
    known, words = next(iter(sound.vowels.NEAR_Y.items()))
    i_of_anna = sound.vowels.VOICES["anna"]
    change = {"sha256": file or known, "said": words, "vowels": [[2, i_of_anna[0] + distance, i_of_anna[1]]]}
    page = '<button data-say="/which.mp3">Яки́й? Яка́? Яке́? Які́?</button>'
    wrong, doubtful = verdicts(tmp_path, page, {"which": "anna"}, which=change)
    assert not wrong and len(doubtful) == doubts
    fact = says(words, **change) | {"word": "Яки́й? Яка́? Яке́? Які́?"}
    assert len(sound.stress_notes({"/which.mp3": fact})) == 1 - doubts  # said once, never lost


ASK, PUCK = "Чи це мій зо́шит?", "Як вас зва́ти?"
EXTRA = {"by": -8.4, "away": 0.71, "instead": "як ваз звати"}  # the model writes a sound more, and knows no better spelling


@pytest.mark.parametrize(
    ("label", "change", "wrong", "doubts"),
    [
        (ASK, {}, 0, 0),  # the known mistake
        (ASK, {"sha256": "0" * 64}, 0, 1),  # a file put in its place, under the same name and speaker
        ("Чи це твій зо́шит?", {}, 0, 1),  # the same file under other words
        (ASK, {"instead": "чи це мій зошет"}, 0, 1),  # another sound in the same recording
        (ASK, {"by": 4.1}, 1, 0),  # the model is sure
        (ASK, {"away": 0.8, "said": "чи цей зошид"}, 0, 1),  # the recording is far from the whole line
        (PUCK, EXTRA, 0, 0),
        (PUCK, EXTRA | {"sha256": "0" * 64}, 0, 1),
        (PUCK, EXTRA | {"said": "а як вас звати"}, 0, 1),
        (PUCK, EXTRA | {"away": 3.1}, 1, 0),  # quite another line
    ],
)
def test_only_the_known_sound_in_a_known_recording_needs_no_person(
    label: str, change: dict, wrong: int, doubts: int, tmp_path: Path
) -> None:
    """Defect class: a lesson waits for a person to hear a proven recording, or the exception hides a wrong one."""
    row = sound.vowels.letters(PUCK if label == PUCK else ASK)
    known, heard = next((sha, heard) for sha, (words, heard) in sound.vowels.MISHEARD_SOUND.items() if words == row)
    fact = {"sha256": known, "said": heard, "instead": heard, "by": 0.6} | change
    page = f'<button data-say="/ask.mp3">{label}</button>'
    stops, doubtful = verdicts(tmp_path, page, {"ask": "anna"}, ask=fact)
    assert (len(stops), len(doubtful)) == (wrong, doubts)
    notes = sound.stress_notes({"/ask.mp3": says(sound.vowels.letters(label), **fact) | {"word": label}})
    assert len(notes) == 1 - wrong - doubts  # said once, never lost
    assert all(f"“{heard}”" in reason for _, reason in notes)


@pytest.mark.parametrize(("model", "table"), [("stress", "MISHEARD"), ("letter", "MISHEARD_SOUND"), ("sure letter", "MISHEARD_SURE")])
def test_each_recording_a_model_mishears_has_its_proof(model: str, table: str) -> None:
    """Defect class: a recording is excused from the check of its stress or sounds, and nobody can see why."""
    text = (check.COURSE / "README.md").read_text(encoding="utf-8")
    text = text.partition(f"Recordings the {model} model mishears:")[2]
    rows = [[cell.strip(" `") for cell in line.split("|")[1:-1]] for line in text.strip().split("\n\n")[0].splitlines()]
    excused = {(digest[:12], *words) for digest, words in getattr(sound.vowels, table).items()}
    if model == "stress":
        excused |= {(digest[:12], *words) for digest, *words in sound.vowels.MISHEARD_ALSO}
    assert sorted((row[1], row[2], "" if row[3] == "∅" else row[3]) for row in rows[2:]) == sorted(excused)
    assert all(len(row) == 6 and all(row) for row in rows)


def test_a_wrong_recording_stops_the_lesson(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: the check knows that a recording says something else, or may do so, and the lesson passes."""
    assert "kava.mp3: says “каза”, not “кава”" in faults(tmp_path, monkeypatch, by=8.0, instead="каза")
    assert "kava.mp3: a person must listen" in faults(tmp_path, monkeypatch, by=1.0, instead="каза")
    assert "kava.mp3" not in faults(tmp_path, monkeypatch, by=1.0, instead="каза", listened=True, listener="listener-A")


def test_a_receipt_without_sounds_is_old(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a lesson checked before this rule passes for ever, or its renewal forgets that a person listened."""
    assert "nobody has heard which sounds they say (1 of 2, such as " in faults(tmp_path, monkeypatch, word="")
    page = read_page(tmp_path / "index.html", 1)
    address, heard = "/audio/a1/lesson-01/kava.mp3", []
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (heard.append(t) or says(t) for _, t in rows))
    now = sound.listen(page, tmp_path, {}, {})
    old = {key: now[address][key] for key in ("text", "sha256", "seconds", "wait", "loudness", "edge")}
    assert [fault.place for fault in sound.said_faults(page, {address: old}, {})] == ["recordings"]
    heard.clear()
    without_stress = {key: value for key, value in now[address].items() if key != "stress"}
    assert [fault.place for fault in sound.said_faults(page, {address: without_stress}, {})] == ["recordings"]
    again = sound.listen(page, tmp_path, {**now, address: without_stress | {"listened": True, "listener": "listener-A"}}, {})
    assert (heard, again) == (["ка́ва"], now)  # whoever listened before did not know of the stress
    heard.clear()
    renewed = sound.listen(page, tmp_path, {**now, address: old | {"listened": True, "listener": "listener-A"}}, {})
    assert heard == ["ка́ва"]
    assert renewed == {**now, address: now[address] | {"listened": True, "listener": "listener-A"}}


def test_a_word_hidden_on_the_page_is_heard_too(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: “Which place do you hear?” hides the word, so nobody compares the recording with it."""
    (tmp_path / "index.html").write_text(PAGE.format(more=""), encoding="utf-8")
    hidden = PAGE.replace(">ка́ва</button>", ">Play</button>").format(more="")
    (tmp_path / "index.html").write_text(hidden, encoding="utf-8")
    page = read_page(tmp_path / "index.html", 1)
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (says(text) for _, text in rows))
    address, about = "/audio/a1/lesson-01/kava.mp3", {"kava": {"source": FILE, "voice": "halia", "uk": "ка́ва"}}
    facts = sound.listen(page, tmp_path, {}, about)
    assert facts[address]["word"] == "ка́ва"
    facts = sound.listen(page, tmp_path, {}, {})
    assert (address, "nothing says which words it has") in sound.sound_verdicts(page, facts, {})[1]


@pytest.mark.parametrize(
    ("label", "letter", "accepted"),
    [("А", "а", True), ("А", "о", False), ("И", "и", True), ("И", "і", False), ("І", "и", False)],
)
def test_the_label_of_a_vowel_button_stands_for_its_letter(
    label: str, letter: str, accepted: bool, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a measured vowel counts as not measured because the receipt has the label of its button, or the
    recording of one vowel stands for another."""
    path = tmp_path / "voices.tsv"
    path.write_text(VOICES + f"kava\t{letter}\tcomputer-Leda\tnone exists\t—\t—\n", encoding="utf-8")
    about = {"kava": {"source": GEMINI, "voice": "computer-Leda", "uk": letter}}
    page = read(tmp_path, PAGE.format(more=GEMINI_CREDIT).replace(">ка́ва</button>", f' aria-label="Play the vowel {label}"></button>'))
    heard = lambda rows: (says(sound.vowels.letters(text)) | {"vowels": [[0, 4.1, 12.0]]} for _, text in rows)  # noqa: E731
    monkeypatch.setattr(sound.vowels, "hear_all", heard)
    facts = sound.listen(page, tmp_path, {}, about)
    address = "/audio/a1/lesson-01/kava.mp3"
    assert facts[address]["word"] == f"Play the vowel {label}"
    found = sound.sound_faults(page, tmp_path, facts, about, [], reasons=sound.word_reasons(path, about))
    assert any(f.place == address and "no measured vowels" in f.reason for f in found) is not accepted


def test_a_full_stop_in_the_data_of_a_hidden_word_keeps_its_receipt(
    tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: a full stop taken out of the lesson's data makes a valid receipt old, or a new question mark does
    not."""
    page = read(tmp_path, PAGE.format(more=GEMINI_CREDIT).replace(">ка́ва</button>", ">Play</button>"))
    address, heard = "/audio/a1/lesson-01/kava.mp3", []
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (heard.append(t) or says(t) for _, t in rows))
    voices = tmp_path / "voices.tsv"

    def about(uk: str) -> dict[str, dict[str, str]]:
        voices.write_text(VOICES + f"kava\t{uk}\tcomputer-Leda\twrong stress\t—\t—\n", encoding="utf-8")
        return {"kava": {"source": GEMINI, "voice": "computer-Leda", "uk": uk}}

    def old(uk: str) -> list[str]:
        known = about(uk)
        reasons = sound.word_reasons(voices, known)
        found = sound.sound_faults(page, tmp_path, facts, known, [], reasons=reasons) + sound.said_faults(page, facts, known)
        return [f.reason for f in found if "renew its sound receipt" in f.reason or "nobody has heard" in f.reason]

    facts = sound.listen(page, tmp_path, {}, about("ка́ва."))
    assert facts[address]["word"] == "ка́ва."
    assert old("ка́ва.") == old("ка́ва") == []
    assert old("ка́ва?")
    for before, after in (("ка́ва.", "ка́ва"), ("ка́ва", "ка́ва."), ("Ка́ва!", "ка́ва"), ("ка́ва", "Ка́ва!")):
        facts = sound.listen(page, tmp_path, {}, about(before))
        moved = {f"/audio/a1/lesson-01/old-{n}.mp3": fact for n, fact in enumerate(facts.values())}
        heard.clear()
        assert sound.listen(page, tmp_path, facts, about(after)) == facts  # the stored facts stay as they are
        assert sound.listen(page, tmp_path, moved, about(after)) == facts
        assert after not in heard
    sound.listen(page, tmp_path, facts, about("ка́ва?"))
    assert "ка́ва?" in heard


def test_a_new_hidden_word_needs_a_person_again(tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a person listened for “ка́ва”; the lesson now says “ка́ша” of the same file, and nobody listens."""
    (tmp_path / "index.html").write_text(PAGE.replace(">ка́ва</button>", ">Play</button>").format(more=""), "utf-8")
    page, address = read_page(tmp_path / "index.html", 1), "/audio/a1/lesson-01/kava.mp3"
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (says(text) for _, text in rows))
    facts = sound.listen(page, tmp_path, {}, {"kava": {"uk": "ка́ва"}})
    facts[address]["listened"] = True
    assert sound.listen(page, tmp_path, facts, {"kava": {"uk": "ка́ва"}})[address]["listened"] is True
    assert "listened" not in sound.listen(page, tmp_path, facts, {"kava": {"uk": "ка́ша"}})[address]
    unknown = sound.listen(page, tmp_path, {}, {})
    unknown[address]["listened"] = True  # when nothing said which word it is
    assert "listened" not in sound.listen(page, tmp_path, unknown, {"kava": {"uk": "ка́ва"}})[address]


def test_a_recording_that_loses_its_word_is_doubtful(
    tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect class: the lesson no longer names a hidden word, and the old facts stop the check with an error."""
    (tmp_path / "index.html").write_text(PAGE.replace(">ка́ва</button>", ">Play</button>").format(more=""), "utf-8")
    page, address = read_page(tmp_path / "index.html", 1), "/audio/a1/lesson-01/kava.mp3"
    monkeypatch.setattr(sound.vowels, "hear_all", lambda rows: (says(text) for _, text in rows))
    facts = sound.listen(page, tmp_path, {}, {"kava": {"uk": "ка́ва"}})
    del facts[address]["stress"]
    assert [fault.place for fault in sound.said_faults(page, facts, {})] == ["recordings"]
    renewed = sound.listen(page, tmp_path, facts, {})
    assert (address, "nothing says which words it has") in sound.sound_verdicts(page, renewed, {})[1]


def test_the_stress_mark_is_found_wherever_it_stands(tmp_path: Path) -> None:
    """Defect class: a word stands on the page without its mark first, so nobody checks the stress of its recording."""
    buttons = [f'<button data-say="/kava.mp3">{text}</button>' for text in ("кава", "ка́ва", "ка́ва!", "кава")]
    (tmp_path / "index.html").write_text(f"<main><h1>Hello!</h1>{' '.join(buttons)}</main>", encoding="utf-8")
    assert sound.recordings(read_page(tmp_path / "index.html", 1)) == {"/kava.mp3": "ка́ва"}


def test_two_words_hidden_on_the_page_must_be_told_apart(tmp_path: Path) -> None:
    """Defect class: “Which one is smoke?” plays two recordings without their words, and nobody compares them."""
    page = quiz((["1", "2"], [("dim", "src"), ("dym", "src")]))
    words = {"dim": {"word": "дім"}, "dym": {"word": "дим"}}
    wrong, _ = verdicts(tmp_path, page, {"dim": "olia", "dym": "anna"}, **words)
    assert wrong == [("/dim.mp3", "“дім” and “дим” must be told apart by ear, but one speaker does not say both")]


@pytest.mark.parametrize(
    "changed", ["", "data/lesson-01/lesson.ts", "audio/a1/lesson-01/kava.mp3", "lesson-01/receipt.json"]
)
def test_a_waiting_lesson_fails_as_soon_as_it_changes(
    changed: str, tmp_path: Path, folder: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: an old lesson turns every other change red, or a changed lesson keeps its wrong recording."""
    (tmp_path / "index.html").write_text(PAGE.format(more=""), encoding="utf-8")
    (tmp_path / "a1/lesson-01").mkdir(parents=True)
    (tmp_path / "a1/lesson-01/index.html").write_text(PAGE.format(more=""), encoding="utf-8")
    for name in ("data/lesson-01/lesson.ts", "lesson-01/receipt.json"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("{}", encoding="utf-8")
    fault = Fault(1, "kava.mp3", "says “каза”, not “кава”")
    rows = {"lessons.tsv": [{"lesson": 1, "unit": 1}], "words.tsv": []}
    monkeypatch.setattr(check, "tables", lambda: SimpleNamespace(table=rows.__getitem__, LETTERS=[]))
    monkeypatch.setattr(check, "sources", lambda *_: {"kava": {"source": ANNA}, "voda": {"source": ANNA}})
    monkeypatch.setattr(check, "said_faults", lambda *_: [fault])
    for other in ("course_faults", "text_faults", "exercise_faults", "ukrainian_faults", "sound_faults", "lesson_faults",
                  "link_faults"):  # fmt: skip
        monkeypatch.setattr(check, other, lambda *_, **_options: [])
    now = check.fingerprint(1, tmp_path, tmp_path / "data", tmp_path)
    monkeypatch.setattr(check, "WAITING", {1: ("#1", now, {"voda.mp3": "says “вада”"})})
    if changed:
        with (tmp_path / changed).open("ab") as file:
            file.write(b" ")
    places = ["--dist", str(tmp_path), "--data", str(tmp_path / "data"), "--receipt-dir", str(tmp_path)]
    code, out = check.main(places), capsys.readouterr().out
    assert code == (1 if changed else 0)
    assert ("not passed, waits for #1" in out) is (not changed)
    assert str(fault) in out
    assert changed or "voda.mp3: says “вада”" in out


def test_the_waiting_list_gets_no_new_lesson() -> None:
    """Defect class: a new lesson with wrong recordings is waved through by a new entry instead of being repaired."""
    assert set(check.WAITING) <= {1}, "a new entry needs a decision of the owner of the course"


def test_case_S_c_weak_vowel_pair_needs_a_listener(tmp_path: Path) -> None:
    page = quiz((["one", "two"], [("a", "гриби́"), ("b", "греби́")]))
    wrong, doubtful = verdicts(tmp_path, page, {"a": "anna", "b": "anna"})
    assert not wrong and {addr for addr, _ in doubtful} == {"/a.mp3", "/b.mp3"}


def test_case_S_e_different_options_do_not_hide_two_speakers(tmp_path: Path) -> None:
    page = quiz((["house", "tree"], [DIM]), (["smoke", "fire"], [DYM]))
    wrong, _ = verdicts(tmp_path, page, {"dim": "anna", "dym": "halia"})
    assert wrong


def test_case_4_11_no_listener_means_the_doubt_is_still_open(tmp_path: Path) -> None:
    page = '<button data-say="/dim.mp3">дім</button>'
    fact = {"by": 1.0, "instead": "дем", "listened": True}
    for placeholder in (" ToDo ", "none", "n/a", "script", "checked", "TBD", "unknown", "script checked", "n.a.", "--", "x", "a"):
        assert verdicts(tmp_path, page, {}, dim={**fact, "listener": placeholder})[1]
    assert verdicts(tmp_path, page, {}, dim=fact)[1]
    assert not verdicts(tmp_path, page, {}, dim={**fact, "listener": "listener-A"})[1]


def test_case_S_e_plain_play_buttons_are_also_part_of_the_exercise(tmp_path: Path) -> None:
    page = '<h2>Exercise 1. Words</h2><button data-say="/dim.mp3">дім</button><button data-say="/dym.mp3">дим</button>'
    wrong, _ = verdicts(tmp_path, page, {"dim": "anna", "dym": "halia"})
    assert wrong
