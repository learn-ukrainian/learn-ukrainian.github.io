"""Recording eligibility at the A1 command, including a build without the MP3s."""

import hashlib
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.a1_course import check, recordings, sound
from tests.a1_course.test_check import CARD, ROW, TABLE, facts, island, lesson

FILE = "/audio/a1/lesson-01/hello.mp3"
WORDS = "До́брий день!"
BUTTON = f'<button data-say="{FILE}">{WORDS}</button>'
TAKE = {
    "file": FILE[1:], "sha256": hashlib.sha256(b"take").hexdigest(),
    "model": "gemini-2.5-flash-preview-tts", "voice": "Leda", "date": "2026-12-28",
    "way": "phrase", "instruction": "Greet a visitor.", "raw_sha256": recordings._raw_digest("a" * 64),
}  # fmt: skip


@pytest.fixture
def course(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Keep the page, the register and the receipt independent of one another."""
    data = tmp_path / "site/src/data/a1/lessons/lesson-01"
    data.mkdir(parents=True)
    dist = tmp_path / "site/dist"
    page = dist / "a1/lesson-01/index.html"
    page.parent.mkdir(parents=True)
    (dist / "index.html").touch()
    plans = tmp_path / "plans/a1-course/lessons"
    (plans / "lesson-01").mkdir(parents=True)
    tables = {"lessons.tsv": [ROW], "words.tsv": TABLE}
    monkeypatch.setattr(check, "tables", lambda: SimpleNamespace(table=tables.__getitem__, LETTERS=[]))
    monkeypatch.setattr(check, "ROOT", tmp_path)
    monkeypatch.setattr(check, "COURSE", plans.parent)
    monkeypatch.setattr(check, "SITE", tmp_path / "site")
    about = {"hello": {"source": sound.GEMINI, "voice": "computer-Leda", "uk": WORDS}}
    monkeypatch.setattr(check, "sources", lambda *_: about)
    audio = dist / FILE[1:]
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"take")
    receipt = plans / "lesson-01/receipt.json"
    page.write_text(lesson({}, text=BUTTON), encoding="utf-8")
    receipt.write_text(json.dumps({"ukrainian": facts(page), "sound": {
        FILE: {"text": WORDS, "sha256": TAKE["sha256"], "seconds": 0.6, "wait": 0.05,
               "loudness": -18, "edge": -50, "gap_ms": 0},
    }}), encoding="utf-8")
    return SimpleNamespace(page=page, audio=audio, about=about, plans=plans, receipt=receipt, data=data)


def register(course, **changes):
    row = TAKE | changes
    folder = course.plans / Path(row["file"]).parent.name
    folder.mkdir(exist_ok=True)
    (folder / "recordings.tsv").write_bytes(recordings.register_bytes([row]))
    (folder / "voices.tsv").write_text(
        "file\ttext\tspeaker\toriginal\nhello\tДо́брий день!\tcomputer-Leda\t" + sound.GEMINI + "\n",
        encoding="utf-8",
    )


def issues(capsys, *args):
    check.main(list(args))
    return capsys.readouterr().out


@pytest.mark.parametrize("day", ["2026-12-27", "", "2026-12-32", "20261228"])
def test_an_old_or_unreadable_date_cannot_pass(course, capsys, day):
    register(course, date=day)
    out = issues(capsys, "1")
    assert all(value in out for value in (FILE, WORDS, "Leda", sound.GEMINI, day or "unknown", "replace"))


def test_a_commons_credit_cannot_borrow_annas_name(course, capsys):
    source = sound.COMMONS + "hello.ogg"
    course.about["hello"].update(source=source, voice="Anna Ohoiko")
    out = issues(capsys, "1")
    assert all(value in out for value in (FILE, WORDS, "Anna Ohoiko", source, "unknown", "replace"))


PAGE, LICENCE = sound.COMMONS + "Uk-день.ogg", "https://creativecommons.org/licenses/by/3.0/us/"


@pytest.mark.parametrize(
    ("original", "speaker", "licence", "passes"),
    [
        (PAGE, "Halia Raptova", LICENCE, True),
        (sound.COMMONS + "Uk-%D0%B4%D0%B5%D0%BD%D1%8C.ogg", "Halia Raptova", LICENCE, True),
        (PAGE, "", LICENCE, False),
        (PAGE, "Somebody else", LICENCE, False),
        (PAGE, "Halia Raptova", "", False),
        (sound.COMMONS + "Uk-ніч.ogg", "Halia Raptova", LICENCE, False),
        *((PAGE, "Halia Raptova", licence, True) for licence in (
            "https://creativecommons.org/licenses/by-sa/4.0",
            "https://creativecommons.org/licenses/by-sa/4.0/deed.uk",
            "https://creativecommons.org/publicdomain/zero/1.0/",
        )),
        *((PAGE, "Halia Raptova", licence, False) for licence in (
            "https://example.org/?from=" + LICENCE,
            "https://example.org/creativecommons.org/licenses/by/3.0/",
            "https://evilcreativecommons.org/licenses/by/3.0/",
            "https://creativecommons.org.example.org/licenses/by/3.0/",
            "https://creativecommons.org@example.org/licenses/by/3.0/",
            "http://creativecommons.org/licenses/by/3.0/",
            LICENCE + "?x=1",
            LICENCE + "#x",
            LICENCE + "more",
            "https://creativecommons.org/licenses/",
        )),
    ],
)
def test_a_commons_recording_needs_its_page_speaker_and_licence(course, capsys, original, speaker, licence, passes):
    course.about["hello"].update(source=PAGE, voice="Halia Raptova")
    (course.plans / "lesson-01/voices.tsv").write_text(
        f"file\ttext\tspeaker\toriginal\tlicence\nhello\t{WORDS}\t{speaker}\t{original}\t{licence}\n", encoding="utf-8"
    )
    assert ("replace with" not in issues(capsys, "1")) is passes


@pytest.mark.parametrize("name", ["", "a/b.ogg", "a%2Fb.ogg", "a%5Cb.ogg", "..", "%2E%2E", "a.ogg?x=1", "a.ogg#x"])
def test_a_commons_recording_needs_the_page_of_one_file(course, capsys, name):
    page = sound.COMMONS + name
    course.about["hello"].update(source=page, voice="Halia Raptova")
    (course.plans / "lesson-01/voices.tsv").write_text(
        f"file\ttext\tspeaker\toriginal\tlicence\nhello\t{WORDS}\tHalia Raptova\t{page}\t{LICENCE}\n", encoding="utf-8"
    )
    assert "replace with" in issues(capsys, "1")


def test_a_commons_recording_without_any_speaker_is_refused(course, capsys):
    """Nobody is named in either place, so the two agree; still nobody gets the credit."""
    course.about["hello"].update(source=PAGE, voice="")
    (course.plans / "lesson-01/voices.tsv").write_text(
        f"file\ttext\tspeaker\toriginal\tlicence\nhello\t{WORDS}\t\t{PAGE}\t{LICENCE}\n", encoding="utf-8"
    )
    assert "replace with" in issues(capsys, "1")


def test_a_computer_voice_cannot_pass_as_a_person_on_commons(course, capsys):
    course.about["hello"]["source"] = PAGE
    (course.plans / "lesson-01/voices.tsv").write_text(
        f"file\ttext\tspeaker\toriginal\tlicence\nhello\t{WORDS}\tcomputer-Leda\t{PAGE}\t{LICENCE}\n", encoding="utf-8"
    )
    assert "replace with" in issues(capsys, "1")


def test_a_new_computer_row_cannot_relabel_a_commons_recording(course, capsys):
    register(course)
    course.about["hello"]["source"] = sound.COMMONS + "hello.ogg"
    out = issues(capsys, "1")
    assert FILE in out and "replace" in out and sound.COMMONS in out


@pytest.mark.parametrize("base_only", [False, True])
def test_add_cannot_give_an_old_file_its_first_row_as_a_new_take(course, tmp_path, monkeypatch, base_only):
    recorded = tmp_path / "recorded.jsonl"
    recorded.write_text(json.dumps({
        "file": "lesson-01-greetings-1.wav", "model": "new", "at": "2026-12-28T08:10:00Z",
        "sha256": "a" * 64, "way": "one take", "voices": {"Narrator": "Leda"},
        "lines": [{"file": "hello", "speaker": "Narrator", "style": "Quietly."}],
    }))
    public = tmp_path / "site/public"
    audio = public / FILE[1:]
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"take")
    if base_only:
        course.receipt.rename(course.receipt.with_suffix(".missing"))
        monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
        commit_base(tmp_path)
    with pytest.raises(ValueError, match="recording"):
        recordings.add(recorded, [], public, course.plans)
    assert not (course.plans / "lesson-01/recordings.tsv").exists()
    audio.write_bytes(b"replacement")
    assert recordings.add(recorded, [], public, course.plans) == 0


def test_a_borrowed_sound_uses_its_own_folders_date(course, capsys):
    borrowed = FILE.replace("lesson-01", "lesson-02")
    course.page.write_text(lesson({}, text=BUTTON.replace(FILE, borrowed)), encoding="utf-8")
    audio = course.audio.parent.parent / "lesson-02/hello.mp3"
    audio.parent.mkdir()
    audio.write_bytes(b"take")
    register(course, file=borrowed[1:], date="2026-12-27")
    assert "2026-12-27" in issues(capsys, "1")


def test_a_second_folder_cannot_borrow_a_same_named_files_credit(course, capsys):
    borrowed = FILE.replace("lesson-01", "lesson-02")
    course.about["hello"]["source"] = sound.ANNA
    course.page.write_text(lesson({}, text=BUTTON + BUTTON.replace(FILE, borrowed)), encoding="utf-8")
    audio = course.audio.parent.parent / "lesson-02/hello.mp3"
    audio.parent.mkdir()
    audio.write_bytes(b"other take")
    out = issues(capsys, "1")
    assert borrowed in out and "replace" in out
    assert f"{FILE}: “{WORDS}”" not in out


@pytest.mark.parametrize("address", [FILE + "?play=1", FILE.removesuffix(".mp3") + ".webm", FILE.upper()])
def test_an_exercise_cannot_hide_a_file_with_a_query_or_another_extension(course, capsys, address):
    course.page.write_text(lesson({}, text=island("Quiz", {
        "questions": [{"sounds": [{"url": address, "text": WORDS}]}],
    })), encoding="utf-8")
    out = issues(capsys, "1")
    assert address in out and "replace" in out


@pytest.mark.parametrize("html", [
    BUTTON,
    island("DialogueBox", {"conversation": {"url": FILE, "text": WORDS}}),
    island("DialogueBox", {"exchanges": [{"audioUrl": FILE, "text": WORDS}]}),
    island("Quiz", {"questions": [{"sounds": [{"url": FILE, "text": WORDS}]}]}),
    island("LetterGrid", {"letters": [{**CARD, "key_word": WORDS, "sound": FILE}]}),
    f'<div data-first-line="start"><blockquote>{WORDS}</blockquote><audio controls src="{FILE}"></audio></div>',
])
def test_unexplained_audio_is_refused_even_outside_a_button(course, capsys, html):
    course.about.clear()
    course.page.write_text(lesson({}, text=html), encoding="utf-8")
    out = issues(capsys, "1")
    assert FILE in out and WORDS in out and "replace" in out


def test_anna_needs_no_row_or_voice_label(course, capsys):
    course.about["hello"].update(source=sound.ANNA + "hello/", voice="")
    assert "replace" not in issues(capsys, "1")


def test_a_dialogue_of_podorozhi_passes_only_as_the_publishers_own_file(course, capsys, monkeypatch):
    """Defect class: a whole dialogue by people needs a computer's row, or a changed copy of it passes."""
    course.about["hello"].update(source=sound.PODOROZHI + "1-0/1-3m/", voice="")
    assert FILE in issues(capsys, "1") and "replace" in issues(capsys, "1")
    monkeypatch.setattr(sound, "PODOROZHI_WHOLE", {TAKE["sha256"]})
    assert "replace" not in issues(capsys, "1")
    course.about["hello"]["source"] = sound.COMMONS + "hello.ogg"
    assert "replace" in issues(capsys, "1")
    course.about["hello"]["source"] = sound.PODOROZHI + "1-0/1-3m/"
    course.audio.write_bytes(b"a louder copy")  # the receipt still names the right file
    assert "replace" in issues(capsys, "1")


def test_the_first_day_and_a_line_cut_from_one_take_pass(course, capsys):
    register(course, way="conversation")
    assert "replace" not in issues(capsys, "1")


def test_a_word_cut_from_a_list_can_play_but_an_eighth_word_cannot(course, capsys):
    word = "ка́ва"
    course.about["hello"]["uk"] = word
    course.page.write_text(lesson({}, text=BUTTON.replace(WORDS, word)), encoding="utf-8")
    register(course, way="list", raw_sha256="a" * 64)
    assert "replace" not in issues(capsys, "1")
    rows = [TAKE | {"way": "list", "raw_sha256": "a" * 64, "file": f"audio/a1/lesson-01/{n}.mp3"}
            for n in range(7)]
    path = course.plans / "lesson-01/recordings.tsv"
    path.write_bytes(recordings.register_bytes([*recordings.read_register(path).values(), *rows]))
    assert "replace" in issues(capsys, "1")


def test_even_annas_word_cannot_be_joined(course, capsys):
    course.about["hello"].update(source=sound.ANNA, joined="yes")
    assert "replace" in issues(capsys, "1")


def test_a_new_receipt_cannot_relabel_an_mp3_with_a_different_hash(course, capsys):
    register(course)
    course.audio.rename(course.audio.with_suffix(".missing"))
    report = json.loads(course.receipt.read_text())
    report["sound"][FILE]["sha256"] = "b" * 64
    course.receipt.write_text(json.dumps(report))
    out = issues(capsys)
    assert FILE in out and "SHA-256" in out and "replace" in out


@pytest.mark.parametrize("changes", [
    {"model": "unknown"}, {"instruction": " "}, {"way": "list"}, {"way": "joined"},
    {"raw_sha256": ""}, {"raw_sha256": "a" * 64 + " " + "b" * 64},
    {"voice": "Puck"}, {"sha256": "b" * 64},
])
def test_the_date_cannot_rescue_a_broken_recipe(course, capsys, changes):
    register(course, **changes)
    out = issues(capsys, "1")
    assert FILE in out and "replace" in out


def test_one_button_cannot_chain_two_lines(course, capsys):
    course.about["hello"].update(source=sound.ANNA)
    course.about["again"] = course.about["hello"]
    other = FILE.replace("hello", "again")
    lines = {"exchanges": [{"audioUrl": FILE, "text": WORDS}, {"audioUrl": other, "text": WORDS}]}
    course.page.write_text(lesson({}, text=island("DialogueBox", lines)), encoding="utf-8")
    out = issues(capsys, "1")
    assert FILE in out and other in out and "one take" in out
    # With ``conversation: false`` the page shows no button for the whole talk, so nothing plays in sequence.
    course.page.write_text(lesson({}, text=island("DialogueBox", {**lines, "conversation": False})), encoding="utf-8")
    assert "in sequence" not in issues(capsys, "1")


def test_a_receipt_cannot_hide_an_old_sound_without_the_mp3(course, capsys):
    register(course, date="2026-12-27")
    course.audio.rename(course.audio.with_suffix(".missing"))
    report = json.loads(course.receipt.read_text())
    report["sound"][FILE].update(date="2026-12-28", source=sound.ANNA)
    course.receipt.write_text(json.dumps(report))
    out = issues(capsys)
    assert FILE in out and "2026-12-27" in out and "replace" in out


def commit_base(tmp_path: Path) -> None:
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, timeout=30)

    git("init", "-b", "main")
    git("add", "plans", "site")
    git("config", "user.name", "Tester")
    git("config", "user.email", "test@example.org")
    git("commit", "-m", "Base")
    git("commit", "--allow-empty", "-m", "Unrelated change")


