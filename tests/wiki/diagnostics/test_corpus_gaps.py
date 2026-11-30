"""Tests for the corpus gap audit diagnostic."""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pytest

_project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
sys.path.insert(0, os.path.join(_project_root, "scripts"))

from wiki.diagnostics.corpus_gaps import audit


def _make_db(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE textbooks (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT NOT NULL,
            title TEXT NOT NULL,
            text TEXT NOT NULL,
            source_file TEXT NOT NULL,
            grade TEXT,
            author TEXT,
            author_uk TEXT DEFAULT '',
            char_count INTEGER
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE external_articles (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT NOT NULL,
            url TEXT NOT NULL,
            url_normalized TEXT NOT NULL,
            title TEXT NOT NULL,
            text TEXT NOT NULL,
            source_file TEXT NOT NULL,
            domain TEXT,
            char_count INTEGER,
            channel_id TEXT,
            speaker TEXT,
            register_tag TEXT,
            decolonization_tag TEXT,
            quality_tier INTEGER,
            publish_date TEXT,
            duration_s INTEGER,
            chunk_start_ts INTEGER,
            chunk_end_ts INTEGER,
            video_id TEXT
        )
        """
    )
    return conn


def test_existence_check_against_synthetic_corpus(tmp_path):
    db_path = tmp_path / "sources.db"
    conn = _make_db(db_path)
    conn.execute(
        """
        INSERT INTO textbooks (chunk_id, title, text, source_file, grade, author, char_count)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "tb-1",
            "Phonetics",
            "Українська буква ї завжди позначає два звуки і допомагає чути [йі].",
            "tb.jsonl",
            "2",
            "Автор",
            90,
        ),
    )
    conn.execute(
        """
        INSERT INTO external_articles (
            chunk_id, url, url_normalized, title, text, source_file, domain, char_count,
            channel_id, speaker, register_tag, decolonization_tag, quality_tier,
            publish_date, duration_s, chunk_start_ts, chunk_end_ts, video_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "ext-1",
            "https://example.com",
            "https://example.com",
            "History",
            "У правописі 1933 року літеру ґ було вилучено з абетки.",
            "ext.jsonl",
            "example.com",
            72,
            "",
            "",
            "",
            "",
            2,
            "",
            0,
            None,
            None,
            "",
        ),
    )
    conn.commit()

    present = audit.check_concept_coverage(
        conn,
        {
            "concept": "буква ї позначає два звуки",
            "variants": ["буква ї позначає два звуки", "[йі]"],
        },
    )
    missing = audit.check_concept_coverage(
        conn,
        {
            "concept": "неіснуюча прогалина",
            "variants": ["неіснуюча прогалина"],
        },
    )

    assert present["in_textbooks"] is True
    assert present["in_external"] is False
    assert present["textbooks_match_count"] == 1
    assert missing["absent_from_corpus"] is True


def test_concept_extraction_defaults_to_astra(monkeypatch):
    import json
    import subprocess

    seen = []

    def backend(argv, **kwargs):
        seen.append(argv)
        Path(argv[argv.index("--output-last-message") + 1]).write_text(json.dumps({"concepts": []}))
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    monkeypatch.setattr(audit.subprocess, "run", backend)
    assert audit.run_codex_concept_extraction("fixture") == {"concepts": []}
    assert seen[0][seen[0].index("-m") + 1] == "gpt-6.2-sol"
    audit.run_codex_concept_extraction("fixture", model="gpt-6.2-sol")
    assert len(seen) == 2


def test_concept_extraction_rejects_override_before_preparation(monkeypatch):
    import pytest

    def forbidden(*args, **kwargs):
        raise AssertionError("unauthorized model reached preparation")

    monkeypatch.setattr(audit.tempfile, "TemporaryDirectory", forbidden)
    monkeypatch.setattr(audit.subprocess, "run", forbidden)
    for model in ("gpt-5.5", "unknown", ""):
        with pytest.raises(ValueError, match=r"requires gpt-6\.2-sol"):
            audit.run_codex_concept_extraction("fixture", model=model)


@pytest.mark.needs_artifact("corpus_audit_snapshots", "corpus_audit/coverage_map.json")
def test_load_coverage_map_resolves_the_published_artifact(data_artifact_factory) -> None:
    path = data_artifact_factory("corpus_audit_snapshots", "corpus_audit/coverage_map.json")
    # The published map is the #1333 core A1 smoke test, whose concepts derive from the retired plans/a1 (#10171).
    with pytest.raises(audit.CoreA1Refused, match=r"^corpus_gaps: refused — V7 does not build or review core A1"):
        audit.load_coverage_map(path)


def test_load_coverage_map_reads_explicit_paths_directly(tmp_path: Path) -> None:
    explicit = tmp_path / "coverage_map.json"
    explicit.write_text('{"articles": [], "metadata": {}}', encoding="utf-8")
    assert audit.load_coverage_map(explicit) == {"articles": [], "metadata": {}}
    assert audit.load_coverage_map(tmp_path / "missing.json") == {}


def test_load_coverage_map_fails_closed_when_the_published_map_is_absent(tmp_path: Path, monkeypatch) -> None:
    from lu_machinery.storage import paths

    repo = tmp_path / "repo"
    (repo / "registry/artifacts").mkdir(parents=True)
    manifest = Path(__file__).resolve().parents[3] / "registry/artifacts/corpus_audit_snapshots.manifest.json"
    (repo / "registry/artifacts/corpus_audit_snapshots.manifest.json").write_bytes(manifest.read_bytes())
    monkeypatch.setattr(audit, "artifact_path", lambda group, rel: paths.artifact_path(group, rel, repo=repo))
    with pytest.raises(paths.MissingArtifactError, match="artifacts hydrate --group corpus_audit_snapshots"):
        audit.load_coverage_map()
    with pytest.raises(paths.MissingArtifactError):
        audit.load_coverage_map(Path(audit.COVERAGE_MAP_PATH.relative_to(audit.PROJECT_ROOT)).resolve())


def test_load_coverage_map_reads_the_present_published_map(tmp_path: Path, monkeypatch) -> None:
    import hashlib
    import json
    import subprocess

    from lu_machinery.storage import paths

    repo = tmp_path / "repo"
    (repo / "registry/artifacts").mkdir(parents=True)
    (repo / "data/corpus_audit").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True, timeout=30)
    payload = b'{"articles": [], "metadata": {"article_count": 0}}'
    (repo / "data/corpus_audit/coverage_map.json").write_bytes(payload)
    manifest_file = Path(__file__).resolve().parents[3] / "registry/artifacts/corpus_audit_snapshots.manifest.json"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    entry = next(item for item in manifest["entries"] if item["path"] == "data/corpus_audit/coverage_map.json")
    digest = hashlib.sha256(payload).hexdigest()
    entry.update(sha256=digest, store=digest, size=len(payload))
    manifest["entries"] = [entry]
    (repo / "registry/artifacts/corpus_audit_snapshots.manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setenv("LU_ARTIFACT_STORE", str(tmp_path / "store"))
    monkeypatch.setattr(audit, "artifact_path", lambda group, rel: paths.artifact_path(group, rel, repo=repo))
    assert audit.load_coverage_map() == {"articles": [], "metadata": {"article_count": 0}}


@pytest.mark.parametrize("module_name", ["classify", "report"])
def test_default_cli_writes_nothing_when_the_published_map_is_absent(tmp_path: Path, monkeypatch, module_name: str) -> None:
    import importlib

    from lu_machinery.storage import paths

    module = importlib.import_module(f"wiki.diagnostics.corpus_gaps.{module_name}")
    output = tmp_path / "out.md"

    def missing(group: str, rel: str) -> Path:
        raise paths.MissingArtifactError(group, rel, "hydrate")

    monkeypatch.setattr(audit, "artifact_path", missing)
    argv = [module_name, "--output", str(output)]
    if module_name == "report":
        articles = tmp_path / "article_concepts.json"
        articles.write_text("{}", encoding="utf-8")
        argv += ["--article-concepts", str(articles)]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(paths.MissingArtifactError):
        module.main()
    assert not output.exists()


def test_core_a1_is_refused_on_every_route(tmp_path: Path, monkeypatch, capsys) -> None:
    """Defect class: a legacy tool reads obsolete core A1 input (#10171).

    Core A1 discovery, cached A1 concepts and A1 coverage maps derive from the
    retired plans/a1. The audit, its cache reuse, the map loader, the library
    classifiers and renderers, and both CLIs refuse them (CLIs exit 2 with the
    shared message), also when the A1 origin shows only in a non-kebab track, a
    domain or a discovery path; a non-A1 map still loads and the default tracks
    no longer include A1.
    """
    import json

    from scripts.build.v7_build import core_a1_refusal
    from wiki.diagnostics.corpus_gaps import classify, report

    def forbidden(*_args, **_kwargs):
        raise AssertionError("core A1 input was read")

    monkeypatch.setattr(audit, "load_yaml", forbidden)
    monkeypatch.setattr(audit, "run_codex_concept_extraction", forbidden)
    monkeypatch.setattr(audit, "_open_readonly", forbidden)
    expected = core_a1_refusal("a1", "all", tool="corpus_gaps")
    a1_article = {"track": "a1", "slug": "demo", "domain": "pedagogy/a1", "concepts": []}
    for call in (
        lambda: audit.run_audit(["a2", "a1"]),
        lambda: audit.iter_discovery_articles(["A1"]),
        lambda: audit.derive_article_concepts(track="a1-v1", slug="demo", discovery_path=tmp_path / "demo.yaml"),
        lambda: audit.build_coverage_map({"articles": {"a1/demo": a1_article}}, ["a2"]),
        lambda: audit.derive_article_concepts(
            track="a2", slug="demo", discovery_path=audit.CURRICULUM_ROOT / "a1" / "discovery" / "demo.yaml"
        ),
        lambda: audit.require_non_core_a1_payload({"articles": [{**a1_article, "track": "a2"}]}),
        lambda: audit.require_non_core_a1_payload(
            {"articles": [{"track": "a2", "discovery_path": "curriculum/l2-uk-en/a1/discovery/demo.yaml"}]}
        ),
        lambda: audit.classify_gap_categories({"articles": [a1_article]}),
        lambda: audit.render_gap_categories_markdown({"articles": [a1_article]}, []),
        lambda: audit.build_article_coverage_rows({"articles": [a1_article]}),
        lambda: audit.build_presence_breakdown({"articles": [a1_article]}),
        lambda: audit.render_a1_report_markdown({"articles": {"a1/demo": a1_article}}, {"articles": []}, []),
    ):
        with pytest.raises(audit.CoreA1Refused) as exc_info:
            call()
        assert str(exc_info.value).startswith("corpus_gaps: refused — V7 does not build or review core A1 (level ")
    for track in ("a1/", "./a1", "a2/../a1"):  # spellings that would reach the a1 discovery directory
        with pytest.raises(audit.CoreA1Refused, match=r"^corpus_gaps: refused — level "):
            audit.iter_discovery_articles([track])
        with pytest.raises(audit.CoreA1Refused, match=r"^corpus_gaps: refused — level "):
            audit.require_non_core_a1_payload({"articles": [{"track": track}]})

    a1_map = tmp_path / "a1_map.json"
    a1_map.write_text(json.dumps({"metadata": {"tracks": ["a2"]}, "articles": [a1_article]}), encoding="utf-8")
    a1_concepts = tmp_path / "a1_concepts.json"
    a1_concepts.write_text(json.dumps({"articles": {"a1/demo": a1_article}}), encoding="utf-8")
    a2_map = tmp_path / "a2_map.json"
    a2_map.write_text(json.dumps({"metadata": {"tracks": ["a2"]}, "articles": []}), encoding="utf-8")
    output = tmp_path / "out.md"
    cli_cases = (
        (audit, ["--tracks", "a1"]),
        (classify, ["--coverage-map", str(a1_map), "--output", str(output)]),
        (report, ["--coverage-map", str(a1_map), "--article-concepts", str(a2_map), "--output", str(output)]),
        (report, ["--coverage-map", str(a2_map), "--article-concepts", str(a1_concepts), "--output", str(output)]),
    )
    for module, args in cli_cases:
        monkeypatch.setattr(sys, "argv", [module.__name__, *args])
        with pytest.raises(SystemExit) as exc_info:
            module.main()
        assert exc_info.value.code == 2
        assert capsys.readouterr().err.strip() == expected
    assert not output.exists()

    assert audit.load_coverage_map(a2_map) == {"metadata": {"tracks": ["a2"]}, "articles": []}
    assert "a1" not in audit.DEFAULT_TRACKS
