"""The register of computer recordings must stop each file whose model nobody could tell later."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from scripts.a1_course import recordings, sound
from scripts.a1_course.page import read_page

HELLO, THANKS = "audio/a1/lesson-01/hello.mp3", "audio/a1/lesson-01/thanks.mp3"
ABOUT = {"hello": {"source": sound.GEMINI}, "thanks": {"source": sound.ANNA + "episode1/"}}
TAKE = {
    "file": "lesson-01-door-1.wav", "model": "model-new", "at": "2026-12-28T08:10:00Z", "sha256": "e" * 64,
    "way": "one take", "voices": {"Olena": "Leda", "Ivan": "Puck"}, "scene": "At the door.",
    "lines": [{"file": "hello", "speaker": "Ivan", "text": "Приві́т!", "style": "Glad to\nsee her."}],
}  # fmt: skip


@pytest.mark.parametrize(("peak", "end", "allowed"), [(2, 1970, True), (17, 1970, False), (2, 2095, False)])
def test_only_quiet_samples_join_the_zero_runs_at_a_cut(
    monkeypatch: pytest.MonkeyPatch, peak: int, end: int, allowed: bool
) -> None:
    """Lesson 6 has four MP3 gaps in one pause. A louder sample or a total over 700 ms breaks the proof."""
    import numpy

    raw = numpy.ones(24 * 2200)
    raw[24 * 1390 : 24 * end] = 0
    for at in (1510, 1675, 1755):
        raw[24 * at] = -peak / 32768 if at == 1675 else 2 / 32768
    mp3 = numpy.ones_like(raw)
    for start, length in [(1390, 120), (1515, 155), (1680, 75), (1760, 210)]:
        mp3[24 * start : 24 * (start + length)] = 0
    monkeypatch.setattr(sound, "_samples", lambda path, rate: [mp3])
    pauses = recordings._raw_pauses(raw, [1605])
    proof = {"raw_sha256": "raw", "trim_ms": 0, "pauses": pauses}
    assert sound._proven_pauses(Path("conversation.mp3"), proof, "raw") is allowed


def proven(monkeypatch: pytest.MonkeyPatch, raw: Any, mp3: Any, cut: int) -> bool:
    monkeypatch.setattr(sound, "_samples", lambda path, rate: [mp3])
    proof = {"raw_sha256": "raw", "trim_ms": 0, "pauses": recordings._raw_pauses(raw, [cut])}
    return sound._proven_pauses(Path("conversation.mp3"), proof, "raw")


@pytest.mark.parametrize(("cut", "allowed"), [(1380, True), (1330, False), (1610, True), (1660, False)])
def test_the_cut_may_lie_a_little_beside_the_zeros_of_the_raw_take(
    monkeypatch: pytest.MonkeyPatch, cut: int, allowed: bool
) -> None:
    """Defect class: silence of the raw take is called a join because the cut is 30 ms beside it, or any silence passes."""
    import numpy

    raw = numpy.ones(24 * 2200)
    raw[24 * 1410 : 24 * 1580] = 0
    assert proven(monkeypatch, raw, raw, cut) is allowed
    joined = raw.copy()
    joined[24 * 1700 : 24 * 1800] = 0  # silence that the raw take does not have
    assert not proven(monkeypatch, raw, joined, cut)


@pytest.mark.parametrize(("size", "rest", "allowed"), [(12, 1 / 24, True), (3, 15, True), (16, 20, True), (40, 1 / 24, False), (17, 15, False), (12, 25, False)])
def test_only_a_tiny_rest_joins_two_zero_runs(
    monkeypatch: pytest.MonkeyPatch, size: int, rest: float, allowed: bool
) -> None:
    """Defect class: lone samples of size 4 and 12 split the silence of a raw take, and the part without the cut counts
    as a join; or a louder or longer sound is taken for silence."""
    import numpy

    raw = numpy.ones(24 * 2200)
    raw[24 * 1400 : 24 * 1870] = 0
    mp3 = raw.copy()
    raw[24 * 1500 : 24 * 1500 + round(24 * rest)] = size / 32768
    raw[24 * 1750] = 4 / 32768
    assert proven(monkeypatch, raw, mp3, 1600) is allowed


def test_a_very_short_zero_run_between_two_tiny_rests_does_not_break_the_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: a 5 ms zero run is dropped before the runs are joined, so two tiny rests count as one hole of 35 ms
    and the silence of the raw take is called a join."""
    import numpy

    raw = numpy.ones(24 * 2200)
    raw[24 * 1120 : 24 * 1620] = 0
    mp3 = raw.copy()
    raw[24 * 1200 : 24 * 1215], raw[24 * 1220 : 24 * 1235] = 4 / 32768, 12 / 32768
    assert proven(monkeypatch, raw, mp3, 1400)
    raw[24 * 1220 : 24 * 1235] = 40 / 32768
    assert not proven(monkeypatch, raw, mp3, 1400)


