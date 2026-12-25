"""Tests for teacher_read exercise feedback, A1 --parts briefs, and HandwritingGuide capital checks."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts.review import teacher_read as tr


def _astro_encode(value: object) -> list[object]:
    """Encode a Python value in Astro's serialized [type, payload] island prop format."""
    if isinstance(value, list):
        return [1, [_astro_encode(item) for item in value]]
    if isinstance(value, dict):
        return [0, {k: _astro_encode(v) for k, v in value.items()}]
    return [0, value]


def _island(name: str, props: dict[str, object]) -> str:
    encoded = {k: _astro_encode(v) for k, v in props.items()}
    opts = json.dumps({"name": name, "value": True}, ensure_ascii=False)
    props_json = json.dumps(encoded, ensure_ascii=False)
    return f"<astro-island opts='{opts}' props='{props_json}'></astro-island>"


def _write_a1_fixture(
    root: Path,
    dist: Path,
    *,
    number: int = 1,
    body_html: str,
    teaches: str = "letters; handwriting",
) -> Path:
    nn = f"{number:02d}"
    course_dir = root / "plans/a1-course"
    course_dir.mkdir(parents=True, exist_ok=True)
    (course_dir / "lessons.tsv").write_text(
        "lesson\tunit\tunit_title\tclosed_set\texample\ttitle\tkind\tteaches\n"
        f"{number}\t1\tLetters and first conversations\t\tМама тут. Тато там?\tHello!\tlesson\t{teaches}\n",
        encoding="utf-8",
    )
    (course_dir / "words.tsv").write_text(
        "lesson\tword\tstressed\tenglish\tstatus\tfirst_met\n",
        encoding="utf-8",
    )
    (root / f"site/src/data/a1/lessons/lesson-{nn}").mkdir(parents=True, exist_ok=True)
    (root / f"site/src/data/a1/lessons/lesson-{nn}/lesson.ts").write_text("export {};\n", encoding="utf-8")
    html_path = dist / f"a1/lesson-{nn}/index.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(
        f"<!doctype html><html><body><main><h1>Lesson {number}</h1>{body_html}</main></body></html>",
        encoding="utf-8",
    )
    return html_path


def test_page_txt_shows_feedback_for_order_group_sort_match_up_syllables_and_quiz(tmp_path: Path) -> None:
    """Defect class: page.txt drops exercise feedback for Order, GroupSort, MatchUpAloud, CountSyllables, or Quiz explanation."""
    # Exact Lesson 1 prop shapes from site/src/data/a1/lessons/lesson-01/lesson.ts.
    order_props: dict[str, object] = {
        "isUkrainian": False,
        "instruction": "Put the conversation in order.",
        "items": ["Мене́ зва́ти …", "До́брий день!", "Ду́же приє́мно!", "Як вас зва́ти?"],
        "correct_order": [1, 3, 0, 2],
        "explanation": "The greeting comes first, then the question, the name and “Nice to meet you!”",
        "sounds": {
            "Мене́ зва́ти …": "/audio/a1/lesson-01/mene-zvaty.mp3",
            "До́брий день!": "/audio/a1/lesson-01/dobryi-den.mp3",
            "Ду́же приє́мно!": "/audio/a1/lesson-01/duzhe-pryiemno.mp3",
            "Як вас зва́ти?": "/audio/a1/lesson-01/yak-vas-zvaty.mp3",
        },
    }
    group_sort_props: dict[str, object] = {
        "englishOnly": True,
        "instruction": "Tap each word, then choose its group.",
        "groups": {
            "Family": [
                {"text": "ма́ма", "why": "ма́ма means “mum”."},
                {"text": "та́то", "why": "та́то means “dad”."},
            ],
            "Places": [
                {"text": "апте́ка", "why": "апте́ка means “pharmacy”."},
            ],
        },
        "sounds": {
            "ма́ма": "/audio/a1/lesson-01/mama.mp3",
            "та́то": "/audio/a1/lesson-01/tato.mp3",
            "апте́ка": "/audio/a1/lesson-01/apteka.mp3",
        },
    }
    match_up_props: dict[str, object] = {
        "instruction": "Tap each phrase, then its meaning.",
        "pairs": [
            {
                "left": "Приві́т!",
                "right": "Hi!",
                "why": "Приві́т! is a casual “hi” for friends and family.",
            },
            {
                "left": "До́брий день!",
                "right": "Hello! Good afternoon!",
                "why": "До́брий день! is a polite daytime greeting.",
            },
        ],
        "sounds": {
            "Приві́т!": "/audio/a1/lesson-01/pryvit.mp3",
            "До́брий день!": "/audio/a1/lesson-01/dobryi-den.mp3",
        },
    }
    syllables_props: dict[str, object] = {
        "isUkrainian": False,
        "instruction": "Listen and count the syllables.",
        "items": [
            {
                "word": "ка́ва",
                "translation": "coffee",
                "correct": 2,
                "explanation": "ка-ва has two vowels, so two syllables.",
                "sound": {"url": "/audio/a1/lesson-01/kava.mp3", "text": "ка́ва"},
            }
        ],
        "maxCount": 4,
    }
    quiz_explanation_props: dict[str, object] = {
        "englishOnly": True,
        "instruction": "Choose the right answer.",
        "questions": [
            {
                "question": "Which word means “yes”?",
                "options": [
                    {"text": "так", "correct": True},
                    {"text": "ні", "correct": False},
                ],
                "explanation": "так means “yes”; ні means “no”.",
            }
        ],
    }

    html_path = _write_a1_fixture(
        tmp_path,
        tmp_path / "site/dist",
        body_html=(
            _island("Order", order_props)
            + _island("GroupSort", group_sort_props)
            + _island("MatchUpAloud", match_up_props)
            + _island("CountSyllables", syllables_props)
            + _island("Quiz", quiz_explanation_props)
        ),
    )
    rendered = tr._render_readable_page_txt(html_path)

    assert (
        "- Put in order: До́брий день! → Як вас зва́ти? → Мене́ зва́ти … → Ду́же приє́мно! "
        "(feedback: The greeting comes first, then the question, the name and “Nice to meet you!”)"
    ) in rendered
    assert "- ма́ма (feedback: ма́ма means “mum”.)" in rendered
    assert "- та́то (feedback: та́то means “dad”.)" in rendered
    assert "- апте́ка (feedback: апте́ка means “pharmacy”.)" in rendered
    assert "- Match: Приві́т! = Hi! (feedback: Приві́т! is a casual “hi” for friends and family.)" in rendered
    assert "- Match: До́брий день! = Hello! Good afternoon! (feedback: До́брий день! is a polite daytime greeting.)" in rendered
    assert "- Count syllables: ка́ва (coffee) -> 2 (feedback: ка-ва has two vowels, so two syllables.)" in rendered
    assert "(feedback: так means “yes”; ні means “no”.)" in rendered


