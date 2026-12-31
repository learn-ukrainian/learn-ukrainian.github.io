"""Tests for the MCP Sources server (.mcp/servers/sources/server.py).

Historically called the "MCP RAG server" — the current implementation
is SQLite FTS5, not vector RAG, so the server was renamed to `sources`
in the April 2026 rename pass. Tool prefix is mcp__sources__*.

Covers:
- Tool listing returns all expected tools with correct schemas
- Tool dispatch routes to correct handlers
- SSE mode uses stateless=True (fix for initialization handshake issue)
- verify_word / verify_words handlers return correct format
- Error handling for unknown tools
"""

import asyncio
import copy
import hashlib
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
import threading
from importlib.metadata import distribution
from pathlib import Path
from typing import ClassVar
from unittest.mock import AsyncMock, MagicMock, patch

import mcp  # noqa: F401  # Declares the Sources wire dependency to the CI fastlane.
import numpy  # noqa: F401  # Declares the Sources runtime dependency to the CI fastlane.
import pymorphy3  # noqa: F401  # Declares the Russian-shadow runtime dependency.
import pymorphy3_dicts_uk  # noqa: F401  # Declares the Ukrainian morphology dictionary.
import pytest
import rapidfuzz  # noqa: F401  # Declares the quote-verification runtime dependency.
import requests  # Declares the Sources HTTP dependency to the CI fastlane.
from mcp.types import CallToolRequestParams, TextContent

SOURCES_SERVER_PATH = Path(__file__).resolve().parents[1] / ".mcp" / "servers" / "sources" / "server.py"
VESUM_FIXTURE_VERSION = "a" * 64
VESUM_FIXTURE_MATCH = {"lemma": "читати", "pos": "verb", "tags": "verb:imperf:impr:s:2"}


def test_session_fixture_isolates_request_log(server_module, sources_log_dir: Path) -> None:
    server_module._log_tool_call("session-isolation-probe", {})
    log_path = sources_log_dir / "mcp-sources-requests.jsonl"
    entries = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
    assert entries[-1]["tool"] == "session-isolation-probe"


@pytest.mark.parametrize("query", ["Мова", "мова"])
def test_cached_wikipedia_curated_extract_is_usable_without_transient_cache(server_module, tmp_path, monkeypatch, query):
    from rag import wiki_cache
    from tests.mcp.sources_probe_fixture import STAMP, TEXT, build
    from wiki import sources_db

    path, _ = build(tmp_path)
    monkeypatch.setattr(sources_db, "SOURCES_DB_PATH", path)
    monkeypatch.setattr(wiki_cache, "_DEFAULT_DB", tmp_path / "absent-cache.db")
    monkeypatch.setattr("requests.sessions.Session.request", lambda *a, **kw: pytest.fail("cached reader reached network"))
    before = path.read_bytes()
    content, error, _ = _run(server_module._dispatch_tool_call("query_wikipedia_cached", {"query": query, "mode": "extract"}))
    assert not error
    result = json.loads(content[0].text)
    assert result["status"] == "hit"
    assert result["store"] == "sources.db"
    assert result["matched_title"] == "Мова"
    assert result["source_url"] == "https://uk.wikipedia.org/wiki/Мова"
    assert result["fetched_at"] == STAMP
    assert TEXT in result["response"]
    assert not (tmp_path / "absent-cache.db").exists()
    assert path.read_bytes() == before


@pytest.mark.parametrize("args", [{}, {"query": ""}, {"query": "Мова", "mode": "invalid"}, {"query": "Мова", "mode": "section"}, {"query": "Мова", "mode": "search", "limit": False}])
def test_cached_wikipedia_rejects_invalid_requests(server_module, args):
    result = json.loads(_run(server_module.handle_query_wikipedia_cached(args))[0].text)
    assert result["status"] == "invalid_input"


@pytest.mark.parametrize("mode", ["summary", "search", "extract", "sections", "section"])
def test_cached_wikipedia_dispatch_reads_existing_mode_key(server_module, tmp_path, monkeypatch, mode):
    from rag import wiki_cache

    path = tmp_path / "cache.db"
    monkeypatch.setattr(wiki_cache, "_DEFAULT_DB", path)
    cache = wiki_cache.WikiCache(path)
    response = "# Мова\n**URL**: https://uk.wikipedia.org/wiki/Мова\n\nCached article."
    section = "q=Мова&limit=3" if mode == "search" else "2" if mode == "section" else ""
    cache.put(mode, "Мова", response, section)
    cache.close()
    monkeypatch.setattr("requests.sessions.Session.request", lambda *a, **kw: pytest.fail("cached reader reached network"))
    content, error, _ = _run(server_module._dispatch_tool_call("query_wikipedia_cached", {"query": "Мова", "mode": mode, "limit": 3, "section": 2}))
    assert not error
    result = json.loads(content[0].text)
    assert result["status"] == "hit"
    assert "Cached article." in result["response"]
    assert result["key"]["section"] == section
    assert result["response_sha256"] == hashlib.sha256(result["response"].encode()).hexdigest()


@pytest.mark.parametrize("offset", [9999, 11])
def test_cached_wikipedia_empty_page_cannot_supply_evidence(server_module, tmp_path, monkeypatch, offset):
    from rag import wiki_cache
    from scripts.review.receipts.outcomes import classify_outcome

    path = tmp_path / "cache.db"
    monkeypatch.setattr(wiki_cache, "_DEFAULT_DB", path)
    cache = wiki_cache.WikiCache(path)
    cache.put("extract", "Мова", "# Мова\n**URL**: https://uk.wikipedia.org/wiki/Мова\n\nShort body.   ")
    cache.close()
    content = _run(server_module.handle_query_wikipedia_cached({"query": "Мова", "mode": "extract", "offset": offset}))
    result = json.loads(content[0].text)
    assert result["status"] == "unavailable"
    assert result["response"] is None
    assert classify_outcome("query_wikipedia_cached", "ok", content[0].text, arguments={})["hits"] == 0


@pytest.fixture
def server_module():
    """Import the server module fresh."""
    spec = importlib.util.spec_from_file_location("sources_server", SOURCES_SERVER_PATH)
    srv = importlib.util.module_from_spec(spec)
    sys.modules["sources_server"] = srv
    spec.loader.exec_module(srv)
    return srv


def _run(coro):
    """Run an async coroutine synchronously."""
    return asyncio.run(coro)


_START_PROBE = """
import asyncio, importlib.util, os, sys

opened = []
sys.addaudithook(lambda event, args: opened.append(os.fsdecode(args[0]))
                 if event in ("open", "sqlite3.connect") and not isinstance(args[0], int) else None)
spec = importlib.util.spec_from_file_location("sources_server", sys.argv[1])
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)
asyncio.run(server.list_tools())
language_data = ("pymorphy3_dicts_ru/data/", "pymorphy3_dicts_uk/data/", "stress.trie", ".db")
print("AT_START", [path for path in opened if any(part in path for part in language_data)])
from scripts.verification import check_ru_morph
check_ru_morph._morph_uk
print("ON_USE", any("pymorphy3_dicts_uk/data/" in path for path in opened))
"""


def test_server_start_loads_no_language_data(tmp_path):
    """Defect: a table loaded whole at the start is private memory of every worker's server.

    The two morphology dictionaries were 40 of the 124 MB of an idle copy
    (agentic-machinery/machinery#3475).
    """
    probe = subprocess.run(
        [sys.executable, "-c", _START_PROBE, str(SOURCES_SERVER_PATH)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
        env={**os.environ, "LU_MCP_SOURCES_LOG_DIR": str(tmp_path)},
    )
    assert probe.returncode == 0, probe.stderr
    assert "AT_START []" in probe.stdout
    assert "ON_USE True" in probe.stdout  # the probe does see a dictionary that is loaded


def test_each_thread_reader_keeps_a_small_page_cache(tmp_path, monkeypatch):
    """Defect: a large page cache per thread and database grows one server by hundreds of MB."""
    from tests.mcp.sources_probe_fixture import build
    from wiki import sources_db

    path, _ = build(tmp_path)
    monkeypatch.setattr(sources_db, "_thread_readers", threading.local())
    reader = sources_db._thread_reader(path)
    try:
        cache_size = reader.execute("PRAGMA cache_size").fetchone()[0]
        page_size = reader.execute("PRAGMA page_size").fetchone()[0]
    finally:
        reader.close()
    # SQLite states KiB as a negative number and pages as a positive one.
    cache_bytes = -cache_size * 1024 if cache_size < 0 else cache_size * page_size
    assert cache_bytes <= 4 * 1024 * 1024


def test_sources_metrics_endpoint_counts_tool_calls_and_errors(server_module, monkeypatch):
    """Sources failures and latency must be visible in Prometheus scrapes."""
    from prometheus_client.parser import text_string_to_metric_families
    from starlette.testclient import TestClient

    monkeypatch.setattr(server_module, "_CALL_GOVERNOR", None)
    handler = AsyncMock(return_value=[TextContent(type="text", text="fixture")])
    monkeypatch.setattr(server_module, "handle_collection_stats", handler)
    app = server_module.create_http_app()
    with TestClient(app, base_url="http://127.0.0.1:8766", client=("127.0.0.1", 50000)) as client:
        initial = client.get("/metrics")
        assert initial.status_code == 200
        assert initial.headers["content-type"].startswith("text/plain")

        def call(name):
            response = client.post("/mcp", json={
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": name, "arguments": {}},
            })
            assert response.status_code == 200
            return response.json()["result"]

        assert not call("collection_stats")["isError"]
        handler.side_effect = RuntimeError("private failure detail")
        assert call("collection_stats")["isError"]
        assert call("unregistered-tool-one")["isError"]
        assert call("unregistered-tool-two")["isError"]
        scrape = client.get("/metrics")
        assert scrape.status_code == 200
        samples = {
            (sample.name, frozenset(sample.labels.items())): sample.value
            for family in text_string_to_metric_families(scrape.text)
            for sample in family.samples
        }
        for tool, status, count in (
            ("collection_stats", "success", 1),
            ("collection_stats", "error", 1),
            ("unknown", "error", 2),
        ):
            labels = frozenset({"tool": tool, "status_class": status}.items())
            assert samples[("sources_tool_requests_total", labels)] == count
            assert samples[("sources_tool_duration_seconds_count", labels)] == count
            assert samples[("sources_tool_duration_seconds_sum", labels)] > 0
            bucket = labels | {("le", "+Inf")}
            assert samples[("sources_tool_duration_seconds_bucket", bucket)] == count
            if status == "error":
                assert samples[("sources_tool_errors_total", labels)] == count
        assert "private failure detail" not in scrape.text
        assert "unregistered-tool-one" not in scrape.text
        assert "unregistered-tool-two" not in scrape.text
        assert client.get("/metrics").text == scrape.text

    with TestClient(server_module.create_http_app(), client=("192.0.2.1", 50000)) as remote_client:
        assert remote_client.get("/metrics").status_code == 403


def test_network_sources_override_has_missing_database_responses(server_module, tmp_path, monkeypatch):
    from wiki import sources_db

    worktree_db = tmp_path / "data" / "sources.db"
    monkeypatch.setattr(sources_db, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(sources_db, "SOURCES_DB_PATH", worktree_db)
    monkeypatch.setattr(sources_db, "_conn", None)
    monkeypatch.setenv("LU_SOURCES_DB", "//unreachable/UkrainianData/sources.db")

    content, envelope = _run(server_module.handle_get_chunk_context({"chunk_id": "fixture"}))
    assert content[0].text == "Sources database not found."
    assert envelope["status"] == "error"
    assert envelope["error_code"] == "sources_db_missing"
    for args in (
        {"word": "fixture", "sections": ["paradigm"]},
        {"word": "fixture"},
    ):
        ulif_content = _run(server_module.handle_query_ulif(args))
        assert ulif_content[0].text == "Sources database not found."
    assert server_module._lookup_wikipedia_in_db("fixture") is None
    assert not worktree_db.exists()
    assert not worktree_db.parent.exists()


class TestListTools:
    """Test that list_tools returns all expected tools with valid schemas."""

    def test_returns_all_tools(self, server_module):
        tools = _run(server_module.list_tools())
        tool_names = {t.name for t in tools}

        expected = {
            "search_sources",
            "search_text",
            "search_literary",
            "search_external",
            "search_resources",
            "get_full_text",
            "get_chunk_context",
            "collection_stats",
            "get_verify_ukrainian_skill",
            "mcp_server_identity",
            "verify_word",
            "verify_source_attribution",
            "verify_words",
            "vet_vocabulary",
            "verify_lemma",
            "verify_quote",
            "check_modern_form",
            "inspect_word",
            "inspect_words",
            "inspect_lemma",
            "verify_stress",
            "verify_stresses",
            "check_text",
            "query_wikipedia",
            "query_wikipedia_cached",
            "query_grac",
            "query_ulif",
            "query_ulif_synonyms",
            "query_ulif_antonyms",
            "query_ulif_phraseology",
            "query_ulif_records",
            "query_r2u",
            "query_e2u",
            "query_sum20",
            "query_slovnyk_me",
            "query_pravopys",
            "query_cefr_level",
            "search_style_guide",
            "search_grinchenko_1907",
            "search_idioms",
            "search_synonyms",
            "translate_en_uk",
            "search_esum",
            "search_slovnyk_me",
            "search_heritage",
            "check_russian_shadow",
            "search_ua_gec_errors",
            "word_card",
        }
        missing = expected - tool_names
        extra = tool_names - expected
        assert not missing, f"missing tools: {missing}"
        assert not extra, (
            f"unexpected tools: {extra}. Update the test expected set — "
            f"adding a tool to the server always requires a test update."
        )
        identity_tool = next(tool for tool in tools if tool.name == "mcp_server_identity")
        assert identity_tool.input_schema["properties"]["include_sources_db_sha256"]["type"] == "boolean"

    def test_all_tools_have_input_schema(self, server_module):
        tools = _run(server_module.list_tools())
        for tool in tools:
            assert tool.input_schema is not None, f"{tool.name} missing input_schema"
            assert tool.input_schema.get("type") == "object", f"{tool.name} schema not object type"

    def test_verify_word_schema(self, server_module):
        tools = _run(server_module.list_tools())
        vw = next(t for t in tools if t.name == "verify_word")
        assert "word" in vw.input_schema["required"]
        assert "word" in vw.input_schema["properties"]

    def test_query_ulif_schema_accepts_structured_sections(self, server_module):
        tools = _run(server_module.list_tools())
        ulif = next(tool for tool in tools if tool.name == "query_ulif")
        sections = ulif.input_schema["properties"]["sections"]
        assert "default" not in sections
        assert sections["items"]["enum"] == [
            "paradigm",
            "synonyms",
            "antonyms",
            "phraseology",
        ]
        assert "When supplied" in sections["description"]


def test_verify_ukrainian_skill_preserves_installed_bytes_and_digest(server_module, tmp_path, monkeypatch):
    """The wire call detects a copied, truncated, or re-encoded skill."""
    from starlette.testclient import TestClient

    path = "agents_extensions/shared/skills/verify-ukrainian/SKILL.md"
    installed = next(entry for entry in distribution("lu-machinery").files if entry.as_posix() == path)
    expected = installed.locate().read_bytes()
    tool = next(tool for tool in _run(server_module.list_tools()) if tool.name == "get_verify_ukrainian_skill")
    assert tool.annotations.read_only_hint is True

    monkeypatch.setenv("LU_MCP_SOURCES_LOG_DIR", str(tmp_path))
    with TestClient(
        server_module.create_http_app(), base_url="http://127.0.0.1:8766", client=("127.0.0.1", 50000)
    ) as client:
        response = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool.name, "arguments": {}},
            },
        )
    assert response.status_code == 200
    result = response.json()["result"]
    assert not result["isError"]
    payload = json.loads(result["content"][0]["text"])
    assert payload["markdown"].encode("utf-8") == expected
    assert payload["sha256"] == hashlib.sha256(expected).hexdigest()


ULIF_FINGERPRINT = "f" * 64