def test_a_new_receipt_or_a_changed_lesson_ends_the_old_receipts_protection(course, capsys, tmp_path, monkeypatch):
    register(course, date="2026-12-27")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")

    commit_base(tmp_path)
    before = course.receipt.read_bytes()
    assert "replace" not in issues(capsys)
    for name in ("plan.md", "edit-notes.md"):
        (course.receipt.parent / name).write_text("Notes for the writer.")
    assert "replace" not in issues(capsys)
    assert "2026-12-27" in issues(capsys, "1")
    course.receipt.write_bytes(before + b"\n")
    assert "2026-12-27" in issues(capsys)
    course.receipt.write_bytes(before)
    (course.data / "lesson.ts").write_text("export const lesson = {}")
    assert "2026-12-27" in issues(capsys)
    assert course.receipt.read_bytes() == before


def test_a_refused_take_cannot_overwrite_the_public_receipt(course, capsys):
    register(course, date="2026-12-27")
    old = course.receipt.read_bytes()
    assert "2026-12-27" in issues(capsys, "1", "--receipts")
    assert course.receipt.read_bytes() == old


def test_the_cast_of_the_recording_can_disagree_with_the_lesson(course, capsys):
    register(course)
    voices = course.plans / "lesson-01/voices.tsv"
    voices.write_text(voices.read_text().replace("computer-Leda", "computer-Puck"))
    out = issues(capsys, "1")
    assert FILE in out and "computer-Puck" in out and "voices.tsv" in out and "replace" in out


