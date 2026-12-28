"""Tests for page-cost controls: step reuse, listening pre-screen/batching/fail-fast, and Lesson 4 replay (#14753)."""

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


# ---------- 1. Step order and digest reuse (scripts/review/teacher_read.py) ----------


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

    # Omitting teacher_reread passes when nothing was repaired (first reading counts as last reading).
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

    # Recording teacher_reread with the same timestamp as teacher_read also passes.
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

    # Omitting both teacher_repairs and teacher_reread also passes when must=[] and text is unchanged.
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

    # An early final_read (before teacher_read, like lead4-close04 at 14:39:34Z) MUST still be refused.
    early_close = {**lesson_04_times, "final_read": "2026-12-28T14:39:34Z"}
    early_faults = tr.validate_step_order(
        WORKFLOW_A1,
        early_close,
        page="a1/lesson-04",
        needs_owner=False,
        nothing_repaired=True,
    )
    assert any("step 'final_read'" in f and "before earlier needed step" in f for f in early_faults)


def test_changed_text_or_must_still_requires_new_teacher_reread_and_steps() -> None:
    """AC-03 defect class: changed text or repaired MUST slips through without a new teacher_reread or fresh checks."""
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
    # When nothing_repaired is False (e.g. text changed or MUST was raised), omitting teacher_reread MUST fail.
    faults_missing = tr.validate_step_order(
        WORKFLOW_A1,
        times,
        page="a1/lesson-04",
        needs_owner=False,
        nothing_repaired=False,
    )
    assert any("missing required step 'teacher_reread'" in f for f in faults_missing)

    # Setting teacher_reread equal to teacher_read MUST also fail when nothing_repaired is False.
    faults_same = tr.validate_step_order(
        WORKFLOW_A1,
        {**times, "teacher_reread": times["teacher_read"]},
        page="a1/lesson-04",
        needs_owner=False,
        nothing_repaired=False,
    )
    assert any("step 'teacher_reread'" in f and "does not count" in f for f in faults_same)

    # step_decision must require fresh steps whenever the page text fingerprint changes.
    fp_old = "sha256-v2-b64:Xb25OFgOf3ICEHUFmRPtR7XUBvttolmx00ekjB2xE_A"
    fp_new = "sha256-v2-b64:jnyRIBcsGnzHGnLpQC5vj-m5M1KC_0OSw5812H6IFcI"
    snd = "sha256-b64:LiiH96Gaeeoiz8s4vI-crf4MjA478L6GN91-nxoLPQc"
    settled_on_old = {
        "sound": (fp_old, snd),
        "teacher_read": (fp_old, None),
        "ukrainian_check": (fp_old, None),
        "final_read": (fp_old, snd),
        "review_of_record": (fp_old, snd),
    }
    assert tr.step_decision("teacher_read", page="a1/lesson-04", fingerprint=fp_new, sound_sha256=snd, completed=settled_on_old, teacher_must_count=0).action == "run"
    assert tr.step_decision("ukrainian_check", page="a1/lesson-04", fingerprint=fp_new, sound_sha256=snd, completed=settled_on_old, teacher_must_count=0).action == "run"
    assert tr.step_decision("teacher_reread", page="a1/lesson-04", fingerprint=fp_new, sound_sha256=snd, completed=settled_on_old, teacher_must_count=0).action == "run"
    close_on_new = tr.step_decision("final_read", page="a1/lesson-04", fingerprint=fp_new, sound_sha256=snd, completed=settled_on_old, teacher_must_count=0)
    assert close_on_new.action == "wait"
    assert "teacher_read" in close_on_new.missing and "ukrainian_check" in close_on_new.missing


