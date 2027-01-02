"""Tests for scripts/review/teacher_read.py (teacher reading gate, workflows and A1 checks)."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from itertools import pairwise
from pathlib import Path, PurePosixPath
from typing import Any
from unittest.mock import patch

import pytest
import yaml

from scripts.review import page_versions as versions
from scripts.review import teacher_read as tr
from tests.review.test_page_versions import repair_old_life

VALID_TUTOR_SHA = "a" * 64
VALID_MODEL = "gemini-4-neon"
VALID_DATE = "2026-12-25"
VALID_OWNER_COMMENT_URL = (
    "https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14150#issuecomment-800000001"
)
VALID_VERDICTS = {
    "ukrainian_check": VALID_OWNER_COMMENT_URL.replace("800000001", "800000002"),
    "final_read": VALID_OWNER_COMMENT_URL.replace("800000001", "800000003"),
}
VALID_ROLES = {"writer": "claude-opus-5-6", "editor": "gpt-6.3-astra", "reviewer": "gemini-4-neon"}


def _verdict(step: str, data: dict, fingerprint: str | None = None) -> str:
    """A reviewer's comment, in the form that the orders ask for."""
    run = data.get("sound_check_run")
    sound = f"Sound run: {run['run_id']} {data['sound_sha256']}\n" if step == "final_read" and run else ""
    title = {"ukrainian_check": "Ukrainian check", "final_read": "final reading"}[step]
    return (f"{data['reviewer']} in Antigravity, {title}\nStep: {step}\nPage: {data['page']}\n"
            f"Fingerprint: {fingerprint or data['fingerprint']}\n{sound}VERDICT: APPROVED\n\n## What was checked\n")


def _answer(root: Path, page: str, points: list[dict[str, str]] | None = None, *, fingerprint: str | None = None) -> str:
    pin = root / "docs/workflow/tutor.sha256"
    pin.parent.mkdir(exist_ok=True, parents=True)
    pin.write_text(VALID_TUTOR_SHA + "\n")
    return json.dumps({
        "fingerprint": fingerprint or tr.extract_page_content(page, root=root).fingerprint,
        "plan_sha256": tr.sha256_bytes(tr.build_plan_packet(page, root=root).encode()),
        "tutor_sha256": VALID_TUTOR_SHA,
        "must": points or [],
    })


def _write_workflow(root: Path, kind: str = "a1", *, steps: list[dict[str, object]] | None = None, removed: list[dict[str, str]] | None = None) -> Path:
    data = {
        "schema": "page-workflow.v1",
        "kind": kind,
        "title": f"{kind} pages",
        "url_template": f"/{kind}/{{slug}}/",
        "pages": {"page_file": f"site/{kind}/{{slug}}", "title_field": "title", "published_field": None, "discovery": []},
        "steps": steps
        if steps is not None
        else [
            {"id": "plan", "title": "Plan", "required_for_publish": True, "needs": [], "proof": {"kind": "file"}},
            {"id": "teacher_read", "title": "Teacher read", "required_for_publish": True, "needs": ["plan"], "proof": {"kind": "teacher_read"}},
        ],
        "removed_steps": removed or [],
    }
    path = root / "plans/workflow" / f"{kind}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _write_bio(
    root: Path,
    slug: str = "test-person",
    *,
    published: bool = True,
    text: str = "Князь їхав до міста.",
    card: str = "коза́к",
    extra: dict[str, object] | None = None,
) -> Path:
    data: dict[str, object] = {
        "published": published,
        "person": 1,
        "title": "Тестовий діяч",
        "whats_new": {"published": "2026-12-25T10:00:00Z", "uk": "Коротко."},
        "chapters": [{"paragraphs": [{"n": 1, "text": [text]}]}],
        "glossary": [{"word": card, "meaning": "Вільна людина."}],
        "maps": ['<svg viewBox="0 0 9 9"><path d="M1,1"/><text>Київ</text></svg>'],
        **(extra or {}),
    }
    path = root / "site/src/data/bio/entries" / slug / "entry.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _write_hist(
    root: Path,
    slug: str = "test-event",
    *,
    published: bool = True,
    text: str = "<p>Битва відбулася восени.</p>",
) -> Path:
    data: dict[str, object] = {
        "published": published,
        "approved": True,
        "title": "Тестова подія",
        "sections": [{"title": "Початок", "blocks": [{"rows": [{"body": [{"html": text}]}]}]}],
    }
    path = root / "site/src/data/history/lessons" / slug / "lesson.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _write_a1_receipt(
    root: Path,
    number: int = 1,
    *,
    sound: dict[str, object] | None = None,
    recorded_at: str | None = "2026-12-25T10:00:00Z",
    include_run: bool = True,
) -> Path:
    nn = f"{number:02d}"
    path = root / f"plans/a1-course/lessons/lesson-{nn}/receipt.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    sound_obj: dict[str, object] = (
        sound
        if sound is not None
        else {
            f"/audio/a1/lesson-{nn}/pryvit.mp3": {
                "text": "Приві́т!",
                "sha256": "b" * 64,
                "seconds": 0.64,
                "wait": 0.06,
                "loudness": -18.6,
                "edge": -76.8,
                "word": "привіт",
                "said": "привіт",
                "instead": "привід",
                "by": -3.2,
                "away": 0.1,
                "vowels": [[4, 293.0, 2475.0]],
                "stress": [],
            }
        }
    )
    payload: dict[str, object] = {"sound": sound_obj}
    if recorded_at is not None:
        payload["sound_recorded_at"] = recorded_at
    if include_run and sound_obj:
        payload["sound_check_run"] = {
            "run_id": f"run-lesson-{nn}-0001",
            "runner": "final-reviewer-sol",
            "host": "main-server",
            "recorded_at": recorded_at or "2026-12-25T10:00:00Z",
            "sound_sha256": tr.sound_section_sha256(payload),
            "models": list(tr.SOUND_CHECK_MODELS),
        }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _write_a1_row(root: Path, number: int, *, unit: int | None = None, teaches: str = "conversation", kind: str = "lesson") -> None:
    """Put the lesson into lessons.tsv once; ``teaches`` selects its checks and questions."""
    unit = unit if unit is not None else (1 if number <= 9 else 2)
    tsv = root / "plans/a1-course/lessons.tsv"
    tsv.parent.mkdir(parents=True, exist_ok=True)
    header = "lesson\tunit\tunit_title\tclosed_set\texample\ttitle\tkind\tteaches\n"
    rows = tsv.read_text(encoding="utf-8") if tsv.is_file() else header
    if f"\n{number}\t" not in rows:
        rows += f"{number}\t{unit}\tUnit {unit}\t\tПривіт!\tLesson {number}\t{kind}\t{teaches}\n"
        tsv.write_text(rows, encoding="utf-8")


def _write_a1_lesson(
    root: Path,
    dist: Path,
    number: int = 1,
    *,
    heading: str = "Hello!",
    word: str = "Приві́т!",
    audio_bytes: bytes = b"ID3fake-mp3-data",
    create_audio: bool = True,
    create_receipt: bool = True,
    preview_only: bool = False,
    extra_main: str = "",
    teaches: str = "conversation",
) -> Path:
    nn = f"{number:02d}"
    _write_a1_row(root, number, teaches=teaches)
    if not preview_only:
        src = root / f"site/src/data/a1/lessons/lesson-{nn}/lesson.ts"
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text("export const lesson = {};\n", encoding="utf-8")
        if create_receipt:
            _write_a1_receipt(root, number=number)
    audio_url = f"/audio/a1/lesson-{nn}/pryvit.mp3"
    if create_audio:
        audio_path = dist / audio_url.lstrip("/")
        audio_path.parent.mkdir(parents=True, exist_ok=True)
        audio_path.write_bytes(audio_bytes)
    rel = f"preview/a1-lesson-{nn}/index.html" if preview_only else f"a1/lesson-{nn}/index.html"
    html_path = dist / rel
    html_path.parent.mkdir(parents=True, exist_ok=True)
    props = json.dumps({"word": [0, word], "sound": [0, audio_url]})
    html_path.write_text(
        f"""<!doctype html><html><body>
        <header><nav>Site nav</nav></header>
        <main>
          <h1>{heading}</h1>
          <p><button data-say="{audio_url}">{word}</button> Hi!</p>
          <astro-island opts='{{"name":"Quiz"}}' props='{props}'></astro-island>
          {extra_main}
        </main>
        <footer>Site footer</footer>
        </body></html>""",
        encoding="utf-8",
    )
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")
    return html_path


def _write_a1_index(
    root: Path,
    dist: Path,
    *,
    open_line: str = "Lesson 1 is open. The course is still being written, and the next lessons open as they are finished.",
    unit_state: str = "1 of 8 open",
    example: str = "Як вас звати?",
    lesson2_open: bool = False,
) -> Path:
    src = root / "site/src/pages/a1/index.astro"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text("---\n---\n", encoding="utf-8")
    l2_tag = '<em class="tag">Open</em>' if lesson2_open else "<em>coming</em>"
    wait_block = "" if lesson2_open else '<p class="wait">These lessons are not open yet.</p>'
    html_path = dist / "a1/index.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(
        f"""<!doctype html><html><body>
        <main>
          <h1>Ukrainian from the beginning</h1>
          <p class="state">{open_line} The course is free, and you don’t need an account.</p>
          <ul class="able"><li><b>Get to know someone</b><q lang="uk">{example}</q></li></ul>
          <nav class="rail"><ol><li><a><small>Unit 1, {unit_state}</small><b>First words</b></a></li></ol></nav>
          <section class="era">
            <p class="years">Unit 1<em>{unit_state}</em></p>
            <ol class="lessons">
              <li><i>1</i><a href="/a1/lesson-01/">Hello!</a><em class="tag">Open</em></li>
              <li><i>2</i><span>How are you?</span>{l2_tag}</li>
            </ol>
          </section>
          <details class="coming">
            <summary><small>Unit 2: 8 lessons, not open yet</small><h3>People</h3></summary>
            {wait_block}
          </details>
        </main>
        </body></html>""",
        encoding="utf-8",
    )
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")
    return html_path


@pytest.mark.parametrize(
    ("step", "model", "fault"),
    [
        ("ukrainian_check", "gpt-6.2-sol in Codex", ""),
        ("ukrainian_check", "gemini-4-neon-high in Antigravity", ""),
        ("ukrainian_check", "claude-opus-5-6 in Claude Code", "who wrote the page"),
        ("ukrainian_check", "claude-opus-5-6-high in Claude Code", "who wrote the page"),
        ("ukrainian_check", "gpt-0-nobody in Codex", "not in the catalogue"),
        ("final_read", "gemini-4-neon in Antigravity", ""),
        ("final_read", "gemini-4-neon-high in Antigravity", ""),
        ("final_read", "claude-opus-5-6 in Claude Code", "not by the recorded reviewer"),
        ("final_read", "gemini-4-hydrogen-medium in Antigravity", "not by the recorded reviewer"),
        ("final_read", "gemini-3-neon in Antigravity", "not in the catalogue"),
        ("final_read", "gpt-6.2-sol in Codex", "not by the recorded reviewer"),
    ],
)
def test_the_writer_of_a_page_gives_no_verdict_on_it(tmp_path: Path, step: str, model: str, fault: str) -> None:
    """Defect class: the title of a verdict names the writer, or somebody else than the recorded reviewer, and counts."""
    _real_a1_lesson(tmp_path)
    record = json.loads(_settle_lesson(tmp_path, 1, 11).read_text())
    workflow = json.loads((tmp_path / "plans/workflow/a1.json").read_text())
    bodies = {}
    for name, url in record["verdicts"].items():
        body = _verdict(name, record)
        title = body.split(" in Antigravity", 1)[1]
        bodies[url] = {"body": f"{model}{title}" if name == step else body, "created_at": record["step_timestamps"][name]}
    found = tr._check_verdicts(record["page"], record, workflow, bodies.__getitem__)
    assert len(found) == bool(fault) and all(fault in f for f in found), found


@pytest.mark.parametrize(("repaired_at", "counts"), [("10:59:59", False), ("11:00:00", False), ("11:00:01", True)])
def test_repairs_follow_the_first_teacher_reading(tmp_path: Path, repaired_at: str, counts: bool) -> None:
    """Defect class: points count as repaired before the teacher raised them, because the Ukrainian check comes later."""
    dist = _real_a1_lesson(tmp_path)
    path = _settle_lesson(tmp_path, 1, 11)
    record = json.loads(path.read_text())
    old = tr._fingerprint_payload(record["page"], ["Old sentence."])
    point = {"place": "title", "issue": "typo", "quote": "Old sentence."}
    record["response"] = _answer(tmp_path, record["page"], [point], fingerprint=old) + "\n" + _answer(tmp_path, record["page"])
    record.update(
        before_fingerprint=old, must_count=1, response_sha256=tr.sha256_bytes(record["response"].encode()),
        must=[{"place": "title", "issue": "typo", "status": "repaired", "proof": "Changed the title in lesson.ts:4"}],
    )
    record["step_timestamps"] |= {
        "teacher_repairs": f"2026-12-25T{repaired_at}Z", "teacher_reread": "2026-12-25T11:10:00Z",
        "ukrainian_check": "2026-12-25T11:30:00Z",
    }
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert (faults == []) is counts, faults
    assert counts or all("step 'teacher_repairs'" in f and "earlier needed step 'teacher_read'" in f for f in faults)


@pytest.mark.parametrize(
    ("sound_at", "fault"),
    [
        ("10:59:00", ""), ("11:30:00", ""), ("12:30:00", ""), ("13:30:00", ""), ("14:30:00", ""),  # around the four readings
        ("15:00:00", "step 'final_read'"), ("15:30:00", "step 'final_read'"),
    ],
)
def test_the_sound_run_stands_beside_the_readings_of_the_text(tmp_path: Path, sound_at: str, fault: str) -> None:
    """Defect class: a sound run, or the automatic checks of the last build, after a reading of the same text and files is
    refused; or the final reading, which plays
    the recordings, counts although the run came later; or the readings outlive a replaced recording."""
    dist = _real_a1_lesson(tmp_path)
    _write_a1_receipt(tmp_path, recorded_at=f"2026-12-25T{sound_at}Z")
    path = _settle_lesson(tmp_path, 1, 11)
    record = json.loads(path.read_text())  # the last build, with its automatic checks, came just before the sound run
    record["step_timestamps"]["auto_checks"] = f"2026-12-25T{int(sound_at[:2]) - 1:02d}:59:30Z"
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert [f for f in faults if not (fault and fault in f and "'sound'" in f)] == [] and bool(faults) == bool(fault), faults
    receipt = json.loads((tmp_path / "plans/a1-course/lessons/lesson-01/receipt.json").read_text())
    receipt["sound"]["/audio/a1/lesson-01/pryvit.mp3"]["sha256"] = "c" * 64
    _write_a1_receipt(tmp_path, sound=receipt["sound"], recorded_at=f"2026-12-25T{sound_at}Z")
    assert json.loads(path.read_text())["sound_sha256"] != tr.sound_section_sha256(receipt)
    assert any("sound section changed since teacher read" in f for f in tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0])


@pytest.mark.parametrize(
    ("checked_at", "fault"),
    [
        ("11:30:00", ""), ("15:30:00", ""), ("16:59:59", ""),  # between the readings, after the final one, before publication
        ("17:00:00", "step 'publish'"), ("00:20:00", "step 'auto_checks'"),
    ],
)
def test_the_automatic_checks_may_follow_the_final_reading(tmp_path: Path, checked_at: str, fault: str) -> None:
    """Defect class: a last build with the same text and files makes the sound run and the final reading worthless; or the
    checks count although they came before the edit or after publication; or they cover a changed text."""
    dist = _real_a1_lesson(tmp_path)
    path = _settle_lesson(tmp_path, 1, 11)
    record = json.loads(path.read_text())
    record["step_timestamps"]["auto_checks"] = f"2026-12-25T{checked_at}Z"
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert bool(faults) == bool(fault) and all(fault in f for f in faults), faults
    built = dist / "a1/lesson-01/index.html"
    built.write_text(built.read_text().replace("Hi!", "Hello!"))
    assert any("changed since" in f for f in tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0])


@pytest.mark.parametrize(
    ("edited_at", "fault"),
    [
        ("10:30:00", ""), ("11:30:00", ""), ("12:30:00", ""),  # after the sound run, the first reading, the Ukrainian check
        ("13:30:00", "step 'teacher_repairs'"), ("14:30:00", "step 'teacher_reread'"), ("00:12:00", "step 'edit'"),
    ],
)
def test_the_edit_may_stand_beside_the_first_readings(tmp_path: Path, edited_at: str, fault: str) -> None:
    """Defect class: a true record is refused because the edit ended after a first reading; or the last reading counts
    although the edit came later; or the edit came before there was a text."""
    dist = _real_a1_lesson(tmp_path)
    path = _settle_lesson(tmp_path, 1, 11)
    record = json.loads(path.read_text())
    record["step_timestamps"] |= {"edit": f"2026-12-25T{edited_at}Z", "auto_checks": "2026-12-25T14:45:00Z"}
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert bool(faults) == bool(fault) and (not fault or any(fault in f for f in faults)), faults


@pytest.mark.parametrize(
    ("title", "fault"), [("claude-opus-5-6", ""), ("claude-opus-5-6-high", ""), ("claude-opus-5-5", "not by the recorded reviewer")]
)
def test_another_version_of_the_recorded_reviewer_gives_no_verdict(tmp_path: Path, title: str, fault: str) -> None:
    """Defect class: two versions of a model count as one, and a verdict passes that the recorded reviewer never gave."""
    _real_a1_lesson(tmp_path)
    record = json.loads(_settle_lesson(tmp_path, 1, 11).read_text()) | {"writer": "gpt-6.3-astra", "reviewer": "claude-opus-5-6"}
    workflow = json.loads((tmp_path / "plans/workflow/a1.json").read_text())
    bodies = {
        url: {"body": f"{title} in Claude Code{_verdict(step, record).split(' in Antigravity', 1)[1]}", "created_at": record["step_timestamps"][step]}
        for step, url in record["verdicts"].items()
    }
    found = tr._check_verdicts(record["page"], record, workflow, bodies.__getitem__)
    assert len(found) == bool(fault) and all(fault in f for f in found), found


def _git(cwd: Path, *args: str) -> str:
    env = os.environ | {"AGENT_NO_MERGE": "0"}
    return subprocess.check_output(["git", *args], cwd=cwd, text=True, timeout=30, env=env).strip()


def _init_git_repo(root: Path) -> None:
    _git(root, "init")
    _git(root, "config", "user.email", "ci@example.com")
    _git(root, "config", "user.name", "ci")
    _git(root, "branch", "-M", "main")


def test_new_public_page_and_future_curriculum_without_records_or_workflow_fail(tmp_path: Path) -> None:
    """Defect class: a new page or future curriculum track goes public without workflow file or teacher record."""
    dist = tmp_path / "site/dist"
    _write_bio(tmp_path, "hidden-life", published=False)
    _write_hist(tmp_path, "hidden-hist", published=False)
    faults, count = tr.check_all(root=tmp_path, dist=dist, no_dist=True, base_ref=None)
    assert faults == []
    assert count == 0

    _write_workflow(tmp_path, "a1")
    _write_bio(tmp_path, "new-life", published=True)
    _write_hist(tmp_path, "new-hist", published=True)
    _write_a1_lesson(tmp_path, dist, number=2)
    # A brand-new future curriculum track (e.g. folk/carols) is covered automatically without editing teacher_read.py.
    future = dist / "folk/carols/index.html"
    future.parent.mkdir(parents=True, exist_ok=True)
    future.write_text("<html><body><main><h1>Колядки</h1><p>Українська пісня.</p></main></body></html>", encoding="utf-8")
    # Redirect stub and non-curriculum search utility page are ignored.
    redir = dist / "old/redirect/index.html"
    redir.parent.mkdir(parents=True, exist_ok=True)
    redir.write_text('<html><head><meta http-equiv="refresh" content="0;url=/a1/"></head></html>', encoding="utf-8")
    search = dist / "search/index.html"
    search.parent.mkdir(parents=True, exist_ok=True)
    search.write_text("<html><body><main><h1>Пошук</h1></main></body></html>", encoding="utf-8")

    faults, count = tr.check_all(root=tmp_path, dist=dist, no_dist=False, base_ref=None)
    assert count == 4
    joined = "\n".join(faults)
    assert "bio/new-life: public page has no teacher-read record" in joined
    assert "hist/new-hist: public page has no teacher-read record" in joined
    assert "a1/lesson-02: public page has no teacher-read record" in joined
    assert "folk/carols: kind has no workflow file at plans/workflow/folk.json" in joined
    assert "folk/carols: public page has no teacher-read record" in joined
    assert "search/index" not in joined
    assert "old/redirect" not in joined


def test_changed_learner_text_or_stress_invalidates_record_but_metadata_does_not(tmp_path: Path) -> None:
    """Defect class: learner text or stress changes after teacher read, or flipping published=true breaks it."""
    _write_workflow(tmp_path, "life")
    _write_bio(tmp_path, "danylo", published=False, text="Князь їхав до міста.", card="коза́к")
    _, faults = tr.record_reading(
        "bio/danylo",
        model="Gemini 4 Neon",
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=2,
        must=[],
        response=_answer(tmp_path, 'bio/danylo'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        step_timestamps={"plan": "2026-12-25T09:00:00Z", "teacher_read": "2026-12-25T10:00:00Z"},
        root=tmp_path,
    )
    assert faults == []

    _write_bio(
        tmp_path,
        "danylo",
        published=True,
        text="Князь їхав до міста.",
        card="коза́к",
        extra={
            "whats_new": {"published": "2026-12-26T12:00:00Z", "uk": "Коротко."},
            "maps": ['<svg viewBox="0 0 9 9"><path d="M9,9"/><text>Київ</text></svg>'],
        },
    )
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None) == ([], 1)

    _write_bio(tmp_path, "danylo", published=True, text="Князь їхав до міста.", card="ко́зак")
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=None)
    assert len(faults) == 1
    assert "learner text changed since teacher read" in faults[0]


def test_changed_a1_recording_does_not_change_text_fingerprint(tmp_path: Path) -> None:
    """Audio bytes must not enter the text fingerprint in a text-only workflow."""
    _write_workflow(tmp_path, "a1")
    dist = tmp_path / "site/dist"
    _write_a1_lesson(tmp_path, dist, number=1, audio_bytes=b"original-sound")
    fp_before = tr.extract_page_content("a1/lesson-01", root=tmp_path, dist=dist).fingerprint
    _, faults = tr.record_reading(
        "a1/lesson-01",
        model="gemini-4-neon-high",
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-01'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        step_timestamps={"plan": "2026-12-25T09:00:00Z", "teacher_read": "2026-12-25T10:00:00Z"},
        root=tmp_path,
        dist=dist,
    )
    assert faults == []
    # This fixture has no sound prerequisite. The real A1 workflow is exercised below.
    (dist / "audio/a1/lesson-01/pryvit.mp3").write_bytes(b"replaced-audio-bytes-after-swap")
    fp_after = tr.extract_page_content("a1/lesson-01", root=tmp_path, dist=dist).fingerprint
    assert fp_after == fp_before
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)


@pytest.mark.parametrize("dated", [True, False], ids=["stale-reading", "undated-reading"])
def test_new_word_receipt_invalidates_every_approval_after_sound(tmp_path: Path, dated: bool) -> None:
    """An old sound timestamp in the reading must not hide a replacement recording."""
    page = "a1/lesson-01"
    dist = _real_a1_lesson(tmp_path, legacy_owner_gate=True)
    workflow = tr.workflow_path_for_page(page, tmp_path)
    audio = dist / "audio/a1/lesson-01/pryvit.mp3"
    receipt = tmp_path / "plans/a1-course/lessons/lesson-01/receipt.json"
    sound = json.loads(receipt.read_text())["sound"]
    entry = sound["/audio/a1/lesson-01/pryvit.mp3"]
    entry["sha256"] = tr.sha256_file(audio)
    steps = [step["id"] for step in json.loads(workflow.read_text())["steps"]]
    times = {step: f"2026-12-24T{hour:02d}:00:00Z" for hour, step in enumerate(steps, start=7)}
    _write_a1_receipt(tmp_path, sound=sound, recorded_at=times["sound"])
    record, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str="2026-12-24",
        could_count=0, must=[], response=_answer(tmp_path, page), verdicts=VALID_VERDICTS, **VALID_ROLES,
        recorded_at=times["teacher_read"], step_timestamps=times,
        root=tmp_path, dist=dist,
    )
    assert not faults
    tr.record_owner_read(
        page, approved_by="owner", recorded_at=times["owner_read"], source=VALID_OWNER_COMMENT_URL, root=tmp_path, dist=dist,
    )
    tr.record_live_check(
        page, url=f"https://example.org/{page}/", checked_at=times["live_check"], root=tmp_path, dist=dist,
    )
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    audio.write_bytes(b"replacement word")
    entry["sha256"] = tr.sha256_file(audio)
    _write_a1_receipt(tmp_path, sound=sound, recorded_at="2026-12-24T21:00:00Z")
    reading = json.loads(record.read_text())
    assert tr.extract_page_content(page, root=tmp_path, dist=dist).fingerprint == reading["fingerprint"]
    if not dated:
        del reading["recorded_at"], reading["step_timestamps"]["teacher_read"]
        record.write_text(json.dumps(reading))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    # The readings of the text may precede a sound run; the changed recording voids their record below all the same.
    stale = [step for step in steps[steps.index("sound") + 1:] if step not in tr.BESIDE_SOUND]
    for step in stale:
        assert any(f"step '{step}'" in fault and "'sound'" in fault for fault in faults), faults
    assert any("sound section changed since teacher read" in fault for fault in faults), faults
    assert any("sound section changed since owner_read" in fault for fault in faults), faults
    if dated:
        assert len(faults) == len(stale) + 2


def _copy_a1_workflow(root: Path, *, legacy_owner_gate: bool = False) -> None:
    target = tr.workflow_path_for_page("a1/lesson-01", root)
    target.parent.mkdir(parents=True)
    workflow = json.loads(tr.workflow_path_for_page("a1/lesson-01").read_bytes())
    if legacy_owner_gate:
        steps = workflow["steps"]
        publish = next(step for step in steps if step["id"] == "publish")
        owner = next(step for step in steps if step["id"] == "owner_read")
        steps.remove(owner)
        steps.insert(steps.index(publish), owner)
        owner.update(required_for_publish=True, needs=["final_read"], applies_to={
            "lessons": [1, 2, 3, 4, 10, 27, 56, 84, 108], "when_open_question": True,
        })
        owner["redo"]["invalidates"] = ["publish", "version", "live_check"]
        publish["needs"] = ["owner_read"]
    target.write_text(json.dumps(workflow))


def _real_a1_lesson(root: Path, number: int = 1, *, legacy_owner_gate: bool = False) -> Path:
    _init_git_repo(root)
    _copy_a1_workflow(root, legacy_owner_gate=legacy_owner_gate)
    dist = root / "site/dist"
    _write_a1_lesson(root, dist, number=number)
    _write_a1_step_proof_files(root, number=number)
    return dist


def _settle_lesson(root: Path, number: int, hour: int, *, owner_approved: bool = False) -> Path:
    page = f"a1/lesson-{number:02d}"
    early = {
        step: f"2026-12-25T00:{10 + i * 5:02d}:00Z"
        for i, step in enumerate(("sources", "plan", "write", "edit", "auto_checks"))
    }
    later = {
        step: f"2026-12-25T{hour + i:02d}:00:00Z"
        for i, step in enumerate(("teacher_read", "ukrainian_check", "teacher_repairs", "teacher_reread", "final_read"))
    }
    times = {**early, **later, "publish": f"2026-12-25T{hour + 6:02d}:00:00Z"}
    path, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE,
        could_count=0, must=[], response=_answer(root, page), verdicts=VALID_VERDICTS, **VALID_ROLES,
        step_timestamps=times, root=root,
    )
    assert not faults
    if owner_approved:
        tr.record_owner_read(
            page, approved_by="owner", recorded_at=f"2026-12-25T{hour + 5:02d}:00:00Z", source=VALID_OWNER_COMMENT_URL, root=root,
        )
    return path


def test_a1_workflow_cannot_omit_an_agreed_step_or_its_prerequisite() -> None:
    """A missing step or disconnected dependency lets an incomplete lesson reach publication."""
    steps = json.loads(tr.workflow_path_for_page("a1/lesson-01").read_text())["steps"]
    assert [s["id"] for s in steps] == [
        "sources", "plan", "write", "edit", "auto_checks", "sound", "teacher_read", "ukrainian_check",
        "teacher_repairs", "teacher_reread", "final_read", "publish", "version", "live_check", "owner_read",
    ]
    by_id = {step["id"]: step for step in steps}
    for previous, step in (*pairwise(steps[:-1]), (by_id["publish"], by_id["owner_read"])):
        assert previous["id"] in step["needs"]
        if step["id"] in ("sound", "teacher_read"):  # both may stand beside the edit and the automatic checks
            previous = next(s for s in steps if s["id"] == "write")
        faults = tr.validate_step_order(
            {"steps": steps[steps.index(previous) : steps.index(step) + 1]},
            {previous["id"]: "2026-12-25T12:00:00Z", "sound": "2026-12-25T13:00:00Z", step["id"]: "2026-12-25T11:00:00Z"}
            if step["id"] == "teacher_read" else {previous["id"]: "2026-12-25T12:00:00Z", step["id"]: "2026-12-25T11:00:00Z"},
            page="a1/lesson-01",
        )
        assert any(f"step '{step['id']}'" in f and f"before earlier needed step '{previous['id']}'" in f for f in faults)


def test_open_owner_question_stops_a_finished_lesson_but_plan_notes_do_not(tmp_path: Path) -> None:
    dist = _real_a1_lesson(tmp_path, 3)
    path = _settle_lesson(tmp_path, 3, 11)
    record = json.loads(path.read_text())
    record["about_plan"] = ["Consider a different order next edition."]
    path.write_text(json.dumps(record))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)
    record["owner_question"] = True
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("owner_question" in fault for fault in faults), faults


def test_lesson_two_can_publish_without_owner_read_but_requires_final_read(tmp_path: Path) -> None:
    """The owner reading must not hold a finished lesson or substitute for the final reading."""
    dist = _real_a1_lesson(tmp_path, 2)
    path = _settle_lesson(tmp_path, 2, 11)
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    faults, _ = tr.check_all(
        root=tmp_path, dist=dist, base_ref=None,
        issue_data={"body": "- [ ] Question for the owner: should we keep this example?"},
    )
    assert any("open ticket condition" in fault for fault in faults), faults

    _, owner_faults = tr.record_owner_read(
        "a1/lesson-02", approved_by="owner", recorded_at="2026-12-25T18:00:00Z",
        source=VALID_OWNER_COMMENT_URL, root=tmp_path, dist=dist,
    )
    assert owner_faults == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    record = json.loads(path.read_text())
    del record["step_timestamps"]["final_read"], record["verdicts"]["final_read"]
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("missing required step 'final_read'" in fault for fault in faults), faults


def test_unchanged_owner_receipt_from_before_publication_does_not_block_a_release(tmp_path: Path) -> None:
    """The new post-publication step must not reject an owner receipt already accepted on the base."""
    page = "a1/lesson-01"
    dist = _real_a1_lesson(tmp_path, legacy_owner_gate=True)
    reading = _settle_lesson(tmp_path, 1, 11, owner_approved=True)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "Release under the previous workflow")
    workflow = tr.workflow_path_for_page(page, tmp_path)
    workflow.write_bytes(tr.workflow_path_for_page(page).read_bytes())
    faults, count = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert (faults, count) == ([], 1)

    owner = tr.owner_read_path(page, tmp_path)
    receipt = json.loads(owner.read_text())
    receipt["source"] = VALID_OWNER_COMMENT_URL + "2"
    owner.write_text(json.dumps(receipt))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("step 'owner_read'" in fault and "earlier needed step 'publish'" in fault for fault in faults), faults

    record = json.loads(reading.read_text())
    page_fp = f"{page} {record['fingerprint']}"
    comments = {
        url: {"body": _verdict(step, record), "created_at": record["step_timestamps"][step]}
        for step, url in record["verdicts"].items()
    }
    comments[receipt["source"]] = {
        "author": "krisztiankoos", "body": f"Approved {page_fp}", "created_at": receipt["recorded_at"],
    }
    receipt["recorded_at"] = "2026-12-25T18:00:00Z"
    owner.write_text(json.dumps(receipt))
    faults, _ = tr.check_all(
        root=tmp_path, dist=dist, base_ref=None, verify_comments=True, comment_fetcher=comments.__getitem__,
    )
    assert len(faults) == 1 and "owner approval must be posted after publication" in faults[0], faults


@pytest.mark.parametrize("number", [5, 9])
def test_publish_without_applicable_owner_must_follow_review(tmp_path: Path, number: int) -> None:
    dist = _real_a1_lesson(tmp_path, number)
    path = _settle_lesson(tmp_path, number, 11)
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)
    rec = json.loads(path.read_text())
    rec["step_timestamps"]["publish"] = "2026-12-25T12:00:00Z"
    path.write_text(json.dumps(rec))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("'publish'" in f and "'final_read'" in f for f in faults)


def _approved_lesson_read_again(root: Path) -> tuple[Path, Path, Path]:
    """Lesson 1 on ``main``. Its sound check, readings and reviews were repeated after the owner's approval."""
    dist = _real_a1_lesson(root, legacy_owner_gate=True)
    receipt = root / "plans/a1-course/lessons/lesson-01/receipt.json"
    sound = json.loads(receipt.read_text())["sound"]
    path = _settle_lesson(root, 1, 11, owner_approved=True)
    _git(root, "add", ".")
    _git(root, "commit", "-m", "published")
    _write_a1_receipt(root, sound=sound, recorded_at="2026-12-25T16:30:00Z")
    record = json.loads(path.read_text())
    repeated = ("teacher_read", "ukrainian_check", "teacher_repairs", "teacher_reread", "final_read", "publish")
    record["step_timestamps"] |= {step: f"2026-12-25T{17 + i}:00:00Z" for i, step in enumerate(repeated)}
    record["recorded_at"] = record["step_timestamps"]["teacher_read"]
    record["sound_check_run"] = {
        k: json.loads(receipt.read_text())["sound_check_run"][k] for k in ("run_id", "runner")
    }
    path.write_text(json.dumps(record))
    return dist, path, receipt