def test_prepare_parts_omits_brief_whole_for_a1_lessons_and_keeps_it_for_bio_and_hist(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Defect class: prepare --parts writes unused brief-whole.md for A1 lessons, breaks start --parts, or drops it for bio/hist."""
    repo = tmp_path / "repo"
    dist = repo / "site/dist"
    tutor = tmp_path / "tutor.md"
    tutor.write_text("Tutor text\n", encoding="utf-8")

    # 1. A1 lesson: prepare --parts writes only brief-part-*.md and omits brief-whole.md and manifest['whole'].
    _write_a1_fixture(
        repo,
        dist,
        number=1,
        body_html=(
            "<section><h2>1. Your first words</h2><p>Приві́т</p></section>"
            "<section><h2>2. The alphabet</h2><p>Абе́тка</p></section>"
        ),
    )
    a1_out = tmp_path / "pkt-a1"
    a1_manifest = tr.prepare_section_readings(
        "a1/lesson-01",
        out_dir=a1_out,
        tutor_path=tutor,
        max_parts=4,
        root=repo,
        dist=dist,
        skip_screenshot=True,
    )
    assert "whole" not in a1_manifest
    assert not (a1_out / "brief-whole.md").exists()
    assert len(a1_manifest["parts"]) == 2
    assert all(Path(part["brief"]).is_file() for part in a1_manifest["parts"])

    # start --parts on an A1 lesson launches only the part briefs (no KeyError on missing 'whole').
    starter = tmp_path / "start-task.py"
    starter.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
    launched: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        launched.append(cmd)
        return subprocess.CompletedProcess(cmd, 0)

    with patch.object(tr.subprocess, "run", side_effect=fake_run):
        code, start_manifest = tr.start_reading(
            "a1/lesson-01",
            out_dir=tmp_path / "start-a1",
            tutor_path=tutor,
            starter_path=starter,
            parts=True,
            root=repo,
            dist=dist,
            skip_screenshot=True,
        )
    assert code == 0
    assert "whole" not in start_manifest
    assert len(launched) == len(start_manifest["parts"])

    # 2. Biography and history pages still keep brief-whole.md and manifest['whole'].
    for page, rel_json, payload in (
        (
            "bio/test-person",
            "site/src/data/bio/entries/test-person/entry.json",
            {"published": True, "title": "Тест", "chapters": [{"paragraphs": [{"n": 1, "text": ["Текст."]}]}]},
        ),
        (
            "hist/test-event",
            "site/src/data/history/lessons/test-event/lesson.json",
            {"published": True, "title": "Подія", "sections": [{"title": "Частина", "blocks": []}]},
        ),
    ):
        src = repo / rel_json
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        html_file = dist / page / "index.html"
        html_file.parent.mkdir(parents=True, exist_ok=True)
        html_file.write_text(
            "<!doctype html><html><body><main><h1>Заголовок</h1>"
            "<section><h2>Розділ 1</h2><p>Український текст.</p></section>"
            "<section><h2>Розділ 2</h2><p>Ще текст.</p></section>"
            "</main></body></html>",
            encoding="utf-8",
        )
        out_dir = tmp_path / f"pkt-{page.replace('/', '-')}"
        manifest = tr.prepare_section_readings(
            page,
            out_dir=out_dir,
            tutor_path=tutor,
            root=repo,
            dist=dist,
            skip_screenshot=True,
        )
        assert "whole" in manifest
        assert (out_dir / "brief-whole.md").is_file()
        assert Path(manifest["whole"]["brief"]) == out_dir / "brief-whole.md"

    # 3. CLI --parts help text reflects that brief-whole.md is only for non-A1-lesson pages.
    with pytest.raises(SystemExit) as exc_info:
        tr.build_parser().parse_args(["prepare", "--help"])
    assert exc_info.value.code == 0
    prepare_help = " ".join(re.sub(r"-\n\s+", "-", capsys.readouterr().out).split())
    assert "brief-whole.md for non-A1-lesson pages" in prepare_help


def test_check_a1_handwriting_guide_reads_capital_and_errors_on_missing_field(tmp_path: Path) -> None:
    """Defect class: check_a1_lesson_html reads wrong HandwritingGuide key 'upper' instead of real 'capital' or ignores missing field."""
    # Exact LetterGuide shape produced by letterGuides('А', 'М', 'Т', 'О') in Lesson 1.
    real_guide: dict[str, object] = {
        "letters": [
            {
                "capital": "А",
                "small": "а",
                "capitalText": "A small hook on the writing line, up to the top line, straight down.",
                "smallText": "Start at the upper right, close the oval.",
                "next": "м",
                "joinText": "The last stroke of а becomes the hook of м.",
                "mistakeText": "With an open top, а looks like и.",
            },
            {
                "capital": "М",
                "small": "м",
                "capitalText": "Starts with the same hook as А.",
                "smallText": "The same path, only as high as the middle line.",
                "next": "а",
                "joinText": "The last stroke of м runs up to the top of а.",
                "mistakeText": "м has sharp points.",
            },
        ],
        "words": ["мама", "тато"],
    }
    handwriting_practice: dict[str, object] = {
        "lines": ["А а", "М м", "мама"],
        "copy": "мама",
        "guided": True,
        "instruction": "Trace the letters.",
    }
    syllables_untaught: dict[str, object] = {
        "isUkrainian": False,
        "instruction": "Count syllables.",
        "items": [
            {"word": "ма́ма", "translation": "mum", "correct": 2},
            {"word": "мо́ре", "translation": "sea", "correct": 2},
        ],
    }

    # With only HandwritingGuide teaching vowel А (real 'capital' field), CountSyllables accepts ма́ма and flags untaught О, Е in мо́ре.
    html_real = _write_a1_fixture(
        tmp_path / "real",
        tmp_path / "real/site/dist",
        number=1,
        body_html=(
            "<p>In italics, <em>а</em> and <em>м</em> lean right.</p>"
            + _island("HandwritingGuide", real_guide)
            + _island("Handwriting", handwriting_practice)
            + _island("CountSyllables", syllables_untaught)
        ),
    )
    faults_real = tr.check_a1_lesson_html(html_real, 1, root=tmp_path / "real")
    assert len(faults_real) == 1
    assert "мо́ре" in faults_real[0]
    assert "Е, О" in faults_real[0]
    assert "ма́ма" not in faults_real[0]

    # Missing 'capital' (e.g. old invented 'upper' key) MUST report an error, never silence.
    broken_guide: dict[str, object] = {
        "letters": [
            {
                "upper": "А",
                "small": "а",
                "capitalText": "Hook.",
                "smallText": "Oval.",
                "next": "м",
                "joinText": "Join.",
                "mistakeText": "Mistake.",
            }
        ],
        "words": ["мама", "тато"],
    }
    html_missing_capital = _write_a1_fixture(
        tmp_path / "missing-capital",
        tmp_path / "missing-capital/site/dist",
        number=1,
        body_html=(
            "<p>In italics, <em>а</em> leans right.</p>"
            + _island("HandwritingGuide", broken_guide)
            + _island("Handwriting", handwriting_practice)
        ),
    )
    faults_missing = tr.check_a1_lesson_html(html_missing_capital, 1, root=tmp_path / "missing-capital")
    assert any("HandwritingGuide" in f and "capital" in f for f in faults_missing), faults_missing

    # Missing 'letters' list altogether on HandwritingGuide MUST also report an error, never silence.
    html_missing_letters = _write_a1_fixture(
        tmp_path / "missing-letters",
        tmp_path / "missing-letters/site/dist",
        number=1,
        body_html=(
            "<p>In italics, <em>а</em> leans right.</p>"
            + _island("HandwritingGuide", {"words": ["мама", "тато"]})
            + _island("Handwriting", handwriting_practice)
        ),
    )
    faults_no_letters = tr.check_a1_lesson_html(html_missing_letters, 1, root=tmp_path / "missing-letters")
    assert any("HandwritingGuide" in f and "letters" in f for f in faults_no_letters), faults_no_letters
