"""Guardrails for honest collector HTTP identity and refusal stopping (#8999).

Verifies:
- AC-02: one canonical module (``scripts/lib/request_identity.py``) defines the
  project identity with the public issue page as contact, never a personal
  address, and every foreign-site collector uses it and stops on refusal
  without falling back to a browser User-Agent.
- AC-03: no Python file under ``scripts/`` sends a User-Agent header containing
  a browser impersonation token (with named, per-file own-page exceptions only).
"""

from __future__ import annotations

import ast
import importlib
import urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests

from scripts.lib import request_identity
from scripts.lib.request_identity import (
    DEFAULT_USER_AGENT,
    PROJECT_CONTACT_URL,
    AccessRefusedError,
    build_user_agent,
    contains_browser_token,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"

# AC-03: explicit, named per-file exceptions for requests strictly to our own
# pages (empty by default; every new exception requires explicit review).
OWN_PAGE_BROWSER_UA_EXCEPTIONS: frozenset[str] = frozenset()

# Foreign-site collectors and their exported User-Agent attribute names (AC-02).
FOREIGN_COLLECTOR_UA_ATTRS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("scripts.a1_course.links", ("USER_AGENT",)),
    ("scripts.atlas.paronyms.miyklas", ("USER_AGENT",)),
    ("scripts.audit.audit_external_resources", ("USER_AGENT",)),
    ("scripts.audit.checks.external_resource_validation", ("USER_AGENT",)),
    ("scripts.build.verify_shippable", ("_RESOURCE_LIVENESS_UA",)),
    ("scripts.crawl.crawl_saint_sophia", ("USER_AGENT",)),
    ("scripts.crawl.crawl_ulp", ("USER_AGENT",)),
    ("scripts.crawl.download_textbooks", ("USER_AGENT",)),
    ("scripts.curriculum.evidence.sources", ("LINKCHECK_USER_AGENT",)),
    ("scripts.ingest.dictionary_acquisition", ("DEFAULT_USER_AGENT", "_SLOVNYK_USER_AGENT")),
    ("scripts.ingest.goroh_etymology_ingest", ("DEFAULT_USER_AGENT",)),
    ("scripts.ingest.grac_frequency_ingest", ("USER_AGENT",)),
    ("scripts.ingest.pravopys_2019_ingest", ("USER_AGENT",)),
    ("scripts.ingest.slovnyk_me_ingest", ("DEFAULT_USER_AGENT",)),
    ("scripts.ingest.usage_advice_ingest", ("DEFAULT_USER_AGENT",)),
    ("scripts.ingest.wiktionary_etymology_ingest", ("DEFAULT_USER_AGENT",)),
    ("scripts.ingest.zno_ingest", ("USER_AGENT",)),
    ("scripts.lexicon.admit_textbook_book_glossary", ("USER_AGENT",)),
    ("scripts.lexicon.enrich_manifest", ("_SLOVNYK_USER_AGENT", "_E2U_USER_AGENT", "_WIKIDATA_USER_AGENT")),
    ("scripts.lexicon.fill_slovnyk_sum20_cache", ("USER_AGENT",)),
    ("scripts.lexicon.fix_esum_garbled_etymologies", ("DEFAULT_USER_AGENT",)),
    ("scripts.lexicon.mine_wikipedia_relations", ("USER_AGENT",)),
    ("scripts.lexicon.runner.fetch_ulif_homonyms", ("USER_AGENT",)),
    ("scripts.practice_deck.recover_markup_osvita", ("USER_AGENT",)),
    ("scripts.projects.open_model_data.v4_differential_soviet_miner", ("USER_AGENT",)),
    ("scripts.rag.scrape_diasporiana", ("USER_AGENT",)),
    ("scripts.rag.scrape_puls", ("USER_AGENT",)),
    ("scripts.rag.scrape_ukrlib", ("USER_AGENT",)),
    ("scripts.rag.scrape_wikisource", ("USER_AGENT",)),
    ("scripts.rag.source_query", ("USER_AGENT", "WIKI_USER_AGENT", "WIKIDATA_USER_AGENT")),
    ("scripts.research.slovko.validate", ("USER_AGENT",)),
    ("scripts.tools.build_pidruchnyk_mapping", ("USER_AGENT",)),
    ("scripts.wiki.fetch_external_sources", ("USER_AGENT",)),
    ("scripts.wiki.fetch_wikipedia", ("USER_AGENT",)),
    ("scripts.wiki.slovnyk_me", ("DEFAULT_USER_AGENT",)),
    ("scripts.wiki.sum20_official", ("DEFAULT_USER_AGENT",)),
)