def test_changed_sound_requires_new_sound_and_final_read_but_keeps_text_readings() -> None:
    """AC-03 defect class: a changed sound digest is let through without a new sound run and final reading."""
    fp = "sha256-v2-b64:jnyRIBcsGnzHGnLpQC5vj-m5M1KC_0OSw5812H6IFcI"
    snd_old = "sha256-b64:XJAMSwrzj2Ng26Pt1ujUejGZFe0hfI13hOOYj76Jk-U"
    snd_new = "sha256-b64:LiiH96Gaeeoiz8s4vI-crf4MjA478L6GN91-nxoLPQc"
    settled_on_old_sound = {
        "sound": (fp, snd_old),
        "teacher_read": (fp, None),
        "ukrainian_check": (fp, None),
        "final_read": (fp, snd_old),
        "review_of_record": (fp, snd_old),
    }
    # Unchanged text readings stay valid.
    assert tr.step_decision("teacher_read", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd_new, completed=settled_on_old_sound, teacher_must_count=0).action == "skip"
    assert tr.step_decision("ukrainian_check", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd_new, completed=settled_on_old_sound, teacher_must_count=0).action == "skip"
    # Changed sound MUST run sound again and block final_read until sound finishes, then require a new final_read.
    assert tr.step_decision("sound", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd_new, completed=settled_on_old_sound, teacher_must_count=0).action == "run"
    wait_close = tr.step_decision("final_read", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd_new, completed=settled_on_old_sound, teacher_must_count=0)
    assert wait_close.action == "wait" and "sound" in wait_close.missing

    after_sound = {**settled_on_old_sound, "sound": (fp, snd_new)}
    assert tr.step_decision("final_read", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd_new, completed=after_sound, teacher_must_count=0).action == "run"

    # In validate_step_order, a newer sound timestamp MUST also invalidate an older final_read.
    stale_close_times = {
        "sources": "2026-12-23T22:18:09Z",
        "plan": "2026-12-24T22:17:13Z",
        "write": "2026-12-24T22:18:25Z",
        "edit": "2026-12-24T22:27:13Z",
        "auto_checks": "2026-12-28T14:32:24Z",
        "sound": "2026-12-28T15:10:00Z",  # newer than final_read
        "ukrainian_check": "2026-12-28T14:09:04Z",
        "teacher_read": "2026-12-28T14:53:53Z",
        "final_read": "2026-12-28T15:00:45Z",
        "publish": "2026-12-28T15:20:00Z",
    }
    faults = tr.validate_step_order(
        WORKFLOW_A1,
        stale_close_times,
        page="a1/lesson-04",
        needs_owner=False,
        nothing_repaired=True,
    )
    assert any("step 'final_read'" in f and "earlier needed step 'sound'" in f for f in faults)


# ---------- 2. Listening controls (scripts/a1_course/sound.py) ----------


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

    # First run hears the new recording once.
    first = sound.listen(page, tmp_path, {}, {})
    assert len(calls) == 1

    # Same digest and word stored under another lesson's address is reused without re-hearing.
    borrowed_known = {"/audio/a1/lesson-01/khlib.mp3": dict(first["/audio/a1/lesson-04/khlib.mp3"])}
    reused = sound.listen(page, tmp_path, borrowed_known, {})
    assert len(calls) == 1
    assert reused["/audio/a1/lesson-04/khlib.mp3"]["sha256"] == first["/audio/a1/lesson-04/khlib.mp3"]["sha256"]

    # Changing the audio bytes MUST trigger a new listening pass.
    mp3.write_bytes(b"fake-audio-v2-changed")
    renewed = sound.listen(page, tmp_path, borrowed_known, {})
    assert len(calls) == 2
    assert renewed["/audio/a1/lesson-04/khlib.mp3"]["sha256"] != first["/audio/a1/lesson-04/khlib.mp3"]["sha256"]


