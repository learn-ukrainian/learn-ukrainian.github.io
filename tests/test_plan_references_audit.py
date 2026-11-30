"""Smoke tests for ``scripts/audit/plan_references_audit``.

The audit is deterministic against ``data/sources.db`` + plan YAMLs;
these tests exercise the resolver logic on synthetic fixtures so the
production DB is not needed.

Run: ``.venv/bin/pytest tests/test_plan_references_audit.py -v``
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from audit import plan_references_audit
from audit.plan_references_audit import (
    DEFAULT_TRACKS,
    PAGED_CITATION_RE,
    PLAN_AUDIT_LEVEL_MISMATCH_THRESHOLDS,
    Citation,
    _audit_citation,
    _classify_level_mismatch,
    _collect,
    _extract_citations,
    _parse_tracks,
    _source_files_for,
)


@pytest.fixture
def fake_db(tmp_path: Path) -> Path:
    db = tmp_path / "fake_sources.db"
    conn = sqlite3.connect(str(db))
    conn.executescript(
        """
        CREATE TABLE textbooks (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source_file TEXT NOT NULL DEFAULT '',
            grade TEXT DEFAULT '',
            author TEXT DEFAULT '',
            author_uk TEXT DEFAULT '',
            char_count INTEGER DEFAULT 0
        );
        """
    )
    rows = [
        # year-suffix textbook
        (
            "4-klas-ukrayinska-mova-zaharijchuk-2021-1_s0162",
            "Сторінка 100",
            "Зворотні дієслова закінчуються на -ся. Вмиватися, "
            "одягатися, чесатися.",
            "4-klas-ukrayinska-mova-zaharijchuk-2021-1",
            "4",
            "zaharijchuk",
            "Захарійчук",
        ),
        # no-year-suffix textbook (legacy ingest left author empty;
        # post-migration the orphan back-fill still populates author_uk
        # via source_file pattern)
        (
            "4-klas-ukrmova-zaharijchuk_s0050",
            "Сторінка 50",
            "Іменник позначає предмет.",
            "4-klas-ukrmova-zaharijchuk",
            "4",
            "",
            "Захарійчук",
        ),
        # Grade 10 textbook for level-mismatch + topic-mismatch cases
        (
            "10-klas-ukrmova-karaman-2018_s0176",
            "Сторінка 99",
            "Запозичена лексика із тюркських мов: кинджал, орда, отаман.",
            "10-klas-ukrmova-karaman-2018",
            "10",
            "karaman",
            "Караман",
        ),
    ]
    conn.executemany(
        "INSERT INTO textbooks (chunk_id, title, text, source_file, "
        "grade, author, author_uk) VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()
    return db


def test_paged_citation_regex_matches_canonical_form():
    text = "Some prose Караман Grade 10, p.179 trailing"
    m = PAGED_CITATION_RE.search(text)
    assert m is not None
    assert m.group(1) == "Караман"
    assert m.group(2) == "10"
    assert m.group(3) == "179"


def test_paged_citation_regex_accepts_ukrainian_s_dot():
    text = "Варзацька Grade 4, с. 38 — повна таблиця"
    m = PAGED_CITATION_RE.search(text)
    assert m is not None
    assert m.group(1) == "Варзацька"
    assert m.group(3) == "38"


def test_level_mismatch_thresholds():
    assert _classify_level_mismatch("a2", 10) is True
    assert _classify_level_mismatch("a2", 9) is False
    assert _classify_level_mismatch("b1", 10) is False
    assert _classify_level_mismatch("b1", 11) is True


def test_level_mismatch_uses_per_track_threshold_table():
    """The threshold table is the single source of truth: B1 with
    Grade 10 must NOT flag (B1 threshold is 11), while A2 with Grade 10
    DOES flag (A2 threshold is 10)."""
    assert PLAN_AUDIT_LEVEL_MISMATCH_THRESHOLDS["a2"] == 10
    assert PLAN_AUDIT_LEVEL_MISMATCH_THRESHOLDS["b1"] == 11
    assert _classify_level_mismatch("a2", 10) is True
    assert _classify_level_mismatch("b1", 10) is False
    assert _classify_level_mismatch("b1", 11) is True
    assert _classify_level_mismatch("b2", 10) is False
    # Unknown track defaults to never-flag (defensive).
    assert _classify_level_mismatch("seminars", 11) is False


def test_source_files_for_cyrillic_query_finds_both_files(fake_db: Path):
    """The Cyrillic-native matcher resolves both the dated and undated
    source_files when their author_uk = 'Захарійчук' and grade = '4'."""
    with sqlite3.connect(str(fake_db)) as conn:
        conn.row_factory = sqlite3.Row
        files = _source_files_for(conn, "Захарійчук", 4)
    assert "4-klas-ukrmova-zaharijchuk" in files
    assert "4-klas-ukrayinska-mova-zaharijchuk-2021-1" in files


def test_source_files_for_canonicalizes_spelling_variants(fake_db: Path):
    """Литвінова → Літвінова canonicalization in the audit's matcher."""
    # Insert a Літвінова grade-7 row inline (the fake_db fixture covers
    # only Захарійчук + Караман; this test extends it).
    with sqlite3.connect(str(fake_db)) as conn:
        conn.execute(
            "INSERT INTO textbooks "
            "(chunk_id, title, text, source_file, grade, author, author_uk) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                "7-klas-ukrmova-litvinova-2024_s0055",
                "Сторінка 51",
                "Лексика. Прочитайте.",
                "7-klas-ukrmova-litvinova-2024",
                "7",
                "litvinova",
                "Літвінова",
            ),
        )
        conn.commit()
        conn.row_factory = sqlite3.Row
        primary = _source_files_for(conn, "Літвінова", 7)
        variant = _source_files_for(conn, "Литвінова", 7)
    assert primary == variant
    assert "7-klas-ukrmova-litvinova-2024" in primary


