"""Only the quiet of the original take can settle a fast fade in a cut line."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from scripts.a1_course import check, measured, recordings, sound, vowels
from tests.a1_course.test_check import ROW, TABLE
from tests.a1_course.test_check import facts as dictionary_facts
from tests.a1_course.test_sound import conversation_take, read, says
from tests.a1_course.test_takes import ASKS


def line_take(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, pause: int = 400) -> tuple[Any, ...]:
    _, _, _, whole, raw = conversation_take(tmp_path, monkeypatch, pause)
    file = whole["file"].replace("conversation-lesson-01-door", "lesson-01-door-1")
    address = "/" + file
    row = {**whole, "file": file, "sha256": hashlib.sha256((tmp_path / file).read_bytes()).hexdigest()}
    page = read(tmp_path, f'<button data-say="{address}">{ASKS}</button>')
    about = {Path(file).stem: {"source": sound.GEMINI, "voice": "computer-Zephyr", "uk": ASKS}}
    facts = sound.listen(page, tmp_path, {}, about)
    return page, facts, address, {file: row}, raw, about


def test_only_a_signed_quiet_tail_replaces_a_fade_doubt_with_a_numbered_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    page, facts, address, register, raw, about = line_take(tmp_path, monkeypatch)
    assert sound.sound_verdicts(page, facts, about)[1]
    folder = tmp_path / "lesson-01"
    folder.mkdir()
    (folder / recordings.REGISTER).write_bytes(recordings.register_bytes(register.values()))
    path = folder / "receipt.json"
    path.write_text(json.dumps({"ukrainian": {**dictionary_facts(page.path), "phrases": []}}))
    course = SimpleNamespace(table={"lessons.tsv": [ROW], "words.tsv": TABLE}.__getitem__, LETTERS=[])
    monkeypatch.setattr(check, "sources", lambda *_: about)
    to_hear: list[tuple[str, Path, str]] = []
    args = (1, [page.path], course, tmp_path, tmp_path, tmp_path)
    check.check_lesson(*args, write=True, to_hear=to_hear, raw_dir=raw.parent, host="main-server")
    receipt = json.loads(path.read_text())
    assert check._has_valid_sound_check_run(1, receipt)
    proof = receipt["sound"][address]["raw_end"]
    output = capsys.readouterr().out
    assert not to_hear and "200 ms" in output and str(proof["cut_ms"]) in output
    assert not any("cut off" in str(f) for f in check.check_lesson(*args, write=False))
    proof["end_ms"] += 10  # still enough quiet, but no longer the signed numbers
    path.write_text(json.dumps(receipt))
    assert any("cut off" in str(f) for f in check.check_lesson(*args, write=False))
    check.check_lesson(*args, write=True, to_hear=to_hear, raw_dir=raw.parent, host="local")
    assert [file for _, file, _ in to_hear] == [tmp_path / address[1:]]


def replay(tmp_path: Path, text: str = "А це?") -> tuple[Any, ...]:
    address = "/audio/a1/lesson-01/line.mp3"
    page = read(tmp_path, f'<button data-say="{address}">{text}</button>')
    row = {"way": "conversation", "sha256": "a" * 64, "raw_sha256": "b" * 64}
    proof = {"raw_sha256": row["raw_sha256"], "start_ms": 400, "cut_ms": 600, "end_ms": 640}
    fact = says(vowels.letters(text), word=text, sha256=row["sha256"], fall_ms=40, rest_ms=20, raw_end=proof)
    fact["text"] = text
    about = {"line": {"source": sound.GEMINI, "voice": "computer-Leda", "uk": text}}
    return page, {address: fact}, address, {address[1:]: row}, about


@pytest.mark.parametrize("bad", ["no-row", "other-raw", "other-mp3", "phrase", "human", "short-tail", "no-margin", "malformed"])
def test_unproved_quiet_still_needs_a_listener(tmp_path: Path, bad: str) -> None:
    page, facts, address, register, about = replay(tmp_path)
    assert sound.sound_verdicts(page, facts, about, register) == ([], [])
    proof = facts[address]["raw_end"]
    row = register[address[1:]]
    if bad == "no-row":
        register.clear()
    elif bad == "other-raw":
        row["raw_sha256"] = "c" * 64
    elif bad == "other-mp3":
        row["sha256"] = "d" * 64
    elif bad == "phrase":
        row["way"] = "phrase"
    elif bad == "human":
        about[Path(address).stem]["source"] = sound.ANNA
    elif bad == "short-tail":
        proof["start_ms"] = proof["cut_ms"] - 140
    elif bad == "no-margin":
        proof["end_ms"] = proof["cut_ms"] + 10
    else:
        proof["end_ms"] = "400"
    notes: list[tuple[str, str]] = []
    assert sound.sound_verdicts(page, facts, about, register, notes)[1]
    assert not notes
    assert sound.said_faults(page, facts, about, register)


@pytest.mark.parametrize(
    ("text", "conflict", "wrong"),
    [
        ("Дя́кую!", {"stress": [[1, 3, 24.5]]}, False),
        ("Приві́т! А це?", {"instead": "привід а це", "by": 1.0}, False),
        ("Та́то.", {"instead": "тата", "by": 1.0}, False),
        ("Та́то.", {"instead": "тата", "by": 8.0, "listened": True, "listener": "listener-A"}, True),
    ],
)
def test_quiet_settles_only_the_fade(tmp_path: Path, text: str, conflict: dict[str, Any], wrong: bool) -> None:
    page, facts, address, register, about = replay(tmp_path, text)
    assert sound.sound_verdicts(page, facts, about, register) == ([], [])
    facts[address].update(conflict)
    stops, doubts = sound.sound_verdicts(page, facts, about, register)
    assert (len(stops), len(doubts)) == ((1, 0) if wrong else (0, 1))


@pytest.mark.parametrize("bad", ["absent", "changed-raw", "changed-line", "wrong-line", "short-pause"])
def test_renewal_cannot_reuse_quiet_from_another_cut(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    page, facts, address, register, raw, about = line_take(tmp_path, monkeypatch, 140 if bad == "short-pause" else 400)
    row = register[address[1:]]
    facts[address]["raw_end"] = {"raw_sha256": row["raw_sha256"], "start_ms": 100, "cut_ms": 300, "end_ms": 500}
    if bad == "changed-raw":
        raw.write_bytes(raw.read_bytes() + b"extra")
    elif bad == "changed-line":
        row["sha256"] = facts[address]["sha256"] = "d" * 64
    elif bad == "wrong-line":
        source = raw.parent / "recorded.jsonl"
        job = json.loads(source.read_text())
        job["lines"][0]["file"] = "elsewhere"
        source.write_text(json.dumps(job))
    assert recordings.prove_pauses(page, facts, register, None if bad == "absent" else raw.parent) == []
    assert "raw_end" not in facts[address]
    assert sound.sound_verdicts(page, facts, about, register)[1]


def test_quiet_on_either_side_cannot_bridge_a_weak_sound_or_eof() -> None:
    raw = "a" * 64
    quiet = [False] * 10 + [True] * 17
    assert measured.end_note(measured.quiet_span(quiet, 250, raw), raw)
    for position in (15, 25):
        interrupted = quiet.copy()
        interrupted[position] = False
        assert not measured.end_note(measured.quiet_span(interrupted, 250, raw), raw)
    assert not measured.end_note(measured.quiet_span(quiet, 270, raw), raw)