def _ulif_local_db(path: Path, *, state: str = "complete") -> Path:
    """A local DictUA copy: a paradigm headword, homonyms, a build failure and one form row."""
    from wiki import sources_db

    def store(word, headword, sections, status="ok", index=1, label=""):
        return sources_db.store_ulif_dictua_entry(
            word=word, canonical_headword=headword, sections=sections, raw_responses={},
            retrieved_at="2026-09-29T00:00:00+00:00", parser_version="ulif-dictua-v2", status=status,
            homonym_index=index, grammatical_label=label, homonym_checked=1, db_path=path,
        )

    store("великий", "вели́кий", {
        "paradigm": {"rows": [["Називний", "вели́кий"]]},
        "synonyms": [{"terms": [{"text": "ВЕЛИЧЕ́ЗНИЙ"}]}],
    }, label="прикметник")
    store("хто", "", {}, status="parse_error")
    store("замок", "за́мок", {"synonyms": [{"terms": [{"text": "ПАЛА́Ц"}]}]}, index=1)
    store("замок", "замо́к", {}, index=2)
    conn = sqlite3.connect(path)
    entry_id = {row[0]: row[1] for row in conn.execute("SELECT normalized_query, id FROM ulif_dictua_entries")}
    conn.execute(
        "INSERT INTO ulif_forms (entry_id, entry_key, form_unstressed, form_stressed) VALUES (?, ?, ?, ?)",
        (entry_id["великий"], "великий#1", "великого", "вели́кого"),
    )
    conn.execute(
        "INSERT INTO ulif_forms_failures (entry_id, reason, locator) VALUES (?, ?, ?)",
        (entry_id["хто"], "empty_visible_article", f"ulif:entry:{entry_id['хто']}"),
    )
    conn.execute(
        "INSERT INTO ulif_forms_build (id, state, parser_version, total_entries, entries_done, entries_failed,"
        " total_forms, started_at, finished_at, source_fingerprint) VALUES (1, ?, ?, 4, 3, 1, 1, ?, ?, ?)",
        (state, sources_db.ULIF_FORMS_PARSER_VERSION, "2026-09-30T04:00:00+00:00",
         "2026-09-30T06:00:00+00:00", ULIF_FINGERPRINT),
    )
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def ulif_local(tmp_path, monkeypatch):
    """Point the reader at a local DictUA copy and fail any HTTP attempt."""
    from wiki import sources_db

    path = _ulif_local_db(tmp_path / "sources.db")
    monkeypatch.setattr(sources_db, "SOURCES_DB_PATH", path)
    monkeypatch.setattr(sources_db, "_conn", None)
    attempts: list[str] = []

    def no_network(_session, method, url, *_args, **_kwargs):
        attempts.append(f"{method} {url}")
        raise AssertionError("ULIF lookup reached the network")

    monkeypatch.setattr(requests.Session, "request", no_network)
    yield path
    assert attempts == []


class TestUlifHandlers:
    def test_ulif_tools_drop_cache_only_and_are_read_only(self, server_module):
        tools = {tool.name: tool for tool in _run(server_module.list_tools())}
        for name in ("query_ulif", "query_ulif_synonyms", "query_ulif_antonyms", "query_ulif_phraseology"):
            assert "cache_only" not in tools[name].input_schema["properties"]
            assert tools[name].annotations.read_only_hint is True

    def test_plain_hit_renders_the_local_paradigm(self, server_module, ulif_local):
        result = _run(server_module.handle_query_ulif({"word": "вели́кий"}))
        assert result[0].text == "Paradigm for 'вели́кий':\n\nНазивний | вели́кий"

    def test_structured_hit_carries_sections_and_build_identity(self, server_module, ulif_local):
        result = json.loads(_run(server_module.handle_query_ulif({"word": "великий", "sections": ["synonyms"]}))[0].text)
        assert result["status"] == "ok"
        assert list(result["sections"]) == ["synonyms"]
        assert result["source_id"] == "ulif_dictua"
        assert result["forms_build_failure"] is None
        assert result["local_copy"]["source_fingerprint"] == ULIF_FINGERPRINT

    def test_miss_is_authoritative_and_cites_the_build(self, server_module, ulif_local):
        result = json.loads(_run(server_module.handle_query_ulif({"word": "пилосмок", "sections": ["paradigm"]}))[0].text)
        assert result["status"] == "not_found"
        assert result["authoritative"] is True
        assert result["forms_build_failure"] is None
        assert result["inflected_form_of"] == []
        assert {key: result["local_copy"][key] for key in ("state", "finished_at", "parser_version", "source_fingerprint")} == {
            "state": "complete",
            "finished_at": "2026-09-30T06:00:00+00:00",
            "parser_version": "ulif-forms-v4",
            "source_fingerprint": ULIF_FINGERPRINT,
        }
        text = _run(server_module.handle_query_ulif({"word": "пилосмок"}))[0].text
        assert text.startswith("No ULIF entry found for: 'пилосмок'. Authoritative miss")
        assert "not one of the recorded forms build failures" in text
        assert f"source_fingerprint {ULIF_FINGERPRINT}" in text
        assert "unavailable" not in text

    def test_inflected_form_names_its_headword(self, server_module, ulif_local):
        text = _run(server_module.handle_query_ulif({"word": "великого"}))[0].text
        assert "is an inflected form of: вели́кий" in text

    def test_build_failure_entry_is_reported_as_such(self, server_module, ulif_local):
        result = json.loads(_run(server_module.handle_query_ulif({"word": "хто", "sections": ["paradigm"]}))[0].text)
        assert result["status"] == "parse_error"
        assert result["forms_build_failure"]["reason"] == "empty_visible_article"
        text = _run(server_module.handle_query_ulif({"word": "хто"}))[0].text
        assert text.startswith("No ULIF paradigm found for: 'хто'.")
        assert "a recorded forms build failure (empty_visible_article" in text

    def test_incomplete_copy_cannot_decide_a_miss(self, server_module, tmp_path, monkeypatch):
        from wiki import sources_db

        path = _ulif_local_db(tmp_path / "building.db", state="building")
        monkeypatch.setattr(sources_db, "SOURCES_DB_PATH", path)
        miss = json.loads(_run(server_module.handle_query_ulif({"word": "пилосмок", "sections": ["paradigm"]}))[0].text)
        assert miss["status"] == "unavailable"
        assert miss["reason"] == "local_copy_incomplete"
        hit = json.loads(_run(server_module.handle_query_ulif({"word": "великий", "sections": ["paradigm"]}))[0].text)
        assert hit["status"] == "ok"
        records = json.loads(_run(server_module.handle_query_ulif_records({"words": ["пилосмок"]}))[0].text)
        assert records["local_copy"]["complete"] is False
        assert records["records"][0]["status"] == "unavailable"
        assert records["records"][0]["authoritative"] is False

    @pytest.mark.parametrize("table", ["ulif_forms", "ulif_forms_failures", "ulif_dictua_sections"])
    def test_complete_receipt_without_a_copy_table_cannot_decide_a_miss(self, server_module, ulif_local, table):
        conn = sqlite3.connect(ulif_local)
        conn.execute(f"DROP TABLE {table}")
        conn.commit()
        conn.close()
        miss = json.loads(_run(server_module.handle_query_ulif({"word": "пилосмок", "sections": ["paradigm"]}))[0].text)
        assert miss["status"] == "unavailable"
        assert miss["local_copy"]["complete"] is False
        assert table in miss["local_copy"]["missing_tables"]

    @pytest.mark.parametrize("kind", ["synonyms", "antonyms", "phraseology"])
    def test_relation_tools_answer_locally(self, server_module, ulif_local, kind):
        handler = getattr(server_module, f"handle_query_ulif_{kind}")
        result = json.loads(_run(handler({"word": "великий"}))[0].text)
        assert result["status"] == "ok"
        assert ("ВЕЛИЧЕ́ЗНИЙ" in json.dumps(result, ensure_ascii=False)) is (kind == "synonyms")
        miss = json.loads(_run(handler({"word": "пилосмок"}))[0].text)
        assert miss["status"] == "not_found" and miss["authoritative"] is True

    def test_relation_tools_render_each_checked_homonym(self, server_module, ulif_local):
        text = _run(server_module.handle_query_ulif_synonyms({"word": "замок"}))[0].text
        assert "1: за́мок" in text
        assert "ПАЛА́Ц" in text

    def test_records_miss_is_authoritative_on_a_complete_copy(self, server_module, ulif_local):
        response = json.loads(_run(server_module.handle_query_ulif_records({"words": ["пилосмок"]}))[0].text)
        assert response["local_copy"]["complete"] is True
        assert response["records"][0]["status"] == "not_found"
        assert response["records"][0]["authoritative"] is True
        # A stress-marked query reaches the checked register entry.
        stressed = json.loads(_run(server_module.handle_query_ulif_records({"words": ["вели́кий"]}))[0].text)
        assert stressed["records"][0]["entries"][0]["canonical_headword"] == "вели́кий"


class TestQueryUlifRecordsHandler:
    def test_records_and_receipt_do_not_open_two_source_connections(self, server_module, ulif_local, monkeypatch):
        from wiki import sources_db

        opened = []
        open_readonly = sources_db.open_readonly

        def capture(path, **kwargs):
            opened.append(path)
            return open_readonly(path, **kwargs)

        monkeypatch.setattr(sources_db, "open_readonly", capture)
        result = _run(server_module.handle_query_ulif_records({"words": ["пилосмок"]}))
        assert opened == [ulif_local]
        response = json.loads(result[0].text)
        assert response["records"][0]["authoritative"] is True
        assert response["local_copy"]["source_fingerprint"] == ULIF_FINGERPRINT

    def test_query_ulif_records_schema(self, server_module):
        tools = _run(server_module.list_tools())
        record_tool = next(t for t in tools if t.name == "query_ulif_records")
        assert record_tool.input_schema["required"] == ["words"]
        assert record_tool.input_schema["properties"]["words"]["type"] == "array"
        assert record_tool.input_schema["properties"]["detail"]["enum"] == ["full", "compact"]

    def test_query_ulif_records_invalid_inputs(self, server_module):
        res1 = _run(server_module.handle_query_ulif_records({}))
        assert "invalid_input" in res1[0].text

        res2 = _run(server_module.handle_query_ulif_records({"words": []}))
        assert "invalid_input" in res2[0].text

        res3 = _run(server_module.handle_query_ulif_records({"words": ["стіл"], "detail": "invalid"}))
        assert "invalid_input" in res3[0].text

    def test_query_ulif_records_full_detail(self, server_module):
        mock_records = [
            {
                "word": "стіл",
                "normalized_query": "стіл",
                "status": "ok",
                "verified": True,
                "entry_count": 1,
                "entries": [
                    {
                        "entry_id": 1,
                        "homonym_index": 1,
                        "canonical_headword": "сті́л",
                        "sections": {
                            "paradigm": [{"rows": [["Називний", "сті́л"]], "raw_html": "<table>...</table>"}],
                        },
                    }
                ],
            }
        ]
        with patch("wiki.sources_db.get_ulif_records_with_local_copy", return_value=(mock_records, {})) as mock_fn:
            result = _run(server_module.handle_query_ulif_records({"words": ["стіл"], "detail": "full"}))
            mock_fn.assert_called_once_with(["стіл"])

        data = json.loads(result[0].text)
        assert data["detail"] == "full"
        assert data["record_count"] == 1
        assert "source" in data
        assert data["source"]["source_id"] == "ulif_dictua"
        assert data["records"][0]["entries"][0]["sections"]["paradigm"][0]["raw_html"] == "<table>...</table>"

    def test_query_ulif_records_compact_detail_strips_raw_html(self, server_module):
        mock_records = [
            {
                "word": "стіл",
                "normalized_query": "стіл",
                "status": "ok",
                "verified": True,
                "entries": [
                    {
                        "entry_id": 1,
                        "sections": {
                            "paradigm": [{"rows": [["Називний", "сті́л"]], "raw_html": "<table>...</table>"}],
                        },
                    }
                ],
            }
        ]
        with patch("wiki.sources_db.get_ulif_records_with_local_copy", return_value=(mock_records, {})):
            result = _run(server_module.handle_query_ulif_records({"words": ["стіл"], "detail": "compact"}))

        data = json.loads(result[0].text)
        assert data["detail"] == "compact"
        assert "detail_note" in data
        assert "raw_html" not in data["records"][0]["entries"][0]["sections"]["paradigm"][0]

    def test_query_ulif_records_truncates_at_200(self, server_module):
        words = [f"word_{i}" for i in range(250)]
        mock_records = [{"word": w, "status": "not_found", "verified": False, "entries": []} for w in words[:200]]
        with patch("wiki.sources_db.get_ulif_records_with_local_copy", return_value=(mock_records, {})) as mock_fn:
            result = _run(server_module.handle_query_ulif_records({"words": words}))
            assert len(mock_fn.call_args[0][0]) == 200

        data = json.loads(result[0].text)
        assert data["record_count"] == 200
        assert "warning" in data
        assert "truncated" in data["warning"]

    def test_search_text_subject_schema(self, server_module):
        tools = _run(server_module.list_tools())
        search_text = next(t for t in tools if t.name == "search_text")
        subject = search_text.input_schema["properties"]["subject"]
        assert subject["enum"] == list(server_module.CANONICAL_TEXTBOOK_SUBJECTS)
        assert "ukrmova" in subject["description"]
        assert "grade" not in search_text.input_schema["properties"]
        assert "trust_tier" not in search_text.input_schema["properties"]
        assert "BGE-M3" not in search_text.description

    def test_search_images_not_in_live_inventory(self, server_module):
        """Image search is deferred; do not advertise a no-op stub (#7026)."""
        tools = _run(server_module.list_tools())
        tool_names = {t.name for t in tools}
        assert "search_images" not in tool_names

    def test_search_literary_schema(self, server_module):
        tools = _run(server_module.list_tools())
        search_literary = next(t for t in tools if t.name == "search_literary")
        assert "work" not in search_literary.input_schema["properties"]
        assert "genre" not in search_literary.input_schema["properties"]
        assert "period" not in search_literary.input_schema["properties"]
        assert search_literary.input_schema["required"] == ["query"]

    def test_get_chunk_context_schema(self, server_module):
        tools = _run(server_module.list_tools())
        chunk_context = next(t for t in tools if t.name == "get_chunk_context")
        assert "window" not in chunk_context.input_schema["properties"]
        assert chunk_context.input_schema["required"] == ["chunk_id"]

    def test_get_full_text_schema(self, server_module):
        tools = _run(server_module.list_tools())
        full_text = next(t for t in tools if t.name == "get_full_text")
        assert "RAG" not in full_text.description
        assert full_text.input_schema["required"] == ["work"]

    def test_collection_stats_schema(self, server_module):
        tools = _run(server_module.list_tools())
        stats = next(t for t in tools if t.name == "collection_stats")
        assert "RAG" not in stats.description

    def test_verify_words_schema(self, server_module):
        tools = _run(server_module.list_tools())
        vw = next(t for t in tools if t.name == "verify_words")
        assert "words" in vw.input_schema["required"]
        props = vw.input_schema["properties"]["words"]
        assert props["type"] == "array"
        assert props["items"]["type"] == "string"

    def test_vet_vocabulary_schema(self, server_module):
        """Defect class: the supplemental definition helper presents itself as a primary source."""
        tools = _run(server_module.list_tools())
        tool = next(tool for tool in tools if tool.name == "vet_vocabulary")
        assert tool.input_schema["required"] == ["words"]
        assert tool.input_schema["properties"]["words"]["type"] == "array"
        definitions = tool.input_schema["properties"]["include_definitions"]
        assert definitions["default"] is False
        assert "СУМ-11" not in tool.description
        for hint in (tool.description, definitions["description"]):
            assert "supplemental" in hint
            assert "stored ВТС" in hint
            assert hint.index("query_ulif_records") < hint.index("СУМ-20") < hint.index("ВТС")

    def test_no_tool_offers_sum11(self, server_module):
        """Defect class: a door back to СУМ-11 in a tool name, an argument choice or a description."""
        tools = _run(server_module.list_tools())
        assert "search_definitions" not in {tool.name for tool in tools}
        attribution = next(tool for tool in tools if tool.name == "verify_source_attribution")
        assert not any(map(server_module._names_sum11, attribution.input_schema["properties"]["source"]["enum"]))
        assert all("search_definitions" not in tool.model_dump_json() for tool in tools)

    def test_old_tool_name_is_refused_with_the_modern_dictionaries(self, server_module):
        """Defect class: the old name answers again, or is refused without saying what to use instead."""
        content, is_error, outcome = _run(server_module._dispatch_tool_call("search_definitions", {"query": "мова"}))
        assert is_error is True
        assert outcome["error_code"] == "source_closed"
        hint = content[0].text
        assert "VESUM (verify_word) for form existence and grammar" in hint
        assert hint.index("ULIF") < hint.index("СУМ-20") < hint.index("ВТС")
        assert "Грінченко (search_grinchenko_1907) for historical Ukrainian attestation only" in hint

    def test_old_tool_name_refusal_reaches_the_caller(self, server_module):
        """Defect class: the wire layer hides the reason behind its generic failure text."""
        call = server_module.CallToolRequestParams(name="search_definitions", arguments={"query": "мова"})
        result = _run(server_module._execute_tool_call(None, call))
        assert result.is_error is True
        assert result.content[0].text == server_module.SUM11_REFUSAL

    @pytest.mark.parametrize("slug", ["sum", "СУМ-11", "sum_11"])
    def test_slovnyk_me_tools_refuse_sum11(self, server_module, slug):
        """Defect class: a slug spelling of СУМ-11 reaches the slovnyk.me lookup, alone or in a list."""
        with (
            patch("rag.source_query.slovnyk_me_lookup") as single,
            patch("wiki.sources_db.search_slovnyk_me_with_status") as several,
        ):
            one = _run(server_module.handle_query_slovnyk_me({"word": "тест", "dict": slug}))
            many = _run(server_module.handle_search_slovnyk_me({"query": "тест", "dictionaries": ["vts", slug]}))
        single.assert_not_called()
        several.assert_not_called()
        assert one[0].text == many[0].text == f"invalid_input: {server_module.SUM11_REFUSAL}"

    def test_verify_quote_schema(self, server_module):
        tools = _run(server_module.list_tools())
        vq = next(t for t in tools if t.name == "verify_quote")
        assert vq.input_schema["required"] == ["author", "text"]
        assert vq.input_schema["properties"]["min_confidence"]["default"] == 0.80

    def test_verify_source_attribution_schema(self, server_module):
        tools = _run(server_module.list_tools())
        tool = next(t for t in tools if t.name == "verify_source_attribution")
        assert tool.input_schema["required"] == ["source", "claim"]
        assert set(tool.input_schema["properties"]["source"]["enum"]) == {
            "grinchenko_1907",
            "esum",
            "antonenko_davydovych",
            "literary",
            "heritage",
            "wikipedia",
            "style_guide",
        }

    def test_verify_stress_schema(self, server_module):
        tools = _run(server_module.list_tools())
        tool = next(t for t in tools if t.name == "verify_stress")
        assert tool.input_schema["required"] == ["word"]
        assert "pos" in tool.input_schema["properties"]
        assert "tags" in tool.input_schema["properties"]
        assert "homonym" in tool.input_schema["properties"]
        assert tool.input_schema["properties"]["homonym"]["type"] == "integer"