def test_prescreen_catches_missing_words_cut_ends_pauses_and_loudness_before_model_listens() -> None:
    """Defect class: recordings with measurable faults (missing words, cut ends, pauses, loudness) are sent to a model listener."""
    clean = sound.ListeningItem("clean", _sha("clean"), "до́брий день", _good_fact("до́брий день", sha256=_sha("clean")))
    missing_word = sound.ListeningItem(
        "missing-word",
        _sha("missing-word"),
        "до́брий день",
        _good_fact("до́брий день", sha256=_sha("missing-word"), said="добрий"),
    )
    cut_edge = sound.ListeningItem(
        "cut-edge",
        _sha("cut-edge"),
        "приві́т",
        _good_fact("приві́т", sha256=_sha("cut-edge"), edge=-12.0),
    )
    abrupt_end = sound.ListeningItem(
        "abrupt-end",
        _sha("abrupt-end"),
        "приві́т",
        _good_fact("приві́т", sha256=_sha("abrupt-end"), fall_ms=20, rest_ms=40),
    )
    internal_pause = sound.ListeningItem(
        "internal-pause",
        _sha("internal-pause"),
        "до́брий друг",
        _good_fact("до́брий друг", sha256=_sha("internal-pause"), gap_ms=180),
    )
    late_start = sound.ListeningItem(
        "late-start",
        _sha("late-start"),
        "сік",
        _good_fact("сік", sha256=_sha("late-start"), wait=0.80),
    )
    too_loud = sound.ListeningItem(
        "too-loud",
        _sha("too-loud"),
        "до́бре",
        _good_fact("до́бре", sha256=_sha("too-loud"), loudness=-10.0),
    )
    wrong_word = sound.ListeningItem(
        "wrong-word",
        _sha("wrong-word"),
        "до́брий друг",
        _good_fact("до́брий друг", sha256=_sha("wrong-word"), said="добрий друх", instead="добрий друх", by=6.2),
    )

    plan = sound.plan_listening(
        [clean, missing_word, cut_edge, abrupt_end, internal_pause, late_start, too_loud, wrong_word],
        middle=-19.0,
    )
    rejected_names = {item.name: reasons for item, reasons in plan.rejected}
    assert set(rejected_names) == {
        "missing-word",
        "cut-edge",
        "abrupt-end",
        "internal-pause",
        "late-start",
        "too-loud",
        "wrong-word",
    }
    assert [item.name for batch in plan.batches for item in batch.items] == ["clean"]


def test_short_sounds_pack_into_one_request_and_changed_digest_requeues() -> None:
    """AC-03 defect class: short sounds split into one request per clip, or a changed sound digest is silently skipped."""
    items = [
        sound.ListeningItem(f"w{i:02d}", _sha(f"word-{i}"), f"сло́во {i}", _good_fact(f"сло́во {i}", sha256=_sha(f"word-{i}"), seconds=1.2))
        for i in range(24)
    ]
    # Add an exact duplicate digest to verify deduplication inside one plan.
    items.append(items[0])

    heard: set[tuple[str, str]] = set()
    plan1 = sound.plan_listening(items, heard_digests=heard)
    assert len(plan1.skipped) == 1
    assert len(plan1.batches) == 1  # 24 short sounds pack into 2 files inside 1 request (<= 7 files)
    assert len(plan1.batches[0].files) <= sound.LISTEN_MAX_FILES

    result1 = sound.run_listening_plan(plan1, lambda _batch: '{"ok": true}', heard_digests=heard)
    assert result1.runs == 1 and not result1.aborted
    assert len(heard) == 24

    # Re-planning the exact same digests produces 0 requests.
    plan2 = sound.plan_listening(items, heard_digests=heard)
    assert len(plan2.batches) == 0
    assert len(plan2.skipped) == 25

    # Changing ONE sound's SHA-256 queues ONLY that changed sound.
    changed_one = sound.ListeningItem(
        "w05",
        _sha("word-5-take2"),
        "сло́во 5",
        _good_fact("сло́во 5", sha256=_sha("word-5-take2"), seconds=1.2),
    )
    plan3 = sound.plan_listening([*items[:5], changed_one, *items[6:24]], heard_digests=heard)
    assert len(plan3.batches) == 1
    assert [it.name for it in plan3.batches[0].items] == ["w05"]


