"""Tests for wiki compiler — prompt building, source formatting, index generation."""

import os
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

pytestmark = pytest.mark.reads_content

_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_project_root, "scripts"))


@pytest.fixture
def attribution_db(tmp_path, monkeypatch):
    from wiki import source_attribution

    db_path = tmp_path / "sources.db"
    conn = sqlite3.connect(str(db_path))
    conn.executescript(
        """
        CREATE TABLE textbook_sections (
            section_id INTEGER PRIMARY KEY,
            source_file TEXT NOT NULL,
            grade INTEGER NOT NULL,
            section_title TEXT NOT NULL,
            page_start INTEGER
        );

        CREATE TABLE literary_texts (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            source_file TEXT NOT NULL DEFAULT '',
            source_url TEXT DEFAULT '',
            author TEXT DEFAULT '',
            work TEXT DEFAULT ''
        );

        CREATE TABLE external_articles (
            id INTEGER PRIMARY KEY,
            chunk_id TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL DEFAULT '',
            source_file TEXT NOT NULL DEFAULT '',
            domain TEXT DEFAULT '',
            video_id TEXT DEFAULT '',
            chunk_start_ts INTEGER,
            chunk_end_ts INTEGER
        );

        CREATE TABLE wikipedia (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            url TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE ukrainian_wiki (
            id INTEGER PRIMARY KEY,
            passage_id TEXT NOT NULL UNIQUE,
            article_slug TEXT NOT NULL,
            article_title TEXT NOT NULL DEFAULT '',
            section_path TEXT NOT NULL DEFAULT ''
        );
        """
    )
    conn.executemany(
        "INSERT INTO textbook_sections(section_id, source_file, grade, section_title, page_start) VALUES (?, ?, ?, ?, ?)",
        [
            (1, "11-klas-ukrmova-avramenko-2019", 11, "Topic 1", 101),
            (2, "11-klas-ukrmova-avramenko-2019", 11, "Topic 2", 102),
            (3, "11-klas-ukrmova-avramenko-2019", 11, "Topic 3", 103),
            (4, "11-klas-ukrmova-avramenko-2019", 11, "Topic 4", 104),
            (5, "11-klas-ukrmova-avramenko-2019", 11, "Topic 5", 105),
            (77, "11-klas-ukrmova-avramenko-2019", 11, "Complex syntax", 123),
        ],
    )
    conn.execute(
        """
        INSERT INTO literary_texts(id, chunk_id, title, source_file, author, work)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (12, "4f2a9abc_c0012", "Енеїда, уривок", "eneida", "Іван Котляревський", "Енеїда"),
    )
    conn.execute(
        """
        INSERT INTO external_articles(
            id, chunk_id, url, title, source_file, domain, video_id, chunk_start_ts, chunk_end_ts
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            1,
            "ext-ulp-yt-001",
            "https://www.youtube.com/watch?v=abc123",
            "Podcast episode",
            "ulp_youtube",
            "youtube.com",
            "abc123",
            15,
            29,
        ),
    )
    conn.execute(
        "INSERT INTO wikipedia(id, title, url) VALUES (?, ?, ?)",
        (1, "Українська мова", "https://uk.wikipedia.org/wiki/%D0%A3%D0%BA%D1%80%D0%B0%D1%97%D0%BD%D1%81%D1%8C%D0%BA%D0%B0_%D0%BC%D0%BE%D0%B2%D0%B0"),
    )
    conn.execute(
        """
        INSERT INTO ukrainian_wiki(id, passage_id, article_slug, article_title, section_path)
        VALUES (?, ?, ?, ?, ?)
        """,
        (1, "uw-1", "academic-writing", "Academic Writing", "Style / Evidence"),
    )
    conn.commit()
    conn.close()

    monkeypatch.setattr(source_attribution, "DEFAULT_DB_PATH", db_path)
    return db_path


# ── Tests: _format_sources ───────────────────────────────────────


# ── Tests: _build_prompt ─────────────────────────────────────────


# ── Tests: compile_article (skip logic, no Gemini) ──────────────