def test_approval_of_the_same_text_and_recordings_survives_a_repeated_final_reading(tmp_path: Path) -> None:
    """A repeated check of an unchanged lesson voids the owner's approval of exactly this lesson."""
    dist, path, _ = _approved_lesson_read_again(tmp_path)
    assert tr.check_all(root=tmp_path, dist=dist, base_ref="main") == ([], 1)

    data = json.loads(path.read_text())
    page_fp = f"{data['page']} {data['fingerprint']}"
    comments = {
        url: {"body": _verdict(step, data), "created_at": data["step_timestamps"][step]}
        for step, url in data["verdicts"].items()
    }
    comments[VALID_OWNER_COMMENT_URL] = {
        "author": "krisztiankoos", "body": f"Approved {page_fp}", "created_at": "2026-12-25T16:00:00Z",
    }
    assert tr.check_all(
        root=tmp_path, dist=dist, base_ref="main", verify_comments=True, comment_fetcher=comments.__getitem__,
    ) == ([], 1)

    data["step_timestamps"]["publish"] = "2026-12-25T20:30:00Z"
    path.write_text(json.dumps(data))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert len(faults) == 1 and "'publish'" in faults[0] and "'final_read'" in faults[0]


@pytest.mark.parametrize("case", [
    "other text", "no receipt on main", "other recording on main", "other recording approved",
    "other comment", "no approval on main",
])
def test_older_approval_counts_only_for_the_same_text_and_the_recordings_on_main(tmp_path: Path, case: str) -> None:
    """An old approval passes for a repaired text or for a recording that the owner never heard."""
    dist, _, receipt = _approved_lesson_read_again(tmp_path)
    owner = tr.owner_read_path("a1/lesson-01", tmp_path)
    if case == "other text":
        data = json.loads(owner.read_text()) | {"fingerprint": tr._fingerprint_payload("a1/lesson-01", ["Old sentence."])}
        owner.write_text(json.dumps(data))
    elif case == "other recording approved":
        data = json.loads(owner.read_text()) | {"sound_sha256": tr.sound_section_sha256({"sound": {"other": "word"}})}
        owner.write_text(json.dumps(data))
    elif case == "other comment":
        owner.write_text(json.dumps(json.loads(owner.read_text()) | {"source": VALID_OWNER_COMMENT_URL + "1"}))
    elif case == "no approval on main":
        approval = owner.read_text()
        owner.unlink()
        _git(tmp_path, "add", "plans/teacher-reads/owner-reads")
        _git(tmp_path, "commit", "-m", case)
        owner.write_text(approval)
    else:
        current = receipt.read_text()
        if case == "no receipt on main":
            receipt.unlink()
        else:
            data = json.loads(current)
            data["sound"]["/audio/a1/lesson-01/pryvit.mp3"]["said"] = "інше"
            receipt.write_text(json.dumps(data))
        _git(tmp_path, "add", "plans/a1-course")
        _git(tmp_path, "commit", "-m", case)
        receipt.write_text(current)
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any("step 'owner_read'" in f and "before earlier needed step 'final_read'" in f for f in faults)


def test_old_approval_comment_cannot_take_over_a_replaced_recording(tmp_path: Path) -> None:
    """``record-owner`` copies the digest of a new recording beside a comment that was written before it."""
    dist, path, receipt = _approved_lesson_read_again(tmp_path)
    data = json.loads(path.read_text())
    old = json.loads(receipt.read_text())["sound"]
    new = json.loads(json.dumps(old))
    new["/audio/a1/lesson-01/pryvit.mp3"]["said"] = "приві́т!"
    _write_a1_receipt(tmp_path, sound=new, recorded_at="2026-12-25T16:30:00Z")
    data["sound_sha256"] = tr.sound_section_sha256({"sound": new})
    path.write_text(json.dumps(data))
    first, second = VALID_OWNER_COMMENT_URL, VALID_OWNER_COMMENT_URL + "2"
    page_fp = f"{data['page']} {data['fingerprint']}"
    comments = {
        first: {"author": "krisztiankoos", "body": f"Approved {page_fp}", "created_at": "2026-12-25T06:00:00Z"},
        second: {"author": "krisztiankoos", "body": f"Approved {page_fp}", "created_at": "2026-12-25T21:30:00Z"},
    } | {
        url: {"body": _verdict(step, data),
              "created_at": data["step_timestamps"][step]}
        for step, url in data["verdicts"].items()
    }

    def approve(source: str, at: str) -> list[str]:
        tr.record_owner_read(data["page"], approved_by="owner", recorded_at=at, source=source, root=tmp_path)
        return tr.check_all(
            root=tmp_path, dist=dist, base_ref="main", verify_comments=True, comment_fetcher=comments.__getitem__,
        )[0]

    data["step_timestamps"]["publish"] = "2026-12-25T22:00:00Z"
    path.write_text(json.dumps(data))
    assert approve(second, "2026-12-25T21:30:00Z") == []
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "replaced recording, approved")
    for claimed in ("2026-12-25T06:00:00Z", "2026-12-25T21:30:00Z"):
        assert any("approval must be posted after the final review" in f for f in approve(first, claimed))


@pytest.mark.parametrize("case", ["nothing to repair", "a point declined", "an earlier text read"])
def test_a_later_ukrainian_check_needs_the_repaired_text(tmp_path: Path, case: str) -> None:
    """Readings without a point, or a check of the repaired text, need an invented earlier time; or a check that
    followed the repairs, or may have, passes although it approved only the text before them."""
    dist = _real_a1_lesson(tmp_path)
    path = _settle_lesson(tmp_path, 1, 11)
    record = json.loads(path.read_text())
    record["step_timestamps"] |= {
        "teacher_reread": "2026-12-25T11:10:00Z", "teacher_repairs": "2026-12-25T11:20:00Z",
        "ukrainian_check": "2026-12-25T11:30:00Z",
    }
    if case != "nothing to repair":
        point = {"place": "title", "issue": "typo", "quote": "Old sentence."}
        old = tr._fingerprint_payload(record["page"], ["Old sentence."]) if case == "an earlier text read" else None
        record.update(must_count=1, must=[{
            "place": "title", "issue": "typo", "status": "repaired" if old else "declined",
            "proof": "Changed the title in lesson.ts:4",
        }])
        first = _answer(tmp_path, record["page"], [point], **({"fingerprint": old} if old else {}))
        record["response"] = first + "\n" + _answer(tmp_path, record["page"])
        record["response_sha256"] = tr.sha256_bytes(record["response"].encode())
        if old:
            record["before_fingerprint"] = old
            record["step_timestamps"]["teacher_repairs"] = "2026-12-25T11:05:00Z"
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    late = [f for f in faults if "step 'teacher_repairs'" in f and "earlier needed step 'ukrainian_check'" in f]
    assert late if case == "a point declined" else faults == []
    if case != "an earlier text read":
        return
    workflow = json.loads((tmp_path / "plans/workflow/a1.json").read_text())
    check = record["verdicts"]["ukrainian_check"]

    new, current, early = record["fingerprint"], _verdict("ukrainian_check", record), "2026-12-25T11:04:59Z"

    def verdict(body: str, at: str = "2026-12-25T11:30:00Z") -> list[str]:
        record["step_timestamps"]["ukrainian_check"] = at
        found = tr._check_verdicts(
            record["page"], record, workflow, lambda url: {"body": body, "created_at": at} if url == check else {})
        return [f.split("verdict ")[1][:18] for f in found if "ukrainian_check verdict" in f]

    earlier = _verdict("ukrainian_check", record, old)
    assert verdict(current) == [] and verdict(f"{current}The text before, {old}, had one fault.") == []
    assert verdict(earlier) == ["must approve this "]
    assert verdict(earlier, at="2026-12-25T11:05:00Z") == ["must approve this "]  # the second of the repair: the order is unknown
    assert verdict(earlier, at=early) == []
    # What stands below the head is no verdict, however it is quoted.
    line = f"Fingerprint: {new}"
    for quoted in (line, f"> Not read:\n{line}", f"```text\n    ```\n{line}\n```", current):
        assert verdict(f"{earlier}{quoted}") == ["must approve this "]
    # The title has one form, so a head that is quoted in a list, or stands under any other line, is no verdict.
    title, rest = current.split("\n", 1)
    for other in ("gpt-6.2-sol in Codex, Ukrainian check", "gemini-4-neon-high in Antigravity, Ukrainian check"):
        assert verdict(f"{other}\n{rest}") == [], other
    for other in ("- > Draft, not read:", "- Draft", f"- > {title}", f"1. {title}", f"{title}, a draft", f"Not mine: {title}", "Ukrainian check",
                  "gemini-4-neon, Ukrainian check", "gemini-4-neon in , Ukrainian check"):
        assert verdict(f"{other}\n{rest}\n\n{earlier}") == ["must start with “<"], other
    assert verdict(current.replace("Ukrainian check", "final reading")) == ["must approve this "]
    # Nothing before the head or between its lines, and no head inside a quotation, a fence, code or a hidden comment.
    for broken in (
        f"\n{current}", f"I read it.\n{current}", f"> {current}", f"```text\n{current}```", f"<!--\n{current}-->",
        f"Read <!--\n{current.split(chr(10), 1)[1]}", f"    {current}", current.replace("\nVERDICT", "\n\nVERDICT"),
        current.replace("Page: ", "> Page: "), current.replace(line, f"{line} was not read"),
        "\n".join(row for row in current.splitlines() if not row.startswith("Fingerprint")),
    ):
        assert verdict(broken) == ["must start with “<"], broken
    # One comment on several pages: each page has its own text, once.
    pair, other = f"Page: {record['page']}\n{line}\n", f"Page: a1/lesson-02\nFingerprint: {old}\n"
    assert verdict(current.replace(pair, other + pair)) == []
    for wrong in (other, pair + pair, f"{pair}Page: {record['page']}\nFingerprint: {old}\n",
                  f"Page: {record['page']}\nFingerprint: {old}\nPage: a1/lesson-02\n{line}\n"):
        assert verdict(current.replace(pair, wrong)) == ["must approve this "], wrong
    record["step_timestamps"]["ukrainian_check"] = "2026-12-25T15:30:00Z"
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("step 'final_read'" in f and "earlier needed step 'ukrainian_check'" in f for f in faults)


@pytest.mark.parametrize("step", ["teacher_repairs", "teacher_reread"])
def test_first_reading_stays_first_when_nothing_was_repaired(tmp_path: Path, step: str) -> None:
    """Without the way over the repairs, the last reading or its disposition passes before the first reading."""
    dist = _real_a1_lesson(tmp_path)
    path = _settle_lesson(tmp_path, 1, 11)
    record = json.loads(path.read_text())
    record["step_timestamps"][step] = "2026-12-25T10:30:00Z"
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any(f"step '{step}'" in f and "before earlier needed step 'teacher_read'" in f for f in faults)


def test_life_keeps_the_order_of_repairs_and_rereading(tmp_path: Path) -> None:
    """The exception for A1 parts lets the last reading of a life pass before the repairs."""
    chain = ["plan", "teacher_read", "teacher_repairs", "teacher_reread"]
    _write_workflow(tmp_path, "life", steps=[
        {"id": step, "title": step, "required_for_publish": True, "needs": chain[max(i - 1, 0):i],
         "proof": {"kind": "teacher_read" if i else "file"}}
        for i, step in enumerate(chain)
    ])
    _write_bio(tmp_path, "shevchenko")
    page, times = "bio/shevchenko", {step: f"2026-12-25T{11 + i}:00:00Z" for i, step in enumerate(chain)}

    def faults() -> list[str]:
        tr.record_reading(
            page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0, must=[],
            response=_answer(tmp_path, page), verdicts=VALID_VERDICTS, **VALID_ROLES, step_timestamps=times, root=tmp_path,
        )
        return tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0]

    assert faults() == []
    times["teacher_reread"] = "2026-12-25T12:30:00Z"
    assert any("step 'teacher_reread'" in f and "before earlier needed step 'teacher_repairs'" in f for f in faults())


@pytest.mark.parametrize("step", ["ukrainian_check", "teacher_repairs", "teacher_reread"])
def test_final_reading_follows_every_earlier_step_when_nothing_was_repaired(tmp_path: Path, step: str) -> None:
    """Without the order between the middle steps, the final reading passes before one of them."""
    dist = _real_a1_lesson(tmp_path)
    path = _settle_lesson(tmp_path, 1, 11)
    record = json.loads(path.read_text())
    record["step_timestamps"][step] = "2026-12-25T15:30:00Z"
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("step 'final_read'" in f and f"earlier needed step '{step}'" in f for f in faults)


@pytest.mark.parametrize("waiting", [False, True])
def test_changed_sound_cannot_keep_old_time_or_baseline_exemption(tmp_path: Path, waiting: bool) -> None:
    dist = _real_a1_lesson(tmp_path)
    receipt = tmp_path / "plans/a1-course/lessons/lesson-01/receipt.json"
    audio = dist / "audio/a1/lesson-01/pryvit.mp3"
    data = json.loads(receipt.read_text())
    entry = data["sound"]["/audio/a1/lesson-01/pryvit.mp3"]
    entry["sha256"] = tr.sha256_file(audio)
    data["sound_check_run"]["sound_sha256"] = tr.sound_section_sha256(data)
    receipt.write_text(json.dumps(data))
    if waiting:
        path = tr.waiting_path(tmp_path)
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"a1/lesson-01": tr.extract_page_content("a1/lesson-01", root=tmp_path).fingerprint}))
    else:
        _settle_lesson(tmp_path, 1, 11)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "published")
    assert tr.check_all(root=tmp_path, dist=dist, base_ref="main") == ([], 1)
    audio.write_bytes(b"replacement")
    entry["sha256"] = tr.sha256_file(audio)
    if waiting:
        data["sound_recorded_at"] = "2026-12-25T18:00:00Z"
    receipt.write_text(json.dumps(data))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any(("before-check" if waiting else "sound_recorded_at") in f for f in faults)


@pytest.fixture
def switched_lesson(tmp_path: Path) -> Path:
    page = "a1/lesson-01"
    dist = _real_a1_lesson(tmp_path)
    audio = tmp_path / "site/public/audio/a1/lesson-01/pryvit.mp3"
    audio.parent.mkdir(parents=True)
    audio.write_bytes((dist / "audio/a1/lesson-01/pryvit.mp3").read_bytes())
    receipt = tmp_path / "plans/a1-course/lessons/lesson-01/receipt.json"
    sound = json.loads(receipt.read_text())["sound"]
    sound["/audio/a1/lesson-01/pryvit.mp3"]["sha256"] = tr.sha256_file(audio)
    _write_a1_receipt(tmp_path, sound=sound)
    _settle_lesson(tmp_path, 1, 11)
    _, faults = tr.record_live_check(
        page, url=f"https://example.org/{page}/", checked_at="2026-12-25T18:00:00Z", root=tmp_path
    )
    assert not faults
    digest = versions.fingerprint(tmp_path, page)
    index = tmp_path / versions.INDEX / page / "index.json"
    index.parent.mkdir(parents=True)
    index.write_text(json.dumps({
        "schema": "page-versions.v1", "page": page, "kept": [],
        "selected": {"version": "0.9", "date": VALID_DATE, "change": "First lesson.", "sha256": digest},
    }))
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "Published")
    audio.write_bytes(b"replacement")
    sound["/audio/a1/lesson-01/pryvit.mp3"]["sha256"] = tr.sha256_file(audio)
    _write_a1_receipt(tmp_path, sound=sound, recorded_at="2026-12-25T11:00:00Z")
    versions.prepare(tmp_path, page, "draft", "New recording.")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "Draft")
    versions.switch(tmp_path, page, digest)
    return tmp_path


def test_return_to_public_sound_accepts_its_older_receipt(switched_lesson: Path) -> None:
    assert versions.check(switched_lesson, "main") == ([], 1)
    assert tr.check_all(root=switched_lesson, no_dist=True, base_ref="main") == ([], 1)


def test_archive_alone_cannot_replace_a_former_entry_on_the_base(switched_lesson: Path) -> None:
    index = versions.INDEX / "a1/lesson-01/index.json"
    selected = (switched_lesson / index).read_bytes()
    draft = json.loads(_git(switched_lesson, "show", f"main:{index}"))
    draft["kept"] = []
    (switched_lesson / index).write_text(json.dumps(draft))
    _git(switched_lesson, "commit", "-m", "Unlisted archive", "--", str(index))
    (switched_lesson / index).write_bytes(selected)
    faults, _ = tr.check_all(root=switched_lesson, no_dist=True, base_ref="main")
    assert any("changed sound requires a newer sound_recorded_at" in fault for fault in faults)


@pytest.mark.parametrize("file", [
    "plans/a1-course/lessons/lesson-01/receipt.json",
    "plans/teacher-reads/a1/lesson-01.json",
    "site/public/audio/a1/lesson-01/pryvit.mp3",
])
def test_edited_bundle_after_switch_cannot_reuse_old_sound_date(switched_lesson: Path, file: str) -> None:
    path = switched_lesson / file
    path.write_bytes(path.read_bytes() + b"\n")
    faults, _ = tr.check_all(root=switched_lesson, no_dist=True, base_ref="main")
    assert any("changed sound requires a newer sound_recorded_at" in fault for fault in faults)


@pytest.mark.parametrize("repair", ["sound", "recording", "text", "reread"])
def test_old_live_proof_does_not_block_repaired_page_before_publication(tmp_path: Path, repair: str) -> None:
    """Defect class: the live check of the previous publication refuses a repair that is not live yet, also when only a
    recording changed and the readings of the text stay."""
    dist = _real_a1_lesson(tmp_path)
    _write_a1_receipt(tmp_path, recorded_at="2026-12-25T01:00:00Z")
    _settle_lesson(tmp_path, 1, 2)
    tr.record_live_check(
        "a1/lesson-01", url="https://example.org/a1/lesson-01/", checked_at="2026-12-25T09:00:00Z", root=tmp_path,
    )
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "live")
    assert tr.check_all(root=tmp_path, dist=dist, base_ref="main") == ([], 1)
    if repair in ("sound", "recording"):
        _write_a1_receipt(tmp_path, recorded_at="2026-12-25T10:00:00Z")
    else:
        _write_a1_lesson(tmp_path, dist, heading="New title", create_receipt=False)
    path = _settle_lesson(tmp_path, 1, 11)
    if repair == "recording":
        data = json.loads(path.read_text())
        for hour, step in enumerate(("teacher_read", "ukrainian_check", "teacher_repairs", "teacher_reread"), start=2):
            data["step_timestamps"][step] = f"2026-12-25T{hour:02d}:00:00Z"
        path.write_text(json.dumps(data))
    if repair == "reread":
        data = json.loads(path.read_text())
        data["step_timestamps"]["teacher_read"] = "2026-12-25T02:00:00Z"
        path.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref="main") == ([], 1)


def test_a1_index_ignores_open_count_growth_but_catches_prose_change(tmp_path: Path) -> None:
    """Defect class: opening lesson 2 breaks a1/index unnecessarily, or editing a1/index prose goes uncaught."""
    _write_workflow(tmp_path, "a1")
    dist = tmp_path / "site/dist"
    _write_a1_index(tmp_path, dist, lesson2_open=False)
    _, faults = tr.record_reading(
        "a1/index",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=1,
        must=[],
        response=_answer(tmp_path, 'a1/index'),
        root=tmp_path,
        dist=dist,
    )
    assert faults == []

    _write_a1_index(
        tmp_path,
        dist,
        open_line="Lessons 1 to 2 are open. The course is still being written, and the next lessons open as they are finished.",
        unit_state="2 of 8 open",
        lesson2_open=True,
    )
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # Editing actual learner prose on a1/index must invalidate the teacher reading.
    _write_a1_index(
        tmp_path,
        dist,
        open_line="Lessons 1 to 2 are open. The course is still being written, and the next lessons open as they are finished.",
        unit_state="2 of 8 open",
        example="Мене звати Олена.",
        lesson2_open=True,
    )
    prose_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("learner text changed since teacher read" in f for f in prose_faults)


def test_client_only_astro_island_prop_change_invalidates_fingerprint(tmp_path: Path) -> None:
    """Defect class: editing quiz/exercise text inside a client:only astro-island on a page without data-say goes uncaught."""
    _write_workflow(tmp_path, "a2")
    dist = tmp_path / "site/dist"
    page_file = dist / "a2/bridge/index.html"
    page_file.parent.mkdir(parents=True, exist_ok=True)
    props_v1 = json.dumps({"questions": [1, [[0, {"question": [0, "Де живе мама?"]}]]]})
    props_v2 = json.dumps({"questions": [1, [[0, {"question": [0, "Де працює тато?"]}]]]})
    page_file.write_text(f"<main><h1>Quiz</h1><astro-island props='{props_v1}'></astro-island></main>")
    assert tr.discover_dist_pages(dist) == ["a2/bridge"]
    page_file.write_text(
        f"<!doctype html><html><body><main><h1>Міст</h1><astro-island props='{props_v1}'></astro-island></main></body></html>\n",
        encoding="utf-8",
    )
    fp1 = tr.extract_page_content("a2/bridge", root=tmp_path, dist=dist).fingerprint
    _, rfaults = tr.record_reading(
        "a2/bridge",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        read_fingerprint=fp1,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a2/bridge'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        step_timestamps={"plan": "2026-12-25T09:00:00Z", "teacher_read": "2026-12-25T10:00:00Z"},
        root=tmp_path,
        dist=dist,
    )
    assert rfaults == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    page_file.write_text(
        f"<!doctype html><html><body><main><h1>Міст</h1><astro-island props='{props_v2}'></astro-island></main></body></html>\n",
        encoding="utf-8",
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("learner text changed since teacher read" in f for f in faults)


def test_waiting_list_allows_unchanged_precheck_page_and_blocks_edits(tmp_path: Path) -> None:
    """Defect class: a pre-check public page's learner text is edited while still waiting for a teacher read."""
    _write_bio(tmp_path, "stus", published=True, text="Перший текст.")
    fp = tr.extract_page_content("bio/stus", root=tmp_path).fingerprint
    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps({"bio/stus": fp}) + "\n", encoding="utf-8")

    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None) == ([], 1)

    _write_bio(tmp_path, "stus", published=True, text="Змінений текст.")
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=None)
    assert len(faults) == 1
    assert "changed on a pre-check public page" in faults[0]


def test_waiting_list_is_strictly_shrink_only_against_git_base(tmp_path: Path) -> None:
    """Defect class: a PR adds a page to before-check.json or rewrites a baseline hash to bypass the gate."""
    _init_git_repo(tmp_path)
    _write_workflow(tmp_path, "life")
    _write_bio(tmp_path, "one", published=True, text="Перший.")
    _write_bio(tmp_path, "two", published=True, text="Другий.")
    fp1 = tr.extract_page_content("bio/one", root=tmp_path).fingerprint
    fp2 = tr.extract_page_content("bio/two", root=tmp_path).fingerprint

    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps({"bio/one": fp1, "bio/two": fp2}, indent=2) + "\n", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "base")

    _write_bio(tmp_path, "three", published=True, text="Третій.")
    fp3 = tr.extract_page_content("bio/three", root=tmp_path).fingerprint
    wpath.write_text(json.dumps({"bio/one": fp1, "bio/three": fp3, "bio/two": fp2}, indent=2) + "\n", encoding="utf-8")
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert any("cannot add bio/three" in f for f in faults)

    _write_bio(tmp_path, "two", published=True, text="Другий змінений.")
    fp2_new = tr.extract_page_content("bio/two", root=tmp_path).fingerprint
    wpath.write_text(json.dumps({"bio/one": fp1, "bio/two": fp2_new}, indent=2) + "\n", encoding="utf-8")
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert any("cannot change baseline fingerprint of bio/two" in f for f in faults)

    (tmp_path / "site/src/data/bio/entries/three").rename(tmp_path / "removed-three")
    wpath.write_text(json.dumps({"bio/one": fp1, "bio/two": fp2}, indent=2) + "\n", encoding="utf-8")
    _, rfaults = tr.record_reading(
        "bio/two",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'bio/two'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        step_timestamps={"plan": "2026-12-25T09:00:00Z", "teacher_read": "2026-12-25T10:00:00Z"},
        root=tmp_path,
    )
    assert rfaults == []
    assert "bio/two" not in json.loads(wpath.read_text(encoding="utf-8"))
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 2)


FROZEN_MARK = """<MarkTheWords client:only='react' isUkrainian={false}>
  <MarkTheWordsActivity instruction="Позначте дієслово." text="Я довго писав звіт." correctWords={JSON.parse(`["писав"]`)} />
</MarkTheWords>"""
REPAIRED_MARK = (
    "<MarkTheWords client:only='react' isUkrainian={true} "
    'instruction="Позначте дієслово." text="Я довго писав звіт." answers={JSON.parse(`["писав"]`)} />'
)
MARK_WORDS = {"instruction": "Позначте дієслово.", "text": "Я довго писав звіт.", "answers": ["писав"]}
ORDER = """<Unjumble client:only='react' items={JSON.parse(`[{"jumbled": "вдома / Я", "answer": "Я вдома."}]`)} />"""
ORDER_WORDS = {"items": [{"jumbled": "вдома / Я", "answer": "Я вдома."}]}


def _astro_prop(value: object) -> list[object]:
    if isinstance(value, list):
        return [1, [_astro_prop(item) for item in value]]
    return [0, {k: _astro_prop(v) for k, v in value.items()} if isinstance(value, dict) else value]


def _write_exercise_page(root: Path, exercises: list[tuple[str, dict[str, object]]], source: str, prose: str = "Прочитайте текст.") -> str:
    """Write the page source and the page Astro builds from it. Return its fingerprint."""
    mdx = root / "site/src/content/docs/b1/verbs.mdx"
    mdx.parent.mkdir(parents=True, exist_ok=True)
    mdx.write_text(f"---\ntitle: Дієслова\n---\n{source}\n\n{prose}\n", encoding="utf-8")
    islands = "".join(
        f"<astro-island props='{json.dumps({k: _astro_prop(v) for k, v in props.items()}, ensure_ascii=False)}' "
        f"opts='{json.dumps({'name': name, 'value': 'react'}, separators=(',', ':'))}'></astro-island>"
        for name, props in exercises
    )
    html = root / "site/dist/b1/verbs/index.html"
    html.parent.mkdir(parents=True, exist_ok=True)
    html.write_text(f"<html><body><main><h1>Дієслова</h1><p>{prose}</p>{islands}</main></body></html>", encoding="utf-8")
    return tr.extract_page_content("b1/verbs", root=root, dist=root / "site/dist").fingerprint


def _exercise_repair_faults(root: Path, fault: str | None = None) -> tuple[list[str], list[str]]:
    """Repair both exercises of a pre-check page, with one fault. Return the faults without and with the built page."""
    _init_git_repo(root)
    lesson = root / "curriculum/l2-uk-en/b1/verbs"
    lesson.mkdir(parents=True)
    (lesson / "module.md").write_text("Прочитайте текст.\n", encoding="utf-8")
    (lesson / "activities.yaml").write_text("answers: [писав]\n", encoding="utf-8")
    frozen_import = "import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';\n"
    code = {
        "component": root / "site/src/components/MarkTheWords.tsx",
        "other-page": root / "site/src/content/docs/b1/nouns.mdx",
        "frontend-scope": root / "scripts/ci/frontend_change_denominator.json",
    }
    for file in code.values():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("export default () => text;\n", encoding="utf-8")
    old = _write_exercise_page(
        root,
        [("Unjumble", ORDER_WORDS), ("MarkTheWords", {} if fault == "exercise-gone" else {"isUkrainian": False})],
        frozen_import + ORDER + "\n\n" + FROZEN_MARK.replace(" isUkrainian={false}", "" if fault == "exercise-gone" else " isUkrainian={false}"),
    )
    waiting = tr.waiting_path(root)
    waiting.parent.mkdir(parents=True)
    waiting.write_text(json.dumps({} if fault == "not-listed" else {"b1/verbs": old}), encoding="utf-8")
    _git(root, "add", "curriculum", "plans", "scripts", "site/src")
    _git(root, "commit", "-m", "base")

    if fault == "activities":
        (lesson / "activities.yaml").write_text("answers: [довго]\n", encoding="utf-8")
    if fault == "lesson-text":
        (lesson / "module.md").write_text("Прочитайте цей текст.\n", encoding="utf-8")
    if fault in code:
        code[fault].write_text("export default () => 'Інший текст.';\n", encoding="utf-8")
    mark, words = REPAIRED_MARK, dict(MARK_WORDS)
    if fault == "answer":
        mark, words["answers"] = mark.replace('`["писав"]`', '`["довго"]`'), ["довго"]
    new = _write_exercise_page(
        root,
        [("Unjumble", ORDER_WORDS | {"isUkrainian": True}), ("MarkTheWords", {"isUkrainian": True} | words)],
        ORDER.replace(" />", " isUkrainian={true} />") + "\n\n" + mark,
        "Прочитайте довгий текст." if fault == "word-outside" else "Прочитайте текст.",
    )
    html = root / "site/dist/b1/verbs/index.html"
    built = html.read_text(encoding="utf-8")
    built_changes = {
        "built-text": ("Прочитайте", "Перепишіть"),
        "built-answer": ('[0, "писав"]', '[0, "довго"]'),
        "exercise-gone": (built[built.rindex("<astro-island"):], "</main></body></html>"),
    }
    if fault in built_changes:
        assert built_changes[fault][0] in built
        html.write_text(built.replace(*built_changes[fault]), encoding="utf-8")
        new = tr.extract_page_content("b1/verbs", root=root, dist=root / "site/dist").fingerprint
    if fault == "typed-by-hand":
        new = "sha256-v2-b64:" + "A" * 43
    waiting.write_text(json.dumps({"b1/verbs": new}), encoding="utf-8")
    return (
        tr.check_all(root=root, no_dist=True, base_ref="main")[0],
        tr.check_all(root=root, dist=root / "site/dist", base_ref="main")[0],
    )


def test_repaired_exercise_moves_its_fingerprint_without_a_new_reading(tmp_path: Path) -> None:
    """Defect class: a dead exercise stays dead because its repair moves the fingerprint though no word changed."""
    assert _exercise_repair_faults(tmp_path) == ([], [])


@pytest.mark.parametrize("fault", ["answer", "word-outside", "activities", "lesson-text", "component", "other-page", "frontend-scope", "not-listed"])
def test_exercise_repair_that_changes_words_or_sources_needs_a_reading(tmp_path: Path, fault: str) -> None:
    """Defect class: changed words, any other changed file, or an unlisted page pass as the repair of an exercise."""
    without_page, with_page = _exercise_repair_faults(tmp_path, fault)
    assert any("before-check.json" in f and "b1/verbs" in f for f in without_page)
    assert any("before-check.json" in f and "b1/verbs" in f for f in with_page)


@pytest.mark.parametrize("fault", ["built-text", "built-answer", "exercise-gone", "typed-by-hand"])
def test_exercise_repair_must_match_the_built_page(tmp_path: Path, fault: str) -> None:
    """Defect class: a template or component shows other words than the source, or the new fingerprint is not that of the page."""
    assert any("b1/verbs" in f for f in _exercise_repair_faults(tmp_path, fault)[1])


def test_sound_redo_cannot_drop_teacher_invalidation(tmp_path: Path) -> None:
    _real_a1_lesson(tmp_path)
    path = tr.workflow_path_for_page("a1/lesson-01", tmp_path)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "workflow")
    data = json.loads(path.read_text())
    sound = next(step for step in data["steps"] if step["id"] == "sound")
    sound.pop("redo")
    path.write_text(json.dumps(data))
    assert any("invalidates" in f for f in tr.check_workflows(root=tmp_path, base_ref="main"))


def test_workflow_step_cannot_be_removed_without_owner_decision_link(tmp_path: Path) -> None:
    """Defect class: a required step is dropped, disabled, weakened, or its workflow file deleted without an owner decision."""
    _init_git_repo(tmp_path)
    _write_workflow(tmp_path, "a1")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "base")

    # Deleting plans/workflow/a1.json removes every step and MUST fail closed.
    (tmp_path / "plans/workflow/a1.json").unlink()
    del_faults = tr.check_workflows(root=tmp_path, base_ref="main")
    assert any("workflow file was deleted without an owner_decision link" in f for f in del_faults)

    # Weakening required_for_publish or changing proof contract without an owner_decision link MUST fail.
    weakened = [
        {"id": "plan", "title": "Plan", "required_for_publish": True, "needs": [], "proof": {"kind": "file"}},
        {"id": "teacher_read", "title": "Teacher", "required_for_publish": False, "needs": ["plan"], "proof": {"kind": "other"}},
    ]
    _write_workflow(tmp_path, "a1", steps=weakened, removed=[])
    weak_faults = tr.check_workflows(root=tmp_path, base_ref="main")
    assert any("weakened 'required_for_publish'" in f for f in weak_faults)
    assert any("changed 'proof' contract" in f for f in weak_faults)

    # Dropping teacher_read without an owner_decision link MUST fail.
    only_plan = [{"id": "plan", "title": "Plan", "required_for_publish": True, "needs": [], "proof": {"kind": "file"}}]
    _write_workflow(tmp_path, "a1", steps=only_plan, removed=[])
    faults = tr.check_workflows(root=tmp_path, base_ref="main")
    assert any("step 'teacher_read' was removed without an owner_decision link" in f for f in faults)

    # Providing an explicit owner_decision full GitHub comment URL passes.
    _write_workflow(
        tmp_path,
        "a1",
        steps=only_plan,
        removed=[{"id": "teacher_read", "owner_decision": VALID_OWNER_COMMENT_URL}],
    )
    assert tr.check_workflows(root=tmp_path, base_ref="main") == []