def row(file: str, content: bytes, **changed: str) -> dict[str, str]:
    values = (file, hashlib.sha256(content).hexdigest(), "model-old", "Leda", "2026-12-27", "list", "Smile.", "a" * 64)
    return dict(zip(recordings.COLUMNS, values, strict=True)) | changed


def lesson_register(site: Path, folder: str = "lesson-01") -> Path:
    return site / folder / "recordings.tsv"


def write_lesson_register(site: Path, rows: list[dict[str, str]], folder: str = "lesson-01") -> None:
    path = lesson_register(site, folder)
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(recordings.register_bytes(rows))


@pytest.fixture
def site(tmp_path: Path) -> Path:
    """A page that plays a computer's greeting and a person's thanks, with a right register."""
    for file in (HELLO, THANKS):
        (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / file).write_bytes(file.encode())
    buttons = "".join(f'<button data-say="/{file}">Приві́т!</button>' for file in (HELLO, THANKS))
    (tmp_path / "index.html").write_text(f"<main><p>Lesson 1</p>{buttons}</main>", encoding="utf-8")
    write_lesson_register(tmp_path, [row(HELLO, HELLO.encode())])
    return tmp_path


def faults(site: Path) -> list[str]:
    page = read_page(site / "index.html", 1)
    return [f"{x.place} {x.reason}" for x in recordings.checked_register(page, ABOUT, site, site)[1]]


def command(site: Path, *words: str) -> int:
    return recordings.main(["--lessons", str(site), "--public", str(site), *words])


def recorded(site: Path, *takes: dict) -> str:
    path = site / "recorded.jsonl"
    path.write_text("".join(json.dumps(take, ensure_ascii=False) + "\n" for take in takes), encoding="utf-8")
    return str(path)


def test_a_person_needs_no_row_and_a_right_row_passes(site: Path) -> None:
    assert faults(site) == []


def test_a_declared_join_fails_even_without_digital_silence(site: Path) -> None:
    """A crossfade can hide a join from the waveform check, but the register still names it."""
    write_lesson_register(site, [row(HELLO, HELLO.encode(), way="joined")])
    assert any(HELLO in fault for fault in faults(site))


def test_a_computer_recording_without_a_row_is_refused(site: Path) -> None:
    write_lesson_register(site, [])
    (found,) = faults(site)
    assert HELLO in found and "no row" in found
    lesson_register(site).unlink()  # a lost register lets nothing through either
    assert faults(site) == [found]


def test_a_new_recording_under_an_old_name_is_refused(site: Path) -> None:
    (site / HELLO).write_bytes(b"another take")
    (found,) = faults(site)
    assert HELLO in found and "is not the recording" in found


@pytest.mark.parametrize("model", ["unknown", " Unknown ", "", " "])
def test_a_recording_whose_model_is_not_known_is_refused(site: Path, model: str) -> None:
    write_lesson_register(site, [row(HELLO, HELLO.encode(), model=model)])
    (found,) = faults(site)
    assert HELLO in found and "names no model" in found