class TestCompileArticleSkipLogic:
    def test_skips_already_compiled(self, tmp_path):
        from wiki.compiler import compile_article

        wiki_dir = tmp_path / "wiki"
        state_dir = wiki_dir / ".state"

        with patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=True):
            result = compile_article(
                topic="Test",
                slug="test-slug",
                domain="folk/genres",
                sources=[],
                force=False,
            )
        # Returns the expected path (skipped, not compiled)
        assert result == wiki_dir / "folk" / "genres" / "test-slug.md"

    def test_core_a1_track_or_domain_is_refused(self, tmp_path):
        """Defect class: a legacy tool reads obsolete core A1 input (#10171).

        ``compile_article`` refuses a core-A1 or non-kebab track (alias included)
        and a target ``WIKI_DIR/domain/slug.md`` that resolves into a core-A1
        directory (through the domain or the slug) before it builds a prompt from
        the discovery topic, and leaves a non-A1 core track unchanged.
        """
        from wiki.compiler import compile_article
        from wiki.sources import CoreA1Refused

        wiki_dir = tmp_path / "wiki"
        with patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler._build_prompt") as build_prompt, \
             patch("wiki.compiler.is_compiled", return_value=True):
            for track, domain in (
                ("a1", "pedagogy/a1"),
                ("A1", "grammar/a2"),
                ("a1-v1", "grammar/a2"),
                ("", "pedagogy/a1"),
                ("folk", "folk/../pedagogy/a1"),
            ):
                with pytest.raises(CoreA1Refused, match=r"^wiki_compiler: refused — V7 does not build or review core A1"):
                    compile_article(topic="Т", slug="demo", domain=domain, sources=[], track=track, dry_run=True)
            with pytest.raises(CoreA1Refused, match=r"^wiki_compiler: refused — V7 does not build or review core A1"):
                compile_article(topic="Т", slug="../a1/demo", domain="pedagogy/a2", sources=[], track="a2", dry_run=True)
            with pytest.raises(CoreA1Refused, match=r"^wiki_compiler: refused — level "):
                compile_article(topic="Т", slug="demo", domain="grammar/a2", sources=[], track="a1/", dry_run=True)
            build_prompt.assert_not_called()

            result = compile_article(topic="Т", slug="demo", domain="grammar/a2", sources=[], track="a2")
        assert result == wiki_dir / "grammar" / "a2" / "demo.md"

    def test_dry_run_returns_none(self, tmp_path):
        from wiki.compiler import compile_article

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "Prompt: {topic} {slug} {domain} {tracks} {sources} {source_ids} {date}"
        )

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", tmp_path / "wiki"), \
             patch("wiki.compiler.is_compiled", return_value=False):
            result = compile_article(
                topic="Test",
                slug="test",
                domain="folk",
                sources=[{"chunk_id": "c1", "text": "text"}],
                dry_run=True,
            )
        assert result is None

    def test_compile_writes_sibling_sources_registry(self, tmp_path):
        from wiki.compiler import compile_article

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "Prompt: {topic} {slug} {domain} {tracks} {sources} {source_ids} {date}"
        )
        wiki_dir = tmp_path / "wiki"

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=False), \
             patch("wiki.compiler.mark_compiled"), \
             patch("wiki.compiler._call_writer", return_value="# Title\n\nSentence [S1].\n"):
            result = compile_article(
                topic="Test",
                slug="test",
                domain="folk",
                sources=[{"chunk_id": "ext-foo-1", "text": "text"}],
            )

        assert result == wiki_dir / "folk" / "test.md"
        registry_text = (wiki_dir / "folk" / "test.sources.yaml").read_text(encoding="utf-8")
        assert "id: S1" in registry_text
        assert "file: ext-foo-1" in registry_text

    def test_compile_does_not_leave_md_without_sidecar_on_registry_failure(self, tmp_path):
        from wiki.compiler import compile_article

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "Prompt: {topic} {slug} {domain} {tracks} {sources} {source_ids} {date}"
        )
        wiki_dir = tmp_path / "wiki"

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=False), \
             patch("wiki.compiler.mark_compiled") as mark_compiled, \
             patch("wiki.compiler._call_writer", return_value="# Title\n\nSentence [S1].\n"), \
             patch("wiki.compiler.save_sources_registry", side_effect=OSError("disk full")):
            with pytest.raises(OSError, match="disk full"):
                compile_article(
                    topic="Test",
                    slug="test",
                    domain="folk",
                    sources=[{"chunk_id": "ext-foo-1", "text": "text"}],
                )

        assert not (wiki_dir / "folk" / "test.md").exists()
        assert not (wiki_dir / "folk" / "test.sources.yaml").exists()
        assert list((wiki_dir / "folk").glob("*.tmp")) == []
        mark_compiled.assert_not_called()

    def test_compile_records_actual_fallback_model_in_meta_and_state(self, tmp_path):
        from lu_machinery.ai_llm.fallback import CallResult  # compiler.py runs the installed release

        from wiki.compiler import compile_article

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "# {topic}\n\n"
            "<!-- wiki-meta\n"
            "slug: {slug}\n"
            "domain: {domain}\n"
            "tracks: [{tracks}]\n"
            "compiled: {date}\n"
            "generated_by_model: {generated_by_model}\n"
            "-->\n"
        )
        wiki_dir = tmp_path / "wiki"
        call_result = CallResult(
            response_text=(
                "# Test\n\n"
                "<!-- wiki-meta\n"
                "slug: test\n"
                "domain: folk\n"
                "tracks: [folk]\n"
                "compiled: 2026-04-21\n"
                "generated_by_model: unknown\n"
                "-->\n"
            ),
            model_used="gemini-3-flash-preview",
            auth_mode_used="oauth",
            elapsed_s=1.2,
        )

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=False), \
             patch("wiki.compiler.mark_compiled") as mark_compiled, \
             patch("wiki.compiler._call_writer", return_value=call_result):
            result = compile_article(
                topic="Test",
                slug="test",
                domain="folk",
                sources=[{"chunk_id": "ext-foo-1", "text": "text"}],
            )

        assert result == wiki_dir / "folk" / "test.md"
        written = result.read_text(encoding="utf-8")
        assert "generated_by_model: gemini-3-flash-preview" in written
        mark_compiled.assert_called_once()
        assert mark_compiled.call_args.kwargs["model"] == "gemini-3-flash-preview"

    def test_compile_strips_mcp_warning_line_before_writing_article(self, tmp_path, capsys):
        from wiki.compiler import compile_article

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "Prompt: {topic} {slug} {domain} {tracks} {sources} {source_ids} {date}"
        )
        wiki_dir = tmp_path / "wiki"

        noisy_response = (
            "MCP issues detected. Run /mcp list for status.# Граматика B2: Академічне письмо\n\n"
            "Текст [S1].\n"
        )

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=False), \
             patch("wiki.compiler.mark_compiled"), \
             patch("wiki.compiler._call_writer", return_value=noisy_response):
            result = compile_article(
                topic="Академічне письмо",
                slug="academic-writing",
                domain="grammar/b2",
                track="b2",
                sources=[{"chunk_id": "ext-foo-1", "text": "text"}],
            )

        assert result == wiki_dir / "grammar" / "b2" / "academic-writing.md"
        written = result.read_text(encoding="utf-8")
        assert written.startswith("# Граматика B2: Академічне письмо\n")
        assert "MCP issues detected." not in written
        captured = capsys.readouterr()
        assert "stripped MCP-warning line from academic-writing" in captured.err

    def test_compile_dedupes_generated_by_model_in_wiki_meta(self, tmp_path):
        from wiki.compiler import compile_article

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "Prompt: {topic} {slug} {domain} {tracks} {sources} {source_ids} {date}"
        )
        wiki_dir = tmp_path / "wiki"
        response = (
            "# Test\n\n"
            "<!-- wiki-meta\n"
            "slug: test\n"
            "domain: grammar/b2\n"
            "compiled: 2026-04-23\n"
            "generated_by_model: unknown\n"
            "generated_by_model: gemini-3.1-pro-preview\n"
            "-->\n"
            "\n"
            "Текст [S1].\n"
        )

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=False), \
             patch("wiki.compiler.mark_compiled"), \
             patch("wiki.compiler._call_writer", return_value=response):
            result = compile_article(
                topic="Test",
                slug="test",
                domain="grammar/b2",
                track="b2",
                sources=[{"chunk_id": "ext-foo-1", "text": "text"}],
            )

        written = result.read_text(encoding="utf-8")
        assert written.count("generated_by_model:") == 1
        assert "generated_by_model: unknown" in written

    def test_compile_leaves_clean_gemini_output_unchanged(self, tmp_path, capsys):
        from wiki.compiler import compile_article

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "Prompt: {topic} {slug} {domain} {tracks} {sources} {source_ids} {date}"
        )
        wiki_dir = tmp_path / "wiki"
        clean_response = "# Title\n\nSentence [S1].\n"

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=False), \
             patch("wiki.compiler.mark_compiled"), \
             patch("wiki.compiler._call_writer", return_value=clean_response):
            result = compile_article(
                topic="Test",
                slug="clean",
                domain="folk",
                sources=[{"chunk_id": "ext-foo-1", "text": "text"}],
            )

        assert result.read_text(encoding="utf-8") == clean_response
        captured = capsys.readouterr()
        assert "stripped MCP-warning line" not in captured.err

    def test_compile_builds_rich_sources_registry_without_unknown_types(self, tmp_path, attribution_db):
        from wiki.compiler import compile_article
        from wiki.sources_schema import load_sources_registry

        prompts_dir = tmp_path / "prompts"
        prompts_dir.mkdir()
        (prompts_dir / "compile_article.md").write_text(
            "Prompt: {topic} {slug} {domain} {tracks} {sources} {source_ids} {date}"
        )
        wiki_dir = tmp_path / "wiki"

        with patch("wiki.compiler.PROMPTS_DIR", prompts_dir), \
             patch("wiki.compiler.WIKI_DIR", wiki_dir), \
             patch("wiki.compiler.is_compiled", return_value=False), \
             patch("wiki.compiler.mark_compiled"), \
             patch(
                 "wiki.compiler._call_writer",
                 return_value="# Title\n\nOne [S1]. Two [S2]. Three [S3]. Four [S4]. Five [S5].\n",
             ):
            result = compile_article(
                topic="Test",
                slug="test",
                domain="grammar/b2",
                sources=[
                    {"chunk_id": "S77", "text": "text", "corpus": "textbook_sections"},
                    {"chunk_id": "4f2a9abc_c0012", "text": "text", "corpus": "modern_literary"},
                    {"chunk_id": "ext-ulp-yt-001", "text": "text", "corpus": "external"},
                    {"title": "Українська мова", "text": "text", "corpus": "wikipedia", "source_type": "wikipedia"},
                    {"chunk_id": "uw-1", "text": "text", "corpus": "ukrainian_wiki"},
                ],
            )

        registry = load_sources_registry(result.with_suffix(".sources.yaml"))
        assert [entry.type for entry in registry.sources] == [
            "textbook",
            "literary",
            "external",
            "wikipedia",
            "ukrainian_wiki",
        ]
        assert all(entry.type != "unknown" for entry in registry.sources)
        assert [entry.file for entry in registry.sources] == [
            "11-klas-ukrmova-avramenko-2019_s0077",
            "eneida_c0012",
            "https://www.youtube.com/watch?v=abc123&t=15s",
            "wikipedia/Українська мова",
            "ukrainian_wiki/academic-writing_Style-Evidence",
        ]
        assert registry.sources[2].url == "https://www.youtube.com/watch?v=abc123&t=15s"
        assert registry.sources[2].video_id == "abc123"
        assert registry.sources[4].section_path == "Style / Evidence"