def test_open_must_and_unproved_decline_block_publication(tmp_path: Path) -> None:
    """Defect class: an open MUST or an unproved declined MUST slips past CI."""
    _write_workflow(tmp_path, "life")
    _write_bio(tmp_path, "franko", published=True)
    fp = tr.extract_page_content("bio/franko", root=tmp_path).fingerprint
    old_fp = "sha256-v2-b64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"

    def write_rec(must: list[dict[str, object]], **overrides: object) -> list[str]:
        points = [{"place": str(m["place"]), "issue": str(m["issue"]), "quote": "Original wording" if m["status"] == "repaired" else "Коротко."} for m in must]
        response = _answer(tmp_path, "bio/franko", points, fingerprint=old_fp) + "\n" + _answer(tmp_path, "bio/franko")
        rec = {
            "page": "bio/franko",
            "fingerprint": fp,
            "tutor_sha256": VALID_TUTOR_SHA,
            "response": response,
            "response_sha256": tr.sha256_bytes(response.encode()),
            "plan_sha256": tr.sha256_bytes(tr.build_plan_packet("bio/franko", root=tmp_path).encode()),
            "must_count": len(must),
            **VALID_ROLES,
            "model": VALID_MODEL,
            "date": VALID_DATE,
            "recordings_checked": False,
            "could_count": 3,
            "must": must,
            **overrides,
        }
        p = tr.record_path("bio/franko", tmp_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec, ensure_ascii=False) + "\n", encoding="utf-8")
        faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=None)
        return faults

    assert any("MUST #1 is open" in f for f in write_rec([{"place": "p1", "issue": "typo", "status": "open"}]))
    assert any(
        "declined without concrete proof" in f
        for f in write_rec([{"place": "p1", "issue": "calque", "status": "declined", "proof": "no"}])
    )
    assert any("tutor_sha256" in f for f in write_rec([], tutor_sha256="short"))
    assert any("could_count" in f for f in write_rec([], could_count=True))
    assert any("model" in f for f in write_rec([], model="gpt-6-2-sol"))

    clean = write_rec(
        [
            {"place": "p1", "issue": "wrong stress", "status": "repaired", "proof": "Fixed stress mark in entry.json:12 per ULIF"},
            {
                "place": "p2",
                "issue": "suspected Russianism",
                "status": "declined",
                "proof": "VESUM verify_words FOUND; ULIF attests modern Ukrainian norm",
            },
        ],
        before_fingerprint=old_fp,
        step_timestamps={
            "plan": "2026-12-25T09:00:00Z",
            "teacher_read": "2026-12-25T10:00:00Z",
            "teacher_repairs": "2026-12-25T10:30:00Z",
            "teacher_reread": "2026-12-25T11:00:00Z",
        },
    )
    assert clean == []


def test_record_requires_matching_read_fingerprint_and_explicit_reread_for_repairs(tmp_path: Path) -> None:
    """Defect class: record stamps unread edited text or credits a skipped second teacher reading after repairs."""
    _write_workflow(tmp_path, "life")
    _write_bio(tmp_path, "shevchenko", published=True, text="Перша версія.")
    old = tr.extract_page_content("bio/shevchenko", root=tmp_path)
    old_fp = old.fingerprint
    snapshot = tr._save_read_text(tmp_path, old)
    # Edit text after the first reading; recording with old_fp MUST fail closed without writing.
    _write_bio(tmp_path, "shevchenko", published=True, text="Виправлена версія.")
    with pytest.raises(ValueError, match="text changed after teacher reading"):
        tr.record_reading(
            "bio/shevchenko",
            model=VALID_MODEL,
            tutor_sha256=VALID_TUTOR_SHA,
            read_fingerprint=old_fp,
            date_str=VALID_DATE,
            could_count=0,
            must=[{"place": "p1", "issue": "typo", "status": "repaired", "proof": "Fixed typo in entry.json:4"}],
            root=tmp_path,
        )
    assert not tr.record_path("bio/shevchenko", tmp_path).exists()

    # Recording a repaired MUST without an explicit step_timestamps.teacher_reread MUST fail validation.
    new_fp = tr.extract_page_content("bio/shevchenko", root=tmp_path).fingerprint
    _, missing_reread = tr.record_reading(
        "bio/shevchenko",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        read_fingerprint=new_fp,
        before_fingerprint=old_fp, before_text=[snapshot],
        date_str=VALID_DATE,
        recorded_at="2026-12-25T11:00:00Z",
        could_count=0,
        must=[{"place": "p1", "issue": "typo", "status": "repaired", "proof": "Fixed typo in entry.json:4"}],
        response=_answer(tmp_path, 'bio/shevchenko', [{'place': 'p1', 'issue': 'typo', 'quote': 'Перша версія.'}], fingerprint=old_fp) + "\n" + _answer(tmp_path, 'bio/shevchenko'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        root=tmp_path,
    )
    assert any("teacher_reread" in f for f in missing_reread)

    # With explicit ordered teacher_read -> teacher_repairs -> teacher_reread timestamps, it passes.
    _, ok = tr.record_reading(
        "bio/shevchenko",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        read_fingerprint=new_fp,
        before_fingerprint=old_fp, before_text=[snapshot],
        date_str=VALID_DATE,
        step_timestamps={
            "plan": "2026-12-25T09:00:00Z",
            "teacher_read": "2026-12-25T10:00:00Z",
            "teacher_repairs": "2026-12-25T10:30:00Z",
            "teacher_reread": "2026-12-25T11:00:00Z",
        },
        could_count=0,
        must=[{"place": "p1", "issue": "typo", "status": "repaired", "proof": "Fixed typo in entry.json:4"}],
        response=_answer(tmp_path, 'bio/shevchenko', [{'place': 'p1', 'issue': 'typo', 'quote': 'Перша версія.'}], fingerprint=old_fp) + "\n" + _answer(tmp_path, 'bio/shevchenko'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        root=tmp_path,
    )
    assert ok == []
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None) == ([], 1)


def test_the_meaning_of_a_sentence_is_not_a_second_meaning_of_its_last_word() -> None:
    """Defect class: "This is a cat" after "Це кіт" counted as a second meaning of "кіт", which refused a correct lesson."""
    assert tr._extract_prose_glosses("So Це кіт (“This is a cat”) is whole.") == [("це кіт", "this is a cat")]
    assert tr._extract_prose_glosses("Here кіт (“cat”) is one word.") == [("кіт", "cat")]


def test_deterministic_a1_checks_catch_all_four_defect_classes(tmp_path: Path) -> None:
    """Defect class: missing example word, untaught exercise vowel, missing italics/handwriting, or double English gloss."""
    dist = tmp_path / "site/dist"
    syllables_props = json.dumps({"items": [1, [[0, {"word": [0, "Украї́на"]}]]]})
    watch_props = json.dumps({"items": [1, [[0, {"letter": [0, "А а"]}], [0, {"letter": [0, "У у"]}]]]})
    extra_broken = f"""
      <h3>Seven familiar shapes</h3>
      <p class="letters"><span>А</span><span>Е</span><span>М</span></p>
      <ul><li><button data-say="/audio/a1/lesson-01/pryvit.mp3">ма́ма</button> mum</li></ul>
      <h3>The vowels</h3>
      <astro-island opts='{{"name":"WatchAndRepeat"}}' props='{watch_props}'></astro-island>
      <h3>Exercise 1. Syllables</h3>
      <astro-island opts='{{"name":"CountSyllables"}}' props='{syllables_props}'></astro-island>
      <p>In метро́ (“metro”), we ride. Later метро́ means “the underground”.</p>
    """
    html_path = _write_a1_lesson(tmp_path, dist, number=1, extra_main=extra_broken, teaches="letters")
    faults = tr.check_a1_lesson_html(html_path, 1, root=tmp_path)
    joined = "\n".join(faults)
    # The same page as a conversation lesson keeps only the check that suits every lesson.
    table = tmp_path / "plans/a1-course/lessons.tsv"
    rows = table.read_text(encoding="utf-8")
    table.write_text(rows.replace("\tletters\n", "\tconversation\n"), encoding="utf-8")
    (left,) = tr.check_a1_lesson_html(html_path, 1, root=tmp_path)
    assert "more than one English meaning" in left
    table.write_text(rows, encoding="utf-8")
    assert "shown letter “Е” has no example word" in joined
    assert "uses untaught vowel letter(s) Ї" in joined
    assert "lacks a HandwritingGuide and Handwriting practice" in joined
    assert "without showing or explaining them in italics" in joined
    assert "word “метро” has more than one English meaning" in joined

    # Clean version passes all four checks with 0 faults.
    clean_syllables = json.dumps({"items": [1, [[0, {"word": [0, "ма́ма"]}]]]})
    hw_props = json.dumps({"letters": [1, []]})
    extra_clean = f"""
      <h3>Familiar shapes</h3>
      <p class="letters"><span>А</span><span>Е</span><span>М</span></p>
      <ul>
        <li><button data-say="/audio/a1/lesson-01/pryvit.mp3">ма́ма</button> mum</li>
        <li><button data-say="/audio/a1/lesson-01/pryvit.mp3">де</button> where</li>
      </ul>
      <p>In italics, <em>м</em> and <em>е</em> lean slightly to the right.</p>
      <astro-island opts='{{"name":"HandwritingGuide"}}' props='{hw_props}'></astro-island>
      <astro-island opts='{{"name":"Handwriting"}}' props='{hw_props}'></astro-island>
      <h3>The vowels</h3>
      <astro-island opts='{{"name":"WatchAndRepeat"}}' props='{watch_props}'></astro-island>
      <h3>Exercise 1. Syllables</h3>
      <astro-island opts='{{"name":"CountSyllables"}}' props='{clean_syllables}'></astro-island>
      <p>In метро́ (“metro”), we ride.</p>
    """
    clean_html = _write_a1_lesson(tmp_path, dist, number=2, extra_main=extra_clean, teaches="letters; conversation")
    assert tr.check_a1_lesson_html(clean_html, 2, root=tmp_path) == []


def test_open_conditions_blocks_14189_and_14527_patterns(tmp_path: Path) -> None:
    """Defect class: a page publishes despite an unchecked ticket condition (#14189) or open review/listening point (#14527)."""
    issue_14189 = {
        "title": "History North Star lessons",
        "body": "## Acceptance criteria\n- [ ] **AC-05** — Owner reads it before publication.\n",
    }
    pr_14527 = {
        "title": "feat(a1): lesson 1",
        "body": "Summary",
        "reviews": [],
        "comments": [{"body": "Open items O1 (69 recordings, human listening still open) remain unverified."}],
    }
    receipt_14527 = {
        "sound": {
            "/audio/a1/lesson-01/abetka.mp3": {"text": "абе́тка", "heard": "Об'єдка"},
            "/audio/a1/lesson-01/mama.mp3": {"text": "ма́ма", "heard": "мама", "listened": True, "listener": "listener-A"},
        }
    }
    issue_faults = tr.check_open_conditions(issue_data=issue_14189, label="#14189")
    assert any("AC-05" in f and "Owner reads it before publication" in f for f in issue_faults)

    pr_faults = tr.check_open_conditions(pr_data=pr_14527, a1_receipt=receipt_14527, label="#14527")
    assert any("open review point in PR comment" in f for f in pr_faults)
    assert any("unlistened sound doubts" in f and "abetka.mp3" in f for f in pr_faults)
    thread = {"isResolved": False, "path": "lesson.md"}
    assert any("lesson.md" in f for f in tr.check_open_conditions(pr_data={"reviewThreads": [thread]}))
    thread["isResolved"] = True
    assert tr.check_open_conditions(pr_data={"review_threads": [thread]}) == []
    assert any("reviewThreads" in f for f in pr_faults)

    # Settled issue + clean PR + listened receipt passes.
    assert (
        tr.check_open_conditions(
            issue_data={"title": "Done", "body": "- [x] **AC-05** — Owner read and approved.\n"},
            pr_data={"title": "Clean", "body": "Done", "reviews": [{"state": "APPROVED"}], "comments": [], "reviewThreads": []},
            a1_receipt={"sound": {"/audio/a1/lesson-01/abetka.mp3": {"text": "абе́тка", "heard": "Об'єдка", "listened": True, "listener": "listener-A"}}},
        )
        == []
    )


@pytest.mark.parametrize("threads", [None, [None], [{}], [{"isResolved": "false"}]])
def test_unverifiable_review_threads_must_block_publication(tmp_path: Path, threads: object) -> None:
    path = tmp_path / "pr.json"
    args = ["check-conditions", "--pr-json", str(path)]
    path.write_text(json.dumps({"reviewThreads": threads}))
    assert tr.main(args) == 1


@pytest.mark.parametrize(
    ("number", "asked", "not_asked"),
    [
        (2, ["in italics", "in reply"], ["before its explanation", "fulfil the unit goal"]),
        (29, ["accusative of things before its explanation"], ["in italics", "fulfil the unit goal"]),
        (13, ["each member of", "by ear and in writing"], ["in italics", "fulfil the unit goal"]),
        (26, ["fulfil the unit goal", "This is my family"], ["in italics", "in reply"]),
    ],
)
def test_the_packet_asks_what_this_kind_of_lesson_needs(number: int, asked: list[str], not_asked: list[str]) -> None:
    """Defect class: the teacher gets the questions of another kind of lesson, or none."""
    packet = tr.build_plan_packet(f"a1/lesson-{number:02d}")
    questions = packet.split("## What this lesson teaches")[1].split("\n## ")[0]
    assert [text for text in asked if text not in questions] == []
    assert [text for text in not_asked if text in questions] == []


def test_the_packet_names_the_words_taught_before_and_no_later_ones() -> None:
    """Defect class: the teacher is asked which words come too early, and nothing says which ones came before."""
    packet = tr.build_plan_packet("a1/lesson-26").split("## Words already taught")[1].split("\n## ")[0]
    assert "- Lesson 6: " in packet and "фото" in packet and "- Lesson 25: " in packet
    assert "- Lesson 26" not in packet and "- Lesson 27" not in packet


def test_lesson_16_packet_applies_the_immersion_step_and_the_closing_questions() -> None:
    """Defect class: a new packet gives the wrong step or review limit, claims English disappears, or misorders closing questions."""
    packet = tr.build_plan_packet("a1/lesson-16")
    decisions = packet.split("## Standing decisions of the owner (A1)")[1]
    readme = (tr.ROOT / tr.A1_COURSE_DIR_REL / "README.md").read_text(encoding="utf-8")
    questions = re.findall(r"^\d\. ((?:Does the page|Is there).+\?)$", readme, re.M)
    assert len(questions) == 3
    assert questions[0].startswith("Is there Ukrainian, also a title, a heading or a direction")
    sequence = decisions.index("practise with English")
    step = decisions.index("Immersion step 12–17 (142 words met before; lowest limit 57% Ukrainian words, no upper limit)")
    positions = [sequence, step, *(decisions.index(question) for question in questions)]
    assert positions == sorted(positions)
    assert "Keep exercise instructions, grammar explanations" in decisions
    assert "Explanations of new grammar stay in English through lesson 114" in decisions
    assert "only on tap" not in packet
    assert "entirely in easy Ukrainian" not in packet
    assert "Directions are in English in units 1–6" not in packet
    assert "Does the language of explanations and directions suit the unit?" not in packet

    review_decisions = tr.build_plan_packet("a1/lesson-17").split("## Standing decisions of the owner (A1)")[1]
    assert "Immersion step 12–17, review (154 words met before; lowest limit 75% Ukrainian words, no upper limit)" in review_decisions

    late_decisions = tr.build_plan_packet("a1/lesson-112").split("## Standing decisions of the owner (A1)")[1]
    assert "Immersion step 27–114 (" in late_decisions
    assert "lowest limit 58% Ukrainian words, no upper limit)" in late_decisions
    assert "Explanations of new grammar stay in English through lesson 114" in late_decisions
    assert "100%" not in late_decisions


def test_closing_packet_includes_english_edit_counts(tmp_path: Path) -> None:
    """Defect class: formatted English edit word counts disappear from the closing packet."""
    course_dir = tmp_path / tr.A1_COURSE_DIR_REL
    notes = course_dir / "lessons/lesson-16/edit-notes.md"
    notes.parent.mkdir(parents=True)
    for name in ("lessons.tsv", "words.tsv", "immersion.tsv"):
        (course_dir / name).write_bytes((tr.ROOT / tr.A1_COURSE_DIR_REL / name).read_bytes())
    notes.write_text("English edit word counts: 1,200 before, 900 after.\n", encoding="utf-8")
    assert "English edit word counts: 1,200 before, 900 after." in tr.build_plan_packet("a1/lesson-16", root=tmp_path)


def test_check_keeps_the_ten_public_readings_bound_to_their_packets(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: the new immersion policy breaks the plan hashes of the ten public readings."""
    pages = [f"a1/lesson-{number:02d}" for number in range(1, 11)]
    monkeypatch.setattr(tr, "public_pages", lambda *args, **kwargs: pages)
    assert all(tr.record_path(page).is_file() for page in pages)
    tr.main(["check", "--no-dist", "--no-base-compare"])
    output = capsys.readouterr().out
    assert "across 10 public page(s)" in output
    assert "plan_sha256" not in output
    assert "cannot verify teacher reading" not in output


def test_plan_packet_selects_rules_by_edition_and_uses_new_immersion_rows(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: edition 2.0 of lessons 1–10 crashes or gets legacy/wrong-step rules, or ignores future 1–9 rows."""
    course_dir = tmp_path / tr.A1_COURSE_DIR_REL
    course_dir.mkdir(parents=True)
    for name in ("lessons.tsv", "words.tsv", "immersion.tsv", "outline.md"):
        (course_dir / name).write_bytes((tr.ROOT / tr.A1_COURSE_DIR_REL / name).read_bytes())
    notes = course_dir / "lessons/lesson-01/edit-notes.md"
    notes.parent.mkdir(parents=True)
    notes.write_text("English edit word counts: 600 before, 420 after.\n", encoding="utf-8")

    def set_edition(lesson: int, version: str, *, page_name: str | None = None) -> None:
        idx = tmp_path / f"site/page-versions/a1/lesson-{lesson:02d}/index.json"
        idx.parent.mkdir(parents=True, exist_ok=True)
        idx.write_text(
            json.dumps({
                "schema": "page-versions.v1",
                "page": page_name or f"a1/lesson-{lesson:02d}",
                "selected": {"version": version, "date": "2026-12-31", "change": "Test.", "sha256": "a" * 64},
                "kept": [],
            }),
            encoding="utf-8",
        )

    # Lesson 1 as draft of 2.0: new rules, no crash on 0 prior words, explicit no-step-set-yet line.
    set_edition(1, "draft of 2.0")
    pkt_new = tr.build_plan_packet("a1/lesson-01", root=tmp_path)
    assert "Does the language of explanations and directions suit the unit?" not in pkt_new
    assert "Directions are in English in units 1–6" not in pkt_new
    assert tr.LEGACY_A1_OUTLINE_PARAGRAPH not in pkt_new
    assert "English edit word counts: 600 before, 420 after." in pkt_new
    assert "no step set yet" in pkt_new and "0 words met before" in pkt_new
    assert "Immersion step 10–11" not in pkt_new
    assert "Closing reader: each yes stops release." in pkt_new

    # As soon as immersion.tsv has a row for lessons 1–9, lesson 1 draft of 2.0 uses it instead of "no step set yet".
    tsv = (course_dir / "immersion.tsv").read_text(encoding="utf-8").splitlines()
    row_1_9 = "1\t9\t0\t20\t35\tUse Ukrainian for first greetings and known labels."
    (course_dir / "immersion.tsv").write_text("\n".join([*tsv[:3], row_1_9, *tsv[3:]]) + "\n", encoding="utf-8")
    pkt_with_row = tr.build_plan_packet("a1/lesson-01", root=tmp_path)
    assert "no step set yet" not in pkt_with_row
    assert "Immersion step 1–9 (0 words met before; lowest limit 20% Ukrainian words, no upper limit)." in pkt_with_row
    assert "Use Ukrainian for first greetings and known labels." in pkt_with_row

    # Lesson 10 as draft of 2.0 uses existing step 10–11 (47%).
    set_edition(10, "draft of 2.0")
    pkt_10 = tr.build_plan_packet("a1/lesson-10", root=tmp_path)
    assert "Immersion step 10–11 (80 words met before; lowest limit 47% Ukrainian words, no upper limit)." in pkt_10
    assert "Does the language of explanations and directions suit the unit?" not in pkt_10

    # Broken/wrong-page index falls back to legacy rules and warns on stderr.
    set_edition(1, "2.0", page_name="a1/lesson-02")
    pkt_broken = tr.build_plan_packet("a1/lesson-01", root=tmp_path)
    assert "Directions are in English in units 1–6" in pkt_broken
    assert tr.LEGACY_A1_OUTLINE_PARAGRAPH in pkt_broken
    assert "could not read" in capsys.readouterr().err


@pytest.mark.parametrize("kept_version", ["1.0", "1.1"])
def test_kept_editions_1_0_and_1_1_of_lesson_1_stay_valid_under_edition_2_0(tmp_path: Path, kept_version: str) -> None:
    """Defect class: teacher_read judges a kept edition by today's 2.0 edition instead of the kept edition's own number."""
    course_dir = tmp_path / tr.A1_COURSE_DIR_REL
    (course_dir / "sources").mkdir(parents=True)
    for name in ("lessons.tsv", "words.tsv", "immersion.tsv", "outline.md", "sources/unit-01.md"):
        (course_dir / name).write_bytes((tr.ROOT / tr.A1_COURSE_DIR_REL / name).read_bytes())
    (tmp_path / "docs/workflow").mkdir(parents=True)
    tutor_sha = (tr.ROOT / "docs/workflow/tutor.sha256").read_text(encoding="ascii").strip()
    (tmp_path / "docs/workflow/tutor.sha256").write_text(tutor_sha + "\n", encoding="ascii")

    kept_plan = tmp_path / f"kept-lesson-01-{kept_version}.md"
    kept_plan.write_text("# A1 lesson 1: Hello!\n\nKept edition plan.\n", encoding="utf-8")

    fixed_kept = [
        {"version": "1.0", "date": "2026-12-27", "change": "First edition.", "sha256": "1" * 64, "state": "former"},
        {"version": "1.1", "date": "2026-12-27", "change": "Second edition.", "sha256": "2" * 64, "state": "former"},
    ]
    entry = next(item for item in fixed_kept if item["version"] == kept_version)
    other_kept = [item for item in fixed_kept if item["version"] != kept_version]

    idx_path = tmp_path / "site/page-versions/a1/lesson-01/index.json"
    idx_path.parent.mkdir(parents=True)
    switched = {
        "schema": "page-versions.v1",
        "page": "a1/lesson-01",
        "selected": {k: v for k, v in entry.items() if k != "state"},
        "kept": [
            *other_kept,
            {"version": "2.0", "date": "2026-12-31", "change": "New edition.", "sha256": "b" * 64, "state": "former"},
        ],
    }
    idx_path.write_text(json.dumps(switched), encoding="utf-8")
    expected_packet = tr.build_plan_packet("a1/lesson-01", root=tmp_path, extra_plan=kept_plan)
    expected_sha = tr.sha256_bytes(expected_packet.encode("utf-8"))
    answer = {"fingerprint": "c" * 64, "tutor_sha256": tutor_sha, "plan_sha256": expected_sha, "must": []}
    rec = {**answer, "response": json.dumps(answer), "must_count": 0}

    upgraded = {
        "schema": "page-versions.v1",
        "page": "a1/lesson-01",
        "selected": {"version": "2.0", "date": "2026-12-31", "change": "New edition.", "sha256": "b" * 64},
        "kept": fixed_kept,
    }
    idx_path.write_text(json.dumps(upgraded), encoding="utf-8")
    packet_2_0 = tr.build_plan_packet("a1/lesson-01", root=tmp_path, extra_plan=kept_plan)
    assert packet_2_0 != expected_packet
    packet_kept = tr.build_plan_packet("a1/lesson-01", root=tmp_path, extra_plan=kept_plan, edition=kept_version)
    assert packet_kept == expected_packet
    assert tr._check_answers("a1/lesson-01", rec, tmp_path, None, extra_plan=kept_plan, edition=kept_version) == []
    assert any("plan_sha256" in f for f in tr._check_answers("a1/lesson-01", rec, tmp_path, None, extra_plan=kept_plan))


@pytest.mark.parametrize("teaches", ["", "poetry", "grammar", "review", None])
def test_a_lesson_without_a_known_kind_is_refused(teaches: str | None, tmp_path: Path) -> None:
    """Defect class: an empty or misspelt kind silently drops the checks and the questions of the lesson."""
    dist = tmp_path / "site/dist"
    html_path = _write_a1_lesson(tmp_path, dist, number=1, teaches=teaches or "")
    if teaches is None:
        (tmp_path / "plans/a1-course/lessons.tsv").unlink()
    with pytest.raises(ValueError, match=r"lessons\.tsv"):
        tr.build_plan_packet("a1/lesson-01", root=tmp_path)
    faults = tr.check_a1_lesson_html(html_path, 1, root=tmp_path)
    assert len(faults) == 1 and "lessons.tsv" in faults[0]
    assert tr.main(["check-a1", "1", "--dist", str(dist)], root=tmp_path) == 1


def test_an_explicit_plan_does_not_take_away_the_questions(tmp_path: Path) -> None:
    """Defect class: with --plan the teacher gets no questions, and a lesson without a kind is not refused."""
    plan = tmp_path / "other.md"
    plan.write_text("Another order of the parts.", encoding="utf-8")
    packet = tr.build_plan_packet("a1/lesson-29", extra_plan=plan)
    assert "accusative of things before its explanation" in packet
    assert packet.count("## Lesson plan") == 1 and "Another order of the parts." in packet
    assert tr.build_plan_packet("bio/someone", extra_plan=plan) == "Another order of the parts."
    _write_a1_lesson(tmp_path, tmp_path / "site/dist", number=1, teaches="poetry")
    with pytest.raises(ValueError, match=r"lessons\.tsv"):
        tr.build_plan_packet("a1/lesson-01", root=tmp_path, extra_plan=plan)


def test_the_teacher_sees_every_choice_and_its_feedback(tmp_path: Path) -> None:
    """Defect class: a second right answer or a wrong explanation is not in the text the teacher gets."""
    gap = {"sentence": [0, "У ___ є брат."], "answer": [0, "мене"], "options": [1, [[0, "мене"], [0, "тебе"]]],
           "explanation": [0, "general reason"]}
    own = {**gap, "mode": [0, "form-choice"], "explanation": [0, "never shown"],
           "optionWhy": [1, [[0, "about me"], [0, "about you"]]]}
    fill = {"items": [1, [[0, gap], [0, own]]]}
    quiz = {"questions": [1, [[0, {"question": [0, "Yes?"], "optionWhy": [1, [[0, "так is yes"]]],
                                   "options": [1, [[0, {"text": [0, "так"], "correct": [0, True]}]]]}]]]}
    extra = "".join(
        f"<astro-island opts='{json.dumps({'name': name})}' props='{json.dumps(props)}'></astro-island>"
        for name, props in (("FillIn", fill), ("Quiz", quiz))
    )
    html_path = _write_a1_lesson(tmp_path, tmp_path / "site/dist", extra_main=extra)
    text = tr._render_readable_page_txt(html_path)
    assert "мене / тебе" in text and "так is yes" in text and "general reason" in text
    assert "мене (feedback: about me)" in text and "тебе (feedback: about you)" in text
    assert "never shown" not in text  # FillIn shows the reason of the choice instead


def test_prepare_and_start_build_plan_packet_and_respect_limits(tmp_path: Path) -> None:
    """Defect class: packet exceeds 8-file/8-MiB limits, leaks private tutor text into repo or brief, includes audio.tar, or mishandles HOLD."""
    repo = tmp_path / "repo"
    dist = repo / "site/dist"
    _write_a1_lesson(repo, dist, number=1)
    tutor = tmp_path / "private-tutor.md"
    tutor.write_text("SECRET_TUTOR_DIRECTIVE_DO_NOT_INLINE\n", encoding="utf-8")

    # Security: --out-dir inside the repository checkout MUST be refused before writing tutor.md.
    inside_dir = repo / "plans/teacher-reads/pkt"
    with pytest.raises(ValueError, match="lies inside the repository root"):
        tr.prepare_reading(
            "a1/lesson-01",
            out_dir=inside_dir,
            tutor_path=tutor,
            root=repo,
            dist=dist,
            skip_screenshot=True,
        )
    assert not (inside_dir / "tutor.md").exists()
    with pytest.raises(ValueError, match="lies inside the repository root"):
        tr.prepare_section_readings(
            "a1/lesson-01",
            out_dir=inside_dir,
            tutor_path=tutor,
            root=repo,
            dist=dist,
            skip_screenshot=True,
        )
    assert not (inside_dir / "tutor.md").exists()

    out_dir = tmp_path / "packet"
    manifest = tr.prepare_reading(
        "a1/lesson-01",
        out_dir=out_dir,
        tutor_path=tutor,
        root=repo,
        dist=dist,
        skip_screenshot=True,
    )
    assert manifest["tutor_sha256"] == tr.sha256_file(tutor)
    lines = json.loads(next(out_dir.glob("read-*.json")).read_text())["lines"]
    assert tr._fingerprint_payload("a1/lesson-01", lines) == manifest["fingerprint"]
    assert manifest["recordings_checked"] is False
    assert tr.SHA256_RE.fullmatch(manifest["plan_sha256"])
    assert not (out_dir / "audio.tar").exists()
    assert len(manifest["inputs"]) <= tr.MAX_INPUTS
    brief = Path(manifest["brief"]).read_text(encoding="utf-8")
    assert "SECRET_TUTOR_DIRECTIVE_DO_NOT_INLINE" not in brief
    assert "Review this lesson." in brief
    assert "plan.md" in brief
    assert "About the plan" in brief
    assert "Do not judge recordings" in brief
    assert "taken for a grammar term or could mislead a beginner" in brief

    # Oversized single input (> 8 MiB) must be refused before launch.
    big = tmp_path / "too-big.bin"
    big.write_bytes(b"\0" * (tr.MAX_INPUT_BYTES + 1))
    with pytest.raises(ValueError, match="exceeding 8 MiB"):
        tr._validate_inputs([big])

    # Too many inputs (> 8) must be refused.
    tiny = tmp_path / "tiny.txt"
    tiny.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match="exceeding dispatcher limit of 8"):
        tr._validate_inputs([tiny] * 9)

    starter = tmp_path / "start-task.py"
    starter.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    captured: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        captured.append(cmd)
        return subprocess.CompletedProcess(cmd, 3)

    with patch.object(tr.subprocess, "run", side_effect=fake_run):
        code, _ = tr.start_reading(
            "a1/lesson-01",
            out_dir=tmp_path / "start-packet",
            tutor_path=tutor,
            starter_path=starter,
            root=repo,
            dist=dist,
            dry_run=True,
            order=True,
            skip_screenshot=True,
        )
    assert code == 3
    cmd = captured[0]
    assert "--family" in cmd and cmd[cmd.index("--family") + 1] == "gemini"
    assert "--review" in cmd
    assert "--order" in cmd
    assert "--dry-run" in cmd
    assert cmd.count("--input") == 3  # tutor.md, page.txt, plan.md (screenshot skipped)


def test_owner_read_record_required_and_rejects_agents(tmp_path: Path) -> None:
    """Defect class: owner_read is missing, stale, or satisfied by an agent/bot/unknown identity instead of an allowlisted owner."""
    _write_workflow(
        tmp_path,
        "a1",
        steps=[
            {"id": "sound", "title": "Sound", "required_for_publish": True, "needs": [], "proof": {"kind": "a1_sound"}},
            {"id": "teacher_read", "title": "Teacher", "required_for_publish": True, "needs": ["sound"], "proof": {"kind": "teacher_read"}},
            {
                "id": "owner_read",
                "title": "Owner",
                "required_for_publish": True,
                "needs": ["teacher_read"],
                "proof": {
                    "kind": "owner_read",
                    "reject_agents": True,
                    "allowed_identities": ["owner", "site-owner", "operator"],
                },
            },
        ],
    )
    dist = tmp_path / "site/dist"
    _write_a1_lesson(tmp_path, dist, number=1)
    _, rec_faults = tr.record_reading(
        "a1/lesson-01",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        recorded_at="2026-12-25T11:00:00Z",
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-01'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        root=tmp_path,
        dist=dist,
    )
    assert rec_faults == []

    # Missing owner_read blocks publication.
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("missing owner_read record" in f for f in faults)

    # Non-allowlisted identities (agents, bots, CTO, council, unknown names) must NEVER satisfy owner_read.
    for fake_actor in (
        "claude-opus-5-6",
        "gpt-6.2-sol",
        "gpt-6",
        "gpt-6.3",
        "openai",
        "kimi",
        "fable",
        "cto",
        "council",
        "claude5",
        "codex2",
        "gemini-4-neon",
        "eggbot",
        "unknown-person",
    ):
        _, ofaults = tr.record_owner_read(
            "a1/lesson-01",
            approved_by=fake_actor,
            recorded_at="2026-12-25T12:00:00Z",
            source=VALID_OWNER_COMMENT_URL,
            root=tmp_path,
            dist=dist,
        )
        assert any("not in the allowed owner identities" in f for f in ofaults), fake_actor

    # Allowlisted owner approval at the exact fingerprint and after teacher_read passes.
    _, ok_faults = tr.record_owner_read(
        "a1/lesson-01",
        approved_by="site-owner",
        recorded_at="2026-12-25T12:00:00Z",
        source=VALID_OWNER_COMMENT_URL,
        root=tmp_path,
        dist=dist,
    )
    assert ok_faults == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # A PR cannot self-widen allowed_identities in plans/workflow/a1.json against base_ref.
    _init_git_repo(tmp_path)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "base")
    widened_wf = json.loads((tmp_path / "plans/workflow/a1.json").read_text(encoding="utf-8"))
    widened_wf["steps"][2]["proof"]["allowed_identities"].append("gpt-6")
    (tmp_path / "plans/workflow/a1.json").write_text(json.dumps(widened_wf, indent=2) + "\n", encoding="utf-8")
    tr.record_owner_read(
        "a1/lesson-01",
        approved_by="gpt-6",
        recorded_at="2026-12-25T12:00:00Z",
        source=VALID_OWNER_COMMENT_URL,
        allowed_identities=frozenset({"gpt-6"}),
        root=tmp_path,
        dist=dist,
    )
    widen_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any("changed 'proof' contract" in f for f in widen_faults)
    assert any("not in the allowed owner identities" in f for f in widen_faults)