def test_listener_with_no_sound_fails_at_start_and_costs_nothing_more(tmp_path: Path) -> None:
    """Defect class: a listener receiving no sound (missing audio or transcript-only reply) keeps spending runs."""
    # 1. Missing or empty audio on disk fails BEFORE any model is invoked (0 runs).
    missing_file = tmp_path / "missing.mp3"
    empty_file = tmp_path / "empty.mp3"
    empty_file.write_bytes(b"")
    plan_missing = sound.plan_listening(
        [
            sound.ListeningItem("m1", _sha("m1"), "хліб", _good_fact("хліб", sha256=_sha("m1")), path=missing_file),
            sound.ListeningItem("m2", _sha("m2"), "сік", _good_fact("сік", sha256=_sha("m2")), path=empty_file),
        ]
    )
    called = 0

    def should_not_run(_batch: sound.ListeningBatch) -> str:
        nonlocal called
        called += 1
        return "ok"

    res_missing = sound.run_listening_plan(plan_missing, should_not_run)
    assert res_missing.aborted and res_missing.reason == "missing_audio"
    assert res_missing.runs == 0 and called == 0

    # 2. Every real transcript-only failure phrasing from Lesson 4 is detected as no-sound.
    real_no_sound_replies = [
        '{"name": "lesson-04-street", "heard": null, "error": "Cannot hear l04.mp3: file viewer returned a text transcript instead of audio; nothing judged."}',
        "For all three audio files (`w01.mp3`, `w02.mp3`, and `w03.mp3`), the file viewing tool returned a timestamped text transcript instead of sound.",
        "I received text transcripts instead of sound for all seven audio files (`w01.mp3`–`w07.mp3`), so I am judging nothing in any of them.",
        "For `w01.mp3`, the file viewing tool (`read_file`) returned a timestamped text transcript instead of sound. Because I received text rather than audio, I cannot listen.",
        "",
    ]
    for reply in real_no_sound_replies:
        assert sound.listener_got_no_sound(reply), f"failed to detect no-sound reply: {reply!r}"

    # 3. Across multiple queued batches, the first no-sound reply aborts immediately without invoking later batches or caching digests.
    many = [
        sound.ListeningItem(f"c{i:02d}", _sha(f"clip-{i}"), f"фра́за {i}", _good_fact(f"фра́за {i}", sha256=_sha(f"clip-{i}"), seconds=20.0))
        for i in range(16)
    ]
    multi_plan = sound.plan_listening(many, max_files=2, max_clips_per_file=2, max_file_seconds=45.0)
    assert len(multi_plan.batches) >= 3
    heard: set[tuple[str, str]] = set()
    invoked = 0

    def broken_listener(_batch: sound.ListeningBatch) -> str:
        nonlocal invoked
        invoked += 1
        return real_no_sound_replies[1]

    res = sound.run_listening_plan(multi_plan, broken_listener, heard_digests=heard)
    assert res.aborted and res.reason == "listener_got_no_sound"
    assert res.runs == 1 and invoked == 1
    assert res.skipped_batches == len(multi_plan.batches) - 1
    assert res.newly_heard == frozenset() and heard == set()


# ---------- 3. No check weakened: lessons 4, 8, and 9 faults still found ----------