class TestCompileCommand:
    def test_compiled_article_is_ready_with_valid_sources_sidecar(self, tmp_path):
        from wiki.compile import _compiled_article_is_ready

        wiki_dir = tmp_path / "wiki"
        article_dir = wiki_dir / "pedagogy" / "a1"
        article_dir.mkdir(parents=True)
        (article_dir / "demo.md").write_text("# Demo\n\nSentence [S1].\n", encoding="utf-8")
        (article_dir / "demo.sources.yaml").write_text(
            "sources:\n"
            "  - id: S1\n"
            "    file: ext-demo-1\n"
            "    type: external\n",
            encoding="utf-8",
        )

        with patch("wiki.compile.WIKI_DIR", wiki_dir), \
             patch("wiki.state.is_compiled", return_value=True), \
             patch("wiki.compile._get_domain", return_value="pedagogy/a1"):
            assert _compiled_article_is_ready("a1", "demo") is True

    def test_compiled_article_is_not_ready_when_citations_lack_sidecar(self, tmp_path):
        from wiki.compile import _compiled_article_is_ready

        wiki_dir = tmp_path / "wiki"
        article_dir = wiki_dir / "pedagogy" / "a1"
        article_dir.mkdir(parents=True)
        (article_dir / "demo.md").write_text("# Demo\n\nSentence [S1].\n", encoding="utf-8")

        with patch("wiki.compile.WIKI_DIR", wiki_dir), \
             patch("wiki.state.is_compiled", return_value=True), \
             patch("wiki.compile._get_domain", return_value="pedagogy/a1"):
            assert _compiled_article_is_ready("a1", "demo") is False

    def test_skip_does_not_log_compile_or_update_index(self):
        from wiki.compile import cmd_compile_one

        with patch("wiki.compile._get_domain", return_value="grammar/a2"), \
             patch("wiki.compile._compiled_article_is_ready", return_value=True), \
             patch("wiki.compile.gather_discovery_sources") as gather_sources, \
             patch("wiki.compile.enrich_sources") as enrich_sources, \
             patch("wiki.compile.compile_article") as compile_article, \
             patch("wiki.compile.update_index") as update_index, \
             patch("wiki.compile.log_event") as log_event:
            ok = cmd_compile_one("a2", "demo")

        assert ok is True
        gather_sources.assert_not_called()
        enrich_sources.assert_not_called()
        compile_article.assert_not_called()
        update_index.assert_not_called()
        log_event.assert_not_called()

    def test_compile_all_skips_ready_articles_before_cmd_compile_one(self):
        from wiki.compile import cmd_compile_all

        with patch("wiki.compile.list_discovery_slugs", return_value=["done", "todo"]), \
             patch("wiki.compile._compiled_article_is_ready", side_effect=[True, False]), \
             patch("wiki.compile._get_domain", return_value="grammar/a2"), \
             patch("wiki.compile.cmd_compile_one", return_value=True) as compile_one:
            cmd_compile_all("a2")

        compile_one.assert_called_once_with(
            "a2",
            "todo",
            force=False,
            dry_run=False,
            review=False,
            writer="agy",
            allow_verify_markers=False,
        )

    def test_review_flag_delegates_to_review_article(self):
        """``--review`` must route through the per-dim orchestrator
        wrapper (_review_article); there is no longer a separate
        ``--dim-review`` path (post-#1455)."""
        from wiki.compile import cmd_compile_one

        article_path = Path("wiki/grammar/a2/demo.md")

        with patch("wiki.compile._get_domain", return_value="grammar/a2"), \
             patch("wiki.compile.gather_discovery_sources", return_value={}), \
             patch("wiki.compile.enrich_sources", return_value=[{"chunk_id": "c1", "text": "text"}]), \
             patch("wiki.compile._slug_to_topic", return_value="Demo"), \
             patch("wiki.compile.compile_article", return_value=article_path), \
             patch("wiki.compile._review_article") as review, \
             patch("wiki.compile.update_index"), \
             patch("wiki.compile.log_event"), \
             patch("wiki.state.is_compiled", return_value=False):
            ok = cmd_compile_one("a2", "demo", review=True)

        assert ok is True
        review.assert_called_once_with(article_path, "a2", "demo")

    def test_core_a1_refused_for_compile_and_review_only(self, tmp_path, monkeypatch, capsys):
        """Defect class: core-A1 material reaching a wiki writer or reviewer.

        Verifies ``--track a1`` is refused by ``scripts/wiki/compile.py`` for
        compile and ``--review-only`` (plus ``--list``, traversal slugs, and
        programmatic entrypoints), and that ``TRACK_DOMAINS['a2']`` no longer
        reads ``pedagogy/a1``.
        """
        from scripts.build.v7_build import core_a1_refusal
        from wiki import compile as wiki_compile
        from wiki.config import TRACK_DOMAINS

        assert "pedagogy/a1" not in TRACK_DOMAINS["a2"]
        assert TRACK_DOMAINS["a2"] == ["grammar/a2"]

        cli_cases = [
            (["compile.py", "--track", "a1", "--slug", "sounds-letters-and-hello", "--dry-run"], "a1", "sounds-letters-and-hello"),
            (["compile.py", "--track", "a1", "--all", "--dry-run"], "a1", "all"),
            (["compile.py", "--track", "a1", "--review-only"], "a1", "all"),
            (["compile.py", "--track", "a1", "--review-only", "--slug", "sounds-letters-and-hello"], "a1", "sounds-letters-and-hello"),
            (["compile.py", "--track", "a1", "--list"], "a1", "all"),
            (["compile.py", "--track", "a2", "--slug", "../a1/things-have-gender", "--dry-run"], "a2", "../a1/things-have-gender"),
        ]

        with patch("wiki.compile.cmd_compile_one") as mock_compile_one, \
             patch("wiki.compile.cmd_compile_all") as mock_compile_all, \
             patch("wiki.compile.cmd_review_existing") as mock_review_existing, \
             patch("wiki.compile.cmd_list") as mock_list:
            for argv, expected_level, expected_slug in cli_cases:
                monkeypatch.setattr(sys, "argv", argv)
                with pytest.raises(SystemExit) as exc_info:
                    wiki_compile.main()
                assert exc_info.value.code == 2
                captured = capsys.readouterr()
                assert captured.out == ""
                expected_msg = core_a1_refusal(expected_level, expected_slug, tool="wiki_compile")
                assert expected_msg is not None
                assert captured.err.strip() == expected_msg

            mock_compile_one.assert_not_called()
            mock_compile_all.assert_not_called()
            mock_review_existing.assert_not_called()
            mock_list.assert_not_called()

        article_path = tmp_path / "demo.md"
        article_path.write_text("# Demo\n\n" + ("Body text. " * 20), encoding="utf-8")

        with patch("wiki.compile.compile_article") as mock_compile_article, \
             patch("wiki.compile.list_discovery_slugs") as mock_list_discovery, \
             patch("wiki.compile._existing_article_paths") as mock_existing_paths, \
             patch("wiki.review.review_article") as mock_review_article:
            for call in (
                lambda: wiki_compile.cmd_compile_one("a1", "sounds-letters-and-hello"),
                lambda: wiki_compile.cmd_compile_one("a1-v1", "sounds-letters-and-hello"),
                lambda: wiki_compile.cmd_compile_all("a1"),
                lambda: wiki_compile.cmd_review_existing("a1"),
                lambda: wiki_compile.cmd_review_existing("A1", slug="sounds-letters-and-hello"),
                lambda: wiki_compile.cmd_list("a1"),
                lambda: wiki_compile._review_article(article_path, "a1", "demo"),
            ):
                with pytest.raises(ValueError, match="wiki_compile: refused"):
                    call()

            mock_compile_article.assert_not_called()
            mock_list_discovery.assert_not_called()
            mock_existing_paths.assert_not_called()
            mock_review_article.assert_not_called()

    @pytest.mark.parametrize(
        ("domain", "expected_overrides"),
        (
            (
                "grammar/b1/aspect",
                {"factual_accuracy": "deepseek", "register": "deepseek"},
            ),
            (
                "folk/genres",
                {
                    "register": "claude",
                    "factual_accuracy": "claude",
                    "source_grounding": "claude",
                },
            ),
        ),
    )
    def test_review_article_combines_core_and_seminar_overrides(
        self, tmp_path, domain, expected_overrides
    ):
        """Compile review applies domain overrides before calling review_article."""
        from wiki.compile import _review_article

        article_path = tmp_path / "demo.md"
        article_text = "# Demo\n\n" + ("Body text. " * 20)
        article_path.write_text(article_text, encoding="utf-8")

        captured_overrides = []

        def fake_review_article(*args, **kwargs):
            dim_results = {
                "source_grounding": SimpleNamespace(score=9),
                "factual_accuracy": SimpleNamespace(score=9),
                "ukrainian_perspective": SimpleNamespace(score=9),
                "register": SimpleNamespace(score=9),
            }
            report = SimpleNamespace(
                min_score=9,
                failing_dim=None,
                failing_dims=[],
                final_verdict="PASS",
                rounds=[SimpleNamespace(round_num=1, dim_results=dim_results)],
                shadow_mode=True,
            )
            captured_overrides.append(kwargs["agent_overrides"])
            return report, article_text

        with patch("wiki.compile._get_domain", return_value=domain), \
             patch("wiki.review.review_article", side_effect=fake_review_article), \
             patch("wiki.review.write_report", return_value=tmp_path / "review.md"), \
             patch("wiki.compile.log_event"):
            _review_article(article_path, "b1", "demo")

        assert captured_overrides == [expected_overrides]



