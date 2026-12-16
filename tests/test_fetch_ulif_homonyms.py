"""Offline tests for the targeted ULIF homonym runner (#8400 step c)."""

from __future__ import annotations

import errno
import inspect
import os
import select
import shlex
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.lexicon.runner.fetch_ulif_homonyms import (
    EXIT_FORBIDDEN,
    EXIT_INTERRUPTED,
    EXIT_OK,
    EXIT_RETRY_STORM,
    EXIT_USAGE,
    HomonymFetcher,
    HttpResult,
    InterruptedByOperator,
    SpellingLedger,
    _dedupe_register_rows,
    _spellings_from_file,
    _tokens,
    _write_group,
    build_a1_a2_spellings,
    main,
    parse_stored,
    prepare_database,
    run_fetch,
    run_walk,
    status_text,
)
from scripts.lexicon.runner.ulif_dictua_parse import parse_ulif_entry

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "ulif_dictua"


def _html(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _page_tokens(html: str) -> dict[str, str]:
    tokens = _tokens(html)
    assert tokens is not None
    return tokens


def _noop_sleep(_seconds: float) -> None:
    return None


def _write_spellings(path: Path, spellings: list[str]) -> Path:
    path.write_text("".join(f"{spelling}\n" for spelling in spellings), encoding="utf-8")
    return path


def _register(words: list[str], viewstate: str, *, paging: bool = True) -> str:
    rows = []
    for index, word in enumerate(words):
        rows.append(
            '<tr><td><a href="javascript:__doPostBack(&#39;ctl00$ContentPlaceHolder1$dgv&#39;,'
            f'&#39;Select${index}&#39;)">{word}</a></td></tr>'
        )
    paging_html = ""
    if paging:
        paging_html = (
            '<input type="image" name="ctl00$ContentPlaceHolder1$backpage" />'
            '<input type="image" name="ctl00$ContentPlaceHolder1$nextpage" />'
        )
    return (
        f'<input type="hidden" name="__VIEWSTATE" value="{viewstate}" />'
        '<input type="hidden" name="__VIEWSTATEGENERATOR" value="GEN" />'
        f'<input type="hidden" name="__EVENTVALIDATION" value="EV-{viewstate}" />'
        f"{paging_html}"
        f'<table id="ContentPlaceHolder1_dgv">{"".join(rows)}</table>'
        '<span id="ContentPlaceHolder1_rlength">Реєстрових слів - 262812</span>'
    )


def _entry(headword: str, gloss: str, viewstate: str, tabs: str) -> str:
    return (
        f'<input type="hidden" name="__VIEWSTATE" value="{viewstate}" />'
        '<input type="hidden" name="__VIEWSTATEGENERATOR" value="GEN" />'
        f'<input type="hidden" name="__EVENTVALIDATION" value="EV-{viewstate}" />'
        f"{tabs}"
        '<div id="ContentPlaceHolder1_article">'
        f'<span class="word_style">{headword}</span>'
        '<span class="gram_style">– іменник</span>'
        f'<div class="comment_style">{gloss}</div>'
        "</div>"
        '<span id="ContentPlaceHolder1_rlength">Реєстрових слів - 262812</span>'
    )


def _run(tmp_path: Path, spellings: list[str], transport, **kwargs) -> int:
    return run_fetch(
        spellings=spellings,
        state_dir=tmp_path / "state",
        db_path=tmp_path / "cache.db",
        delay_seconds=kwargs.pop("delay_seconds", 1.0),
        transport=transport,
        sleep=kwargs.pop("sleep", _noop_sleep),
        scanner=kwargs.pop("scanner", lambda: False),
        **kwargs,
    )


def _ledger(tmp_path: Path) -> SpellingLedger:
    return SpellingLedger(tmp_path / "state" / "ledger.sqlite")


class _Scripted:
    def __init__(self, handler) -> None:
        self.calls: list[tuple[str, dict[str, str] | None]] = []
        self.handler = handler

    def __call__(self, method: str, data: dict[str, str] | None) -> HttpResult:
        self.calls.append((method, data))
        return self.handler(method, data)


def test_zamok_group_stores_three_entries_and_tab_sets(tmp_path):
    entry = {
        "Select$4": _html("zamok-entry-1.html"),
        "Select$5": _html("zamok-entry-2.html"),
        "Select$6": _html("zamok-entry-3.html"),
    }
    entry_view = {key: _page_tokens(html)["__VIEWSTATE"] for key, html in entry.items()}
    tabs = {
        entry_view["Select$4"]: {"paradigm": _html("zamok-entry-1-par.html")},
        entry_view["Select$5"]: {
            "paradigm": _html("zamok-entry-2-par.html"),
            "synonyms": _html("zamok-entry-2-syn.html"),
            "phraseology": _html("zamok-entry-2-phras.html"),
        },
        entry_view["Select$6"]: {
            "paradigm": _html("zamok-entry-3.html"),
            "synonyms": _html("zamok-entry-3.html"),
            "phraseology": _html("zamok-entry-3.html"),
        },
    }

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET":
            return HttpResult(200, _html("zamok-seed.html"), {})
        assert data is not None
        if f"{'ctl00$ContentPlaceHolder1$search'}.x" in data:
            return HttpResult(200, _html("zamok-tsearch.html"), {})
        argument = data.get("__EVENTARGUMENT", "")
        if argument in entry:
            return HttpResult(200, entry[argument], {})
        viewstate = data["__VIEWSTATE"]
        for kind, control in (
            ("paradigm", "ctl00$ContentPlaceHolder1$par"),
            ("synonyms", "ctl00$ContentPlaceHolder1$syn"),
            ("phraseology", "ctl00$ContentPlaceHolder1$phras"),
            ("antonyms", "ctl00$ContentPlaceHolder1$ant"),
        ):
            if f"{control}.x" in data:
                return HttpResult(200, tabs[viewstate][kind], {})
        raise AssertionError(data)

    scripted = _Scripted(handler)
    assert _run(tmp_path, ["замок"], scripted) == EXIT_OK
    ledger = _ledger(tmp_path)
    try:
        row = ledger.conn.execute("SELECT state, entry_count, straddled_boundary FROM spellings").fetchone()
        assert (row["state"], row["entry_count"], row["straddled_boundary"]) == ("stored", 3, 0)
        tab_rows = ledger.conn.execute(
            "SELECT homonym_index, tab_kind FROM responses WHERE role = 'tab' ORDER BY homonym_index, tab_kind"
        ).fetchall()
        assert [(row["homonym_index"], row["tab_kind"]) for row in tab_rows] == [
            (1, "paradigm"),
            (2, "paradigm"),
            (2, "phraseology"),
            (2, "synonyms"),
            (3, "paradigm"),
            (3, "phraseology"),
            (3, "synonyms"),
        ]
        request = ledger.conn.execute("SELECT request_sha256 FROM responses WHERE role = 'entry' LIMIT 1").fetchone()
        cache = prepare_database(tmp_path / "cache.db")
        from scripts.lexicon import ulif_raw_cache

        payload = ulif_raw_cache.get(request["request_sha256"], path=ulif_raw_cache.cache_path(tmp_path / "cache.db"))
        assert payload is not None
        text = payload.decode("utf-8")
        assert "__VIEWSTATE" in text
        assert "/wEPDw" not in text
        differing = parse_stored(ledger, cache)
        rows = cache.execute(
            """
            SELECT homonym_index, canonical_headword, sense_gloss, homonym_checked
            FROM ulif_dictua_entries ORDER BY homonym_index
            """
        ).fetchall()
        cache.close()
    finally:
        ledger.close()
    assert differing == 0
    assert [tuple(row) for row in rows] == [
        (1, "За́мок", "(населений пункт в Україні)", 1),
        (2, "за́мок", "(будівля)", 1),
        (3, "замо́к", "(пристрій для замикання тощо)", 1),
    ]


def test_invariable_duzhe_records_one_entry_and_its_tabs(tmp_path):
    page = _register(["інше", "ду́же", "ще"], "seed", paging=False)
    entry = _html("duzhe.html")

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET" or (data and "search.x" in "".join(data)):
            return HttpResult(200, page, {})
        if data and data.get("__EVENTARGUMENT") == "Select$1":
            return HttpResult(200, entry, {})
        return HttpResult(200, entry, {})

    assert _run(tmp_path, ["дуже"], _Scripted(handler)) == EXIT_OK
    cache = sqlite3.connect(tmp_path / "cache.db")
    ledger = _ledger(tmp_path)
    try:
        digest = ledger.conn.execute("SELECT response_sha256 FROM responses WHERE role = 'entry'").fetchone()[
            "response_sha256"
        ]
        from scripts.lexicon import ulif_raw_cache

        body = ulif_raw_cache.get(digest, path=ulif_raw_cache.cache_path(tmp_path / "cache.db"))
        assert body is not None
        parsed = parse_ulif_entry(body.decode("utf-8"), homonym_index=1)
        tabs = [
            row["tab_kind"]
            for row in ledger.conn.execute("SELECT tab_kind FROM responses WHERE role = 'tab' ORDER BY tab_kind")
        ]
        assert parsed["is_invariable"] is True
        assert tabs == ["paradigm", "synonyms"]
        assert ledger.conn.execute("SELECT entry_count FROM spellings").fetchone()["entry_count"] == 1
    finally:
        cache.close()
        ledger.close()


def test_boundary_group_fetches_the_next_page_from_the_pristine_viewstate(tmp_path):
    """Synthetic two-page register boundary built in test code (not an HTML fixture)."""
    fillers = [f"слово{index}" for index in range(24)]
    page = _register([*fillers, "Кра́й"], "page-a")
    nxt = _register(["край", "інше"], "page-b", paging=False)
    entry_a = _entry("Кра́й", "(перше)", "entry-a", '<input type="image" name="ctl00$ContentPlaceHolder1$par" />')
    entry_b = _entry("край", "(друге)", "entry-b", '<input type="image" name="ctl00$ContentPlaceHolder1$par" />')
    payloads: list[dict[str, str]] = []

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET":
            return HttpResult(200, page, {})
        assert data is not None
        payloads.append(data)
        if any(key.endswith("search.x") for key in data):
            return HttpResult(200, page, {})
        if any(key.endswith("nextpage.x") for key in data):
            return HttpResult(200, nxt, {})
        if data.get("__EVENTARGUMENT") == "Select$24":
            return HttpResult(200, entry_a, {})
        if data.get("__EVENTARGUMENT") == "Select$0":
            return HttpResult(200, entry_b, {})
        return HttpResult(200, entry_a if data.get("__VIEWSTATE") == "entry-a" else entry_b, {})

    assert _run(tmp_path, ["край"], _Scripted(handler)) == EXIT_OK
    next_posts = [data for data in payloads if any(key.endswith("nextpage.x") for key in data)]
    assert len(next_posts) == 1
    assert next_posts[0]["__VIEWSTATE"] == "page-a"
    assert next_posts[0]["__EVENTTARGET"] == ""
    assert next_posts[0]["__EVENTARGUMENT"] == ""
    ledger = _ledger(tmp_path)
    try:
        row = ledger.conn.execute("SELECT state, entry_count, straddled_boundary FROM spellings").fetchone()
        positions = [
            row["register_position"]
            for row in ledger.conn.execute(
                "SELECT register_position FROM responses WHERE role = 'entry' ORDER BY homonym_index"
            )
        ]
    finally:
        ledger.close()
    assert (row["state"], row["entry_count"], row["straddled_boundary"]) == ("stored", 2, 1)
    assert positions == ["0:24", "1:0"]


def test_resume_after_injected_failure_mid_spelling(tmp_path):
    page = _register(["інше"], "seed", paging=False)
    phase = {"fail": True}

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET" and phase["fail"] and data is None and phase.get("saw_post"):
            raise RuntimeError("injected failure")
        if method == "POST":
            phase["saw_post"] = True
        return HttpResult(200, page, {})

    scripted = _Scripted(handler)
    assert _run(tmp_path, ["нема", "теж"], scripted) == EXIT_INTERRUPTED
    ledger = _ledger(tmp_path)
    try:
        states = {row["spelling"]: row["state"] for row in ledger.conn.execute("SELECT spelling, state FROM spellings")}
    finally:
        ledger.close()
    assert states == {"нема": "absent_from_ulif", "теж": "pending"}
    phase["fail"] = False
    second = _Scripted(handler)
    assert _run(tmp_path, ["нема", "теж"], second) == EXIT_OK
    assert [data.get("ctl00$ContentPlaceHolder1$tsearch") for _method, data in second.calls if data] == ["теж"]
    ledger = _ledger(tmp_path)
    try:
        states = {
            row["spelling"]: row["state"]
            for row in ledger.conn.execute("SELECT spelling, state FROM spellings ORDER BY spelling")
        }
    finally:
        ledger.close()
    assert states == {"нема": "absent_from_ulif", "теж": "absent_from_ulif"}


def test_http_403_stops_the_run(tmp_path):
    seen: list[str | None] = []

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        seen.append(None if data is None else data.get("ctl00$ContentPlaceHolder1$tsearch"))
        return HttpResult(403, "forbidden", {})

    assert _run(tmp_path, ["перше", "друге"], _Scripted(handler)) == EXIT_FORBIDDEN
    assert seen == [None]
    ledger = _ledger(tmp_path)
    try:
        rows = {
            row["spelling"]: (row["state"], row["error"])
            for row in ledger.conn.execute("SELECT spelling, state, error FROM spellings")
        }
    finally:
        ledger.close()
    assert rows == {"перше": ("error", "http_403"), "друге": ("pending", "")}


def test_lock_refuses_a_second_runner(tmp_path):
    state = tmp_path / "state"
    state.mkdir()
    lock = state / "runner.lock"
    lock.write_text(f"{os.getpid()}\n2026-09-21T00:00:00+00:00\n", encoding="utf-8")
    before = lock.read_bytes()
    with pytest.raises(SystemExit, match="live pid"):
        _run(tmp_path, ["замок"], _Scripted(lambda *_args: HttpResult(200, "", {})))
    assert lock.read_bytes() == before


def test_lock_file_mode_is_owner_only_after_acquire(tmp_path):
    from scripts.lexicon.runner.fetch_ulif_homonyms import RunnerLock

    old_umask = os.umask(0o022)
    try:
        held = RunnerLock(tmp_path / "state", break_stale=False, scanner=lambda: False)
        held.acquire()
        try:
            mode = (tmp_path / "state" / "runner.lock").stat().st_mode & 0o777
            assert mode == 0o600, f"expected 0o600, got {oct(mode)}"
        finally:
            held.release()
    finally:
        os.umask(old_umask)


def test_prepare_database_leaves_preexisting_db_and_parent_modes(tmp_path, capsys):
    from scripts.lexicon.runner.fetch_ulif_homonyms import prepare_database

    # umask 0o027 → mkdir 0o750 / file 0o640 (group-accessible, no world bits).
    # No chmod: CodeQL py/overly-permissive-file flags world *and* group r/w on chmod/open.
    old_umask = os.umask(0o027)
    try:
        parent = tmp_path / "data"
        parent.mkdir()
        db_path = parent / "sources.db"
        db_path.write_bytes(b"")
        parent_before = parent.stat().st_mode & 0o777
        db_before = db_path.stat().st_mode & 0o777
        assert parent_before == 0o750, f"expected 0o750, got {oct(parent_before)}"
        assert db_before == 0o640, f"expected 0o640, got {oct(db_before)}"
        assert parent_before & 0o077
        assert db_before & 0o077

        conn = prepare_database(db_path)
        try:
            assert parent.stat().st_mode & 0o777 == parent_before
            assert db_path.stat().st_mode & 0o777 == db_before
        finally:
            conn.close()
        assert "warning" not in capsys.readouterr().err
    finally:
        os.umask(old_umask)


def test_prepare_database_creates_new_db_owner_only(tmp_path):
    from scripts.lexicon.runner.fetch_ulif_homonyms import prepare_database

    old_umask = os.umask(0o022)
    try:
        db_path = tmp_path / "fresh" / "cache.db"
        conn = prepare_database(db_path)
        try:
            assert db_path.stat().st_mode & 0o777 == 0o600
            assert db_path.parent.stat().st_mode & 0o777 == 0o700
        finally:
            conn.close()
    finally:
        os.umask(old_umask)


def test_prepare_database_declares_wal_on_new_and_existing_caches(tmp_path):
    """#8527: the walk is the writer that needs concurrency, so it declares WAL and proves it."""
    from scripts.lexicon.runner.fetch_ulif_homonyms import prepare_database

    fresh = tmp_path / "fresh" / "cache.db"
    conn = prepare_database(fresh)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        conn.close()
    assert fresh.read_bytes()[18:20] == b"\x02\x02"

    # A pre-existing rollback-journal cache is converted on the next start.
    legacy = tmp_path / "legacy.db"
    with sqlite3.connect(legacy) as seed:
        seed.execute("CREATE TABLE placeholder (id INTEGER PRIMARY KEY)")
    assert legacy.read_bytes()[18:20] == b"\x01\x01"
    conn = prepare_database(legacy)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        conn.close()
    assert legacy.read_bytes()[18:20] == b"\x02\x02"


def test_prepare_database_fails_loudly_when_wal_is_declined(tmp_path, monkeypatch):
    from scripts.lexicon.runner import fetch_ulif_homonyms as mod

    class Declines:
        def __init__(self, inner):
            self._inner = inner

        def execute(self, sql, *args):
            if "journal_mode=WAL" in sql:
                return self._inner.execute("PRAGMA journal_mode")  # reports the unchanged mode
            return self._inner.execute(sql, *args)

        def __getattr__(self, name):
            return getattr(self._inner, name)

    from scripts.wiki import sources_db as sdb

    real = sdb._ulif_dictua_conn
    monkeypatch.setattr(sdb, "_ulif_dictua_conn", lambda path, *, create=False: Declines(real(path, create=create)))
    with pytest.raises(RuntimeError, match="expected 'wal'"):
        mod.prepare_database(tmp_path / "declined.db")


def test_ensure_private_dir_warns_on_permissive_existing_keeps_mode(tmp_path, capsys):
    from scripts.lexicon.runner.fetch_ulif_homonyms import _ensure_private_dir

    # umask 0o027 → mkdir yields 0o750 (group r-x). Avoid chmod: CodeQL flags group r/w too.
    old_umask = os.umask(0o027)
    try:
        existing = tmp_path / "state"
        existing.mkdir()
        before = existing.stat().st_mode & 0o777
        assert before == 0o750, f"expected 0o750, got {oct(before)}"
        assert before & 0o077
        _ensure_private_dir(existing)
        assert existing.stat().st_mode & 0o777 == before
        err = capsys.readouterr().err
        assert "warning" in err
        assert str(existing) in err
        assert oct(before) in err

        fresh = tmp_path / "new-state"
        _ensure_private_dir(fresh)
        assert fresh.stat().st_mode & 0o777 == 0o700
    finally:
        os.umask(old_umask)


def test_stale_lock_is_reported_and_kept_until_break_stale_lock(tmp_path, capsys):
    state = tmp_path / "state"
    state.mkdir()
    lock = state / "runner.lock"
    dead = 2**22
    while True:
        try:
            os.kill(dead, 0)
        except ProcessLookupError:
            break
        except PermissionError:
            dead += 1
            continue
        dead += 1
    original = f"{dead}\n2026-09-21T00:00:00+00:00\n"
    lock.write_text(original, encoding="utf-8")
    with pytest.raises(SystemExit, match="stale lock"):
        _run(tmp_path, ["замок"], _Scripted(lambda *_args: HttpResult(200, "", {})))
    assert "stale lock" in capsys.readouterr().err
    assert lock.read_text(encoding="utf-8") == original
    assert _run(tmp_path, [], _Scripted(lambda *_args: HttpResult(200, "", {})), break_stale_lock=True) == EXIT_OK
    assert not lock.exists()


def test_legacy_crawler_and_uncertain_scan_refuse_to_start(tmp_path):
    with pytest.raises(SystemExit, match=r"dump_ulif\.py"):
        _run(tmp_path, [], _Scripted(lambda *_args: HttpResult(200, "", {})), scanner=lambda: True)
    with pytest.raises(SystemExit, match="could not scan"):
        _run(tmp_path, [], _Scripted(lambda *_args: HttpResult(200, "", {})), scanner=lambda: None)


def test_ledger_state_transitions_and_three_retry_scheduled_stop(tmp_path):
    page = _register(["інше"], "seed", paging=False)
    sleeps: list[float] = []

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        spelling = "" if data is None else data.get("ctl00$ContentPlaceHolder1$tsearch", "")
        if spelling in {"блок", "ще", "далі"}:
            return HttpResult(429, "slow", {"Retry-After": "7"})
        return HttpResult(200, page, {})

    spellings = ["нема", "блок", "ще", "далі"]
    code = _run(tmp_path, spellings, _Scripted(handler), sleep=sleeps.append)
    assert code == EXIT_RETRY_STORM
    assert any(value >= 7 for value in sleeps)
    ledger = _ledger(tmp_path)
    try:
        states = {row["spelling"]: row["state"] for row in ledger.conn.execute("SELECT spelling, state FROM spellings")}
        text = status_text(ledger, delay_seconds=1.0)
    finally:
        ledger.close()
    assert states["нема"] == "absent_from_ulif"
    assert states["блок"] == "retry_scheduled"
    assert states["ще"] == "retry_scheduled"
    assert states["далі"] == "retry_scheduled"
    assert "retry_scheduled=3" in text


def test_five_attempts_then_retry_scheduled_and_third_stops(tmp_path):
    calls = {"n": 0}

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        calls["n"] += 1
        return HttpResult(503, "down", {})

    code = _run(tmp_path, ["а", "б", "в", "г"], _Scripted(handler))
    assert code == EXIT_RETRY_STORM
    assert calls["n"] == 15
    ledger = _ledger(tmp_path)
    try:
        states = [row["state"] for row in ledger.conn.execute("SELECT state FROM spellings ORDER BY spelling")]
    finally:
        ledger.close()
    assert states == ["retry_scheduled", "retry_scheduled", "retry_scheduled", "pending"]


def test_session_reseed_then_absent(tmp_path):
    page = _register(["інше"], "seed", paging=False)
    gets = {"n": 0}

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET":
            gets["n"] += 1
            if gets["n"] < 3:
                return HttpResult(500, "boom", {})
        return HttpResult(200, page, {})

    assert _run(tmp_path, ["нема"], _Scripted(handler)) == EXIT_OK
    ledger = _ledger(tmp_path)
    try:
        state = ledger.conn.execute("SELECT state FROM spellings").fetchone()["state"]
    finally:
        ledger.close()
    assert gets["n"] == 3
    assert state == "absent_from_ulif"


def test_equal_content_hash_marks_checked_without_rewriting(tmp_path):
    page = _register(["ду́же"], "seed", paging=False)
    entry = _html("duzhe.html")

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if data and data.get("__EVENTARGUMENT"):
            return HttpResult(200, entry, {})
        return HttpResult(200, page, {})

    assert _run(tmp_path, ["дуже"], _Scripted(handler)) == EXIT_OK
    cache = prepare_database(tmp_path / "cache.db")
    ledger = _ledger(tmp_path)
    try:
        parse_stored(ledger, cache)
        digest = cache.execute("SELECT content_sha256 FROM ulif_dictua_entries").fetchone()[0]
        cache.execute(
            "UPDATE ulif_dictua_entries SET canonical_headword = 'KEEP', homonym_checked = 0 WHERE normalized_query = 'дуже'"
        )
        cache.commit()
        assert parse_stored(ledger, cache) == 0
        row = cache.execute("SELECT canonical_headword, homonym_checked FROM ulif_dictua_entries").fetchone()
        assert tuple(row) == ("KEEP", 1)
        cache.execute("UPDATE ulif_dictua_entries SET content_sha256 = 'different', homonym_checked = 0")
        cache.commit()
        assert parse_stored(ledger, cache) == 1
        rewritten = cache.execute("SELECT canonical_headword, homonym_checked FROM ulif_dictua_entries").fetchone()
        assert rewritten[1] == 1
        assert rewritten[0] != "KEEP"
        assert ledger.meta("differing_content_hashes") == "1"
    finally:
        cache.close()
        ledger.close()


def test_build_a1a2_lemmatises_and_skips_stored(tmp_path):
    sources = tmp_path / "sources.db"
    vesum = tmp_path / "vesum.db"
    src = sqlite3.connect(sources)
    src.execute("CREATE TABLE puls_cefr (word TEXT, level TEXT)")
    src.executemany(
        "INSERT INTO puls_cefr VALUES (?, ?)",
        [("яблуко", "A1"), ("яблука", "A2"), ("будинок", "B1"), ("вже", "A1"), ("Як справи?", "A1")],
    )
    src.commit()
    src.close()
    ves = sqlite3.connect(vesum)
    ves.execute("CREATE TABLE forms_all (word_form TEXT, lemma TEXT)")
    ves.executemany(
        "INSERT INTO forms_all VALUES (?, ?)",
        [("яблуко", "яблуко"), ("яблука", "яблуко"), ("вже", "вже")],
    )
    ves.commit()
    ves.close()
    assert build_a1_a2_spellings(sources_db=sources, vesum_db=vesum, stored={"вже"}) == ["яблуко"]


def test_same_stress_homonyms_keep_two_indexes_and_glosses(tmp_path):
    """Ішим: two register rows, identical stressed text, distinct Select$N.

    Headword and sense glosses are copied from the real fixture HTML. The live
    one-spelling run for this word reported ``entries_stored=2``.
    """
    from bs4 import BeautifulSoup

    def _from_fixture(name: str) -> tuple[str, str]:
        article = BeautifulSoup(_html(name), "html.parser").find(id="ContentPlaceHolder1_article")
        assert article is not None
        word = article.select_one(".word_style")
        comment = article.select_one(".comment_style")
        assert word is not None and comment is not None
        return word.get_text(), comment.get_text(" ", strip=True)

    word1, gloss1 = _from_fixture("ishym-entry-1.html")
    word2, gloss2 = _from_fixture("ishym-entry-2.html")
    assert word1.strip().endswith("1")
    assert word2.strip().endswith("2")
    assert gloss1 == "(місто в Росії)"
    assert gloss2 == "(річка в Росії та Казахстані)"

    entry = {
        "Select$4": _html("ishym-entry-1.html"),
        "Select$5": _html("ishym-entry-2.html"),
    }

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET":
            return HttpResult(200, _html("ishym-seed.html"), {})
        assert data is not None
        if any(key.endswith("search.x") for key in data):
            return HttpResult(200, _html("ishym-tsearch.html"), {})
        argument = data.get("__EVENTARGUMENT", "")
        if argument in entry:
            return HttpResult(200, entry[argument], {})
        # paradigm tab reuses the entry body (as on the wire for entry-1)
        return HttpResult(200, entry.get(data.get("__EVENTARGUMENT", ""), next(iter(entry.values()))), {})

    scripted = _Scripted(handler)
    assert _run(tmp_path, ["ішим"], scripted) == EXIT_OK
    select_args = [
        data.get("__EVENTARGUMENT")
        for _method, data in scripted.calls
        if data and data.get("__EVENTARGUMENT", "").startswith("Select$")
    ]
    assert select_args == ["Select$4", "Select$5"]
    ledger = _ledger(tmp_path)
    try:
        row = ledger.conn.execute("SELECT state, entry_count FROM spellings WHERE spelling = 'ішим'").fetchone()
        assert (row["state"], row["entry_count"]) == ("stored", 2)
        cache = prepare_database(tmp_path / "cache.db")
        cache.row_factory = sqlite3.Row
        differing = parse_stored(ledger, cache)
        rows = cache.execute(
            """
            SELECT homonym_index, canonical_headword, sense_gloss, homonym_checked
            FROM ulif_dictua_entries WHERE normalized_query = 'ішим'
            ORDER BY homonym_index
            """
        ).fetchall()
        duplicate = ledger.conn.execute("SELECT duplicate_content FROM spellings WHERE spelling = 'ішим'").fetchone()[
            "duplicate_content"
        ]
        printed_meta = ledger.meta("printed_homonym_numbers:ішим")
        cache.close()
    finally:
        ledger.close()
    assert differing == 0
    assert duplicate == 0
    assert [(r["homonym_index"], r["canonical_headword"], r["sense_gloss"], r["homonym_checked"]) for r in rows] == [
        (1, "Іши́м", gloss1, 1),
        (2, "Іши́м", gloss2, 1),
    ]
    assert '"printed": ["1", "2"]' in printed_meta
    assert '"register": [1, 2]' in printed_meta


def test_same_stress_homonym_indexes_stable_across_rerun(tmp_path):
    entry = {
        "Select$4": _html("ishym-entry-1.html"),
        "Select$5": _html("ishym-entry-2.html"),
    }

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET":
            return HttpResult(200, _html("ishym-seed.html"), {})
        assert data is not None
        if any(key.endswith("search.x") for key in data):
            return HttpResult(200, _html("ishym-tsearch.html"), {})
        argument = data.get("__EVENTARGUMENT", "")
        if argument in entry:
            return HttpResult(200, entry[argument], {})
        return HttpResult(200, next(iter(entry.values())), {})

    assert _run(tmp_path, ["ішим"], _Scripted(handler)) == EXIT_OK
    ledger = _ledger(tmp_path)
    try:
        cache = prepare_database(tmp_path / "cache.db")
        cache.row_factory = sqlite3.Row
        parse_stored(ledger, cache)
        first = {
            str(row["content_sha256"]): int(row["homonym_index"])
            for row in cache.execute(
                "SELECT content_sha256, homonym_index FROM ulif_dictua_entries WHERE normalized_query = 'ішим'"
            )
        }
        cache.close()
    finally:
        ledger.close()

    assert _run(tmp_path, ["ішим"], _Scripted(handler), refetch=True) == EXIT_OK
    ledger = _ledger(tmp_path)
    try:
        cache = prepare_database(tmp_path / "cache.db")
        cache.row_factory = sqlite3.Row
        parse_stored(ledger, cache)
        second = {
            str(row["content_sha256"]): int(row["homonym_index"])
            for row in cache.execute(
                "SELECT content_sha256, homonym_index FROM ulif_dictua_entries WHERE normalized_query = 'ішим'"
            )
        }
        cache.close()
    finally:
        ledger.close()
    assert first == second
    assert set(first.values()) == {1, 2}


def test_printed_number_mismatch_refuses_group_write(tmp_path, monkeypatch, capsys):
    """Fail closed when every entry prints a number that disagrees with register order.

    The mismatch is built in test code by altering the parsed value — fixtures
    stay real captures.
    """
    import scripts.lexicon.runner.fetch_ulif_homonyms as runner

    entry = {
        "Select$4": _html("ishym-entry-1.html"),
        "Select$5": _html("ishym-entry-2.html"),
    }

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET":
            return HttpResult(200, _html("ishym-seed.html"), {})
        assert data is not None
        if any(key.endswith("search.x") for key in data):
            return HttpResult(200, _html("ishym-tsearch.html"), {})
        argument = data.get("__EVENTARGUMENT", "")
        if argument in entry:
            return HttpResult(200, entry[argument], {})
        return HttpResult(200, next(iter(entry.values())), {})

    assert _run(tmp_path, ["ішим"], _Scripted(handler)) == EXIT_OK

    real_parse = runner.parse_ulif_entry

    def flipped(html: str, *, homonym_index: int, register_position: str = ""):
        parsed = real_parse(html, homonym_index=homonym_index, register_position=register_position)
        parsed["printed_homonym_number"] = "2" if homonym_index == 1 else "1"
        return parsed

    monkeypatch.setattr(runner, "parse_ulif_entry", flipped)

    ledger = _ledger(tmp_path)
    cache = prepare_database(tmp_path / "cache.db")
    cache.row_factory = sqlite3.Row
    try:
        differing = parse_stored(ledger, cache)
        row = ledger.conn.execute("SELECT state, error FROM spellings WHERE spelling = 'ішим'").fetchone()
        entries = list(cache.execute("SELECT homonym_index FROM ulif_dictua_entries WHERE normalized_query = 'ішим'"))
        meta = ledger.meta("printed_homonym_numbers:ішим")
    finally:
        cache.close()
        ledger.close()

    assert differing == 0
    assert (row["state"], row["error"]) == ("stored", "")
    assert "skipped: ішим: printed_number_mismatch register=[1, 2] printed=[2, 1]" in capsys.readouterr().err
    assert entries == []
    assert '"printed": ["2", "1"]' in meta
    assert '"register": [1, 2]' in meta


def _ishym_handler(method: str, data: dict[str, str] | None) -> HttpResult:
    entry = {"Select$4": _html("ishym-entry-1.html"), "Select$5": _html("ishym-entry-2.html")}
    if method == "GET":
        return HttpResult(200, _html("ishym-seed.html"), {})
    assert data is not None
    if any(key.endswith("search.x") for key in data):
        return HttpResult(200, _html("ishym-tsearch.html"), {})
    return HttpResult(200, entry.get(data.get("__EVENTARGUMENT", ""), entry["Select$4"]), {})


def test_run_and_walk_never_open_sources_store(tmp_path, monkeypatch):
    """Defect class: network acquisition opens or writes the Sources store (#1735 P1).

    Two ``--db`` inputs: a real selector over a generation, and a plain fixture
    file while the primary checkout holds its own store. Any SQLite, OS or file
    open of either store, or any store session, raises; ``run`` and ``walk`` must
    still acquire every body into the raw cache beside ``--db`` and record it in
    the ledger.
    """
    import io

    from lu_machinery.storage import topology
    from lu_machinery.storage.topology import GENERATIONS_DIRNAME, SELECTOR_NAME

    import scripts.lexicon.runner.fetch_ulif_homonyms as mod
    from scripts.lexicon import ulif_raw_cache
    from tests.test_fetch_ulif_walk import MockULIFServer

    def make_store(root: Path) -> tuple[Path, Path]:
        data = root / "data"
        (data / GENERATIONS_DIRNAME).mkdir(parents=True)
        generation = data / GENERATIONS_DIRNAME / "sources.20261201T000000Z-000000000000.db"
        sqlite3.connect(generation).close()
        selector = data / SELECTOR_NAME
        selector.symlink_to(f"{GENERATIONS_DIRNAME}/{generation.name}")
        return selector, generation

    monkeypatch.delenv("LU_ULIF_RAW_CACHE", raising=False)
    selector, generation = make_store(tmp_path / "store")
    primary_selector, primary_generation = make_store(tmp_path / "primary")
    monkeypatch.setattr(topology, "main_checkout_root", lambda _root=None: primary_selector.parent.parent)
    fixture = tmp_path / "fixture" / "cache.db"
    fixture.parent.mkdir()
    store_files = {generation.resolve(), primary_generation.resolve()}
    opened: list[str] = []

    def guard(target: object) -> None:
        raw = os.fsdecode(target) if isinstance(target, str | bytes | os.PathLike) else ""
        path = raw.removeprefix("file:").split("?", 1)[0]
        if path and Path(path).resolve() in store_files:
            opened.append(path)
            raise AssertionError(f"Sources store opened: {path}")

    real_connect, real_os_open, real_io_open = sqlite3.connect, os.open, io.open

    def guarded_connect(database, *args, **kwargs):
        guard(database)
        return real_connect(database, *args, **kwargs)

    def guarded_os_open(path, *args, **kwargs):
        guard(path)
        return real_os_open(path, *args, **kwargs)

    def guarded_io_open(file, *args, **kwargs):
        guard(file)
        return real_io_open(file, *args, **kwargs)

    def no_session(db_path):
        opened.append(f"store_writer({db_path})")
        raise AssertionError("acquisition opened a Sources store session")

    monkeypatch.setattr(sqlite3, "connect", guarded_connect)
    monkeypatch.setattr(os, "open", guarded_os_open)
    monkeypatch.setattr(io, "open", guarded_io_open)
    monkeypatch.setattr(mod, "store_writer", no_session)
    monkeypatch.setattr(mod.time, "sleep", lambda _seconds: None)
    spellings = _write_spellings(tmp_path / "spellings.txt", ["ішим"])

    for name, db, raw_cache in (
        ("selector", selector, selector.parent.resolve() / "lexicon/cache/ulif_raw.sqlite"),
        ("fixture", fixture, fixture.parent.resolve() / "lexicon/cache/ulif_raw.sqlite"),
    ):
        monkeypatch.setattr(mod, "_requests_transport", lambda _ua: _ishym_handler)
        run_state = tmp_path / f"{name}-run-state"
        assert (
            main(["run", "--spellings-file", str(spellings), "--state-dir", str(run_state), "--db", str(db)]) == EXIT_OK
        )
        monkeypatch.setattr(mod, "_requests_transport", lambda _ua: MockULIFServer())
        walk_state = tmp_path / f"{name}-walk-state"
        assert main(["walk", "--state-dir", str(walk_state), "--db", str(db)]) == EXIT_OK

        assert opened == []
        assert ulif_raw_cache.cache_path(db) == raw_cache
        for state_dir, expected_stored in ((run_state, {"ішим"}), (walk_state, {"дуже", "замок", "ішим"})):
            ledger = SpellingLedger(state_dir / "ledger.sqlite")
            try:
                stored = {
                    row[0] for row in ledger.conn.execute("SELECT spelling FROM spellings WHERE state = 'stored'")
                }
                digests = [row[0] for row in ledger.conn.execute("SELECT response_sha256 FROM responses")]
            finally:
                ledger.close()
            assert expected_stored <= stored
            assert digests
            assert all(ulif_raw_cache.get(digest, path=raw_cache) is not None for digest in digests)
    assert not fixture.exists()
    for store in (generation, primary_generation):
        assert [p.name for p in store.parent.iterdir()] == [store.name]


def test_discarded_parse_leaves_replay_eligibility_unchanged(tmp_path, monkeypatch):
    """Defect class: a parse whose store session is discarded still changes replay eligibility.

    Only acquisition decides which groups are ``stored``. A printed-number
    mismatch used to flip its group to ``error`` inside the session, so after a
    discarded publication the replay silently skipped that group.
    """
    from lu_machinery.storage.generations import GenerationError

    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    assert _run(tmp_path, ["ішим"], _Scripted(_ishym_handler)) == EXIT_OK
    real_parse = mod.parse_ulif_entry

    def flipped(html: str, *, homonym_index: int, register_position: str = ""):
        parsed = real_parse(html, homonym_index=homonym_index, register_position=register_position)
        parsed["printed_homonym_number"] = "2" if homonym_index == 1 else "1"
        return parsed

    sessions = 0

    @contextmanager
    def discarded_session(db_path):
        nonlocal sessions
        sessions += 1
        yield db_path
        raise GenerationError("publish_failed_retryable", "test discards the session")

    def eligibility() -> list[tuple[str, str, str]]:
        ledger = _ledger(tmp_path)
        try:
            return [tuple(row) for row in ledger.conn.execute("SELECT spelling, state, error FROM spellings")]
        finally:
            ledger.close()

    prepare_database(tmp_path / "cache.db").close()
    monkeypatch.setattr(mod, "parse_ulif_entry", flipped)
    monkeypatch.setattr(mod, "store_writer", discarded_session)
    before = eligibility()
    argv = ["parse", "--state-dir", str(tmp_path / "state"), "--db", str(tmp_path / "cache.db")]

    assert before == [("ішим", "stored", "")]
    assert main(argv) == EXIT_USAGE
    assert eligibility() == before
    assert main(argv) == EXIT_USAGE
    assert eligibility() == before
    assert sessions == 2


def test_walk_printed_number_mismatch_records_and_saves_group(tmp_path, monkeypatch):
    """Walk mode records printed_number_mismatch without raising RuntimeError, saving entries."""
    import scripts.lexicon.runner.fetch_ulif_homonyms as runner

    real_parse = runner.parse_ulif_entry

    def flipped(html: str, *, homonym_index: int, register_position: str = ""):
        parsed = real_parse(html, homonym_index=homonym_index, register_position=register_position)
        parsed["printed_homonym_number"] = "2" if homonym_index == 1 else "1"
        return parsed

    monkeypatch.setattr(runner, "parse_ulif_entry", flipped)

    from scripts.lexicon import ulif_raw_cache

    raw_cache = ulif_raw_cache.cache_path(tmp_path / "cache.db")
    ledger = _ledger(tmp_path)
    cache = prepare_database(tmp_path / "cache.db")
    cache.row_factory = sqlite3.Row
    try:
        completed_rows = [
            {
                "homonym_index": 1,
                "page_num": 1,
                "response_sha256": "digest1",
                "select_arg": "Select$0",
                "stressed_headword": "Арканзас",
            },
            {
                "homonym_index": 2,
                "page_num": 1,
                "response_sha256": "digest2",
                "select_arg": "Select$1",
                "stressed_headword": "арканзас",
            },
        ]
        for h_idx in (1, 2):
            body = (
                f'<div id="ContentPlaceHolder1_article"><span class="word_style">Арканзас {h_idx}</span></div>'
            ).encode()
            digest = runner._sha256(body)
            runner._store_blob(raw_cache, digest, body, "text/html; charset=utf-8")
            ledger.conn.execute(
                """
                INSERT INTO register_rows (page_num, row_index, normalized_spelling, homonym_index, select_arg, stressed_headword, state, entry_sha256, created_at, updated_at)
                VALUES (1, ?, 'арканзас', ?, ?, 'Арканзас', 'completed', ?, 'now', 'now')
                """,
                (h_idx - 1, h_idx, f"Select${h_idx - 1}", digest),
            )
            ledger.conn.execute(
                """
                INSERT INTO responses (spelling, role, homonym_index, response_sha256, request_sha256, register_position, created_at)
                VALUES ('арканзас', 'entry', ?, ?, 'req', ?, 'now')
                """,
                (h_idx, digest, f"1:{h_idx - 1}"),
            )
        ledger.conn.commit()
        cache.commit()

        runner._assign_group_indexes(ledger, raw_cache, "арканзас")
        differing = parse_stored(ledger, cache)
        row = ledger.conn.execute("SELECT state, entry_count FROM spellings WHERE spelling = 'арканзас'").fetchone()
        entries = list(
            cache.execute("SELECT homonym_index FROM ulif_dictua_entries WHERE normalized_query = 'арканзас'")
        )
        mismatch_meta = ledger.meta("mismatch_groups")
        reg_error = ledger.conn.execute(
            "SELECT error FROM register_rows WHERE normalized_spelling = 'арканзас'"
        ).fetchone()["error"]
    finally:
        cache.close()
        ledger.close()

    assert differing == 0
    assert row["state"] == "stored"
    assert row["entry_count"] == 2
    assert len(entries) == 2
    assert mismatch_meta == "1"
    assert "printed_number_mismatch" in reg_error


def test_walk_printed_number_mismatch_retry_idempotent(tmp_path, monkeypatch):
    """Mismatch accounting is retry-safe: failure does not leak counts, and retries are idempotent."""
    import scripts.lexicon.runner.fetch_ulif_homonyms as runner

    real_parse = runner.parse_ulif_entry

    def flipped(html: str, *, homonym_index: int, register_position: str = ""):
        parsed = real_parse(html, homonym_index=homonym_index, register_position=register_position)
        parsed["printed_homonym_number"] = "2" if homonym_index == 1 else "1"
        return parsed

    monkeypatch.setattr(runner, "parse_ulif_entry", flipped)

    from scripts.lexicon import ulif_raw_cache

    raw_cache = ulif_raw_cache.cache_path(tmp_path / "cache.db")
    ledger = _ledger(tmp_path)
    cache = prepare_database(tmp_path / "cache.db")
    cache.row_factory = sqlite3.Row
    try:
        for h_idx in (1, 2):
            body = (
                f'<div id="ContentPlaceHolder1_article"><span class="word_style">Арканзас {h_idx}</span></div>'
            ).encode()
            digest = runner._sha256(body)
            runner._store_blob(raw_cache, digest, body, "text/html; charset=utf-8")
            ledger.conn.execute(
                """
                INSERT INTO register_rows (page_num, row_index, normalized_spelling, homonym_index, select_arg, stressed_headword, state, entry_sha256, created_at, updated_at)
                VALUES (1, ?, 'арканзас', ?, ?, 'Арканзас', 'completed', ?, 'now', 'now')
                """,
                (h_idx - 1, h_idx, f"Select${h_idx - 1}", digest),
            )
            ledger.conn.execute(
                """
                INSERT INTO responses (spelling, role, homonym_index, response_sha256, request_sha256, register_position, created_at)
                VALUES ('арканзас', 'entry', ?, ?, 'req', ?, 'now')
                """,
                (h_idx, digest, f"1:{h_idx - 1}"),
            )
        ledger.conn.commit()
        cache.commit()

        # Step 1: Injected persistence failure
        real_write = runner._write_group
        fail_write = True

        def failing_write(*args, **kwargs):
            if fail_write:
                raise RuntimeError("simulated write failure")
            return real_write(*args, **kwargs)

        monkeypatch.setattr(runner, "_write_group", failing_write)

        runner._assign_group_indexes(ledger, raw_cache, "арканзас")
        with pytest.raises(RuntimeError, match="simulated write failure"):
            parse_stored(ledger, cache)

        # After failure: count must NOT be incremented; the group stays eligible
        assert (ledger.meta("mismatch_groups", "0") or "0") == "0"
        assert ledger.state_of("арканзас") == "stored"

        # Step 2: Retry succeeds
        fail_write = False
        parse_stored(ledger, cache)

        assert ledger.meta("mismatch_groups") == "1"
        assert ledger.state_of("арканзас") == "stored"

        # Step 3: Replaying the parse is idempotent
        parse_stored(ledger, cache)

        assert ledger.meta("mismatch_groups") == "1"
    finally:
        cache.close()
        ledger.close()


def test_walk_printed_number_mismatch_marker_failure_rolls_back_atomically(tmp_path):
    """Failure during the register_rows marker write rolls back the mismatch counter atomically."""
    ledger = _ledger(tmp_path)
    try:
        ledger.conn.execute(
            """
            INSERT INTO register_rows (page_num, row_index, normalized_spelling, homonym_index, select_arg, stressed_headword, state, entry_sha256, created_at, updated_at)
            VALUES (1, 0, 'арканзас', 1, 'Select$0', 'Арканзас', 'completed', 'digest1', 'now', 'now')
            """
        )
        ledger.conn.commit()

        # Step 1: Install a trigger that aborts UPDATE on register_rows.error
        ledger.conn.execute(
            """
            CREATE TRIGGER fail_marker BEFORE UPDATE OF error ON register_rows
            BEGIN
                SELECT RAISE(ABORT, 'simulated database lock on register_rows');
            END;
            """
        )
        ledger.conn.commit()

        with pytest.raises(sqlite3.DatabaseError, match="simulated database lock on register_rows"):
            ledger.record_printed_mismatch("арканзас", [1, 2], [1, 2])

        # Verify atomic rollback: counter was not committed, error was not updated
        assert (ledger.meta("mismatch_groups", "0") or "0") == "0"
        err = ledger.conn.execute("SELECT error FROM register_rows WHERE normalized_spelling = 'арканзас'").fetchone()[
            "error"
        ]
        assert err == ""

        # Step 2: Drop trigger and retry - succeeds
        ledger.conn.execute("DROP TRIGGER fail_marker")
        ledger.conn.commit()

        ledger.record_printed_mismatch("арканзас", [1, 2], [1, 2])
        assert ledger.meta("mismatch_groups") == "1"
        err = ledger.conn.execute("SELECT error FROM register_rows WHERE normalized_spelling = 'арканзас'").fetchone()[
            "error"
        ]
        assert "printed_number_mismatch" in err

        # Step 3: Re-attempting on already-mismatched group is idempotent
        ledger.record_printed_mismatch("арканзас", [1, 2], [1, 2])
        assert ledger.meta("mismatch_groups") == "1"
    finally:
        ledger.close()


def test_register_rows_normalized_spelling_index_added_to_legacy_ledger(tmp_path):
    """#8807 follow-up: a ledger built without the index gains it on next open."""
    legacy_path = tmp_path / "state" / "ledger.sqlite"
    legacy_path.parent.mkdir(parents=True)
    with sqlite3.connect(legacy_path) as seed:
        seed.executescript(
            """
            CREATE TABLE register_rows (
                page_num INTEGER NOT NULL,
                row_index INTEGER NOT NULL,
                select_arg TEXT NOT NULL,
                stressed_headword TEXT NOT NULL,
                normalized_spelling TEXT NOT NULL,
                state TEXT NOT NULL,
                entry_sha256 TEXT NOT NULL DEFAULT '',
                homonym_index INTEGER,
                unknown_controls TEXT NOT NULL DEFAULT '',
                paradigm_source TEXT NOT NULL DEFAULT '',
                error TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (page_num, row_index)
            );
            """
        )
        assert not any(
            row[1] == "register_rows_normalized_spelling" for row in seed.execute("PRAGMA index_list(register_rows)")
        )

    ledger = SpellingLedger(legacy_path)
    try:
        index_names = {row["name"] for row in ledger.conn.execute("PRAGMA index_list(register_rows)")}
        assert "register_rows_normalized_spelling" in index_names

        plan = [
            str(row["detail"])
            for row in ledger.conn.execute(
                "EXPLAIN QUERY PLAN SELECT 1 FROM register_rows "
                "WHERE normalized_spelling = ? AND error LIKE 'printed_number_mismatch%' LIMIT 1",
                ("арканзас",),
            )
        ]
        assert any("register_rows_normalized_spelling" in detail for detail in plan), plan
    finally:
        ledger.close()


def test_overlapping_register_identity_opened_once(tmp_path):
    """Duplicate (page_delta, select) collapses; physical row opened once."""
    duplicated = _dedupe_register_rows(
        [
            {
                "row_index": 24,
                "select": "Select$24",
                "stressed": "Кра́й",
                "unstressed": "Край",
                "page_delta": 0,
            },
            {
                "row_index": 24,
                "select": "Select$24",
                "stressed": "Кра́й",
                "unstressed": "Край",
                "page_delta": 0,
            },
            {
                "row_index": 0,
                "select": "Select$0",
                "stressed": "край",
                "unstressed": "край",
                "page_delta": 1,
            },
        ]
    )
    assert [(row["page_delta"], row["select"]) for row in duplicated] == [
        (0, "Select$24"),
        (1, "Select$0"),
    ]

    fillers = [f"слово{index}" for index in range(24)]
    # Current page ends with Кра́й; a second link repeats Select$24 (overlapping identity).
    rows = []
    for index, word in enumerate([*fillers, "Кра́й"]):
        rows.append(
            '<tr><td><a href="javascript:__doPostBack(&#39;ctl00$ContentPlaceHolder1$dgv&#39;,'
            f'&#39;Select${index}&#39;)">{word}</a></td></tr>'
        )
    rows.append(
        '<tr><td><a href="javascript:__doPostBack(&#39;ctl00$ContentPlaceHolder1$dgv&#39;,'
        '&#39;Select$24&#39;)">Кра́й</a></td></tr>'
    )
    page = (
        '<input type="hidden" name="__VIEWSTATE" value="page-a" />'
        '<input type="hidden" name="__VIEWSTATEGENERATOR" value="GEN" />'
        '<input type="hidden" name="__EVENTVALIDATION" value="EV-page-a" />'
        '<input type="image" name="ctl00$ContentPlaceHolder1$backpage" />'
        '<input type="image" name="ctl00$ContentPlaceHolder1$nextpage" />'
        f'<table id="ContentPlaceHolder1_dgv">{"".join(rows)}</table>'
        '<span id="ContentPlaceHolder1_rlength">Реєстрових слів - 262812</span>'
    )
    entry = _entry("Кра́й", "(одне)", "entry-a", '<input type="image" name="ctl00$ContentPlaceHolder1$par" />')
    opens: list[str] = []

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        if method == "GET":
            return HttpResult(200, page, {})
        assert data is not None
        if any(key.endswith("search.x") for key in data):
            return HttpResult(200, page, {})
        if any(key.endswith("nextpage.x") for key in data):
            return HttpResult(200, _register(["інше"], "page-b", paging=False), {})
        argument = data.get("__EVENTARGUMENT", "")
        if argument.startswith("Select$"):
            opens.append(argument)
            return HttpResult(200, entry, {})
        return HttpResult(200, entry, {})

    assert _run(tmp_path, ["край"], _Scripted(handler)) == EXIT_OK
    assert opens == ["Select$24"]


def test_write_group_failure_rolls_back_leaving_legacy_unchecked(tmp_path):
    from scripts.lexicon.runner.fetch_ulif_homonyms import ULIF_PARSER_VERSION, prepare_database
    from scripts.wiki import sources_db

    db_path = tmp_path / "cache.db"
    cache = prepare_database(db_path)
    sources_db.store_ulif_dictua_entry(
        word="замок",
        canonical_headword="замок",
        sections={},
        raw_responses={},
        retrieved_at="2026-01-01T00:00:00+00:00",
        parser_version=ULIF_PARSER_VERSION,
        status="ok",
        homonym_index=1,
        sense_gloss="(legacy)",
        register_position="0:0",
        homonym_checked=0,
        content_sha256="legacy-hash",
        db_path=db_path,
        conn=cache,
    )
    cache.commit()
    ledger = SpellingLedger(tmp_path / "state" / "ledger.sqlite")
    ledger.ensure("замок")
    assert ledger.state_of("замок") == "pending"

    calls = {"n": 0}

    def store(**kwargs):
        calls["n"] += 1
        if calls["n"] > 1:
            raise RuntimeError("injected failure after first entry")
        return sources_db.store_ulif_dictua_entry(**kwargs)

    parsed_rows = [
        {
            "canonical_headword": f"замок-{index}",
            "grammatical_label": "іменник",
            "sense_gloss": f"(sense {index})",
            "register_position": f"0:{index}",
            "homonym_index": index,
            "content_sha256": f"hash-{index}",
        }
        for index in (1, 2, 3)
    ]
    with pytest.raises(RuntimeError, match="injected failure"):
        _write_group(
            cache,
            "замок",
            parsed_rows,
            [{}, {}, {}],
            [{}, {}, {}],
            store,
        )
    after = [
        (int(row[0]), str(row[1]), int(row[2]), str(row[3]))
        for row in cache.execute(
            "SELECT homonym_index, sense_gloss, homonym_checked, content_sha256 FROM ulif_dictua_entries"
        )
    ]
    state = ledger.state_of("замок")
    cache.close()
    ledger.close()
    assert after == [(1, "(legacy)", 0, "legacy-hash")]
    assert state != "stored"


def test_transport_exception_retries_then_succeeds(tmp_path):
    import requests

    page = _register(["інше"], "seed", paging=False)
    hits = {"n": 0}

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        hits["n"] += 1
        if hits["n"] <= 2:
            raise requests.ConnectionError("reset")
        return HttpResult(200, page, {})

    sleeps: list[float] = []
    assert _run(tmp_path, ["нема"], _Scripted(handler), sleep=sleeps.append) == EXIT_OK
    # Two ConnectionError on the seed GET, then GET + tsearch POST succeed.
    assert hits["n"] == 4
    assert sleeps  # back-off and/or inter-request delay
    ledger = _ledger(tmp_path)
    try:
        assert ledger.state_of("нема") == "absent_from_ulif"
    finally:
        ledger.close()


def test_transport_exception_exhausts_to_retry_scheduled(tmp_path):
    import requests

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        raise requests.Timeout("slow")

    code = _run(tmp_path, ["а", "б", "в", "г"], _Scripted(handler))
    assert code == EXIT_RETRY_STORM
    ledger = _ledger(tmp_path)
    try:
        states = {
            row["spelling"]: (row["state"], row["error"])
            for row in ledger.conn.execute("SELECT spelling, state, error FROM spellings")
        }
    finally:
        ledger.close()
    assert states["а"] == ("retry_scheduled", "transport_error")
    assert states["б"] == ("retry_scheduled", "transport_error")
    assert states["в"] == ("retry_scheduled", "transport_error")
    assert states["г"] == ("pending", "")


def test_stop_summary_on_keyboard_interrupt(tmp_path, capsys):
    page = _register(["інше"], "seed", paging=False)
    calls = {"n": 0}

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        calls["n"] += 1
        if calls["n"] > 2:
            raise KeyboardInterrupt()
        return HttpResult(200, page, {})

    code = _run(
        tmp_path,
        ["перше", "друге"],
        _Scripted(handler),
    )
    assert code == EXIT_INTERRUPTED
    captured = capsys.readouterr()
    err = captured.err

    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert "Spellings total:      2" in err
    assert "Pending:              1" in err
    assert f"Resume command:       {shlex.quote(sys.executable)}" in err
    assert "===============================" in err

    ledger = _ledger(tmp_path)
    try:
        assert ledger.state_of("перше") == "absent_from_ulif"
        assert ledger.state_of("друге") == "pending"
    finally:
        ledger.close()

    assert not (tmp_path / "state" / "runner.lock").exists()


def test_status_text_empty_ledger_and_lock_states(tmp_path):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = state_dir / "ledger.sqlite"
    ledger = SpellingLedger(ledger_path)
    try:
        text = status_text(ledger, delay_seconds=1.0, state_dir=state_dir)
        assert "complete=not_started" in text
        assert "runner=not_running" in text
        assert "last_update=none" in text
        assert "seconds_since_last_update=unknown" in text
        assert "estimated_time_remaining_seconds=0" in text

        lock_path = state_dir / "runner.lock"
        pid = os.getpid()
        iso = "2026-09-21T12:00:00+00:00"
        lock_path.write_text(f"{pid}\n{iso}\n", encoding="utf-8")
        orig_bytes = lock_path.read_bytes()
        orig_stat = lock_path.stat().st_mode

        text_running = status_text(ledger, delay_seconds=1.0, state_dir=state_dir)
        assert f"runner=running pid={pid} since={iso}" in text_running
        assert lock_path.read_bytes() == orig_bytes
        assert lock_path.stat().st_mode == orig_stat

        lock_path.write_text(f"99999999\n{iso}\n", encoding="utf-8")
        text_stale = status_text(ledger, delay_seconds=1.0, state_dir=state_dir)
        assert "runner=stale_lock pid=99999999" in text_stale
        assert lock_path.read_text(encoding="utf-8") == f"99999999\n{iso}\n"
    finally:
        ledger.close()


def test_cli_help_options(capsys):
    for subcmd in ["run", "parse", "status", "build-suspects", "build-a1a2"]:
        with pytest.raises(SystemExit) as exc:
            main([subcmd, "--help"])
        assert exc.value.code == 0
        out = capsys.readouterr().out
        assert "Examples:" in out
        assert "Outputs:" in out
        assert "Exit codes:" in out
        assert "Related:" in out


def test_resume_command_faithful_options_and_quoting(tmp_path, capsys, monkeypatch):
    page = _register(["інше"], "seed", paging=False)
    calls = {"n": 0}

    def handler(method: str, data: dict[str, str] | None) -> HttpResult:
        calls["n"] += 1
        if calls["n"] > 1:
            raise KeyboardInterrupt()
        return HttpResult(200, page, {})

    monkeypatch.setattr("scripts.lexicon.runner.fetch_ulif_homonyms._requests_transport", lambda ua: handler)
    spellings_file = _write_spellings(tmp_path / "my spellings.txt", ["перше", "друге"])
    state_dir = tmp_path / "state with space"
    db_file = tmp_path / "cache with space.db"

    code = main(
        [
            "run",
            "--spellings-file",
            str(spellings_file),
            "--state-dir",
            str(state_dir),
            "--db",
            str(db_file),
            "--delay",
            "1.25",
            "--max-spellings",
            "5",
            "--quiet",
        ]
    )
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert shlex.quote(str(spellings_file)) in err
    assert shlex.quote(str(state_dir)) in err
    assert shlex.quote(str(db_file)) in err
    assert "--delay 1.25" in err
    assert "--max-spellings 5" in err
    assert "--quiet" in err


def test_operator_interrupt_during_setup_returns_exit_interrupted(tmp_path, capsys, monkeypatch):
    def fake_cache_path(db_path):
        raise KeyboardInterrupt()

    monkeypatch.setattr("scripts.lexicon.ulif_raw_cache.cache_path", fake_cache_path)
    code = _run(tmp_path, ["тест"], lambda m, d: HttpResult(200, "", {}))
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "Reason:               interrupted by operator" in err


def test_operator_interrupt_during_lock_acquire_cleans_up_and_returns_exit_interrupted(tmp_path, capsys, monkeypatch):
    lock_file = tmp_path / "state" / "runner.lock"

    def fake_fdopen(fd, *args, **kwargs):
        os.close(fd)
        raise KeyboardInterrupt()

    monkeypatch.setattr(os, "fdopen", fake_fdopen)
    code = _run(tmp_path, ["тест"], lambda m, d: HttpResult(200, "", {}))
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "Reason:               interrupted by operator" in err
    assert not lock_file.exists()


def test_operator_interrupt_during_final_accounting_prints_summary_and_returns_exit_interrupted(
    tmp_path, capsys, monkeypatch
):
    page = _register(["інше"], "seed", paging=False)
    orig_set_requests = SpellingLedger.set_requests_made
    calls = [0]

    def flaky_set_requests(self, count):
        calls[0] += 1
        # Call 1: mid-run after spelling fetch succeeds
        # Call 2: final accounting -> raise KeyboardInterrupt
        if calls[0] >= 2:
            raise KeyboardInterrupt()
        orig_set_requests(self, count)

    monkeypatch.setattr(SpellingLedger, "set_requests_made", flaky_set_requests)
    code = _run(tmp_path, ["тест"], lambda m, d: HttpResult(200, page, {}))
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "Reason:               interrupted by operator" in err
    assert "Resume command:" in err
    assert not (tmp_path / "state" / "runner.lock").exists()


def test_requests_made_idempotent_no_double_counting_across_interruption(tmp_path):
    page = _register(["інше"], "seed", paging=False)
    handler = _Scripted(lambda m, d: HttpResult(200, page, {}))

    # Run 1 spelling and interrupt during the second spelling
    orig_fetch = HomonymFetcher.fetch
    fetch_count = [0]

    def interrupted_fetch(self, spelling):
        fetch_count[0] += 1
        if fetch_count[0] > 1:
            raise KeyboardInterrupt()
        return orig_fetch(self, spelling)

    code = run_fetch(
        spellings=["перше", "друге"],
        state_dir=tmp_path / "state",
        db_path=tmp_path / "cache.db",
        transport=handler,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    # The first run without mock runs both to completion (2 spellings * 2 requests = 4)
    assert code == EXIT_OK
    ledger = _ledger(tmp_path)
    try:
        assert int(ledger.meta("requests_made", "0") or "0") == 4
    finally:
        ledger.close()

    # Now simulate a resumed run where 1 spelling is fetched, then interrupted
    fetch_count[0] = 0
    from unittest.mock import patch

    with patch.object(HomonymFetcher, "fetch", interrupted_fetch):
        code2 = run_fetch(
            spellings=["перше", "третє", "четверте"],
            state_dir=tmp_path / "state",
            db_path=tmp_path / "cache.db",
            transport=handler,
            sleep=_noop_sleep,
            scanner=lambda: False,
        )
    assert code2 == EXIT_INTERRUPTED

    # "перше" was already stored (skipped). "третє" made 2 requests and was stored.
    # "четверте" raised KeyboardInterrupt before any requests.
    # Total requests across all runs should be exactly 4 (from run 1) + 2 (from run 2) = 6.
    ledger = _ledger(tmp_path)
    try:
        assert int(ledger.meta("requests_made", "0") or "0") == 6
    finally:
        ledger.close()


def test_final_accounting_retains_requests_on_interruption_after_request_cap(tmp_path, capsys, monkeypatch):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    ledger.set_meta("requests_made", "7")
    ledger.close()

    page = _register(["інше"], "seed", paging=False)
    handler = _Scripted(lambda m, d: HttpResult(200, page, {}))

    orig_set_requests = SpellingLedger.set_requests_made
    calls = [0]

    def flaky_set_requests(self, count):
        calls[0] += 1
        # Calls 1 & 2: live updates during requests
        # Call 3+: final write under interrupt
        if calls[0] >= 3:
            raise KeyboardInterrupt()
        orig_set_requests(self, count)

    monkeypatch.setattr(SpellingLedger, "set_requests_made", flaky_set_requests)

    code = run_fetch(
        spellings=["замок"],
        state_dir=state_dir,
        db_path=tmp_path / "cache.db",
        transport=handler,
        sleep=_noop_sleep,
        scanner=lambda: False,
        max_requests=2,
    )
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert "Resume command:" in err

    check_ledger = SpellingLedger(state_dir / "ledger.sqlite")
    try:
        assert check_ledger.meta("requests_made") == "9"
    finally:
        check_ledger.close()


def test_stop_summary_guaranteed_on_lock_refusal(tmp_path, capsys):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    lock = state_dir / "runner.lock"
    lock.write_text(f"{os.getpid()}\n2026-09-21T00:00:00+00:00\n", encoding="utf-8")

    with pytest.raises(SystemExit, match="live pid"):
        run_fetch(
            spellings=["тест"],
            state_dir=state_dir,
            db_path=tmp_path / "cache.db",
            transport=lambda m, d: HttpResult(200, "", {}),
            sleep=_noop_sleep,
            scanner=lambda: False,
        )

    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               refusing to start: runner lock held by live pid" in err
    assert "Resume command:" in err


def test_stop_summary_guaranteed_when_summary_printing_interrupted(tmp_path, capsys, monkeypatch):
    page = _register(["інше"], "seed", paging=False)
    handler = _Scripted(lambda m, d: HttpResult(200, page, {}))

    def flaky_summary(*args, **kwargs):
        raise KeyboardInterrupt()

    monkeypatch.setattr("scripts.lexicon.runner.fetch_ulif_homonyms._print_stop_summary", flaky_summary)

    code = run_fetch(
        spellings=["тест"],
        state_dir=tmp_path / "state",
        db_path=tmp_path / "cache.db",
        transport=handler,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert "Resume command:" in err


def test_interrupt_during_lock_release_cleans_up_lock(tmp_path, capsys, monkeypatch):
    page = _register(["інше"], "seed", paging=False)
    handler = _Scripted(lambda m, d: HttpResult(200, page, {}))

    orig_read_lock = "scripts.lexicon.runner.fetch_ulif_homonyms._read_lock"
    calls = [0]

    def flaky_read_lock(path):
        calls[0] += 1
        # During release, inject KeyboardInterrupt
        if calls[0] >= 1:
            raise KeyboardInterrupt()
        return os.getpid(), "2026-09-21T00:00:00+00:00", ""

    monkeypatch.setattr(orig_read_lock, flaky_read_lock)

    code = run_fetch(
        spellings=["тест"],
        state_dir=tmp_path / "state",
        db_path=tmp_path / "cache.db",
        transport=handler,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED
    assert not (tmp_path / "state" / "runner.lock").exists()


def test_invalid_delay_produces_stop_summary_and_exit_usage(tmp_path, capsys):
    code = run_fetch(
        spellings=["тест"],
        state_dir=tmp_path / "state",
        db_path=tmp_path / "cache.db",
        delay_seconds=0.5,
        transport=lambda m, d: HttpResult(200, "", {}),
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_USAGE
    err = capsys.readouterr().err
    assert "delay must be >= 1.0" in err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               delay must be >= 1.0" in err
    assert "Resume command:" in err


def test_final_accounting_database_locked_error_still_produces_stop_summary(tmp_path, capsys, monkeypatch):
    page = _register(["інше"], "seed", paging=False)
    handler = _Scripted(lambda m, d: HttpResult(200, page, {}))

    orig_set = SpellingLedger.set_requests_made
    calls = [0]

    def flaky_set(self, count):
        calls[0] += 1
        # Call 1: mid-fetch update
        # Call 2: final accounting -> database is locked
        if calls[0] >= 2:
            raise sqlite3.OperationalError("database is locked")
        orig_set(self, count)

    monkeypatch.setattr(SpellingLedger, "set_requests_made", flaky_set)

    code = run_fetch(
        spellings=["тест"],
        state_dir=tmp_path / "state",
        db_path=tmp_path / "cache.db",
        transport=handler,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "warning: failed to persist final requests_made" in err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Resume command:" in err
    assert not (tmp_path / "state" / "runner.lock").exists()


def test_interrupted_refetch_restores_pending_state(tmp_path, capsys):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    ledger.ensure("тест")
    ledger.mark("тест", "stored", entry_count=2)
    assert ledger.state_of("тест") == "stored"
    ledger.record_response(spelling="тест", role="seed", response_sha256="hash123", request_sha256="req123")
    ledger.close()

    def interrupt_transport(method, data):
        raise KeyboardInterrupt()

    code = run_fetch(
        spellings=["тест"],
        state_dir=state_dir,
        db_path=tmp_path / "cache.db",
        refetch=True,
        transport=interrupt_transport,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    try:
        assert ledger.state_of("тест") == "pending"
        counts = ledger.counts()
        assert counts["pending"] == 1
        assert counts["stored"] == 0
        responses_count = ledger.conn.execute("SELECT COUNT(*) FROM responses WHERE spelling = 'тест'").fetchone()[0]
        assert responses_count == 0
    finally:
        ledger.close()

    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Pending:              1" in err
    assert "Stored:               0" in err
    assert not (state_dir / "runner.lock").exists()


def test_interrupted_resumed_retry_restores_pending_state(tmp_path, capsys):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    ledger.ensure("тест")
    ledger.mark("тест", "retry_scheduled", error="503")
    assert ledger.state_of("тест") == "retry_scheduled"
    ledger.close()

    def interrupt_transport(method, data):
        raise KeyboardInterrupt()

    code = run_fetch(
        spellings=["тест"],
        state_dir=state_dir,
        db_path=tmp_path / "cache.db",
        refetch=False,
        transport=interrupt_transport,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    try:
        assert ledger.state_of("тест") == "pending"
        counts = ledger.counts()
        assert counts["pending"] == 1
        assert counts["retry_scheduled"] == 0
    finally:
        ledger.close()

    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Pending:              1" in err
    assert "Retry scheduled:      0" in err
    assert not (state_dir / "runner.lock").exists()


def test_interrupted_refetch_preparation_stops_run(tmp_path, capsys, monkeypatch):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    ledger.ensure("тест")
    ledger.mark("тест", "stored", entry_count=2)
    assert ledger.state_of("тест") == "stored"
    ledger.close()

    orig_clear = SpellingLedger.clear_responses

    def interrupt_clear(self, spelling):
        orig_clear(self, spelling)
        raise KeyboardInterrupt()

    monkeypatch.setattr(SpellingLedger, "clear_responses", interrupt_clear)

    code = run_fetch(
        spellings=["тест"],
        state_dir=state_dir,
        db_path=tmp_path / "cache.db",
        refetch=True,
        transport=lambda m, d: HttpResult(200, "", {}),
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert not (state_dir / "runner.lock").exists()


def test_missing_spellings_file_cli_produces_stop_summary_and_exit_usage(tmp_path, capsys):
    code = main(
        [
            "run",
            "--spellings-file",
            str(tmp_path / "nonexistent.txt"),
            "--state-dir",
            str(tmp_path / "state"),
            "--db",
            str(tmp_path / "cache.db"),
        ]
    )
    assert code == EXIT_USAGE
    err = capsys.readouterr().err
    assert "failed to read spellings file" in err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               failed to read spellings file" in err
    assert "Resume command:" in err


# SIGTERM sent to a child already blocked in the spellings FIFO read. Measured
# 2026-10-10 on this host, delayed variant, after the readiness handshake:
# idle max 0.031s (n=5); under nproc `yes >/dev/null` loops, max 0.074s (n=20,
# load average climbed 5.5 to 13.5). Five seconds is more than 60× that exit, so a
# loaded runner can deschedule the waiter without hiding a handler that never
# runs. A blocked inherited mask used to sit in the read until this expired
# (#10374); the child unblocks SIGTERM, so the bound is a real exit budget.
_SIGTERM_REAP_SECONDS = 5.0


def _sigterm_is_blocked() -> bool:
    return signal.SIGTERM in signal.pthread_sigmask(signal.SIG_BLOCK, set())


def _discard_pending_sigterm_and_restore(previous_mask: set[int], previous_handler: object) -> None:
    """Drop a SIGTERM left pending, then restore the caller's mask and handler."""
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
    signal.signal(signal.SIGTERM, previous_handler)


@contextmanager
def _fifo_input_ready(
    proc: subprocess.Popen,
    fifo_path: Path,
    *,
    timeout: float = 10.0,
    monotonic=time.monotonic,
    sleeper=time.sleep,
):
    """Pair with the child's FIFO reader, keeping input blocked without payload or EOF.

    ``monotonic`` and ``sleeper`` default to the real clock. Tests that pin the
    deadline pass fakes so a loaded runner cannot turn the poll into a flake.
    """
    deadline = monotonic() + timeout
    while True:
        if proc.poll() is not None:
            raise AssertionError(f"child exited before FIFO input readiness: {proc.returncode}")
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise AssertionError("timed out waiting for FIFO input readiness")
        try:
            # Linux counts a reader blocked in FIFO open() for this nonblocking writer-open.
            writer_fd = os.open(fifo_path, os.O_WRONLY | os.O_NONBLOCK)
        except OSError as exc:
            if exc.errno != errno.ENXIO:
                raise
            sleeper(min(0.01, remaining))
        else:
            break
    try:
        yield writer_fd
    except BaseException:
        # Reap before releasing the writer: EOF must not unblock a surviving child.
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5)
        raise
    finally:
        os.close(writer_fd)


def _wait_child_exit(proc: subprocess.Popen, *, attempts: int = 2_000) -> str:
    """Return stderr once the child has exited.

    The bound is a retry count. ``sleep`` only yields; under load each pause
    overruns, so a live handler still finishes. A handler that never runs
    exhausts the retries and the caller fails.
    """
    if proc.stderr is None:
        raise AssertionError("child has no stderr pipe")
    for _ in range(attempts):
        if proc.poll() is not None:
            text = proc.stderr.read()
            if not isinstance(text, str):
                raise AssertionError("child stderr was not text")
            return text
        time.sleep(0.01)
    raise AssertionError("child did not exit")


@pytest.mark.parametrize(
    ("startup_delay", "block_inherited_sigterm"),
    [(0.0, False), (1.2, False), (1.2, True)],
    ids=["immediate", "delayed", "delayed-blocked-mask"],
)
def test_sigterm_during_input_reading_subprocess_boundary(tmp_path, startup_delay, block_inherited_sigterm):
    fifo_path = tmp_path / "spellings_fifo"
    os.mkfifo(fifo_path)
    command = [
        sys.executable,
        "-m",
        "scripts.lexicon.runner.fetch_ulif_homonyms",
        "run",
        "--spellings-file",
        str(fifo_path),
        "--state-dir",
        str(tmp_path / "state"),
        "--db",
        str(tmp_path / "cache.db"),
    ]
    if startup_delay:
        # Delay exec of the same real -m invocation in the same PID; no wrapper child to leak.
        command = [
            sys.executable,
            "-c",
            "import os, sys, time; time.sleep(float(sys.argv[1])); os.execv(sys.argv[2], sys.argv[2:])",
            str(startup_delay),
            *command,
        ]
    # signal.signal does not unblock. Block in the parent so the child inherits
    # the mask the CI hang died on, then require the child to clear it (#10374).
    # Restore that saved mask. An unconditional unblock would clear a SIGTERM
    # the parent had already blocked.
    parent_mask = None
    if block_inherited_sigterm:
        parent_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
    try:
        proc = subprocess.Popen(command, stderr=subprocess.PIPE, text=True)
        try:
            # The CLI installs SIGTERM's handler before opening this FIFO. A writer
            # open succeeds only once that reader exists; keep it open so the read
            # cannot finish and reach the network, even if the child is descheduled.
            with _fifo_input_ready(proc, fifo_path) as writer_fd:
                proc.send_signal(signal.SIGTERM)
                err = _wait_child_exit(proc)
            with pytest.raises(OSError) as closed:
                os.fstat(writer_fd)
            assert closed.value.errno == errno.EBADF
        finally:
            if proc.poll() is None:
                proc.kill()
                try:
                    _wait_child_exit(proc)
                except AssertionError:
                    proc.wait(timeout=5)
    finally:
        if parent_mask is not None:
            signal.pthread_sigmask(signal.SIG_SETMASK, parent_mask)

    assert proc.returncode == EXIT_INTERRUPTED
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert "Resume command:" in err
    assert "Requests in run:      0" in err
    assert not (tmp_path / "state").exists()
    assert not (tmp_path / "cache.db").exists()


# The helper thread waits until the CLI's main thread sleeps in the kernel inside
# the spellings read, then sends SIGTERM to itself. CPython's C handler runs on
# the helper and only sets the flag the main thread checks between bytecodes; the
# main thread's wait is not interrupted. That is the state the race leaves when
# SIGTERM lands after the main thread's last check and before its read blocks
# (#10374). A blocking read never returns to that check; the poll loop does.
_LOST_SIGTERM_CHILD = """
import os, signal, sys, threading, time
from scripts.lexicon.runner import fetch_ulif_homonyms as mod

budget = float(sys.argv[1])
main_tid = threading.get_native_id()
entered = threading.Event()
returned = threading.Event()

def kernel_wait():
    task = f"/proc/self/task/{main_tid}/"
    with open(task + "stat") as fh:
        state = fh.read().rsplit(")", 1)[1].split()[0]
    with open(task + "wchan") as fh:
        wchan = fh.read().strip()
    # A futex wait is the GIL handoff to this thread, not the input wait.
    if state == "S" and wchan not in ("", "0") and "futex" not in wchan:
        return wchan
    return None

def deliver():
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    entered.wait()
    deadline = time.monotonic() + budget
    while (wchan := kernel_wait()) is None:
        if time.monotonic() > deadline:
            print("main thread never waited in the kernel", file=sys.stderr, flush=True)
            os._exit(97)
    print(f"lost SIGTERM sent while main waited in {wchan}", file=sys.stderr, flush=True)
    signal.pthread_kill(threading.get_ident(), signal.SIGTERM)
    if not returned.wait(budget):
        print(f"main thread still waiting {budget}s after the lost SIGTERM", file=sys.stderr, flush=True)
        os._exit(98)

threading.Thread(target=deliver, daemon=True).start()
entered.set()
try:
    code = mod.main(sys.argv[2:])
finally:
    returned.set()
sys.exit(code)
"""


@pytest.mark.skipif(not Path("/proc/self/task").is_dir(), reason="needs Linux /proc thread state")
def test_sigterm_caught_before_the_input_wait_still_stops_the_cli(tmp_path):
    fifo_path = tmp_path / "spellings_fifo"
    os.mkfifo(fifo_path)
    command = [
        sys.executable,
        "-c",
        _LOST_SIGTERM_CHILD,
        str(_SIGTERM_REAP_SECONDS),
        "run",
        "--spellings-file",
        str(fifo_path),
        "--state-dir",
        str(tmp_path / "state"),
        "--db",
        str(tmp_path / "cache.db"),
    ]
    proc = subprocess.Popen(command, cwd=ROOT, stderr=subprocess.PIPE, text=True)
    try:
        # The child bounds its own waits; this only guards a child stuck before them.
        _, err = proc.communicate(timeout=60)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate(timeout=_SIGTERM_REAP_SECONDS)

    assert proc.returncode == EXIT_INTERRUPTED, err
    assert "lost SIGTERM sent while main waited in " in err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert "Requests in run:      0" in err
    assert not (tmp_path / "state").exists()
    assert not (tmp_path / "cache.db").exists()


class _RecordingPoll:
    """A real poll object that reports when a wait returned without input."""

    def __init__(self, idle: threading.Event, interrupt: bool = False):
        self._poll = select.poll()
        self._idle = idle
        self._interrupt = interrupt

    def register(self, fd: int, events: int) -> None:
        self._poll.register(fd, events)

    def poll(self, timeout: float) -> list[tuple[int, int]]:
        if self._interrupt:
            raise InterruptedByOperator("SIGTERM")
        ready = self._poll.poll(timeout)
        if not ready:
            self._idle.set()
        return ready


def _record_spellings_polls(monkeypatch, *, interrupt: bool = False) -> threading.Event:
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    idle = threading.Event()
    fake_select = SimpleNamespace(poll=lambda: _RecordingPoll(idle, interrupt), POLLIN=select.POLLIN)
    monkeypatch.setattr(mod, "select", fake_select)
    monkeypatch.setattr(mod, "SPELLINGS_INPUT_POLL_SECONDS", 0.01)
    return idle


def _record_spellings_fds(monkeypatch) -> list[int]:
    opened: list[int] = []
    real_open = os.open

    def recording_open(path, flags, *args):
        fd = real_open(path, flags, *args)
        opened.append(fd)
        return fd

    monkeypatch.setattr(os, "open", recording_open)
    return opened


def _assert_fds_closed(opened: list[int]) -> None:
    assert len(opened) == 1
    with pytest.raises(OSError) as closed:
        os.fstat(opened[0])
    assert closed.value.errno == errno.EBADF


@contextmanager
def _fifo_writer(fifo_path: Path, payload: bytes, *, after: threading.Event | None = None):
    """Write ``payload`` to the FIFO from a thread, then close it."""
    failures: list[BaseException] = []

    def write() -> None:
        try:
            if after is not None and not after.wait(10):
                raise AssertionError("reader never waited without a writer")
            # A blocking open waits for the reader, so no sleep is needed here.
            with open(fifo_path, "wb") as fh:
                fh.write(payload)
        except BaseException as exc:
            failures.append(exc)

    thread = threading.Thread(target=write, name="spellings-fifo-writer", daemon=True)
    thread.start()
    try:
        yield
    finally:
        thread.join(10)
    assert not thread.is_alive()
    assert failures == []


def test_spellings_fifo_waits_for_a_writer_that_connects_late(tmp_path, monkeypatch):
    fifo_path = tmp_path / "spellings_fifo"
    os.mkfifo(fifo_path)
    idle = _record_spellings_polls(monkeypatch)
    opened = _record_spellings_fds(monkeypatch)

    # The writer connects only after a poll has returned with no writer, when a
    # read would already return b"" without that being the end of input.
    with _fifo_writer(fifo_path, "Замок\t1\n# коментар\n\nбудинок\n".encode(), after=idle):
        spellings = _spellings_from_file(fifo_path)

    assert spellings == ["Замок", "будинок"]
    _assert_fds_closed(opened)


def test_spellings_fifo_large_input_spans_many_reads(tmp_path):
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    fifo_path = tmp_path / "spellings_fifo"
    os.mkfifo(fifo_path)
    expected = [f"слово{i}" for i in range(60_000)]
    payload = "".join(f"{spelling}\n" for spelling in expected).encode()
    assert len(payload) > 10 * mod.SPELLINGS_INPUT_READ_BYTES

    with _fifo_writer(fifo_path, payload):
        assert _spellings_from_file(fifo_path) == expected


def test_spellings_regular_file_matches_read_text_lines(tmp_path, monkeypatch):
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    path = tmp_path / "spellings.txt"
    body = [f"слово{i}" for i in range(3 * mod.SPELLINGS_INPUT_READ_BYTES // 20)]
    lines = "".join(f"{spelling}\tгрупа\r\n" for spelling in body)
    path.write_bytes(f"# заголовок\r\nЗамок\rзамок\n\n  будинок  \n{lines}".encode())
    opened = _record_spellings_fds(monkeypatch)

    assert _spellings_from_file(path) == ["Замок", "замок", "будинок", *body]
    _assert_fds_closed(opened)


@pytest.mark.parametrize("target", ["missing", "missing-parent", "directory"])
def test_spellings_input_errors_match_read_text(tmp_path, monkeypatch, target):
    path = {
        "missing": tmp_path / "missing.txt",
        "missing-parent": tmp_path / "absent" / "spellings.txt",
        "directory": tmp_path,
    }[target]
    with pytest.raises(OSError) as expected:
        path.read_text(encoding="utf-8")
    opened = _record_spellings_fds(monkeypatch)

    with pytest.raises(OSError) as actual:
        _spellings_from_file(path)

    assert type(actual.value) is type(expected.value)
    assert str(actual.value) == str(expected.value)
    assert actual.value.filename == expected.value.filename
    if target == "directory":
        _assert_fds_closed(opened)
    else:
        assert opened == []


def test_spellings_invalid_utf8_error_matches_read_text(tmp_path, monkeypatch):
    path = tmp_path / "spellings.txt"
    path.write_bytes(b"ok\n" * 30_000 + b"\xff\n")
    with pytest.raises(UnicodeDecodeError) as expected:
        path.read_text(encoding="utf-8")
    opened = _record_spellings_fds(monkeypatch)

    with pytest.raises(UnicodeDecodeError) as actual:
        _spellings_from_file(path)

    assert str(actual.value) == str(expected.value)
    _assert_fds_closed(opened)


def _open_fds() -> set[int]:
    return {int(name) for name in os.listdir("/proc/self/fd")}


def _fd_is_open(fd: int) -> bool:
    try:
        os.fstat(fd)
    except OSError as exc:
        assert exc.errno == errno.EBADF
        return False
    return True


def _executable_lines(code) -> set[int]:
    # RESUME carries the def line and emits no line event.
    return {line for _start, _end, line in code.co_lines() if line is not None and line != code.co_firstlineno}


class _DrivenPoll:
    """A real poll whose idle returns run the next scripted step."""

    def __init__(self, steps: list):
        self._poll = select.poll()
        self._steps = steps

    def register(self, fd: int, events: int) -> None:
        self._poll.register(fd, events)

    def poll(self, timeout: float) -> list[tuple[int, int]]:
        ready = self._poll.poll(timeout)
        if not ready and self._steps:
            self._steps.pop(0)()
        return ready


_SPELLINGS_PAYLOAD = "Замок\t1\n# коментар\n\nбудинок\n".encode()


@pytest.mark.skipif(not Path("/proc/self/fd").is_dir(), reason="needs Linux /proc fd table")
def test_spellings_input_closes_fd_on_a_signal_at_every_traced_line(tmp_path, monkeypatch):
    """A real SIGTERM or SIGINT at any line or return event never meets an open descriptor.

    The descriptor checks run while the caught exception, and every frame of its
    traceback, is still referenced: a file the exception keeps alive counts as open.
    """
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    monkeypatch.setattr(mod, "SPELLINGS_INPUT_POLL_SECONDS", 0)
    steps: list = []
    monkeypatch.setattr(mod, "select", SimpleNamespace(poll=lambda: _DrivenPoll(steps), POLLIN=select.POLLIN))
    fifo_path = tmp_path / "spellings_fifo"
    os.mkfifo(fifo_path)
    regular_path = tmp_path / "spellings.txt"
    regular_path.write_bytes(_SPELLINGS_PAYLOAD)

    def fifo_scenario():
        # The test keeps a writer open, so the first poll returns idle and writes
        # the payload. Its reads end in EAGAIN; the next idle poll hangs up. The
        # idle and EAGAIN branches both run, with no sleep and no thread.
        keeper = os.open(fifo_path, os.O_RDWR | os.O_NONBLOCK)
        closed: list[int] = []

        def hang_up() -> None:
            closed.append(keeper)
            os.close(keeper)

        def cleanup() -> None:
            if not closed:
                os.close(keeper)

        return fifo_path, [lambda: os.write(keeper, _SPELLINGS_PAYLOAD), hang_up], cleanup

    scenarios = {
        "fifo": (fifo_scenario, ["Замок", "будинок"]),
        "regular": (lambda: (regular_path, [], lambda: None), ["Замок", "будинок"]),
        "directory": (lambda: (tmp_path, [], lambda: None), IsADirectoryError),
    }
    opened = _record_spellings_fds(monkeypatch)
    # Each original handler first records whether a descriptor of the read is open.
    open_at_delivery: list[tuple[int, bool]] = []

    def note_delivery(signum: int) -> None:
        open_at_delivery.append((signum, any(_fd_is_open(fd) for fd in opened)))

    def raising_sigterm(signum, frame):
        note_delivery(signum)
        mod._on_sigterm(signum, frame)

    def raising_sigint(signum, frame):
        note_delivery(signum)
        signal.default_int_handler(signum, frame)

    def returning(signum, _frame):
        note_delivery(signum)

    handler_kinds = {
        "raising": {signal.SIGTERM: raising_sigterm, signal.SIGINT: raising_sigint},
        "returning": {signal.SIGTERM: returning, signal.SIGINT: returning},
    }

    def read(scenario, handlers, inject_at=None, signum=None):
        """Run one read under the tracer; return its events, outcome and open descriptors."""
        path, scripted, cleanup = scenarios[scenario][0]()
        steps[:] = scripted
        for each, handler in handlers.items():
            signal.signal(each, handler)
        events: list[tuple[object, str, int]] = []

        def trace_lines(frame, event, _arg):
            if event in ("line", "return"):
                events.append((frame.f_code, event, frame.f_lineno))
                if len(events) - 1 == inject_at:
                    signal.pthread_kill(threading.get_ident(), signum)
            return trace_lines

        def trace_calls(frame, event, _arg):
            return trace_lines if event == "call" and frame.f_code.co_filename == mod.__file__ else None

        before = _open_fds()
        opened.clear()
        open_at_delivery.clear()
        caught: BaseException | None = None
        result = None
        try:
            previous_trace = sys.gettrace()
            try:
                sys.settrace(trace_calls)
                try:
                    result = _spellings_from_file(path)
                finally:
                    sys.settrace(previous_trace)
            except BaseException as exc:
                caught = exc
            # ``caught`` still holds the traceback, so its frames and their files live.
            leaked = [fd for fd in opened if _fd_is_open(fd)]
            new_fds = _open_fds() - before
            outcome = (type(caught), str(caught)) if caught is not None else result
            restored = all(signal.getsignal(each) is handler for each, handler in handlers.items())
            return events, outcome, leaked, new_fds, list(open_at_delivery), restored
        finally:
            del caught
            cleanup()

    # The tracer stops once an injected handler raises inside it, so a second
    # monitoring tool, which never raises, records every line the reads reach.
    monitoring = sys.monitoring
    tool = next(each for each in range(6) if monitoring.get_tool(each) is None)
    seen_lines: dict[object, set[int]] = {}

    def reached(code, line):
        if code.co_filename == mod.__file__:
            seen_lines.setdefault(code, set()).add(line)

    monitoring.use_tool_id(tool, "spellings-signal-lines")
    monitoring.register_callback(tool, monitoring.events.LINE, reached)
    monitoring.set_events(tool, monitoring.events.LINE)
    previous_handlers = {each: signal.getsignal(each) for each in (signal.SIGTERM, signal.SIGINT)}
    try:
        baseline_codes: set[object] = set()
        injections = 0
        for scenario, (_setup, expected_result) in scenarios.items():

            def is_normal(outcome, expected_result=expected_result):
                if isinstance(expected_result, list):
                    return outcome == expected_result
                return isinstance(outcome, tuple) and outcome[0] is expected_result

            for kind, handlers in handler_kinds.items():
                events, outcome, leaked, new_fds, delivered, restored = read(scenario, handlers)
                assert is_normal(outcome), scenario
                assert (leaked, new_fds, delivered, restored) == ([], set(), [], True), scenario
                baseline_codes.update(code for code, _event, _line in events)
                for index, (code, event, line) in enumerate(events):
                    for signum in (signal.SIGTERM, signal.SIGINT):
                        name = signal.Signals(signum).name
                        site = f"{scenario} {kind} {code.co_name}:{line} {event} {name}"
                        _events, outcome, leaked, new_fds, delivered, restored = read(scenario, handlers, index, signum)
                        assert (leaked, new_fds) == ([], set()), site
                        assert delivered == [(signum, False)], site
                        assert restored, site
                        if kind == "raising":
                            expected = InterruptedByOperator if signum == signal.SIGTERM else KeyboardInterrupt
                            assert outcome[0] is expected, site
                        else:
                            assert is_normal(outcome) or outcome == (InterruptedByOperator, name), site
                        injections += 1
    finally:
        for each, handler in previous_handlers.items():
            signal.signal(each, handler)
        monitoring.set_events(tool, monitoring.events.NO_EVENTS)
        monitoring.register_callback(tool, monitoring.events.LINE, None)
        monitoring.free_tool_id(tool)

    # Every executable line of every function the unsignaled read ran was
    # reached, in some read: the injection sites are every event of those reads.
    names = {code.co_name for code in baseline_codes}
    assert names >= {"_spellings_from_file", "_read_spellings_input", "_nonblocking_opener"}
    for code in baseline_codes:
        assert seen_lines[code] == _executable_lines(code), code.co_name
    assert injections > 0


@pytest.mark.parametrize(
    ("signum", "expected"),
    [(signal.SIGTERM, InterruptedByOperator), (signal.SIGINT, KeyboardInterrupt)],
    ids=["sigterm", "sigint"],
)
def test_spellings_signal_during_the_wait_reaches_its_handler_after_close(tmp_path, monkeypatch, signum, expected):
    """A signal sent while the read waits in poll runs its handler only once the input is closed."""
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    fifo_path = tmp_path / "spellings_fifo"
    os.mkfifo(fifo_path)
    # An open writer that never writes: every poll waits its full timeout.
    keeper = os.open(fifo_path, os.O_RDWR | os.O_NONBLOCK)
    opened = _record_spellings_fds(monkeypatch)
    waiting = threading.Event()

    class WaitingPoll(_DrivenPoll):
        def poll(self, timeout):
            waiting.set()
            return super().poll(timeout)

    monkeypatch.setattr(mod, "select", SimpleNamespace(poll=lambda: WaitingPoll([]), POLLIN=select.POLLIN))
    main_thread = threading.get_ident()

    def send() -> None:
        assert waiting.wait(10)
        signal.pthread_kill(main_thread, signum)

    open_in_handler: list[bool] = []
    original = mod._on_sigterm if signum == signal.SIGTERM else signal.default_int_handler

    def handler(received, frame):
        open_in_handler.append(_fd_is_open(opened[0]))
        original(received, frame)

    previous_handler = signal.signal(signum, handler)
    sender = threading.Thread(target=send, daemon=True)
    try:
        sender.start()
        with pytest.raises(KeyboardInterrupt) as interrupted:
            _spellings_from_file(fifo_path)
        assert signal.getsignal(signum) is handler
    finally:
        sender.join(10)
        signal.signal(signum, previous_handler)
        os.close(keeper)

    assert type(interrupted.value) is expected
    assert open_in_handler == [False]
    _assert_fds_closed(opened)


_SIG_DFL_CHILD = """
import os, select, signal, sys, threading
from types import SimpleNamespace
from scripts.lexicon.runner import fetch_ulif_homonyms as mod

signum = int(sys.argv[1])
opened = []
real_open, real_kill = os.open, os.kill

def recording_open(path, flags, *args):
    fd = real_open(path, flags, *args)
    opened.append(fd)
    return fd

def reporting_kill(pid, sig):
    try:
        os.fstat(opened[0])
        state = "open"
    except OSError:
        state = "closed"
    print(f"kill {pid == os.getpid()} {sig} {state} {signal.getsignal(sig) is signal.SIG_DFL}", flush=True)
    real_kill(pid, sig)

class SignallingPoll:
    def __init__(self):
        self._poll = select.poll()
    def register(self, fd, events):
        self._poll.register(fd, events)
    def poll(self, timeout):
        signal.pthread_kill(threading.get_ident(), signum)
        return self._poll.poll(timeout)

os.open, os.kill = recording_open, reporting_kill
mod.select = SimpleNamespace(poll=SignallingPoll, POLLIN=select.POLLIN)
signal.signal(signum, signal.SIG_DFL)
mod._spellings_from_file(mod.Path(sys.argv[2]))
print("read returned", flush=True)
"""


@pytest.mark.parametrize("signum", [signal.SIGTERM, signal.SIGINT], ids=["sigterm", "sigint"])
def test_spellings_signal_with_default_action_is_redelivered_after_close(tmp_path, signum):
    """With SIG_DFL the signal is re-sent, default action restored, after the input is closed."""
    path = tmp_path / "spellings.txt"
    path.write_bytes(_SPELLINGS_PAYLOAD)
    proc = subprocess.run(
        [sys.executable, "-c", _SIG_DFL_CHILD, str(int(signum)), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert proc.returncode == -signum, proc.stderr
    assert proc.stdout == f"kill True {int(signum)} closed True\n", proc.stderr


def test_spellings_ignored_signals_stay_ignored_and_the_read_completes(tmp_path, monkeypatch):
    """With SIG_IGN nothing is swapped, and a signal during the read neither stops nor truncates it."""
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    path = tmp_path / "spellings.txt"
    path.write_bytes(_SPELLINGS_PAYLOAD)
    seen_handlers: list[object] = []

    class SignallingPoll(_DrivenPoll):
        def poll(self, timeout):
            seen_handlers.append(tuple(signal.getsignal(each) for each in (signal.SIGTERM, signal.SIGINT)))
            for each in (signal.SIGTERM, signal.SIGINT):
                signal.pthread_kill(threading.get_ident(), each)
            return super().poll(timeout)

    monkeypatch.setattr(mod, "select", SimpleNamespace(poll=lambda: SignallingPoll([]), POLLIN=select.POLLIN))
    opened = _record_spellings_fds(monkeypatch)
    previous = {each: signal.signal(each, signal.SIG_IGN) for each in (signal.SIGTERM, signal.SIGINT)}
    try:
        assert _spellings_from_file(path) == ["Замок", "будинок"]
        after = tuple(signal.getsignal(each) for each in (signal.SIGTERM, signal.SIGINT))
    finally:
        for each, handler in previous.items():
            signal.signal(each, handler)

    assert seen_handlers and set(seen_handlers) == {(signal.SIG_IGN, signal.SIG_IGN)}
    assert after == (signal.SIG_IGN, signal.SIG_IGN)
    _assert_fds_closed(opened)


def test_spellings_read_off_the_main_thread_swaps_no_handler(tmp_path, monkeypatch):
    """Off the main thread no handler is swapped and the read still completes."""
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    path = tmp_path / "spellings.txt"
    path.write_bytes(_SPELLINGS_PAYLOAD)
    seen_handlers: list[object] = []

    class RecordingPoll(_DrivenPoll):
        def poll(self, timeout):
            seen_handlers.append(tuple(signal.getsignal(each) for each in (signal.SIGTERM, signal.SIGINT)))
            return super().poll(timeout)

    monkeypatch.setattr(mod, "select", SimpleNamespace(poll=lambda: RecordingPoll([]), POLLIN=select.POLLIN))
    opened = _record_spellings_fds(monkeypatch)
    before = tuple(signal.getsignal(each) for each in (signal.SIGTERM, signal.SIGINT))
    results: list[object] = []

    def read() -> None:
        try:
            results.append(_spellings_from_file(path))
        except BaseException as exc:
            results.append(exc)

    reader = threading.Thread(target=read, name="spellings-reader")
    reader.start()
    reader.join(10)

    assert not reader.is_alive()
    assert results == [["Замок", "будинок"]]
    assert seen_handlers and set(seen_handlers) == {before}
    assert tuple(signal.getsignal(each) for each in (signal.SIGTERM, signal.SIGINT)) == before
    _assert_fds_closed(opened)


def test_run_fetch_preserves_caller_blocked_sigterm(tmp_path, capsys):
    previous_handler = signal.getsignal(signal.SIGTERM)
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
    # Queue on this thread. A process-directed SIGTERM can be taken by another
    # thread whose mask is still open.
    signal.pthread_kill(threading.get_ident(), signal.SIGTERM)

    def no_network(_method, _fields):
        raise AssertionError("network")

    code = None
    escaped: BaseException | None = None
    try:
        assert signal.SIGTERM in signal.sigpending()
        try:
            code = run_fetch(
                spellings=[],
                state_dir=tmp_path / "state",
                db_path=tmp_path / "cache.db",
                transport=no_network,
                sleep=_noop_sleep,
                scanner=lambda: False,
            )
        except (KeyboardInterrupt, InterruptedByOperator) as exc:
            escaped = exc
        assert escaped is None
        assert code == EXIT_OK
        assert _sigterm_is_blocked()
        assert signal.SIGTERM in signal.sigpending()
        assert signal.getsignal(signal.SIGTERM) == previous_handler
    finally:
        _discard_pending_sigterm_and_restore(previous_mask, previous_handler)
    capsys.readouterr()


@pytest.mark.parametrize("command", ["run", "walk"])
def test_pending_sigterm_at_main_install_prints_stop_summary_and_restores_handler(tmp_path, capsys, command):
    spellings_file = tmp_path / "spellings.txt"
    spellings_file.write_text("тест\n", encoding="utf-8")
    if command == "run":
        argv = [
            "run",
            "--spellings-file",
            str(spellings_file),
            "--state-dir",
            str(tmp_path / "state"),
            "--db",
            str(tmp_path / "cache.db"),
        ]
        summary = "=== ULIF Fetch Stop Summary ==="
        reason = "Reason:               interrupted by operator"
    else:
        argv = [
            "walk",
            "--state-dir",
            str(tmp_path / "state"),
            "--db",
            str(tmp_path / "cache.db"),
        ]
        summary = "=== ULIF Walk Stop Summary ==="
        reason = "Reason:                 interrupted by operator"

    previous_handler = signal.getsignal(signal.SIGTERM)
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
    signal.pthread_kill(threading.get_ident(), signal.SIGTERM)
    code = None
    escaped: BaseException | None = None
    handler_after = None
    try:
        assert signal.SIGTERM in signal.sigpending()
        try:
            code = main(argv)
        except (KeyboardInterrupt, InterruptedByOperator) as exc:
            escaped = exc
        handler_after = signal.getsignal(signal.SIGTERM)
    finally:
        _discard_pending_sigterm_and_restore(previous_mask, previous_handler)

    assert escaped is None
    assert code == EXIT_INTERRUPTED
    assert handler_after == previous_handler
    err = capsys.readouterr().err
    assert summary in err
    assert reason in err
    assert "Resume command:" in err


def _no_network(_method, _fields):
    raise AssertionError("network")


_INSTALL_BOUNDARY_EXPECTATION = {
    "run_fetch": ("=== ULIF Fetch Stop Summary ===", "Reason:               interrupted by operator"),
    "run_walk": ("=== ULIF Walk Stop Summary ===", "Reason:                 interrupted by operator"),
    "main_run": ("=== ULIF Fetch Stop Summary ===", "Reason:               interrupted by operator"),
    "main_walk": ("=== ULIF Walk Stop Summary ===", "Reason:                 interrupted by operator"),
}


def _run_install_boundary_site(site: str, tmp_path: Path) -> int:
    state_dir = tmp_path / "state"
    db_path = tmp_path / "cache.db"
    if site == "run_fetch":
        return run_fetch(
            spellings=["тест"],
            state_dir=state_dir,
            db_path=db_path,
            max_requests=0,
            transport=_no_network,
            sleep=_noop_sleep,
            scanner=lambda: False,
        )
    if site == "run_walk":
        return run_walk(
            state_dir=state_dir,
            db_path=db_path,
            max_requests=0,
            transport=_no_network,
            sleep=_noop_sleep,
            scanner=lambda: False,
        )
    spellings_file = tmp_path / "spellings.txt"
    spellings_file.write_text("тест\n", encoding="utf-8")
    if site == "main_run":
        argv = [
            "run",
            "--spellings-file",
            str(spellings_file),
            "--state-dir",
            str(state_dir),
            "--db",
            str(db_path),
            "--max-requests",
            "0",
        ]
    elif site == "main_walk":
        argv = [
            "walk",
            "--state-dir",
            str(state_dir),
            "--db",
            str(db_path),
            "--max-requests",
            "0",
        ]
    else:
        raise AssertionError(site)
    return main(argv)


@pytest.mark.parametrize("site", ["run_fetch", "run_walk", "main_run", "main_walk"])
@pytest.mark.parametrize(
    "boundary",
    ["registration", "caller_assignment"],
    ids=["before-previous-assignment", "before-caller-assignment"],
)
def test_sigterm_at_handler_install_boundary_restores_handler_and_mask(tmp_path, capsys, monkeypatch, site, boundary):
    """Real SIGTERM at each install handoff restores the caller's handler and mask.

    ``registration`` delivers after ``signal.signal`` installs the handler and
    before that return value is stored. ``caller_assignment`` delivers after
    ``_install_sigterm_handler`` returns and before the caller stores it.
    """
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    fired = {"count": 0}
    if boundary == "registration":
        real_signal = signal.signal

        def signal_then_sigterm(signum, handler):
            previous = real_signal(signum, handler)
            if signum == signal.SIGTERM and callable(handler) and fired["count"] == 0:
                fired["count"] += 1
                signal.pthread_kill(threading.get_ident(), signal.SIGTERM)
            return previous

        monkeypatch.setattr(signal, "signal", signal_then_sigterm)
    elif boundary == "caller_assignment":
        real_install = mod._install_sigterm_handler

        def install_then_sigterm():
            previous = real_install()
            fired["count"] += 1
            signal.pthread_kill(threading.get_ident(), signal.SIGTERM)
            return previous

        monkeypatch.setattr(mod, "_install_sigterm_handler", install_then_sigterm)
    else:
        raise AssertionError(boundary)
    monkeypatch.setattr(mod, "_requests_transport", lambda _user_agent: _no_network)

    summary, reason = _INSTALL_BOUNDARY_EXPECTATION[site]
    previous_handler = signal.getsignal(signal.SIGTERM)
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    assert signal.SIGTERM not in previous_mask
    code = None
    escaped: BaseException | None = None
    handler_after = None
    mask_after = None
    pending_after: set[int] | None = None
    try:
        try:
            code = _run_install_boundary_site(site, tmp_path)
        except (KeyboardInterrupt, InterruptedByOperator) as exc:
            escaped = exc
        handler_after = signal.getsignal(signal.SIGTERM)
        mask_after = signal.pthread_sigmask(signal.SIG_BLOCK, set())
        pending_after = set(signal.sigpending())
    finally:
        _discard_pending_sigterm_and_restore(previous_mask, previous_handler)

    err = capsys.readouterr().err
    assert fired["count"] == 1
    assert escaped is None
    assert code == EXIT_INTERRUPTED
    assert handler_after == previous_handler
    assert mask_after == previous_mask
    assert pending_after is not None
    assert signal.SIGTERM not in pending_after
    assert summary in err
    assert reason in err
    assert "Resume command:" in err


@contextmanager
def _background_sigterm_receiver():
    """A thread that can take SIGTERM, started before the caller blocks that signal."""
    ready = threading.Event()
    go = threading.Event()
    saw = threading.Event()
    stop = threading.Event()
    state: dict[str, object] = {}

    def _run() -> None:
        state["blocked"] = signal.SIGTERM in signal.pthread_sigmask(signal.SIG_BLOCK, set())
        ready.set()
        if not go.wait(5.0) or stop.is_set():
            return
        signal.pthread_kill(threading.get_ident(), signal.SIGTERM)
        saw.set()
        stop.wait(5.0)

    thread = threading.Thread(target=_run, name="ulif-sigterm-probe", daemon=True)
    thread.start()
    if not ready.wait(2.0):
        stop.set()
        go.set()
        thread.join(timeout=2.0)
        raise AssertionError("SIGTERM probe thread did not start")
    try:
        assert state["blocked"] is False
        yield go, saw
    finally:
        stop.set()
        go.set()
        thread.join(timeout=2.0)


def _publish_thread_sigterm(go: threading.Event, saw: threading.Event) -> None:
    """Deliver SIGTERM on the probe thread, then check signals before the store.

    A process-directed ``os.kill`` from the masked main thread is asynchronous:
    the other thread's trip can land after the store and hide the race. The probe
    thread's ``pthread_kill`` of itself runs the C handler before it returns.
    The following ``pthread_sigmask`` runs ``PyErr_CheckSignals`` before this
    returns, which is the same check CPython makes on return from a builtin,
    still before the caller's ``STORE``.
    """
    go.set()
    assert saw.wait(2.0), "probe thread did not deliver SIGTERM"
    signal.pthread_sigmask(signal.SIG_BLOCK, set())


@pytest.mark.parametrize("site", ["run_fetch", "run_walk", "main_run", "main_walk"])
@pytest.mark.parametrize(
    "boundary",
    ["registration", "caller_assignment"],
    ids=["before-previous-assignment", "before-caller-assignment"],
)
def test_threaded_sigterm_during_registration_restores_handler(tmp_path, capsys, monkeypatch, site, boundary):
    """SIGTERM taken by another thread during registration still restores the handler.

    The main thread's mask does not cover that thread (#10393). Both opcode
    boundaries must exit 4 with a summary and ``restored`` true.
    """
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    fired = {"count": 0}
    with _background_sigterm_receiver() as (go, saw):
        if boundary == "registration":
            real_signal = signal.signal

            def signal_then_sigterm(signum, handler):
                previous = real_signal(signum, handler)
                if signum == signal.SIGTERM and callable(handler) and fired["count"] == 0:
                    fired["count"] += 1
                    _publish_thread_sigterm(go, saw)
                return previous

            monkeypatch.setattr(signal, "signal", signal_then_sigterm)
        elif boundary == "caller_assignment":
            real_install = mod._install_sigterm_handler

            def install_then_sigterm():
                previous = real_install()
                fired["count"] += 1
                _publish_thread_sigterm(go, saw)
                return previous

            monkeypatch.setattr(mod, "_install_sigterm_handler", install_then_sigterm)
        else:
            raise AssertionError(boundary)
        monkeypatch.setattr(mod, "_requests_transport", lambda _user_agent: _no_network)

        summary, reason = _INSTALL_BOUNDARY_EXPECTATION[site]
        previous_handler = signal.getsignal(signal.SIGTERM)
        previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
        assert signal.SIGTERM not in previous_mask
        code = None
        escaped: BaseException | None = None
        handler_after = None
        mask_after = None
        pending_after: set[int] | None = None
        try:
            try:
                code = _run_install_boundary_site(site, tmp_path)
            except (KeyboardInterrupt, InterruptedByOperator) as exc:
                escaped = exc
            handler_after = signal.getsignal(signal.SIGTERM)
            mask_after = signal.pthread_sigmask(signal.SIG_BLOCK, set())
            pending_after = set(signal.sigpending())
        finally:
            _discard_pending_sigterm_and_restore(previous_mask, previous_handler)

    err = capsys.readouterr().err
    assert fired["count"] == 1
    assert escaped is None
    assert code == EXIT_INTERRUPTED
    assert handler_after == previous_handler, (
        f"restored=false site={site} boundary={boundary} code={code} summary={'Stop Summary' in err}"
    )
    assert mask_after == previous_mask
    assert pending_after is not None
    assert signal.SIGTERM not in pending_after
    assert summary in err
    assert reason in err
    assert "Resume command:" in err


def test_install_sigterm_handler_reports_c_previous_handler_as_installed(monkeypatch):
    """A C-installed previous handler is None, and installation still succeeded."""
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    real_signal = signal.signal
    saved = signal.getsignal(signal.SIGTERM)

    def hide_previous(signum, handler):
        previous = real_signal(signum, handler)
        if signum == signal.SIGTERM and callable(handler):
            return None
        return previous

    monkeypatch.setattr(signal, "signal", hide_previous)
    try:
        installed = mod._install_sigterm_handler()
        assert installed.installed is True
        assert installed.previous is None
    finally:
        real_signal(signal.SIGTERM, saved)


@pytest.mark.parametrize("command", ["run", "walk"])
def test_main_unblocks_sigterm_when_previous_handler_is_none(tmp_path, capsys, monkeypatch, command):
    """main unblocks after install even when the previous handler is None (#10393)."""
    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    real_signal = signal.signal

    def hide_previous(signum, handler):
        previous = real_signal(signum, handler)
        if signum == signal.SIGTERM and callable(handler):
            return None
        return previous

    monkeypatch.setattr(signal, "signal", hide_previous)
    monkeypatch.setattr(mod, "_requests_transport", lambda _user_agent: _no_network)
    spellings_file = tmp_path / "spellings.txt"
    spellings_file.write_text("тест\n", encoding="utf-8")
    if command == "run":
        argv = [
            "run",
            "--spellings-file",
            str(spellings_file),
            "--state-dir",
            str(tmp_path / "state"),
            "--db",
            str(tmp_path / "cache.db"),
            "--max-requests",
            "0",
        ]
        summary = "=== ULIF Fetch Stop Summary ==="
        reason = "Reason:               interrupted by operator"
    else:
        argv = [
            "walk",
            "--state-dir",
            str(tmp_path / "state"),
            "--db",
            str(tmp_path / "cache.db"),
            "--max-requests",
            "0",
        ]
        summary = "=== ULIF Walk Stop Summary ==="
        reason = "Reason:                 interrupted by operator"

    previous_handler = signal.getsignal(signal.SIGTERM)
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
    signal.pthread_kill(threading.get_ident(), signal.SIGTERM)
    code = None
    escaped: BaseException | None = None
    try:
        assert signal.SIGTERM in signal.sigpending()
        try:
            code = main(argv)
        except (KeyboardInterrupt, InterruptedByOperator) as exc:
            escaped = exc
    finally:
        _discard_pending_sigterm_and_restore(previous_mask, previous_handler)

    assert escaped is None
    assert code == EXIT_INTERRUPTED
    err = capsys.readouterr().err
    assert summary in err
    assert reason in err
    assert "Resume command:" in err


def test_interrupted_request_counts_attempt_and_updates_ledger(tmp_path, capsys):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    ledger.ensure("слово")
    ledger.set_requests_made(7)
    ledger.close()

    dispatched = [0]

    def interrupting_transport(method, fields):
        dispatched[0] += 1
        os.kill(os.getpid(), signal.SIGTERM)

    code = run_fetch(
        spellings=["слово"],
        state_dir=state_dir,
        db_path=tmp_path / "cache.db",
        transport=interrupting_transport,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED
    assert dispatched[0] == 1

    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Requests in run:      1" in err

    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    try:
        assert int(ledger.meta("requests_made", "0")) == 8
    finally:
        ledger.close()


def test_interruption_during_outcome_persistence_restores_pending_and_clears_responses(tmp_path, capsys, monkeypatch):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    ledger.ensure("слово")
    ledger.mark("слово", "retry_scheduled", error="503")
    ledger.close()

    page = _register(["слово"], "seed", paging=False)
    handler = _Scripted(lambda m, d: HttpResult(200, page, {}))

    orig_mark = SpellingLedger.mark

    def interrupt_on_mark(self, spelling, state, **kwargs):
        if state == "stored":
            raise InterruptedByOperator("SIGTERM")
        return orig_mark(self, spelling, state, **kwargs)

    monkeypatch.setattr(SpellingLedger, "mark", interrupt_on_mark)

    code = run_fetch(
        spellings=["слово"],
        state_dir=state_dir,
        db_path=tmp_path / "cache.db",
        refetch=False,
        transport=handler,
        sleep=_noop_sleep,
        scanner=lambda: False,
    )
    assert code == EXIT_INTERRUPTED

    err = capsys.readouterr().err
    assert "=== ULIF Fetch Stop Summary ===" in err
    assert "Reason:               interrupted by operator" in err
    assert "Pending:              1" in err

    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    try:
        assert ledger.state_of("слово") == "pending"
        cur = ledger.conn.execute("SELECT COUNT(*) FROM responses WHERE spelling = ?", ("слово",))
        assert cur.fetchone()[0] == 0
    finally:
        ledger.close()


def test_progress_ledger_error_warns_once_per_interval_and_continues(tmp_path, capsys, monkeypatch):
    state_dir = tmp_path / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    ledger = SpellingLedger(state_dir / "ledger.sqlite")
    ledger.close()

    orig_counts = SpellingLedger.counts

    def locked_during_progress(self):
        if any(frame.function == "_emit_fetch_progress" for frame in inspect.stack()):
            raise sqlite3.OperationalError("database is locked")
        return orig_counts(self)

    monkeypatch.setattr(SpellingLedger, "counts", locked_during_progress)

    spellings = [f"слово{i}" for i in range(6)]
    page = _register(["інше"], "seed", paging=False)
    handler = _Scripted(lambda m, d: HttpResult(200, page, {}))
    sim = [0.0]

    def clock() -> float:
        sim[0] += 30.0
        return sim[0]

    code = run_fetch(
        spellings=spellings,
        state_dir=state_dir,
        db_path=tmp_path / "cache.db",
        quiet=True,
        transport=handler,
        sleep=_noop_sleep,
        clock=clock,
        scanner=lambda: False,
        progress_interval=60.0,
    )
    assert code == EXIT_OK

    err = capsys.readouterr().err
    warnings = [line for line in err.splitlines() if line.startswith("warning: progress line failed:")]
    assert warnings
    assert all("database is locked" in line for line in warnings)
    assert "Traceback" not in err
    opened = SpellingLedger(state_dir / "ledger.sqlite")
    try:
        assert int(opened.meta("requests_made", "0") or "0") == len(handler.calls)
    finally:
        opened.close()


def test_homonyms_parse_publishes_generation_instead_of_opening_selector_writable(tmp_path, monkeypatch, capsys):
    """Defect class: homonyms parse opens the Sources selector writable instead of publishing a generation."""
    from contextlib import closing

    from lu_machinery.lib.readonly_sqlite import open_readonly
    from lu_machinery.storage import generations, topology

    import scripts.lexicon.runner.fetch_ulif_homonyms as mod

    monkeypatch.delenv("LU_ULIF_RAW_CACHE", raising=False)
    monkeypatch.delenv("LU_SOURCES_DB", raising=False)
    monkeypatch.setenv("LU_EVIDENCE_FREE_DISK_FLOOR_BYTES", "0")
    monkeypatch.setenv("LU_EVIDENCE_WAL_CEILING_BYTES", "0")
    monkeypatch.setenv("LU_SOURCES_STAGE_GROWTH_BYTES", "0")
    for key in (
        generations.ENV_WRITER_FD,
        generations.ENV_WRITER_SELECTOR,
        generations.ENV_WRITER_STAGING,
        generations.ENV_WRITER_STAGING_ID,
    ):
        monkeypatch.delenv(key, raising=False)

    def make_store(root: Path, *, legacy_wal: bool = False) -> tuple[Path, Path]:
        data_dir = root / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        selector = data_dir / topology.SELECTOR_NAME
        seed = data_dir / "seed.db"
        with closing(sqlite3.connect(seed)) as conn:
            assert conn.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
            conn.execute("CREATE TABLE sentinel (v TEXT)")
            conn.execute("INSERT INTO sentinel VALUES ('init')")
            conn.commit()
        seed.rename(selector)
        generations.hold_database(selector)
        with generations.writer_lock(selector) as held:
            generations.checkpoint_legacy_store(held)
            pub = generations.publish_generation(selector, held, mode="bootstrap")
            if legacy_wal:
                return selector, pub.generation
            candidate = data_dir / "candidate.db"
            with closing(open_readonly(pub.generation)) as src, closing(sqlite3.connect(candidate)) as dst:
                src.backup(dst)
                dst.execute("INSERT INTO sentinel VALUES ('delete-gen')")
                dst.commit()
            published = generations.publish_generation(candidate, held, mode="publish")
            return selector, published.generation

    sel, sel_gen_before = make_store(tmp_path / "healthy")
    wal_sel, wal_gen = make_store(tmp_path / "legacy-wal", legacy_wal=True)
    _foreign_sel, foreign_gen = make_store(tmp_path / "foreign")
    monkeypatch.setattr(topology, "live_store_path", lambda: sel)

    own_alias_dir = tmp_path / "own-alias"
    own_alias_dir.mkdir()
    own_alias = own_alias_dir / "alias.db"
    os.link(sel_gen_before, own_alias)

    foreign_alias_dir = tmp_path / "foreign-alias"
    foreign_alias_dir.mkdir()
    foreign_alias = foreign_alias_dir / "alias.db"
    os.link(foreign_gen, foreign_alias)

    # Acquire one stored spelling against the healthy selector (raw cache beside selector, store untouched).
    state_dir = tmp_path / "state"
    spellings = _write_spellings(tmp_path / "spellings.txt", ["ішим"])
    monkeypatch.setattr(mod, "_requests_transport", lambda _ua: _ishym_handler)
    monkeypatch.setattr(mod.time, "sleep", lambda _seconds: None)
    assert main(["run", "--spellings-file", str(spellings), "--state-dir", str(state_dir), "--db", str(sel)]) == EXIT_OK
    capsys.readouterr()

    sel_gen_before_bytes = sel_gen_before.read_bytes()
    sel_receipt_before = generations.receipt_path(sel_gen_before).read_bytes()
    wal_gen_bytes = wal_gen.read_bytes()
    foreign_gen_bytes = foreign_gen.read_bytes()

    # Case 1a: healthy DELETE selector via explicit --db publishes a new generation and leaves the previous one byte-identical.
    code = main(["parse", "--state-dir", str(state_dir), "--db", str(sel)])
    captured = capsys.readouterr()
    assert code == EXIT_OK, captured.err
    assert "Traceback" not in captured.err
    sel_gen_after = sel.resolve()
    assert sel_gen_after != sel_gen_before
    assert sel_gen_before.read_bytes() == sel_gen_before_bytes
    assert generations.receipt_path(sel_gen_before).read_bytes() == sel_receipt_before
    after_receipt = generations.read_receipt(sel_gen_after)
    assert after_receipt is not None and after_receipt["state"] == "published"
    assert after_receipt["previous"] == sel_gen_before.name
    assert sel_gen_after.read_bytes()[18:20] == b"\x01\x01"
    with closing(open_readonly(sel)) as conn:
        rows = conn.execute(
            "SELECT homonym_index, canonical_headword FROM ulif_dictua_entries "
            "WHERE normalized_query = 'ішим' ORDER BY homonym_index"
        ).fetchall()
    assert [tuple(row) for row in rows] == [(1, "Іши́м"), (2, "Іши́м")]

    # Case 1b: healthy DELETE selector via LU_SOURCES_DB (no --db) also publishes a new generation.
    sel2, sel2_gen_before = make_store(tmp_path / "healthy-env")
    sel2_state = tmp_path / "state-env"
    assert main(["run", "--spellings-file", str(spellings), "--state-dir", str(sel2_state), "--db", str(sel2)]) == EXIT_OK
    capsys.readouterr()
    sel2_gen_before_bytes = sel2_gen_before.read_bytes()
    sel2_receipt_before = generations.receipt_path(sel2_gen_before).read_bytes()
    monkeypatch.setenv("LU_SOURCES_DB", str(sel2))
    try:
        code_env = main(["parse", "--state-dir", str(sel2_state)])
        captured_env = capsys.readouterr()
    finally:
        monkeypatch.delenv("LU_SOURCES_DB", raising=False)
    assert code_env == EXIT_OK, captured_env.err
    assert "Traceback" not in captured_env.err
    sel2_gen_after = sel2.resolve()
    assert sel2_gen_after != sel2_gen_before
    assert sel2_gen_before.read_bytes() == sel2_gen_before_bytes
    assert generations.receipt_path(sel2_gen_before).read_bytes() == sel2_receipt_before
    after_env_receipt = generations.read_receipt(sel2_gen_after)
    assert after_env_receipt is not None and after_env_receipt["state"] == "published"
    assert after_env_receipt["previous"] == sel2_gen_before.name

    # Cases 2-4: legacy WAL selector, own-generation alias, and foreign alias refuse with named errors, no traceback,
    # for both the explicit --db form and the LU_SOURCES_DB form.
    for target_path, expected_reason in (
        (wal_sel, "selected_generation_legacy_wal"),
        (own_alias, "generation_named_directly"),
        (foreign_alias, "store_alias"),
    ):
        rc = main(["parse", "--state-dir", str(state_dir), "--db", str(target_path)])
        out = capsys.readouterr()
        assert rc == EXIT_USAGE, f"--db {target_path}: expected EXIT_USAGE, got {rc}"
        assert expected_reason in out.err, f"--db {target_path}: expected {expected_reason!r} in stderr, got {out.err!r}"
        assert "Traceback" not in out.err

        monkeypatch.setenv("LU_SOURCES_DB", str(target_path))
        try:
            rc_env = main(["parse", "--state-dir", str(state_dir)])
            out_env = capsys.readouterr()
        finally:
            monkeypatch.delenv("LU_SOURCES_DB", raising=False)
        assert rc_env == EXIT_USAGE, f"LU_SOURCES_DB={target_path}: expected EXIT_USAGE, got {rc_env}"
        assert expected_reason in out_env.err, (
            f"LU_SOURCES_DB={target_path}: expected {expected_reason!r} in stderr, got {out_env.err!r}"
        )
        assert "Traceback" not in out_env.err
    assert wal_gen.read_bytes() == wal_gen_bytes
    assert foreign_gen.read_bytes() == foreign_gen_bytes
    assert sel.resolve() == sel_gen_after

    # F1: staging/shadow without explicit --db must refuse instead of publishing to LU_SOURCES_DB.
    for role in ("staging", "shadow"):
        monkeypatch.setenv("LU_SOURCES_DB", str(sel))
        try:
            rc_role = main(["parse", "--state-dir", str(state_dir), "--db-role", role])
            out_role = capsys.readouterr()
        finally:
            monkeypatch.delenv("LU_SOURCES_DB", raising=False)
        assert rc_role == EXIT_USAGE
        assert "requires explicit --db" in out_role.err
        assert "Traceback" not in out_role.err
    assert sel.resolve() == sel_gen_after

    # F2: documented relative --db path publishes on a healthy scratch store; traversal/URI stay refused.
    sel3, sel3_gen_before = make_store(tmp_path / "healthy-rel")
    sel3_state = tmp_path / "state-rel"
    assert main(["run", "--spellings-file", str(spellings), "--state-dir", str(sel3_state), "--db", str(sel3)]) == EXIT_OK
    capsys.readouterr()
    monkeypatch.chdir(sel3.parent.parent)
    rel_selector = os.path.join("data", topology.SELECTOR_NAME)
    rc_rel = main(["parse", "--state-dir", str(sel3_state), "--db", rel_selector])
    out_rel = capsys.readouterr()
    assert rc_rel == EXIT_OK, out_rel.err
    assert sel3.resolve() != sel3_gen_before
    for bad_rel, expected_bad in (
        (os.path.join("data", "..", "data", topology.SELECTOR_NAME), "invalid_target"),
        (f"file:{rel_selector}", "uri_override"),
    ):
        rc_bad = main(["parse", "--state-dir", str(sel3_state), "--db", bad_rel])
        out_bad = capsys.readouterr()
        assert rc_bad == EXIT_USAGE
        assert expected_bad in out_bad.err

    # F3 & F4: standalone --db-role staging --create-db creates 0600 WAL DB (coexists with pinned reader)
    # and preserves existing file permissions on subsequent runs.
    standalone_dir = tmp_path / "standalone"
    standalone_dir.mkdir()
    standalone = standalone_dir / "stage.db"
    standalone_state = tmp_path / "state-standalone"
    assert main(["run", "--spellings-file", str(spellings), "--state-dir", str(standalone_state), "--db", str(standalone)]) == EXIT_OK
    capsys.readouterr()
    old_umask = os.umask(0o022)
    try:
        rc_create = main(
            ["parse", "--state-dir", str(standalone_state), "--db", str(standalone), "--db-role", "staging", "--create-db"]
        )
        out_create = capsys.readouterr()
    finally:
        os.umask(old_umask)
    assert rc_create == EXIT_OK, out_create.err
    assert standalone.stat().st_mode & 0o777 == 0o600
    assert standalone.read_bytes()[18:20] == b"\x02\x02"
    with closing(open_readonly(standalone, isolation_level=None)) as pinned:
        pinned.execute("BEGIN")
        assert pinned.execute("SELECT COUNT(*) FROM ulif_dictua_entries").fetchone()[0] == 2
        rc_pinned = main(
            ["parse", "--state-dir", str(standalone_state), "--db", str(standalone), "--db-role", "staging"]
        )
        out_pinned = capsys.readouterr()
        assert rc_pinned == EXIT_OK, out_pinned.err
        pinned.execute("COMMIT")
    # Pre-existing standalone file mode is preserved (never re-chmodded).
    old_umask = os.umask(0o027)
    try:
        existing_standalone = standalone_dir / "existing.db"
        with closing(sqlite3.connect(existing_standalone)) as seed_existing:
            seed_existing.execute("CREATE TABLE t (x INT)")
            seed_existing.commit()
        existing_mode_before = existing_standalone.stat().st_mode & 0o777
        assert existing_mode_before == 0o640
        rc_existing = main(
            ["parse", "--state-dir", str(standalone_state), "--db", str(existing_standalone), "--db-role", "staging"]
        )
        out_existing = capsys.readouterr()
        assert rc_existing == EXIT_OK, out_existing.err
        assert existing_standalone.stat().st_mode & 0o777 == existing_mode_before
    finally:
        os.umask(old_umask)