def test_owner_read_applies_only_to_documented_a1_lessons_and_open_questions(tmp_path: Path) -> None:
    """The legacy gate blocks ordinary lessons or overlooks an open owner question."""
    dist = _real_a1_lesson(tmp_path, 5, legacy_owner_gate=True)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])
    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        root=tmp_path,
        dist=dist,
    )
    # Lesson 5 without open questions publishes cleanly without owner_read.
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # Lesson 5 WITH an open question for the owner requires owner_read.
    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        owner_question=True,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        root=tmp_path,
        dist=dist,
    )
    q_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("missing owner_read record" in f for f in q_faults)


def test_a1_sound_section_rejects_legacy_receipt_and_empty_said(tmp_path: Path) -> None:
    """Defect class: old receipt without new sound fields, null 'instead', or empty 'said' passes CI."""
    _write_workflow(tmp_path, "a1")
    dist = tmp_path / "site/dist"
    _write_a1_lesson(tmp_path, dist, number=1, create_receipt=False)
    tr.record_reading(
        "a1/lesson-01",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-01'),
        step_timestamps={"plan": "2026-12-25T09:00:00Z", "teacher_read": "2026-12-25T10:00:00Z"},
        root=tmp_path,
        dist=dist,
    )
    # Missing receipt fails closed.
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("missing sound/check receipt" in f for f in faults)

    # Legacy receipt (heard only, missing word/said/instead/by/away/vowels) does not count.
    _write_a1_receipt(
        tmp_path,
        number=1,
        sound={"/audio/a1/lesson-01/pryvit.mp3": {"text": "Приві́т!", "heard": "Привіт!", "listened": True, "listener": "listener-A"}},
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("old receipt does not count" in f for f in faults)

    # Empty 'said' fails closed (per #14577).
    _write_a1_receipt(
        tmp_path,
        number=1,
        sound={
            "/audio/a1/lesson-01/pryvit.mp3": {
                "text": "Приві́т!",
                "word": "привіт",
                "said": "",
                "instead": "привід",
                "by": -1.0,
                "away": 0.0,
                "vowels": [],
                "stress": [],
                "listened": True, "listener": "listener-A",
            }
        },
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("empty 'said'" in f for f in faults)

    # A proof row settles it for this very file and word only.
    from scripts.a1_course import vowels

    digest, (letter, _) = next(row for row in vowels.MISHEARD_SOUND.items() if row[1][1] == "")
    for word, sha256, settled in ((letter, digest, True), ("о", digest, False), (letter, "0" * 64, False)):
        fact = {"text": word, "word": word, "said": "", "instead": "е", "by": -2.0, "away": 0.0, "vowels": [], "stress": [], "sha256": sha256}
        _write_a1_receipt(tmp_path, number=1, sound={"/audio/a1/lesson-01/vowel.mp3": fact})
        faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
        assert any("empty 'said'" in f for f in faults) is not settled

    # Non-string 'instead' (null) fails closed (per #14577: always a string).
    _write_a1_receipt(
        tmp_path,
        number=1,
        sound={
            "/audio/a1/lesson-01/pryvit.mp3": {
                "text": "Приві́т!",
                "word": "привіт",
                "said": "привіт",
                "instead": None,
                "by": -3.2,
                "away": 0.1,
                "vowels": [],
                "stress": [],
            }
        },
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("'instead' must be a string" in f for f in faults)

    # Missing 'stress' list fails closed (per #14579).
    _write_a1_receipt(
        tmp_path,
        number=1,
        sound={
            "/audio/a1/lesson-01/pryvit.mp3": {
                "text": "Приві́т!",
                "word": "привіт",
                "said": "привіт",
                "instead": "привід",
                "by": -3.2,
                "away": 0.1,
                "vowels": [],
            }
        },
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("old receipt does not count" in f for f in faults)

    # A model given only a transcript never counts as a listener.
    _write_a1_receipt(
        tmp_path,
        number=1,
        sound={
            "/audio/a1/lesson-01/pryvit.mp3": {
                "text": "Приві́т!",
                "word": "привіт",
                "said": "привіт",
                "instead": "привід",
                "by": -3.2,
                "away": 0.1,
                "vowels": [],
                "stress": [],
                "listened": True, "listener": "listener-A",
                "listener_mode": "transcript",
            }
        },
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("transcript never counts as a listener" in f for f in faults)

    # Valid new-format sound entry passes cleanly once recorded with the matching sound_sha256.
    _write_a1_receipt(
        tmp_path,
        number=1,
        sound={
            "/audio/a1/lesson-01/pryvit.mp3": {
                "text": "Приві́т!",
                "word": "привіт",
                "said": "привіт",
                "instead": "привід",
                "by": -3.2,
                "away": 0.1,
                "vowels": [],
                "stress": [],
            }
        },
    )
    tr.record_reading(
        "a1/lesson-01",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-01'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        step_timestamps={"plan": "2026-12-25T09:00:00Z", "teacher_read": "2026-12-25T10:00:00Z"},
        root=tmp_path,
        dist=dist,
    )
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)


def test_step_ordering_refuses_step_done_before_earlier_needed_step(tmp_path: Path) -> None:
    """Defect class: a workflow step recorded before an earlier required step is mistakenly accepted."""
    _write_workflow(
        tmp_path,
        "a1",
        steps=[
            {"id": "sound", "title": "Sound", "required_for_publish": True, "needs": [], "proof": {"kind": "a1_sound"}},
            {"id": "teacher_read", "title": "Teacher", "required_for_publish": True, "needs": ["sound"], "proof": {"kind": "teacher_read"}},
            {"id": "owner_read", "title": "Owner", "required_for_publish": True, "needs": ["sound", "teacher_read"], "proof": {"kind": "owner_read"}},
        ],
    )
    dist = tmp_path / "site/dist"
    _write_a1_lesson(tmp_path, dist, number=1)
    # Sound happened at 12:00 and teacher_read at 11:00, which may be; but owner_read claims 10:00, before both.
    _write_a1_receipt(tmp_path, number=1, recorded_at="2026-12-25T12:00:00Z")
    tr.record_reading(
        "a1/lesson-01",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        recorded_at="2026-12-25T11:00:00Z",
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-01'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        root=tmp_path,
        dist=dist,
    )
    tr.record_owner_read(
        "a1/lesson-01",
        approved_by="site-owner",
        recorded_at="2026-12-25T10:00:00Z",
        source=VALID_OWNER_COMMENT_URL,
        root=tmp_path,
        dist=dist,
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert not any(": step 'teacher_read'" in f for f in faults)
    for step in ("sound", "teacher_read"):
        assert any("step 'owner_read'" in f and f"before earlier needed step '{step}'" in f for f in faults)

    # In-order timestamps (10:00 -> 11:00 -> 12:00) pass cleanly.
    _write_a1_receipt(tmp_path, number=1, recorded_at="2026-12-25T10:00:00Z")
    tr.record_owner_read(
        "a1/lesson-01",
        approved_by="site-owner",
        recorded_at="2026-12-25T12:00:00Z",
        source=VALID_OWNER_COMMENT_URL,
        root=tmp_path,
        dist=dist,
    )
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)


def test_step_ordering_refuses_judging_or_repair_step_at_same_time_as_needed_step() -> None:
    """Defect class: a reading, check, repair or publication step at the same time as the text or step it needs passes."""
    workflow = {
        "steps": [
            {"id": "sources", "title": "Sources", "required_for_publish": True, "needs": [], "proof": {"kind": "file"}},
            {"id": "edit", "title": "Edit", "required_for_publish": True, "needs": ["sources"], "proof": {"kind": "file"}},
            {"id": "teacher_read", "title": "Teacher read", "required_for_publish": True, "needs": ["edit"], "proof": {"kind": "teacher_read"}},
            {"id": "review_of_record", "title": "Review", "required_for_publish": True, "needs": ["teacher_read"], "proof": {"kind": "github_verdict"}},
            {"id": "publish", "title": "Publish", "required_for_publish": True, "needs": ["review_of_record"], "proof": {"kind": "json_field"}},
        ]
    }
    base = {
        "sources": "2026-12-26T01:00:00Z",
        "edit": "2026-12-26T01:00:00Z",
        "teacher_read": "2026-12-26T02:00:00Z",
        "review_of_record": "2026-12-26T03:00:00Z",
        "publish": "2026-12-26T04:00:00Z",
    }
    assert tr.validate_step_order(workflow, base, page="bio/story") == []

    # A teacher reading at the same time as the edit fails, as do review_of_record and publish.
    for step_id, dep in (("teacher_read", "edit"), ("review_of_record", "teacher_read"), ("publish", "review_of_record")):
        faults = tr.validate_step_order(workflow, {**base, step_id: base[dep]}, page="bio/story")
        assert any(
            f"step '{step_id}'" in f and f"at the same time as earlier needed step '{dep}'" in f for f in faults
        ), (step_id, dep, faults)

    # Every A1 judging, repair, publication and owner-reading step still refuses an equal timestamp.
    a1_workflow = json.loads(tr.workflow_path_for_page("a1/lesson-01").read_text())
    a1_times = {step["id"]: f"2026-12-26T{hour:02d}:00:00Z" for hour, step in enumerate(a1_workflow["steps"])}
    assert tr.validate_step_order(a1_workflow, a1_times, page="a1/lesson-01", needs_owner=True) == []
    for step_id, dep in (
        ("sound", "write"),
        ("teacher_read", "write"),
        ("ukrainian_check", "teacher_read"),
        ("teacher_repairs", "ukrainian_check"),
        ("teacher_repairs", "edit"),
        ("teacher_reread", "teacher_repairs"),
        ("teacher_reread", "edit"),
        ("final_read", "teacher_reread"),
        ("final_read", "sound"),
        ("publish", "final_read"),
        ("owner_read", "publish"),
    ):
        faults = tr.validate_step_order(
            a1_workflow, {**a1_times, step_id: a1_times[dep]}, page="a1/lesson-01", needs_owner=True
        )
        assert any(
            f"step '{step_id}'" in f and f"at the same time as earlier needed step '{dep}'" in f for f in faults
        ), (step_id, dep, faults)


def test_prepare_page_txt_includes_all_paginated_exercise_items(tmp_path: Path) -> None:
    """Defect class: page.txt given to the teacher shows only item 1 of a paginated exercise and hides later items."""
    repo = tmp_path / "repo"
    dist = repo / "site/dist"
    cs_props = json.dumps(
        {
            "instruction": [0, "Listen and count the syllables."],
            "items": [
                1,
                [
                    [0, {"word": [0, "кіт"], "translation": [0, "cat"], "correct": [0, 1]}],
                    [0, {"word": [0, "ма́ма"], "translation": [0, "mum"], "correct": [0, 2]}],
                    [0, {"word": [0, "суперма́ркет"], "translation": [0, "supermarket"], "correct": [0, 4]}],
                ],
            ],
        }
    )
    extra = f"""
    <section>
      <h2>3. The vowels</h2>
      <h3>Exercise 10. Syllables</h3>
      <astro-island opts='{{"name":"CountSyllables"}}' props='{cs_props}'><p>Only item 1 rendered in SSR: кіт</p></astro-island>
    </section>
    """
    _write_a1_lesson(repo, dist, number=1, extra_main=extra)
    tutor = tmp_path / "tutor.md"
    tutor.write_text("Tutor text\n", encoding="utf-8")
    out_dir = tmp_path / "pkt"
    tr.prepare_reading(
        "a1/lesson-01", out_dir=out_dir, tutor_path=tutor, root=repo, dist=dist, skip_screenshot=True
    )
    page_txt = (out_dir / "page.txt").read_text(encoding="utf-8")
    assert "Instruction: Listen and count the syllables." in page_txt
    assert "кіт" in page_txt
    assert "ма́ма" in page_txt
    assert "суперма́ркет" in page_txt


@pytest.mark.parametrize(("bad", "shown", "named"), [("", True, ""), ("/b.webp", True, "/b.webp"), ("/b.webp", False, "")])
def test_the_phone_pictures_wait_for_every_image(tmp_path: Path, bad: str, shown: bool, named: str) -> None:
    """Defect class: a late or missing picture is an empty frame in the reader's packet, and nobody is told; or a page with a
    picture that waits hidden for its source gets no packet."""
    launcher = tmp_path / tr.HARDENED_LAUNCHER_REL
    launcher.parent.mkdir(parents=True)
    # A browser that knows only what the script asks of it; a picture is there once somebody waited for `decode`.
    launcher.write_text(
        """import { writeFileSync } from 'node:fs';
const image = (src, shown) => ({ src, currentSrc: src, alt: '', loading: 'lazy', ready: false,
  checkVisibility: () => shown,
  async decode() { await new Promise(setImmediate); if (this.loading !== 'eager' || src === BAD) throw new Error('no'); this.ready = true; } });
const images = [image('/a.webp', true), image('/b.webp', SHOWN)];
const tall = { scrollHeight: 100 };
globalThis.document = { documentElement: tall, body: tall, querySelectorAll: (what) => (what === 'img' ? images : []) };
globalThis.window = { scrollY: 0, scrollTo() {} };
const page = { goto() {}, setViewportSize() {}, evaluate: async (ask, value) => ask(value),
  screenshot({ path }) { writeFileSync(path, images.map((i) => `${i.src} ${i.ready}`).join()); } };
export const launchHardenedChromium = async () => ({ newPage: async () => page, close() {} });
""".replace("BAD", json.dumps(bad)).replace("SHOWN", json.dumps(shown)),
        encoding="utf-8",
    )
    if named:
        with pytest.raises(RuntimeError, match=f"does not load: {named}"):
            tr._capture_phone_layout(tmp_path, "a1/lesson-01/", tmp_path, root=tmp_path)
        return
    layout = tr._capture_phone_layout(tmp_path, "a1/lesson-01/", tmp_path, root=tmp_path)
    waited = Path(layout["tiles"][0]["file"]).read_text()
    assert waited == ("/a.webp true,/b.webp false" if not shown else "/a.webp true,/b.webp true")


def test_section_readings_groups_h2s_maps_tiles_and_keeps_full_context(tmp_path: Path) -> None:
    """Defect class: section-by-section mode drops sections, assigns wrong phone tiles, or omits full page/plan context."""
    h2s = [
        {"text": "1. Intro", "y": 500},
        {"text": "2. Alphabet", "y": 1500},
        {"text": "3. Vowels", "y": 12000},
        {"text": "4. Dialogue", "y": 20000},
        {"text": "5. Words", "y": 24000},
        {"text": "6. Check", "y": 26000},
        {"text": "Voices", "y": 27000},
    ]
    tiles = [
        {"file": str(tmp_path / "page-1.png"), "y0": 0, "y1": 10000},
        {"file": str(tmp_path / "page-2.png"), "y0": 10000, "y1": 20000},
        {"file": str(tmp_path / "page-3.png"), "y0": 20000, "y1": 28000},
    ]
    parts = tr.group_page_sections(h2s, total_height=28000, tiles=tiles, max_parts=4)
    assert len(parts) == 4
    assert [h for part in parts for h in part["headings"]] == [h["text"] for h in h2s]
    # Short intro merges with Alphabet, short tail sections merge together, Vowels stays focused on tile 2.
    assert parts[0]["headings"] == ["1. Intro", "2. Alphabet"]
    assert parts[1]["headings"] == ["3. Vowels"]
    assert [p.name for p in parts[1]["tiles"]] == ["page-2.png"]
    assert parts[3]["headings"] == ["5. Words", "6. Check", "Voices"]
    assert [p.name for p in parts[3]["tiles"]] == ["page-3.png"]

    # prepare_section_readings writes per-part briefs + whole brief with tutor/page/plan and <= 8 inputs each.
    repo = tmp_path / "repo"
    dist = repo / "site/dist"
    extra = "".join(f"<section><h2>{h['text']}</h2><p>Привіт</p></section>" for h in h2s)
    _write_a1_lesson(repo, dist, number=1, extra_main=extra)
    tutor = tmp_path / "tutor.md"
    tutor.write_text("SECRET_TUTOR_TEXT\n", encoding="utf-8")
    out_dir = tmp_path / "sec-pkt"
    manifest = tr.prepare_section_readings(
        "a1/lesson-01",
        out_dir=out_dir,
        tutor_path=tutor,
        max_parts=4,
        root=repo,
        dist=dist,
        skip_screenshot=True,
    )
    assert manifest["mode"] == "parts"
    assert len(manifest["parts"]) == 4
    for part in manifest["parts"]:
        assert len(part["inputs"]) <= tr.MAX_INPUTS
        names = [Path(p).name for p in part["inputs"]]
        assert names[:3] == ["tutor.md", "page.txt", "plan.md"]
        brief = Path(part["brief"]).read_text(encoding="utf-8")
        assert "SECRET_TUTOR_TEXT" not in brief
        assert "page.txt" in brief and "plan.md" in brief
        assert "taken for a grammar term or could mislead a beginner" in brief
        for heading in part["headings"]:
            assert heading in brief
    assert "whole" not in manifest
    assert not (out_dir / "brief-whole.md").exists()


def test_malformed_workflow_and_invalid_dist_route_fail_closed(tmp_path: Path) -> None:
    """Defect class: non-list removed_steps crashes with traceback or invalid-route Ukrainian page is silently skipped."""
    wf = tmp_path / "plans/workflow/a1.json"
    wf.parent.mkdir(parents=True, exist_ok=True)
    wf.write_text(
        json.dumps(
            {
                "schema": "page-workflow.v1",
                "kind": "a1",
                "title": "A1",
                "url_template": "/a1/{slug}/",
                "steps": [{"id": "plan", "title": "Plan", "required_for_publish": True, "needs": [], "proof": {"kind": "file"}}],
                "removed_steps": "not-a-list",
            }
        ),
        encoding="utf-8",
    )
    wf_faults = tr.check_workflows(root=tmp_path, base_ref=None)
    assert any("'removed_steps' must be a list" in f for f in wf_faults)

    dist = tmp_path / "site/dist"
    bad_page = dist / "a2/My_Page/index.html"
    bad_page.parent.mkdir(parents=True, exist_ok=True)
    bad_page.write_text("<html><body><main><h1>Привіт</h1></main></body></html>", encoding="utf-8")
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("a2/My_Page" in f and "invalid route name" in f for f in faults)


def test_live_check_record_validates_url_timestamp_and_fingerprint(tmp_path: Path) -> None:
    """Defect class: live_check accepts a non-https URL, a time before publish, or a stale page fingerprint."""
    _write_workflow(
        tmp_path,
        "a1",
        steps=[
            {"id": "teacher_read", "title": "Teacher", "required_for_publish": True, "needs": [], "proof": {"kind": "teacher_read"}},
            {"id": "publish", "title": "Publish", "required_for_publish": True, "needs": ["teacher_read"], "proof": {"kind": "file"}},
            {
                "id": "live_check",
                "title": "Live",
                "required_for_publish": False,
                "needs": ["publish"],
                "proof": {"kind": "live_check", "path": "plans/teacher-reads/live-checks/a1/{slug}.json"},
            },
        ],
    )
    dist = tmp_path / "site/dist"
    _write_a1_lesson(tmp_path, dist, number=1)
    tr.record_reading(
        "a1/lesson-01",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "publish": "2026-12-25T12:00:00Z"},
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-01'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        root=tmp_path,
        dist=dist,
    )

    # Non-https URL and timestamp before publish MUST both fail.
    _, bad_url = tr.record_live_check(
        "a1/lesson-01",
        url="http://localhost:4321/a1/lesson-01/",
        checked_at="2026-12-25T11:00:00Z",
        root=tmp_path,
        dist=dist,
    )
    assert any("public https:// address" in f for f in bad_url)
    early_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("step 'live_check'" in f and "before earlier needed step 'publish'" in f for f in early_faults)

    # Valid https URL, timestamp after publish, and matching fingerprint passes.
    _, ok = tr.record_live_check(
        "a1/lesson-01",
        url="https://learn-ukrainian.github.io/a1/lesson-01/",
        checked_at="2026-12-25T12:30:00Z",
        root=tmp_path,
        dist=dist,
    )
    assert ok == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # Changing the page invalidates the live_check fingerprint.
    _write_a1_lesson(tmp_path, dist, number=1, heading="Changed")
    stale_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("live_check fingerprint does not match" in f for f in stale_faults)


def _write_a1_step_proof_files(root: Path, number: int, *, unit: int | None = None) -> None:
    """Create the A1 lessons.tsv entry and file proofs (unit sources, plan.md, edit-notes.md)."""
    nn = f"{number:02d}"
    resolved_unit = unit if unit is not None else (1 if number <= 9 else 2)
    _write_a1_row(root, number, unit=resolved_unit)
    sources = root / f"plans/a1-course/sources/unit-{resolved_unit:02d}.md"
    sources.parent.mkdir(parents=True, exist_ok=True)
    sources.write_text(f"# Unit {resolved_unit} sources\n", encoding="utf-8")
    lesson_dir = root / f"plans/a1-course/lessons/lesson-{nn}"
    lesson_dir.mkdir(parents=True, exist_ok=True)
    (lesson_dir / "plan.md").write_text(f"# Lesson {number} plan\n", encoding="utf-8")
    (lesson_dir / "edit-notes.md").write_text(f"# Lesson {number} edit notes\nQuestion for the owner: none\n", encoding="utf-8")


def _full_a1_step_timestamps(hour: int = 1, *, include_owner: bool = False) -> dict[str, str]:
    steps = [
        "sources", "plan", "write", "edit", "auto_checks", "sound",
        "teacher_read", "ukrainian_check", "teacher_repairs", "teacher_reread",
        "final_read",
    ]
    if include_owner:
        steps.append("owner_read")
    steps.append("publish")
    return {sid: f"2026-12-25T{hour + i:02d}:00:00Z" for i, sid in enumerate(steps)}


def test_case_3d_missing_plan_edit_notes_or_sources_file_and_time_refused(tmp_path: Path) -> None:
    """Defect class (case 3d): A1 lesson passes without plan.md, edit-notes.md, or unit sources file/timestamps."""
    dist = _real_a1_lesson(tmp_path, number=5)
    _write_a1_step_proof_files(tmp_path, number=5, unit=1)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])
    rec_path, rfaults = tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    assert rfaults == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # Remove plan.md, edit-notes.md and unit-01.md AND omit their timestamps: all three steps must be named.
    (tmp_path / "plans/a1-course/lessons/lesson-05/plan.md").unlink()
    (tmp_path / "plans/a1-course/lessons/lesson-05/edit-notes.md").unlink()
    (tmp_path / "plans/a1-course/sources/unit-01.md").unlink()
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    for step_id in ("sources", "plan", "edit"):
        rec["step_timestamps"].pop(step_id, None)
    rec_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    joined = "\n".join(faults)
    for step_id in ("sources", "plan", "edit"):
        assert f"'{step_id}'" in joined, f"missing step {step_id!r} not named in: {faults}"
    assert "unit-01.md" in joined
    assert "plan.md" in joined
    assert "edit-notes.md" in joined


def test_case_3e_missing_ukrainian_check_reread_or_final_read_refused(tmp_path: Path) -> None:
    """Defect class (case 3e): A1 lesson passes without ukrainian_check, teacher_reread (when text changed), or final_read timestamps."""
    dist = _real_a1_lesson(tmp_path, number=5)
    _write_a1_step_proof_files(tmp_path, number=5, unit=1)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])
    # On a clean first reading (must=[], same digest), omitting ukrainian_check, final_read, or publish is still refused.
    early_only = {k: v for k, v in times.items() if k in ("sources", "plan", "write", "edit", "auto_checks", "sound", "teacher_read")}
    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'),
        recorded_at=times["teacher_read"],
        step_timestamps=early_only,
        root=tmp_path,
        dist=dist,
    )
    tail_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    joined = "\n".join(tail_faults)
    for omitted in ("ukrainian_check", "final_read", "publish"):
        assert f"'{omitted}'" in joined, f"missing step {omitted!r} not named in: {tail_faults}"

    # When a MUST was raised/repaired, omitting ANY single required step (including teacher_repairs and teacher_reread) is refused.
    old_fp = tr.normalize_fingerprint("b" * 64)
    assert old_fp is not None
    rec_path, _ = tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'),
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    base_rec = json.loads(rec_path.read_text(encoding="utf-8"))
    repaired_resp = (
        _answer(tmp_path, 'a1/lesson-05', points=[{"place": "title", "issue": "typo", "quote": "Урок"}], fingerprint=old_fp)
        + "\n"
        + _answer(tmp_path, 'a1/lesson-05')
    )
    for omitted in ("ukrainian_check", "teacher_repairs", "teacher_reread", "final_read", "publish"):
        rec = {
            **base_rec,
            "before_fingerprint": old_fp,
            "must": [{"place": "title", "issue": "typo", "status": "repaired", "proof": "Fixed typo in lesson.ts:4"}],
            "must_count": 1,
            "response": repaired_resp,
            "response_sha256": tr.sha256_bytes(repaired_resp.encode("utf-8")),
            "step_timestamps": {k: v for k, v in times.items() if k != omitted},
        }
        rec_path.write_text(json.dumps(rec), encoding="utf-8")
        faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
        assert any(f"'{omitted}'" in f for f in faults), f"omitting {omitted} produced {faults}"


def test_case_8c_8d_opening_new_unit_and_reading_a1_entrance_passes(tmp_path: Path) -> None:
    """Defect class (cases 8c, 8d): opening unit 2 (lesson 10) breaks a1/index fingerprint or demands lesson steps on a1/index."""
    dist = _real_a1_lesson(tmp_path, number=10)
    _write_a1_step_proof_files(tmp_path, number=10, unit=2)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=10, recorded_at=times["sound"])
    tr.record_reading(
        "a1/lesson-10",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-10'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    src = tmp_path / "site/src/pages/a1/index.astro"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text("---\n---\n", encoding="utf-8")
    index_html = dist / "a1/index.html"
    # Before lesson 10 opens: unit 2 is a closed <details class="coming">.
    index_html.write_text(
        """<!doctype html><html><body><main>
          <h1>Ukrainian from the beginning</h1>
          <p class="state">Lesson 1 is open. The course is still being written, and the next lessons open as they are finished. Free.</p>
          <ul class="able"><li><b>Name</b><q lang="uk">Як вас звати?</q></li></ul>
          <nav class="rail"><ol>
            <li><a href="#unit-1"><small>Unit 1, 1 of 9 open</small><b>First words</b></a></li>
            <li class="empty"><a href="#unit-2"><small>Unit 2</small><b>Me and other people</b></a></li>
          </ol></nav>
          <details class="coming" id="unit-2">
            <summary>
              <small>Unit 2: 8 lessons, not open yet</small>
              <h3>Me and other people</h3>
              <span>Introduce yourself.</span>
            </summary>
            <p class="wait">These lessons are not open yet.</p>
            <ol class="lessons" aria-label="Lessons of unit 2">
              <li><i>10</i> <span>What is your name?</span></li>
              <li><i>11</i> <span>Where are you from?</span></li>
            </ol>
          </details>
        </main></body></html>""",
        encoding="utf-8",
    )
    fp_closed = tr.extract_page_content("a1/index", root=tmp_path, dist=dist).fingerprint
    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps({"a1/index": fp_closed}, indent=2) + "\n", encoding="utf-8")

    # Case 8c: unit 2 opens as <section class="era"> when lesson 10 opens; a1/index stays valid unchanged.
    index_html.write_text(
        """<!doctype html><html><body><main>
          <h1>Ukrainian from the beginning</h1>
          <p class="state">2 lessons are open. The course is still being written, and the next lessons open as they are finished. Free.</p>
          <ul class="able"><li><b>Name</b><q lang="uk">Як вас звати?</q></li></ul>
          <nav class="rail"><ol>
            <li><a href="#unit-1"><small>Unit 1, 1 of 9 open</small><b>First words</b></a></li>
            <li><a href="#unit-2"><small>Unit 2, 1 of 8 open</small><b>Me and other people</b></a></li>
          </ol></nav>
          <section class="era" id="unit-2">
            <div class="body">
              <p class="years">Unit 2<em>1 of 8 open</em></p>
              <h3>Me and other people</h3>
              <p class="gist">Introduce yourself.</p>
              <ol class="lessons" aria-label="Lessons of unit 2">
                <li><i>10</i> <a href="/a1/lesson-10/" data-lesson="10" data-title="What is your name?">What is your name?</a> <em class="tag">Open</em></li>
                <li><i>11</i> <span>Where are you from?</span> <em>coming</em></li>
              </ol>
            </div>
          </section>
        </main></body></html>""",
        encoding="utf-8",
    )
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 2)

    # Case 8d: entrance a1/index ALSO has a teacher reading record (no lesson steps / no sound time).
    _, idx_faults = tr.record_reading(
        "a1/index",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/index'),
        root=tmp_path,
        dist=dist,
    )
    assert idx_faults == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 2)


def test_case_8f_8g_bio_and_hist_work_without_workflow_file_while_other_kinds_refuse(tmp_path: Path) -> None:
    """Defect class (cases 8f, 8g): corrected or new biography/history page fails while life.json/history.json do not exist, or other workflowless kinds slip past."""
    dist = tmp_path / "site/dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")

    # Case 8f: existing biography in before-check.json gets corrected and receives a teacher reading (no life.json).
    _write_bio(tmp_path, "corrected-bio", published=True, text="Старий текст.")
    old_fp = tr.extract_page_content("bio/corrected-bio", root=tmp_path).fingerprint
    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps({"bio/corrected-bio": old_fp}) + "\n", encoding="utf-8")
    _write_bio(tmp_path, "corrected-bio", published=True, text="Виправлений текст.")
    _, f1 = tr.record_reading(
        "bio/corrected-bio",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'bio/corrected-bio'), verdicts=VALID_VERDICTS, **VALID_ROLES,
        root=tmp_path,
    )
    assert f1 == []

    # Case 8g: brand-new biography AND brand-new history lesson with teacher readings (no life.json / history.json).
    _write_bio(tmp_path, "new-bio", published=True, text="Нова біографія.")
    _write_hist(tmp_path, "new-hist", published=True, text="<p>Нова історія.</p>")
    _, f2 = tr.record_reading(
        "bio/new-bio",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'bio/new-bio'), verdicts=VALID_VERDICTS, **VALID_ROLES,
        root=tmp_path,
    )
    _, f3 = tr.record_reading(
        "hist/new-hist",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'hist/new-hist'), verdicts=VALID_VERDICTS, **VALID_ROLES,
        root=tmp_path,
    )
    assert f2 == [] and f3 == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 3)

    # Another kind without a workflow file (e.g. folk/carols) MUST still be refused even with a reading.
    other = dist / "folk/carols/index.html"
    other.parent.mkdir(parents=True, exist_ok=True)
    other.write_text("<html><body><main><h1>Колядки</h1></main></body></html>", encoding="utf-8")
    tr.record_reading(
        "folk/carols",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'folk/carols'),
        root=tmp_path,
        dist=dist,
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("folk/carols: kind has no workflow file at plans/workflow/folk.json" in f for f in faults)

    # Once plans/workflow/life.json exists, its required workflow steps ARE enforced for bio pages.
    _write_workflow(tmp_path, "life")
    life_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("bio/new-bio: missing required step 'plan'" in f for f in life_faults)


def test_case_8k_renaming_unopened_lesson_on_a1_entrance_needs_only_reading(tmp_path: Path) -> None:
    """Defect class (case 8k): renaming an unopened lesson on a1/index fails even after reading a1/index because lesson steps are demanded."""
    dist = tmp_path / "site/dist"
    target = tr.workflow_path_for_page("a1/lesson-01", tmp_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(tr.workflow_path_for_page("a1/lesson-01").read_bytes())
    _write_a1_index(tmp_path, dist, lesson2_open=False)
    fp_before = tr.extract_page_content("a1/index", root=tmp_path, dist=dist).fingerprint
    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps({"a1/index": fp_before}) + "\n", encoding="utf-8")

    # Rename the unopened lesson title on a1/index.
    idx_path = dist / "a1/index.html"
    idx_path.write_text(
        idx_path.read_text(encoding="utf-8").replace("How are you?", "How are things?"),
        encoding="utf-8",
    )
    # Unread change is still refused (preserves case 5k).
    unread_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("learner text changed on a pre-check public page" in f for f in unread_faults)

    # Reading a1/index settles it without asking for any lesson steps (no sound/plan/edit/etc.).
    _, rfaults = tr.record_reading(
        "a1/index",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/index'),
        root=tmp_path,
        dist=dist,
    )
    assert rfaults == []
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)