# ── Tests: update_index ──────────────────────────────────────────


# ── Tests: log_event / read_log ─────────────────────────────────


class TestBuildLog:
    def test_log_and_read_roundtrip(self, tmp_path):
        """log_event writes JSONL, read_log reads it back."""
        from unittest.mock import patch

        from wiki.state import log_event, read_log

        with patch("wiki.state.WIKI_STATE_DIR", tmp_path):
            log_event("a2", "genitive-intro", "compile", words=1500, sources=40)
            log_event("a2", "genitive-intro", "review_round", round=1, score=8.4)
            log_event("a2", "genitive-intro", "review_pass", score=9.2, rounds=2)

            entries = read_log()
            assert len(entries) == 3
            assert entries[0]["event"] == "compile"
            assert entries[0]["words"] == 1500
            assert entries[1]["score"] == 8.4
            assert entries[2]["event"] == "review_pass"

    def test_read_log_filter_by_track(self, tmp_path):
        from unittest.mock import patch

        from wiki.state import log_event, read_log

        with patch("wiki.state.WIKI_STATE_DIR", tmp_path):
            log_event("a2", "slug1", "compile")
            log_event("b1", "slug2", "compile")
            log_event("a2", "slug3", "compile")

            a2_entries = read_log(track="a2")
            assert len(a2_entries) == 2
            assert all(e["track"] == "a2" for e in a2_entries)

    def test_read_log_empty(self, tmp_path):
        from unittest.mock import patch

        from wiki.state import read_log

        with patch("wiki.state.WIKI_STATE_DIR", tmp_path):
            assert read_log() == []


class TestReviewExisting:
    def test_reviews_only_track_owned_articles(self, tmp_path):
        from unittest.mock import patch

        from wiki.compile import cmd_review_existing

        wiki_dir = tmp_path / "wiki"
        periods = wiki_dir / "periods"
        figures = wiki_dir / "figures"
        periods.mkdir(parents=True)
        figures.mkdir(parents=True)
        target = periods / "kyivan-rus.md"
        other = figures / "shevchenko.md"
        target.write_text("# Kyivan Rus\n", encoding="utf-8")
        other.write_text("# Shevchenko\n", encoding="utf-8")

        reviewed = []
        with (
            patch("wiki.compile.list_discovery_slugs_readonly", return_value=["kyivan-rus"]),
            patch("wiki.config.WIKI_DIR", wiki_dir),
            patch("wiki.compile._get_domain", side_effect=lambda track, slug: "periods" if slug == "kyivan-rus" else "figures"),
            patch("wiki.compile._review_article", side_effect=lambda path, track, slug: reviewed.append(path)),
        ):
            cmd_review_existing("hist")

        assert reviewed == [target]