def test_audit_citation_topic_mismatch(fake_db: Path):
    cite = Citation(
        plan_slug="my-morning",
        level="a2",
        raw="Караман Grade 10, p.176",
        author="Караман",
        grade=10,
        page=176,
        field_source="references",
        ref_index=0,
    )
    plan_text = (
        "Моє ранкове життя зворотні дієслова вмиватися одягатися "
        "чистити зуби сніданок"
    )
    with sqlite3.connect(str(fake_db)) as conn:
        conn.row_factory = sqlite3.Row
        finding = _audit_citation(cite, plan_text, conn)
    # Plan is about morning reflexive verbs; chunk is about Turkic loanwords.
    assert finding.mode == "TOPIC_MISMATCH"
    assert "тюркських" in finding.chunk_preview or "Запозичена" in finding.chunk_preview


def test_audit_citation_ok_when_topic_matches(fake_db: Path):
    cite = Citation(
        plan_slug="my-morning",
        level="a2",
        raw="Захарійчук Grade 4, p.162",
        author="Захарійчук",
        grade=4,
        page=162,
        field_source="references",
        ref_index=0,
    )
    plan_text = (
        "Моє ранкове життя: зворотні дієслова, вмиватися, "
        "одягатися, чесатися — на -ся."
    )
    with sqlite3.connect(str(fake_db)) as conn:
        conn.row_factory = sqlite3.Row
        finding = _audit_citation(cite, plan_text, conn)
    assert finding.mode == "OK", (finding.mode, finding.detail, finding.overlap)


def test_audit_citation_unknown_author_for_uncatalogued_name(fake_db: Path):
    """An author absent from CANONICAL_TRANSLITS flags UNKNOWN_AUTHOR.

    Previously this test exercised the SUGGESTED_TRANSLITS path with
    `Літвінова`, but those entries have since been promoted into
    CANONICAL_TRANSLITS — a fictional name preserves the regression on
    the UNKNOWN_AUTHOR mode.
    """
    cite = Citation(
        plan_slug="euphony",
        level="a2",
        raw="Неіснуючий Grade 5, p.174",
        author="Неіснуючий",
        grade=5,
        page=174,
        field_source="references",
        ref_index=0,
    )
    with sqlite3.connect(str(fake_db)) as conn:
        conn.row_factory = sqlite3.Row
        finding = _audit_citation(cite, "Милозвучність", conn)
    assert finding.mode == "UNKNOWN_AUTHOR"


def test_audit_citation_ghost_page(fake_db: Path):
    cite = Citation(
        plan_slug="my-morning",
        level="a2",
        raw="Захарійчук Grade 4, p.999",
        author="Захарійчук",
        grade=4,
        page=999,
        field_source="references",
        ref_index=0,
    )
    with sqlite3.connect(str(fake_db)) as conn:
        conn.row_factory = sqlite3.Row
        finding = _audit_citation(cite, "ранок", conn)
    assert finding.mode == "GHOST_PAGE"