def test_a_row_whose_file_is_gone_is_refused_when_no_page_plays_it(site: Path) -> None:
    gone = "audio/a1/lesson-01/gone.mp3"
    write_lesson_register(site, [row(HELLO, HELLO.encode()), row(gone, b"")])
    (found,) = faults(site)
    assert gone in found and "is gone" in found


def test_a_recording_borrowed_from_another_lesson_is_checked(site: Path) -> None:
    """Lesson 2 plays a file of lesson 1: its own folder is not the only place to look."""
    page = read_page(site / "index.html", 2)
    found, faults = recordings.checked_register(page, ABOUT, site, site)
    assert set(found) == {HELLO}
    assert faults == []
    (site / HELLO).write_bytes(b"another take")
    assert len(recordings.checked_register(page, ABOUT, site, site)[1]) == 1


@pytest.mark.parametrize("damage", ["second row", "lost column", "short row"])
def test_a_damaged_register_is_a_fault_and_not_a_guess(site: Path, damage: str) -> None:
    path = lesson_register(site)
    lines = path.read_text(encoding="utf-8").splitlines()
    if damage == "second row":
        lines.append(lines[1].replace("model-old", "model-other"))
    elif damage == "lost column":
        lines = [line.rsplit("\t", 1)[0] for line in lines]
    else:
        lines[1] = lines[1].rsplit("\t", 1)[0]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert len(faults(site)) == 1


def test_add_replaces_the_row_of_a_new_recording(site: Path) -> None:
    (site / HELLO).write_bytes(b"another take")
    lines = [*TAKE["lines"], {"file": "cut-from-the-lesson", "speaker": "Olena", "text": "Так.", "style": ""}]
    assert command(site, "add", recorded(site, {**TAKE, "lines": lines})) == 0
    assert faults(site) == []
    (now,) = recordings.read_register(lesson_register(site)).values()
    assert now == row(HELLO, b"another take", model="model-new", voice="Puck", date="2026-12-28", way="conversation",
                      instruction="At the door. Glad to see her.", raw_sha256="e" * 64)  # fmt: skip


def test_add_reads_a_take_with_a_line_separator_in_its_text(site: Path) -> None:
    """U+2028 may stand in a JSON string; it does not end the line of recorded.jsonl."""
    (site / HELLO).write_bytes(b"another take")
    assert command(site, "add", recorded(site, {**TAKE, "scene": "At the door.\u2028Evening."})) == 0
    assert faults(site) == []