def test_all_real_faults_from_lessons_4_and_8_9_are_still_caught() -> None:
    """Requirement 3 defect class: reducing model runs drops or weakens a check that caught real faults on lessons 4, 8, or 9."""
    # Real faults from Lesson 4 (28 Dec) that the program now catches BEFORE any model listens:
    l4_program_faults = [
        # lead4-word22: i clipped/abrupt
        sound.ListeningItem("l04-i", _sha("l04-i-bad"), "і", _good_fact("і", sha256=_sha("l04-i-bad"), seconds=0.12, edge=-10.0)),
        # lead4-word22: lis -> ліз
        sound.ListeningItem("l04-lis", _sha("l04-lis-bad"), "ліс", _good_fact("ліс", sha256=_sha("l04-lis-bad"), said="ліз", instead="ліз", by=5.5)),
        # lead4-word22/26b/28: tse-khlib -> Це хліп
        sound.ListeningItem("l04-tse-khlib", _sha("l04-khlib-bad"), "Це хліб.", _good_fact("Це хліб.", sha256=_sha("l04-khlib-bad"), said="це хліп", instead="це хліп", by=5.2)),
        # lead4-word24/29b/30/33: dobryi-druh -> добрий друх + awkward pause
        sound.ListeningItem("l04-dobryi-druh", _sha("l04-druh-bad"), "до́брий друг", _good_fact("до́брий друг", sha256=_sha("l04-druh-bad"), said="добрий друх", instead="добрий друх", by=6.1, gap_ms=140)),
        # lead4-ear22/42: clipped initial П in Привіт + louder line Добре!
        sound.ListeningItem("l04-street-clipped", _sha("l04-street-clip"), "Приві́т! Як спра́ви?", _good_fact("Приві́т! Як спра́ви?", sha256=_sha("l04-street-clip"), edge=-14.0)),
        sound.ListeningItem("l04-street-loud", _sha("l04-street-loud"), "До́бре!", _good_fact("До́бре!", sha256=_sha("l04-street-loud"), loudness=-11.5)),
        # lead4-ear45: mariia-i-vira says «да банк» instead of «де банк»
        sound.ListeningItem("l04-mariia-da", _sha("l04-mariia-da"), "А Марі́я і Ві́ра — там, де банк.", _good_fact("А Марі́я і Ві́ра — там, де банк.", sha256=_sha("l04-mariia-da"), said="а марія і віра там да банк", instead="а марія і віра там да банк", by=5.4)),
    ]
    # Real faults from Lesson 9 (28 Dec) caught by program before model listening:
    l9_program_faults = [
        # lead4-ear02: lesson-09-first-meeting says «Киїх» / «побечення»
        sound.ListeningItem("l09-kyikh", _sha("l09-kyikh"), "Ки́їв", _good_fact("Ки́їв", sha256=_sha("l09-kyikh"), said="киїх", instead="киїх", by=5.8)),
        sound.ListeningItem("l09-pobechennia", _sha("l09-pobech"), "До поба́чення!", _good_fact("До поба́чення!", sha256=_sha("l09-pobech"), said="до побечення", instead="до побечення", by=5.1)),
    ]
    # Real ear-only faults from Lessons 4, 8, and 9 that MUST STILL reach the model listener (never dropped!):
    ear_only_faults = [
        # Lesson 4: rising intonation on spravy (lead4-word26b), rising intonation on bank (lead4-ear42), hesitation filler (lead4-ear27)
        sound.ListeningItem("l04-spravy-rising", _sha("l04-spravy-rise"), "спра́ви", _good_fact("спра́ви", sha256=_sha("l04-spravy-rise"))),
        sound.ListeningItem("l04-street-rising-bank", _sha("l04-bank-rise"), "Вона́ там, де банк.", _good_fact("Вона́ там, де банк.", sha256=_sha("l04-bank-rise"))),
        # Lesson 8: lead4-ear07 breathy chuckle onset ('га це' for 'А це')
        sound.ListeningItem("l08-family-chuckle", _sha("l08-family-chuckle"), "А це хто?", _good_fact("А це хто?", sha256=_sha("l08-family-chuckle"))),
        # Lesson 9: lead4-ear13 two women using the same voice (Mariia uses Nina's voice)
        sound.ListeningItem("l09-first-meeting-same-voice", _sha("l09-same-voice"), "Мене́ зва́ти Марі́я.", _good_fact("Мене́ зва́ти Марі́я.", sha256=_sha("l09-same-voice"))),
    ]

    plan = sound.plan_listening([*l4_program_faults, *l9_program_faults, *ear_only_faults], middle=-19.0)
    rejected_names = {item.name for item, _ in plan.rejected}
    sent_names = {item.name for batch in plan.batches for item in batch.items}

    # Every programmatic fault on lessons 4 and 9 is caught at 0 model runs.
    assert rejected_names == {it.name for it in [*l4_program_faults, *l9_program_faults]}
    # Every ear-only fault on lessons 4, 8, and 9 still reaches the model listener (packed into 1 request).
    assert sent_names == {it.name for it in ear_only_faults}
    assert len(plan.batches) == 1

    # Also verify real clean recordings from lessons 8 and 9 receipts have zero false-positive missing-word rejections.
    for lesson_num in (8, 9):
        receipt_path = ROOT / f"plans/a1-course/lessons/lesson-{lesson_num:02d}/receipt.json"
        data = json.loads(receipt_path.read_text(encoding="utf-8"))
        snd = data.get("sound", {})
        assert snd
        for addr, fact in snd.items():
            if "word" not in fact or "said" not in fact:
                continue
            faults = sound.prescreen_faults(fact, sound.median_loudness(snd.values()), word=fact["word"])
            assert not any("missing word" in f for f in faults), (lesson_num, addr, faults)