def test_audit_citation_ghost_source(fake_db: Path):
    # Add a Міщенко row at Grade 7 so the author IS in the corpus, just
    # not at Grade 4 — this is the GHOST_SOURCE semantic.
    with sqlite3.connect(str(fake_db)) as conn:
        conn.execute(
            "INSERT INTO textbooks (chunk_id, title, text, source_file, "
            "grade, author, author_uk) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                "7-klas-ukrmova-mishhenko-2024_s0050",
                "Сторінка 50",
                "Фразеологізми.",
                "7-klas-ukrmova-mishhenko-2024",
                "7",
                "mishhenko",
                "Міщенко",
            ),
        )
        conn.commit()

    cite = Citation(
        plan_slug="x",
        level="a2",
        raw="Міщенко Grade 4, p.10",
        author="Міщенко",
        grade=4,
        page=10,
        field_source="references",
        ref_index=0,
    )
    with sqlite3.connect(str(fake_db)) as conn:
        conn.row_factory = sqlite3.Row
        finding = _audit_citation(cite, "test plan text", conn)
    # Міщенко exists in textbooks.author_uk (Grade 7) but not Grade 4.
    assert finding.mode == "GHOST_SOURCE"


def test_core_a1_refused(tmp_path: Path, fake_db: Path, capsys) -> None:
    """Defect class: a legacy tool reads obsolete core A1 input."""
    from scripts.build.v7_build import core_a1_refusal

    assert "a1" not in DEFAULT_TRACKS
    assert "a1" not in PLAN_AUDIT_LEVEL_MISMATCH_THRESHOLDS

    for raw_tracks, expected_level in (
        ("a1", "a1"),
        ("a1,a2", "a1"),
        ("A1", "a1"),
        ("a1-v1", "a1-v1"),
        ("folk/../a1", "folk/../a1"),
    ):
        rc = plan_references_audit.main(["--tracks", raw_tracks])
        assert rc == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        expected = core_a1_refusal(expected_level, "all", tool="plan_references_audit")
        assert expected is not None
        assert captured.err.strip() == expected

    a1_plan = tmp_path / "plans" / "a1" / "my-morning.yaml"
    a1_plan.parent.mkdir(parents=True)
    a1_plan.write_text(
        "level: A1\ncontent_outline:\n  - section: Intro\n    points:\n      - 'Захарійчук Grade 4, p.162'\n",
        encoding="utf-8",
    )
    meta_a1 = tmp_path / "arbitrary.yaml"
    meta_a1.write_text(
        "module: a1-001\ncontent_outline:\n  - section: Intro\n    points:\n      - 'Захарійчук Grade 4, p.162'\n",
        encoding="utf-8",
    )
    bundle_a1 = tmp_path / "bundle.yaml"
    bundle_a1.write_text(
        "modules:\n  - level: A1\ncontent_outline:\n  - section: Intro\n    points:\n      - 'Захарійчук Grade 4, p.162'\n",
        encoding="utf-8",
    )
    a2_plan = tmp_path / "plans" / "a2" / "aspect-concept.yaml"
    a2_plan.parent.mkdir(parents=True)
    a2_plan.write_text(
        "level: A2\ncontent_outline:\n  - section: Intro\n    points:\n      - 'Захарійчук Grade 4, p.162'\n",
        encoding="utf-8",
    )

    with sqlite3.connect(str(fake_db)) as conn:
        for call in (
            lambda: _parse_tracks("a1"),
            lambda: _collect("a1"),
            lambda: _classify_level_mismatch("a1", 7),
            lambda: _extract_citations(a2_plan, "a1"),
            lambda: _extract_citations(a1_plan, "a2"),
            lambda: _extract_citations(meta_a1, "a2"),
            lambda: _extract_citations(bundle_a1, "a2"),
            lambda: _audit_citation(
                Citation("my-morning", "a1", "Захарійчук Grade 4, p.162", "Захарійчук", 4, 162, "content_outline", 0),
                "ранок",
                conn,
            ),
        ):
            with pytest.raises(ValueError, match="plan_references_audit: refused"):
                call()

    extracted = _extract_citations(a2_plan, "a2")
    assert len(extracted) == 1
    assert extracted[0].field_source == "content_outline"
