"""Tests for the read-only learner textbook exclusion audit (#13291 AC-05)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from scripts.projects.open_model_data import learner_textbook_exclusion as audit


def _make_sources_db(path: Path, *, rows: list[tuple[str, str, str, str]], sections: list[tuple[str, str, int]] = ()) -> Path:
    """Create a minimal synthetic sources.db fixture."""
    conn = sqlite3.connect(path)
    try:
        conn.execute(
            "CREATE TABLE textbooks ("
            "id INTEGER PRIMARY KEY, chunk_id TEXT, title TEXT, text TEXT, "
            "source_file TEXT, grade TEXT, author TEXT, char_count INTEGER, "
            "parent_section_id TEXT, author_uk TEXT, subject TEXT)"
        )
        conn.execute(
            "CREATE TABLE textbook_sections ("
            "section_id TEXT PRIMARY KEY, source_file TEXT, grade INTEGER, "
            "section_title TEXT, section_number TEXT, page_start INTEGER, "
            "page_end INTEGER, chunk_count INTEGER, full_text TEXT)"
        )
        for idx, (chunk_id, source_file, grade, subject) in enumerate(rows, 1):
            conn.execute(
                "INSERT INTO textbooks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (idx, chunk_id, "Title", "Sample text", source_file, grade, "", 11, "", "", subject),
            )
        for section_id, source_file, grade in sections:
            conn.execute(
                "INSERT INTO textbook_sections VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (section_id, source_file, grade, "Sec", "1", 1, 2, 1, "Section text"),
            )
        conn.commit()
    finally:
        conn.close()
    return path


def _scaffold_repo(tmp_path: Path) -> Path:
    """Create a minimal repository layout with owned-rights.yaml and open_model_data trees."""
    (tmp_path / "registry" / "sources").mkdir(parents=True)
    (tmp_path / "registry" / "sources" / "owned-rights.yaml").write_text(
        "schema: 1\n"
        "sources:\n"
        "  owned-oho-a1-workbook:\n"
        "    rights: owned_cite_only\n"
        "  owned-yabluko-advanced:\n"
        "    rights: owned_cite_only\n"
        "  owned-audio-only:\n"
        "    rights: owned_cite_only\n",
        encoding="utf-8",
    )
    (tmp_path / "registry" / "projects" / "open_model_data" / "dataset").mkdir(parents=True)
    (tmp_path / "registry" / "projects" / "open_model_data" / "contracts").mkdir(parents=True)
    (tmp_path / "data" / "projects" / "open_model_data" / "dataset").mkdir(parents=True)
    return tmp_path


def test_clean_open_dataset_reports_zero_violations_and_checksums(tmp_path: Path) -> None:
    """Defect class: clean dataset triggers false positives or omits file counts, exclusions, or SHA-256 checksums."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[
            ("owned-oho-a1-workbook_p1", "owned-oho-a1-workbook", "", "owned_reference"),
            ("ulp-1-00_c1", "ulp-1-00-lesson-notes", "", "lexicon"),
            ("5-klas-ukrmova_c1", "5-klas-ukrmova-avramenko-2022", "5", "ukrmova"),
        ],
        sections=[("sec_owned_1", "owned-oho-a1-workbook", 0)],
    )
    manifest = repo / "registry" / "projects" / "open_model_data" / "dataset" / "manifest.json"
    dataset = repo / "data" / "projects" / "open_model_data" / "dataset" / "records.jsonl"
    schema = repo / "registry" / "projects" / "open_model_data" / "contracts" / "v1.schema.json"
    manifest.write_text(
        json.dumps({"outputs": {"records": "data/projects/open_model_data/dataset/records.jsonl"}}),
        encoding="utf-8",
    )
    dataset.write_text(
        json.dumps({"source_file": "5-klas-ukrmova-avramenko-2022", "chunk_id": "5-klas-ukrmova_c1"}) + "\n",
        encoding="utf-8",
    )
    schema.write_text('{"type": "object"}\n', encoding="utf-8")

    rc = audit.main(["--sources-db", str(db), "--repo-root", str(repo), "--json"])
    assert rc == 0

    report = audit.run_exclusion_audit(sources_db=db, repo_root=repo)
    assert report["clean"] is True
    assert report["violations_count"] == 0
    assert report["files_compared_count"] == 2
    assert report["dataset_jsonl_compared_count"] == 1
    assert report["manifests_compared_count"] == 1
    assert report["rows_scanned_total"] == 1
    assert report["files_excluded_count"] == 1
    assert report["excluded_files"][0]["reason"] == "non_dataset_registry_subdir:contracts"
    assert len(report["excluded_files"][0]["sha256"]) == 64
    assert all(len(c["sha256"]) == 64 for c in report["compared_files"])
    assert len(report["report_sha256"]) == 64


