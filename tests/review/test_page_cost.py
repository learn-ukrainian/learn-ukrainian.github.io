"""Tests for page-cost controls: step reuse, check-step CLI, listening plan/check-reply CLI, and Lesson 4 replay (#14753)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from scripts.a1_course import sound
from scripts.a1_course.page import read_page
from scripts.review import teacher_read as tr

WORKFLOW_A1 = json.loads(tr.workflow_path_for_page("a1/lesson-04").read_text(encoding="utf-8"))
ROOT = Path(__file__).resolve().parents[2]


def _good_fact(
    word: str,
    *,
    sha256: str,
    seconds: float = 1.4,
    loudness: float = -19.0,
    wait: float = 0.06,
    edge: float = -45.0,
    gap_ms: int = 0,
    fall_ms: int = 120,
    rest_ms: int = 220,
    said: str | None = None,
    instead: str = "",
    by: float = 0.0,
    away: float = 0.05,
    vowels: list[Any] | None = None,
    stress: list[Any] | None = None,
) -> dict[str, Any]:
    return {
        "text": word,
        "word": word,
        "sha256": sha256,
        "seconds": seconds,
        "wait": wait,
        "loudness": loudness,
        "edge": edge,
        "gap_ms": gap_ms,
        "fall_ms": fall_ms,
        "rest_ms": rest_ms,
        "said": word if said is None else said,
        "instead": instead,
        "by": by,
        "away": away,
        "vowels": [] if vowels is None else vowels,
        "stress": [] if stress is None else stress,
    }


def _sha(label: str) -> str:
    return tr.sha256_bytes(label.encode("utf-8"))


def _clean_reply(batch: sound.ListeningBatch) -> str:
    return "\n".join(
        json.dumps({"name": item.name, "heard": item.word, "right": "yes", "fault": ""}, ensure_ascii=False)
        for item in batch.items
    )


def _write_receipt(path: Path, entries: dict[str, dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"sound": entries}, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _run_sound_cli(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, Any]]:
    rc = sound.main(argv)
    out = capsys.readouterr().out
    return rc, json.loads(out)


def _run_step_cli(argv: list[str], root: Path, capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, Any]]:
    rc = tr.main(argv, root=root)
    out = capsys.readouterr().out
    return rc, json.loads(out)


# ---------- 1. Step order and check-step CLI (scripts/review/teacher_read.py) ----------


def test_clean_first_reading_counts_as_reread_and_same_digest_ukrainian_check_stays_valid() -> None:
    """Defect class: a clean first teacher reading (must=[]) on the same digest still demands a reread and repeats ukrainian_check."""
    lesson_04_times = {
        "sources": "2026-12-23T22:18:09Z",
        "plan": "2026-12-24T22:17:13Z",
        "write": "2026-12-24T22:18:25Z",
        "edit": "2026-12-24T22:27:13Z",
        "auto_checks": "2026-12-28T14:32:24Z",
        "sound": "2026-12-28T14:32:03Z",
        "ukrainian_check": "2026-12-28T14:09:04Z",  # lead4-ukr04s on the final digest
        "teacher_read": "2026-12-28T14:53:53Z",  # cto-teach-a1-lesson-04 with must=[]
        "teacher_repairs": "2026-12-28T14:56:58Z",
        "final_read": "2026-12-28T15:00:45Z",  # lead4-close04b
        "publish": "2026-12-28T15:05:00Z",
    }

    assert (
        tr.validate_step_order(
            WORKFLOW_A1,
            lesson_04_times,
            page="a1/lesson-04",
            needs_owner=False,
            nothing_repaired=True,
        )
        == []
    )
    equal_reread = {**lesson_04_times, "teacher_reread": lesson_04_times["teacher_read"]}
    assert (
        tr.validate_step_order(
            WORKFLOW_A1,
            equal_reread,
            page="a1/lesson-04",
            needs_owner=False,
            nothing_repaired=True,
        )
        == []
    )
    no_repair_step = {k: v for k, v in lesson_04_times.items() if k != "teacher_repairs"}
    assert (
        tr.validate_step_order(
            WORKFLOW_A1,
            no_repair_step,
            page="a1/lesson-04",
            needs_owner=False,
            nothing_repaired=True,
        )
        == []
    )

    early_close = {**lesson_04_times, "final_read": "2026-12-28T14:39:34Z"}
    early_faults = tr.validate_step_order(
        WORKFLOW_A1,
        early_close,
        page="a1/lesson-04",
        needs_owner=False,
        nothing_repaired=True,
    )
    assert any("step 'final_read'" in f and "before earlier needed step" in f for f in early_faults)


def test_changed_text_or_must_still_requires_new_teacher_reread_and_steps(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-03 defect class: changed text or repaired MUST slips through check-step CLI or validate_step_order without a new step."""
    from tests.review.test_teacher_read import _real_a1_lesson, _settle_lesson

    times = {
        "sources": "2026-12-23T22:18:09Z",
        "plan": "2026-12-24T22:17:13Z",
        "write": "2026-12-24T22:18:25Z",
        "edit": "2026-12-24T22:27:13Z",
        "auto_checks": "2026-12-28T14:32:24Z",
        "sound": "2026-12-28T14:32:03Z",
        "ukrainian_check": "2026-12-28T14:59:37Z",
        "teacher_read": "2026-12-28T14:53:53Z",
        "teacher_repairs": "2026-12-28T14:56:58Z",
        "final_read": "2026-12-28T15:28:57Z",
        "publish": "2026-12-28T15:35:00Z",
    }
    faults_missing = tr.validate_step_order(
        WORKFLOW_A1, times, page="a1/lesson-04", needs_owner=False, nothing_repaired=False
    )
    assert any("missing required step 'teacher_reread'" in f for f in faults_missing)
    faults_same = tr.validate_step_order(
        WORKFLOW_A1,
        {**times, "teacher_reread": times["teacher_read"]},
        page="a1/lesson-04",
        needs_owner=False,
        nothing_repaired=False,
    )
    assert any("step 'teacher_reread'" in f and "does not count" in f for f in faults_same)

    # Drive the real `teacher_read check-step` CLI on a settled lesson, then mutate the HTML text.
    dist = _real_a1_lesson(tmp_path, number=4)
    rec_path = _settle_lesson(tmp_path, 4, 11)
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    rec["step_timestamps"].pop("teacher_reread")
    rec_path.write_text(json.dumps(rec), encoding="utf-8")

    rc, res = _run_step_cli(["check-step", "a1/lesson-04", "--step", "teacher_reread", "--dist", str(dist)], tmp_path, capsys)
    assert rc == 0 and res["action"] == "skip"

    html_path = dist / "a1/lesson-04/index.html"
    html_path.write_text(html_path.read_text(encoding="utf-8").replace("</main>", "<p>Змінений текст.</p></main>", 1), encoding="utf-8")
    rc_tr, res_tr = _run_step_cli(["check-step", "a1/lesson-04", "--step", "teacher_read", "--dist", str(dist)], tmp_path, capsys)
    assert rc_tr == 0 and res_tr["action"] == "run"
    rc_uk, res_uk = _run_step_cli(["check-step", "a1/lesson-04", "--step", "ukrainian_check", "--dist", str(dist)], tmp_path, capsys)
    assert rc_uk == 0 and res_uk["action"] == "run"
    rc_fin, res_fin = _run_step_cli(["check-step", "a1/lesson-04", "--step", "final_read", "--dist", str(dist)], tmp_path, capsys)
    assert rc_fin == 1 and res_fin["action"] == "wait"
    assert "teacher_read" in res_fin["missing"] and "ukrainian_check" in res_fin["missing"]


