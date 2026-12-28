"""The register of computer recordings must stop each file whose model nobody could tell later."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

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


def row(file: str, content: bytes, **changed: str) -> dict[str, str]:
    values = (file, hashlib.sha256(content).hexdigest(), "model-old", "Leda", "2026-12-27", "list", "Smile.", "a" * 64)
    return dict(zip(recordings.COLUMNS, values, strict=True)) | changed


@pytest.fixture
def site(tmp_path: Path) -> Path:
    """A page that plays a computer's greeting and a person's thanks, with a right register."""
    for file in (HELLO, THANKS):
        (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / file).write_bytes(file.encode())
    buttons = "".join(f'<button data-say="/{file}">Приві́т!</button>' for file in (HELLO, THANKS))
    (tmp_path / "index.html").write_text(f"<main><p>Lesson 1</p>{buttons}</main>", encoding="utf-8")
    recordings.write_register(tmp_path / "recordings.tsv", [row(HELLO, HELLO.encode())])
    return tmp_path


def faults(site: Path) -> list[str]:
    page = read_page(site / "index.html", 1)
    return [f"{x.place} {x.reason}" for x in recordings.register_faults(page, ABOUT, site, site / "recordings.tsv")]


def command(site: Path, *words: str) -> int:
    return recordings.main(["--register", str(site / "recordings.tsv"), "--public", str(site), *words])


def recorded(site: Path, *takes: dict) -> str:
    path = site / "recorded.jsonl"
    path.write_text("".join(json.dumps(take, ensure_ascii=False) + "\n" for take in takes), encoding="utf-8")
    return str(path)


def test_a_person_needs_no_row_and_a_right_row_passes(site: Path) -> None:
    assert faults(site) == []


def test_a_declared_join_fails_even_without_digital_silence(site: Path) -> None:
    """A crossfade can hide a join from the waveform check, but the register still names it."""
    recordings.write_register(site / "recordings.tsv", [row(HELLO, HELLO.encode(), way="joined")])
    assert any(HELLO in fault for fault in faults(site))


def test_a_computer_recording_without_a_row_is_refused(site: Path) -> None:
    recordings.write_register(site / "recordings.tsv", [])
    (found,) = faults(site)
    assert HELLO in found and "no row" in found
    (site / "recordings.tsv").unlink()  # a lost register lets nothing through either
    assert faults(site) == [found]


def test_a_new_recording_under_an_old_name_is_refused(site: Path) -> None:
    (site / HELLO).write_bytes(b"another take")
    (found,) = faults(site)
    assert HELLO in found and "is not the recording" in found


@pytest.mark.parametrize("model", ["unknown", " Unknown ", "", " "])
def test_a_recording_whose_model_is_not_known_is_refused(site: Path, model: str) -> None:
    recordings.write_register(site / "recordings.tsv", [row(HELLO, HELLO.encode(), model=model)])
    (found,) = faults(site)
    assert HELLO in found and "names no model" in found


def test_a_row_whose_file_is_gone_is_refused_when_no_page_plays_it(site: Path) -> None:
    gone = "audio/a1/lesson-01/gone.mp3"
    recordings.write_register(site / "recordings.tsv", [row(HELLO, HELLO.encode()), row(gone, b"")])
    (found,) = faults(site)
    assert gone in found and "is gone" in found


def test_a_recording_borrowed_from_another_lesson_is_checked(site: Path) -> None:
    """Lesson 2 plays a file of lesson 1: its own folder is not the only place to look."""
    (site / HELLO).write_bytes(b"another take")
    page = read_page(site / "index.html", 2)
    assert len(recordings.register_faults(page, ABOUT, site, site / "recordings.tsv")) == 1


@pytest.mark.parametrize("damage", ["second row", "lost column", "short row"])
def test_a_damaged_register_is_a_fault_and_not_a_guess(site: Path, damage: str) -> None:
    path = site / "recordings.tsv"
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
    (now,) = recordings.read_register(site / "recordings.tsv").values()
    assert now == row(HELLO, b"another take", model="model-new", voice="Puck", date="2026-12-28", way="conversation",
                      instruction="At the door. Glad to see her.", raw_sha256="e" * 64)  # fmt: skip


def test_add_reads_a_take_with_a_line_separator_in_its_text(site: Path) -> None:
    """U+2028 may stand in a JSON string; it does not end the line of recorded.jsonl."""
    (site / HELLO).write_bytes(b"another take")
    assert command(site, "add", recorded(site, {**TAKE, "scene": "At the door.\u2028Evening."})) == 0
    assert faults(site) == []


def test_add_never_gives_an_old_recording_the_new_model(site: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The take exists, but the lesson still has the old file."""
    before = (site / "recordings.tsv").read_bytes()
    assert command(site, "add", recorded(site, TAKE)) == 1
    assert "old row" in capsys.readouterr().err
    assert (site / "recordings.tsv").read_bytes() == before


def test_add_asks_which_of_two_takes_is_published(site: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (site / HELLO).write_bytes(b"another take")
    second = {**TAKE, "file": "lesson-01-door-2.wav", "model": "model-second"}
    path, before = recorded(site, TAKE, second), (site / "recordings.tsv").read_bytes()
    assert command(site, "add", path) == 1
    assert "--take" in capsys.readouterr().err
    assert (site / "recordings.tsv").read_bytes() == before
    assert command(site, "add", path, "--take", "lesson-01-door-2.wav") == 0
    assert recordings.read_register(site / "recordings.tsv")[HELLO]["model"] == "model-second"


@pytest.mark.parametrize("change", [{"model": ""}, {"model": "unknown"}, {"file": "door-1.wav"}, {"way": "list"}])
def test_add_refuses_a_take_it_cannot_name(site: Path, change: dict[str, str]) -> None:
    (site / HELLO).write_bytes(b"another take")
    before = (site / "recordings.tsv").read_bytes()
    assert command(site, "add", recorded(site, {**TAKE, **change})) == 1
    assert (site / "recordings.tsv").read_bytes() == before


def test_the_recordings_of_one_model_are_listed(site: Path, capsys: pytest.CaptureFixture[str]) -> None:
    recordings.write_register(site / "recordings.tsv", [row(HELLO, b""), row(THANKS, b"", model="model-new")])
    assert command(site, "list", "--model", "model-old") == 0
    assert capsys.readouterr().out.split() == [HELLO]