@pytest.mark.parametrize(
    ("bad_row", "expected_kind"),
    [
        ({"source_file": "owned-oho-a1-workbook", "text": "example"}, "source_file"),
        ({"source_metadata": {"chunk_id": "owned-oho-a1-workbook_p1"}, "text": "x"}, "chunk_id"),
        ({"section_id": "sec_owned_1", "text": "x"}, "section_id"),
    ],
)
def test_learner_textbook_in_dataset_fails_closed_with_exit_1(
    tmp_path: Path,
    bad_row: dict,
    expected_kind: str,
) -> None:
    """Defect class: a learner textbook row leaks into an open dataset JSONL and goes undetected (AC-05)."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[
            ("owned-oho-a1-workbook_p1", "owned-oho-a1-workbook", "", "owned_reference"),
            ("5-klas-ukrmova_c1", "5-klas-ukrmova-avramenko-2022", "5", "ukrmova"),
        ],
        sections=[("sec_owned_1", "owned-oho-a1-workbook", 0)],
    )
    dataset = repo / "data" / "projects" / "open_model_data" / "dataset" / "leaked.jsonl"
    dataset.write_text(json.dumps(bad_row) + "\n", encoding="utf-8")

    rc = audit.main(["--sources-db", str(db), "--repo-root", str(repo)])
    assert rc == 1

    report = audit.run_exclusion_audit(sources_db=db, repo_root=repo)
    assert report["clean"] is False
    assert report["violations_count"] == 1
    kinds = {m["match_kind"] for m in report["violations"][0]["matches"]}
    assert expected_kind in kinds


def test_learner_textbook_in_dataset_manifest_fails_closed(tmp_path: Path) -> None:
    """Defect class: a learner textbook is named in an exported dataset manifest and goes undetected."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[("owned-yabluko_c1", "owned-yabluko-advanced", "", "owned_reference")],
    )
    manifest = repo / "registry" / "projects" / "open_model_data" / "dataset" / "manifest.json"
    manifest.write_text(json.dumps({"sources": ["owned-yabluko-advanced"]}), encoding="utf-8")

    report = audit.run_exclusion_audit(sources_db=db, repo_root=repo)
    assert report["clean"] is False
    assert report["violations_count"] == 1
    assert report["violations"][0]["matches"][0]["source_file"] == "owned-yabluko-advanced"


def test_upstream_exclusion_config_is_not_misclassified_as_contamination_and_surfaces_gaps(tmp_path: Path) -> None:
    """Defect class: explicit exclusion lists cause false-positive contamination or hide incomplete exclusion lists."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[
            ("ulp-1_c1", "ulp-1-00-lesson-notes", "", "lexicon"),
            ("owned-oho_c1", "owned-oho-a1-workbook", "", "owned_reference"),
        ],
    )
    profiles = repo / "registry" / "projects" / "open_model_data" / "profiles"
    profiles.mkdir(parents=True)
    (profiles / "public_external_full_corpus_v1.json").write_text(
        json.dumps(
            {
                "sources": [
                    {
                        "source_family": "public_textbooks",
                        "adapter": {"exclude": {"column": "source_file", "values": ["ulp-1-00-lesson-notes"]}},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    sources_dir = repo / "registry" / "projects" / "open_model_data" / "sources"
    sources_dir.mkdir(parents=True)
    (sources_dir / "holdings_manifest.yaml").write_text(
        "holdings:\n"
        "  - id: textbook_sections\n"
        "    selection: SELECT * FROM textbook_sections ORDER BY section_id\n",
        encoding="utf-8",
    )

    report = audit.run_exclusion_audit(sources_db=db, repo_root=repo)
    assert report["clean"] is True
    obs_kinds = {o["kind"] for o in report["upstream_config_observations"]}
    assert obs_kinds == {"incomplete_profile_exclude_list", "unfiltered_textbook_sections_selection"}


def test_missing_sources_db_fails_with_exit_2_without_creating_files(tmp_path: Path) -> None:
    """Defect class: read-only audit silently creates an empty SQLite file or returns 0 when sources.db is missing."""
    missing = tmp_path / "does_not_exist.db"
    rc = audit.main(["--sources-db", str(missing), "--repo-root", str(tmp_path)])
    assert rc == 2
    assert not missing.exists()


def test_missing_open_model_data_dirs_fails_closed_with_exit_2(tmp_path: Path) -> None:
    """Defect class: audit returns exit 0 CLEAN when both open_model_data directories are absent."""
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[("owned-oho_c1", "owned-oho-a1-workbook", "", "owned_reference")],
    )
    empty_repo = tmp_path / "empty_repo"
    empty_repo.mkdir()
    rc = audit.main(["--sources-db", str(db), "--repo-root", str(empty_repo)])
    assert rc == 2


def test_active_holding_or_profile_inclusion_of_learner_textbook_is_flagged(tmp_path: Path) -> None:
    """Defect class: learner textbook included in an active holding or non-excluded profile section goes undetected."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[("owned-oho_c1", "owned-oho-a1-workbook", "", "owned_reference")],
    )
    sources_dir = repo / "registry" / "projects" / "open_model_data" / "sources"
    sources_dir.mkdir(parents=True)
    (sources_dir / "holdings_manifest.yaml").write_text(
        "holdings:\n"
        "  - id: leaked_holding\n"
        "    components: [C1]\n"
        "    selection: SELECT * FROM textbooks WHERE source_file = 'owned-oho-a1-workbook'\n",
        encoding="utf-8",
    )
    report = audit.run_exclusion_audit(sources_db=db, repo_root=repo)
    assert report["clean"] is False
    assert report["violations_count"] == 1
    assert report["violations"][0]["matches"][0]["match_kind"] == "active_holding_reference"