def test_the_same_old_receipt_cannot_hide_a_changed_borrowed_register(course, capsys, tmp_path, monkeypatch):
    borrowed = FILE.replace("lesson-01", "lesson-02")
    course.page.write_text(lesson({}, text=BUTTON.replace(FILE, borrowed)), encoding="utf-8")
    course.receipt.write_text(course.receipt.read_text().replace(FILE, borrowed))
    audio = course.audio.parent.parent / "lesson-02/hello.mp3"
    audio.parent.mkdir()
    audio.write_bytes(b"take")
    register(course, file=borrowed[1:], date="2026-12-27")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "merge_group")

    commit_base(tmp_path)
    assert "replace" not in issues(capsys)
    path = course.plans / "lesson-02/recordings.tsv"
    original = path.read_bytes()
    path.write_bytes(original + recordings.register_bytes([TAKE | {
        "file": "audio/a1/lesson-02/another.mp3"
    }]).split(b"\n", 1)[1])
    assert "replace" not in issues(capsys)
    path.write_bytes(original.replace(b"2026-12-27", b"2026-12-26"))
    assert "2026-12-26" in issues(capsys)


def test_add_registers_each_cut_of_a_phrase_take_without_a_fake_conversation(tmp_path):
    take = {
        "file": "lesson-01-greetings-1.wav", "model": "new", "at": "2026-12-28T08:10:00Z",
        "sha256": "a" * 64, "way": "one take", "kind": "phrase", "voices": {"Anna": "Leda"},
        "scene": "At the door.", "lines": [
            {"file": "hello", "speaker": "Anna", "style": "Warmly.", "text": WORDS},
            {"file": "bye", "speaker": "Anna", "style": "Quietly.", "text": "До поба́чення!"},
        ],
    }  # fmt: skip
    for line in take["lines"]:
        audio = tmp_path / f"audio/a1/lesson-01/{line['file']}.mp3"
        audio.parent.mkdir(parents=True, exist_ok=True)
        audio.write_bytes(line["file"].encode())
    recorded = tmp_path / "recorded.jsonl"
    recorded.write_text(json.dumps(take))
    assert recordings.add(recorded, [], tmp_path, tmp_path) == 0
    rows = recordings.read_register(tmp_path / "lesson-01/recordings.tsv")
    assert len(rows) == 2
    assert {row["way"] for row in rows.values()} == {"phrase"}
    assert {row["raw_sha256"] for row in rows.values()} == {recordings._raw_digest(take["sha256"])}
    assert {row["instruction"] for row in rows.values()} == {"At the door. Warmly.", "At the door. Quietly."}