def test_add_never_gives_an_old_recording_the_new_model(site: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The take exists, but the lesson still has the old file."""
    before = lesson_register(site).read_bytes()
    assert command(site, "add", recorded(site, TAKE)) == 1
    assert "old row" in capsys.readouterr().err
    assert lesson_register(site).read_bytes() == before


def test_add_asks_which_of_two_takes_is_published(site: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (site / HELLO).write_bytes(b"another take")
    second = {**TAKE, "file": "lesson-01-door-2.wav", "model": "model-second"}
    path, before = recorded(site, TAKE, second), lesson_register(site).read_bytes()
    assert command(site, "add", path) == 1
    assert "--take" in capsys.readouterr().err
    assert lesson_register(site).read_bytes() == before
    assert command(site, "add", path, "--take", "lesson-01-door-2.wav") == 0
    assert recordings.read_register(lesson_register(site))[HELLO]["model"] == "model-second"


@pytest.mark.parametrize("change", [{"model": ""}, {"model": "unknown"}, {"file": "door-1.wav"}, {"way": "list"}])
def test_add_refuses_a_take_it_cannot_name(site: Path, change: dict[str, str]) -> None:
    (site / HELLO).write_bytes(b"another take")
    before = lesson_register(site).read_bytes()
    assert command(site, "add", recorded(site, {**TAKE, **change})) == 1
    assert lesson_register(site).read_bytes() == before


def test_the_recordings_of_one_model_are_listed(site: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_lesson_register(site, [row(HELLO, b""), row(THANKS, b"", model="model-new")])
    assert command(site, "list", "--model", "model-old") == 0
    assert capsys.readouterr().out.split() == [HELLO]


def test_take_rows_include_the_whole_conversation_and_its_voices_in_playback_order(site: Path) -> None:
    whole = "audio/a1/lesson-01/conversation-lesson-01-door.mp3"
    (site / whole).write_bytes(b"the whole take")
    lines = [*TAKE["lines"], {"file": "thanks", "speaker": "Olena", "style": "Warmly."}]
    rows, absent = recordings.take_rows({**TAKE, "kind": "conversation", "lines": lines}, site)
    assert absent == []
    assert {row["file"] for row in rows} == {HELLO, THANKS, whole}
    full = next(row for row in rows if row["file"] == whole)
    assert full["voice"] == "computer-Puck and computer-Leda"
    assert full["sha256"] == hashlib.sha256(b"the whole take").hexdigest()
    assert {row["raw_sha256"] for row in rows} == {TAKE["sha256"]}


@pytest.mark.parametrize("kind", [{}, {"kind": "phrase"}])
def test_a_phrase_with_a_short_instruction_has_a_scan_safe_raw_checksum(site: Path, kind: dict[str, str]) -> None:
    line = {**TAKE["lines"][0], "style": "Smile."}
    take = {**TAKE, **kind, "scene": "", "lines": [line]}
    (spoken,), absent = recordings.take_rows(take, site)
    assert absent == []
    assert spoken["way"] == "phrase"
    assert spoken["instruction"] == "Smile."
    digest = spoken["raw_sha256"].removeprefix("sha256-b64:")
    assert base64.urlsafe_b64decode(digest + "=") == bytes.fromhex(TAKE["sha256"])


def test_add_routes_rows_to_their_own_lesson_and_leaves_other_registers_alone(site: Path) -> None:
    clip = "audio/a1/lesson-02/hello.mp3"
    (site / clip).parent.mkdir()
    (site / clip).write_bytes(b"another recording")
    before = lesson_register(site).read_bytes()
    take = {**TAKE, "file": "lesson-02-door-1.wav", "kind": "phrase"}
    assert command(site, "add", recorded(site, take)) == 0
    rows = recordings.read_register(lesson_register(site, "lesson-02"))
    assert set(rows) == {clip}
    assert lesson_register(site).read_bytes() == before
    write_lesson_register(site, [rows[clip]], "lesson-01")
    assert any("move" in fault and clip in fault for fault in faults(site))


@pytest.mark.parametrize(
    ("way", "instruction"),
    [("phrase", "Smile."), ("conversation", "Say the phrase «Добрий день, Олено» warmly.")],
)
def test_the_register_refuses_a_hex_checksum_near_a_phrase_cue(site: Path, way: str, instruction: str) -> None:
    write_lesson_register(site, [row(HELLO, HELLO.encode(), way=way, instruction=instruction)])
    (fault,) = faults(site)
    assert "secret scan" in fault and "recordings add" in fault


def test_a_whole_conversations_voices_must_match_in_lesson_data_and_voices_tsv(site: Path) -> None:
    full = "audio/a1/lesson-01/conversation-door.mp3"
    (site / full).write_bytes(b"conversation")
    first, reversed_order = "computer-Leda and computer-Puck", "computer-Puck and computer-Leda"
    write_lesson_register(site, [row(full, b"conversation", voice=first, way="conversation")])
    page = read_page(site / "index.html", 1)
    about = {"conversation-door": {"source": sound.GEMINI, "voice": first}}
    voices = lesson_register(site).with_name("voices.tsv")
    voices.write_text(f"file\tspeaker\nconversation-door\t{reversed_order}\n", encoding="utf-8")
    (_, [fault]) = recordings.checked_register(page, about, site, site)
    assert "voices.tsv" in fault.reason and reversed_order in fault.reason
    voices.write_text(f"file\tspeaker\nconversation-door\t{first}\n", encoding="utf-8")
    assert recordings.checked_register(page, about, site, site)[1] == []
    about["conversation-door"]["voice"] = reversed_order
    (_, [fault]) = recordings.checked_register(page, about, site, site)
    assert "lesson.ts" in fault.reason and reversed_order in fault.reason