def test_changed_sound_requires_new_sound_and_final_read_but_keeps_text_readings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-03 defect class: a changed sound digest is let through check-step CLI or validate_step_order without a new final reading."""
    from tests.review.test_teacher_read import _real_a1_lesson, _settle_lesson

    dist = _real_a1_lesson(tmp_path, number=4)
    _settle_lesson(tmp_path, 4, 11)

    # Mutate receipt.json's sound section so sound_sha256 changes while HTML text stays identical.
    receipt_path = tmp_path / "plans/a1-course/lessons/lesson-04/receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    first_addr = next(iter(receipt["sound"]))
    receipt["sound"][first_addr]["sha256"] = _sha("new-recording-bytes")
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

    # Unchanged text steps stay skipped; final_read must run again for the new sound digest.
    rc_tr, res_tr = _run_step_cli(["check-step", "a1/lesson-04", "--step", "teacher_read", "--dist", str(dist)], tmp_path, capsys)
    assert rc_tr == 0 and res_tr["action"] == "skip"
    rc_uk, res_uk = _run_step_cli(["check-step", "a1/lesson-04", "--step", "ukrainian_check", "--dist", str(dist)], tmp_path, capsys)
    assert rc_uk == 0 and res_uk["action"] == "skip"
    rc_fin, res_fin = _run_step_cli(["check-step", "a1/lesson-04", "--step", "final_read", "--dist", str(dist)], tmp_path, capsys)
    assert rc_fin == 0 and res_fin["action"] == "run"

    stale_close_times = {
        "sources": "2026-12-23T22:18:09Z",
        "plan": "2026-12-24T22:17:13Z",
        "write": "2026-12-24T22:18:25Z",
        "edit": "2026-12-24T22:27:13Z",
        "auto_checks": "2026-12-28T14:32:24Z",
        "sound": "2026-12-28T15:10:00Z",
        "ukrainian_check": "2026-12-28T14:09:04Z",
        "teacher_read": "2026-12-28T14:53:53Z",
        "final_read": "2026-12-28T15:00:45Z",
        "publish": "2026-12-28T15:20:00Z",
    }
    faults = tr.validate_step_order(
        WORKFLOW_A1, stale_close_times, page="a1/lesson-04", needs_owner=False, nothing_repaired=True
    )
    assert any("step 'final_read'" in f and "earlier needed step 'sound'" in f for f in faults)


# ---------- 2. Listening controls and sound CLI (scripts/a1_course/sound.py) ----------


def test_sound_listen_reuses_heard_digest_across_addresses_and_rehears_on_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-03 defect class: sound.listen either re-hears an identical recording digest unnecessarily or skips a changed sound/text."""
    audio_dir = tmp_path / "audio/a1/lesson-04"
    audio_dir.mkdir(parents=True)
    mp3 = audio_dir / "khlib.mp3"
    mp3.write_bytes(b"fake-audio-v1")
    html_path = tmp_path / "a1/lesson-04/index.html"
    html_path.parent.mkdir(parents=True)
    html_path.write_text(
        '<main><button data-say="/audio/a1/lesson-04/khlib.mp3">хліб</button></main>',
        encoding="utf-8",
    )
    page = read_page(html_path, 4)
    calls: list[tuple[str, str]] = []

    def fake_measure(_path: Path) -> dict[str, Any]:
        return {"gap_ms": 0, "seconds": 0.9, "wait": 0.05, "loudness": -19.0, "edge": -45.0, "fall_ms": 100, "rest_ms": 200}

    def fake_hear_all(items: Any) -> list[dict[str, Any]]:
        out = []
        for path, word in items:
            calls.append((Path(path).name, word))
            out.append({"said": word, "instead": "", "by": 0.0, "away": 0.05, "vowels": [], "stress": []})
        return out

    monkeypatch.setattr(sound, "measure", fake_measure)
    monkeypatch.setattr(sound.vowels, "hear_all", fake_hear_all)

    first = sound.listen(page, tmp_path, {}, {})
    assert len(calls) == 1

    borrowed_known = {"/audio/a1/lesson-01/khlib.mp3": dict(first["/audio/a1/lesson-04/khlib.mp3"])}
    reused = sound.listen(page, tmp_path, borrowed_known, {})
    assert len(calls) == 1
    assert reused["/audio/a1/lesson-04/khlib.mp3"]["sha256"] == first["/audio/a1/lesson-04/khlib.mp3"]["sha256"]

    mp3.write_bytes(b"fake-audio-v2-changed")
    renewed = sound.listen(page, tmp_path, borrowed_known, {})
    assert len(calls) == 2
    assert renewed["/audio/a1/lesson-04/khlib.mp3"]["sha256"] != first["/audio/a1/lesson-04/khlib.mp3"]["sha256"]