@pytest.mark.parametrize("voices", [["Leda"] * 8, ["Leda", "Puck"]])
def test_a_phrase_take_cannot_hide_eight_lines_or_a_change_of_voice(tmp_path, voices):
    take = {
        "file": "lesson-01-greetings-1.wav", "model": "new", "at": "2026-12-28T08:10:00Z",
        "sha256": "a" * 64, "way": "one take", "kind": "phrase", "voices": {name: name for name in voices},
        "lines": [{"file": str(i), "speaker": name, "text": WORDS} for i, name in enumerate(voices)],
    }  # fmt: skip
    with pytest.raises(ValueError):
        recordings.take_rows(take, tmp_path)


def test_add_uses_each_lines_targets_and_can_limit_writes_to_one_lesson(tmp_path):
    take = {
        "file": "lesson-03-names-1.wav", "model": "new", "at": "2026-12-28T08:10:00Z",
        "sha256": "a" * 64, "way": "one take", "voices": {"Narrator": "Leda"}, "scene": "Names.",
        "lines": [
            {"file": "olha", "speaker": "Narrator", "style": "First.", "targets": ["lesson-01/olha.mp3"]},
            {"file": "mariia", "speaker": "Narrator", "style": "Second.",
             "targets": ["lesson-04/mariia.mp3", "lesson-08/mariia.mp3"]},
        ],
    }  # fmt: skip
    for line in take["lines"]:
        for target in line["targets"]:
            audio = tmp_path / "audio/a1" / target
            audio.parent.mkdir(parents=True, exist_ok=True)
            audio.write_bytes(line["file"].encode())
    recorded = tmp_path / "recorded.jsonl"
    recorded.write_text(json.dumps(take))
    args = ["--public", str(tmp_path), "--lessons", str(tmp_path), "add", str(recorded)]
    assert recordings.main([*args, "--lesson", "04"]) == 0
    assert [p.parent.name for p in tmp_path.glob("lesson-*/recordings.tsv")] == ["lesson-04"]
    assert recordings.main(args) == 0
    rows = [row for path in tmp_path.glob("lesson-*/recordings.tsv") for row in recordings.read_register(path).values()]
    assert {row["file"] for row in rows} == {
        "audio/a1/lesson-01/olha.mp3", "audio/a1/lesson-04/mariia.mp3", "audio/a1/lesson-08/mariia.mp3",
    }
    assert {row["way"] for row in rows} == {"phrase"}
    assert {row["raw_sha256"] for row in rows} == {recordings._raw_digest(take["sha256"])}