# The live-site outage tests run as if no official edition were stored (#9610).
_PRAVOPYS_NOT_STORED = {"status": "store_unavailable", "reason": "missing_table"}


class TestLiveSourceUnavailable:
    """An outage (Cloudflare/network/HTTP failure) must never render as a
    false negative ('no entry'/'not found') — see #9005."""

    def test_slovnyk_me_unavailable_is_not_rendered_as_no_entry(self, server_module):
        unavailable = {
            "status": "unavailable",
            "word": "хата",
            "dict": "vts",
            "url": "https://slovnyk.me/dict/vts/хата",
            "challenge": True,
            "http_status": 403,
        }
        with patch("rag.source_query.slovnyk_me_lookup", return_value=unavailable):
            result = _run(server_module.handle_query_slovnyk_me({"word": "хата", "dict": "vts"}))
        text = result[0].text
        assert "unavailable" in text
        assert "No entry found" not in text
        assert "HTTP 403" in text
        assert "Cloudflare challenge detected" in text

    def test_slovnyk_me_200_challenge_renders_unavailable(self, server_module):
        """HTTP 200 Cloudflare challenge renders unavailable with challenge note (#9016)."""
        unavailable = {
            "status": "unavailable",
            "word": "хата",
            "dict": "vts",
            "url": "https://slovnyk.me/dict/vts/хата",
            "challenge": True,
            "http_status": 200,
        }
        with patch("rag.source_query.slovnyk_me_lookup", return_value=unavailable):
            result = _run(server_module.handle_query_slovnyk_me({"word": "хата", "dict": "vts"}))
        text = result[0].text
        assert "unavailable" in text
        assert "No entry found" not in text
        assert "HTTP 200" in text
        assert "Cloudflare challenge detected" in text

    def test_slovnyk_me_not_found_still_renders_no_entry(self, server_module):
        not_found = {"status": "not_found", "word": "жжжнемає", "dict": "vts", "url": "https://slovnyk.me/dict/vts/жжжнемає"}
        with patch("rag.source_query.slovnyk_me_lookup", return_value=not_found):
            result = _run(server_module.handle_query_slovnyk_me({"word": "жжжнемає", "dict": "vts"}))
        assert "No entry found" in result[0].text

    def test_slovnyk_me_unparseable_boundary_omits_text_with_short_notice(self, server_module):
        """Defect class: unattributable slovnyk.me page fails to explain why text was omitted (#15186 AC-07)."""
        unparseable = {
            "status": "unavailable",
            "word": "вигаданка",
            "dict": "vts",
            "url": "https://slovnyk.me/dict/vts/вигаданка",
            "http_status": 200,
            "challenge": False,
            "reason": "unparseable_page",
        }
        with patch("rag.source_query.slovnyk_me_lookup", return_value=unparseable):
            one = _run(server_module.handle_query_slovnyk_me({"word": "вигаданка", "dict": "vts"}))[0].text
        assert "boundary between the requested article and extracts" in one
        assert "unattributed text was omitted" in one
        assert "No entry found" not in one

        outage = [{"dictionary_slug": "vts", "word": "вигаданка", "error": "unparseable_page"}]
        with patch("wiki.sources_db.search_slovnyk_me_with_status", return_value=([], outage)):
            many = _run(server_module.handle_search_slovnyk_me({"query": "вигаданка", "dictionaries": ["vts"]}))[0].text
        assert "boundary between the requested article and extracts" in many
        assert "unattributed text was omitted" in many
        assert "No slovnyk.me results" not in many

    def test_search_slovnyk_me_names_the_use_role_of_restricted_rows(self, server_module):
        rows = [
            {"word": "шуба", "dictionary_slug": "newsum", "dictionary_label": "СУМ-20", "use_role": "candidate-discovery",
             "source_url": "https://slovnyk.me/dict/newsum/шуба", "text": "шуба", "score": 90.0},
            {"word": "шуба", "dictionary_slug": "vts", "dictionary_label": "ВТС", "use_role": "reference",
             "source_url": "https://slovnyk.me/dict/vts/шуба", "text": "шуба", "score": 80.0},
        ]
        with patch("wiki.sources_db.search_slovnyk_me_with_status", return_value=(rows, [])):
            text = _run(server_module.handle_search_slovnyk_me({"query": "шуба", "live": False}))[0].text
        first, second = text.split("### Result 2")
        assert "**Use role**: candidate-discovery" in first
        assert "official СУМ-20" in first
        assert "Use role" not in second

    def test_r2u_unavailable_is_not_rendered_as_no_translation(self, server_module):
        from rag.source_query import R2ULookupStatus

        with patch(
            "rag.source_query.r2u_translate_with_status",
            return_value=(R2ULookupStatus.SOURCE_UNAVAILABLE, []),
        ):
            result = _run(server_module.handle_query_r2u({"word": "привет"}))
        assert "unavailable" in result[0].text
        assert "No r2u translation found" not in result[0].text

    def test_r2u_not_found_still_renders_no_translation(self, server_module):
        from rag.source_query import R2ULookupStatus

        with patch(
            "rag.source_query.r2u_translate_with_status",
            return_value=(R2ULookupStatus.NOT_FOUND_WITHIN_VERIFIED_COVERAGE, []),
        ):
            result = _run(server_module.handle_query_r2u({"word": "жжжнемає"}))
        assert "No r2u translation found" in result[0].text

    def test_e2u_unavailable_is_not_rendered_as_no_translation(self, server_module):
        from rag.source_query import E2ULookupStatus

        with patch(
            "rag.source_query.e2u_translate_with_status",
            return_value=(E2ULookupStatus.SOURCE_UNAVAILABLE, []),
        ):
            result = _run(server_module.handle_query_e2u({"word": "house"}))
        assert "unavailable" in result[0].text
        assert "No e2u translation found" not in result[0].text

    def test_e2u_not_found_still_renders_no_translation(self, server_module):
        from rag.source_query import E2ULookupStatus

        with patch(
            "rag.source_query.e2u_translate_with_status",
            return_value=(E2ULookupStatus.NOT_FOUND_WITHIN_VERIFIED_COVERAGE, []),
        ):
            result = _run(server_module.handle_query_e2u({"word": "zzznotaword"}))
        assert "No e2u translation found" in result[0].text

    def test_grac_concordance_unavailable_is_not_rendered_as_no_results(self, server_module):
        with patch("rag.source_query.grac_concordance", return_value=None):
            result = _run(
                server_module.handle_query_grac({"query": "книга", "mode": "concordance"})
            )
        assert "unavailable" in result[0].text
        assert "No concordance results" not in result[0].text

    def test_grac_concordance_not_found_still_renders_no_results(self, server_module):
        with patch("rag.source_query.grac_concordance", return_value=[]):
            result = _run(
                server_module.handle_query_grac({"query": "zzznotaword", "mode": "concordance"})
            )
        assert "No concordance results" in result[0].text

    def test_grac_collocations_unavailable_is_not_rendered_as_no_results(self, server_module):
        with patch("rag.source_query.grac_collocations", return_value=None):
            result = _run(
                server_module.handle_query_grac({"query": "книга", "mode": "collocations"})
            )
        assert "unavailable" in result[0].text
        assert "No collocations found" not in result[0].text

    def test_grac_frequency_unavailable_is_not_rendered_as_zero_freq(self, server_module):
        with patch("rag.source_query.grac_frequency", return_value=None):
            result = _run(
                server_module.handle_query_grac({"query": "книга", "mode": "frequency"})
            )
        assert "unavailable" in result[0].text