def test_sound_cli_prescreens_measurable_faults_and_packs_short_sounds(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: measurable faults (missing words, cut ends, pauses, loudness) reach a model listener, or short sounds split per clip."""
    entries = {
        "/audio/a1/lesson-04/missing-word.mp3": _good_fact("до́брий день", sha256=_sha("missing-word"), said="добрий"),
        "/audio/a1/lesson-04/cut-edge.mp3": _good_fact("приві́т", sha256=_sha("cut-edge"), edge=-12.0),
        "/audio/a1/lesson-04/internal-pause.mp3": _good_fact("до́брий друг", sha256=_sha("internal-pause"), gap_ms=180),
        "/audio/a1/lesson-04/late-start.mp3": _good_fact("сік", sha256=_sha("late-start"), wait=0.80),
        "/audio/a1/lesson-04/too-loud.mp3": _good_fact("до́бре", sha256=_sha("too-loud"), loudness=-10.0),
        "/audio/a1/lesson-04/wrong-word.mp3": _good_fact("до́брий друг", sha256=_sha("wrong-word"), said="добрий друх", instead="добрий друх", by=6.2),
    }
    for i in range(20):
        entries[f"/audio/a1/lesson-04/w{i:02d}.mp3"] = _good_fact(f"сло́во {i}", sha256=_sha(f"word-{i}"), seconds=1.2)
    # Duplicate digest for w00 under another filename must be deduplicated in the same plan.
    entries["/audio/a1/lesson-04/w00_copy.mp3"] = dict(entries["/audio/a1/lesson-04/w00.mp3"])

    receipt = _write_receipt(tmp_path / "receipt.json", entries)
    plan_file = tmp_path / "plan.json"
    heard_file = tmp_path / "heard.json"

    rc, plan_data = _run_sound_cli(["plan", str(receipt), "--heard", str(heard_file), "--out", str(plan_file)], capsys)
    assert rc == 0
    assert {r["name"] for r in plan_data["rejected"]} == {
        "missing-word",
        "cut-edge",
        "internal-pause",
        "late-start",
        "too-loud",
        "wrong-word",
    }
    assert plan_data["skipped"] == ["w00_copy"]
    assert len(plan_data["batches"]) == 1
    assert len(plan_data["batches"][0]["files"]) <= sound.LISTEN_MAX_FILES

    # Check-reply marks only verified clean JSON verdicts as heard, so a second `plan` skips all 20.
    reply_file = tmp_path / "reply.jsonl"
    reply_file.write_text(
        "\n".join(
            json.dumps({"name": f"w{i:02d}", "heard": f"сло́во {i}", "right": "yes", "fault": ""}, ensure_ascii=False)
            for i in range(20)
        ),
        encoding="utf-8",
    )
    rc_chk, chk_data = _run_sound_cli(["check-reply", str(plan_file), str(reply_file), "--heard", str(heard_file)], capsys)
    assert rc_chk == 0 and not chk_data["aborted"] and len(chk_data["newly_heard"]) == 20

    rc2, plan2 = _run_sound_cli(["plan", str(receipt), "--heard", str(heard_file)], capsys)
    assert rc2 == 0 and plan2["batches"] == [] and len(plan2["skipped"]) == 21


def _lost_words(text: str, said: str, sha256: str = "") -> bool:
    fact = _good_fact(text, sha256=sha256 or _sha("one-breath"), said=said)
    return any("missing word" in fault for fault in sound.prescreen_faults(fact, fact["loudness"], word=text, computer=True))


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("Як вас зва́ти?", "як васвати"),
        ("Як вас зва́ти?", "як вазвати"),
        ("Так, тут мак!", "так тотмак"),
        ("Це мій та́то.", "це мітато"),
        # Tie boundary: edits(without, heard) == edits(whole, heard) == 1 (one swallowed letter in a two-letter word).
        ("Це не кіт.", "це нкіт"),
    ],
)
def test_words_said_in_one_breath_are_not_reported_as_missing(text: str, said: str) -> None:
    """Defect class: run-together words or a single swallowed letter (including the edits(without) == whole tie) are falsely reported as missing."""
    assert not _lost_words(text, said)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("Як вас зва́ти?", "як звати"),
        ("Як вас зва́ти?", "як вас"),
        ("Як вас зва́ти?", "вазвати"),
        ("Це не кіт.", "це кіт"),
        # The lost word also stands inside another word or a second time in the line.
        ("Це не ме́неджер.", "це менеджер"),
        ("Так, це так.", "так це"),
    ],
)
def test_a_lost_word_is_refused_even_when_its_letters_stand_elsewhere(text: str, said: str) -> None:
    assert _lost_words(text, said)


def test_a_proven_row_settles_lost_words_only_for_its_own_file_and_words(monkeypatch: pytest.MonkeyPatch) -> None:
    mine, text = _sha("proven"), "Як вас зва́ти?"
    monkeypatch.setitem(sound.vowels.MISHEARD_SOUND, mine, ("як вас звати", "як звати"))
    assert not _lost_words(text, "як звати", mine)
    assert _lost_words(text, "як звати", _sha("another file"))
    assert _lost_words(text, "як вас", mine)
    assert _lost_words("Як тебе́ зва́ти?", "як звати", mine)


def test_changed_stress_or_punctuation_or_bytes_requeues_listening(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-03 / F3 defect class: changing only stress mark, punctuation, or audio bytes on a recording is silently skipped."""
    digest = _sha("zamok-audio")
    heard_file = tmp_path / "heard.json"
    sound.save_heard_digests(heard_file, [sound.listen_digest_key(digest, "за́мок")])

    # Same digest + same exact text -> skipped.
    r_same = _write_receipt(tmp_path / "same.json", {"/audio/a1/lesson-04/zamok.mp3": _good_fact("за́мок", sha256=digest)})
    rc, p_same = _run_sound_cli(["plan", str(r_same), "--heard", str(heard_file)], capsys)
    assert rc == 0 and p_same["batches"] == [] and p_same["skipped"] == ["zamok"]

    # Same digest + changed stress mark («замо́к») -> MUST be queued again!
    r_stress = _write_receipt(tmp_path / "stress.json", {"/audio/a1/lesson-04/zamok.mp3": _good_fact("замо́к", sha256=digest)})
    rc, p_stress = _run_sound_cli(["plan", str(r_stress), "--heard", str(heard_file)], capsys)
    assert rc == 0 and len(p_stress["batches"]) == 1

    # Same digest + changed punctuation («за́мок?») -> MUST be queued again!
    r_punct = _write_receipt(tmp_path / "punct.json", {"/audio/a1/lesson-04/zamok.mp3": _good_fact("за́мок?", sha256=digest)})
    rc, p_punct = _run_sound_cli(["plan", str(r_punct), "--heard", str(heard_file)], capsys)
    assert rc == 0 and len(p_punct["batches"]) == 1

    # Same text + changed audio bytes -> MUST be queued again!
    r_bytes = _write_receipt(tmp_path / "bytes.json", {"/audio/a1/lesson-04/zamok.mp3": _good_fact("за́мок", sha256=_sha("zamok-take2"))})
    rc, p_bytes = _run_sound_cli(["plan", str(r_bytes), "--heard", str(heard_file)], capsys)
    assert rc == 0 and len(p_bytes["batches"]) == 1


def test_listener_no_sound_and_fail_closed_reply_parsing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """F4 defect class: missing audio, no-sound replies, fault verdicts, or arbitrary text fail open and mark clips heard."""
    # 1. Missing or empty audio on disk fails at `sound plan` (exit 2) before any model runs.
    audio_root = tmp_path / "public"
    (audio_root / "audio/a1/lesson-04").mkdir(parents=True)
    (audio_root / "audio/a1/lesson-04/empty.mp3").write_bytes(b"")
    r_miss = _write_receipt(
        tmp_path / "miss.json",
        {
            "/audio/a1/lesson-04/missing.mp3": _good_fact("хліб", sha256=_sha("m1")),
            "/audio/a1/lesson-04/empty.mp3": _good_fact("сік", sha256=_sha("m2")),
        },
    )
    rc_miss, data_miss = _run_sound_cli(["plan", str(r_miss), "--audio-root", str(audio_root)], capsys)
    assert rc_miss == 2 and set(data_miss["missing_audio"]) == {"missing", "empty"}

    # 2. Real and ordinary no-sound wordings are detected; a clean note mentioning "cannot hear any fault" is NOT misclassified.
    no_sound_replies = [
        '{"name": "lesson-04-street", "heard": null, "error": "Cannot hear l04.mp3: file viewer returned a text transcript instead of audio; nothing judged."}',
        "For all three audio files (`w01.mp3`, `w02.mp3`, and `w03.mp3`), the file viewing tool returned a timestamped text transcript instead of sound.",
        "I received text transcripts instead of sound for all seven audio files (`w01.mp3`–`w07.mp3`), so I am judging nothing in any of them.",
        "I can't hear the audio; I only see a transcript.",
        "I am unable to listen to audio files.",
        "No sound was delivered.",
        "",
    ]
    for reply in no_sound_replies:
        assert sound.listener_got_no_sound(reply), f"missed no-sound reply: {reply!r}"
    assert not sound.listener_got_no_sound("I cannot hear any fault in w03.mp3.")

    # 3. Fail-closed check-reply CLI: freeform fault text or structured fault verdict NEVER marks a clip heard.
    r_two = _write_receipt(
        tmp_path / "two.json",
        {
            "/audio/a1/lesson-04/a.mp3": _good_fact("хліб", sha256=_sha("a")),
            "/audio/a1/lesson-04/b.mp3": _good_fact("сік", sha256=_sha("b")),
        },
    )
    plan_file = tmp_path / "two-plan.json"
    heard_file = tmp_path / "two-heard.json"
    assert _run_sound_cli(["plan", str(r_two), "--out", str(plan_file)], capsys)[0] == 0

    freeform_fault = tmp_path / "freeform.txt"
    freeform_fault.write_text("a: FAULT, wrong stress, unusable\n", encoding="utf-8")
    rc_ff, res_ff = _run_sound_cli(["check-reply", str(plan_file), str(freeform_fault), "--heard", str(heard_file)], capsys)
    assert rc_ff == 1 and res_ff["aborted"] and res_ff["reason"] == "unverified_reply"
    assert res_ff["newly_heard"] == [] and not heard_file.exists()

    # Structured reply with 1 clean clip (b) and 1 faulty clip (a): ONLY clean clip (b) is recorded as heard!
    mixed_reply = tmp_path / "mixed.jsonl"
    mixed_reply.write_text(
        json.dumps({"name": "a", "heard": "хліп", "right": "no", "fault": "final б devoiced"}, ensure_ascii=False)
        + "\n"
        + json.dumps({"name": "b", "heard": "сік", "right": "yes", "fault": ""}, ensure_ascii=False),
        encoding="utf-8",
    )
    rc_mix, res_mix = _run_sound_cli(["check-reply", str(plan_file), str(mixed_reply), "--heard", str(heard_file)], capsys)
    assert rc_mix == 1 and not res_mix["aborted"]
    assert res_mix["newly_heard"] == [[_sha("b"), "сік"]]
    assert [f["name"] for f in res_mix["faults"]] == ["a"]

    # 4. Multi-batch fail-fast: first no-sound reply aborts remaining batches at runs == 1.
    many = [
        sound.ListeningItem(f"c{i:02d}", _sha(f"clip-{i}"), f"фра́за {i}", _good_fact(f"фра́за {i}", sha256=_sha(f"clip-{i}"), seconds=20.0))
        for i in range(16)
    ]
    multi_plan = sound.plan_listening(many, max_files=2, max_clips_per_file=2, max_file_seconds=45.0)
    assert len(multi_plan.batches) >= 3
    invoked = 0

    def broken(_batch: sound.ListeningBatch) -> str:
        nonlocal invoked
        invoked += 1
        return no_sound_replies[3]

    res = sound.run_listening_plan(multi_plan, broken)
    assert res.aborted and res.reason == "listener_got_no_sound"
    assert res.runs == 1 and invoked == 1 and res.skipped_batches == len(multi_plan.batches) - 1


# ---------- 3. No check weakened: lessons 4, 8, and 9 faults still found + zero false positives on lessons 1-10 ----------


def test_all_real_faults_from_lessons_4_and_8_9_are_still_caught(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Requirement 3 / F5 defect class: reducing runs either drops real faults on lessons 4/8/9 or falsely rejects accepted lessons 1-10 recordings."""
    receipt_entries = {
        # Lesson 4 programmatic faults (caught at 0 model runs):
        "/audio/a1/lesson-04/l04-i.mp3": _good_fact("і", sha256=_sha("l04-i-bad"), seconds=0.12, edge=-10.0),
        "/audio/a1/lesson-04/l04-lis.mp3": _good_fact("ліс", sha256=_sha("l04-lis-bad"), said="ліз", instead="ліз", by=5.5),
        "/audio/a1/lesson-04/l04-tse-khlib.mp3": _good_fact("Це хліб.", sha256=_sha("l04-khlib-bad"), said="це хліп", instead="це хліп", by=5.2),
        "/audio/a1/lesson-04/l04-dobryi-druh.mp3": _good_fact("до́брий друг", sha256=_sha("l04-druh-bad"), said="добрий друх", instead="добрий друх", by=6.1, gap_ms=140),
        "/audio/a1/lesson-04/l04-street-clipped.mp3": _good_fact("Приві́т! Як спра́ви?", sha256=_sha("l04-street-clip"), edge=-14.0),
        "/audio/a1/lesson-04/l04-street-loud.mp3": _good_fact("До́бре!", sha256=_sha("l04-street-loud"), loudness=-11.5),
        "/audio/a1/lesson-04/l04-mariia-da.mp3": _good_fact("А Марі́я і Ві́ра — там, де банк.", sha256=_sha("l04-mariia-da"), said="а марія і віра там да банк", instead="а марія і віра там да банк", by=5.4),
        # Lesson 9 programmatic faults (caught at 0 model runs):
        "/audio/a1/lesson-09/l09-kyikh.mp3": _good_fact("Ки́їв", sha256=_sha("l09-kyikh"), said="киїх", instead="киїх", by=5.8),
        "/audio/a1/lesson-09/l09-pobechennia.mp3": _good_fact("До поба́чення!", sha256=_sha("l09-pobech"), said="до побечення", instead="до побечення", by=5.1),
        # Ear-only faults on lessons 4, 8, and 9 (MUST still reach the model listener):
        "/audio/a1/lesson-04/l04-spravy-rising.mp3": _good_fact("спра́ви", sha256=_sha("l04-spravy-rise")),
        "/audio/a1/lesson-04/l04-street-rising-bank.mp3": _good_fact("Вона́ там, де банк.", sha256=_sha("l04-bank-rise")),
        "/audio/a1/lesson-08/l08-family-chuckle.mp3": _good_fact("А це хто?", sha256=_sha("l08-family-chuckle")),
        "/audio/a1/lesson-09/l09-first-meeting-same-voice.mp3": _good_fact("Мене́ зва́ти Марі́я.", sha256=_sha("l09-same-voice")),
    }
    receipt = _write_receipt(tmp_path / "faults-receipt.json", receipt_entries)
    rc, plan_data = _run_sound_cli(["plan", str(receipt)], capsys)
    assert rc == 0
    assert {r["name"] for r in plan_data["rejected"]} == {
        "l04-i",
        "l04-lis",
        "l04-tse-khlib",
        "l04-dobryi-druh",
        "l04-street-clipped",
        "l04-street-loud",
        "l04-mariia-da",
        "l09-kyikh",
        "l09-pobechennia",
    }
    sent_names = {entry["name"] for b in plan_data["batches"] for f in b["files"] for entry in f}
    assert sent_names == {
        "l04-spravy-rising",
        "l04-street-rising-bank",
        "l08-family-chuckle",
        "l09-first-meeting-same-voice",
    }
    assert len(plan_data["batches"]) == 1

    # F5: verify ZERO false-positive rejections of any kind across ALL accepted recordings in lessons 1 to 10!
    for lesson_num in range(1, 11):
        receipt_path = ROOT / f"plans/a1-course/lessons/lesson-{lesson_num:02d}/receipt.json"
        rc_l, plan_l = _run_sound_cli(["plan", str(receipt_path)], capsys)
        assert rc_l == 0
        assert plan_l["rejected"] == [], f"lesson-{lesson_num:02d} false rejections: {plan_l['rejected']}"


# ---------- 4. AC-02: End-to-end replay of Lesson 4 through production CLI needs at most 15 runs ----------


def test_lesson_04_replay_needs_at_most_15_model_runs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-02: replay Lesson 4's 28 December work through `sound` and `teacher_read` CLIs and prove total runs <= 15."""
    from tests.review.test_teacher_read import _real_a1_lesson, _write_a1_receipt, _write_a1_step_proof_files

    total_runs = 0
    heard_file = tmp_path / "heard.json"

    # Phase 1: Authoring, scene directions, text edits, and sound installation (lead4-w04, lead4-stage04, lead4-x04, lead4-y04).
    total_runs += 4

    # Phase 2: Listening replay via `sound plan` + `sound check-reply` across all three waves of 28 December.
    wave1_good = {
        f"/audio/a1/lesson-04/l04-w1-{i:02d}.mp3": _good_fact(f"сло́во {i}", sha256=_sha(f"w1-good-{i}"), seconds=1.3)
        for i in range(25)
    } | {
        "/audio/a1/lesson-04/lesson-04-shop-t1.mp3": _good_fact("До́брий день! Хліб, будь ла́ска.", sha256=_sha("shop-t1"), seconds=14.0),
    }
    wave1_bad = {
        "/audio/a1/lesson-04/i-clipped.mp3": _good_fact("і", sha256=_sha("w1-i"), seconds=0.11, edge=-10.0),
        "/audio/a1/lesson-04/lis-voiced.mp3": _good_fact("ліс", sha256=_sha("w1-lis"), said="ліз", instead="ліз", by=5.6),
        "/audio/a1/lesson-04/tse-khlib-p.mp3": _good_fact("Це хліб.", sha256=_sha("w1-khlib"), said="це хліп", instead="це хліп", by=5.2),
        "/audio/a1/lesson-04/tse-zub-p.mp3": _good_fact("Це зуб.", sha256=_sha("w1-zub"), said="це зуп", instead="це зуп", by=5.0),
        "/audio/a1/lesson-04/dobryi-druh-x.mp3": _good_fact("до́брий друг", sha256=_sha("w1-druh"), said="добрий друх", instead="добрий друх", by=6.2),
        "/audio/a1/lesson-04/street-clip.mp3": _good_fact("Приві́т! Як спра́ви?", sha256=_sha("w1-street"), edge=-13.0),
    }
    r1 = _write_receipt(tmp_path / "w1-receipt.json", {**wave1_good, **wave1_bad})
    p1 = tmp_path / "w1-plan.json"
    rc, d1 = _run_sound_cli(["plan", str(r1), "--heard", str(heard_file), "--out", str(p1)], capsys)
    assert rc == 0 and len(d1["rejected"]) == len(wave1_bad) and len(d1["batches"]) == 1
    rep1 = tmp_path / "w1-reply.jsonl"
    rep1.write_text(
        "\n".join(
            json.dumps({"name": e["name"], "heard": e["word"], "right": "yes", "fault": ""}, ensure_ascii=False)
            for f in d1["batches"][0]["files"]
            for e in f
        ),
        encoding="utf-8",
    )
    rc, res1 = _run_sound_cli(["check-reply", str(p1), str(rep1), "--heard", str(heard_file)], capsys)
    assert rc == 0 and res1["runs"] == 1
    total_runs += res1["runs"]

    # Wave 2: replacement takes — already-heard wave1 items skipped, bad replacements rejected by pre-screen, clean ones packed into 1 run.
    wave2_bad = {
        f"/audio/a1/lesson-04/druh-bad-{k}.mp3": _good_fact("до́брий друг", sha256=_sha(f"druh-bad-{k}"), said="добрий друх", instead="добрий друх", by=6.0, gap_ms=120)
        for k in range(1, 9)
    } | {
        "/audio/a1/lesson-04/mariia-da.mp3": _good_fact("А Марі́я і Ві́ра — там, де банк.", sha256=_sha("mariia-da"), said="а марія і віра там да банк", instead="а марія і віра там да банк", by=5.4),
    }
    wave2_good = {
        "/audio/a1/lesson-04/tse-khlib-t3.mp3": _good_fact("Це хліб.", sha256=_sha("khlib-t3"), seconds=1.2),
        "/audio/a1/lesson-04/lis-t3.mp3": _good_fact("ліс", sha256=_sha("lis-t3"), seconds=1.0),
        "/audio/a1/lesson-04/spravy-t2.mp3": _good_fact("спра́ви", sha256=_sha("spravy-t2"), seconds=1.1),
        "/audio/a1/lesson-04/olha-t2.mp3": _good_fact("О́льга", sha256=_sha("olha-t2"), seconds=1.0),
        "/audio/a1/lesson-04/i-t2.mp3": _good_fact("і", sha256=_sha("i-t2"), seconds=0.6),
        "/audio/a1/lesson-04/street-final.mp3": _good_fact("Приві́т! Як спра́ви?", sha256=_sha("street-final"), seconds=15.0),
        "/audio/a1/lesson-04/mariia-final.mp3": _good_fact("А Марі́я і Ві́ра — там, де банк.", sha256=_sha("mariia-final"), seconds=3.2),
    }
    r2 = _write_receipt(tmp_path / "w2-receipt.json", {**wave1_good, **wave2_bad, **wave2_good})
    p2 = tmp_path / "w2-plan.json"
    rc, d2 = _run_sound_cli(["plan", str(r2), "--heard", str(heard_file), "--out", str(p2)], capsys)
    assert rc == 0 and len(d2["skipped"]) == len(wave1_good) and len(d2["rejected"]) == len(wave2_bad) and len(d2["batches"]) == 1
    rep2 = tmp_path / "w2-reply.jsonl"
    rep2.write_text(
        "\n".join(
            json.dumps({"name": e["name"], "heard": e["word"], "right": "yes", "fault": ""}, ensure_ascii=False)
            for f in d2["batches"][0]["files"]
            for e in f
        ),
        encoding="utf-8",
    )
    rc, res2 = _run_sound_cli(["check-reply", str(p2), str(rep2), "--heard", str(heard_file)], capsys)
    assert rc == 0 and res2["runs"] == 1
    total_runs += res2["runs"]

    # Wave 3: A/B doubts — already-heard skipped, 1 no-sound fail-fast probe (aborted), then 1 healthy packed run.
    wave3 = {
        **wave2_good,
        "/audio/a1/lesson-04/ab-new-1.mp3": _good_fact("Ду́же дя́кую!", sha256=_sha("ab-new-1"), seconds=1.5),
        "/audio/a1/lesson-04/ab-new-2.mp3": _good_fact("До поба́чення!", sha256=_sha("ab-new-2"), seconds=1.6),
    }
    r3 = _write_receipt(tmp_path / "w3-receipt.json", wave3)
    p3 = tmp_path / "w3-plan.json"
    rc, d3 = _run_sound_cli(["plan", str(r3), "--heard", str(heard_file), "--out", str(p3)], capsys)
    assert rc == 0 and len(d3["skipped"]) == len(wave2_good) and len(d3["batches"]) == 1
    rep3_bad = tmp_path / "w3-nosound.txt"
    rep3_bad.write_text("For `w01.mp3`, the file viewing tool returned a timestamped text transcript instead of sound.", encoding="utf-8")
    rc_bad, res3_bad = _run_sound_cli(["check-reply", str(p3), str(rep3_bad), "--heard", str(heard_file)], capsys)
    assert rc_bad == 1 and res3_bad["aborted"] and res3_bad["runs"] == 1
    total_runs += res3_bad["runs"]

    rep3_ok = tmp_path / "w3-ok.jsonl"
    rep3_ok.write_text(
        "\n".join(
            json.dumps({"name": e["name"], "heard": e["word"], "right": "yes", "fault": ""}, ensure_ascii=False)
            for f in d3["batches"][0]["files"]
            for e in f
        ),
        encoding="utf-8",
    )
    rc_ok, res3_ok = _run_sound_cli(["check-reply", str(p3), str(rep3_ok), "--heard", str(heard_file)], capsys)
    assert rc_ok == 0 and res3_ok["runs"] == 1
    total_runs += res3_ok["runs"]

    # Phase 3: Reading, Ukrainian check, closing reading, and review of record via `teacher_read check-step` CLI.
    repo = tmp_path / "repo"
    repo.mkdir()
    dist = _real_a1_lesson(repo, number=4)
    _write_a1_step_proof_files(repo, number=4, unit=1)
    _write_a1_receipt(repo, number=4, recorded_at="2026-12-28T14:32:03Z")
    fp = tr.extract_page_content("a1/lesson-04", root=repo, dist=dist).fingerprint
    snd = tr._a1_sound_sha_for_page("a1/lesson-04", repo)
    comp_file = tmp_path / "completed.json"
    completed: dict[str, list[str | None]] = {}

    def ask_step(step: str, *, must_count: int | None = None) -> tuple[int, dict[str, Any]]:
        comp_file.write_text(json.dumps(completed), encoding="utf-8")
        argv = ["check-step", "a1/lesson-04", "--step", step, "--dist", str(dist), "--completed-json", str(comp_file)]
        if must_count is not None:
            argv.extend(["--teacher-must-count", str(must_count)])
        return _run_step_cli(argv, repo, capsys)

    # 1. lead4-ukr04s (needed)
    rc, d = ask_step("ukrainian_check")
    assert rc == 0 and d["action"] == "run"
    completed["ukrainian_check"] = [fp, None]
    total_runs += 1

    # 2. lead4-close04 before teacher_read -> blocked as "wait" (exit 1, 0 runs!)
    rc, d = ask_step("final_read")
    assert rc == 1 and d["action"] == "wait" and "teacher_read" in d["missing"]

    # 3. cto-teach-a1-lesson-04 (needed, returns must=[])
    rc, d = ask_step("teacher_read")
    assert rc == 0 and d["action"] == "run"
    completed["teacher_read"] = [fp, None]
    total_runs += 1

    # 4. lead4-ukr04t (same digest -> skip, 0 runs!)
    rc, d = ask_step("ukrainian_check", must_count=0)
    assert rc == 0 and d["action"] == "skip"

    # 5. cto-teach-a1-lesson-04-b (teacher_reread when must=[] -> skip, 0 runs!)
    rc, d = ask_step("teacher_reread", must_count=0)
    assert rc == 0 and d["action"] == "skip"

    # 6. lead4-close04b (needed now that sound + ukrainian_check + clean teacher_read settled!)
    rc, d = ask_step("final_read", must_count=0)
    assert rc == 0 and d["action"] == "run"
    completed["final_read"] = [fp, snd]
    total_runs += 1

    # 7. lead4-close04c (same text & sound digest -> skip, 0 runs!)
    rc, d = ask_step("final_read", must_count=0)
    assert rc == 0 and d["action"] == "skip"

    # 8. lead4-ror04a (review of record -> needed)
    rc, d = ask_step("review_of_record", must_count=0)
    assert rc == 0 and d["action"] == "run"
    completed["review_of_record"] = [fp, snd]
    total_runs += 1

    final_times = {
        "sources": "2026-12-23T22:18:09Z",
        "plan": "2026-12-24T22:17:13Z",
        "write": "2026-12-24T22:18:25Z",
        "edit": "2026-12-24T22:27:13Z",
        "auto_checks": "2026-12-28T14:32:24Z",
        "sound": "2026-12-28T14:32:03Z",
        "ukrainian_check": "2026-12-28T14:09:04Z",
        "teacher_read": "2026-12-28T14:53:53Z",
        "final_read": "2026-12-28T15:00:45Z",
        "publish": "2026-12-28T15:05:00Z",
    }
    assert tr.validate_step_order(WORKFLOW_A1, final_times, page="a1/lesson-04", needs_owner=False, nothing_repaired=True) == []

    # 4 authoring + 4 listening (incl. 1 fail-fast no-sound probe) + 4 reading/review = 12 runs <= 15 (down from 57!).
    assert total_runs == 12
    assert total_runs <= 15


def test_check_all_accepts_clean_lesson_without_reread_and_rejects_changed_text(tmp_path: Path) -> None:
    """AC-03 defect class: check_all either rejects a clean first reading without reread or accepts changed HTML text."""
    from tests.review.test_teacher_read import _real_a1_lesson, _settle_lesson

    dist = _real_a1_lesson(tmp_path, number=4)
    rec_path = _settle_lesson(tmp_path, 4, 11)
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    rec["step_timestamps"].pop("teacher_reread")
    rec["step_timestamps"]["ukrainian_check"] = "2026-12-25T10:30:00Z"
    rec_path.write_text(json.dumps(rec), encoding="utf-8")

    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    html_path = dist / "a1/lesson-04/index.html"
    original_html = html_path.read_text(encoding="utf-8")
    assert "</main>" in original_html
    html_path.write_text(original_html.replace("</main>", "<p>Нове речення.</p></main>", 1), encoding="utf-8")
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("text changed" in f or "fingerprint" in f for f in faults), faults


# ---------- 5. Round 2 hardening: strict check-reply (F7/F10) and multi-workflow check-step (F8/F9) ----------


def test_check_reply_rejects_mismatched_heard_non_yes_verdicts_missing_right_and_duplicates(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """F7 defect class: check-reply marks a clip heard on wrong heard text, non-'yes' verdict, missing right, or duplicate rows."""
    clips = {
        "/audio/a1/lesson-04/c_wrong_word.mp3": _good_fact("Андрі́й,", sha256=_sha("c1")),
        "/audio/a1/lesson-04/c_bool_false.mp3": _good_fact("хліб", sha256=_sha("c2")),
        "/audio/a1/lesson-04/c_cap_no.mp3": _good_fact("сік", sha256=_sha("c3")),
        "/audio/a1/lesson-04/c_stress_wrong.mp3": _good_fact("до́брий", sha256=_sha("c4")),
        "/audio/a1/lesson-04/c_verdict_fail.mp3": _good_fact("день", sha256=_sha("c5")),
        "/audio/a1/lesson-04/c_faults_list.mp3": _good_fact("банк", sha256=_sha("c6")),
        "/audio/a1/lesson-04/c_error_field.mp3": _good_fact("ліс", sha256=_sha("c7")),
        "/audio/a1/lesson-04/c_unintelligible.mp3": _good_fact("зуб", sha256=_sha("c8")),
        "/audio/a1/lesson-04/c_missing_right.mp3": _good_fact("де", sha256=_sha("c9")),
        "/audio/a1/lesson-04/c_dup_override.mp3": _good_fact("тут", sha256=_sha("c10")),
        "/audio/a1/lesson-04/c_clean.mp3": _good_fact("там", sha256=_sha("c11")),
    }
    receipt = _write_receipt(tmp_path / "f7-receipt.json", clips)
    plan_file = tmp_path / "f7-plan.json"
    heard_file = tmp_path / "f7-heard.json"
    assert _run_sound_cli(["plan", str(receipt), "--out", str(plan_file)], capsys)[0] == 0

    rows = [
        {"name": "c_wrong_word", "heard": "зовсім інше", "right": "yes", "fault": ""},
        {"name": "c_bool_false", "heard": "хліб", "right": False, "fault": ""},
        {"name": "c_cap_no", "heard": "сік", "right": "No", "fault": ""},
        {"name": "c_stress_wrong", "heard": "добрий", "right": "yes", "stress": "wrong"},
        {"name": "c_verdict_fail", "heard": "день", "right": "yes", "verdict": "FAIL"},
        {"name": "c_faults_list", "heard": "банк", "right": "yes", "faults": ["cut end"]},
        {"name": "c_error_field", "heard": "ліс", "right": "yes", "error": "clip cut"},
        {"name": "c_unintelligible", "heard": "[unintelligible]", "right": "yes", "fault": ""},
        {"name": "c_missing_right", "heard": "де"},
        {"name": "c_dup_override", "heard": "тут", "right": "no", "fault": "clipped"},
        {"name": "c_dup_override", "heard": "тут", "right": "yes", "fault": ""},
        {"name": "c_clean", "heard": "там", "right": "yes", "fault": ""},
    ]
    reply_file = tmp_path / "f7-reply.jsonl"
    reply_file.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")

    rc, res = _run_sound_cli(["check-reply", str(plan_file), str(reply_file), "--heard", str(heard_file)], capsys)
    assert rc == 1
    assert res["newly_heard"] == [[_sha("c11"), "там"]]
    assert res["unheard"] == ["c_missing_right"]
    assert {f["name"] for f in res["faults"]} == {
        "c_wrong_word",
        "c_bool_false",
        "c_cap_no",
        "c_stress_wrong",
        "c_verdict_fail",
        "c_faults_list",
        "c_error_field",
        "c_unintelligible",
        "c_dup_override",
    }


def test_check_reply_supports_batch_selection_on_multi_batch_lesson_9_plan(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """F10 defect class: check-reply cannot validate a single batch of a multi-batch plan (such as Lesson 9's 2 batches)."""
    plan_file = tmp_path / "l09-plan.json"
    heard_file = tmp_path / "l09-heard.json"
    l09_receipt = ROOT / "plans/a1-course/lessons/lesson-09/receipt.json"
    rc, plan_data = _run_sound_cli(["plan", str(l09_receipt), "--out", str(plan_file)], capsys)
    assert rc == 0 and len(plan_data["batches"]) == 2

    for batch_num, batch in enumerate(plan_data["batches"], start=1):
        reply_file = tmp_path / f"l09-b{batch_num}.jsonl"
        reply_file.write_text(
            "\n".join(
                json.dumps({"name": e["name"], "heard": e["word"], "right": "yes", "fault": ""}, ensure_ascii=False)
                for f in batch["files"]
                for e in f
            ),
            encoding="utf-8",
        )
        rc_b, res_b = _run_sound_cli(
            ["check-reply", str(plan_file), str(reply_file), "--heard", str(heard_file), "--batch", str(batch_num)],
            capsys,
        )
        assert rc_b == 0 and not res_b["aborted"] and res_b["runs"] == 1 and res_b["faults"] == [] and res_b["unheard"] == []

    rc_after, plan_after = _run_sound_cli(["plan", str(l09_receipt), "--heard", str(heard_file)], capsys)
    assert rc_after == 0 and plan_after["batches"] == []

    # Out-of-range --batch exits 2 cleanly.
    assert sound.main(["check-reply", str(plan_file), str(tmp_path / "l09-b1.jsonl"), "--batch", "3"]) == 2
    capsys.readouterr()


def test_check_step_uses_page_workflow_for_bio_hist_and_refuses_unknown_or_premature_steps(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """F8 / F9 defect class: check-step demands ukrainian_check on bio/hist pages, allows unknown/premature steps, or skips reread when before_fingerprint is set."""
    from tests.review.test_teacher_read import _real_a1_lesson, _settle_lesson

    # F8: bio and hist workflows have no ukrainian_check; settled teacher_reread unlocks final_read.
    bio_rec = json.loads((ROOT / "plans/teacher-reads/bio/petro-sahaidachnyi.json").read_text(encoding="utf-8"))
    bio_fp = bio_rec["fingerprint"]
    d_bio_ready = tr.step_decision(
        "final_read",
        page="bio/petro-sahaidachnyi",
        fingerprint=bio_fp,
        completed={"teacher_reread": (bio_fp, None)},
    )
    assert d_bio_ready.action == "run"
    d_bio_wait = tr.step_decision(
        "final_read",
        page="bio/petro-sahaidachnyi",
        fingerprint=bio_fp,
        completed={},
    )
    assert d_bio_wait.action == "wait" and d_bio_wait.missing == ("teacher_reread",)

    hist_rec = json.loads((ROOT / "plans/teacher-reads/hist/vistula-1947.json").read_text(encoding="utf-8"))
    hist_fp = hist_rec["fingerprint"]
    d_hist_ready = tr.step_decision(
        "final_read",
        page="hist/vistula-1947",
        fingerprint=hist_fp,
        completed={"teacher_reread": (hist_fp, None)},
    )
    assert d_hist_ready.action == "run"

    # Also test `check-step` CLI directly on a built bio page fixture.
    bio_root = tmp_path / "bio_repo"
    (bio_root / "plans/workflow").mkdir(parents=True)
    (bio_root / "plans/workflow/life.json").write_text((ROOT / "plans/workflow/life.json").read_text(encoding="utf-8"), encoding="utf-8")
    bio_dist = bio_root / "site/dist"
    bio_html = bio_dist / "bio/test-life/index.html"
    bio_html.parent.mkdir(parents=True)
    bio_html.write_text("<main><h1>Тест</h1><p>Біографічний текст.</p></main>", encoding="utf-8")
    life_fp = tr.extract_page_content("bio/test-life", root=bio_root, dist=bio_dist).fingerprint
    bio_rec_path = tr.record_path("bio/test-life", bio_root)
    bio_rec_path.parent.mkdir(parents=True, exist_ok=True)
    bio_rec_path.write_text(
        json.dumps({"page": "bio/test-life", "fingerprint": life_fp, "step_timestamps": {"teacher_reread": "2026-12-28T10:00:00Z"}}),
        encoding="utf-8",
    )
    rc_bf, res_bf = _run_step_cli(["check-step", "bio/test-life", "--step", "final_read", "--dist", str(bio_dist)], bio_root, capsys)
    assert rc_bf == 0 and res_bf["action"] == "run"

    # F9: empty A1 lesson refuses publish, teacher_repairs, owner_read as wait (exit 1) and unknown step as exit 2.
    a1_root = tmp_path / "a1_empty"
    a1_root.mkdir()
    a1_dist = _real_a1_lesson(a1_root, number=4)
    for step_name, expected_missing in (
        ("publish", "final_read"),
        ("teacher_repairs", "teacher_read"),
        ("owner_read", "publish"),
    ):
        rc_s, res_s = _run_step_cli(["check-step", "a1/lesson-04", "--step", step_name, "--dist", str(a1_dist)], a1_root, capsys)
        assert rc_s == 1 and res_s["action"] == "wait" and expected_missing in res_s["missing"]
    assert tr.main(["check-step", "a1/lesson-04", "--step", "final_raed", "--dist", str(a1_dist)], root=a1_root) == 2
    capsys.readouterr()

    # F9: a record with must=[] AND before_fingerprint set MUST NOT skip teacher_reread.
    rec_path = _settle_lesson(a1_root, 4, 11)
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    rec["before_fingerprint"] = "0" * 64
    rec["step_timestamps"].pop("teacher_reread")
    rec_path.write_text(json.dumps(rec), encoding="utf-8")
    rc_rr, res_rr = _run_step_cli(["check-step", "a1/lesson-04", "--step", "teacher_reread", "--dist", str(a1_dist)], a1_root, capsys)
    assert rc_rr == 0 and res_rr["action"] == "run"