def test_case_8l_shared_site_frame_label_change_preserves_page_fingerprint(tmp_path: Path) -> None:
    """Defect class (case 8l): rewording a shared site chrome label invalidates fingerprints of unchanged B1 pages."""
    dist = tmp_path / "site/dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")
    b1_page = dist / "b1/sample-lesson/index.html"
    b1_page.parent.mkdir(parents=True, exist_ok=True)

    def render(next_label: str, companion_text: str, badge: str, lesson_body: str) -> str:
        return f"""<!doctype html><html><body>
        <main id="main-content" class="lu-main">
          <section class="lu-hero"><div class="lu-hero-inner">
            <span class="lu-badge">{badge}</span>
            <h1>Вищий ступінь прикметників</h1>
          </div></section>
          <nav class="lu-breadcrumbs"><a href="/"><span class="lu-i18n" data-i18n="nav.home"><span data-loc="en">Home</span><span data-loc="uk">Головна</span></span></a></nav>
          <article class="lu-page has-sidebar">
            <details class="lu-sidebar" open><summary><span class="lu-i18n" data-i18n="sidebar.lessons"><span data-loc="en">Lessons</span><span data-loc="uk">Уроки</span></span></summary></details>
            <div class="lu-content">
              <section class="lesson-shell">
                <aside class="lesson-companion"><p><span class="lu-i18n" data-i18n="companion.coreBody"><span data-loc="en">{companion_text}</span><span data-loc="uk">Підказка</span></span></p></aside>
                <p>{lesson_body}</p>
                <nav class="lesson-next-prev"><a href="/b1/next/"><span class="lu-i18n" data-i18n="label.next"><span data-loc="en">{next_label}</span><span data-loc="uk">Далі</span></span></a></nav>
              </section>
            </div>
          </article>
        </main></body></html>"""

    b1_page.write_text(render("Next", "Use the lesson tab first.", "B1 · Module 44", "Перший приклад."), encoding="utf-8")
    fp1 = tr.extract_page_content("b1/sample-lesson", root=tmp_path, dist=dist).fingerprint
    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps({"b1/sample-lesson": fp1}) + "\n", encoding="utf-8")

    # Rewording shared frame labels MUST NOT change the page fingerprint or block the B1 page.
    b1_page.write_text(render("Next lesson", "Start with the lesson tab.", "B1 · Unit 44", "Перший приклад."), encoding="utf-8")
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # Editing actual lesson body prose MUST still invalidate the fingerprint.
    b1_page.write_text(render("Next lesson", "Start with the lesson tab.", "B1 · Unit 44", "Змінений приклад."), encoding="utf-8")
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("learner text changed on a pre-check public page" in f for f in faults)


def test_case_1h_picture_address_change_invalidates_fingerprint(tmp_path: Path) -> None:
    """Defect class (case 1h): replacing a picture address in HTML, astro-island props, or bio JSON goes uncaught."""
    dist = tmp_path / "site/dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")

    # 1. HTML <img> src and <source srcset> change on an A1 lesson.
    _write_a1_lesson(
        tmp_path,
        dist,
        number=2,
        extra_main='<figure><picture><source srcset="/_astro/cat-night.AAA.svg"><img src="/_astro/cat-day.AAA.svg" alt="A cat"></picture></figure>',
    )
    fp_img1 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    _write_a1_lesson(
        tmp_path,
        dist,
        number=2,
        extra_main='<figure><picture><source srcset="/_astro/cat-night.AAA.svg"><img src="/_astro/dog-day.BBB.svg" alt="A cat"></picture></figure>',
    )
    fp_img2 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    assert fp_img1 != fp_img2

    # 2. Image URL inside <astro-island props> change.
    props1 = json.dumps({"items": [1, [[0, {"word": [0, "кіт"], "image": [0, "/images/cat.webp"]}]]]})
    props2 = json.dumps({"items": [1, [[0, {"word": [0, "кіт"], "image": [0, "/images/dog.webp"]}]]]})
    p_isl = dist / "a2/pic-lesson/index.html"
    p_isl.parent.mkdir(parents=True, exist_ok=True)
    p_isl.write_text(f"<main><h1>Кіт</h1><astro-island props='{props1}'></astro-island></main>", encoding="utf-8")
    fp_isl1 = tr.extract_page_content("a2/pic-lesson", root=tmp_path, dist=dist).fingerprint
    p_isl.write_text(f"<main><h1>Кіт</h1><astro-island props='{props2}'></astro-island></main>", encoding="utf-8")
    fp_isl2 = tr.extract_page_content("a2/pic-lesson", root=tmp_path, dist=dist).fingerprint
    assert fp_isl1 != fp_isl2

    # 3. Picture filename change in bio entry.json.
    src = _write_bio(tmp_path, "pic-bio", published=True, extra={"pictures": [{"file": "portrait-a", "caption": "Портрет"}]})
    for stem in ("portrait-a", "portrait-b"):
        for suffix in (".webp", "@2x.webp"):
            src.with_name(stem + suffix).write_bytes(b"same picture")
    fp_bio1 = tr.extract_page_content("bio/pic-bio", root=tmp_path).fingerprint
    _write_bio(tmp_path, "pic-bio", published=True, extra={"pictures": [{"file": "portrait-b", "caption": "Портрет"}]})
    fp_bio2 = tr.extract_page_content("bio/pic-bio", root=tmp_path).fingerprint
    assert fp_bio1 != fp_bio2


def test_case_1i_1j_answer_key_bool_order_and_number_change_invalidates_fingerprint(tmp_path: Path) -> None:
    """Defect class (cases 1i, 1j): changing a quiz true/false key, Order correct_order, or syllable number goes uncaught."""
    dist = tmp_path / "site/dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")

    # Case 1i: Quiz correct boolean flipped (І -> А for first vowel of Іван).
    q1 = json.dumps({"questions": [1, [[0, {"question": [0, "First vowel of Іван?"], "options": [1, [[0, {"text": [0, "І"], "correct": [0, True]}], [0, {"text": [0, "А"], "correct": [0, False]}]]]}]]]})
    q2 = json.dumps({"questions": [1, [[0, {"question": [0, "First vowel of Іван?"], "options": [1, [[0, {"text": [0, "І"], "correct": [0, False]}], [0, {"text": [0, "А"], "correct": [0, True]}]]]}]]]})
    _write_a1_lesson(tmp_path, dist, number=2, extra_main=f"<astro-island opts='{{\"name\":\"Quiz\"}}' props='{q1}'></astro-island>")
    fp_q1 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    _write_a1_lesson(tmp_path, dist, number=2, extra_main=f"<astro-island opts='{{\"name\":\"Quiz\"}}' props='{q2}'></astro-island>")
    fp_q2 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    assert fp_q1 != fp_q2

    # Case 1j: Order correct_order array changed.
    o1 = json.dumps({"items": [1, [[0, "А"], [0, "Б"], [0, "В"]]], "correct_order": [1, [[0, 0], [0, 1], [0, 2]]]})
    o2 = json.dumps({"items": [1, [[0, "А"], [0, "Б"], [0, "В"]]], "correct_order": [1, [[0, 2], [0, 1], [0, 0]]]})
    _write_a1_lesson(tmp_path, dist, number=2, extra_main=f"<astro-island opts='{{\"name\":\"Order\"}}' props='{o1}'></astro-island>")
    fp_o1 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    _write_a1_lesson(tmp_path, dist, number=2, extra_main=f"<astro-island opts='{{\"name\":\"Order\"}}' props='{o2}'></astro-island>")
    fp_o2 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    assert fp_o1 != fp_o2

    # CountSyllables numeric answer key changed.
    c1 = json.dumps({"items": [1, [[0, {"word": [0, "ма́ма"], "correct": [0, 2]}]]]})
    c2 = json.dumps({"items": [1, [[0, {"word": [0, "ма́ма"], "correct": [0, 3]}]]]})
    _write_a1_lesson(tmp_path, dist, number=2, extra_main=f"<astro-island opts='{{\"name\":\"CountSyllables\"}}' props='{c1}'></astro-island>")
    fp_c1 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    _write_a1_lesson(tmp_path, dist, number=2, extra_main=f"<astro-island opts='{{\"name\":\"CountSyllables\"}}' props='{c2}'></astro-island>")
    fp_c2 = tr.extract_page_content("a1/lesson-02", root=tmp_path, dist=dist).fingerprint
    assert fp_c1 != fp_c2


def test_case_2e_sound_hash_in_teacher_and_owner_records_blocks_new_lesson_swap(tmp_path: Path) -> None:
    """Defect class (case 2e): swapping a recording in a brand-new lesson after teacher/owner read passes when timestamps stay unchanged."""
    dist = _real_a1_lesson(tmp_path, number=4, legacy_owner_gate=True)
    times = _full_a1_step_timestamps(hour=1, include_owner=True)
    _write_a1_receipt(tmp_path, number=4, recorded_at=times["sound"])
    rec_path, rfaults = tr.record_reading(
        "a1/lesson-04",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-04'), verdicts=VALID_VERDICTS,
        **VALID_ROLES,
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    assert rfaults == []
    own_path, ofaults = tr.record_owner_read(
        "a1/lesson-04",
        approved_by="owner",
        recorded_at=times["owner_read"],
        source=VALID_OWNER_COMMENT_URL,
        root=tmp_path,
        dist=dist,
    )
    assert ofaults == []
    assert "sound_sha256" in json.loads(rec_path.read_text(encoding="utf-8"))
    assert "sound_sha256" in json.loads(own_path.read_text(encoding="utf-8"))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)

    # Swap the sound section hash in receipt.json WITHOUT changing sound_recorded_at (no base receipt on main).
    receipt_file = tmp_path / "plans/a1-course/lessons/lesson-04/receipt.json"
    rdata = json.loads(receipt_file.read_text(encoding="utf-8"))
    rdata["sound"]["/audio/a1/lesson-04/pryvit.mp3"]["sha256"] = "c" * 64
    receipt_file.write_text(json.dumps(rdata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    joined = "\n".join(faults)
    assert "sound section changed since teacher read" in joined
    assert "sound section changed since owner_read" in joined


def test_case_2f_future_timestamps_and_dates_refused(tmp_path: Path) -> None:
    """Defect class (case 2f): future timestamps (e.g. 2099) stay valid forever and let later sound changes slip past."""
    dist = _real_a1_lesson(tmp_path, number=5)
    future_times = {k: v.replace("2026-12-25", "2099-01-01") for k, v in _full_a1_step_timestamps(hour=1).items()}
    _write_a1_receipt(tmp_path, number=5, recorded_at="2099-01-01T06:00:00Z")
    _, rfaults = tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str="2099-01-01",
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'),
        recorded_at=future_times["teacher_read"],
        step_timestamps=future_times,
        root=tmp_path,
        dist=dist,
    )
    assert any("in the future" in f for f in rfaults)
    _, ofaults = tr.record_owner_read(
        "a1/lesson-05",
        approved_by="owner",
        recorded_at="2099-01-01T12:00:00Z",
        source="#14150",
        root=tmp_path,
        dist=dist,
    )
    assert any("in the future" in f for f in ofaults)
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("in the future" in f for f in faults)


def test_case_5e_unexpected_a1_slug_outside_lesson_nn_refused(tmp_path: Path) -> None:
    """Defect class (case 5e): /a1/hello-again/ bypasses lesson-NN sound and owner checks."""
    dist = _real_a1_lesson(tmp_path, number=5)
    # Remove lesson-05 so only the rogue /a1/hello-again/ page is under /a1/.
    (tmp_path / "site/src/data/a1/lessons/lesson-05/lesson.ts").unlink()
    (dist / "a1/lesson-05/index.html").unlink()
    rogue = dist / "a1/hello-again/index.html"
    rogue.parent.mkdir(parents=True, exist_ok=True)
    rogue.write_text("<html><body><main><h1>Привіт знову!</h1></main></body></html>", encoding="utf-8")
    times = _full_a1_step_timestamps(hour=1)
    tr.record_reading(
        "a1/hello-again",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/hello-again'),
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("a1/hello-again" in f and "lesson-NN" in f for f in faults)


def test_case_5f_new_preview_page_outside_existing_exemptions_refused(tmp_path: Path) -> None:
    """Defect class (case 5f): /preview/lesson-07/ bypasses teacher reading because all of preview/ was exempted."""
    dist = tmp_path / "site/dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")
    # Existing preview pages stay exempt.
    for existing in ("preview/a1-clips", "preview/first-lines"):
        hp = dist / existing / "index.html"
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.write_text("<html><body><main><h1>Привіт</h1></main></body></html>", encoding="utf-8")
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 0)

    # Any new preview page with Ukrainian text is caught and refused.
    new_prev = dist / "preview/lesson-07/index.html"
    new_prev.parent.mkdir(parents=True, exist_ok=True)
    new_prev.write_text("<html><body><main><h1>Привіт, світ!</h1></main></body></html>", encoding="utf-8")
    faults, count = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert count == 1
    assert any("preview/lesson-07" in f for f in faults)


def test_case_5h_new_workflow_file_without_owner_decision_refused(tmp_path: Path) -> None:
    """Defect class (case 5h): a new page kind brings its own one-step workflow file without an owner decision."""
    _init_git_repo(tmp_path)
    _write_workflow(tmp_path, "a1")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "base")

    # Add a brand-new workflow file with no owner_decision link: MUST be refused.
    wf_path = _write_workflow(tmp_path, "newkind")
    faults = tr.check_workflows(root=tmp_path, base_ref="main")
    assert any("plans/workflow/newkind.json" in f and "owner_decision" in f for f in faults)

    # With an owner_decision full GitHub comment URL, the new workflow file passes.
    data = json.loads(wf_path.read_text(encoding="utf-8"))
    data["owner_decision"] = VALID_OWNER_COMMENT_URL
    wf_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert tr.check_workflows(root=tmp_path, base_ref="main") == []


def test_known_bad_recording_hash_refused_in_teacher_read_everywhere(tmp_path: Path) -> None:
    """Defect class: a known bad recording (dym.mp3 or kyiv.mp3) renamed into another lesson passes via typed receipt."""
    from scripts.a1_course.check import BAD_RECORDING_HASHES

    assert tr.BAD_RECORDING_HASHES == BAD_RECORDING_HASHES
    bad_sha = next(iter(BAD_RECORDING_HASHES))
    dist = _real_a1_lesson(tmp_path, number=5)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(
        tmp_path,
        number=5,
        recorded_at=times["sound"],
        sound={
            "/audio/a1/lesson-05/renamed.mp3": {
                "text": "дим",
                "sha256": bad_sha,
                "seconds": 0.68,
                "wait": 0.04,
                "loudness": -18.6,
                "edge": -51.4,
                "word": "дим",
                "said": "дим",
                "instead": "дім",
                "by": -3.0,
                "away": 0.1,
                "vowels": [],
                "stress": [],
            }
        },
    )
    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'),
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("known bad recording" in f and "renamed.mp3" in f for f in faults)


def test_bio_hist_a1_page_txt_contains_every_visible_word_and_plan_and_start_flags(tmp_path: Path) -> None:
    """Defect class: bio/hist page.txt drops dl/dt/dd, tables, summaries, word cards, or map labels, duplicates li>p, gives empty bio/hist plan, omits --ukrainian/--parts in start, or mentions pictures when none exist."""
    repo = tmp_path / "repo"
    dist = repo / "site/dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")
    tutor = tmp_path / "tutor.md"
    tutor.write_text("Tutor text\n", encoding="utf-8")

    # 1. History page with <dl>/<dt>/<dd>, <li><p>, and <svg aria-hidden="true"><text>.
    hist_html = dist / "hist/sich-1775/index.html"
    hist_html.parent.mkdir(parents=True, exist_ok=True)
    hist_html.write_text(
        """<!doctype html><html><body><main>
          <h1>Зруйнування Січі</h1>
          <svg aria-hidden="true"><text>ЗАПОРОЖЖЯ</text><text>Дніпро</text></svg>
          <ul><li><p><strong>Казани для каші.</strong></p><p>Унікальна примітка.</p></li></ul>
          <dl class="l-words"><dt>пере́пустка</dt><dd>документ, який дозволяє пройти.</dd></dl>
        </main></body></html>""",
        encoding="utf-8",
    )
    _write_hist(repo, "sich-1775", published=True, text="<p>Битва.</p>")
    hist_scenes = repo / "plans/history-drafts/sich-1775/scenes.md"
    hist_scenes.parent.mkdir(parents=True, exist_ok=True)
    hist_scenes.write_text("# Plan for Sich 1775\nScene 1: Siege.\n", encoding="utf-8")

    hist_out = tmp_path / "pkt-hist"
    tr.prepare_reading("hist/sich-1775", out_dir=hist_out, tutor_path=tutor, root=repo, dist=dist, skip_screenshot=True)
    hist_txt = (hist_out / "page.txt").read_text(encoding="utf-8")
    for expected in ("Зруйнування Січі", "ЗАПОРОЖЖЯ", "Дніпро", "пере́пустка", "документ, який дозволяє пройти"):
        assert expected in hist_txt
    assert hist_txt.count("Казани для каші.") == 1
    assert "Scene 1: Siege." in (hist_out / "plan.md").read_text(encoding="utf-8")
    # Brief without pictures MUST NOT speak of pictures.
    hist_brief = (hist_out / "brief.md").read_text(encoding="utf-8")
    assert "picture" not in hist_brief.lower() and "phone view" not in hist_brief.lower()

    # 2. Biography page with built dist/bio/<slug>.md + HTML map labels, table, summary, word cards.
    bio_html = dist / "bio/petro/index.html"
    bio_html.parent.mkdir(parents=True, exist_ok=True)
    bio_html.write_text(
        """<!doctype html><html><body><main>
          <h1>Петро Калнишевський</h1>
          <svg aria-hidden="true"><text>БІЛЕ МОРЕ</text></svg>
          <details><summary>Роки</summary><table><tr><th>Рік</th><th>Подія</th></tr><tr><td>1754</td><td>Осавул</td></tr></table></details>
        </main></body></html>""",
        encoding="utf-8",
    )
    (dist / "bio/petro.md").write_text("# Петро Калнишевський\n\n## Словник\n- **кошови́й** — ватажок.\n\n## Роки\n- 1754 — Осавул.\n", encoding="utf-8")
    _write_bio(repo, "petro", published=True)
    bio_scenes = repo / "plans/bio-drafts/petro/scenes.md"
    bio_scenes.parent.mkdir(parents=True, exist_ok=True)
    bio_scenes.write_text("# Plan for Petro\nChapter 1: Escape.\n", encoding="utf-8")

    bio_out = tmp_path / "pkt-bio"
    tr.prepare_reading("bio/petro", out_dir=bio_out, tutor_path=tutor, root=repo, dist=dist, skip_screenshot=True)
    bio_txt = (bio_out / "page.txt").read_text(encoding="utf-8")
    for expected in ("Петро Калнишевський", "кошови́й", "ватажок", "Роки", "1754", "Осавул", "БІЛЕ МОРЕ"):
        assert expected in bio_txt
    assert "Chapter 1: Escape." in (bio_out / "plan.md").read_text(encoding="utf-8")

    # 3. `start` passes `--ukrainian` and supports `--parts` to launch section briefs.
    _write_a1_lesson(repo, dist, number=1, extra_main="<section><h2>1. Intro</h2><p>Привіт</p></section><section><h2>2. Next</h2><p>Тато</p></section>")
    starter = tmp_path / "start-task.py"
    starter.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    launched: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        launched.append(cmd)
        return subprocess.CompletedProcess(cmd, 0)

    with patch.object(tr.subprocess, "run", side_effect=fake_run):
        code, manifest = tr.start_reading(
            "a1/lesson-01",
            out_dir=tmp_path / "start-parts",
            tutor_path=tutor,
            starter_path=starter,
            parts=True,
            root=repo,
            dist=dist,
            skip_screenshot=True,
        )
    assert code == 0
    assert manifest["mode"] == "parts"
    assert len(launched) == len(manifest["parts"])
    assert all("--ukrainian" in cmd for cmd in launched)


def test_round5_p3_nested_index_not_entrance_and_resolve_oserror_typed(tmp_path: Path) -> None:
    """Defect class (round-5 P3): nested */index skips lesson steps, or Path.resolve() OSError raises untyped traceback."""
    assert tr._is_entrance_page("a1/index") is True
    assert tr._is_entrance_page("a1/unit-1/index") is False

    with patch.object(Path, "resolve", side_effect=OSError("ELOOP: symlink loop")):
        rel, err = tr._resolve_step_proof_path("plans/a1-course/lessons/{slug}/plan.md", "a1/lesson-01", tmp_path)
    assert rel is None and err is not None and "cannot resolve" in err


def test_every_visible_word_of_built_pages_in_page_txt_for_each_kind(tmp_path: Path) -> None:
    """Defect class: teacher reading packet page.txt silently drops visible words from a built a1, bio, or hist page."""
    import re
    import unicodedata

    from bs4 import BeautifulSoup

    word_re = re.compile(r"[A-Za-zА-Яа-яЄєІіЇїҐґ\u0301]{2,}")

    def norm_words(text: str) -> set[str]:
        nfc = unicodedata.normalize("NFC", text).replace("\u0301", "").lower()
        return set(word_re.findall(nfc))

    def assert_page_covers_all_visible_words(page: str, dist_dir: Path) -> None:
        hp = tr.built_html_path(page, dist_dir)
        assert hp.is_file(), f"missing built page {hp}"
        page_txt = tr._render_readable_page_txt(hp, page=page, dist=dist_dir)
        soup = BeautifulSoup(hp.read_text(encoding="utf-8"), "lxml")
        main = soup.find("main")
        assert main is not None
        for sel in main.select(
            f"script, style, template, {tr.SHARED_FRAME_SELECTORS}, dialog, .bookmark, .only-js, nav"
        ):
            sel.decompose()
        svg_txt = " ".join(tr._extract_svg_map_labels(main))
        for sel in main.select("[aria-hidden=true]"):
            sel.decompose()
        for btn in main.select("astro-island button"):
            btn.decompose()
        visible_html = main.get_text(" ") + " " + svg_txt
        missing = sorted(norm_words(visible_html) - norm_words(page_txt))
        assert missing == [], f"{page}: visible words dropped from page.txt: {missing}"

    # Unconditional fixture coverage for all three kinds (a1, bio, hist).
    fx_dist = tmp_path / "site/dist"
    fx_dist.mkdir(parents=True, exist_ok=True)
    _write_a1_lesson(
        tmp_path,
        fx_dist,
        number=1,
        extra_main=(
            "<section><h2>Practice</h2><p>Read aloud.</p>"
            "<astro-island opts='{\"name\":\"Quiz\"}' props='{\"questions\":[1,[[0,{\"question\":[0,\"Say hello\"],\"options\":[1,[[0,{\"text\":[0,\"Привіт\"],\"correct\":[0,true]}]]]}]]]}'>"
            "<div class=\"_activityHeader_x\">Quiz Check</div><div class=\"_instruction_x\"><strong>Answer from memory.</strong></div>"
            "</astro-island></section>"
        ),
    )
    bio_hp = fx_dist / "bio/sample/index.html"
    bio_hp.parent.mkdir(parents=True, exist_ok=True)
    bio_hp.write_text(
        "<main><h1>Герой</h1><svg aria-hidden=\"true\"><text>ПОЛТАВА</text></svg>"
        "<div class=\"mapcaption\"><small>Межі умовні</small></div>"
        "<details><summary>Основні джерела</summary><table><tr><td>1709</td><td>Подія</td></tr></table></details></main>",
        encoding="utf-8",
    )
    (fx_dist / "bio/sample.md").write_text("# Герой\n\n## Роки\n- 1709 — Подія.\n", encoding="utf-8")
    hist_hp = fx_dist / "hist/sample/index.html"
    hist_hp.parent.mkdir(parents=True, exist_ok=True)
    hist_hp.write_text(
        "<main><h1>Січ</h1><div class=\"start\"><span>18 хв читання</span></div>"
        "<svg aria-hidden=\"true\"><text>ЗАПОРОЖЖЯ</text></svg>"
        "<dl><dt>кошови́й</dt><dd>ватажок</dd></dl></main>",
        encoding="utf-8",
    )
    for fx_page in ("a1/lesson-01", "bio/sample", "hist/sample"):
        assert_page_covers_all_visible_words(fx_page, fx_dist)

    # Also verify real built pages whenever site/dist is present (Frontend CI and local builds).
    real_dist = tr.ROOT / "site/dist"
    if (real_dist / "index.html").is_file():
        for real_page in ("a1/lesson-01", "bio/petro-kalnyshevskyi", "hist/sich-1775"):
            assert_page_covers_all_visible_words(real_page, real_dist)


def test_case_1g_6g_owner_comment_url_and_live_verification(tmp_path: Path) -> None:
    """Defect class (cases 1g, 6g): typing '#1' or retyping a fingerprint without a verified owner GitHub comment passes."""
    dist = _real_a1_lesson(tmp_path, number=4)
    times = _full_a1_step_timestamps(hour=1, include_owner=True)
    _write_a1_receipt(tmp_path, number=4, recorded_at=times["sound"])
    fp = tr.extract_page_content("a1/lesson-04", root=tmp_path, dist=dist).fingerprint

    # Case 6g: bare "#1" or plain issue link without comment anchor is refused.
    for bad_source in ("#1", "#14150", "https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14150"):
        _, ofaults = tr.record_owner_read(
            "a1/lesson-04",
            approved_by="owner",
            recorded_at=times["owner_read"],
            source=bad_source,
            root=tmp_path,
            dist=dist,
        )
        assert any("full GitHub comment URL" in f for f in ofaults), ofaults

    # Full comment URL passes format check.
    _, ofaults = tr.record_owner_read(
        "a1/lesson-04",
        approved_by="owner",
        recorded_at=times["owner_read"],
        source=VALID_OWNER_COMMENT_URL,
        root=tmp_path,
        dist=dist,
    )
    assert ofaults == []

    # With live verification enabled: non-owner GitHub login is refused.
    faults_bot, _ = tr.check_all(
        root=tmp_path,
        dist=dist,
        base_ref=None,
        verify_comments=True,
        comment_fetcher=lambda _url: {
            "author": "some-worker-bot",
            "body": f"Approved a1/lesson-04 {fp}",
        },
    )
    assert any("author" in f and "some-worker-bot" in f for f in faults_bot), faults_bot

    # Case 1g: comment has old fingerprint (word changed & fingerprint retyped in JSON) -> refused.
    faults_fp, _ = tr.check_all(
        root=tmp_path,
        dist=dist,
        base_ref=None,
        verify_comments=True,
        comment_fetcher=lambda _url: {
            "author": "krisztiankoos",
            "body": "Approved a1/lesson-04 sha256-v2-b64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
        },
    )
    assert any("fingerprint" in f and "comment" in f for f in faults_fp), faults_fp

    # Comment missing page name -> refused.
    faults_pg, _ = tr.check_all(
        root=tmp_path,
        dist=dist,
        base_ref=None,
        verify_comments=True,
        comment_fetcher=lambda _url: {
            "author": "krisztiankoos",
            "body": f"Approved {fp}",
        },
    )
    assert any("a1/lesson-04" in f and "comment" in f for f in faults_pg), faults_pg

    # fetch_github_comment refuses a comment from /issues/14150 when the URL claims /issues/1 (no prefix match).
    class _FakeResp:
        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return json.dumps(
                {
                    "issue_url": "https://api.github.com/repos/learn-ukrainian/learn-ukrainian.github.io/issues/14150",
                    "user": {"login": "krisztiankoos"},
                    "body": f"Approved a1/lesson-04 {fp}",
                }
            ).encode("utf-8")

    with patch.object(tr.urllib.request, "urlopen", return_value=_FakeResp()):
        with pytest.raises(RuntimeError, match="does not belong to issues/1"):
            tr.fetch_github_comment(
                "https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/1#issuecomment-800000001"
            )


def test_case_5d_workflow_owner_decision_requires_full_comment_url_and_verified_body(tmp_path: Path) -> None:
    """Defect class (case 5d): removing lesson 4 from owner_read or adding a workflow with bare '#14150' passes."""
    _init_git_repo(tmp_path)
    _copy_a1_workflow(tmp_path, legacy_owner_gate=True)
    wf_path = tr.workflow_path_for_page("a1/lesson-01", tmp_path)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "base")

    # Remove lesson 4 from owner_read.applies_to.lessons with bare "#14150" -> refused.
    data = json.loads(wf_path.read_text(encoding="utf-8"))
    for step in data["steps"]:
        if step["id"] == "owner_read":
            step["applies_to"]["lessons"] = [1, 2, 3, 10, 27, 56, 84, 108]
    data["removed_steps"] = [{"id": "owner_read", "owner_decision": "#14150"}]
    wf_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    faults_bare = tr.check_workflows(root=tmp_path, base_ref="main")
    assert any("owner_read" in f and "owner_decision" in f for f in faults_bare), faults_bare

    # With full comment URL, live verification still refuses if comment author is wrong or omits workflow/step.
    data["removed_steps"] = [{"id": "owner_read", "owner_decision": VALID_OWNER_COMMENT_URL}]
    wf_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    faults_bad_comment = tr.check_workflows(
        root=tmp_path,
        base_ref="main",
        verify_comments=True,
        comment_fetcher=lambda _url: {"author": "krisztiankoos", "body": "Unrelated comment."},
    )
    assert any("owner_read" in f and "comment" in f for f in faults_bad_comment), faults_bad_comment

    # Valid owner comment referencing a1 workflow and owner_read passes.
    faults_ok = tr.check_workflows(
        root=tmp_path,
        base_ref="main",
        verify_comments=True,
        comment_fetcher=lambda _url: {
            "author": "krisztiankoos",
            "body": "Approved for plans/workflow/a1.json: adjust owner_read applies_to.",
        },
    )
    assert faults_ok == []

    # Agent-attributed comment mentioning a1.json and owner_read under owner login is refused.
    faults_agent_wf = tr.check_workflows(
        root=tmp_path,
        base_ref="main",
        verify_comments=True,
        comment_fetcher=lambda _url: {
            "author": "krisztiankoos",
            "body": "Gemini Neon (High) via AGY / CI infrastructure failure touching plans/workflow/a1.json owner_read.",
        },
    )
    assert any("agent" in f.lower() for f in faults_agent_wf), faults_agent_wf


def test_case_3a_hand_typed_sound_receipt_without_verified_run_refused(tmp_path: Path) -> None:
    """Defect class (case 3a): a hand-typed receipt.json without --receipts main-server run provenance passes."""
    dist = _real_a1_lesson(tmp_path, number=5)
    times = _full_a1_step_timestamps(hour=1)
    # Write a hand-typed receipt lacking sound_check_run.
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])
    receipt_file = tmp_path / "plans/a1-course/lessons/lesson-05/receipt.json"
    rdata = json.loads(receipt_file.read_text(encoding="utf-8"))
    rdata.pop("sound_check_run", None)
    receipt_file.write_text(json.dumps(rdata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'),
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("sound_check_run" in f for f in faults), faults


def test_case_3c_3f_writer_editor_reviewer_separation_and_copied_notes_refused(tmp_path: Path) -> None:
    """Defect class (cases 3c, 3f): reviewer equals writer/editor, Neon named as writer/editor in notes, or lesson-01 plan/notes copied."""
    dist = _real_a1_lesson(tmp_path, number=5)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])

    # Case 3f: reviewer matches writer or editor -> refused.
    _, self_rev_faults = tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        writer="claude-opus-5-6",
        editor="gpt-6.3-astra",
        reviewer="claude-opus-5-6",
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    assert any("reviewer" in f and "writer" in f for f in self_rev_faults), self_rev_faults

    # Case 3f: edit-notes.md names Neon as writer/editor while Neon is teacher reader -> refused.
    (tmp_path / "plans/a1-course/lessons/lesson-05/edit-notes.md").write_text(
        "# Lesson 5 edit notes\nWriter: Gemini Neon\nEditor: Gemini Neon\n",
        encoding="utf-8",
    )
    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        writer="claude-opus-5-6",
        editor="gpt-6.3-astra",
        reviewer="gpt-6.2-sol",
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    faults_3f, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("edit-notes.md" in f and "writer" in f.lower() for f in faults_3f), faults_3f

    # Case 3c: lesson-05 plan.md and edit-notes.md copied verbatim from lesson-01 -> refused.
    l1_dir = tmp_path / "plans/a1-course/lessons/lesson-01"
    l1_dir.mkdir(parents=True, exist_ok=True)
    shared_plan = "# Lesson 1 plan\nExact copied plan body.\n"
    shared_notes = "# Lesson 1 edit notes\nWriter: claude-opus-5-6\nEditor: gpt-6.3-astra\n"
    (l1_dir / "plan.md").write_text(shared_plan, encoding="utf-8")
    (l1_dir / "edit-notes.md").write_text(shared_notes, encoding="utf-8")
    (tmp_path / "plans/a1-course/lessons/lesson-05/plan.md").write_text(shared_plan, encoding="utf-8")
    (tmp_path / "plans/a1-course/lessons/lesson-05/edit-notes.md").write_text(shared_notes, encoding="utf-8")
    faults_3c, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("plan.md" in f and "copy" in f for f in faults_3c), faults_3c
    assert any("edit-notes.md" in f and "copy" in f for f in faults_3c), faults_3c


def test_case_4c_4d_4e_response_hash_must_count_and_concrete_proofs(tmp_path: Path) -> None:
    """Defect class (cases 4c, 4d, 4e): vacuous 'not needed' decline proof, 'repaired' without proof or page change, or omitted MUST points pass."""
    dist = _real_a1_lesson(tmp_path, number=5)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])
    current_fp = tr.extract_page_content("a1/lesson-05", root=tmp_path, dist=dist).fingerprint

    # Case 4c: vacuous decline proof "not needed" is refused.
    _, faults_4c = tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[{"place": "§2", "issue": "Stress error", "status": "declined", "proof": "not needed"}],
        response=_answer(tmp_path, 'a1/lesson-05', [{'place': '§2', 'issue': 'Stress error', 'quote': 'Original sentence.'}]), verdicts=VALID_VERDICTS,
        writer="claude-opus-5-6",
        editor="gpt-6.3-astra",
        reviewer="gpt-6.2-sol",
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    assert any("declined" in f and "proof" in f for f in faults_4c), faults_4c

    # Case 4d: "repaired" without concrete proof OR with unchanged before_fingerprint == current_fp -> refused.
    _, faults_4d = tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[{"place": "§2", "issue": "Typo", "status": "repaired"}],
        before_fingerprint=current_fp,
        response=_answer(tmp_path, 'a1/lesson-05', [{'place': '§2', 'issue': 'Typo', 'quote': 'Original sentence.'}], fingerprint=current_fp) + "\n" + _answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        writer="claude-opus-5-6",
        editor="gpt-6.3-astra",
        reviewer="gpt-6.2-sol",
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    joined_4d = "\n".join(faults_4d)
    assert "repaired" in joined_4d and "proof" in joined_4d, faults_4d
    assert "before_fingerprint" in joined_4d, faults_4d

    # Case 4e: must_count != len(must) (dropped point) -> refused.
    _, faults_4e = tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        must_count=3,
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        writer="claude-opus-5-6",
        editor="gpt-6.3-astra",
        reviewer="gpt-6.2-sol",
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    assert any("must_count" in f for f in faults_4e), faults_4e