class TestCallToolDispatch:
    """Test that call_tool routes to correct handlers."""

    def test_unknown_tool_returns_error(self, server_module):
        result = _run(server_module.call_tool("nonexistent_tool", {}))
        assert len(result) == 1
        assert "Unknown tool" in result[0].text

    def test_verify_word_dispatches(self, server_module):
        with patch.object(server_module, "handle_verify_word", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("verify_word", {"word": "тест"}))
            mock.assert_called_once_with({"word": "тест"})

    def test_verify_source_attribution_dispatches(self, server_module):
        with patch.object(server_module, "handle_verify_source_attribution", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            args = {"source": "grinchenko_1907", "claim": "коза"}
            _run(server_module.call_tool("verify_source_attribution", args))
            mock.assert_called_once_with(args)

    def test_verify_words_dispatches(self, server_module):
        with patch.object(server_module, "handle_verify_words", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("verify_words", {"words": ["тест"]}))
            mock.assert_called_once_with({"words": ["тест"]})

    def test_inspect_word_dispatches(self, server_module):
        with patch.object(server_module, "handle_inspect_word", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("inspect_word", {"word": "тест"}))
            mock.assert_called_once_with({"word": "тест"})

    def test_inspect_words_dispatches(self, server_module):
        with patch.object(server_module, "handle_inspect_words", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("inspect_words", {"words": ["тест"]}))
            mock.assert_called_once_with({"words": ["тест"]})

    def test_inspect_lemma_dispatches(self, server_module):
        with patch.object(server_module, "handle_inspect_lemma", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("inspect_lemma", {"lemma": "тест"}))
            mock.assert_called_once_with({"lemma": "тест"})

    def test_vet_vocabulary_dispatches(self, server_module):
        with patch.object(server_module, "handle_vet_vocabulary", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            args = {"words": ["тест"], "include_definitions": True}
            _run(server_module.call_tool("vet_vocabulary", args))
            mock.assert_called_once_with(args)

    def test_verify_quote_dispatches(self, server_module):
        with patch.object(server_module, "handle_verify_quote", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("verify_quote", {"author": "Шевченко", "text": "Та в Сибір загнали"}))
            mock.assert_called_once_with({"author": "Шевченко", "text": "Та в Сибір загнали"})

    def test_search_sources_dispatches(self, server_module):
        with patch.object(server_module, "handle_search_sources", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("search_sources", {"query": "голосні звуки"}))
            mock.assert_called_once_with({"query": "голосні звуки"})

    def test_search_text_handler_passes_subject_filter(self, server_module):
        hit = {
            "chunk_id": "chunk-1",
            "title": "Родовий відмінок",
            "section_title": "Родовий відмінок",
            "grade": "5",
            "author": "Авраменко",
            "subject": "ukrmova",
            "text": "Родовий відмінок у шкільному підручнику.",
        }
        with patch("wiki.sources_db.search_textbooks", return_value=[hit]) as mock:
            content, _envelope = _run(
                server_module.handle_search_text({"query": "родовий відмінок", "subject": "ukrmova", "limit": 3})
            )

        assert "Subject**: ukrmova" in content[0].text
        mock.assert_called_once()
        args, kwargs = mock.call_args
        assert "родовий" in args[0]
        assert args[1] == 3
        assert kwargs["subject"] == "ukrmova"

    def test_search_grinchenko_1907_dispatches(self, server_module):
        with patch.object(server_module, "handle_dict_search", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("search_grinchenko_1907", {"query": "тест"}))
            mock.assert_called_once_with({"query": "тест"}, "grinchenko_dict", "Грінченко")

    def test_search_slovnyk_me_dispatches(self, server_module):
        with patch.object(server_module, "handle_search_slovnyk_me", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("search_slovnyk_me", {"query": "тест"}))
            mock.assert_called_once_with({"query": "тест"})

    def test_search_heritage_dispatches(self, server_module):
        with patch.object(server_module, "handle_search_heritage", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("search_heritage", {"query": "тест"}))
            mock.assert_called_once_with({"query": "тест"})

    def test_check_modern_form_dispatches(self, server_module):
        with patch.object(server_module, "handle_check_modern_form", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("check_modern_form", {"word": "звір"}))
            mock.assert_called_once_with({"word": "звір"})

    def test_verify_stress_dispatches(self, server_module):
        with patch.object(server_module, "handle_verify_stress", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text="ok")]
            _run(server_module.call_tool("verify_stress", {"word": "замок", "pos": "VERB"}))
            mock.assert_called_once_with({"word": "замок", "pos": "VERB"})

    def test_handler_exception_returns_error_text(self, server_module):
        with patch.object(server_module, "handle_verify_word", new_callable=AsyncMock) as mock:
            mock.side_effect = RuntimeError("test error")
            result = _run(server_module.call_tool("verify_word", {"word": "тест"}))
            assert len(result) == 1
            assert "RuntimeError" in result[0].text
            assert "test error" in result[0].text

    def test_search_esum_placeholder_hint(self, server_module):
        with patch("wiki.sources_db.search_esum", return_value=[]):
            result = _run(server_module.handle_search_esum({"query": "тест"}))
            assert len(result) == 1
            assert '"status": "not_implemented"' in result[0].text
            assert "goroh.pp.ua/Етимологія/тест" in result[0].text

    def test_query_sum20_formats_offline_official_records(self, server_module):
        record = {
            "source_id": "sum20_official",
            "source_record_id": "5",
            "stressed_headword": "АБАЖУ́Р",
            "pos": "ч.",
            "grammar": "а, ч.",
            "attribution_label": (
                "Словник української мови у 20 томах (УМІФ НАН України; "
                "Інститут мовознавства ім. О. О. Потебні НАН України)"
            ),
            "official_url": "https://sum20ua.com/?wordid=5",
            "retrieved_at": "2026-07-15T10:00:00+00:00",
            "content_sha256": "abc123",
            "parser_version": "sum20_official_v1",
            "status": "ok",
            "senses": [{"sense_order": 1, "definition": "Частина світильника", "register_labels": []}],
            "citations": [
                {
                    "citation_text": "На столику стояла свічка під абажуром",
                    "parsed_bib_fields": {"author": "Леся Українка"},
                }
            ],
        }
        with patch("wiki.sources_db.query_sum20", return_value=[record]) as mock:
            result = _run(server_module.handle_query_sum20({"word": "абажур"}))

        mock.assert_called_once_with("абажур")
        text = result[0].text
        assert "https://sum20ua.com/?wordid=5" in text
        assert "Леся Українка" in text
        assert "slovnyk.me" not in text

    def test_query_sum20_labels_mirror_records_with_their_provenance(self, server_module):
        record = {
            "source_id": "sum20_slovnyk_mirror",
            "source_role": "mirror",
            "official_relation": "mirror_only",
            "rule_version": "sum20-mirror-rule-v1",
            "source_record_id": "https://slovnyk.example/dict/newsum/берег",
            "headword": "берег",
            "stressed_headword": "БЕ́РЕГ",
            "attribution_label": "Словник української мови у 20 томах — копія slovnyk.me (newsum); fixture",
            "source_url": "https://slovnyk.example/dict/newsum/берег",
            "mirror": "slovnyk.me newsum",
            "retrieved_at": "2026-10-01T00:00:00+00:00",
            "content_sha256": "def456",
            "article_text": "берег БЕ́РЕГ, а, ч. Synthetic fixture article.",
            "senses": [],
            "citations": [],
        }
        with patch("wiki.sources_db.query_sum20", return_value=[record]):
            text = _run(server_module.handle_query_sum20({"word": "берег"}))[0].text

        assert text.startswith("**СУМ-20 mirror entries for 'берег'**")
        assert "Official СУМ-20 entries" not in text and "No official" not in text
        for expected in ("mirror · mirror_only", "https://slovnyk.example/dict/newsum/берег",
                         "retrieved 2026-10-01T00:00:00+00:00", "Synthetic fixture article."):
            assert expected in text


class TestVerifyWordHandler:
    """Test verify_word handler formatting."""

    def test_not_found(self, server_module):
        with patch("scripts.verification.vesum.verify_word", return_value=[]):
            content, outcome = _run(server_module.handle_verify_word({"word": "взяйте"}))
            assert "NOT FOUND" in content[0].text
            assert outcome["disposition"] == "not_found"
            assert outcome["success"] is False

    def test_found(self, server_module, monkeypatch):
        monkeypatch.setattr(server_module, "_vesum_source_version", lambda: VESUM_FIXTURE_VERSION)
        mock_matches = [VESUM_FIXTURE_MATCH]
        with patch("scripts.verification.vesum.verify_word", return_value=mock_matches):
            content, outcome = _run(server_module.handle_verify_word({"word": "читай"}))
            assert "читати" in content[0].text
            assert "verb" in content[0].text
            assert "1 analysis (1 distinct lemma)" in content[0].text
            assert outcome["disposition"] == "supported"
            assert outcome["success"] is True
            assert outcome["result"] == {
                "word": "читай",
                "pos_filter": None,
                "matches": mock_matches,
            }
            assert outcome["evidence_identifiers"] == [server_module._typed_identifier("vesum", outcome["result"])]

    def test_found_refuses_unversioned_source(self, server_module, monkeypatch):
        monkeypatch.setattr(server_module, "_vesum_source_version", lambda: "vesum-source-unversioned")
        with (
            patch("scripts.verification.vesum.verify_word", return_value=[VESUM_FIXTURE_MATCH]),
            pytest.raises(server_module.v4_handlers.OperationRefused, match="Sources version unproved"),
        ):
            _run(server_module.handle_verify_word({"word": "читай"}))

    def test_passes_pos_filter(self, server_module, monkeypatch):
        # A miss under a pos_filter is checked against the VESUM POS set; this test owns that set.
        monkeypatch.setattr(server_module, "_vesum_pos_values", lambda _view: frozenset({"noun", "verb"}))
        with patch("scripts.verification.vesum.verify_word", return_value=[]) as mock:
            content, outcome = _run(server_module.handle_verify_word({"word": "тест", "pos_filter": "noun"}))
            mock.assert_called_once_with("тест", "noun")
            assert "NOT FOUND" in content[0].text
            assert outcome["disposition"] == "not_found"
            assert outcome["success"] is False


class TestVerifyWordsHandler:
    """Test verify_words handler formatting."""

    def test_batch_results(self, server_module):
        mock_results = {
            "стій": [{"lemma": "стояти", "pos": "verb", "tags": "verb:imperf:impr:s:2"}],
            "взяйте": [],
        }
        with patch("scripts.verification.vesum.verify_words", return_value=mock_results):
            content, outcome = _run(server_module.handle_verify_words({"words": ["стій", "взяйте"]}))
            text = content[0].text
            assert "Found: 1/2" in text
            assert "**стій** — FOUND" in text
            assert "**взяйте** — NOT FOUND" in text
            assert outcome["disposition"] == "partial"
            assert outcome["success"] is False


class TestVerifyBadForms:
    """#15186 follow-up: verify_word and verify_words distinguish VESUM 'bad' forms from unknown words."""

    @staticmethod
    def _build_vesum_db(path: Path) -> Path:
        conn = sqlite3.connect(path)
        conn.executescript(
            """
            CREATE TABLE forms_all (
                id INTEGER PRIMARY KEY,
                entry_id INTEGER NOT NULL,
                word_form TEXT NOT NULL,
                lemma TEXT NOT NULL,
                pos TEXT NOT NULL,
                tags TEXT NOT NULL,
                source_comment TEXT,
                source_location TEXT NOT NULL,
                word_form_folded TEXT NOT NULL,
                lemma_folded TEXT NOT NULL
            );
            CREATE TABLE form_markers (
                form_id INTEGER NOT NULL,
                marker TEXT NOT NULL,
                origin TEXT NOT NULL,
                marker_class TEXT NOT NULL,
                PRIMARY KEY (form_id, marker, origin)
            );
            CREATE VIEW forms AS
            SELECT word_form, lemma, tags, pos
            FROM forms_all AS form
            WHERE NOT EXISTS (
                SELECT 1 FROM form_markers AS marker
                WHERE marker.form_id = form.id AND marker.marker IN ('bad', 'obsc', 'subst')
            );
            """
        )
        rows = [
            (1, 10, "читай", "читати", "verb", "verb:imperf:impr:s:2", None, "1-1", "читай", "читати"),
            (2, 20, "Єгіпет", "Єгіпет", "noun", "noun:inanim:m:v_naz:prop:geo:bad", None, "2-1", "єгіпет", "єгіпет"),
            (3, 20, "Єгіпет", "Єгіпет", "noun", "noun:inanim:m:v_zna:prop:geo:bad", None, "2-2", "єгіпет", "єгіпет"),
            (4, 30, "Кріт", "Кріт", "noun", "noun:anim:m:v_naz:prop:lname", None, "3-1", "кріт", "кріт"),
            (5, 31, "Кріт", "Кріт", "noun", "noun:inanim:m:v_naz:prop:geo:bad", None, "3-2", "кріт", "кріт"),
            (6, 31, "Кріт", "Кріт", "noun", "noun:inanim:m:v_zna:prop:geo:bad", None, "3-3", "кріт", "кріт"),
            (7, 40, "ІІ", "ІІ", "number", "number:latin:bad", None, "4-1", "іі", "іі"),
        ]
        conn.executemany("INSERT INTO forms_all VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
        conn.executemany(
            "INSERT INTO form_markers VALUES (?,?,?,?)",
            [(fid, "bad", "tag", "invalid") for fid in (2, 3, 5, 6, 7)],
        )
        conn.commit()
        conn.close()
        return path

    @pytest.fixture
    def vesum_db(self, tmp_path, monkeypatch, server_module):
        from lu_machinery.storage.topology import ENV_VESUM_DB

        from scripts.verification import vesum

        db_path = self._build_vesum_db(tmp_path / "vesum_bad_fixture.db")
        monkeypatch.setenv(ENV_VESUM_DB, str(db_path))
        vesum.close_vesum_conn()
        monkeypatch.setattr(server_module, "_vesum_source_version", lambda: VESUM_FIXTURE_VERSION)
        yield db_path
        vesum.close_vesum_conn()

    def test_bad_only_word_reports_marked_bad_with_lemma_and_tags_in_both_tools(self, server_module, vesum_db):
        """Defect class: verify_word and verify_words misreport VESUM 'bad'-only forms as NOT FOUND."""
        one_content, one_outcome = _run(server_module.handle_verify_word({"word": "Єгіпет"}))
        one_text = one_content[0].text
        assert "MARKED BAD in VESUM" in one_text
        assert "NOT FOUND" not in one_text
        assert "Єгіпет" in one_text
        assert "noun:inanim:m:v_naz:prop:geo:bad" in one_text
        assert "noun:inanim:m:v_zna:prop:geo:bad" in one_text
        assert one_outcome["disposition"] == "not_found"
        assert one_outcome["success"] is False
        assert one_outcome["status"] == "empty"
        assert one_outcome["match_count"] == 0
        assert one_outcome["hits"] == []
        assert one_outcome["evidence_identifiers"] == []
        assert one_outcome["result"]["matches"] == []
        assert one_outcome["summary_prose"] == one_text

        batch_content, batch_outcome = _run(
            server_module.handle_verify_words({"words": ["Єгіпет", "читай", "взяйте"]})
        )
        batch_text = batch_content[0].text
        assert "Found: 1/3 | Marked bad: 1 | Not found: 1" in batch_text
        assert "- **Єгіпет** — MARKED BAD in VESUM" in batch_text
        assert "noun:inanim:m:v_naz:prop:geo:bad" in batch_text
        assert "noun:inanim:m:v_zna:prop:geo:bad" in batch_text
        assert "- **читай** — FOUND" in batch_text
        assert "- **взяйте** — NOT FOUND" in batch_text
        assert batch_outcome["disposition"] == "partial"
        assert batch_outcome["success"] is False
        assert batch_outcome["result"]["found"] == 1
        assert batch_outcome["result"]["matches"]["Єгіпет"] == []
        assert batch_outcome["match_count"] == 1
        assert batch_outcome["summary_prose"] == batch_text

        # Bad-only form whose POS ('number') exists only in forms_all is still reported as MARKED BAD.
        num_content, num_outcome = _run(server_module.handle_verify_word({"word": "ІІ", "pos_filter": "number"}))
        assert "MARKED BAD in VESUM" in num_content[0].text
        assert "number:latin:bad" in num_content[0].text
        assert num_outcome["disposition"] == "not_found"

    def test_mixed_good_and_bad_word_stays_found_and_names_bad_analysis(self, server_module, vesum_db):
        """Defect class: a form with both good and 'bad' analyses loses FOUND status or hides the 'bad' analysis."""
        one_content, one_outcome = _run(server_module.handle_verify_word({"word": "Кріт"}))
        one_text = one_content[0].text
        assert "'Кріт' — matches in VESUM:" in one_text
        assert "noun:anim:m:v_naz:prop:lname" in one_text
        assert 'Also marked "bad" in VESUM:' in one_text
        assert "noun:inanim:m:v_naz:prop:geo:bad" in one_text
        assert one_outcome["disposition"] == "supported"
        assert one_outcome["success"] is True
        assert one_outcome["match_count"] == 1
        assert len(one_outcome["evidence_identifiers"]) == 1
        assert one_outcome["summary_prose"] == one_text

        batch_content, batch_outcome = _run(server_module.handle_verify_words({"words": ["Кріт"]}))
        batch_text = batch_content[0].text
        assert "Found: 1/1\n" in batch_text
        assert "- **Кріт** — FOUND" in batch_text
        assert 'also marked "bad" in VESUM:' in batch_text
        assert "noun:inanim:m:v_naz:prop:geo:bad" in batch_text
        assert batch_outcome["disposition"] == "supported"
        assert batch_outcome["success"] is True
        assert batch_outcome["match_count"] == 1
        assert batch_outcome["summary_prose"] == batch_text

    def test_unknown_word_unchanged_and_readers_refuse_bad_word(self, server_module, vesum_db):
        """Defect class: bad-form reporting alters unknown-word prose or lets downstream readers accept 'bad' forms."""
        from scripts.review.receipts.outcomes import classify_outcome
        from scripts.story_checks.check import _answered
        from scripts.verification import vesum

        # AC-03: unknown word output is unchanged letter for letter.
        one_unknown, _ = _run(server_module.handle_verify_word({"word": "взяйте"}))
        assert one_unknown[0].text == (
            "0 analyses (0 distinct lemmas)\n\n"
            "'взяйте' — NOT FOUND in VESUM. This word form may not exist in standard Ukrainian."
        )
        batch_unknown, _ = _run(server_module.handle_verify_words({"words": ["взяйте"]}))
        assert batch_unknown[0].text == (
            "0 analyses (0 distinct lemmas)\n\n"
            "Batch verification: 1 words\n\n"
            "Found: 0/1\n\n"
            "- **взяйте** — NOT FOUND"
        )

        # AC-05: Python vesum.verify_words still refuses a bad-only word.
        assert vesum.verify_words(["Єгіпет", "читай"])["Єгіпет"] == []
        assert len(vesum.verify_words(["Єгіпет", "читай"])["читай"]) == 1

        # AC-05: story_checks._answered refuses bad-only and accepts good/mixed.
        batch_content, _ = _run(server_module.handle_verify_words({"words": ["Єгіпет", "Кріт", "читай", "взяйте"]}))
        assert _answered(batch_content[0].text, ["Єгіпет", "Кріт", "читай", "взяйте"], "FOUND") == {"Кріт", "читай"}

        # AC-05: review receipts classify bad-only calls as 0 hits / no_hits.
        bad_one, _ = _run(server_module.handle_verify_word({"word": "Єгіпет"}))
        assert classify_outcome("verify_word", "ok", bad_one[0].text, arguments={"word": "Єгіпет"})["hits"] == 0
        bad_batch, _ = _run(server_module.handle_verify_words({"words": ["Єгіпет"]}))
        assert classify_outcome("verify_words", "ok", bad_batch[0].text, arguments={"words": ["Єгіпет"]})["hits"] == 0
        mixed_batch, _ = _run(server_module.handle_verify_words({"words": ["Єгіпет", "читай", "взяйте"]}))
        assert (
            classify_outcome("verify_words", "ok", mixed_batch[0].text, arguments={"words": ["Єгіпет", "читай", "взяйте"]})[
                "hits"
            ]
            == 1
        )

    def test_bad_form_lookup_fails_safe_on_legacy_schema_invalid_pos_and_db_error(
        self, server_module, tmp_path, monkeypatch, vesum_db
    ):
        """Defect class: bad-form lookup breaks on legacy schema, accepts unknown pos_filter, or hides SQLite errors."""
        from lu_machinery.storage.topology import ENV_VESUM_DB

        from scripts.verification import vesum

        # Unknown pos_filter still fails closed as invalid_input even for a bad-only word.
        bad_pos_one, bad_pos_one_out = _run(server_module.handle_verify_word({"word": "Єгіпет", "pos_filter": "bogus"}))
        assert "invalid_input" in bad_pos_one[0].text
        assert bad_pos_one_out["disposition"] == "invalid_input"
        bad_pos_batch, bad_pos_batch_out = _run(
            server_module.handle_verify_words({"words": ["Єгіпет"], "pos_filter": "bogus"})
        )
        assert "invalid_input" in bad_pos_batch[0].text
        assert bad_pos_batch_out["disposition"] == "invalid_input"

        # SQLite failure during bad-form lookup must propagate (not render as NOT FOUND).
        with patch("scripts.verification.vesum.find_bad_forms", side_effect=sqlite3.OperationalError("locked")):
            content, is_error, _ = _run(server_module._dispatch_tool_call("verify_word", {"word": "Єгіпет"}))
            assert is_error is True
            assert "NOT FOUND" not in content[0].text

        # Legacy forms-only DB (no forms_all/form_markers) fails safe without crashing.
        legacy_db = tmp_path / "legacy.db"
        conn = sqlite3.connect(legacy_db)
        conn.execute("CREATE TABLE forms (word_form TEXT, lemma TEXT, tags TEXT, pos TEXT)")
        conn.commit()
        conn.close()
        monkeypatch.setenv(ENV_VESUM_DB, str(legacy_db))
        vesum.close_vesum_conn()
        content, outcome = _run(server_module.handle_verify_word({"word": "Єгіпет"}))
        assert "NOT FOUND" in content[0].text
        assert outcome["disposition"] == "not_found"


class TestCheckModernFormHandler:
    """CI-visible shape guard for handle_check_modern_form (#8402)."""

    def test_found_word_shape(self, server_module, monkeypatch):
        monkeypatch.setattr(server_module, "_vesum_source_version", lambda: VESUM_FIXTURE_VERSION)
        mock_matches = [
            {"lemma": "сонце", "pos": "noun", "tags": "noun:inanim:n:v_naz"},
        ]
        with patch("scripts.verification.vesum.verify_word", return_value=mock_matches):
            result = _run(server_module.handle_check_modern_form({"word": "сонце"}))
        assert isinstance(result, tuple) and len(result) == 2
        content, outcome = result
        assert isinstance(content, list)
        assert len(content) == 1
        assert isinstance(content[0], TextContent)
        data = json.loads(content[0].text)
        assert data["is_modern_codified"] is True
        assert data["has_archaic_form"] is False
        assert data["has_only_archaic_form"] is False
        assert isinstance(outcome, dict)
        assert outcome["tool"] == "check_modern_form"
        assert outcome["disposition"] == "supported"
        assert outcome["success"] is True

    def test_not_found_word_shape(self, server_module):
        with patch("scripts.verification.vesum.verify_word", return_value=[]):
            result = _run(server_module.handle_check_modern_form({"word": "невідоме"}))
        assert isinstance(result, tuple) and len(result) == 2
        content, outcome = result
        assert isinstance(content, list)
        assert len(content) == 1
        assert isinstance(content[0], TextContent)
        data = json.loads(content[0].text)
        assert data["is_modern_codified"] is False
        assert data["has_archaic_form"] is False
        assert data["has_only_archaic_form"] is False
        assert data["error"] == "Word not found in VESUM."
        assert isinstance(outcome, dict)
        assert outcome["tool"] == "check_modern_form"
        assert outcome["disposition"] == "not_found"
        assert outcome["success"] is False

    @pytest.mark.parametrize("invalid_args", [{"word": ""}, {"word": None}, {}, {"word": "   "}])
    def test_invalid_input_shape(self, server_module, invalid_args):
        result = _run(server_module.handle_check_modern_form(invalid_args))
        assert isinstance(result, tuple) and len(result) == 2
        content, outcome = result
        assert isinstance(content, list)
        assert len(content) == 1
        assert isinstance(content[0], TextContent)
        assert isinstance(outcome, dict)
        assert outcome["tool"] == "check_modern_form"
        assert outcome["disposition"] == "invalid_input"
        assert outcome["success"] is False

    def test_archaic_only_shape(self, server_module):
        mock_matches = [
            {"lemma": "старий", "pos": "adj", "tags": "adj:m:v_naz:arch"},
        ]
        with patch("scripts.verification.vesum.verify_word", return_value=mock_matches):
            result = _run(server_module.handle_check_modern_form({"word": "старий"}))
        assert isinstance(result, tuple) and len(result) == 2
        content, outcome = result
        assert isinstance(content, list)
        assert len(content) == 1
        assert isinstance(content[0], TextContent)
        data = json.loads(content[0].text)
        assert data["is_modern_codified"] is False
        assert data["has_archaic_form"] is True
        assert data["has_only_archaic_form"] is True
        assert isinstance(outcome, dict)
        assert outcome["tool"] == "check_modern_form"
        assert outcome["disposition"] == "negative"
        assert outcome["success"] is False


class TestVerifyStressHandler:
    """Test the verify_stress handler wires args through. The text channel is a one-line summary while the structured result keeps the full payload (#6515)."""

    def test_returns_summary_prose_and_retains_structured_result(self, server_module):
        payload = {
            "input": "замок",
            "lookup_key": "замок",
            "status": "ambiguous",
            "matches": [],
            "unresolvable_by_tags": True,
            "source": {"dictionary": "ukrainian-word-stress (ULIF-derived)"},
        }
        with patch("scripts.verification.stress.verify_stress", return_value=payload) as mock:
            content, outcome = _run(server_module.handle_verify_stress({"word": "замок"}))
            mock.assert_called_once_with("замок", None, None)
            assert outcome["result"] == payload
            assert outcome["summary_prose"] == content[0].text
            assert "\n" not in content[0].text
            assert not content[0].text.lstrip().startswith("{")
            assert "замок" in content[0].text
            assert "ambiguous" in content[0].text
            assert outcome["disposition"] == "ambiguous"
            assert outcome["success"] is False

    def test_passes_pos_and_tags(self, server_module):
        with patch("scripts.verification.stress.verify_stress", return_value={}) as mock:
            content, outcome = _run(
                server_module.handle_verify_stress({"word": "замок", "pos": "VERB", "tags": "Number=Sing"})
            )
            mock.assert_called_once_with("замок", "VERB", "Number=Sing")
            assert outcome["result"] == {}
            assert outcome["summary_prose"] == content[0].text
            assert not content[0].text.lstrip().startswith("{")
            assert outcome["disposition"] == "negative"
            assert outcome["success"] is False

    def test_forwards_bound_homonym_and_rejects_invalid_homonym(self, server_module, tmp_path, monkeypatch):
        """Defect: MCP verify_stress drops the optional homonym selector or accepts invalid homonym values."""
        version_db = tmp_path / "vesum-fixture.db"
        version_db.write_bytes(b"homonym-stress-version-fixture")
        monkeypatch.setattr("scripts.rag.config.VESUM_DB_PATH", version_db)
        ok_payload = {
            "input": "дякую",
            "lookup_key": "дякую",
            "status": "ok",
            "stress_source": "ulif",
            "matches": [{"stressed_form": "дя́кую", "vowel_indices": [1]}],
            "unresolvable_by_tags": False,
            "source": {"dictionary": "ukrainian-word-stress (ULIF-derived)", "digest": "a" * 64},
        }
        with patch("scripts.verification.stress.verify_stress", return_value=ok_payload) as mock:
            content, outcome = _run(
                server_module.handle_verify_stress({"word": "дякую", "lemma": "дякувати", "homonym": 1})
            )
            mock.assert_called_once_with("дякую", None, None, "дякувати", homonym=1)
            assert outcome["success"] is True
            assert outcome["disposition"] == "supported"
            assert "дя́кую" in content[0].text

        # homonym without lemma still forwards cleanly and fails closed on invalid input.
        bad_payload = {
            "input": "дякую",
            "lookup_key": "дякую",
            "status": "invalid_input",
            "error": "homonym must be a positive integer (>= 1)",
            "stress_source": None,
            "matches": [],
            "unresolvable_by_tags": False,
            "source": {"dictionary": "ukrainian-word-stress (ULIF-derived)"},
        }
        with patch("scripts.verification.stress.verify_stress", return_value=bad_payload) as mock:
            content, outcome = _run(server_module.handle_verify_stress({"word": "дякую", "homonym": 0}))
            mock.assert_called_once_with("дякую", None, None, None, homonym=0)
            assert outcome["success"] is False
            assert outcome["disposition"] == "invalid_input"

    def test_verify_stresses_forwards_homonym_and_rejects_invalid(self, server_module):
        """Defect: MCP verify_stresses silently drops homonym or accepts non-positive/boolean homonym."""
        with patch("scripts.verification.stress.verify_stresses", return_value={"words": [], "source": {}}) as mock:
            res = _run(server_module.handle_verify_stresses({"words": ["дякую"], "lemma": "дякувати", "homonym": 1}))
            mock.assert_called_once_with(["дякую"], None, None, "дякувати", homonym=1)
            assert json.loads(res[0].text) == {"words": [], "source": {}}

        for bad in (0, -2, True, "1"):
            res = _run(server_module.handle_verify_stresses({"words": ["дякую"], "homonym": bad}))
            body = json.loads(res[0].text)
            assert body["status"] == "error" and body["error_code"] == "invalid_input"


@pytest.fixture
def vocabulary_vet_fixtures():
    """One fixture payload for each source that composite vocabulary vetting uses."""
    return {
        "vesum": {
            "кіт": [{"lemma": "кіт", "pos": "noun", "tags": "noun:anim:m:v_naz"}],
            "вигадане": [],
        },
        "cefr": {"кіт": [{"level": "A1"}], "вигадане": []},
        "shadow": {
            "кіт": {
                "matches_russian": False,
                "russian_lemma": None,
                "confidence": 0.0,
            },
            "вигадане": {
                "matches_russian": True,
                "russian_lemma": "выдуманный",
                "confidence": 0.91,
            },
        },
        "sum20": {
            "кіт": [
                {"source_role": "official", "senses": [{"definition": "Свійська тварина."}], "article_text": "КІТ"},
                {"source_role": "mirror", "senses": [], "article_text": "КІТ 2, військова машина."},
            ],
        },
        "vts": {"хата": [{"text": "ХАТА, житлова будівля."}], "вигадане": []},
    }


class TestVetVocabularyHandler:
    def test_reports_all_sources_and_missing_word(self, server_module, vocabulary_vet_fixtures):
        """Defect class: a meaning without its source, a lost homonym, or a miss that reads like a meaning."""
        fixtures = vocabulary_vet_fixtures
        words = ["кіт", "хата", "вигадане"]
        with (
            patch("scripts.verification.vesum.verify_words", return_value=fixtures["vesum"]) as verify_words,
            patch("wiki.sources_db.query_cefr_levels", return_value=fixtures["cefr"]) as query_cefr,
            patch(
                "scripts.verification.check_ru_morph.check_russian_patterns_batch",
                return_value=fixtures["shadow"],
            ) as check_shadow,
            patch("wiki.sources_db.query_sum20", side_effect=lambda word: fixtures["sum20"].get(word, [])),
            patch("wiki.sources_db._table_columns", return_value={"word"}),
            patch("wiki.sources_db.search_slovnyk_me_entries_batch", return_value=fixtures["vts"]) as stored_vts,
        ):
            result = _run(server_module.handle_vet_vocabulary({"words": words, "include_definitions": True}))

        lines = result[0].text.splitlines()
        assert lines[0] == (
            "- **кіт** | VESUM: valid (lemma=кіт, pos=noun, tags=noun:anim:m:v_naz) "
            "| CEFR: A1 | Russian-shadow: not flagged (suspicion only, not a verdict) "
            "| Meaning: СУМ-20: Свійська тварина. // СУМ-20 mirror: КІТ 2, військова машина."
        )
        assert lines[1].endswith("| Meaning: ВТС: ХАТА, житлова будівля.")
        assert "**вигадане** | VESUM: not found" in lines[2]
        assert "Russian-shadow: suspected (suspicion only, not a verdict; russian_lemma=выдуманный" in lines[2]
        assert lines[2].endswith("| Meaning: no entry in СУМ-20 or the stored ВТС copy")
        assert "СУМ-11" not in result[0].text
        verify_words.assert_called_once_with(words)
        query_cefr.assert_called_once_with(words)
        stored_vts.assert_called_once_with(["хата", "вигадане"], dictionaries=["vts"])
        check_shadow.assert_called_once_with(words, verified_words={"кіт"})

    def test_missing_vts_store_is_not_reported_as_a_miss(self, server_module):
        """Defect class: a store that cannot be read is reported as "no entry"."""
        with (
            patch("wiki.sources_db.query_sum20", return_value=[]),
            patch("wiki.sources_db._table_columns", return_value=set()),
        ):
            meanings = server_module._vocabulary_meanings(["хата"])
        assert meanings == {"хата": "no entry in СУМ-20; the stored ВТС copy is unavailable"}

    def test_omits_gloss_without_definitions_toggle(self, server_module, vocabulary_vet_fixtures):
        fixtures = vocabulary_vet_fixtures
        with (
            patch("scripts.verification.vesum.verify_words", return_value=fixtures["vesum"]),
            patch("wiki.sources_db.query_cefr_levels", return_value=fixtures["cefr"]),
            patch(
                "scripts.verification.check_ru_morph.check_russian_patterns_batch",
                return_value=fixtures["shadow"],
            ),
            patch("wiki.sources_db.query_sum20") as query_sum20,
        ):
            result = _run(server_module.handle_vet_vocabulary({"words": ["кіт"]}))

        assert "Meaning:" not in result[0].text
        assert "Russian-shadow: not flagged (suspicion only, not a verdict)" in result[0].text
        query_sum20.assert_not_called()

    def test_honestly_truncates_after_500_words(self, server_module):
        words = [f"слово-{index}" for index in range(501)]
        first_500 = words[:500]
        with (
            patch(
                "scripts.verification.vesum.verify_words", return_value={word: [] for word in first_500}
            ) as verify_words,
            patch("wiki.sources_db.query_cefr_levels", return_value={}),
            patch(
                "scripts.verification.check_ru_morph.check_russian_patterns_batch",
                return_value={word: {"matches_russian": False} for word in first_500},
            ),
        ):
            result = _run(server_module.handle_vet_vocabulary({"words": words}))

        text = result[0].text
        assert text.startswith("Note: received 501 words; processed the first 500 (hard cap).")
        assert "**слово-499**" in text
        assert "**слово-500**" not in text
        verify_words.assert_called_once_with(first_500)


def _shevchenko_quote_hits():
    # Known-good source confirmed with mcp__sources__search_literary:
    # query="загнали в Сибір", chunk_id=d1b5c8a6_c0084, author="Шевченко Т."
    return [
        {
            "chunk_id": "d1b5c8a6_c0084",
            "title": "",
            "author": "Шевченко Т.",
            "year": 1814,
            "source_file": "ukrlib-shevchenko",
            "text": (
                "Що розлили з річку крові\n\nТа в Сибір загнали\n\nСвою шляхту, то вже й годі,\n\nУже й запишались."
            ),
        },
        {
            "chunk_id": "9976239a_c0473",
            "title": "",
            "author": "Шевченко Т.",
            "year": 1961,
            "source_file": "wave10-shevchenko-tvory-t1",
            "text": "Сибір неісходима,\n\nА тюрм, а люду! що й казать!",
        },
        {
            "chunk_id": "other_shevchenko",
            "title": "Садок вишневий коло хати",
            "author": "Т. Г. Шевченко",
            "year": 1847,
            "source_file": "fixture",
            "text": "Садок вишневий коло хати,\n\nХрущі над вишнями гудуть.",
        },
    ]


class TestVerifyQuoteHandler:
    """Test verify_quote fuzzy attribution checks."""

    def test_known_good_shevchenko_line_matches(self, server_module):
        with patch("wiki.sources_db.search_literary", return_value=_shevchenko_quote_hits()):
            result = _run(
                server_module.handle_verify_quote({"author": "Шевченко", "text": "Та в Сибір загнали Свою шляхту"})
            )
        data = json.loads(result[0].text)
        assert data["matched"] is True
        assert data["best_confidence"] >= 0.90
        assert data["matched_lines"][0]["context_chunk_id"] == "d1b5c8a6_c0084"

    def test_fabricated_fused_quote_returns_near_misses(self, server_module):
        with patch("wiki.sources_db.search_literary", return_value=_shevchenko_quote_hits()):
            result = _run(
                server_module.handle_verify_quote({"author": "Шевченко", "text": "Загнали в Сибір неісходиму"})
            )
        data = json.loads(result[0].text)
        assert data["matched"] is False
        assert len(data["matched_lines"]) == 3
        assert data["matched_lines"][0]["confidence"] < 0.80

    def test_author_variants_find_same_line(self, server_module):
        matched_ids = []
        for author in ["Шевченко", "Т. Г. Шевченко", "Тарас Шевченко"]:
            with patch("wiki.sources_db.search_literary", return_value=_shevchenko_quote_hits()):
                result = _run(
                    server_module.handle_verify_quote({"author": author, "text": "Та в Сибір загнали Свою шляхту"})
                )
            data = json.loads(result[0].text)
            assert data["matched"] is True
            matched_ids.append(data["matched_lines"][0]["context_chunk_id"])
        assert matched_ids == ["d1b5c8a6_c0084"] * 3

    def test_empty_text_returns_clean_error(self, server_module):
        result = _run(server_module.call_tool("verify_quote", {"author": "Шевченко", "text": ""}))
        assert "ValueError: text is required" in result[0].text
        assert "Traceback" not in result[0].text


class TestVerifySourceAttributionHandler:
    """Test verify_source_attribution handler routing and verdicts."""

    def test_grinchenko_1907_discusses_koza(self, server_module):
        with patch(
            "wiki.sources_db.search_grinchenko_1907",
            return_value=[{"headword": "коза", "definition": "коза — свійська тварина"}],
        ) as mock:
            result = _run(
                server_module.handle_verify_source_attribution({"source": "grinchenko_1907", "claim": "коза"})
            )

        mock.assert_called_once_with("коза", 5)
        data = json.loads(result[0].text)
        assert data["discusses"] is True
        assert data["evidence_count"] >= 1

    def test_antonenko_fake_claim_returns_completeness_note(self, server_module):
        with patch("wiki.sources_db.search_style_guide", return_value=[]) as mock:
            result = _run(
                server_module.handle_verify_source_attribution(
                    {"source": "antonenko_davydovych", "claim": "thisisdefinitelyfake999"}
                )
            )

        mock.assert_called_once_with("thisisdefinitelyfake999", 5)
        data = json.loads(result[0].text)
        assert data["discusses"] is False
        assert "completeness_note" in data

    @pytest.mark.parametrize("source", ["sum11", "СУМ-11", "SUM 11", "сум", "СУМ-11 (1970–1980)"])
    def test_sum11_claim_is_not_acceptable(self, server_module, source):
        """Defect class: a claim that leans on СУМ-11 comes back as usable evidence."""
        result = _run(server_module.handle_verify_source_attribution({"source": source, "claim": "ленінізм"}))
        data = json.loads(result[0].text)
        assert data["discusses"] is False
        assert data["acceptable"] is False
        assert data["evidence"] == []
        assert data["notice"] == server_module.SUM11_REFUSAL

    def test_invalid_source_returns_clean_error(self, server_module):
        result = _run(
            server_module.call_tool(
                "verify_source_attribution",
                {"source": "not_a_source", "claim": "коза"},
            )
        )

        assert len(result) == 1
        assert "Invalid source" in result[0].text
        assert "Traceback" not in result[0].text

    def test_empty_claim_returns_clean_error(self, server_module):
        result = _run(
            server_module.call_tool(
                "verify_source_attribution",
                {"source": "grinchenko_1907", "claim": " "},
            )
        )

        assert len(result) == 1
        assert "claim must be a non-empty string" in result[0].text
        assert "Traceback" not in result[0].text

    def test_wikipedia_route_uses_query_wikipedia_handler(self, server_module):
        text = "Wikipedia search: 'тест' — 1 results\n\n1. **Тест** — тестова сторінка"
        with patch.object(server_module, "handle_query_wikipedia", new_callable=AsyncMock) as mock:
            mock.return_value = [MagicMock(text=text)]
            result = _run(
                server_module.handle_verify_source_attribution({"source": "wikipedia", "claim": "тест", "limit": 2})
            )

        mock.assert_called_once_with({"query": "тест", "mode": "search", "limit": 2})
        assert json.loads(result[0].text)["discusses"] is True

    def test_wikipedia_route_failure_returns_completeness_note(self, server_module):
        with patch.object(server_module, "handle_query_wikipedia", new_callable=AsyncMock) as mock:
            mock.side_effect = RuntimeError("network down")
            result = _run(
                server_module.handle_verify_source_attribution({"source": "wikipedia", "claim": "тест", "limit": 2})
            )

        data = json.loads(result[0].text)
        assert data["discusses"] is False
        assert data["evidence_count"] == 0
        assert data["completeness_note"] == "Wikipedia query failed: network down"


class TestSearchSourcesHandler:
    """Test search_sources handler formatting."""

    def test_empty_results(self, server_module):
        with patch("wiki.sources_db.search_sources", return_value=[]):
            content, envelope = _run(server_module.handle_search_sources({"query": "голосні звуки"}))
            assert content[0].text == "No results found."
            assert envelope["status"] == "empty"
            assert envelope["match_count"] == 0
            assert envelope["hits"] == []

    def test_defaults_track_to_empty_string(self, server_module):
        with patch("wiki.sources_db.search_sources", return_value=[]) as mock:
            _run(server_module.handle_search_sources({"query": "голосні звуки"}))
            mock.assert_called_once_with("голосні звуки", track="", limit=10)

    def test_returns_summary_and_structured_hits(self, server_module):
        mock_hits = [
            {
                "chunk_id": "ukwiki:test-1",
                "corpus": "ukrainian_wiki",
                "title": "Голосні звуки",
                "text": "Голосні звуки творяться без перешкод.",
                "final_score": 0.91,
                "ranking": "keyword_rrf",
            }
        ]
        with patch("wiki.sources_db.search_sources", return_value=mock_hits) as mock:
            content, envelope = _run(
                server_module.handle_search_sources({"query": "голосні звуки", "track": "a1", "limit": 5})
            )
            mock.assert_called_once_with("голосні звуки", track="a1", limit=5)
            assert "Found 1 results" in content[0].text
            assert "1. ukwiki:test-1 — Голосні звуки (keyword_rrf)" in content[0].text
            assert content[0].text == envelope["summary_prose"]
            assert envelope["hits"] == mock_hits
            assert envelope["status"] == "ok"
            assert envelope["match_count"] == 1
            assert envelope["hits"][0]["chunk_id"] == "ukwiki:test-1"
            assert envelope["hits"][0]["ranking"] == "keyword_rrf"
            assert envelope["ranking"] == "keyword_rrf"

    def test_source_bodies_appear_once_on_wire(self, server_module, monkeypatch):
        bodies = [f"UNIQUE_SOURCE_BODY_{i}:" + "x" * 4000 for i in range(5)]
        hits = [
            {
                "chunk_id": f"source:{i}", "title": f"Title {i}",
                "text": body, "full_text": body, "final_score": 0.9 - i / 10,
                "ranking": "keyword_rrf",
            }
            for i, body in enumerate(bodies)
        ]
        original = copy.deepcopy(hits)
        monkeypatch.setattr(server_module, "_review_recorder", lambda: None)
        with patch("wiki.sources_db.search_sources", return_value=hits):
            result = _run(server_module._on_call_tool(
                None, CallToolRequestParams(name="search_sources", arguments={"query": "fixture", "limit": 5})
            ))

        assert result.is_error is False
        envelope = result.structured_content
        assert envelope["match_count"] == 5
        assert len(envelope["summary_prose"]) < 1500
        assert result.content[0].text == envelope["summary_prose"]
        assert envelope["hits"] == [{k: v for k, v in hit.items() if k != "full_text"} for hit in original]
        wire = result.model_dump_json(by_alias=True)
        for body in bodies:
            assert wire.count(body) == 1
        assert len(wire) < sum(map(len, bodies)) + 3000
        assert hits == original  # Presentation must not mutate the database result.

    @pytest.mark.parametrize(("hit", "expected"), [
        (
            {"text": "snippet", "full_text": "distinct complete body"},
            {"text": "snippet", "full_text": "distinct complete body"},
        ),
        ({"full_text": "body without a snippet"}, {"full_text": "body without a snippet"}),
        ({"text": "body without an alias"}, {"text": "body without an alias"}),
        ({"text": "", "full_text": ""}, {"text": ""}),
    ])
    def test_preserves_distinct_or_unpaired_text(self, server_module, hit, expected):
        original = copy.deepcopy(hit)
        with patch("wiki.sources_db.search_sources", return_value=[hit]):
            _, envelope = _run(server_module.handle_search_sources({"query": "fixture"}))
        assert envelope["hits"] == [expected]
        assert hit == original

    def test_summary_is_bounded_and_keeps_returned_order(self, server_module):
        hits = [
            {"chunk_id": f"source:{i}", "title": "Long title " * 500, "text": f"body:{i}"}
            for i in range(20)
        ]
        with patch("wiki.sources_db.search_sources", return_value=hits):
            content, envelope = _run(server_module.handle_search_sources({"query": "fixture", "limit": 20}))
        summary = content[0].text
        assert len(summary) < 1500
        assert summary.startswith("Found 20 results")
        assert "15 more results in structured hits." in summary
        assert [line.split(" — ")[0] for line in summary.splitlines()[1:6]] == [
            f"{i + 1}. source:{i}" for i in range(5)
        ]
        assert envelope["hits"] == hits

    def test_top_level_ranking_is_mixed_when_hits_differ(self, server_module):
        mock_hits = [
            {"corpus": "textbook_sections", "text": "Textbook hit", "ranking": "dense"},
            {"corpus": "modern_literary", "text": "Literary hit", "ranking": "keyword_rrf"},
        ]
        with patch("wiki.sources_db.search_sources", return_value=mock_hits):
            _, envelope = _run(server_module.handle_search_sources({"query": "слово"}))

        assert envelope["ranking"] == "mixed"

    def test_top_level_ranking_is_omitted_without_hit_metadata(self, server_module):
        archaic_hit = {"corpus": "archaic_literary", "text": "Archaic hit"}
        with patch("wiki.sources_db.search_sources", return_value=[archaic_hit]):
            _, envelope = _run(server_module.handle_search_sources({"query": "слово"}))

        assert "ranking" not in envelope


class TestCheckRussianShadowHandler:
    def test_handle_check_russian_shadow(self, server_module):
        with patch("scripts.verification.vesum.verify_word") as mock_verify_word:

            def mock_vesum(w):
                if w in ["получити", "здача"]:
                    return []
                return [{"lemma": w, "pos": "noun", "tags": ""}]

            mock_verify_word.side_effect = mock_vesum

            args = {"word": "получити", "threshold": 0.7}
            res = _run(server_module.handle_check_russian_shadow(args))

            assert len(res) == 1
            data = json.loads(res[0].text)
            assert data["matches_russian"] is True

            args = {"word": "привіт", "threshold": 0.7}
            res = _run(server_module.handle_check_russian_shadow(args))

            data = json.loads(res[0].text)
            assert data["matches_russian"] is False


@pytest.mark.usefixtures("requires_vesum_db")
class TestIntegrationSmoke:
    """Smoke tests using real database (no mocks). Skipped when data/vesum.db absent."""

    def test_smoke_verify_word_archaic(self, server_module):
        """Test verify_word with a word that has an archaic tag."""
        content, outcome = _run(server_module.handle_verify_word({"word": "звір"}))
        assert "**is_archaic**: True" in content[0].text
        assert "**is_archaic**: False" in content[0].text  # Because it has modern forms too
        assert outcome["disposition"] == "supported"
        assert outcome["success"] is True

    def test_smoke_verify_lemma_archaic(self, server_module):
        """Test verify_lemma with a lemma that has archaic forms."""
        content, outcome = _run(server_module.handle_verify_lemma({"lemma": "звір"}))
        assert "has_archaic_forms: True" in content[0].text
        assert "**is_archaic**: True" in content[0].text
        assert outcome["disposition"] == "supported"
        assert outcome["success"] is True

    def test_smoke_check_modern_form_mixed(self, server_module):
        """Test check_modern_form with a word that has both modern and archaic tags."""
        content, outcome = _run(server_module.handle_check_modern_form({"word": "звір"}))
        data = json.loads(content[0].text)
        assert data["is_modern_codified"] is True
        assert data["has_archaic_form"] is True
        assert data["has_only_archaic_form"] is False
        assert outcome["tool"] == "check_modern_form"
        assert outcome["disposition"] == "supported"
        assert outcome["success"] is True

    def test_smoke_check_modern_form_modern_only(self, server_module):
        """Test check_modern_form with a modern-only word."""
        content, outcome = _run(server_module.handle_check_modern_form({"word": "Сибір"}))
        data = json.loads(content[0].text)
        assert data["is_modern_codified"] is True
        assert data["has_archaic_form"] is False
        assert data["has_only_archaic_form"] is False
        assert outcome["tool"] == "check_modern_form"
        assert outcome["disposition"] == "supported"
        assert outcome["success"] is True

    def test_smoke_check_modern_form_archaic_only(self, server_module):
        """Test check_modern_form with an archaic-only word."""
        content, outcome = _run(server_module.handle_check_modern_form({"word": "аби-де"}))
        data = json.loads(content[0].text)
        assert data["is_modern_codified"] is False
        assert data["has_archaic_form"] is True
        assert data["has_only_archaic_form"] is True
        assert outcome["tool"] == "check_modern_form"
        assert outcome["disposition"] == "negative"
        assert outcome["success"] is False


class TestDictSearchQuoteBalance:
    """Test _quote_balanced_clip and handle_dict_search quote balancing (#7026)."""

    def test_clip_short_text_unchanged(self, server_module):
        short = "Короткий текст"
        assert server_module._quote_balanced_clip(short, 500) == short

    def test_clip_without_quotes_adds_ellipsis(self, server_module):
        long_text = "а" * 600
        clipped = server_module._quote_balanced_clip(long_text, 500)
        assert len(clipped) == 501  # 500 + '…'
        assert clipped.endswith("…")

    def test_clip_preserves_guillemets_lookahead(self, server_module):
        # Open quote inside first 500 chars, closing quote within lookahead (at 520)
        base = "Початок " + "а" * 470 + " «цитата на двадцять слів» продовження"
        clipped = server_module._quote_balanced_clip(base, 500)
        assert "«цитата на двадцять слів»" in clipped
        assert clipped.count("«") == clipped.count("»")

    def test_clip_trims_before_unclosed_quote_when_closing_too_far(self, server_module):
        # Open quote at char 480, but closing quote is 300 chars away
        base = "Початок " + "а" * 470 + " «дуже довга цитата " + "б" * 300 + "»"
        clipped = server_module._quote_balanced_clip(base, 500)
        assert "«" not in clipped
        assert clipped.count("«") == clipped.count("»")

    def test_clip_opener_at_cut_start_trimmed_when_unclosed(self, server_module):
        # Opening quote at index 0 when cut is before closing quote (#7026, #7038)
        text = "«" + "а" * 600 + "»"
        clipped = server_module._quote_balanced_clip(text, 100)
        assert "«" not in clipped
        assert clipped.count("«") == clipped.count("»")
        assert clipped == "…"

    def test_clip_nested_unclosed_quotes_iteratively_trimmed(self, server_module):
        # Nested unclosed quotes are iteratively trimmed until balanced (#7026, #7038)
        text = "Початок «перша «друга " + "а" * 600 + "»»"
        clipped = server_module._quote_balanced_clip(text, 100)
        assert "«" not in clipped
        assert clipped.count("«") == clipped.count("»")
        assert clipped == "Початок…"

    def test_handle_dict_search_clips_long_definitions(self, server_module):
        hit = {
            "word": "тест",
            "definition": "Початок " + "а" * 600,
        }
        with patch("wiki.sources_db.search_idioms", return_value=[hit]):
            content, envelope = _run(
                server_module.handle_dict_search({"query": "тест"}, "frazeolohichnyi", "Фразеологічний")
            )
            text = content[0].text
            assert "Found 1 results" in text
            assert "…" in text
            excerpt = next(line for line in text.splitlines() if line.startswith("- **Definition**:"))
            assert len(excerpt) < 530
            assert envelope["schema"] == "sources.tool-result.v1"
            assert envelope["match_count"] == 1
            assert envelope["tool"] == "search_idioms"

    def test_handle_dict_search_labels_each_homonym_sense(self, server_module):
        hits = [
            {"word": "За́мок", "sense_gloss": "(населений пункт в Україні)", "definition": "місто"},
            {"word": "за́мок", "sense_gloss": "(будівля)", "definition": "фортеця"},
        ]
        with patch("wiki.sources_db.search_idioms", return_value=hits):
            content, envelope = _run(
                server_module.handle_dict_search({"query": "замок"}, "frazeolohichnyi", "Фразеологічний")
            )
        text = content[0].text
        assert "Found 2 results" in text
        assert "- **Headword**: За́мок" in text
        assert "- **Sense**: (населений пункт в Україні)" in text
        assert "- **Headword**: за́мок" in text
        assert "- **Sense**: (будівля)" in text
        assert envelope["match_count"] == 2

    def test_ulif_relation_tools_render_every_ambiguous_homonym(self, server_module):
        ambiguous = {"status": "ambiguous", "normalized_query": "замок", "entries": [{"homonym_index": 1}, {"homonym_index": 2}]}
        records = [
            {
                "homonym_index": 1,
                "canonical_headword": "За́мок",
                "sense_gloss": "(населений пункт в Україні)",
                "sections": {"synonyms": [{"terms": [{"text": "МІСТО"}]}]},
            },
            {
                "homonym_index": 2,
                "canonical_headword": "за́мок",
                "sense_gloss": "(будівля)",
                "sections": {"synonyms": [{"terms": [{"text": "КРЕМЛЬ"}]}]},
            },
        ]
        for record in records:
            record["homonym_checked"] = 1
        with (
            patch("wiki.sources_db.query_ulif_local", return_value=ambiguous),
            patch("wiki.sources_db.search_ulif_dictua_sections", return_value=records),
        ):
            content = _run(server_module.handle_query_ulif_synonyms({"word": "замок"}))
        text = content[0].text
        assert "1: За́мок (населений пункт в Україні)" in text
        assert "2: за́мок (будівля)" in text
        assert "КРЕМЛЬ" in text
        assert "МІСТО" in text
        assert '"terms"' in text


def _wikipedia_page_body(text: str) -> str:
    """Article slice after the extract page header."""
    header, _, body = text.partition("\n\n")
    assert "**Next offset**:" in header
    return body


def _wikipedia_header_value(text: str, label: str) -> str:
    prefix = f"**{label}**: "
    for line in text.splitlines():
        if line.startswith(prefix):
            return line[len(prefix):]
    raise AssertionError(f"missing {label} in {text!r}")


def _multi_page_cyrillic_article() -> tuple[str, int, int]:
    """Article whose first nominal page-end falls inside «Київщина».

    Returns the article, the word-boundary cut, and the later paragraph cut.
    The first page's last 20% has no paragraph or sentence boundary. The next
    page has a paragraph break inside its last 20%, and that break is the
    rightmost one in the window.
    """
    page = 1000
    word = "Київщина"
    word_at = 995
    prefix = "мова " * (word_at // len("мова "))
    assert len(prefix) == word_at and prefix.endswith(" ")
    head = prefix + word
    assert head[page - 1].isalpha() and head[page].isalpha()
    assert head[word_at:word_at + len(word)] == word

    # Page 2 starts at word_at. Its nominal end is word_at + page, so the last
    # 20% begins 200 characters earlier. The paragraph cut sits inside that tail.
    paragraph_cut = 1902
    target = paragraph_cut - 2
    sentence = "Речення про мову. "
    span = target - len(head)
    filler = sentence * (span // len(sentence))
    gap_fill = "б" * (span - len(filler))
    middle = filler + gap_fill + "\n\n"
    assert len(head) + len(middle) == paragraph_cut
    hard_end = word_at + page
    quiet = ("абвгд " * 40)[: hard_end - paragraph_cut]
    assert "." not in quiet and "\n" not in quiet and "!" not in quiet and "?" not in quiet
    rest = "Ще одне речення про історію мови. " * 120
    article = head + middle + quiet + rest
    assert paragraph_cut < hard_end < len(article)
    return article, word_at, paragraph_cut


class TestWikipediaExtractPaging:
    """mode=extract returns the article in lossless pages (#8524)."""

    def _memory_cache(self):
        store: dict[tuple[str, str], str] = {}

        def get(mode, title, section=""):
            return store.get((mode, title))

        def put(mode, title, response, section=""):
            store[(mode, title)] = response

        cache = MagicMock()
        cache.get.side_effect = get
        cache.put.side_effect = put
        cache.is_negative.return_value = False
        return cache, store

    def _fetch(self, server_module, body: str, args: dict, *, cache):
        article = {
            "title": "Стаття",
            "url": "https://uk.wikipedia.org/wiki/Стаття",
            "extract": body,
        }
        with (
            patch("rag.wiki_cache.WikiCache", return_value=cache),
            patch("rag.source_query.wikipedia_extract", return_value=article) as extract,
        ):
            content = _run(server_module.handle_query_wikipedia({"query": "Стаття", "mode": "extract", **args}))
        return content[0].text, extract

    def test_tool_schema_documents_paging(self, server_module):
        tools = _run(server_module.list_tools())
        tool = next(item for item in tools if item.name == "query_wikipedia")
        assert (
            "long articles are returned in pages; request the next page with offset=<Next offset>"
            in tool.description
        )
        assert "offset" in tool.input_schema["properties"]
        assert "max_chars" in tool.input_schema["properties"]
        assert tool.input_schema["properties"]["offset"]["default"] == 0
        assert tool.input_schema["properties"]["max_chars"]["default"] == 6000

    def test_pages_concatenate_and_do_not_split_the_cyrillic_word(self, server_module):
        article, word_at, paragraph_cut = _multi_page_cyrillic_article()
        page = server_module._WIKIPEDIA_EXTRACT_PAGE_MIN
        assert article[page - 1].isalpha() and article[page].isalpha()
        assert not article[:page].endswith("Київщина")

        cache, store = self._memory_cache()
        payload = {
            "title": "Стаття",
            "url": "https://uk.wikipedia.org/wiki/Стаття",
            "extract": article,
        }
        offset = 0
        parts: list[str] = []
        cuts: list[int] = []
        with (
            patch("rag.wiki_cache.WikiCache", return_value=cache),
            patch("rag.source_query.wikipedia_extract", return_value=payload) as extract,
        ):
            for _ in range(12):
                content = _run(
                    server_module.handle_query_wikipedia(
                        {
                            "query": "Стаття",
                            "mode": "extract",
                            "offset": offset,
                            "max_chars": page,
                        }
                    )
                )
                text = content[0].text
                assert text.startswith("# Стаття\n**URL**: https://uk.wikipedia.org/wiki/Стаття\n")
                start_s, end_s = _wikipedia_header_value(text, "Chars").split(" of ")[0].split("–")
                assert int(start_s) == offset
                body = _wikipedia_page_body(text)
                parts.append(body)
                nxt = _wikipedia_header_value(text, "Next offset")
                if nxt == "end":
                    assert body == article[offset:]
                    break
                end = int(nxt)
                assert end == int(end_s)
                assert offset < end <= offset + page
                assert body == article[offset:end]
                joined = "".join(parts)
                boundary = len(joined)
                assert article[boundary - 1].isspace() or article[boundary].isspace()
                cuts.append(end)
                offset = end
            else:
                raise AssertionError("paging did not reach the end")
            extract.assert_called_once()

        assert "".join(parts) == article
        assert cuts[0] == word_at
        assert "Київщина" in parts[1]
        assert "Київщина" not in parts[0]
        assert paragraph_cut in cuts
        assert len(parts) >= 3
        cached = store[("extract", "Стаття")]
        assert "**Chars**" not in cached
        assert "**Next offset**" not in cached
        assert "**Truncated**" not in cached
        assert server_module._split_cached_wikipedia_extract(cached)[2] == article

    def test_last_page_reports_end_and_past_the_end_is_empty(self, server_module):
        article, _, _ = _multi_page_cyrillic_article()
        cache, _store = self._memory_cache()
        text, _extract = self._fetch(
            server_module,
            article,
            {"offset": 0, "max_chars": 1000},
            cache=cache,
        )
        assert _wikipedia_header_value(text, "Next offset") != "end"

        past = len(article) + 40
        empty, extract = self._fetch(
            server_module,
            article,
            {"offset": past, "max_chars": 1000},
            cache=cache,
        )
        extract.assert_not_called()
        assert _wikipedia_header_value(empty, "Next offset") == "end"
        assert (
            f"This page is empty: offset {past} is past the end of the article "
            f"({len(article)} characters)."
        ) in empty
        assert "Київщина" not in _wikipedia_page_body(empty)

    def test_sentence_boundary_in_the_last_fifth_ends_the_page(self, server_module):
        prefix = "мова " * 160
        ending = "кінець речення. "
        article = prefix + ending + ("б" * 400)
        cut = server_module._wikipedia_extract_page_end(article, 0, 1000)
        assert cut == len(prefix) + len(ending)
        assert article[cut - 2:cut] == ". "

    def test_max_chars_is_clamped(self, server_module):
        body = "слово " * 5000
        cache, _store = self._memory_cache()
        low, _extract = self._fetch(server_module, body, {"max_chars": 10}, cache=cache)
        default, _extract = self._fetch(server_module, body, {}, cache=cache)
        high, _extract = self._fetch(server_module, body, {"max_chars": 999999}, cache=cache)
        spans = []
        for text in (low, default, high):
            start_s, end_s = _wikipedia_header_value(text, "Chars").split(" of ")[0].split("–")
            spans.append(int(end_s) - int(start_s))
        low_span, default_span, high_span = spans
        assert server_module._WIKIPEDIA_EXTRACT_PAGE_MIN - len("слово ") < low_span <= 1000
        assert low_span > 10
        assert 6000 - len("слово ") < default_span <= 6000
        assert 20000 - len("слово ") < high_span <= 20000
        assert high_span > 6000

    def test_cache_stores_the_full_article_and_serves_any_page(self, server_module):
        article, word_at, _paragraph_cut = _multi_page_cyrillic_article()
        cache, store = self._memory_cache()
        first, extract = self._fetch(
            server_module,
            article,
            {"offset": 0, "max_chars": 1000},
            cache=cache,
        )
        extract.assert_called_once()
        stored = store[("extract", "Стаття")]
        assert stored == server_module._wikipedia_full_extract_text(
            "Стаття",
            "https://uk.wikipedia.org/wiki/Стаття",
            article,
        )
        assert _wikipedia_page_body(first) == article[:word_at]

        later, extract_again = self._fetch(
            server_module,
            article,
            {"offset": word_at, "max_chars": 1000},
            cache=cache,
        )
        extract_again.assert_not_called()
        assert f"**Chars**: {word_at}–" in later
        assert _wikipedia_page_body(later).startswith("Київщина")
        assert store[("extract", "Стаття")] == stored

    def test_legacy_full_article_cache_is_paged_without_a_network_call(self, server_module):
        article, word_at, _paragraph_cut = _multi_page_cyrillic_article()
        legacy = "\n".join(
            ["# Стаття", "**URL**: https://uk.wikipedia.org/wiki/Стаття", "", article]
        )
        with (
            patch("rag.wiki_cache.WikiCache") as cache_cls,
            patch("rag.source_query.wikipedia_extract") as extract,
        ):
            cache_cls.return_value.get.return_value = legacy
            cache_cls.return_value.is_negative.return_value = False
            content = _run(
                server_module.handle_query_wikipedia(
                    {"query": "Стаття", "mode": "extract", "offset": word_at, "max_chars": 1000}
                )
            )
        extract.assert_not_called()
        text = content[0].text
        assert text.split("\n")[2].startswith("**Chars**: ")
        assert "**Truncated**" not in text
        assert _wikipedia_page_body(text).startswith("Київщина")


class TestHealthEndpoint:
    """Test health endpoint contract (#7026)."""

    def test_handle_health_response(self, server_module):
        app = server_module.create_http_app()
        # The HTTP app has two real middleware layers: attempt auth outside
        # the unsupported-method guard. Unwrap both before route inspection.
        while not hasattr(app, "routes"):
            app = app.app
        route_paths = {getattr(r, "path", None) for r in app.routes}
        assert "/health" in route_paths
        assert "/sse" not in route_paths
        assert "/messages/" not in route_paths
        routes = [r for r in app.routes if getattr(r, "path", None) == "/health"]
        assert len(routes) == 1
        health_endpoint = routes[0].endpoint

        response = _run(health_endpoint(None))
        data = json.loads(response.body.decode("utf-8"))
        assert data["status"] == "ok"
        assert "commit_sha" in data
        assert "db_path" in data
        assert "sources.db" in data["db_path"]

    def test_repeated_health_calls_do_not_spawn_git(self, server_module):
        app = server_module.create_http_app()
        while not hasattr(app, "routes"):
            app = app.app
        endpoint = next(route.endpoint for route in app.routes if getattr(route, "path", None) == "/health")
        with patch("subprocess.run") as spawned:
            first = _run(endpoint(None))
            second = _run(endpoint(None))
        assert spawned.call_count == 0
        first_body = json.loads(first.body)
        second_body = json.loads(second.body)
        assert first_body["commit_sha"] == second_body["commit_sha"] == server_module._SERVER_GIT_COMMIT
        assert first_body["commit_sha"]

    def test_git_commit_failure_is_unknown(self, server_module, monkeypatch):
        def boom(*args, **kwargs):
            raise OSError("git missing")

        monkeypatch.setattr("subprocess.run", boom)
        assert server_module._detect_git_commit() == "unknown"


class TestCollectionStatsHandler:
    """Test collection_stats handler (#7026)."""

    def test_handle_collection_stats_dispatches(self, server_module):
        mock_stats = {
            "textbooks": 10,
            "esum_etymology": 20,
            "ua_gec_errors": 30,
            "sum20_articles": 40,
            "slovnyk_me_entries": 50,
            "wikipedia": 60,
        }
        with patch("wiki.sources_db.list_tables", return_value=mock_stats):
            result = _run(server_module.handle_collection_stats({}))
            data = json.loads(result[0].text)
            assert data["esum_etymology"] == 20
            assert data["ua_gec_errors"] == 30
            assert data["sum20_articles"] == 40
            assert data["slovnyk_me_entries"] == 50
            assert data["wikipedia"] == 60


class TestFileHashCaching:
    """Test _sha256_of_file caching, invalidation, replacement, and concurrency (#8221)."""

    def test_sha256_of_file_caches_across_invocations(self, server_module, tmp_path):
        test_file = tmp_path / "test_cache.bin"
        test_file.write_bytes(b"content-version-1")

        h1 = server_module._sha256_of_file(test_file)
        assert len(h1) == 64

        # Calling second time should return from cache without disk I/O
        with patch("builtins.open", side_effect=AssertionError("Should not re-read from disk")):
            h2 = server_module._sha256_of_file(test_file)
            assert h2 == h1

    def test_sha256_of_file_invalidates_on_mtime_change(self, server_module, tmp_path):

        test_file = tmp_path / "test_mtime.bin"
        test_file.write_bytes(b"data_version_1__")  # 16 bytes
        h1 = server_module._sha256_of_file(test_file)

        # Write same-length content so size remains strictly identical
        test_file.write_bytes(b"data_version_2__")  # 16 bytes
        # Explicitly update mtime by 1 second to isolate mtime invalidation from size
        st = test_file.stat()
        os.utime(test_file, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))

        h2 = server_module._sha256_of_file(test_file)
        assert h2 != h1

    def test_sha256_of_file_invalidates_on_replacement_with_preserved_mtime(self, server_module, tmp_path):
        """Atomic replacement with preserved mtime/size must invalidate via inode/ctime (#8221)."""

        target_file = tmp_path / "target_db.bin"
        replacement_file = tmp_path / "temp_db.bin"

        target_file.write_bytes(b"original_payload")  # 16 bytes
        h1 = server_module._sha256_of_file(target_file)

        # Create replacement file with different content of identical size
        replacement_file.write_bytes(b"replaced_payload")  # 16 bytes
        st_orig = target_file.stat()
        # Preserve original mtime
        os.utime(replacement_file, ns=(st_orig.st_atime_ns, st_orig.st_mtime_ns))

        # Atomic replace (moves replacement into target, altering inode)
        os.replace(replacement_file, target_file)

        h2 = server_module._sha256_of_file(target_file)
        assert h2 != h1

    def test_sha256_of_file_concurrent_cold_calls_deduplicated(self, server_module, tmp_path):
        """Concurrent cold reads must be synchronized by lock and deduplicate disk reads (#8221)."""
        import concurrent.futures

        test_file = tmp_path / "test_concurrent.bin"
        test_file.write_bytes(b"concurrent_payload_content")

        server_module._FILE_HASH_CACHE.clear()

        real_open = open
        open_count = 0
        open_lock = threading.Lock()

        def counting_open(file, *args, **kwargs):
            nonlocal open_count
            if str(test_file) in str(file):
                with open_lock:
                    open_count += 1
            return real_open(file, *args, **kwargs)

        # Run 8 concurrent threads on the same cold file
        with patch("builtins.open", side_effect=counting_open):
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
                futures = [executor.submit(server_module._sha256_of_file, test_file) for _ in range(8)]
                results = [f.result() for f in futures]

        assert len(set(results)) == 1
        assert len(results[0]) == 64
        # Proves that despite 8 concurrent callers, disk read was executed exactly once
        assert open_count == 1

    def test_sha256_of_file_waiting_callers_re_stat_inside_lock(self, server_module, tmp_path):
        """Callers waiting on lock must re-stat and cache the latest file state (#8221)."""
        test_file = tmp_path / "test_re_stat.bin"
        test_file.write_bytes(b"initial_state_payload")
        server_module._FILE_HASH_CACHE.clear()

        real_lock = server_module._FILE_HASH_LOCK
        caller_blocked = threading.Event()
        proceed_event = threading.Event()

        class HookedLock:
            def __enter__(self):
                # Caller has completed pre-lock stat and is now entering lock
                caller_blocked.set()
                assert proceed_event.wait(timeout=5.0)
                return real_lock.__enter__()

            def __exit__(self, *args):
                return real_lock.__exit__(*args)

        result_holder: dict[str, str] = {}

        def worker():
            result_holder["hash"] = server_module._sha256_of_file(test_file)

        with patch.object(server_module, "_FILE_HASH_LOCK", HookedLock()):
            t = threading.Thread(target=worker)
            t.start()

            # Wait until worker has completed pre-lock stat and reached lock
            assert caller_blocked.wait(timeout=5.0)

            # Mutate the file on disk while worker is blocked before lock
            test_file.write_bytes(b"mutated_state_payload_updated")
            proceed_event.set()

            t.join(timeout=5.0)
            assert not t.is_alive()

        # Worker re-stated inside lock, hashed mutated payload, and successfully cached it
        mutated_hash = hashlib.sha256(b"mutated_state_payload_updated").hexdigest()
        assert result_holder["hash"] == mutated_hash

        # Assert subsequent call hits cache without disk I/O
        with patch("builtins.open", side_effect=AssertionError("Should hit cache")):
            assert server_module._sha256_of_file(test_file) == mutated_hash


class TestSlovnykMeSearchOutage:
    """#9005: a live slovnyk.me outage in search_slovnyk_me is never rendered as 'No results'."""

    OUTAGE: ClassVar[list[dict]] = [{"dictionary_slug": "vts", "word": "тест", "error": "HTTP 403"}]

    def test_outage_with_no_hits_renders_unavailable(self, server_module):
        with patch("wiki.sources_db.search_slovnyk_me_with_status", return_value=([], self.OUTAGE)):
            result = _run(server_module.handle_search_slovnyk_me({"query": "тест"}))
        assert "UNAVAILABLE" in result[0].text
        assert "vts (HTTP 403)" in result[0].text
        assert "No slovnyk.me results" not in result[0].text

    def test_no_hits_and_no_outage_is_a_real_miss(self, server_module):
        with patch("wiki.sources_db.search_slovnyk_me_with_status", return_value=([], [])):
            result = _run(server_module.handle_search_slovnyk_me({"query": "тест"}))
        assert result[0].text.startswith("No slovnyk.me results")

    def test_hits_with_an_outage_are_marked_partial(self, server_module):
        hit = {"word": "тест", "dictionary_slug": "sum20", "source_url": "https://example.invalid", "text": "x"}
        with patch("wiki.sources_db.search_slovnyk_me_with_status", return_value=([hit], self.OUTAGE)):
            result = _run(server_module.handle_search_slovnyk_me({"query": "тест"}))
        assert "Partial results" in result[0].text
        assert "### Result 1" in result[0].text

    def test_search_slovnyk_me_200_challenge_renders_unavailable(self, server_module, monkeypatch):
        """HTTP 200 Cloudflare challenge during live search fallback reports UNAVAILABLE (#9016)."""
        from wiki import slovnyk_me, sources_db

        challenge_html = "<html><title>Just a moment...</title><body>Checking browser</body></html>"
        monkeypatch.setattr(sources_db, "_search_slovnyk_me_db", lambda *a, **k: [])
        monkeypatch.setattr(
            slovnyk_me.requests,
            "get",
            lambda *a, **k: MagicMock(status_code=200, text=challenge_html, raise_for_status=lambda: None),
        )
        result = _run(server_module.handle_search_slovnyk_me({"query": "тест", "live": True}))
        assert "UNAVAILABLE" in result[0].text
        assert "vts (HTTP 200)" in result[0].text
        assert "No slovnyk.me results" not in result[0].text


class TestWikipediaPravopysHeritageOutage:
    """#9005 r3: Wikipedia, Правопис and heritage outages are reported as unavailable, never as a miss."""

    @pytest.mark.parametrize("mode", ["summary", "search", "extract", "sections", "section"])
    def test_wikipedia_outage_is_unavailable_and_never_negative_cached(self, server_module, mode):
        from rag.source_query import WikipediaUnavailableError

        cache = MagicMock()
        cache.get.return_value = None
        name = {
            "summary": "wikipedia_summary",
            "search": "wikipedia_search",
            "extract": "wikipedia_extract",
            "sections": "wikipedia_sections",
            "section": "wikipedia_section_text",
        }[mode]
        with (
            patch("rag.wiki_cache.WikiCache", return_value=cache),
            patch(f"rag.source_query.{name}", side_effect=WikipediaUnavailableError("HTTP 403")) as fetch,
            patch.object(server_module, "_lookup_wikipedia_in_db", return_value=None),
        ):
            result = _run(server_module.handle_query_wikipedia({"query": "Стаття", "mode": mode, "section": 1}))
        assert fetch.call_args.kwargs.get("raise_unavailable") is True
        assert result[0].text.startswith(server_module.WIKIPEDIA_UNAVAILABLE_PREFIX)
        assert "HTTP 403" in result[0].text
        cache.put_negative.assert_not_called()
        cache.put.assert_not_called()

    def test_stale_negative_wikipedia_cache_revalidates_live(self, server_module, tmp_path):
        """Wikipedia negative-cache entries older than negative TTL are re-validated (#9016)."""
        import time

        from rag.wiki_cache import WikiCache

        db_path = tmp_path / "wiki_cache.db"
        cache = WikiCache(db_path=db_path, negative_ttl=60)
        cache.put_negative("summary", "Стаття")

        # Backdate the negative entry by 120s (> negative_ttl 60s)
        cache._conn.execute(
            "UPDATE wiki_cache SET fetched_at = ?",
            (int(time.time()) - 120,),
        )
        cache._conn.commit()

        article = {
            "title": "Стаття",
            "description": "Опис",
            "url": "https://uk.wikipedia.org/wiki/Стаття",
            "extract": "Текст статті",
        }
        with (
            patch("rag.wiki_cache.WikiCache", return_value=cache),
            patch("rag.source_query.wikipedia_summary", return_value=article) as fetch,
            patch.object(server_module, "_lookup_wikipedia_in_db", return_value=None),
        ):
            result = _run(server_module.handle_query_wikipedia({"query": "Стаття", "mode": "summary"}))

        fetch.assert_called_once()
        assert "(cached)" not in result[0].text
        assert "Текст статті" in result[0].text

    def test_pravopys_outage_is_unavailable(self, server_module):
        unavailable = {"status": "unavailable", "section": 3, "url": "u", "reason": "HTTP 403"}
        with (
            patch("rag.source_query.pravopys_offline", return_value=_PRAVOPYS_NOT_STORED),
            patch("rag.source_query.pravopys_section", return_value=unavailable) as fetch,
        ):
            result = _run(server_module.handle_query_pravopys({"topic": "3"}))
        content = result[0] if isinstance(result, tuple) else result
        assert fetch.call_args.kwargs.get("report_unavailable") is True
        assert "UNAVAILABLE" in content[0].text
        assert "No pravopys section found" not in content[0].text

    def _heritage(self, server_module, hits, outages):
        def fake(query, limit, *, include_live_slovnyk, outages=None):
            if outages is not None:
                outages.extend(outage_rows)
            return hits

        outage_rows = outages
        with patch("wiki.sources_db.search_heritage", side_effect=fake):
            return _run(server_module.handle_search_heritage({"query": "тест"}))[0].text

    def test_heritage_outage_with_no_hits_is_unavailable(self, server_module):
        text = self._heritage(server_module, [], [{"dictionary_slug": "vts", "error": "HTTP 403"}])
        assert "UNAVAILABLE" in text and "No heritage evidence found" not in text

    def test_heritage_hits_with_an_outage_are_partial(self, server_module):
        hit = {"source_family": "slovnyk_me", "source": "x", "word": "тест", "score": 1.0}
        text = self._heritage(server_module, [hit], [{"dictionary_slug": "vts", "error": "HTTP 403"}])
        assert "Partial results" in text and "### Evidence 1" in text

    def test_heritage_real_miss_is_unchanged(self, server_module):
        assert self._heritage(server_module, [], []).startswith("No heritage evidence found")

    def test_heritage_200_challenge_is_unavailable(self, server_module):
        text = self._heritage(server_module, [], [{"dictionary_slug": "vts", "error": "HTTP 200"}])
        assert "UNAVAILABLE" in text and "No heritage evidence found" not in text
        assert "vts (HTTP 200)" in text


def test_pravopys_unavailable_envelope_is_an_error_not_empty(server_module):
    """#9005 r4: the structured envelope of an unreachable Правопис is status=error, not the miss status."""
    unavailable = {"status": "unavailable", "section": 3, "url": "u", "reason": "HTTP 403"}
    with (
        patch("rag.source_query.pravopys_offline", return_value=_PRAVOPYS_NOT_STORED),
        patch("rag.source_query.pravopys_section", return_value=unavailable),
    ):
        result = _run(server_module.handle_query_pravopys({"topic": "3"}))
    assert isinstance(result, tuple)
    _content, envelope = result
    assert envelope["status"] == "error"
    assert envelope["error_code"] == "source_unavailable"


@pytest.mark.parametrize("mode", ["frequency", "lemma_forms"])
@pytest.mark.parametrize("cache_only", [True, False])
def test_grac_snapshot_handler_offline(server_module, tmp_path, monkeypatch, mode, cache_only):
    from scripts.ingest.grac_frequency_ingest import SCHEMA

    db = tmp_path / "grac.db"
    with sqlite3.connect(db) as conn:
        conn.executescript(SCHEMA)
        for attr in ("word", "lemma"):
            conn.execute("INSERT INTO items VALUES (?, 'fixture', 42, 2.5, 1)", (attr,))
            conn.execute("INSERT INTO provenance VALUES (?,1,'grac19a','open-5.71.15','manatee',5,1000,'2026-10-07T00:00:00+00:00',1)", (attr,))
    monkeypatch.setenv("LU_GRAC_FREQUENCY_DB", str(db))
    with patch("rag.source_query._get", side_effect=AssertionError("network forbidden")) as live:
        text = _run(server_module.handle_query_grac({
            "query": "fixture", "mode": mode, "cache_only": cache_only,
        }))[0].text
    live.assert_not_called()
    if cache_only:
        result = json.loads(text)
        assert result["status"] == "attested"
        assert result["entry"]["source"] == "local_snapshot"
        assert result["entry"]["retrieved_at"] == "2026-10-07T00:00:00+00:00"
        assert result["entry"]["api_version"] == "open-5.71.15"
        assert result["entry"]["manatee_version"] == "manatee"
        assert result["entry"]["min_freq"] == 5
    else:
        assert "42" in text and "local GRAC snapshot" in text and "2026-10-07" in text
        assert "corpus grac19a" in text and "API open-5.71.15" in text
        assert "Manatee manatee" in text and "minimum frequency 5" in text
        if mode == "lemma_forms":
            assert "Form breakdown unavailable" in text


@pytest.mark.parametrize("mode", ["frequency", "lemma_forms", "concordance", "collocations"])
def test_grac_cache_only_miss_does_not_fetch(server_module, tmp_path, monkeypatch, mode):
    monkeypatch.setenv("LU_GRAC_FREQUENCY_DB", str(tmp_path / "missing.db"))
    with patch("rag.source_query._get", side_effect=AssertionError("network forbidden")) as live:
        text = _run(server_module.handle_query_grac({"query": "missing", "mode": mode, "cache_only": True}))[0].text
    assert json.loads(text)["status"] == "unavailable"
    assert json.loads(text)["entry"] is None
    live.assert_not_called()
    assert not (tmp_path / "missing.db").exists()


@pytest.mark.parametrize("mode,payload", [
    ("frequency", {"Items": [{"str": "fixture", "frq": 7, "relfreq": 3.5}]}),
    ("lemma_forms", {"Blocks": [{"Items": [{"str": "form", "frq": 7, "poc": 100}]}]}),
])
def test_grac_handler_live_source_after_snapshot_miss(server_module, tmp_path, monkeypatch, mode, payload):
    monkeypatch.setenv("LU_GRAC_FREQUENCY_DB", str(tmp_path / "missing.db"))
    response = MagicMock()
    response.json.return_value = payload
    with patch("rag.source_query._get", return_value=response) as live:
        text = _run(server_module.handle_query_grac({"query": "fixture", "mode": mode}))[0].text
    live.assert_called_once()
    assert "7" in text and "Source: live GRAC" in text


@pytest.mark.parametrize("items", [[], [{"str": "other", "frq": 7, "relfreq": 3.5}]])
def test_grac_handler_live_word_miss_is_unknown(server_module, tmp_path, monkeypatch, items):
    monkeypatch.setenv("LU_GRAC_FREQUENCY_DB", str(tmp_path / "missing.db"))
    response = MagicMock()
    response.json.return_value = {"Items": items}
    with patch("rag.source_query._get", return_value=response) as live:
        text = _run(server_module.handle_query_grac({"query": "fixture", "mode": "frequency"}))[0].text
    live.assert_called_once()
    assert live.call_args.kwargs['params']['wlpat'] == '^(?:fixture)$'
    assert "unknown" in text and "no exact frequency entry" in text
    assert "frequency = 0" not in text and "Source: live GRAC" not in text


def test_unresolved_search_filter_is_not_reported_as_a_genuine_miss(server_module, tmp_path, monkeypatch) -> None:
    """Defect class: a filter value naming nothing in its source answered with the ordinary miss text (#13469).

    The vacuous search must be invalid_input (receipt ``error``); a miss under
    filters that do resolve stays the tool's own miss (receipt ``no_hits``).
    """
    from scripts.review.receipts.outcomes import classify_outcome
    from tests.mcp.sources_probe_fixture import build
    from wiki import sources_db

    path, _ = build(tmp_path)
    monkeypatch.setattr(sources_db, "SOURCES_DB_PATH", path)
    monkeypatch.setattr(sources_db, "_conn", None)
    absent = "відсутнєслово"
    cases = [
        ("search_text", {"query": absent, "subject": "no-such-subject"}, "error"),
        ("search_text", {"query": absent, "source_file": "no-such-book"}, "error"),
        ("search_text", {"query": absent, "source_file": "  "}, "error"),
        ("search_slovnyk_me", {"query": absent, "dictionaries": ["no-such-dictionary"], "live": False}, "error"),
        ("search_slovnyk_me", {"query": absent, "dictionaries": ["sum"], "live": False}, "error"),
        ("search_text", {"query": absent, "subject": "ukrmova"}, "no_hits"),
        ("search_text", {"query": absent, "source_file": "probe-textbook"}, "no_hits"),
        ("search_slovnyk_me", {"query": absent, "dictionaries": ["vts"], "live": False}, "no_hits"),
    ]
    for tool, arguments, expected in cases:
        handler = getattr(server_module, f"handle_{tool}")
        returned = _run(handler(dict(arguments)))
        content = returned[0] if isinstance(returned, tuple) else returned
        text = content[0].text
        assert text.startswith("invalid_input:") == (expected == "error"), (tool, arguments, text)
        assert classify_outcome(tool, "ok", text, arguments=arguments)["status"] == expected, (tool, arguments, text)