def test_missing_data_dir_or_missing_named_dataset_fails_with_exit_2(tmp_path: Path) -> None:
    """Defect class: missing data dir or manifest-named dataset missing on disk yields CLEAN exit 0 (F1)."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[("owned-oho_c1", "owned-oho-a1-workbook", "", "owned_reference")],
    )
    manifest = repo / "registry" / "projects" / "open_model_data" / "dataset" / "manifest.json"
    manifest.write_text(
        json.dumps({"outputs": {"records": "data/projects/open_model_data/dataset/missing.jsonl"}}),
        encoding="utf-8",
    )
    assert audit.main(["--sources-db", str(db), "--repo-root", str(repo)]) == 2

    # Also fail closed when data/projects/open_model_data itself is absent.
    (repo / "data" / "projects" / "open_model_data" / "dataset").rmdir()
    (repo / "data" / "projects" / "open_model_data").rmdir()
    assert audit.main(["--sources-db", str(db), "--repo-root", str(repo)]) == 2


def test_malformed_manifest_jsonl_or_owned_rights_fails_with_exit_2(tmp_path: Path) -> None:
    """Defect class: truncated manifest, malformed JSONL row, or malformed owned-rights.yaml yields CLEAN or traceback (F1/F3)."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[("owned-oho_c1", "owned-oho-a1-workbook", "", "owned_reference")],
    )
    manifest = repo / "registry" / "projects" / "open_model_data" / "dataset" / "broken.json"
    manifest.write_text('{"outputs": ', encoding="utf-8")
    assert audit.main(["--sources-db", str(db), "--repo-root", str(repo)]) == 2
    manifest.unlink()

    bad_jsonl = repo / "data" / "projects" / "open_model_data" / "dataset" / "bad.jsonl"
    bad_jsonl.write_text('{"source_file": "5-klas"\n', encoding="utf-8")
    assert audit.main(["--sources-db", str(db), "--repo-root", str(repo)]) == 2
    bad_jsonl.unlink()

    (repo / "registry" / "sources" / "owned-rights.yaml").write_text("sources: [\n", encoding="utf-8")
    assert audit.main(["--sources-db", str(db), "--repo-root", str(repo)]) == 2


def test_export_subdir_leak_is_detected_with_exit_1(tmp_path: Path) -> None:
    """Defect class: fixed subdir allowlist skips export/ or new dataset subdirs and reports CLEAN (F2)."""
    repo = _scaffold_repo(tmp_path)
    db = _make_sources_db(
        tmp_path / "sources.db",
        rows=[("owned-oho_c1", "owned-oho-a1-workbook", "", "owned_reference")],
    )
    export_dir = repo / "data" / "projects" / "open_model_data" / "export" / "uldr_v06"
    export_dir.mkdir(parents=True)
    (export_dir / "leaked.jsonl").write_text(
        json.dumps({"source_file": "owned-oho-a1-workbook", "text": "x"}) + "\n",
        encoding="utf-8",
    )
    assert audit.main(["--sources-db", str(db), "--repo-root", str(repo)]) == 1