def test_case_6f_open_question_in_edit_notes_requires_owner_read_and_ci_runs_check_conditions(tmp_path: Path) -> None:
    """Defect class (case 6f): open question only in edit-notes.md slips past without owner_read, and CI never runs check-conditions."""
    dist = _real_a1_lesson(tmp_path, number=5)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])
    (tmp_path / "plans/a1-course/lessons/lesson-05/edit-notes.md").write_text(
        "# Lesson 5 edit notes\nWriter: claude-opus-5-6\nEditor: gpt-6.3-astra\n\n"
        "- [ ] Open question for the owner: should we keep this example?\n",
        encoding="utf-8",
    )
    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        writer="claude-opus-5-6",
        editor="gpt-6.3-astra",
        reviewer="gpt-6.2-sol",
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("missing owner_read record" in f for f in faults), faults

    # CI workflow must wire check-conditions and --verify-github-comments.
    ci_text = (tr.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "scripts.review.teacher_read check-conditions" in ci_text
    assert "--verify-github-comments" in ci_text


def test_pr_b_p3_native_audio_element_and_hist_labels(tmp_path: Path) -> None:
    """Defect class (PR B P3 F1 & F3): native <audio src> bypasses bad-recording check; hist div.era and strong.l-label drop from page.txt."""
    dist = tmp_path / "site/dist"
    dist.mkdir(parents=True, exist_ok=True)
    (dist / "index.html").write_text("<html><body>home</body></html>", encoding="utf-8")
    audio_file = dist / "audio/x/bad.mp3"
    audio_file.parent.mkdir(parents=True, exist_ok=True)
    audio_file.write_bytes(b"audio-bytes")
    hp = dist / "hist/trypillia/index.html"
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(
        '<main><div class="era">Давня доба</div><h1>Трипілля</h1>'
        '<figure><strong class="l-label">Глечик</strong><figcaption>Опис</figcaption></figure>'
        '<audio controls src="/audio/x/bad.mp3"></audio></main>',
        encoding="utf-8",
    )
    content = tr.extract_page_content("hist/trypillia", root=tmp_path, dist=dist)
    assert any(addr == "/audio/x/bad.mp3" for addr, _ in content.recordings)
    page_txt = tr._render_readable_page_txt(hp, page="hist/trypillia", dist=dist)
    assert "Давня доба" in page_txt
    assert "Глечик" in page_txt


def test_round1_f1_owner_comment_refuses_agent_attributed_body_and_github_app(tmp_path: Path) -> None:
    """Defect class (PR C F1): agent-attributed comment or GitHub App comment under shared owner login passes as owner approval."""
    fp = "sha256-v2-b64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    # Agent-attributed comment posted under the shared owner GitHub login must be refused.
    faults_agent_body = tr._verify_github_comment_proof(
        VALID_OWNER_COMMENT_URL,
        required_exact=["a1/lesson-04", fp],
        required_ci=[],
        allowed_logins=frozenset({"krisztiankoos"}),
        label="a1/lesson-04: owner_read",
        comment_fetcher=lambda _url: {
            "author": "krisztiankoos",
            "body": f"Posted by Gemini 4 Neon (AGY harness). Approved: a1/lesson-04 {fp}",
            "performed_via_github_app": False,
        },
    )
    assert any("agent" in f.lower() for f in faults_agent_body), faults_agent_body

    # Negative wording ("Not approved yet" or curly-apostrophe "don’t approve") under owner login must be refused.
    for neg_body in (
        f"Not approved yet: a1/lesson-04 {fp}",
        f"I don\u2019t approve a1/lesson-04 {fp}",
    ):
        faults_negated = tr._verify_github_comment_proof(
            VALID_OWNER_COMMENT_URL,
            required_exact=["a1/lesson-04", fp],
            required_ci=[],
            allowed_logins=frozenset({"krisztiankoos"}),
            label="a1/lesson-04: owner_read",
            comment_fetcher=lambda _url, body=neg_body: {
                "author": "krisztiankoos",
                "body": body,
                "performed_via_github_app": False,
            },
        )
        assert any("approval" in f.lower() for f in faults_negated), (neg_body, faults_negated)

    # Comment performed via a GitHub App must be refused.
    faults_app = tr._verify_github_comment_proof(
        VALID_OWNER_COMMENT_URL,
        required_exact=["a1/lesson-04", fp],
        required_ci=[],
        allowed_logins=frozenset({"krisztiankoos"}),
        label="a1/lesson-04: owner_read",
        comment_fetcher=lambda _url: {
            "author": "krisztiankoos",
            "body": f"Approved: a1/lesson-04 {fp}",
            "performed_via_github_app": True,
        },
    )
    assert any("github app" in f.lower() for f in faults_app), faults_app

    # Genuine human owner approval line containing page and fingerprint passes.
    faults_ok = tr._verify_github_comment_proof(
        VALID_OWNER_COMMENT_URL,
        required_exact=["a1/lesson-04", fp],
        required_ci=[],
        allowed_logins=frozenset({"krisztiankoos"}),
        label="a1/lesson-04: owner_read",
        comment_fetcher=lambda _url: {
            "author": "krisztiankoos",
            "body": f"Approved: a1/lesson-04 {fp}",
            "performed_via_github_app": False,
        },
    )
    assert faults_ok == []


def test_round1_f2_check_open_conditions_handles_cf_verdict_history_and_negations() -> None:
    """Defect class (PR C F2): recorded cf-verdict history or negated 'zero open items' permanently blocks approved curriculum PRs."""
    # PR 14515 shape: APPROVED cf-verdict mentioning "zero open items".
    pr_14515 = {
        "title": "Curriculum fix",
        "body": "Done",
        "headRefOid": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "reviewThreads": [],
        "reviews": [],
        "comments": [
            {
                "body": (
                    "### Cross-family review\n"
                    "head: aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n"
                    "VERDICT: APPROVED\n"
                    "Verified matching source-check records with zero open items.\n"
                    "<!-- cf-verdict v1 sha=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa verdict=APPROVED -->"
                )
            }
        ],
    }
    assert tr.check_open_conditions(pr_data=pr_14515, label="#14515") == []

    # PR 14446 shape: APPROVED cf-verdict carrying a pre-existing P3 note.
    pr_14446 = {
        "title": "Curriculum fix",
        "body": "Done",
        "headRefOid": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
        "reviewThreads": [],
        "reviews": [],
        "comments": [
            {
                "body": (
                    "### Cross-family review\n"
                    "head: bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb\n"
                    "VERDICT: APPROVED\n"
                    "F3 remains open as a pre-existing P3 note owned by claude-cto.\n"
                    "<!-- cf-verdict v1 sha=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb verdict=APPROVED -->"
                )
            }
        ],
    }
    assert tr.check_open_conditions(pr_data=pr_14446, label="#14446") == []

    # PR 14432 / 14576 shape: round-1 CHANGES_REQUESTED on old head superseded by APPROVED on current head.
    pr_14432 = {
        "title": "Multi-round curriculum PR",
        "body": "Done",
        "headRefOid": "cccccccccccccccccccccccccccccccccccccccc",
        "reviewThreads": [],
        "reviews": [],
        "comments": [
            {
                "body": (
                    "### Cross-family review\n"
                    "head: 1111111111111111111111111111111111111111\n"
                    "VERDICT: CHANGES_REQUESTED\n"
                    "F1 still open on old head.\n"
                    "<!-- cf-verdict v1 sha=1111111111111111111111111111111111111111 verdict=CHANGES_REQUESTED -->"
                )
            },
            {
                "body": (
                    "### Cross-family review\n"
                    "head: cccccccccccccccccccccccccccccccccccccccc\n"
                    "VERDICT: APPROVED\n"
                    "<!-- cf-verdict v1 sha=cccccccccccccccccccccccccccccccccccccccc verdict=APPROVED -->"
                )
            },
        ],
    }
    assert tr.check_open_conditions(pr_data=pr_14432, label="#14432") == []

    # Non-verdict comment with negated phrase "no remaining open items" passes,
    # while a negated phrase beside a real open point on the same line still fails (R2-3).
    pr_negated = {
        "title": "Clean",
        "body": "Done",
        "headRefOid": "dddddddddddddddddddddddddddddddddddddddd",
        "reviewThreads": [],
        "reviews": [],
        "comments": [{"body": "Checked everything: zero open items and no remaining open points."}],
    }
    assert tr.check_open_conditions(pr_data=pr_negated, label="#neg") == []
    pr_mixed = {
        "title": "Mixed",
        "body": "Done",
        "headRefOid": "dddddddddddddddddddddddddddddddddddddddd",
        "reviewThreads": [],
        "reviews": [],
        "comments": [{"body": "zero open items, but F2 is still open"}],
    }
    faults_mixed = tr.check_open_conditions(pr_data=pr_mixed, label="#mixed")
    assert any("still open" in f for f in faults_mixed), faults_mixed

    # Active CHANGES_REQUESTED on the CURRENT head still fails.
    pr_active_cr = {
        "title": "Blocked",
        "body": "Done",
        "headRefOid": "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
        "reviewThreads": [],
        "reviews": [],
        "comments": [
            {
                "body": (
                    "### Cross-family review\n"
                    "head: eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee\n"
                    "VERDICT: CHANGES_REQUESTED\n"
                    "<!-- cf-verdict v1 sha=eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee verdict=CHANGES_REQUESTED -->"
                )
            }
        ],
    }
    faults_cr = tr.check_open_conditions(pr_data=pr_active_cr, label="#cr")
    assert any("CHANGES_REQUESTED" in f for f in faults_cr), faults_cr


def test_round1_f5_inline_discussion_r_comment_url_accepted_without_hyphen() -> None:
    """Defect class (PR C F5): real GitHub inline review comment URLs (#discussion_r<ID> without hyphen) are refused."""
    real_url = "https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14603#discussion_r2345678901"
    bad_hyphen_url = "https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14603#discussion_r-2345678901"
    parsed = tr._parse_github_comment_url(real_url)
    assert parsed == (
        "learn-ukrainian",
        "learn-ukrainian.github.io",
        "pull",
        "14603",
        "discussion_r",
        "2345678901",
    )
    assert tr._parse_github_comment_url(bad_hyphen_url) is None

    class _FakeInlineResp:
        def __enter__(self) -> _FakeInlineResp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return json.dumps(
                {
                    "pull_request_url": "https://api.github.com/repos/learn-ukrainian/learn-ukrainian.github.io/pulls/14603",
                    "user": {"login": "krisztiankoos"},
                    "body": "Approved: a1/lesson-04 sha256-v2-b64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
                    "performed_via_github_app": None,
                }
            ).encode("utf-8")

    with patch.object(tr.urllib.request, "urlopen", return_value=_FakeInlineResp()) as mock_open:
        got = tr.fetch_github_comment(real_url)
    req_url = mock_open.call_args.args[0].full_url
    assert req_url.endswith("/pulls/comments/2345678901")
    assert got["author"] == "krisztiankoos"
    assert got["performed_via_github_app"] is False


def test_round1_f8_placeholder_proofs_and_header_edited_copies_refused(tmp_path: Path) -> None:
    """Defect class (PR C F8): placeholder phrases/hex-looking English words ('defaced') and header-tweaked copied notes pass."""
    for bad in ("no change needed here", "works as intended, fine", "defaced"):
        assert tr._validate_concrete_proof(bad) is not None, f"expected refusal for {bad!r}"
    # Real commit hash containing at least one digit still passes.
    assert tr._validate_concrete_proof("0f24db7b1bd3") is None

    # Copied plan.md with only '# Lesson 1' edited to '# Lesson 5' must still be caught as a copy.
    dist = _real_a1_lesson(tmp_path, number=5)
    times = _full_a1_step_timestamps(hour=1)
    _write_a1_receipt(tmp_path, number=5, recorded_at=times["sound"])
    l1_dir = tmp_path / "plans/a1-course/lessons/lesson-01"
    l1_dir.mkdir(parents=True, exist_ok=True)
    body = "Shared copied body text across lessons.\nGoal: letters.\n"
    (l1_dir / "plan.md").write_text(f"# Lesson 1 plan\n{body}", encoding="utf-8")
    (tmp_path / "plans/a1-course/lessons/lesson-05/plan.md").write_text(f"# Lesson 5 plan\n{body}", encoding="utf-8")
    tr.record_reading(
        "a1/lesson-05",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, 'a1/lesson-05'), verdicts=VALID_VERDICTS,
        writer="claude-opus-5-6",
        editor="gpt-6.3-astra",
        reviewer="gpt-6.2-sol",
        recorded_at=times["teacher_read"],
        step_timestamps=times,
        root=tmp_path,
        dist=dist,
    )
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("plan.md" in f and "copy" in f for f in faults), faults


def _write_a2_dist_page(dist: Path, slug: str, heading: str, body: str, *, level: str = "a2") -> Path:
    page_file = dist / level / slug / "index.html"
    page_file.parent.mkdir(parents=True, exist_ok=True)
    page_file.write_text(
        f"<!doctype html><html><body><main><h1>{heading}</h1><p>{body}</p></main></body></html>\n",
        encoding="utf-8",
    )
    return page_file


def _write_a2_mdx(root: Path, slug: str, title: str, *, draft: bool | None = None, level: str = "a2") -> Path:
    mdx_file = root / "site/src/content/docs" / level / f"{slug}.mdx"
    mdx_file.parent.mkdir(parents=True, exist_ok=True)
    draft_line = f"draft: {'true' if draft else 'false'}\n" if draft is not None else ""
    mdx_file.write_text(
        f"---\ntitle: {title}\n{draft_line}---\n\nУрок {title}.\n",
        encoding="utf-8",
    )
    return mdx_file


@pytest.mark.parametrize("level", ["a2", "b1", "b2"])
def test_existing_public_old_course_correction_passes_without_workflow_and_persists_after_graduation(
    level: str, tmp_path: Path,
) -> None:
    """Defect class: correcting an already-public A2, B1 or B2 page fails for its missing workflow file before or after graduation."""
    page = f"{level}/aspect-mastery"
    _init_git_repo(tmp_path)
    dist = tmp_path / "site/dist"
    _write_a2_mdx(tmp_path, "aspect-mastery", "Вид дієслова", level=level)
    _write_a2_dist_page(dist, "aspect-mastery", "Вид дієслова", "Старий текст вправи.", level=level)
    old_fp = tr.extract_page_content(page, root=tmp_path, dist=dist).fingerprint

    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(json.dumps({page: old_fp}, indent=2) + "\n", encoding="utf-8")
    _git(tmp_path, "add", "plans/teacher-reads/before-check.json", f"site/src/content/docs/{page}.mdx")
    _git(tmp_path, "commit", "-m", "base with pre-check page")

    # Correct the page and record a valid Gemini Neon teacher reading (removes it from before-check.json).
    _write_a2_dist_page(dist, "aspect-mastery", "Вид дієслова", "Виправлений текст вправи.", level=level)
    reading, rfaults = tr.record_reading(
        page,
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, page),
        root=tmp_path,
        dist=dist,
    )
    assert rfaults == []
    assert page not in json.loads(wpath.read_text(encoding="utf-8"))
    assert any("writer" in f for f in tr.check_all(root=tmp_path, dist=dist, base_ref="main")[0])
    reading.write_text(json.dumps(json.loads(reading.read_text()) | {"writer": VALID_ROLES["writer"]}))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref="main") == ([], 1)

    # After landing on main (no longer in before-check.json, now tracked in plans/teacher-reads/<level>/
    # alongside its published MDX source), unchanged checks and subsequent corrections stay accepted.
    _git(tmp_path, "add", "plans/teacher-reads")
    _git(tmp_path, "commit", "-m", "graduate page to teacher-read record")
    assert tr.check_all(root=tmp_path, dist=dist, base_ref="main") == ([], 1)

    _write_a2_dist_page(dist, "aspect-mastery", "Вид дієслова", "Друге виправлення вправи.", level=level)
    _, rfaults2 = tr.record_reading(
        page,
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, page),
        root=tmp_path,
        dist=dist,
    )
    assert rfaults2 == []
    assert any("writer" in f for f in tr.check_all(root=tmp_path, dist=dist, base_ref="main")[0])
    without_writer = reading.read_text()
    reading.write_text(json.dumps(json.loads(without_writer) | {"writer": VALID_ROLES["writer"]}))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref="main") == ([], 1)

    # Once plans/workflow/<level>.json exists, it takes over normally for the page itself.
    _write_workflow(tmp_path, level)
    reading.write_text(without_writer)
    wf_faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any(f"{page}:" in f and "missing 'writer'" in f for f in wf_faults), wf_faults


@pytest.mark.parametrize("level", ["b1", "b2"])
def test_new_b_page_with_a_reading_stays_refused_without_workflow(level: str, tmp_path: Path) -> None:
    """Defect class: the exception for old public B1 and B2 pages lets a brand-new page skip the missing workflow."""
    _init_git_repo(tmp_path)
    dist, page = tmp_path / "site/dist", f"{level}/brand-new"
    tr.waiting_path(tmp_path).parent.mkdir(parents=True, exist_ok=True)
    tr.waiting_path(tmp_path).write_text("{}\n", encoding="utf-8")
    _git(tmp_path, "add", "plans/teacher-reads/before-check.json")
    _git(tmp_path, "commit", "-m", "base without the page")
    _write_a2_mdx(tmp_path, "brand-new", "Новий урок", level=level)
    _write_a2_dist_page(dist, "brand-new", "Новий урок", "Новий текст уроку.", level=level)
    _, rfaults = tr.record_reading(
        page,
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, page),
        writer=VALID_ROLES["writer"],
        root=tmp_path,
        dist=dist,
    )
    assert rfaults == []
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert f"{page}: kind has no workflow file at plans/workflow/{level}.json" in faults


def test_new_a2_page_and_other_kinds_stay_refused_without_workflow(tmp_path: Path) -> None:
    """Defect class: a brand-new A2 page, an unread A2 correction, an unbaselined A2 page, or a pre-check page outside the old A2, B1 and B2 course bypasses missing workflow."""
    _init_git_repo(tmp_path)
    dist = tmp_path / "site/dist"
    _write_a2_dist_page(dist, "existing-a2", "Існуючий урок", "Початковий текст.")
    folk_file = dist / "folk/existing-folk/index.html"
    folk_file.parent.mkdir(parents=True, exist_ok=True)
    folk_file.write_text(
        "<!doctype html><html><body><main><h1>Фольклор</h1><p>Старий текст.</p></main></body></html>\n",
        encoding="utf-8",
    )
    fp_a2 = tr.extract_page_content("a2/existing-a2", root=tmp_path, dist=dist).fingerprint
    fp_folk = tr.extract_page_content("folk/existing-folk", root=tmp_path, dist=dist).fingerprint

    wpath = tr.waiting_path(tmp_path)
    wpath.parent.mkdir(parents=True, exist_ok=True)
    wpath.write_text(
        json.dumps({"a2/existing-a2": fp_a2, "folk/existing-folk": fp_folk}, indent=2) + "\n",
        encoding="utf-8",
    )
    _git(tmp_path, "add", "plans/teacher-reads/before-check.json")
    _git(tmp_path, "commit", "-m", "base")

    # 1. Brand-new A2 page MUST stay refused even with a valid Neon teacher reading.
    _write_a2_dist_page(dist, "brand-new", "Новий урок", "Новий текст уроку.")
    _, new_rfaults = tr.record_reading(
        "a2/brand-new",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, "a2/brand-new"),
        root=tmp_path,
        dist=dist,
    )
    assert new_rfaults == []
    faults_new, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any(
        "a2/brand-new: kind has no workflow file at plans/workflow/a2.json" in f for f in faults_new
    ), faults_new
    tr.record_path("a2/brand-new", tmp_path).unlink()
    (dist / "a2/brand-new/index.html").unlink()
    (dist / "a2/brand-new").rmdir()

    # 2. A corrected page of any other kind MUST still be refused, even with a reading.
    folk_file.write_text(
        "<!doctype html><html><body><main><h1>Фольклор</h1><p>Новий текст.</p></main></body></html>\n",
        encoding="utf-8",
    )
    tr.record_reading(
        "folk/existing-folk",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, "folk/existing-folk"),
        root=tmp_path,
        dist=dist,
    )
    faults_folk, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any(
        "folk/existing-folk: kind has no workflow file at plans/workflow/folk.json" in f for f in faults_folk
    ), faults_folk
    tr.record_path("folk/existing-folk", tmp_path).unlink()
    folk_file.write_text(
        "<!doctype html><html><body><main><h1>Фольклор</h1><p>Старий текст.</p></main></body></html>\n",
        encoding="utf-8",
    )
    wpath.write_text(
        json.dumps({"a2/existing-a2": fp_a2, "folk/existing-folk": fp_folk}, indent=2) + "\n",
        encoding="utf-8",
    )

    # 3. Existing A2 page edited and dropped from before-check.json WITHOUT a reading stays refused.
    _write_a2_dist_page(dist, "existing-a2", "Існуючий урок", "Оновлений текст.")
    wpath.write_text(json.dumps({"folk/existing-folk": fp_folk}, indent=2) + "\n", encoding="utf-8")
    faults_unread, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any("a2/existing-a2: public page has no teacher-read record" in f for f in faults_unread), (
        faults_unread
    )

    # 4. Without a git base_ref, an A2 page with no workflow file fails closed.
    tr.record_reading(
        "a2/existing-a2",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, "a2/existing-a2"),
        root=tmp_path,
        dist=dist,
    )
    faults_nobase, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any(
        "a2/existing-a2: kind has no workflow file at plans/workflow/a2.json" in f
        for f in faults_nobase
    ), faults_nobase

    # 5. Two-PR bypass: a reading record landed on main WITHOUT a published MDX source must NOT
    # exempt a brand-new A2 page added in a later PR.
    _write_a2_dist_page(dist, "record-first", "Спочатку запис", "Текст нового уроку.")
    tr.record_reading(
        "a2/record-first",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, "a2/record-first"),
        root=tmp_path,
        dist=dist,
    )
    _git(tmp_path, "add", "plans/teacher-reads/a2/record-first.json")
    _git(tmp_path, "commit", "-m", "land orphan a2 record before page exists")
    faults_orphan, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any(
        "a2/record-first: kind has no workflow file at plans/workflow/a2.json" in f
        for f in faults_orphan
    ), faults_orphan

    # 6. Draft-MDX bypass: a reading record + draft: true MDX landed on main must NOT exempt a new page.
    _write_a2_mdx(tmp_path, "draft-first", "Чернетка", draft=True)
    _write_a2_dist_page(dist, "draft-first", "Чернетка", "Текст чернетки.")
    tr.record_reading(
        "a2/draft-first",
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(tmp_path, "a2/draft-first"),
        root=tmp_path,
        dist=dist,
    )
    _git(
        tmp_path,
        "add",
        "plans/teacher-reads/a2/draft-first.json",
        "site/src/content/docs/a2/draft-first.mdx",
    )
    _git(tmp_path, "commit", "-m", "land draft a2 page with record")
    faults_draft, _ = tr.check_all(root=tmp_path, dist=dist, base_ref="main")
    assert any(
        "a2/draft-first: kind has no workflow file at plans/workflow/a2.json" in f
        for f in faults_draft
    ), faults_draft


@pytest.mark.parametrize("word", ["Refs", "Closes", "Fixed:", "Resolve", "References"])
def test_case_4_30_4_31_every_linked_ticket_is_checked(word: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """An unchecked box on the second ticket cannot disappear behind a clean first one."""
    pr = tmp_path / "pr.json"
    pr.write_text(json.dumps({"body": f"Refs #9\n{word} #12", "comments": [], "reviewThreads": [], "files": []}))
    tickets = {9: "", 12: "- [ ] Listen again"}
    monkeypatch.setattr(tr, "fetch_ticket", lambda n: {"body": tickets[n], "comments": []}, raising=False)
    args = ["check-conditions", "--pr-json", str(pr), "--linked-issues"]
    assert tr.main(args) == 1
    tickets[12] = "- [x] Listened"
    assert tr.main(args) == 0
    pr.write_text(json.dumps({"body": "`Refs #9` <!-- Fixes #12 -->", "comments": [], "reviewThreads": []}))
    assert tr.main(args) == 1


@pytest.mark.parametrize("where", ["issue_data", "pr_data"])
def test_case_4_29_open_must_in_comment_blocks_publication(where: str) -> None:
    item = {"reviewThreads": [], "comments": [{"body": "MUST: check the second answer"}]}
    assert tr.check_open_conditions(**{where: item})
    item["comments"] = [{"body": "No open MUSTs."}]
    assert not tr.check_open_conditions(**{where: item})


@pytest.mark.parametrize("same_time", [True, False], ids=["4-21", "4-22"])
def test_case_4_21_4_22_typed_times_do_not_prove_reviews(tmp_path: Path, same_time: bool) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    path = _settle_lesson(tmp_path, 5, 11)
    record = json.loads(path.read_text())
    record.pop("verdicts", None)
    if same_time:
        record["step_timestamps"] = dict.fromkeys(record["step_timestamps"], "2026-12-25T05:00:00Z")
    path.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    for step in ("ukrainian_check", "final_read"):
        assert any(step in f and "verdict" in f for f in faults), faults


@pytest.mark.parametrize("page", ["bio/test-person", "hist/test-event"])
@pytest.mark.parametrize("answer", [None, "", "   \n"], ids=["L-g", "4-23", "blank"])
def test_case_L_g_4_23_every_page_needs_a_nonempty_answer(tmp_path: Path, page: str, answer: str | None) -> None:
    (_write_bio if page.startswith("bio") else _write_hist)(tmp_path)
    path, _ = tr.record_reading(page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA,
                                date_str=VALID_DATE, could_count=0, must=[], root=tmp_path)
    data = json.loads(path.read_text())
    if answer is not None:
        data["response_sha256"] = tr.sha256_bytes(answer.encode())
        if answer:
            data["response"] = answer
    path.write_text(json.dumps(data))
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=None)
    assert any("non-empty" in f and "response" in f for f in faults), faults


def test_case_4_22_live_verdict_must_approve_the_right_step_page_and_time(tmp_path: Path) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    path = _settle_lesson(tmp_path, 5, 11)
    data = json.loads(path.read_text())
    comments = {
        url: {"body": _verdict(step, data),
              "created_at": data["step_timestamps"][step]}
        for step, url in data["verdicts"].items()
    }


    def check() -> list[str]:
        return tr.check_all(root=tmp_path, dist=dist, base_ref=None, verify_comments=True,
                            comment_fetcher=comments.__getitem__)[0]

    assert check() == []
    for step, url in data["verdicts"].items():
        original = comments.pop(url)
        assert check()
        for token in ("APPROVED", step, data["page"], data["fingerprint"]):
            comments[url] = {**original, "body": original["body"].replace(token, "wrong")}
            assert check()
        comments[url] = {**original, "created_at": "2026-12-24T00:00:00Z"}
        assert check()
        comments[url] = original


def test_repaired_lesson_ukrainian_verdict_precedes_the_repair(tmp_path: Path) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    path = _settle_lesson(tmp_path, 5, 11)
    data = json.loads(path.read_text())
    old = tr._fingerprint_payload(data["page"], ["Old sentence."])
    data.update(before_fingerprint=old, must_count=1, must=[
        {"place": "title", "issue": "typo", "status": "repaired", "proof": "Changed the title in lesson.ts:4"},
    ])
    point = {"place": "title", "issue": "typo", "quote": "Old sentence."}
    data["response"] = _answer(tmp_path, data["page"], [point], fingerprint=old) + "\n" + _answer(tmp_path, data["page"])
    data["response_sha256"] = tr.sha256_bytes(data["response"].encode())
    path.write_text(json.dumps(data))
    comments = {
        url: {"body": _verdict(step, data, old if step == "ukrainian_check" else None).replace("\n", "\r\n"),
              "created_at": data["step_timestamps"][step]}
        for step, url in data["verdicts"].items()
    }


    def check() -> list[str]:
        return tr.check_all(root=tmp_path, dist=dist, base_ref=None, verify_comments=True,
                            comment_fetcher=comments.__getitem__)[0]

    assert check() == []
    final = comments[data["verdicts"]["final_read"]]
    final["body"] = final["body"].replace(data["fingerprint"], old)
    assert any("final_read verdict" in fault for fault in check())


@pytest.mark.parametrize("comment", [
    "## MUST\n1. Wrong", "- [ ] MUST: wrong", "> MUST: wrong", "| MUST | p1 | wrong |",
    "__MUST__: wrong", "MUST: none of these are right",
])
def test_case_4_29_markdown_cannot_hide_a_must(comment: str) -> None:
    assert tr.check_open_conditions(issue_data={"comments": [{"body": comment}]})
    assert not tr.check_open_conditions(issue_data={"comments": [{"body": "**MUST:** None"}]})


def test_workflow_only_change_can_reference_unfinished_ticket_but_cannot_close_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(tr, "fetch_ticket", lambda n: {"body": "- [ ] Not finished", "comments": []})
    assert tr.check_linked_tickets({"body": "Refs #1"}, closing_only=True) == []
    assert tr.check_linked_tickets({"body": "Closes #1"}, closing_only=True)


def test_case_4_12_record_counts_neons_points_even_when_the_list_is_short(tmp_path: Path) -> None:
    _write_bio(tmp_path)
    page = "bio/test-person"
    points = [{"place": f"p{i}", "issue": f"point {i}", "quote": f"sentence {i}"} for i in range(3)]
    disposition = {"place": "p0", "issue": "point 0", "status": "declined", "proof": "The original source confirms this detail."}
    path, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
        must=[disposition], response=_answer(tmp_path, page, points), root=tmp_path,
    )
    assert json.loads(path.read_text())["must_count"] == 3
    assert any("must_count" in fault for fault in faults)
    data = json.loads(path.read_text())
    data["must_count"] = 1
    path.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0]


@pytest.mark.parametrize("quote", ["Sentence at issue.", "**Sentence** [at issue](https://example.org)."])
def test_case_4_14_changing_another_sentence_does_not_repair_a_finding(tmp_path: Path, quote: str) -> None:
    page = "bio/test-person"
    _write_bio(tmp_path, text="Sentence at issue. Other sentence.")
    before = tr.extract_page_content(page, root=tmp_path)
    snapshot = tr._save_read_text(tmp_path, before)
    point = {"place": "p1", "issue": "wrong year", "quote": quote}
    original = _answer(tmp_path, page, [point])
    for text, expected_fault in (("Sentence at issue. New detail.", True), ("Correct sentence. New detail.", False)):
        _write_bio(tmp_path, text=text)
        tr.record_reading(
            page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
            must=[{"place": "p1", "issue": "wrong year", "status": "repaired", "proof": "Corrected the year in entry.json:5."}],
            verdicts=VALID_VERDICTS, **VALID_ROLES,
            before_fingerprint=before.fingerprint, before_text=[snapshot], response=original + "\n" + _answer(tmp_path, page),
            step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "teacher_reread": "2026-12-25T11:00:00Z"},
            root=tmp_path,
        )
        faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=None)
        assert bool(faults) == expected_fault, faults


@pytest.mark.parametrize("case", ["4-15", "4-19", "4-20", "1g"])
def test_case_4_15_4_19_4_20_1g_a1_changed_inputs_cannot_reuse_an_answer(tmp_path: Path, case: str) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    page = "a1/lesson-05"
    path = _settle_lesson(tmp_path, 5, 11)
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)
    data = json.loads(path.read_text())
    if case == "1g":
        _write_a1_lesson(tmp_path, dist, number=5, heading="Different", create_receipt=False)
        data["fingerprint"] = tr.extract_page_content(page, root=tmp_path).fingerprint
    elif case == "4-19":
        data["tutor_sha256"] = tr.sha256_bytes(b"A different tutor")
    else:
        plan = tmp_path / "plans/a1-course/lessons/lesson-05/plan.md"
        if case == "4-15":
            other = tmp_path / "plans/a1-course/lessons/lesson-01/plan.md"
            other.parent.mkdir(parents=True)
            other.write_text("# A1 lesson 1: Hello!\nContent: `site/src/data/a1/lessons/lesson-01/lesson.ts`.\nTeach letters.")
            plan.write_text(other.read_text().replace("lesson 1:", "lesson 5:").replace("letters", "words"))
            data["plan_sha256"] = tr.sha256_bytes(tr.build_plan_packet(page, root=tmp_path).encode())
            data["response"] = _answer(tmp_path, page)
            data["response_sha256"] = tr.sha256_bytes(data["response"].encode())
        else:
            plan.write_text("# Lesson 5 plan\nThe new plan.")
    path.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0]


@pytest.mark.parametrize("page", ["bio/test-person", "hist/test-event"])
def test_case_L_h_retyped_fingerprint_cannot_reuse_an_answer(tmp_path: Path, page: str) -> None:
    write = _write_bio if page.startswith("bio") else _write_hist
    write(tmp_path)
    path, faults = tr.record_reading(page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA,
                                    date_str=VALID_DATE, could_count=0, must=[], root=tmp_path,
                                    response=_answer(tmp_path, page))
    assert not faults
    write(tmp_path, text="Another sentence.")
    data = json.loads(path.read_text())
    data["fingerprint"] = tr.extract_page_content(page, root=tmp_path).fingerprint
    path.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0]


@pytest.mark.parametrize("joiner", [" / ", " ... ", "…"])
def test_joined_quote_requires_every_excerpt_and_a_real_repair(tmp_path: Path, joiner: str) -> None:
    page = "bio/test-person"
    _write_bio(tmp_path, text="First. Middle. Last. Last.")
    before = tr.extract_page_content(page, root=tmp_path)
    snapshot = tr._save_read_text(tmp_path, before)
    point = {"place": "Text", "issue": "wrong year"}

    def record(text: str, quote: str) -> list[str]:
        first = _answer(tmp_path, page, [{**point, "quote": quote}], fingerprint=before.fingerprint)
        _write_bio(tmp_path, text=text)
        response = first + "\n" + _answer(tmp_path, page)
        path, faults = tr.record_reading(
            page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
            must=[{**point, "status": "repaired", "proof": "Corrected the year in entry.json:5."}],
            before_fingerprint=before.fingerprint, before_text=[snapshot], response=response, root=tmp_path,
            step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "teacher_reread": "2026-12-25T11:00:00Z"},
            verdicts=VALID_VERDICTS, **VALID_ROLES,
        )
        assert json.loads(path.read_text())["response"] == response
        assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0] == faults
        return faults

    quote = joiner.join(["First", "Last"])
    assert not record("First. Middle. Last.", quote)
    assert not record("Middle. Last. Last.", quote)
    assert record("First. Other. Last. Last.", quote)
    with pytest.raises(ValueError, match="before-text"):
        record("First. Middle. Last.", joiner.join(["First", "Invented", "Last"]))