def _string_from_expr(node: ast.AST, env: dict[str, str]) -> str | None:
    """Resolve a static string literal, concatenation, or known variable."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Name) and node.id in env:
        return env[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _string_from_expr(node.left, env)
        right = _string_from_expr(node.right, env)
        if left is not None and right is not None:
            return left + right
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for val in node.values:
            if isinstance(val, ast.Constant) and isinstance(val.value, str):
                parts.append(val.value)
            elif isinstance(val, ast.FormattedValue):
                resolved = _string_from_expr(val.value, env)
                parts.append(resolved if resolved is not None else "")
        return "".join(parts)
    return None


def find_browser_user_agent_violations(
    root: Path,
    *,
    exceptions: frozenset[str] = OWN_PAGE_BROWSER_UA_EXCEPTIONS,
    rel_base: Path | None = None,
) -> list[str]:
    """Scan Python files under ``root`` for outgoing browser User-Agent headers.

    Catches:
    - dict entries with key ``User-Agent`` (case-insensitive) whose value holds a browser token;
    - assignments to ``*USER_AGENT*`` / ``*_UA`` constants whose value holds a browser token;
    - ``curl`` argv lists passing ``-A <ua>`` or ``--user-agent <ua>`` or ``-H "User-Agent: <ua>"``;
    - ``headers["User-Agent"] = <ua>`` subscripts.
    """
    base = rel_base or root
    violations: list[str] = []
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(base).as_posix()
        if rel in exceptions or rel == "scripts/lib/request_identity.py":
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=rel)

        # Collect module/function string assignments to resolve variable references.
        env: dict[str, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                val = _string_from_expr(node.value, env)
                if val is None:
                    continue
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        env[target.id] = val
            elif isinstance(node, ast.AnnAssign) and node.value is not None and isinstance(node.target, ast.Name):
                val = _string_from_expr(node.value, env)
                if val is not None:
                    env[node.target.id] = val

        for node in ast.walk(tree):
            # 1. Dict literal {"User-Agent": "..."}
            if isinstance(node, ast.Dict):
                for key_node, val_node in zip(node.keys, node.values, strict=True):
                    if (
                        isinstance(key_node, ast.Constant)
                        and isinstance(key_node.value, str)
                        and key_node.value.lower() == "user-agent"
                    ):
                        val = _string_from_expr(val_node, env)
                        if val is not None and (tok := contains_browser_token(val)):
                            violations.append(f"{rel}:{node.lineno}: dict User-Agent contains {tok!r}: {val!r}")

            # 2. Subscript headers["User-Agent"] = "..." or variable assignment USER_AGENT = "..."
            elif isinstance(node, ast.Assign):
                val = _string_from_expr(node.value, env)
                if val is None or not (tok := contains_browser_token(val)):
                    continue
                for target in node.targets:
                    if isinstance(target, ast.Name) and (
                        "user_agent" in target.id.lower() or target.id.lower().endswith("_ua")
                    ):
                        violations.append(f"{rel}:{node.lineno}: {target.id} contains {tok!r}: {val!r}")
                    elif (
                        isinstance(target, ast.Subscript)
                        and isinstance(target.slice, ast.Constant)
                        and isinstance(target.slice.value, str)
                        and target.slice.value.lower() == "user-agent"
                    ):
                        violations.append(f"{rel}:{node.lineno}: subscript User-Agent contains {tok!r}: {val!r}")

            # 2b. Annotated assignment USER_AGENT: str = "..."
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                val = _string_from_expr(node.value, env)
                if val is not None and (tok := contains_browser_token(val)):
                    target = node.target
                    if isinstance(target, ast.Name) and (
                        "user_agent" in target.id.lower() or target.id.lower().endswith("_ua")
                    ):
                        violations.append(f"{rel}:{node.lineno}: {target.id} contains {tok!r}: {val!r}")

            # 3. Sequence literals for curl/CLI flags: ["-A", "Mozilla/5.0 ..."] or ["-H", "User-Agent: Mozilla/5.0 ..."]
            elif isinstance(node, ast.List | ast.Tuple):
                elts = node.elts
                for idx, elt in enumerate(elts):
                    s = _string_from_expr(elt, env)
                    if s is None:
                        continue
                    if s in {"-A", "--user-agent"} and idx + 1 < len(elts):
                        nxt = _string_from_expr(elts[idx + 1], env)
                        if nxt is not None and (tok := contains_browser_token(nxt)):
                            violations.append(f"{rel}:{node.lineno}: CLI {s} contains {tok!r}: {nxt!r}")
                    elif s.lower().startswith("user-agent:") and (tok := contains_browser_token(s)):
                        violations.append(f"{rel}:{node.lineno}: header flag contains {tok!r}: {s!r}")

            # 4. Call arguments: "User-Agent: Mozilla/5.0..." or req.add_header("User-Agent", "Mozilla/5.0...")
            elif isinstance(node, ast.Call):
                if (
                    isinstance(node.func, ast.Attribute)
                    and node.func.attr in {"add_header", "add_unredirected_header"}
                    and len(node.args) >= 2
                ):
                    hdr_name = _string_from_expr(node.args[0], env)
                    hdr_val = _string_from_expr(node.args[1], env)
                    if (
                        hdr_name is not None
                        and hdr_name.lower() == "user-agent"
                        and hdr_val is not None
                        and (tok := contains_browser_token(hdr_val))
                    ):
                        violations.append(f"{rel}:{node.lineno}: {node.func.attr} contains {tok!r}: {hdr_val!r}")
                for arg in node.args:
                    s = _string_from_expr(arg, env)
                    if s is not None and s.lower().startswith("user-agent:") and (tok := contains_browser_token(s)):
                        violations.append(f"{rel}:{node.lineno}: call arg contains {tok!r}: {s!r}")

    return sorted(set(violations))


def test_request_identity_enforces_public_contact_and_rejects_browser_or_email() -> None:
    """Defect class: central identity helper emits browser tokens, personal email, or omits public issue contact."""
    assert PROJECT_CONTACT_URL == "https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues"
    assert PROJECT_CONTACT_URL in DEFAULT_USER_AGENT
    assert contains_browser_token(DEFAULT_USER_AGENT) is None
    assert "@" not in DEFAULT_USER_AGENT

    for bad_product in ("Mozilla/5.0", "Chrome/120.0", "Safari/537.36", "Firefox/115.0"):
        with pytest.raises(ValueError, match="browser token"):
            build_user_agent(bad_product)

    with pytest.raises(ValueError, match="browser token"):
        build_user_agent("learn-ukrainian-test", "1.0", "Mozilla/5.0 compatible")

    with pytest.raises(ValueError, match="personal email"):
        build_user_agent("learn-ukrainian-test", "1.0", "contact: admin@example.org")

    with pytest.raises(ValueError, match="CR/LF"):
        build_user_agent("learn-ukrainian-test", "1.0", "line1\r\nX-Injected: 1")

    with pytest.raises(ValueError, match="non-empty"):
        build_user_agent("  ", "1.0")


def test_no_script_under_scripts_sends_browser_user_agent() -> None:
    """Defect class: a script under scripts/ sends a User-Agent header pretending to be a browser (AC-03)."""
    violations = find_browser_user_agent_violations(SCRIPTS_DIR, rel_base=REPO_ROOT)
    assert violations == [], "Browser User-Agent header(s) found under scripts/:\n" + "\n".join(violations)


def test_browser_user_agent_scanner_catches_new_script_and_respects_named_exception(tmp_path: Path) -> None:
    """Defect class: AC-03 scanner misses browser impersonation in new scripts or ignores named own-page exceptions."""
    fake_scripts = tmp_path / "scripts"
    fake_scripts.mkdir()
    bad_dict = fake_scripts / "rogue_urllib.py"
    bad_dict.write_text(
        'from urllib.request import Request\n'
        'req = Request("https://example.org", headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0)"})\n',
        encoding="utf-8",
    )
    bad_curl = fake_scripts / "rogue_curl.py"
    bad_curl.write_text(
        'UA = "Chrome/125.0.0.0"\n'
        'CMD = ["curl", "-A", UA, "https://example.org"]\n',
        encoding="utf-8",
    )
    bad_ann = fake_scripts / "rogue_annassign.py"
    bad_ann.write_text(
        'USER_AGENT: str = "Firefox/125.0"\n',
        encoding="utf-8",
    )
    bad_add_header = fake_scripts / "rogue_add_header.py"
    bad_add_header.write_text(
        'from urllib.request import Request\n'
        'req = Request("https://example.org")\n'
        'req.add_header("User-Agent", "Mozilla/5.0 (compatible)")\n',
        encoding="utf-8",
    )
    own_page = fake_scripts / "own_page_only.py"
    own_page.write_text(
        'HEADERS = {"User-Agent": "Mozilla/5.0 (own-pages-only)"}\n',
        encoding="utf-8",
    )

    found = find_browser_user_agent_violations(
        fake_scripts,
        exceptions=frozenset({"scripts/own_page_only.py"}),
        rel_base=tmp_path,
    )
    assert any("scripts/rogue_urllib.py" in item for item in found), found
    assert any("scripts/rogue_curl.py" in item for item in found), found
    assert any("scripts/rogue_annassign.py" in item for item in found), found
    assert any("scripts/rogue_add_header.py" in item for item in found), found
    assert not any("scripts/own_page_only.py" in item for item in found), found


@pytest.mark.parametrize(("module_name", "attrs"), FOREIGN_COLLECTOR_UA_ATTRS)
def test_every_foreign_collector_uses_canonical_public_contact_without_browser_name(
    module_name: str,
    attrs: tuple[str, ...],
) -> None:
    """Defect class: a foreign-site collector omits the public issue contact or falls back to a browser UA (AC-02)."""
    module = importlib.import_module(module_name)
    for attr in attrs:
        value = getattr(module, attr)
        assert isinstance(value, str) and value.strip(), f"{module_name}.{attr} must be a non-empty string"
        assert PROJECT_CONTACT_URL in value, f"{module_name}.{attr} missing {PROJECT_CONTACT_URL}: {value!r}"
        assert contains_browser_token(value) is None, f"{module_name}.{attr} contains browser token: {value!r}"
        assert "@" not in value, f"{module_name}.{attr} contains personal email/address: {value!r}"


def test_collectors_stop_on_403_refusal_without_browser_fallback(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: a collector ignores HTTP 403 refusal, keeps looping, or retries with a browser User-Agent (AC-02)."""
    # 1. scripts/wiki/fetch_external_sources.py: fetch_blogs stops on first 403
    from scripts.wiki import fetch_external_sources as ext_src

    ext_calls: list[str] = []

    def fake_ext_get(url: str, **kwargs):
        ext_calls.append(kwargs["headers"]["User-Agent"])
        return SimpleNamespace(status_code=403, text="Forbidden", raise_for_status=lambda: None)

    monkeypatch.setattr(ext_src.requests, "get", fake_ext_get)
    with pytest.raises(AccessRefusedError):
        ext_src.fetch_blogs(
            ["https://example.org/a", "https://example.org/b"],
            tmp_path / "blogs.jsonl",
        )
    assert ext_calls == [ext_src.USER_AGENT]

    # 2. scripts/crawl/crawl_saint_sophia.py: _fetch_with_retries stops on 403 with zero retries
    from scripts.crawl import crawl_saint_sophia as sophia

    sophia_calls: list[str] = []

    def fake_sophia_urlopen(req, timeout=10):
        sophia_calls.append(req.get_header("User-agent") or "")
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(sophia, "urlopen", fake_sophia_urlopen)
    with pytest.raises(sophia.CrawlAccessRefusedError):
        sophia._fetch_with_retries(sophia._http_get, "https://saintsophia.dh.gu.se/api/", 5.0, retries=3)
    assert sophia_calls == [sophia.USER_AGENT]

    # 3. scripts/rag/scrape_diasporiana.py: _request stops on 403 with zero retries
    from scripts.rag import scrape_diasporiana as diasp

    diasp_calls: list[str] = []

    def fake_diasp_get(url: str, **kwargs):
        diasp_calls.append(diasp.SESSION.headers["User-Agent"])
        return SimpleNamespace(status_code=403, raise_for_status=lambda: None)

    monkeypatch.setattr(diasp.SESSION, "get", fake_diasp_get)
    pacer = diasp.RequestPacer(low=0.0, high=0.0)
    monkeypatch.setattr(diasp.time, "sleep", lambda _s: None)
    with pytest.raises(AccessRefusedError):
        diasp._request("https://diasporiana.org.ua/test", pacer, max_retries=3)
    assert diasp_calls == [diasp.USER_AGENT]

    # 4. scripts/rag/scrape_puls.py: fetch_page raises AccessRefusedError on 403
    from scripts.rag import scrape_puls as puls

    puls_calls: list[str] = []

    def fake_puls_urlopen(req, timeout=30):
        puls_calls.append(req.get_header("User-agent") or "")
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(puls, "urlopen", fake_puls_urlopen)
    with pytest.raises(AccessRefusedError):
        puls.fetch_page("https://puls.peremova.org/entries")
    assert puls_calls == [puls.USER_AGENT]

    # 5. scripts/rag/scrape_wikisource.py: api_get and fetch_json stop on 403 with zero retries
    from scripts.rag import scrape_wikisource as wikisrc

    ws_calls: list[str] = []

    def fake_ws_get(url: str, **kwargs):
        ws_calls.append(wikisrc.SESSION.headers["User-Agent"])
        return SimpleNamespace(status_code=403, raise_for_status=lambda: None)

    monkeypatch.setattr(wikisrc.SESSION, "get", fake_ws_get)
    monkeypatch.setattr(wikisrc, "_pace_api_call", lambda: None)
    with pytest.raises(AccessRefusedError):
        wikisrc.api_get({"action": "query"})
    with pytest.raises(AccessRefusedError):
        wikisrc.fetch_json("https://uk.wikisource.org/w/api.php", retries=3)
    assert ws_calls == [wikisrc.USER_AGENT, wikisrc.USER_AGENT]

    # 6. scripts/tools/build_pidruchnyk_mapping.py: validate_url stops on 403
    from scripts.tools import build_pidruchnyk_mapping as pidr

    monkeypatch.setattr(pidr.time, "sleep", lambda _s: None)
    session = Mock(spec=requests.Session)
    session.head.return_value = SimpleNamespace(status_code=403)
    with pytest.raises(AccessRefusedError):
        pidr.validate_url(session, "https://pidruchnyk.com.ua/book.html")
    assert session.head.call_count == 1

    # 7. scripts/lexicon/admit_textbook_book_glossary.py: ensure_slovnyk_cache stops on first 403 slug
    from scripts.lexicon import admit_textbook_book_glossary as admit

    admit_calls: list[tuple[str, str]] = []

    def fake_admit_curl(word: str, slug: str, *, timeout: int = 15):
        admit_calls.append((word, slug))
        return (403, "Forbidden")

    monkeypatch.setattr(admit, "fetch_slovnyk_curl", fake_admit_curl)
    monkeypatch.setattr(admit, "_slovnyk_cache_path", lambda _lemma: tmp_path / "cache.json")
    monkeypatch.setattr(admit.time, "sleep", lambda _s: None)
    with pytest.raises(AccessRefusedError):
        admit.ensure_slovnyk_cache("мама")
    assert len(admit_calls) == 1