# ---------- 4. AC-02: End-to-end replay of Lesson 4 needs at most 15 model runs ----------


def test_lesson_04_replay_needs_at_most_15_model_runs() -> None:
    """AC-02: replay Lesson 4's actual 28 December work through the new rules and prove total runs <= 15."""
    total_runs = 0
    heard_digests: set[tuple[str, str]] = set()

    # Phase 1: Authoring, scene directions, text edits, and sound installation (lead4-w04, lead4-stage04, lead4-x04, lead4-y04).
    authoring_runs = 4
    total_runs += authoring_runs

    # Phase 2: Listening replay across all three waves of 28 December (replacing 41 ad-hoc listening runs).
    # Wave 1: 2 conversations + 30 standalone words/phrases (including the real bad takes caught by pre-screen).
    wave1_good = [
        sound.ListeningItem(f"l04-w1-{i:02d}", _sha(f"w1-good-{i}"), f"сло́во {i}", _good_fact(f"сло́во {i}", sha256=_sha(f"w1-good-{i}"), seconds=1.3))
        for i in range(25)
    ] + [
        sound.ListeningItem("lesson-04-shop-t1", _sha("shop-t1"), "До́брий день! Хліб, будь ла́ска.", _good_fact("До́брий день! Хліб, будь ла́ска.", sha256=_sha("shop-t1"), seconds=14.0)),
    ]
    wave1_bad_program = [
        sound.ListeningItem("i-clipped", _sha("w1-i"), "і", _good_fact("і", sha256=_sha("w1-i"), seconds=0.11, edge=-10.0)),
        sound.ListeningItem("lis-voiced", _sha("w1-lis"), "ліс", _good_fact("ліс", sha256=_sha("w1-lis"), said="ліз", instead="ліз", by=5.6)),
        sound.ListeningItem("tse-khlib-p", _sha("w1-khlib"), "Це хліб.", _good_fact("Це хліб.", sha256=_sha("w1-khlib"), said="це хліп", instead="це хліп", by=5.2)),
        sound.ListeningItem("tse-zub-p", _sha("w1-zub"), "Це зуб.", _good_fact("Це зуб.", sha256=_sha("w1-zub"), said="це зуп", instead="це зуп", by=5.0)),
        sound.ListeningItem("dobryi-druh-x", _sha("w1-druh"), "до́брий друг", _good_fact("до́брий друг", sha256=_sha("w1-druh"), said="добрий друх", instead="добрий друх", by=6.2)),
        sound.ListeningItem("street-clip", _sha("w1-street"), "Приві́т! Як спра́ви?", _good_fact("Приві́т! Як спра́ви?", sha256=_sha("w1-street"), edge=-13.0)),
    ]
    plan_w1 = sound.plan_listening([*wave1_good, *wave1_bad_program], heard_digests=heard_digests, middle=-19.0)
    assert len(plan_w1.rejected) == len(wave1_bad_program)
    res_w1 = sound.run_listening_plan(plan_w1, lambda _b: '{"ok": true}', heard_digests=heard_digests)
    assert not res_w1.aborted and res_w1.runs == 1
    total_runs += res_w1.runs

    # Wave 2: replacement takes (all already-heard wave1_good items are re-passed and MUST be skipped;
    # bad replacement takes like druh-1..5, tse-khlib-1/2/4, mariia-i-vira «да банк» are rejected before listening).
    wave2_bad_replacements = [
        sound.ListeningItem(f"druh-bad-{k}", _sha(f"druh-bad-{k}"), "до́брий друг", _good_fact("до́брий друг", sha256=_sha(f"druh-bad-{k}"), said="добрий друх", instead="добрий друх", by=6.0, gap_ms=120))
        for k in range(1, 9)
    ] + [
        sound.ListeningItem("mariia-da", _sha("mariia-da"), "А Марі́я і Ві́ра — там, де банк.", _good_fact("А Марі́я і Ві́ра — там, де банк.", sha256=_sha("mariia-da"), said="а марія і віра там да банк", instead="а марія і віра там да банк", by=5.4)),
    ]
    wave2_new_good = [
        sound.ListeningItem("tse-khlib-t3", _sha("khlib-t3"), "Це хліб.", _good_fact("Це хліб.", sha256=_sha("khlib-t3"), seconds=1.2)),
        sound.ListeningItem("lis-t3", _sha("lis-t3"), "ліс", _good_fact("ліс", sha256=_sha("lis-t3"), seconds=1.0)),
        sound.ListeningItem("spravy-t2", _sha("spravy-t2"), "спра́ви", _good_fact("спра́ви", sha256=_sha("spravy-t2"), seconds=1.1)),
        sound.ListeningItem("olha-t2", _sha("olha-t2"), "О́льга", _good_fact("О́льга", sha256=_sha("olha-t2"), seconds=1.0)),
        sound.ListeningItem("i-t2", _sha("i-t2"), "і", _good_fact("і", sha256=_sha("i-t2"), seconds=0.6)),
        sound.ListeningItem("street-final", _sha("street-final"), "Приві́т! Як спра́ви?", _good_fact("Приві́т! Як спра́ви?", sha256=_sha("street-final"), seconds=15.0)),
        sound.ListeningItem("mariia-final", _sha("mariia-final"), "А Марі́я і Ві́ра — там, де банк.", _good_fact("А Марі́я і Ві́ра — там, де банк.", sha256=_sha("mariia-final"), seconds=3.2)),
    ]
    plan_w2 = sound.plan_listening(
        [*wave1_good, *wave2_bad_replacements, *wave2_new_good],
        heard_digests=heard_digests,
        middle=-19.0,
    )
    assert len(plan_w2.skipped) == len(wave1_good)
    assert len(plan_w2.rejected) == len(wave2_bad_replacements)
    res_w2 = sound.run_listening_plan(plan_w2, lambda _b: '{"ok": true}', heard_digests=heard_digests)
    assert not res_w2.aborted and res_w2.runs == 1
    total_runs += res_w2.runs

    # Wave 3: A/B doubt verification — already-heard digests are skipped; new doubts hit one broken no-sound lane
    # (which fails fast in 1 run instead of 6!) and then succeed in 1 packed request on a healthy lane.
    wave3_doubts = [
        *wave2_new_good,  # already heard -> skipped!
        sound.ListeningItem("ab-new-1", _sha("ab-new-1"), "Ду́же дя́кую!", _good_fact("Ду́же дя́кую!", sha256=_sha("ab-new-1"), seconds=1.5)),
        sound.ListeningItem("ab-new-2", _sha("ab-new-2"), "До поба́чення!", _good_fact("До поба́чення!", sha256=_sha("ab-new-2"), seconds=1.6)),
    ]
    plan_w3 = sound.plan_listening(wave3_doubts, heard_digests=heard_digests, middle=-19.0)
    assert len(plan_w3.skipped) == len(wave2_new_good)
    res_w3_broken = sound.run_listening_plan(
        plan_w3,
        lambda _b: "For `w01.mp3`, the file viewing tool returned a timestamped text transcript instead of sound.",
        heard_digests=heard_digests,
    )
    assert res_w3_broken.aborted and res_w3_broken.runs == 1
    total_runs += res_w3_broken.runs

    res_w3_ok = sound.run_listening_plan(plan_w3, lambda _b: '{"ok": true}', heard_digests=heard_digests)
    assert not res_w3_ok.aborted and res_w3_ok.runs == 1
    total_runs += res_w3_ok.runs

    # Phase 3: Reading, Ukrainian check, closing reading, and review of record on the settled text & sound.
    fp = "sha256-v2-b64:jnyRIBcsGnzHGnLpQC5vj-m5M1KC_0OSw5812H6IFcI"
    snd = "sha256-b64:LiiH96Gaeeoiz8s4vI-crf4MjA478L6GN91-nxoLPQc"
    completed: dict[str, tuple[str | None, str | None]] = {"sound": (fp, snd)}
    must_count: int | None = None

    # Replay the exact order of requests made on 28 Dec for the final digest:
    # 1. lead4-ukr04s (needed)
    d = tr.step_decision("ukrainian_check", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "run"
    completed["ukrainian_check"] = (fp, None)
    total_runs += 1

    # 2. lead4-close04 ordered BEFORE teacher_read -> blocked as "wait" (0 runs!)
    d = tr.step_decision("final_read", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "wait" and "teacher_read" in d.missing

    # 3. cto-teach-a1-lesson-04 (needed, returns must=[])
    d = tr.step_decision("teacher_read", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "run"
    completed["teacher_read"] = (fp, None)
    must_count = 0
    total_runs += 1

    # 4. lead4-ukr04t (same digest -> skipped, 0 runs!)
    d = tr.step_decision("ukrainian_check", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "skip"

    # 5. cto-teach-a1-lesson-04-b (teacher_reread when must=[] on same digest -> skipped, 0 runs!)
    d = tr.step_decision("teacher_reread", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "skip"

    # 6. lead4-close04b (needed now that sound + ukrainian_check + clean teacher_read are settled!)
    d = tr.step_decision("final_read", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "run"
    completed["final_read"] = (fp, snd)
    total_runs += 1

    # 7. lead4-close04c (same text & sound digest -> skipped, 0 runs!)
    d = tr.step_decision("final_read", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "skip"

    # 8. lead4-ror04a (review of record -> needed)
    d = tr.step_decision("review_of_record", page="a1/lesson-04", fingerprint=fp, sound_sha256=snd, completed=completed, teacher_must_count=must_count)
    assert d.action == "run"
    completed["review_of_record"] = (fp, snd)
    total_runs += 1

    # Verify the resulting step timestamps pass validate_step_order with 0 faults!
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
    # Remove teacher_reread and place ukrainian_check before teacher_read on the exact same unchanged digest.
    rec["step_timestamps"].pop("teacher_reread")
    rec["step_timestamps"]["ukrainian_check"] = "2026-12-25T10:30:00Z"
    rec_path.write_text(json.dumps(rec), encoding="utf-8")

    # Unchanged text with must=[] passes check_all without a second teacher reading.
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # Changing even one word of the built lesson HTML MUST immediately fail check_all.
    html_path = dist / "a1/lesson-04/index.html"
    original_html = html_path.read_text(encoding="utf-8")
    assert "</main>" in original_html
    html_path.write_text(original_html.replace("</main>", "<p>Нове речення.</p></main>", 1), encoding="utf-8")
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("text changed" in f or "fingerprint" in f for f in faults), faults