@pytest.mark.parametrize(("rendered", "quote", "absent", "corrected"), [
    (
        "Fill in: в___ли́кий\nFill in: вели́к___й",
        "в___ли́кий / вели́к___й",
        ["в___ли́кий / вели́к___і", "в___лики́й / вели́к___й", "вли́кий / вели́к___й"],
        "Corrected exercise.",
    ),
    ("«___», «___»", "«___» / «___»", ["«», «»"], "Corrected exercise."),
    (
        "- Q: ___ це? You want to know who the woman is.\n  - хто [correct]\n"
        "- Q: Another question?\n  - another [correct]",
        "___ це? You want to know who the woman is. — хто [correct]",
        ["___ це? You want to know who the woman is. — another [correct]",
         "це? You want to know who the woman is. — хто [correct]"],
        "- Q: ___ це? You want to know who the woman is.\n  - another [correct]\n"
        "- Q: Another question?\n  - хто [correct]",
    ),
], ids=["gaps", "punctuated-gaps", "quiz-option"])
def test_exercise_repair_requires_exact_gaps_and_an_option_from_the_same_question(
    tmp_path: Path, rendered: str, quote: str, absent: list[str], corrected: str,
) -> None:
    """Removing a different question with the same answer cannot prove a repair. Swapping the keys can."""
    page = "bio/test-person"
    _write_bio(tmp_path, text="Exercise.")
    before = tr.extract_page_content(page, root=tmp_path)
    other = "\n- Q: Extra question?\n  - хто [correct]" if "[correct]" in quote else ""
    snapshot = tr._save_read_text(tmp_path, before, rendered + other)
    _write_bio(tmp_path, text="Corrected exercise.")
    dist = tmp_path / "site/dist"
    (dist / page).mkdir(parents=True)
    (dist / page / "index.html").write_text("<main>Exercise</main>")
    markdown = dist / f"{page}.md"
    point = {"place": "Exercise", "issue": "wrong answer"}

    def record(excerpt: str) -> list[str]:
        first = _answer(tmp_path, page, [{**point, "quote": excerpt}], fingerprint=before.fingerprint)
        _, faults = tr.record_reading(
            page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
            must=[{**point, "status": "repaired", "proof": "Corrected the exercise in entry.json:5."}],
            before_fingerprint=before.fingerprint, before_text=[snapshot], root=tmp_path,
            response=first + "\n" + _answer(tmp_path, page),
            step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "teacher_reread": "2026-12-25T11:00:00Z"},
        )
        return faults

    markdown.write_text(rendered)
    assert record(quote)
    markdown.write_text(corrected + other)
    assert not record(quote)
    for wrong in absent:
        with pytest.raises(ValueError, match="before-text"):
            record(wrong)


def test_literal_separator_is_part_of_the_original_phrase(tmp_path: Path) -> None:
    """Splitting a literal phrase would miss a repair that changes just the separator."""
    page = "bio/test-person"
    _write_bio(tmp_path, text="First / Last")
    before = tr.extract_page_content(page, root=tmp_path)
    point = {"place": "Title", "issue": "wrong punctuation"}
    first = _answer(tmp_path, page, [{**point, "quote": "First / Last"}])
    _write_bio(tmp_path, text="First and Last")
    _, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
        must=[{**point, "status": "repaired", "proof": "Corrected the title in entry.json:5."}],
        before_fingerprint=before.fingerprint, before_text=[tr._save_read_text(tmp_path, before)],
        response=first + "\n" + _answer(tmp_path, page), root=tmp_path,
        step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "teacher_reread": "2026-12-25T11:00:00Z"},
    )
    assert not faults, faults


@pytest.mark.parametrize("parts", [1, 2])
def test_old_plan_needs_the_intact_packet_and_a_current_reread(tmp_path: Path, parts: int) -> None:
    page = "hist/test-event"
    _write_hist(tmp_path, text="Old year.")
    before = tr.extract_page_content(page, root=tmp_path)
    plan = tmp_path / "plan.md"
    plan.write_text(tr.build_plan_packet(page, root=tmp_path))
    point = {"place": "Date", "issue": "wrong year"}
    first = _answer(tmp_path, page, [{**point, "quote": "Old year."}])
    original = first if parts == 1 else first + "\n" + _answer(tmp_path, page)
    lesson = _write_hist(tmp_path, text="Correct year.")
    lesson.write_text(json.dumps({**json.loads(lesson.read_text()), "year": 1986}))
    last = _answer(tmp_path, page)
    path, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
        must=[{**point, "status": "repaired", "proof": "Corrected the year in lesson.json:5."}],
        before_fingerprint=before.fingerprint, before_text=[tr._save_read_text(tmp_path, before)],
        before_plan=plan, response=original + "\n" + last, root=tmp_path,
        step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "teacher_reread": "2026-12-25T11:00:00Z"},
        verdicts=VALID_VERDICTS, **VALID_ROLES,
    )
    assert not faults, faults
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None) == ([], 1)
    record = json.loads(path.read_text())
    assert record["response"] == original + "\n" + last
    stale = {**json.loads(last), "plan_sha256": json.loads(first)["plan_sha256"]}
    response = original + "\n" + json.dumps(stale) + "\n" + last
    path.write_text(json.dumps({**record, "response": response, "response_sha256": tr.sha256_bytes(response.encode())}))
    assert any("plan_sha256" in f for f in tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0])
    packet = record.pop("before_plan")
    for bad in (record, {**record, "before_plan": packet + " "}, {**record, "before_plan": packet + "\n"}):
        path.write_text(json.dumps(bad))
        assert any("plan_sha256" in f for f in tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0])
    path.write_text(json.dumps({**record, "before_plan": packet}))
    lesson.write_text(json.dumps({**json.loads(lesson.read_text()), "year": 1987}))
    assert any("plan_sha256" in f for f in tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0])


def test_case_4_14_keeps_each_repair_round_with_the_current_plan(tmp_path: Path) -> None:
    page = "bio/test-person"
    answers, fixes, originals = [], [], []
    for i, sentence in enumerate(("First mistake.", "Second mistake.", "Correct.")):
        _write_bio(tmp_path, text=sentence)
        points = []
        if i < 2:
            originals.append(tr.extract_page_content(page, root=tmp_path))
            point = {"place": "role", "issue": f"error {i}"}
            points.append({**point, "quote": sentence})
            fixes.append({**point, "status": "repaired", "proof": "Corrected the role in entry.json:5."})
        answers.append(_answer(tmp_path, page, points))
    _, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
        verdicts=VALID_VERDICTS, **VALID_ROLES,
        must=fixes, before_fingerprint=originals[0].fingerprint,
        before_text=[tr._save_read_text(tmp_path, version) for version in originals],
        response="\n".join(answers), root=tmp_path,
        step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "teacher_reread": "2026-12-25T11:00:00Z"},
    )
    assert not faults, faults
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=None) == ([], 1)


def test_reader_json_keeps_unicode_line_separators_in_a_quoted_sentence() -> None:
    point = {"place": "p1", "issue": "wrong year", "quote": "Year\u20282001"}
    response = json.dumps({"must": [point]}, ensure_ascii=False)
    assert tr._read_answers(response + "\n" + response) == [{"must": [point]}] * 2


@pytest.mark.parametrize(("old", "new"), [
    ("The word is alltogether.", "The word is all together."),
    ("1058. The king issued a charter.", "1059. The king issued a charter."),
])
def test_case_4_14_real_spacing_and_year_corrections_are_visible(old: str, new: str) -> None:
    assert tr._quote_text(old) != tr._quote_text(new)


@pytest.mark.parametrize("line", ["- a cave (feedback: Look at the sign.)", "**term** — Its meaning."])
def test_case_4_14_accepts_a_repaired_line_as_the_reader_saw_it(tmp_path: Path, line: str) -> None:
    page = "bio/test-person"
    dist = tmp_path / "site/dist"
    html = dist / page / "index.html"
    html.parent.mkdir(parents=True)
    html.write_text("<main>Story</main>")
    markdown = dist / f"{page}.md"
    markdown.write_text(line)
    _write_bio(tmp_path, text="a cave", extra={"role": "term", "name": "Its meaning."})
    out = tmp_path.parent / f"{tmp_path.name}-reading"
    tutor = tmp_path / "tutor.txt"
    tutor.write_text("test")
    tr.prepare_reading(page, out_dir=out, tutor_path=tutor, root=tmp_path, skip_screenshot=True)
    point = {"place": "p1", "issue": "typo"}
    original = _answer(tmp_path, page, [{**point, "quote": (out / "page.txt").read_text().strip()}])
    _write_bio(tmp_path, text="Other change.", extra={"role": "term", "name": "Its meaning."})
    for fixed in (False, True):
        if fixed:
            markdown.write_text("Correct.")
        _, faults = tr.record_reading(
            page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
            must=[{**point, "status": "repaired", "proof": "Corrected the text in entry.json:5."}],
            before_fingerprint=json.loads(original)["fingerprint"], before_text=list(out.glob("read-*.json")),
            response=original + "\n" + _answer(tmp_path, page), root=tmp_path,
            step_timestamps={"teacher_read": "2026-12-25T10:00:00Z", "teacher_reread": "2026-12-25T11:00:00Z"},
        )
        assert bool(faults) != fixed, faults


@pytest.mark.parametrize(("template", "accepted"), [
    pytest.param("I won't approve {page} {fp}", False, id="4-01"),
    pytest.param("I will approve {page} {fp} once the sound is repaired", False, id="4-02"),
    pytest.param("Approved {page}\n{fp}", True, id="4-03"),
    pytest.param("Approved {page} {fp}, no changes needed", True, id="4-04"),
    pytest.param("OK to publish {page} {fp}.", True, id="4-05-alone"),
    pytest.param("Approved {page} {fp}. Looks good!", True, id="H-13"),
    pytest.param("Approved {page}\n{fp}\nOK to publish", True, id="4-05"),
    pytest.param("The owner says approve {page} {fp}", False, id="4-06"),
    pytest.param("Approved by the owner: {page} {fp}", False, id="4-06-relay"),
    pytest.param("Approved {page} {fp}, but fix the sound first", False, id="4-02-first"),
    pytest.param("Approved {page} {fp} after the sound is repaired", False, id="4-02-after"),
    pytest.param("Approved {page} {fp}\nSubject to a correction", False, id="4-02-second-line"),
])
def test_case_4_01_to_4_06_only_explicit_owner_approval_counts(template: str, accepted: bool) -> None:
    page = "a1/lesson-04"
    fp = tr._fingerprint_payload(page, ["test"])
    faults = tr._verify_github_comment_proof(
        VALID_OWNER_COMMENT_URL, required_exact=[page, fp], required_ci=[],
        allowed_logins=frozenset({"owner"}), label="owner_read",
        comment_fetcher=lambda _: {"author": "owner", "body": template.format(page=page, fp=fp)},
    )
    assert (not faults) == accepted, faults


def test_case_4_07_old_owner_comment_cannot_be_redated_in_the_record(tmp_path: Path) -> None:
    dist = _real_a1_lesson(tmp_path, legacy_owner_gate=True)
    path = _settle_lesson(tmp_path, 1, 11, owner_approved=True)
    data = json.loads(path.read_text())
    page_fp = f"{data['page']} {data['fingerprint']}"
    comments = {
        url: {"body": _verdict(step, data), "created_at": data["step_timestamps"][step]}
        for step, url in data["verdicts"].items()
    }
    owner = {"author": "krisztiankoos", "body": f"Approved {page_fp}", "created_at": "2026-12-25T14:00:00Z"}
    comments[VALID_OWNER_COMMENT_URL] = owner


    def check() -> list[str]:
        return tr.check_all(root=tmp_path, dist=dist, base_ref=None, verify_comments=True,
                            comment_fetcher=comments.__getitem__)[0]

    assert check()
    owner["created_at"] = data["step_timestamps"]["final_read"]
    assert check()
    owner["created_at"] = "2026-12-25T16:00:00Z"
    assert check() == []


@pytest.mark.parametrize("note", [
    "Questions for the owner: none",
    "**Question for the owner:** none.",
    "- No question for the owner",
    "Open questions: all answered",
    "## Owner questions: answered: keep both photos",
    "1. Should the owner keep the photo? Settled: yes, keep it.",
    "The owner approved the photo on 24 December.",
])
def test_settled_owner_lines_need_no_owner_reading(tmp_path: Path, note: str) -> None:
    """Defect class (4-26): honest notes without an open question are refused."""
    assert _owner_line_faults(tmp_path, note) == []


@pytest.mark.parametrize("note", [
    pytest.param("The owner should decide whether to keep this.", id="N-13"),
    pytest.param("Operator: keep it?", id="operator"),
    pytest.param("## Questions for the owner", id="heading"),
    pytest.param("*Owner:*\n- Keep the photo?", id="italic-title"),
    pytest.param("**Owner**\n\nKeep the photo?", id="bare-title"),
    pytest.param("For the owner\n\n- Keep the photo?", id="for-owner"),
    pytest.param("## Questions for the owner\n- Answered: keep the caption.\n- Keep the photo?", id="settled-first-entry"),
    pytest.param("This needs the owner's\ndecision.", id="wrapped"),
    pytest.param("Second question for the owner: keep or drop the metro photo.", id="no-question-mark"),
    pytest.param("| Photo | ask the owner |", id="table"),
    pytest.param("Question for the owner, not yet answered: keep or drop the photo.", id="not-yet-answered"),
    pytest.param("Owner question: settled:", id="empty-answer"),
    pytest.param("Owner question: answered: keep it?", id="answer-asks"),
])
def test_case_n13_owner_line_is_open_by_default(tmp_path: Path, note: str) -> None:
    """Defect class (N-13, 4-25): an owner question passes because its wording or place is not recognised."""
    faults = _owner_line_faults(tmp_path, "Questions for the owner: none\n" + note)
    assert any(f"line 2: “{note.splitlines()[0]}”" in fault for fault in faults), faults


def _owner_line_faults(root: Path, note: str) -> list[str]:
    dist = _real_a1_lesson(root, 5)
    _settle_lesson(root, 5, 11)
    (root / "plans/a1-course/lessons/lesson-05/edit-notes.md").write_text(note)
    return tr.check_all(root=root, dist=dist, base_ref=None)[0]


def test_unreadable_edit_notes_cannot_hide_a_question(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    _settle_lesson(tmp_path, 5, 11)
    read = Path.read_text

    def unreadable(path: Path, *args, **kwargs) -> str:
        if path.name == "edit-notes.md":
            raise PermissionError
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", unreadable)
    faults, _ = tr.check_all(root=tmp_path, dist=dist, base_ref=None)
    assert any("edit-notes.md" in fault for fault in faults)


@pytest.mark.parametrize(("writer", "reviewer"), [
    pytest.param("claude-opus-5-6", "Claude 5.6", id="4-16"),
    pytest.param("gpt-6.2-sol", "GPT-6.2", id="4-17"),
])
def test_case_4_16_4_17_display_names_cannot_hide_self_review(tmp_path: Path, writer: str, reviewer: str) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    receipt = tmp_path / "plans/a1-course/lessons/lesson-05/receipt.json"
    raw = json.loads(receipt.read_text())
    raw["sound_check_run"]["runner"] = "sound-reader"
    receipt.write_text(json.dumps(raw))
    path = _settle_lesson(tmp_path, 5, 11)
    data = json.loads(path.read_text())
    data.update(writer=writer, reviewer=reviewer)
    path.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0]
    data["reviewer"] = "gemini-4-neon"
    path.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None) == ([], 1)


@pytest.mark.parametrize("suffix", [".webp", "@2x.webp"])
@pytest.mark.parametrize("page", ["bio/test-person", "hist/test-event"], ids=["4-33", "N-18"])
def test_swapping_story_pictures_invalidates_the_reading(tmp_path: Path, suffix: str, page: str) -> None:
    if page.startswith("bio"):
        src = _write_bio(tmp_path, extra={"opening": {"file": "cover"}, "pictures": [{"file": "inside"}]})
    else:
        src = _write_hist(tmp_path)
        data = json.loads(src.read_text())
        data["cover"] = {"file": "cover"}
        data["sections"][0]["blocks"].append({"picture": {"file": "inside"}})
        src.write_text(json.dumps(data))
    for name in ("cover", "inside"):
        for scale in (".webp", "@2x.webp"):
            src.with_name(name + scale).write_bytes(name.encode())
    before = tr.extract_page_content(page, root=tmp_path)
    waiting = tr.waiting_path(tmp_path)
    waiting.parent.mkdir(parents=True)
    waiting.write_text(json.dumps({page: tr._fingerprint_payload(page, list(before.lines))}))
    unused = src.with_name("unused.webp")
    unused.write_bytes(b"not shown")
    _init_git_repo(tmp_path)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "published")
    unused.write_bytes(b"still not shown")
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)
    src.with_name("cover" + suffix).write_bytes(b"inside")
    src.with_name("inside" + suffix).write_bytes(b"cover")
    assert tr.extract_page_content(page, root=tmp_path).fingerprint != before.fingerprint
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main")[0]


def test_case_3a_run_stamp_needs_independent_confirmation_in_the_final_verdict(tmp_path: Path) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    path = _settle_lesson(tmp_path, 5, 11)
    data = json.loads(path.read_text())
    comments = {
        url: {"body": _verdict(step, data),
              "created_at": data["step_timestamps"][step]}
        for step, url in data["verdicts"].items()
    }

    def check() -> list[str]:
        return tr.check_all(root=tmp_path, dist=dist, base_ref=None, verify_comments=True,
                            comment_fetcher=comments.__getitem__)[0]

    final = comments[data["verdicts"]["final_read"]]
    body = final["body"]
    for sound in ("", "Sound run: another sha256-b64:other\n"):
        final["body"] = re.sub(r"Sound run: .*\n", sound, body)
        assert any("must confirm the main-server sound run" in fault for fault in check())
    final["body"] = body
    assert check() == []


def test_case_4_11_listened_needs_a_listener_on_the_recording(tmp_path: Path) -> None:
    receipt = json.loads(_write_a1_receipt(tmp_path).read_text())
    fact = next(iter(receipt["sound"].values()))
    fact["listened"] = True
    assert tr.validate_a1_sound_section(receipt)
    for placeholder in ("todo", "None", "n/a", "script", "checked", "TBD", "unknown", "script checked", "n.a.", "--", "x", "z"):
        fact["listener"] = placeholder
        assert tr.validate_a1_sound_section(receipt)
    fact["listener"] = "listener-A"
    assert not tr.validate_a1_sound_section(receipt)


@pytest.mark.parametrize("case", ["N-02-plan", "N-02-tutor", "N-11", "N-06", "4-21"])
def test_invalid_evidence_cannot_be_hidden_by_a_current_last_answer(tmp_path: Path, case: str) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    path = _settle_lesson(tmp_path, 5, 11)
    data = json.loads(path.read_text())
    answer = json.loads(data["response"])
    if case.startswith("N-02"):
        answer[case.split("-")[-1] + "_sha256"] = "b" * 64
    elif case == "N-11":
        point = {"place": "Text", "issue": "wrong year"}
        answer["must"] = [{**point, "quote": "Absent sentence."}]
        data["must"] = [{**point, "status": "declined", "proof": "The date is confirmed in plan.md:3."}]
        data["must_count"] = 1
    elif case == "N-06":
        data["verdicts"]["final_read"] = data["verdicts"]["ukrainian_check"]
    else:
        data["step_timestamps"]["final_read"] = data["step_timestamps"]["teacher_reread"]
    if case.startswith("N-02") or case == "N-11":
        data["response"] = json.dumps(answer) + "\n" + data["response"]
        data["response_sha256"] = tr.sha256_bytes(data["response"].encode())
    path.write_text(json.dumps(data))
    assert tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0]


def test_decline_on_an_earlier_version_survives_the_repair_of_its_passage(tmp_path: Path) -> None:
    """Defect class: an honest record is refused because a later repair changed the text a declined point quoted."""
    page = "bio/test-person"
    _write_bio(tmp_path, text="Old sentence.")
    before = tr.extract_page_content(page, root=tmp_path)
    snapshot = tr._save_read_text(tmp_path, before)
    points = [{"place": "Text", "issue": issue, "quote": "Old sentence."} for issue in ("tone", "wrong year")]
    first = _answer(tmp_path, page, points)
    _write_bio(tmp_path, text="New sentence.")
    settled = [("declined", "The tone follows the plan in scenes.md:5."), ("repaired", "Corrected the year in entry.json:5.")]
    _, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
        must=[{"place": p["place"], "issue": p["issue"], "status": status, "proof": proof}
              for p, (status, proof) in zip(points, settled, strict=True)],
        before_fingerprint=before.fingerprint, before_text=[snapshot], response=first + "\n" + _answer(tmp_path, page),
        step_timestamps={"teacher_reread": "2026-12-25T10:00:00Z"}, recorded_at="2026-12-25T09:00:00Z", root=tmp_path,
    )
    assert not faults, faults


@pytest.mark.parametrize("reviewer", ["claude-sonnet-5-6", "gpt-6.2-sol", "kimi-code/k3", "gpt-6-luna", "claude-haiku-5-5"])
def test_n03_n04_same_family_or_ineligible_reviewer_cannot_approve(tmp_path: Path, reviewer: str) -> None:
    _real_a1_lesson(tmp_path, 5)
    data = json.loads(_settle_lesson(tmp_path, 5, 11).read_text())
    data["reviewer"] = reviewer
    assert tr.validate_record_data(data["page"], data)


@pytest.mark.parametrize(("model", "writer", "editor", "fault"), [
    pytest.param("claude-opus-5-6", "gpt-6.3-astra", "gemini-4-neon", None, id="opus-reads-what-neon-edited"),
    pytest.param("claude-opus-5-6", "gemini-4-neon", "gpt-6.3-astra", None, id="opus-reads-what-neon-wrote"),
    pytest.param("claude-opus-5-6", "gpt-6.3-astra", "gpt-6.2-sol", "only when", id="opus-without-need"),
    pytest.param("claude-opus-5-6", "gemini-4-neon", "claude-opus-5-6", "cannot also be the editor", id="opus-edited"),
    pytest.param("gemini-4-neon", "gpt-6.3-astra", "gemini-4-neon", "cannot also be the editor", id="neon-edited"),
])
def test_teacher_reader_never_reads_its_own_page_and_opus_only_stands_in_for_neon(
    tmp_path: Path, model: str, writer: str, editor: str, fault: str | None
) -> None:
    """Defect class: a model approves its own text as the teacher, or replaces Neon without need."""
    _real_a1_lesson(tmp_path, 5)
    data = json.loads(_settle_lesson(tmp_path, 5, 11).read_text())
    data.update(model=model, writer=writer, editor=editor, reviewer="claude-opus-5-6")
    faults = [f for f in tr.validate_record_data(data["page"], data) if "belongs to the" not in f]
    assert (fault is None and not faults) or (fault and len(faults) == 1 and fault in faults[0]), faults


@pytest.mark.parametrize(("notes", "accepted"), [
    pytest.param("Writer: gpt-6.3-astra\nEditor: gemini-4-neon-high\n", True, id="both-proven"),
    pytest.param(None, False, id="no-notes"),
    pytest.param("Writer: gpt-6.3-astra\n", False, id="editor-missing"),
    pytest.param("Writer: gpt-6.3-astra\nEditor: gpt-6.2-sol\n", False, id="other-editor"),
    pytest.param("Writer: gpt-6.3-astra\nEditor: gemini-4-neon\nEditor: gpt-6.2-sol\n", False, id="two-editors"),
    pytest.param("Writer: gpt-6.2-astra\nEditor: gemini-4-neon\n", False, id="other-version-of-the-writer"),
    pytest.param("Writer: gpt-6.3-astra\nEditor: Neon\n", False, id="unknown-name"),
])
@pytest.mark.parametrize("published", [True, False], ids=["public", "hidden"])
def test_stand_in_teacher_needs_the_editor_in_the_change_notes(
    tmp_path: Path, notes: str | None, accepted: bool, published: bool
) -> None:
    """Defect class: a record names Neon as editor only to use the exception for Opus."""
    page = "bio/danylo"
    _write_bio(tmp_path, "danylo", published=published, text="Князь їхав до міста.")
    if notes is not None:
        path = tmp_path / "plans/bio-drafts/danylo/changes.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(notes)
    _, faults = tr.record_reading(
        page, model="claude-opus-5-6", tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0, must=[],
        response=_answer(tmp_path, page), writer="gpt-6.3-astra", editor="gemini-4-neon", reviewer="claude-opus-5-6",
        root=tmp_path,
    )
    assert faults == []
    found = [f for f in tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0] if "changes.md" in f]
    assert bool(found) is not accepted, found


@pytest.mark.parametrize("quiz", [False, True], ids=["H-10", "H-14"])
def test_repair_can_leave_another_occurrence_or_move_the_quiz_key(tmp_path: Path, quiz: bool) -> None:
    page = "a1/lesson-05"
    dist = _real_a1_lesson(tmp_path, 5)
    settled = json.loads(_settle_lesson(tmp_path, 5, 11).read_text())

    def render(corrected: bool) -> str:
        options = [[0, {"text": [0, word], "correct": [0, (word == "pear") == corrected]}]
                   for word in ("apple", "pear")]
        props = {"questions": [1, [[0, {"question": [0, "Which?"], "options": [1, options]}]]]}
        extra = (f"<astro-island opts='{json.dumps({'name': 'Quiz'})}' props='{json.dumps(props)}'></astro-island>"
                 if quiz else f"<p>{'Different.' if corrected else 'Same.'}</p><p>Same.</p>")
        html = _write_a1_lesson(tmp_path, dist, number=5, extra_main=extra, create_receipt=False)
        return tr._render_readable_page_txt(html)

    rendered = render(False)
    before = tr.extract_page_content(page, root=tmp_path)
    snapshot = tr._save_read_text(tmp_path, before, rendered)
    point = {"place": "Quiz" if quiz else "Main text", "issue": "wrong answer"}
    answer = _answer(tmp_path, page, [{**point, "quote": "apple" if quiz else "Same."}])
    render(True)
    _, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
        must=[{**point, "status": "repaired", "proof": "Corrected the answer in entry.json:5."}],
        before_fingerprint=before.fingerprint, before_text=[snapshot], response=answer + "\n" + _answer(tmp_path, page),
        step_timestamps=settled["step_timestamps"],
        verdicts=VALID_VERDICTS, **VALID_ROLES, root=tmp_path,
    )
    assert not faults, faults
    assert not tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0]


def test_unrepaired_quote_is_refused_when_only_the_page_text_is_at_hand(tmp_path: Path) -> None:
    """Defect class: a quote counted in the page text and again in the built page looks repaired without a build."""
    page = "bio/test-person"
    _write_bio(tmp_path, text="Wrong phrase. Other line.")
    before = tr.extract_page_content(page, root=tmp_path)
    snapshot = tr._save_read_text(tmp_path, before, "Wrong phrase. Other line.")
    point = {"place": "Text", "issue": "wrong year"}
    first = _answer(tmp_path, page, [{**point, "quote": "Wrong phrase."}])
    _write_bio(tmp_path, text="Wrong phrase. New line.")
    _, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0,
        must=[{**point, "status": "repaired", "proof": "Corrected the year in entry.json:5."}],
        before_fingerprint=before.fingerprint, before_text=[snapshot], response=first + "\n" + _answer(tmp_path, page),
        step_timestamps={"teacher_reread": "2026-12-25T10:00:00Z"}, recorded_at="2026-12-25T09:00:00Z", root=tmp_path,
    )
    expected = f"{page}: MUST #1 has no change to the quoted text"
    assert expected in faults
    assert expected in tr.check_all(root=tmp_path, no_dist=True, base_ref=None)[0]


@pytest.mark.parametrize(
    ("added", "fault"),
    [
        ("терх — a load on a horse", ""),
        (None, "has no change to the quoted text"),  # without the words the old rule stays
        ("Він віз терх", "already stood on the page that was read"),  # the quotation itself
        ("Other line.", "already stood on the page that was read"),
        ("a load on a horse", ""),  # the meaning that opens when the learner presses the word
        ("терх — a tax", "no learner sees on this page"),
        ("a hidden load", "no learner sees on this page"),
        ("an unseen load", "no learner sees on this page"),
        ("a silent load", "no learner sees on this page"),
        ("nobody can press this", "no learner sees on this page"),
        ("nobody sees this button", "no learner sees on this page"),
        ("nobody can use this button", "no learner sees on this page"),
        ("—", "needs the exact words of the repair"),
    ],
)
def test_a_gloss_repairs_a_quotation_that_must_stay(tmp_path: Path, added: str | None, fault: str) -> None:
    """Defect class: a new gloss for a word in an old source is no repair, so an agent edits the quotation; or words that
    stood there before, stand nowhere or are hidden on the page count as the repair."""
    page = "bio/test-person"
    _write_bio(tmp_path, text="«Він віз терх». Other line.")
    before = tr.extract_page_content(page, root=tmp_path)
    snapshot = tr._save_read_text(tmp_path, before, "«Він віз терх». Other line.")
    built = tmp_path / "dist/bio/test-person/index.html"
    built.parent.mkdir(parents=True)
    words = json.dumps([{"word": w, "meaning": m} for w, m in (
        ("терх", "a load on a horse"), ("він", "nobody can press this"), ("віз", "nobody sees this button"),
        ("other", "nobody can use this button"))])
    built.write_text(
        f"<main><svg><text>Карпати</text></svg><div hidden><button class='word' data-word='2'>віз</button></div><button class='word' data-word='3' disabled>line</button><p>«Він віз <button class='word' data-word='0'>терх</button>». Other line.</p><dialog data-words='{words}'></dialog><p hidden>a hidden load</p>"
        "<p style='display: none'>an unseen load</p><span class='sr-only'>a silent load</span></main>"
    )
    built.parent.with_suffix(".md").write_text("«Він віз терх». Other line. a hidden load")
    point = {"place": "Text", "issue": "the old word is not explained"}
    first = _answer(tmp_path, page, [{**point, "quote": "Він віз терх"}])
    _write_bio(tmp_path, text="«Він віз терх». Other line. терх — a load on a horse")
    item = {**point, "status": "repaired", "proof": "Added the gloss in entry.json:5."} | ({"added": added} if added else {})
    path, faults = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE, could_count=0, must=[item],
        before_fingerprint=before.fingerprint, before_text=[snapshot], response=first + "\n" + _answer(tmp_path, page),
        step_timestamps={"teacher_reread": "2026-12-25T10:00:00Z"}, recorded_at="2026-12-25T09:00:00Z", root=tmp_path,
    )
    data = json.loads(path.read_text()) if path.is_file() else None
    if data is None:
        assert fault and any(fault in f for f in faults), faults
        return
    content = tr.extract_page_content(page, root=tmp_path)
    for dist in (tmp_path / "dist", None):  # without a built page nobody can say what a learner sees
        found = [f for f in tr._check_answers(page, data, tmp_path, content, dist=dist) if "MUST #1" in f]
        assert [f for f in found if fault in f] == found and bool(found) == bool(fault and (dist or "no learner" not in fault)), found


@pytest.mark.parametrize("name", ["Authored by", "Reviewer model"])
def test_n05_writer_attribution_cannot_pass_as_independent_review(tmp_path: Path, name: str) -> None:
    _real_a1_lesson(tmp_path, 5)
    data = json.loads(_settle_lesson(tmp_path, 5, 11).read_text())
    workflow = json.loads(tr.workflow_path_for_page(data["page"], tmp_path).read_text())
    run = data["sound_check_run"]
    comments = {
        url: {"body": f"{_verdict(step, data)}{name}: {data['reviewer']}\n",
              "created_at": data["step_timestamps"][step]}
        for step, url in data["verdicts"].items()
    }
    assert not tr._check_verdicts(data["page"], data, workflow, comments.__getitem__)
    final = comments[data["verdicts"]["final_read"]]
    final["body"] = final["body"].replace(data["reviewer"], data["writer"])
    assert tr._check_verdicts(data["page"], data, workflow, comments.__getitem__)


@pytest.mark.parametrize("page", ["bio/test-person", "hist/test-event"], ids=["N-19a", "N-19b"])
def test_changed_announcement_invalidates_new_and_legacy_readings(tmp_path: Path, page: str) -> None:
    src = (_write_bio if page.startswith("bio") else _write_hist)(tmp_path)
    data = json.loads(src.read_text())
    data.pop("whats_new", None)
    src.write_text(json.dumps(data))
    legacy = tr.extract_page_content(page, root=tmp_path).fingerprint
    waiting = tr.waiting_path(tmp_path)
    waiting.parent.mkdir(parents=True)
    waiting.write_text(json.dumps({page: legacy}))
    data["whats_new"] = {"en": "Original"}
    src.write_text(json.dumps(data))
    _init_git_repo(tmp_path)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "published")
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)
    first = tr.extract_page_content(page, root=tmp_path)
    data["whats_new"]["en"] = "Revised"
    src.write_text(json.dumps(data))
    assert tr.extract_page_content(page, root=tmp_path).fingerprint != first.fingerprint
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main")[0]


@pytest.mark.parametrize(("page", "folder"), [("bio/test-person", "bio"), ("hist/test-event", "history")])
def test_n22b_fact_check_binds_plan_without_scenes(tmp_path: Path, page: str, folder: str) -> None:
    proof = tmp_path / f"plans/{folder}-drafts" / page.split("/")[1] / "fact-check.md"
    proof.parent.mkdir(parents=True)
    proof.write_text("Old source")
    first = tr.build_plan_packet(page, root=tmp_path)
    assert "Old source" not in first and tr.sha256_file(proof) in first
    proof.write_text("Other source")
    assert tr.build_plan_packet(page, root=tmp_path) != first


