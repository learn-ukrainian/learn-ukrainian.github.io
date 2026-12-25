"""Tests for the textbook references a plan cites."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from audit.check_plan import check_textbook_references_in_corpus


def _write_sources_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE textbooks (source_file TEXT, grade INTEGER, author TEXT)")
    conn.execute(
        "INSERT INTO textbooks (source_file, grade, author) VALUES (?, ?, ?)",
        ("10-klas-ukrmova-karaman-2018", 10, "karaman"),
    )
    conn.execute(
        "INSERT INTO textbooks (source_file, grade, author) VALUES (?, ?, ?)",
        ("11-klas-ukrajinska-mova-avramenko-2019", 11, "avramenko"),
    )
    conn.commit()
    conn.close()


def test_plan_review_rejects_unknown_textbook(tmp_path: Path) -> None:
    db_path = tmp_path / "sources.db"
    _write_sources_db(db_path)
    plan = {
        "references": [
            {"source": "Караман, 10 клас (2018)", "pages": "§76, с. 189"},
            {"source": "Неіснуючий, 9 клас (2024)", "pages": "с. 9"},
        ]
    }

    issues = check_textbook_references_in_corpus(plan, db_path)

    assert len(issues) == 1
    assert issues[0].severity == "ERROR"
    assert "Неіснуючий, 9 клас (2024)" in issues[0].message
    assert "Plan references unknown textbook" in issues[0].message


def test_plan_review_passes_with_only_in_corpus_refs(tmp_path: Path) -> None:
    db_path = tmp_path / "sources.db"
    _write_sources_db(db_path)
    plan = {
        "references": [
            {"source": "Караман, 10 клас (2018)", "pages": "§76, с. 189"},
            {"title": "Авраменко Grade 11, p.42"},
        ]
    }

    assert check_textbook_references_in_corpus(plan, db_path) == []


def test_plan_review_handles_empty_string_corpus_grade(tmp_path: Path) -> None:
    db_path = tmp_path / "sources.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE textbooks (source_file TEXT, grade TEXT, author TEXT)")
    conn.execute(
        "INSERT INTO textbooks (source_file, grade, author) VALUES (?, ?, ?)",
        ("10-klas-ukrmova-karaman-2018", "", "karaman"),
    )
    conn.commit()
    conn.close()
    plan = {"references": [{"title": "Караман Grade 10, p.179"}]}

    assert check_textbook_references_in_corpus(plan, db_path) == []


def test_plan_review_accepts_primary_school_author_aliases(tmp_path: Path) -> None:
    db_path = tmp_path / "sources.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute("CREATE TABLE textbooks (source_file TEXT, grade TEXT, author TEXT)")
    conn.executemany(
        "INSERT INTO textbooks (source_file, grade, author) VALUES (?, ?, ?)",
        [
            ("3-klas-ukrainska-mova-ponomarova-2020-1", "3", "ponomarova"),
            ("4-klas-ukrayinska-mova-varzatska-2021-1", "4", "varzatska"),
        ],
    )
    conn.commit()
    conn.close()
    plan = {
        "references": [
            {"title": "Пономарова Grade 3, p.86"},
            {"title": "Варзацька 4 клас, стор. 41"},
        ]
    }

    assert check_textbook_references_in_corpus(plan, db_path) == []