def test_wikisource_category_refusal_stops_and_preserves_existing_jsonl_and_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: Wikisource category mode swallows 403 refusal, truncates JSONL, and deletes DB rows (F1)."""
    import sqlite3

    from scripts.rag import scrape_wikisource as wikisrc

    existing_jsonl = tmp_path / "wikisource-folk-dumy.jsonl"
    existing_jsonl.write_text('{"chunk_id":"existing-1","text":"kept"}\n', encoding="utf-8")

    db_path = tmp_path / "sources.db"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE literary_texts (chunk_id TEXT, source_file TEXT)")
    conn.execute("INSERT INTO literary_texts VALUES ('existing-1', 'wikisource-folk-dumy')")
    conn.commit()
    conn.close()

    monkeypatch.setattr(wikisrc, "_folk_output_path", lambda _cat: existing_jsonl)
    monkeypatch.setattr(
        wikisrc,
        "build_worklist",
        lambda _cat, skip_titles_file=None, limit=None: [
            {"title": "Твір 1", "source_url": "https://uk.wikisource.org/wiki/1"},
            {"title": "Твір 2", "source_url": "https://uk.wikisource.org/wiki/2"},
        ],
    )
    parse_calls: list[str] = []

    def refuse_parse(title: str) -> tuple[str, str]:
        parse_calls.append(title)
        raise AccessRefusedError("https://uk.wikisource.org/w/api.php", 403)

    monkeypatch.setattr(wikisrc, "fetch_parse", refuse_parse)
    with pytest.raises(AccessRefusedError):
        wikisrc.scrape_category("Категорія:Думи", ingest=True, db_path=db_path)

    assert parse_calls == ["Твір 1"]
    assert existing_jsonl.read_text(encoding="utf-8") == '{"chunk_id":"existing-1","text":"kept"}\n'
    conn = sqlite3.connect(db_path)
    try:
        rows = conn.execute("SELECT chunk_id FROM literary_texts").fetchall()
    finally:
        conn.close()
    assert rows == [("existing-1",)]


def test_fetch_wikipedia_and_slovnyk_me_ingest_stop_batch_on_403_refusal(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: Wikipedia or slovnyk_me_ingest batch continues after HTTP 403 or writes negative cache (F2)."""
    import sqlite3

    from scripts.ingest import slovnyk_me_ingest as sm_ingest
    from scripts.wiki import fetch_wikipedia as fw

    # 1. fetch_wikipedia.py stops on first 403 and writes zero negative-cache rows
    wiki_db = tmp_path / "wiki_sources.db"
    monkeypatch.setattr(fw, "DB_PATH", wiki_db)
    monkeypatch.setattr(fw, "refuse_writable_corpus_database", lambda _p: None)
    monkeypatch.setattr(fw, "_extract_topics_from_plans", lambda _track: ["Тема 1", "Тема 2"])
    monkeypatch.setattr(fw, "_pace_api_call", lambda: None)
    wiki_calls: list[str] = []

    def refuse_wiki(req, timeout=15):
        wiki_calls.append(req.get_header("User-agent") or "")
        raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(fw.urllib.request, "urlopen", refuse_wiki)
    with pytest.raises(AccessRefusedError):
        fw.fetch_for_track("hist")

    assert wiki_calls == [fw.USER_AGENT]
    conn = sqlite3.connect(wiki_db)
    try:
        neg_rows = conn.execute("SELECT topic FROM wikipedia_negative_cache").fetchall()
    finally:
        conn.close()
    assert neg_rows == []

    # 2. slovnyk_me_ingest.py stops word loop on first 403 / Cloudflare challenge and exits 1
    sm_db = tmp_path / "sm_sources.db"
    sm_calls: list[str] = []

    def fake_fetch_entries(word: str, *, outages=None, **_kwargs):
        sm_calls.append(word)
        if outages is not None:
            outages.append({"dictionary_slug": "vts", "word": word, "error": "HTTP 403"})
        return []

    monkeypatch.setattr(sm_ingest, "fetch_entries", fake_fetch_entries)
    rc = sm_ingest.main(["--db", str(sm_db), "--db-role", "staging", "--create-db", "--sleep", "0", "слово1", "слово2"])
    assert rc == 1
    assert sm_calls == ["слово1"]

    # 3. slovnyk_me_ingest.py also stops on HTTP 200 Cloudflare-challenge outage
    sm_calls.clear()

    def fake_fetch_entries_cf200(word: str, *, outages=None, **_kwargs):
        sm_calls.append(word)
        if outages is not None:
            outages.append({"dictionary_slug": "vts", "word": word, "error": "HTTP 200"})
        return []

    monkeypatch.setattr(sm_ingest, "fetch_entries", fake_fetch_entries_cf200)
    rc_cf = sm_ingest.main(
        ["--db", str(sm_db), "--db-role", "staging", "--create-db", "--sleep", "0", "слово1", "слово2"]
    )
    assert rc_cf == 1
    assert sm_calls == ["слово1"]


def test_request_identity_module_is_stdlib_only() -> None:
    """Defect class: scripts/lib/request_identity.py pulls heavy or network imports into standalone CLIs."""
    tree = ast.parse(Path(request_identity.__file__).read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert imported <= {"__future__"}