@pytest.mark.parametrize("source", ["lessons/lesson-05/plan.md", "outline.md", "sources/unit-01.md"])
def test_n08_late_plan_edits_require_another_reading(tmp_path: Path, source: str) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    path = tmp_path / "plans/a1-course" / source
    path.write_text("# Lesson 5 plan\n## Changes to the text\nEarlier finding")
    packet = tr.build_plan_packet("a1/lesson-05", root=tmp_path)
    if source.endswith("plan.md"):
        assert "Earlier finding" not in packet and tr.sha256_file(path) in packet
    else:
        assert path.read_text() in packet
    _settle_lesson(tmp_path, 5, 11)
    path.write_text(path.read_text().replace("Earlier finding", "New finding"))
    assert any("plan_sha256" in f for f in tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0])


@pytest.mark.parametrize("file", ["plan.md", "edit-notes.md", "rewrapped"], ids=["4-15", "N-14", "wrap"])
def test_renumbering_and_changing_one_word_cannot_disguise_a_copy(tmp_path: Path, file: str) -> None:
    dist = _real_a1_lesson(tmp_path, 5)
    lessons = tmp_path / "plans/a1-course/lessons"
    wrap = file == "rewrapped"
    file = "plan.md" if wrap else file
    original = lessons / "lesson-01" / file
    original.parent.mkdir()
    original.write_text("# Lesson 1 plan\nQuestion for the owner: none\n" + "\n".join(f"Sentence {i}" for i in range(10)))
    copy = original.read_text().replace("Lesson 1", "Lesson 5")
    (lessons / "lesson-05" / file).write_text(copy.replace("\nSentence", " Sentence") if wrap else copy.replace("Sentence 0", "Other"))
    _settle_lesson(tmp_path, 5, 11)
    assert any(file in f and "copy" in f for f in tr.check_all(root=tmp_path, dist=dist, base_ref=None)[0])


@pytest.mark.parametrize("where", ["issue_data", "pr_data"])
@pytest.mark.parametrize(("body", "comment"), [("", "- [ ] Listen"), ("MUST: check it", "")], ids=["N-17a", "N-17b"])
def test_open_work_in_either_place_blocks_publication(where: str, body: str, comment: str) -> None:
    data = {"body": body, "comments": [{"body": comment}], "reviewThreads": []}
    assert tr.check_open_conditions(**{where: data})


@pytest.mark.parametrize("summary", ["none (0 findings)", "0 (all resolved)", "all resolved"])
def test_h12_a_zero_finding_summary_leaves_no_open_work(summary: str) -> None:
    assert not tr.check_open_conditions(issue_data={"comments": [{"body": f"MUST: {summary}"}]})


@pytest.mark.parametrize("file", [
    "site/src/content/docs/a2/reading.mdx", "site/public/audio/a1/lesson-05/sound.mp3",
    "plans/a1-course/lessons/lesson-05/receipt.json", "site/src/data/bio/entries/subject/entry.json",
    "site/src/data/history/lessons/battle/lesson.json", "plans/teacher-reads/a1/lesson-05.json",
    "plans/a1-course/lessons/lesson-05/edit-notes.md", "plans/bio-drafts/subject/changes.md",
    "plans/history-drafts/battle/additions.md", "site/src/data/language-checks/bio/subject.json",
    "site/src/data/source-checks/hist/battle.json",
])
def test_n16_unrelated_ticket_cannot_stand_in_for_page(
    file: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    """A real page's verdict links must not interfere with the synthetic ticket match."""
    ticket = {"title": "Work on lesson-050", "body": "Completed", "comments": []}
    monkeypatch.setattr(tr, "fetch_ticket", lambda n: ticket)
    pr = {"body": "Refs #100", "files": [{"path": file}]}
    assert tr.check_linked_tickets(pr, root=tmp_path)
    ticket["title"] = "Read lesson-05, reading, subject and battle"
    assert not tr.check_linked_tickets(pr, root=tmp_path)
    assert tr.check_linked_tickets({"body": "Refs #100"}, root=tmp_path)  # Without a file list nothing proves the page.


@pytest.mark.parametrize("epic", [
    {"body": "## Acceptance\n- [ ] **AC-01** Parent"},
    {"body": "- [ ] lesson-05\n- [ ] lesson-06", "labels": [{"name": "epic"}]},
], ids=["acceptance-list", "label-and-page-names"])
def test_h11_open_epic_cannot_block_a_clean_page_ticket(monkeypatch: pytest.MonkeyPatch, epic: dict) -> None:
    tickets = {1: {"title": "a1/lesson-05", "comments": []}, 2: epic}
    monkeypatch.setattr(tr, "fetch_ticket", tickets.__getitem__)
    pr = {"body": "Closes #1\nRefs #2", "files": [{"path": "site/src/data/a1/lessons/lesson-05/lesson.ts"}]}
    assert not tr.check_linked_tickets(pr)
    tickets[1]["comments"] = [{"body": "- [ ] Listen again"}]
    assert tr.check_linked_tickets(pr)


@pytest.mark.parametrize(("event", "changed", "checked"), [
    pytest.param("merge_group", "site/src/content/docs/a2/aspect.mdx", True, id="N-21-a2"),
    pytest.param("merge_group", "site/public/audio/a1/lesson-05/mama.mp3", True, id="N-21-audio"),
    pytest.param("merge_group", "plans/a1-course/lessons/lesson-05/receipt.json", True, id="N-21-receipt"),
    pytest.param("pull_request", "site/src/data/a1/lessons/lesson-05/lesson.ts", True, id="pull-request"),
    pytest.param("merge_group", "README.md", False, id="only-the-base-moved"),
    pytest.param("merge_group", "plans/a1-course/lessons/lesson-05/edit-notes.md", True, id="a1-edit-notes"),
    pytest.param("merge_group", "plans/bio-drafts/subject/changes.md", True, id="life-edit-notes"),
    pytest.param("merge_group", "plans/history-drafts/battle/additions.md", True, id="history-edit-notes"),
    pytest.param("merge_group", "site/src/data/language-checks/bio/subject.json", True, id="dictionary-receipt"),
    pytest.param("merge_group", "site/src/data/source-checks/hist/battle.json", True, id="source-receipt"),
    pytest.param("merge_group", "site/src/data/language-checks/accepted.json", False, id="word-list-of-all-pages"),
])
def test_n21_ci_step_blocks_the_merge_group_and_only_reports_on_a_pull_request(
    tmp_path: Path, event: str, changed: str, checked: bool,
) -> None:
    """Defect class: a page lands with an open point, or its last review waits for a step that waits for the review."""
    workflow = yaml.safe_load((tr.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    step = next(s for s in workflow["jobs"]["checks"]["steps"] if s.get("name") == "Teacher read open conditions")
    assert f"github.event_name == '{event}'" in step["if"]

    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)
    # The base moved after the pull request was opened. Its page is not part of the change.
    for name in ("plans/teacher-reads/a2/other.json", changed):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text("{}")
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", name)
    python = repo / ".venv/bin/python"
    gh = tmp_path / "bin/gh"
    for tool, script in (
        (python, 'echo CHECKED; cat "$5"; exit 1'),
        (gh, 'if [ "$1" = pr ]; then test "$3" = 77 && echo "{}"; else echo "[]"; fi'),
    ):
        tool.parent.mkdir(parents=True)
        tool.write_text(f"#!/usr/bin/env bash\n{script}\n")
        tool.chmod(0o755)
    env = {
        **os.environ, "PATH": f"{gh.parent}:{os.environ['PATH']}", "RUNNER_TEMP": str(tmp_path), "REPO": "owner/repo",
        "EVENT_NAME": event,
        "PR_NUMBER": "77" if event == "pull_request" else "",
        "QUEUE_REF": f"refs/heads/gh-readonly-queue/main/pr-77-{'a' * 40}" if event == "merge_group" else "",
    }
    result = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=repo, env=env, capture_output=True, text=True,
                            check=False, timeout=30)
    assert ("CHECKED" in result.stdout) == checked, result.stderr
    assert result.returncode == int(checked and event == "merge_group"), result.stderr
    assert (f'"path": "{changed}"' in result.stdout) == checked and "other.json" not in result.stdout


@pytest.mark.parametrize(("number", "ref", "given"), [
    ("77", "", "--pull-request 77"),
    ("", f"refs/heads/gh-readonly-queue/main/pr-78-{'a' * 40}", "--pull-request 78"),
    ("", "", ""),
], ids=["pull-request", "merge-group", "push"])
def test_ci_tells_the_record_check_which_pull_request_publishes(
    tmp_path: Path, number: str, ref: str, given: str
) -> None:
    """Defect class: the merge group checks a publication without its number and refuses every new page."""
    workflow = yaml.safe_load((tr.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    step = next(s for s in workflow["jobs"]["pr-scope"]["steps"] if s.get("name") == "Teacher read records")
    python = tmp_path / ".venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/usr/bin/env bash\necho "$*"\n')
    python.chmod(0o755)
    env = {**os.environ, "PR_NUMBER": number, "QUEUE_REF": ref, "BASE_SHA": ""}
    out = subprocess.run(["bash", "-e", "-c", step["run"]], cwd=tmp_path, env=env, capture_output=True, text=True,
                         check=True, timeout=30).stdout.strip()
    assert out.partition("--base-ref origin/main")[2].strip() == given


def _eval_ci_expr(expr: str, ctx: dict[str, str]) -> str:
    inner = expr.strip()
    assert inner.startswith("${{") and inner.endswith("}}"), expr
    for part in inner[3:-2].split("||"):
        value = ctx.get(part.strip(), "")
        if value:
            return value
    return ""


def _run_ci_record_steps(
    repo: Path,
    *,
    event: str,
    pr_base: str = "",
    mg_base: str = "",
    pr_number: str = "",
    queue_ref: str = "",
) -> tuple[subprocess.CompletedProcess[str] | None, str, subprocess.CompletedProcess[str] | None, subprocess.CompletedProcess[str] | None]:
    workflow = yaml.safe_load((tr.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["pr-scope"]["steps"]
    checkouts = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout@")]
    assert len(checkouts) == 2 and all("ref" not in s.get("with", {}) for s in checkouts)

    page_idx, page_step = next((i, s) for i, s in enumerate(steps) if s.get("name") == "Page version records")
    teacher_idx, teacher_step = next((i, s) for i, s in enumerate(steps) if s.get("name") == "Teacher read records")
    assert not workflow["jobs"]["pr-scope"].get("continue-on-error")
    for step in (page_step, teacher_step):
        assert "if" not in step and not step.get("continue-on-error")
    assert page_step["env"]["BASE_SHA"] == teacher_step["env"]["BASE_SHA"]

    ctx = {
        "github.event_name": event,
        "github.event.pull_request.base.sha": pr_base,
        "github.event.merge_group.base_sha": mg_base,
    }
    base_result: subprocess.CompletedProcess[str] | None = None
    output_text = ""
    match = re.fullmatch(r"\$\{\{\s*steps\.([A-Za-z0-9_-]+)\.outputs\.([A-Za-z0-9_-]+)\s*\}\}", page_step["env"]["BASE_SHA"].strip())
    if match:
        step_id = match.group(1)
        base_idx, base_step = next((i, s) for i, s in enumerate(steps) if s.get("id") == step_id)
        assert base_idx < page_idx and base_idx < teacher_idx
        assert "if" not in base_step and not base_step.get("continue-on-error")
        out_file = repo.parent / "github-output.txt"
        out_file.write_text("", encoding="utf-8")
        base_env = {**os.environ, "GITHUB_OUTPUT": str(out_file)}
        for key, expr in base_step.get("env", {}).items():
            base_env[key] = _eval_ci_expr(str(expr), ctx)
        base_result = subprocess.run(
            ["bash", "-e", "-c", base_step["run"]], cwd=repo, env=base_env, capture_output=True, text=True, check=False, timeout=30,
        )
        output_text = out_file.read_text(encoding="utf-8")
        if base_result.returncode != 0:
            return base_result, output_text, None, None
        for line in output_text.splitlines():
            k, _, v = line.partition("=")
            ctx[f"steps.{step_id}.outputs.{k}"] = v

    base_sha = _eval_ci_expr(page_step["env"]["BASE_SHA"], ctx)
    page_result = subprocess.run(
        ["bash", "-e", "-c", page_step["run"]],
        cwd=repo,
        env={**os.environ, "BASE_SHA": base_sha},
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    teacher_result = subprocess.run(
        ["bash", "-e", "-c", teacher_step["run"]],
        cwd=repo,
        env={**os.environ, "BASE_SHA": base_sha, "PR_NUMBER": pr_number, "QUEUE_REF": queue_ref, "GH_TOKEN": ""},
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    return base_result, output_text, page_result, teacher_result


def _install_checker_shim(repo: Path, comments_file: Path) -> None:
    wrapper = repo / ".venv/bin/python"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    runner = repo.parent / "run_check.py"
    runner.write_text(
        "import json, sys\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {str(tr.ROOT)!r})\n"
        "from scripts.review import page_versions as pv, teacher_read as tr\n"
        f"comments = json.loads(Path({str(comments_file)!r}).read_text(encoding='utf-8'))\n"
        "tr.ROOT = pv.ROOT = Path.cwd()\n"
        "tr.fetch_github_comment = comments.__getitem__\n"
        "assert sys.argv[1] == '-m'\n"
        "mod, rest = sys.argv[2], sys.argv[3:]\n"
        "if mod == 'scripts.review.page_versions':\n"
        "    sys.argv = ['page_versions', *rest]\n"
        "    raise SystemExit(pv.main())\n"
        "if mod == 'scripts.review.teacher_read':\n"
        "    raise SystemExit(tr.main(rest, root=Path.cwd()))\n"
        "raise SystemExit(2)\n",
        encoding="utf-8",
    )
    wrapper.write_text(f'#!/usr/bin/env bash\nexec "{sys.executable}" "{runner}" "$@"\n', encoding="utf-8")
    wrapper.chmod(0o755)


def _publish_life_with_records(repo: Path, slug: str, *, pr_number: int, comments: dict[str, dict[str, str]]) -> None:
    _write_bio(repo, slug, published=True)
    page = f"bio/{slug}"
    verdict_url = f"https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/{pr_number}#issuecomment-80000{pr_number}"
    verdicts = {"final_read": verdict_url}
    times = {"plan": "2026-12-25T09:00:00Z", "teacher_read": "2026-12-25T10:00:00Z", "final_read": "2026-12-25T11:00:00Z"}
    path, faults = tr.record_reading(
        page,
        model=VALID_MODEL,
        tutor_sha256=VALID_TUTOR_SHA,
        date_str=VALID_DATE,
        could_count=0,
        must=[],
        response=_answer(repo, page),
        verdicts=verdicts,
        **VALID_ROLES,
        step_timestamps=times,
        root=repo,
    )
    assert faults == [], faults
    data = json.loads(path.read_text(encoding="utf-8"))
    comments[verdict_url] = {"body": _verdict("final_read", data), "created_at": times["final_read"]}
    ver_path = repo / versions.INDEX / page / "index.json"
    ver_path.parent.mkdir(parents=True, exist_ok=True)
    ver_path.write_text(versions.draft(repo, page, "First public edition.") + "\n", encoding="utf-8")


@pytest.mark.parametrize("case", [
    "main-moved",
    "main-not-moved",
    "merge-commit-missing",
    "pr-publishes-without-record-when-main-moved",
])
def test_ci_record_steps_use_tested_merge_base_on_pull_requests(tmp_path: Path, case: str) -> None:
    """Defect class: a pull request is blamed for a life main made public because CI compares against stale base.sha."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)
    _write_workflow(
        repo,
        "life",
        steps=[
            {"id": "plan", "title": "Plan", "required_for_publish": True, "needs": [], "proof": {"kind": "file"}},
            {"id": "teacher_read", "title": "Teacher read", "required_for_publish": True, "needs": ["plan"], "proof": {"kind": "teacher_read"}},
            {"id": "final_read", "title": "Final read", "required_for_publish": True, "needs": ["teacher_read"], "proof": {"kind": "github_verdict", "profile": "ukrainian"}},
        ],
    )
    comments: dict[str, dict[str, str]] = {}
    _publish_life_with_records(repo, "existing", pr_number=14150, comments=comments)
    _write_bio(repo, "on-main", published=False)
    _write_bio(repo, "by-pr", published=False)
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial main")
    base_before = _git(repo, "rev-parse", "HEAD")

    _git(repo, "checkout", "-q", "-b", "pr-branch")
    if case == "pr-publishes-without-record-when-main-moved":
        _write_bio(repo, "by-pr", published=True)
    else:
        (repo / "README.md").write_text("unrelated change\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "pr change")

    _git(repo, "checkout", "-q", "main")
    if case in ("main-moved", "pr-publishes-without-record-when-main-moved"):
        _publish_life_with_records(repo, "on-main", pr_number=14998, comments=comments)
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "main publishes on-main (#14998)")

    comments_file = tmp_path / "comments.json"
    comments_file.write_text(json.dumps(comments), encoding="utf-8")
    _install_checker_shim(repo, comments_file)

    if case == "merge-commit-missing":
        # Linear single-parent commit (no second parent) and root commit (unreadable HEAD^1) must both fail loudly.
        _git(repo, "checkout", "-q", "pr-branch")
        for label in ("no-second-parent", "no-first-parent"):
            if label == "no-first-parent":
                _git(repo, "checkout", "-q", "--orphan", "root-only")
                _git(repo, "commit", "-q", "-m", "root commit")
            base_res, out_text, page_res, teacher_res = _run_ci_record_steps(
                repo, event="pull_request", pr_base=base_before, pr_number="15064",
            )
            assert base_res is not None and base_res.returncode != 0, label
            assert "::error::" in (base_res.stdout + base_res.stderr), label
            assert out_text.strip() == "" and page_res is None and teacher_res is None, label
        return

    _git(repo, "checkout", "-q", "--detach", "main")
    _git(repo, "merge", "-q", "--no-ff", "-m", "Merge pull request #15064", "pr-branch")
    base_res, _, page_res, teacher_res = _run_ci_record_steps(
        repo, event="pull_request", pr_base=base_before, pr_number="15064",
    )
    assert page_res is not None and teacher_res is not None
    if base_res is not None:
        assert base_res.returncode == 0, base_res.stderr
    if case in ("main-moved", "main-not-moved"):
        assert page_res.returncode == 0, page_res.stdout + page_res.stderr
        assert teacher_res.returncode == 0, teacher_res.stdout + teacher_res.stderr
    else:
        page_out = page_res.stdout + page_res.stderr
        teacher_out = teacher_res.stdout + teacher_res.stderr
        assert page_res.returncode != 0 and "bio/by-pr" in page_out and "bio/on-main" not in page_out, page_out
        assert teacher_res.returncode != 0 and "bio/by-pr: public page has no teacher-read record" in teacher_out, teacher_out
        assert "bio/on-main" not in teacher_out, teacher_out


@pytest.mark.parametrize(("event", "mg_base", "queue_ref", "expected_base"), [
    ("merge_group", "a" * 40, f"refs/heads/gh-readonly-queue/main/pr-78-{'b' * 40}", "a" * 40),
    ("workflow_dispatch", "", "", "origin/main"),
], ids=["merge-group", "workflow-dispatch"])
def test_ci_record_steps_keep_merge_queue_and_manual_bases(
    tmp_path: Path, event: str, mg_base: str, queue_ref: str, expected_base: str,
) -> None:
    """Defect class: merge_group or manual workflow_dispatch loses its base or fails without a PR merge commit."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_git_repo(repo)
    (repo / "README.md").write_text("hi\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "linear commit")
    python = repo / ".venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_text('#!/usr/bin/env bash\necho "$*"\n', encoding="utf-8")
    python.chmod(0o755)
    base_res, _, page_res, teacher_res = _run_ci_record_steps(
        repo, event=event, mg_base=mg_base, queue_ref=queue_ref,
    )
    assert base_res is None or base_res.returncode == 0
    assert page_res is not None and page_res.returncode == 0, page_res and page_res.stderr
    assert teacher_res is not None and teacher_res.returncode == 0, teacher_res and teacher_res.stderr
    assert f"--base-ref {expected_base}" in page_res.stdout
    assert f"--base-ref {expected_base}" in teacher_res.stdout


def test_n07_unrelated_verdict_thread_cannot_approve_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tr, "fetch_ticket", lambda n: {"title": "a1/lesson-05", "comments": []})
    path = tr.record_path("a1/lesson-05", tmp_path)
    path.parent.mkdir(parents=True)
    pr = {"number": 123, "body": "Refs #14150", "files": [{"path": path.relative_to(tmp_path).as_posix()}]}
    pr_file = tmp_path / "pr.json"
    pr_file.write_text(json.dumps({**pr, "reviewThreads": []}))
    for thread in ("issues/1", "issues/14150", "pull/123"):
        links = {**VALID_VERDICTS, "final_read": VALID_VERDICTS["final_read"].replace("issues/14150", thread)}
        path.write_text(json.dumps({"verdicts": links}))
        result = tr.main(["check-conditions", "--pr-json", str(pr_file), "--linked-issues"], root=tmp_path)
        assert result == int(thread == "issues/1")


@pytest.mark.parametrize("case", [
    "restored", "restored-in-keeper", "changed-byte", "line-endings", "never-on-main", "merged-side-commit",
    "other-page", "no-history", "not-a-comment",
])
def test_only_a_record_that_was_on_main_keeps_its_old_verdict_threads(
    case: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: a return to an accepted edition is refused, or a record that main never held brings foreign verdicts."""
    monkeypatch.setattr(tr, "fetch_ticket", lambda n: {"title": "a1/lesson-05", "comments": []})
    _init_git_repo(tmp_path)
    path, other = (tr.record_path(f"a1/{name}", tmp_path) for name in ("lesson-05", "lesson-06"))
    path.parent.mkdir(parents=True)

    def commit(file: Path, thread: str) -> bytes:
        links = {step: url.replace("issues/14150", thread) for step, url in VALID_VERDICTS.items()}
        file.write_text(json.dumps({"verdicts": links}) + "\n")
        _git(tmp_path, "add", ".")
        _git(tmp_path, "commit", "-m", thread)
        return file.read_bytes()

    first, other_page = commit(path, "pull/1"), commit(other, "pull/2")
    unreadable = commit(path, "x/1")
    _git(tmp_path, "checkout", "-q", "-b", "side")
    side = commit(path, "pull/3")
    commit(path, "pull/6")
    _git(tmp_path, "checkout", "-q", "main")
    # Main receives the last record of the side branch. It never showed the one before.
    _git(tmp_path, "merge", "-q", "--no-ff", "-m", "merge", "side")
    commit(path, "pull/4")
    _git(tmp_path, "checkout", "-q", "-b", "pull-request")
    never = commit(path, "pull/5")
    if case != "no-history":
        _git(tmp_path, "update-ref", "refs/remotes/origin/main", "main")
    record = {
        "changed-byte": first + b"\n", "line-endings": first.replace(b"\n", b"\r\n"), "never-on-main": never,
        "merged-side-commit": side, "other-page": other_page, "not-a-comment": unreadable,
    }.get(case, first)
    path.write_bytes(record)
    rel = path.relative_to(tmp_path).as_posix()
    root: Any = tmp_path
    if case == "restored-in-keeper":
        class HeadPath(PurePosixPath):  # As in lu_machinery.ops.page_conditions, run in the checkout of main.
            def is_file(self) -> bool:
                return self.as_posix() == rel

            def read_text(self, encoding: str) -> str:
                return record.decode(encoding)

        monkeypatch.chdir(tmp_path)
        root = HeadPath()
    faults = tr.check_linked_tickets({"number": 123, "body": "Refs #14150", "files": [{"path": rel}]}, root=root)
    refused = [f"a1/lesson-05: {step} verdict must be on this PR or its page ticket" for step in VALID_VERDICTS]
    assert faults == ([] if case.startswith("restored") else refused)


def test_entrance_requires_independent_writer_even_for_staged_or_revised_readings(tmp_path: Path) -> None:
    _init_git_repo(tmp_path)
    _write_workflow(tmp_path)
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "course without an entrance")
    page = "a1/index"
    dist = tmp_path / "site/dist"
    entrance = _write_a1_index(tmp_path, dist)
    path, _ = tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE,
        could_count=0, must=[], response=_answer(tmp_path, page), root=tmp_path,
    )

    def faults() -> list[str]:
        return tr.check_all(root=tmp_path, dist=dist, base_ref="main")[0]

    assert any("writer" in fault for fault in faults())
    _git(tmp_path, "add", str(path))
    _git(tmp_path, "commit", "-m", "staged reading before publication")
    assert any("writer" in fault for fault in faults())
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "legacy receipt without writer")
    assert faults() == []
    entrance.write_text(entrance.read_text().replace("How are you?", "How are things?"))
    assert any("learner text changed" in fault for fault in faults())
    tr.record_reading(
        page, model=VALID_MODEL, tutor_sha256=VALID_TUTOR_SHA, date_str=VALID_DATE,
        could_count=0, must=[], response=_answer(tmp_path, page), root=tmp_path,
    )
    assert any("writer" in fault for fault in faults())
    data = json.loads(path.read_text())
    path.write_text(json.dumps(data | {"writer": VALID_MODEL}))
    assert any("writer" in fault for fault in faults())
    path.write_text(json.dumps(data | {"writer": VALID_ROLES["writer"]}))
    assert faults() == []


def test_text_repair_moves_the_fingerprint_of_an_old_life(tmp_path: Path) -> None:
    """Defect class: a judged mistake stays on an old life because its repair moves the fingerprint."""
    base = repair_old_life(tmp_path)
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref=base) == ([], 1)


@pytest.mark.parametrize("fault", ["no_receipt", "unlisted_sentence", "other_page"])
def test_text_repair_moves_no_fingerprint_that_its_receipt_does_not_cover(tmp_path: Path, fault: str) -> None:
    """Defect class: changed words pass on the waiting list without a receipt, beyond it, or with that of another page."""
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=repair_old_life(tmp_path, fault))
    assert len(faults) == 1 and "cannot change baseline fingerprint of bio/story" in faults[0], faults


def test_text_repair_needs_the_new_fingerprint_on_the_waiting_list(tmp_path: Path) -> None:
    """Defect class: the waiting list keeps or invents a fingerprint although the receipt is right."""
    base = repair_old_life(tmp_path)
    tr.waiting_path(tmp_path).write_text(json.dumps({"bio/story": "sha256-v2-b64:" + "A" * 43}), encoding="utf-8")
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref=base)
    assert len(faults) == 1 and "learner text changed on a pre-check public page" in faults[0], faults


def _chosen_life(root: Path) -> tuple[str, dict[str, str]]:
    """One collection, the real two-company source record and a single fresh reading."""
    from scripts.story_checks.page import read_page

    page = "bio/story"
    workflow = tr.workflow_path_for_page(page, root)
    workflow.parent.mkdir(parents=True)
    workflow.write_bytes(tr.workflow_path_for_page(page).read_bytes())
    pack = root / "plans/bio-drafts/story-sources/sources.md"
    pack.parent.mkdir(parents=True)
    pack.write_text("<!-- life: 2 -->\nA letter, page 5.")
    _init_git_repo(root)
    _git(root, "add", ".")
    _git(root, "commit", "-m", "Choose the collection")
    draft = root / "plans/bio-drafts/story"
    draft.mkdir()
    (draft / "draft.md").write_text("The letter arrived.")
    (draft / "changes.md").write_text("## Gemini Neon\nGive the year here.\n## Rework\nThe letter arrived in 1820.")
    story = _write_bio(root, "story", text="The letter arrived in 1820.", extra={
        "whats_new": {"published": "2026-12-31T04:00:00Z"},
    })
    language = root / f"site/src/data/language-checks/{page}.json"
    language.parent.mkdir(parents=True)
    language.write_text(json.dumps({"sha256": read_page(page, root).digest(), "stress": {}, "not in VESUM": {}}))
    source = root / f"site/src/data/source-checks/{page}.json"
    source.parent.mkdir(parents=True)
    source.write_bytes(subprocess.check_output(
        ["node", "--input-type=module", "-e", """
            import {addCheck, readerText} from './site/scripts/source-check.mjs';
            const [name, text] = process.argv.slice(1);
            const page = JSON.parse(text);
            const answers = readerText(page).map(({id}) => ({id, verdict:'none'}));
            let record = {page:name};
            for (const checker of ['gemini-4-neon', 'gpt-6-2-sol'])
                record = addCheck(record, {page, answers, checker, wrote:['claude-opus-5-6'], date:'2026-12-31'});
            console.log(JSON.stringify(record));
        """, page, story.read_text()], cwd=tr.ROOT, timeout=30,
    ))
    times = {step["id"]: f"2026-12-31T05:{i:02d}:00Z" for i, step in enumerate(json.loads(workflow.read_bytes())["steps"])}
    _, faults = tr.record_reading(
        page, model="gpt-6.3-astra", writer="claude-opus-5-6", tutor_sha256=VALID_TUTOR_SHA, date_str="2026-12-31",
        could_count=0, must=[], response=_answer(root, page), root=root, step_timestamps=times,
    )
    assert not faults
    return page, times


def test_chosen_life_needs_each_proof_and_no_retired_reading(tmp_path: Path) -> None:
    """A missing step, a single source reader or a stale word record must stop publication."""
    page, times = _chosen_life(tmp_path)
    path = tr.record_path(page, tmp_path)
    record = json.loads(path.read_bytes())

    def check() -> list[str]:
        return tr.check_all(root=tmp_path, no_dist=True, base_ref="main")[0]

    assert check() == []
    for sid in times:
        remaining = {k: v for k, v in times.items() if k != sid}
        path.write_text(json.dumps({**record, "step_timestamps": remaining}))
        assert any(f"missing required step '{sid}'" in f for f in check()), sid
    path.write_text(json.dumps(record))
    changes = tmp_path / "plans/bio-drafts/story/changes.md"
    saved = changes.read_text()
    changes.write_text("## Rework\nJust the reworked page.")
    assert any("Gemini Neon's letter" in fault for fault in check())
    changes.write_text(saved)
    source = tmp_path / f"site/src/data/source-checks/{page}.json"
    data = json.loads(source.read_bytes())
    data["checks"].pop()
    source.write_text(json.dumps(data))
    assert any("different companies" in fault for fault in check())
    language = tmp_path / f"site/src/data/language-checks/{page}.json"
    language.write_text('{"sha256":"old"}')
    assert any("word check" in fault for fault in check())
    fp = record["fingerprint"]
    with pytest.raises(ValueError, match="unknown workflow step"):
        tr.step_decision("teacher_reread", page=page, root=tmp_path, fingerprint=fp)
    assert tr.step_decision("review_of_record", page=page, root=tmp_path, fingerprint=fp,
                            completed={"teacher_read": (fp, None)}).action == "run"


def test_fresh_reading_cannot_clear_a_sentence_changed_after_comparison(tmp_path: Path) -> None:
    """Even another valid whole-page answer cannot replace a comparison of the new words."""
    page, times = _chosen_life(tmp_path)
    story = tr.story_source_path(page, tmp_path)
    story.write_text(story.read_text().replace("1820", "1821"))
    _, faults = tr.record_reading(
        page, model="gpt-6.3-astra", writer="claude-opus-5-6", tutor_sha256=VALID_TUTOR_SHA, date_str="2026-12-31",
        could_count=0, must=[], response=_answer(tmp_path, page), root=tmp_path, step_timestamps=times,
    )
    assert not faults
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert len(faults) == 1 and "changed or moved" in faults[0] and "1821" in faults[0]
    source = tmp_path / f"site/src/data/source-checks/{page}.json"
    source.write_bytes(subprocess.check_output(
        ["node", "--input-type=module", "-e", """
            import {addCheck, uncompared} from './site/scripts/source-check.mjs';
            const [page, record] = process.argv.slice(1).map(s => JSON.parse(s));
            const answers = uncompared(page, record).map(({id}) => ({id, verdict:'none'}));
            if (answers.length !== 1) throw Error('Expected one changed sentence');
            console.log(JSON.stringify(addCheck(record, {
                page, answers, checker:'gemini-4-neon', wrote:['claude-opus-5-6'], date:'2026-12-31'
            })));
        """, story.read_text(), source.read_text()], cwd=tr.ROOT, timeout=30,
    ))
    assert tr.check_all(root=tmp_path, no_dist=True, base_ref="main") == ([], 1)


def test_chosen_life_prepares_one_whole_reading_without_the_private_letter_input(tmp_path: Path) -> None:
    """A fresh reader must get the whole-page order, without the private tutor or the earlier findings."""
    root = tmp_path / "repo"
    page, _ = _chosen_life(root)
    tutor = tmp_path / "tutor"
    tutor.write_text("Private fixture")
    dist = root / "site/dist"
    built = dist / page / "index.html"
    built.parent.mkdir(parents=True)
    built.write_text("<main><h1>Story</h1><p>The letter arrived.</p></main>")
    out = tmp_path / "whole"
    packet = tr.prepare_reading(page, root=root, tutor_path=tutor, out_dir=out, dist=dist, skip_screenshot=True)
    assert packet["inputs"] == [str(out / "page.txt")]
    assert "The letter arrived." in (out / "page.txt").read_text()
    assert packet["fingerprint"] in Path(packet["brief"]).read_text()
    assert not (out / "tutor.md").exists()
    with pytest.raises(ValueError, match="without --parts"):
        tr.prepare_section_readings(page, root=root, tutor_path=tutor, out_dir=out, dist=dist, skip_screenshot=True)


def test_one_repair_allows_only_changed_passages_before_publication(tmp_path: Path) -> None:
    """An extra whole comparison cannot take the place of checking just the repaired sentence."""
    page, _ = _chosen_life(tmp_path)
    source = tmp_path / f"site/src/data/source-checks/{page}.json"
    record = json.loads(source.read_bytes())
    original = record["checks"][0]
    record["checks"].append(original)
    source.write_text(json.dumps(record))
    faults, _ = tr.check_all(root=tmp_path, no_dist=True, base_ref="main")
    assert any("only changed passages" in f for f in faults)