def test_add_refuses_a_target_outside_the_course_before_writing_any_rows(tmp_path):
    take = {
        "file": "lesson-01-greetings-1.wav", "model": "new", "at": "2026-12-28T08:10:00Z",
        "sha256": "a" * 64, "way": "one take", "voices": {"Anna": "Leda"},
        "lines": [{"file": "hello", "speaker": "Anna", "targets": ["lesson-01/hello.mp3", "../hello.mp3"]}],
    }  # fmt: skip
    audio = tmp_path / FILE[1:]
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"take")
    recorded = tmp_path / "recorded.jsonl"
    recorded.write_text(json.dumps(take))
    with pytest.raises(ValueError, match="target"):
        recordings.add(recorded, [], tmp_path, tmp_path)
    assert not list(tmp_path.glob("lesson-*/recordings.tsv"))


def test_the_final_lesson_can_register_and_check_its_own_take(tmp_path):
    take = {
        "file": "lesson-114-end-1.wav", "model": "new", "at": "2026-12-28T08:10:00Z",
        "sha256": "a" * 64, "way": "one take", "voices": {"Narrator": "Leda"},
        "lines": [{"file": "bye", "speaker": "Narrator", "style": "Quietly.", "targets": ["lesson-114/bye.mp3"]}],
    }  # fmt: skip
    audio = tmp_path / "audio/a1/lesson-114/bye.mp3"
    audio.parent.mkdir(parents=True)
    audio.write_bytes(b"take")
    recorded = tmp_path / "recorded.jsonl"
    recorded.write_text(json.dumps(take))
    args = ["--public", str(tmp_path), "--lessons", str(tmp_path), "add", str(recorded)]
    assert recordings.main([*args, "--lesson", "114"]) == 0
    html = tmp_path / "index.html"
    html.write_text('<main><button data-say="/audio/a1/lesson-114/bye.mp3">До поба́чення!</button></main>')
    page = check.read_page(html, 114)
    rows, faults = recordings.checked_register(page, {"bye": {"source": sound.GEMINI}}, tmp_path, tmp_path)
    assert list(rows) == ["audio/a1/lesson-114/bye.mp3"]
    assert not faults
