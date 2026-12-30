"""Smoke tests for #1715 slovnyk.me and heritage MCP backing functions."""

import os
import sqlite3
import sys
from urllib.parse import quote

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))


@pytest.fixture()
def slovnyk_sources_db(tmp_path, monkeypatch):
    from wiki import sources_db as sdb
    from wiki.slovnyk_me import db_row_values, ensure_slovnyk_me_schema, normalize_word

    db_path = tmp_path / "sources.db"
    conn = sqlite3.connect(str(db_path))
    ensure_slovnyk_me_schema(conn)
    conn.executescript(
        """
        CREATE TABLE grinchenko (
            id INTEGER PRIMARY KEY,
            word TEXT NOT NULL,
            definition TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        );
        CREATE INDEX idx_grinchenko_word ON grinchenko(word COLLATE NOCASE);

        CREATE TABLE style_guide (
            id INTEGER PRIMARY KEY,
            word TEXT NOT NULL,
            section TEXT DEFAULT '',
            text TEXT NOT NULL DEFAULT '',
            source TEXT DEFAULT ''
        );
        CREATE INDEX idx_style_word ON style_guide(word COLLATE NOCASE);

        CREATE TABLE esum_etymology_meta (
            id INTEGER PRIMARY KEY,
            lemma TEXT NOT NULL,
            vol INTEGER NOT NULL,
            page INTEGER NOT NULL,
            entry_hash TEXT NOT NULL DEFAULT '',
            etymology_text TEXT NOT NULL DEFAULT '',
            cognates TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT 'ЕСУМ'
        );
        CREATE VIRTUAL TABLE esum_etymology USING fts5(
            lemma,
            etymology_text,
            cognates,
            vol UNINDEXED,
            page UNINDEXED,
            content='esum_etymology_meta',
            content_rowid='id',
            tokenize='unicode61'
        );
        """
    )

    rows = [
        {
            "query": "блакитний",
            "word": "блакитний",
            "normalized_word": normalize_word("блакитний"),
            "dictionary_slug": "newsum",
            "dictionary_label": "Словник української мови у 20 томах (СУМ-20)",
            "source_type": "modern_explanatory",
            "source_url": "https://slovnyk.me/dict/newsum/блакитний",
            "title": "блакитний — СУМ-20",
            "snippet": "БЛАКИ́ТНИЙ, а, е. Небесно-голубого кольору; голубий.",
            "text": "БЛАКИ́ТНИЙ, а, е. Небесно-голубого кольору; голубий.",
            "is_modern": True,
            "is_dialect": False,
            "is_russianism": False,
            "sovietization_risk": 0,
            "sovietization_keywords": "",
            "fetched_at": "2026-05-05T00:00:00+00:00",
        },
        {
            "query": "кобета",
            "word": "кобіта",
            "normalized_word": normalize_word("кобіта"),
            "dictionary_slug": "slang_lviv",
            "dictionary_label": "Лексикон львівський: поважно і на жарт",
            "source_type": "heritage_or_regional",
            "source_url": "https://slovnyk.me/dict/slang_lviv/кобіта",
            "title": "кобіта — Лексикон львівський",
            "snippet": "кобі́та (кубі́та) жінка; дівчина (м, ср, ст).",
            "text": "кобі́та (кубі́та) жінка; дівчина (м, ср, ст).",
            "is_modern": False,
            "is_dialect": True,
            "is_russianism": False,
            "sovietization_risk": 0,
            "sovietization_keywords": "",
            "fetched_at": "2026-05-05T00:00:00+00:00",
        },
        {
            "query": "гаразд",
            "word": "гаразд",
            "normalized_word": normalize_word("гаразд"),
            "dictionary_slug": "newsum",
            "dictionary_label": "Словник української мови у 20 томах (СУМ-20)",
            "source_type": "modern_explanatory",
            "source_url": "https://slovnyk.me/dict/newsum/гаразд",
            "title": "гаразд — СУМ-20",
            "snippet": "ГАРА́ЗД. Уживається для вираження згоди; добре.",
            "text": "ГАРА́ЗД. Уживається для вираження згоди; добре.",
            "is_modern": True,
            "is_dialect": False,
            "is_russianism": False,
            "sovietization_risk": 0,
            "sovietization_keywords": "",
            "fetched_at": "2026-05-05T00:00:00+00:00",
        },
        {
            "query": "гаразд",
            "word": "гаразд",
            "normalized_word": normalize_word("гаразд"),
            "dictionary_slug": "hrinchenko",
            "dictionary_label": "Словник української мови Грінченка",
            "source_type": "dictionary",
            "source_url": "https://slovnyk.me/dict/hrinchenko/гаразд",
            "title": "гаразд — Грінченко on slovnyk.me",
            "snippet": "Duplicate copy that should be blocked by search_slovnyk_me.",
            "text": "Duplicate copy that should be blocked by search_slovnyk_me.",
            "is_modern": False,
            "is_dialect": False,
            "is_russianism": False,
            "sovietization_risk": 0,
            "sovietization_keywords": "",
            "fetched_at": "2026-05-05T00:00:00+00:00",
        },
        {
            "query": "радянський",
            "word": "радянський",
            "normalized_word": normalize_word("радянський"),
            "dictionary_slug": "newsum",
            "dictionary_label": "Словник української мови у 20 томах (СУМ-20)",
            "source_type": "modern_explanatory",
            "source_url": "https://slovnyk.me/dict/newsum/радянський",
            "title": "радянський — СУМ-20",
            "snippet": "РАДЯ́НСЬКИЙ. Стос. до рад, СРСР.",
            "text": "РАДЯ́НСЬКИЙ. Стос. до рад, СРСР.",
            "is_modern": True,
            "is_dialect": False,
            "is_russianism": False,
            "sovietization_risk": 1,
            "sovietization_keywords": "радянськ,срср",
            "fetched_at": "2026-05-05T00:00:00+00:00",
        },
    ]
    conn.executemany(
        """
        INSERT INTO slovnyk_me_entries (
            query, word, normalized_word, dictionary_slug, dictionary_label,
            source_type, source_url, title, snippet, text, is_modern,
            is_dialect, is_russianism, sovietization_risk,
            sovietization_keywords, fetched_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [db_row_values(row) for row in rows],
    )
    conn.execute(
        "INSERT INTO grinchenko (word, definition, source) VALUES (?, ?, ?)",
        (
            "гаразд I",
            "Гаразд нар. 1) Ладно, хорошо. 2) Хорошо.",
            "Грінченко",
        ),
    )
    conn.execute(
        """
        INSERT INTO esum_etymology_meta
            (lemma, vol, page, entry_hash, etymology_text, cognates, source)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "гаразд",
            1,
            470,
            "garage-test",
            "гаразд — псл. основа, споріднене з гараздувати.",
            '["псл."]',
            "ЕСУМ vol. 1",
        ),
    )
    conn.execute(
        """
        INSERT INTO esum_etymology(rowid, lemma, etymology_text, cognates, vol, page)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            1,
            "гаразд",
            "гаразд — псл. основа, споріднене з гараздувати.",
            '["псл."]',
            1,
            470,
        ),
    )
    conn.commit()
    conn.close()

    monkeypatch.setattr(sdb, "SOURCES_DB_PATH", db_path)
    monkeypatch.setattr(sdb, "_conn", None)
    yield db_path
    if sdb._conn is not None:
        sdb._conn.close()
        monkeypatch.setattr(sdb, "_conn", None)


def test_search_slovnyk_me_blakytnyi_returns_modern_sum20_row(slovnyk_sources_db):
    from wiki.sources_db import search_slovnyk_me

    hits = search_slovnyk_me("блакитний", live=False)

    assert hits
    assert any(hit["dictionary_slug"] == "newsum" and hit["is_modern"] for hit in hits)


def test_search_slovnyk_me_kobeta_returns_dialect_not_russianism(slovnyk_sources_db):
    from wiki.sources_db import search_slovnyk_me

    hits = search_slovnyk_me("кобета", live=False)

    assert hits
    assert any(hit["word"] == "кобіта" and hit["is_dialect"] for hit in hits)
    assert not any(hit["is_russianism"] for hit in hits)


def test_search_heritage_harazd_merges_grinchenko_slovnyk_and_esum(slovnyk_sources_db):
    from wiki.sources_db import search_heritage

    hits = search_heritage("гаразд", include_live_slovnyk=False)
    families = {hit["source_family"] for hit in hits}

    assert {"grinchenko", "slovnyk_me", "esum"}.issubset(families)
    assert all(
        hit["is_authentic_ukrainian"] for hit in hits if hit["source_family"] in {"grinchenko", "slovnyk_me", "esum"}
    )


def test_search_slovnyk_me_blocks_duplicate_local_dictionary_rows(slovnyk_sources_db):
    from wiki.sources_db import search_slovnyk_me

    assert search_slovnyk_me("гаразд", dictionaries=["hrinchenko"], live=False) == []

    hits = search_slovnyk_me("гаразд", live=False)

    assert hits
    assert not any(hit["dictionary_slug"] == "hrinchenko" for hit in hits)


def test_search_heritage_demotes_slovnyk_sovietization_risk(slovnyk_sources_db):
    from wiki.sources_db import search_heritage

    hits = search_heritage("радянський", include_live_slovnyk=False)
    slovnyk_hit = next(hit for hit in hits if hit["source_family"] == "slovnyk_me")

    assert slovnyk_hit["sovietization_risk"] == 1
    assert slovnyk_hit["score"] == 77.0


def test_parse_entry_html_accepts_corrected_dictionary_article_id():
    from wiki.slovnyk_me import parse_entry_html

    row = parse_entry_html(
        """
        <html>
          <head>
            <title>вода — тест</title>
            <link rel="canonical" href="https://slovnyk.me/dict/synonyms/вода">
          </head>
          <body>
            <section id="dictionary-article">
              <article>
                <h1>вода</h1>
                <p>вода (газована) пиття, напій; П. багатослів'я.</p>
              </article>
            </section>
          </body>
        </html>
        """,
        query="вода",
        word="вода",
        dict_slug="synonyms",
        url="https://slovnyk.me/dict/synonyms/вода",
    )

    assert row is not None
    assert row["word"] == "вода"
    assert "пиття" in row["text"]


def test_parse_entry_html_keeps_requested_https_url_when_canonical_scheme_drifts():
    """Canonical scheme drift: an http rel=canonical must not become source_url.

    parse_entry_html stored parser.canonical_url as source_url. slovnyk.me now
    publishes that link as http, so a live https fetch recorded an http URL.
    The stored source_url is the https URL the caller requested.
    """
    from wiki.slovnyk_me import parse_entry_html

    lookup = "вода"
    requested = f"https://slovnyk.me/dict/vts/{quote(lookup)}"
    row = parse_entry_html(
        """
        <html>
          <head>
            <title>вода — тест</title>
            <link rel="canonical" href="http://slovnyk.me/dict/vts/вода">
          </head>
          <body>
            <section id="dictionary-article">
              <article>
                <h1>вода</h1>
                <p>прозора рідина</p>
              </article>
            </section>
          </body>
        </html>
        """,
        query=lookup,
        word=lookup,
        dict_slug="vts",
        url=requested,
    )

    assert row is not None
    assert "прозора рідина" in row["text"]
    assert row["source_url"] == requested
    assert row["source_url"].startswith("https://")


def test_primary_synonym_sense_text_cuts_later_groups():
    from wiki.slovnyk_me import primary_synonym_sense_text

    text = "місто д. город, ур. град, (головне) столиця, центр; (портове) порт; П. посада."

    assert primary_synonym_sense_text(text, "karavansky") == ("місто д. город, ур. град, (головне) столиця, центр")


def _record_miss(db_path, word, slug):
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            "INSERT INTO slovnyk_me_lookup_misses (query, lookup_word, normalized_word, dictionary_slug) "
            "VALUES (?, ?, ?, ?)",
            (word, word, word, slug),
        )


def test_live_lookup_skips_dictionaries_with_a_recorded_404(slovnyk_sources_db, monkeypatch):
    from wiki import slovnyk_me
    from wiki.sources_db import search_slovnyk_me

    calls = []
    monkeypatch.setattr(slovnyk_me, "fetch_entries", lambda query, **kw: calls.append(kw["dictionaries"]) or [])
    _record_miss(slovnyk_sources_db, "невідомеслово", "vts")

    search_slovnyk_me("невідомеслово", dictionaries=["vts", "newsum"], live=True)
    assert calls == [["newsum"]]

    _record_miss(slovnyk_sources_db, "невідомеслово", "newsum")
    search_slovnyk_me("невідомеслово", dictionaries=["vts", "newsum"], live=True)
    assert calls == [["newsum"]]  # every requested dictionary already answered 404: no new fetch

    search_slovnyk_me("інше слово", dictionaries=["vts", "newsum"], live=True)
    assert calls[-1] == ["vts", "newsum"]


def test_heritage_rows_carry_the_slovnyk_use_role(slovnyk_sources_db):
    from wiki.sources_db import search_heritage

    with sqlite3.connect(str(slovnyk_sources_db)) as conn:
        conn.execute("UPDATE slovnyk_me_entries SET use_role = 'candidate-discovery' WHERE dictionary_slug = 'newsum'")

    rows = [
        hit for hit in search_heritage("блакитний", include_live_slovnyk=False) if hit["source_family"] == "slovnyk_me"
    ]

    assert rows
    assert {hit["use_role"] for hit in rows} == {"candidate-discovery"}


_SAVED_PAGE_WITH_EXTRACTS = """<!DOCTYPE html>
<html lang="uk">
  <head>
    <title>вигаданка — Великий тлумачний словник сучасної мови</title>
    <meta name="description" content="вигаданий опис статті.">
  </head>
  <body>
    <section id="dictionary-acticle">
      <ol class="breadcrumb hidden-print">
        <li><a href="/dict/vts">Великий тлумачний словник сучасної мови</a></li>
      </ol>
      <article>
        <h1>вигаданка</h1>
        <p>вига́данка -и, ж. 1》 Вига<u>да</u>ний пристрій для перевірки меж статті.</p>
        <div class="row"><div class="col">
          <small class="source">
            <span class="visible-print-inline">Джерело: </span>
            <span>Великий тлумачний словник сучасної української мови</span>
            <span class="visible-print-inline">на Slovnyk.me</span>
          </small>
        </div></div>
      </article>
      <nav class="hidden-print">
        <a href="/dict/vts/попередня">попередня</a>
        <a href="/dict/vts/наступна">наступна</a>
      </nav>
    </section>
    <section id="dictionary-more" class="hidden-print">
      <article>
        <h3>Значення в інших словниках</h3>
        <ol>
          <li>
            <a href="/dict/synonyms/вигаданка">вигаданка</a> —
            вигаданий синонімний ряд.
            <span class="small">Словник синонімів української мови</span>
          </li>
          <li>
            <a href="/dict/sum/вигаданка">вигаданка</a> —
            вигаданий уривок забороненого радянського словника.
            <span class="small">Словник української мови в 11 томах</span>
          </li>
        </ol>
      </article>
    </section>
    <div class="hidden-print">
      <script>(adsbygoogle = window.adsbygoogle || []).push({});</script>
    </div>
    <footer class="footer hidden-print"><p>&copy; 2026 Slovnyk.me</p></footer>
  </body>
</html>
"""


def _dummy_http_response(status_code: int, text: str):
    class _Resp:
        def __init__(self) -> None:
            self.status_code = status_code
            self.text = text

        def raise_for_status(self) -> None:
            pass

    return _Resp()


def test_slovnyk_me_lookup_and_parse_exclude_dictionary_more_extracts(monkeypatch):
    """Defect class: live slovnyk.me lookup leaks dictionary-more extracts (including СУМ-11) past the article."""
    import requests

    from rag.source_query import slovnyk_me_lookup
    from wiki.slovnyk_me import parse_entry_html

    monkeypatch.setattr(
        requests.Session,
        "get",
        lambda self, url, **kw: _dummy_http_response(200, _SAVED_PAGE_WITH_EXTRACTS),
    )

    lookup = slovnyk_me_lookup("вигаданка", "vts")
    parsed = parse_entry_html(
        _SAVED_PAGE_WITH_EXTRACTS,
        query="вигаданка",
        word="вигаданка",
        dict_slug="vts",
        url="https://slovnyk.me/dict/vts/вигаданка",
        max_text_chars=2000,
    )

    expected = (
        "вигаданка вига́данка -и, ж. 1》 Вигаданий пристрій для перевірки меж статті. "
        "Джерело: Великий тлумачний словник сучасної української мови на Slovnyk.me"
    )
    assert lookup["status"] == "found"
    assert lookup["text"] == expected
    assert parsed is not None and parsed["text"] == expected
    for forbidden in (
        "Значення в інших словниках",
        "Словник української мови в 11 томах",
        "забороненого радянського словника",
        "вигаданий синонімний ряд",
        "попередня",
        "adsbygoogle",
    ):
        assert forbidden not in lookup["text"]
        assert forbidden not in parsed["text"]


@pytest.mark.parametrize(
    "bad_html",
    [
        # No article section boundary at all (only bare h1 + trailing extracts).
        (
            "<html><body><h1>вигаданка</h1><p>вигадане тлумачення.</p>"
            "<div>Словник української мови в 11 томах — вигаданий уривок</div></body></html>"
        ),
        # Unclosed <article> running directly into <section id="dictionary-more">.
        (
            '<html><body><section id="dictionary-acticle"><article><h1>вигаданка</h1>'
            '<p>вигадане тлумачення.</p><section id="dictionary-more">'
            "<p>Словник української мови в 11 томах — вигаданий уривок</p></section>"
            "</section></body></html>"
        ),
        # Extract heading placed inside <article> with no separating boundary.
        (
            '<html><body><section id="dictionary-acticle"><article><h1>вигаданка</h1>'
            "<p>вигадане тлумачення.</p><h3>Значення в інших словниках</h3>"
            "<p>вигаданий уривок Словник української мови в 11 томах</p>"
            "</article></section></body></html>"
        ),
    ],
    ids=["no_article_section", "unclosed_article", "extracts_inside_article"],
)
def test_slovnyk_me_omits_unattributable_page_when_boundary_missing(monkeypatch, bad_html):
    """Defect class: missing article/extract boundary causes guessing and leaks unattributed text (#15186 AC-07)."""
    import requests

    from rag.source_query import slovnyk_me_lookup
    from wiki import slovnyk_me

    monkeypatch.setattr(
        requests.Session,
        "get",
        lambda self, url, **kw: _dummy_http_response(200, bad_html),
    )
    monkeypatch.setattr(slovnyk_me.requests, "get", lambda *a, **kw: _dummy_http_response(200, bad_html))

    lookup = slovnyk_me_lookup("вигаданка", "vts")
    assert lookup["status"] == "unavailable"
    assert lookup["reason"] == "unparseable_page"
    assert "text" not in lookup

    parsed = slovnyk_me.parse_entry_html(
        bad_html,
        query="вигаданка",
        word="вигаданка",
        dict_slug="vts",
        url="https://slovnyk.me/dict/vts/вигаданка",
    )
    assert parsed is None

    outages: list[dict] = []
    rows = slovnyk_me.fetch_entries("вигаданка", dictionaries=["vts"], outages=outages)
    assert rows == []
    assert outages and outages[0]["error"] == "unparseable_page"


def test_stored_slovnyk_me_rows_with_extracts_are_cleaned_on_read_without_mutating_db(slovnyk_sources_db):
    """Defect class: stored slovnyk_me_entries rows holding trailing extracts leak СУМ-11 on read (#15186 AC-06)."""
    from wiki.slovnyk_me import db_row_values, normalize_word
    from wiki.sources_db import (
        orthoepy_rows,
        search_heritage,
        search_slovnyk_me,
        search_slovnyk_me_entries_batch,
    )

    clean_vts = (
        "вигаданка вига́данка -и, ж. 1》 Вигадане значення статті. "
        "Джерело: Великий тлумачний словник сучасної української мови на Slovnyk.me"
    )
    dirty_vts = (
        clean_vts
        + " попередня наступна Значення в інших словниках вигаданка — вигаданий уривок "
        "Словник української мови в 11 томах (adsbygoogle = window.adsbygoogle || []).push({});"
    )
    dirty_orthoepy = (
        "вигаданка вига́данка. "
        "Значення в інших словниках вигаданка — вигаданий уривок Словник української мови в 11 томах"
    )

    with sqlite3.connect(str(slovnyk_sources_db)) as conn:
        for slug, label, raw_text in (
            ("vts", "Великий тлумачний словник сучасної української мови", dirty_vts),
            ("holoskevych", "Правописний словник Голоскевича (1929)", dirty_vts),
            ("orthoepy", "Орфоепічний словник української мови", dirty_orthoepy),
        ):
            conn.execute(
                """
                INSERT INTO slovnyk_me_entries (
                    query, word, normalized_word, dictionary_slug, dictionary_label,
                    source_type, source_url, title, snippet, text, is_modern,
                    is_dialect, is_russianism, sovietization_risk,
                    sovietization_keywords, fetched_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                db_row_values({
                    "query": "вигаданка",
                    "word": "вигаданка",
                    "normalized_word": normalize_word("вигаданка"),
                    "dictionary_slug": slug,
                    "dictionary_label": label,
                    "source_type": "modern_explanatory" if slug == "vts" else "dictionary",
                    "source_url": f"https://slovnyk.me/dict/{slug}/вигаданка",
                    "title": f"вигаданка — {slug}",
                    "snippet": raw_text,
                    "text": raw_text,
                    "is_modern": slug == "vts",
                    "is_dialect": slug == "holoskevych",
                    "is_russianism": False,
                    "sovietization_risk": 0,
                    "sovietization_keywords": "",
                    "fetched_at": "2026-05-05T00:00:00+00:00",
                }),
            )

    search_hits = search_slovnyk_me("вигаданка", dictionaries=["vts"], live=False)
    assert len(search_hits) == 1
    assert search_hits[0]["text"] == clean_vts
    assert search_hits[0]["snippet"] == clean_vts

    batch_hits = search_slovnyk_me_entries_batch(["вигаданка"], dictionaries=["vts"])
    assert batch_hits["вигаданка"][0]["text"] == clean_vts

    heritage_hits = [
        h for h in search_heritage("вигаданка", include_live_slovnyk=False) if h["source_family"] == "slovnyk_me"
    ]
    assert heritage_hits and all("11 томах" not in h["text"] and "Значення в інших словниках" not in h["text"] for h in heritage_hits)

    ortho_hits = orthoepy_rows("вигаданка")
    assert ortho_hits and ortho_hits[0]["text"] == "вигаданка вига́данка."

    # Read-only guarantee: the stored database rows themselves were not modified.
    with sqlite3.connect(str(slovnyk_sources_db)) as conn:
        stored_text = conn.execute(
            "SELECT text FROM slovnyk_me_entries WHERE normalized_word = 'вигаданка' AND dictionary_slug = 'vts'"
        ).fetchone()[0]
    assert stored_text == dirty_vts


def test_article_naming_sum11_or_quoting_shared_author_stays_complete(monkeypatch, slovnyk_sources_db):
    """Defect class: naive keyword filtering corrupts a legitimate article that names СУМ-11 (#15186 AC-08)."""
    import requests

    from rag.source_query import slovnyk_me_lookup
    from wiki.slovnyk_me import db_row_values, normalize_word, parse_entry_html
    from wiki.sources_db import search_slovnyk_me

    article_body = (
        "вигаданий-термін Хоч слово вигаданий-термін 11-томний Словник української мови (СУМ-11) "
        "не подає як застаріле, автор Іван Вигаданий уживав його у значенні зразка. "
        "Джерело: «Уроки державної мови» з газети «Хрещатик» на Slovnyk.me"
    )
    page_html = """<!DOCTYPE html>
    <html><body>
      <section id="dictionary-acticle">
        <article>
          <h1>вигаданий-термін</h1>
          <p>Хоч слово вигаданий-термін 11-томний Словник української мови (СУМ-11)
          не подає як застаріле, автор Іван Вигаданий уживав його у значенні зразка.</p>
          <small class="source">Джерело: «Уроки державної мови» з газети «Хрещатик» на Slovnyk.me</small>
        </article>
      </section>
      <section id="dictionary-more">
        <article>
          <h3>Значення в інших словниках</h3>
          <ol><li><a href="/dict/sum/x">вигаданий-термін</a> — вигаданий чужий уривок
          <span class="small">Словник української мови в 11 томах</span></li></ol>
        </article>
      </section>
      <footer></footer>
    </body></html>"""

    monkeypatch.setattr(requests.Session, "get", lambda self, url, **kw: _dummy_http_response(200, page_html))
    lookup = slovnyk_me_lookup("вигаданий-термін", "khreshchatyk")
    parsed = parse_entry_html(
        page_html,
        query="вигаданий-термін",
        word="вигаданий-термін",
        dict_slug="khreshchatyk",
        url="https://slovnyk.me/dict/khreshchatyk/вигаданий-термін",
        max_text_chars=2000,
    )
    assert lookup["status"] == "found" and lookup["text"] == article_body
    assert parsed is not None and parsed["text"] == article_body
    assert "вигаданий чужий уривок" not in lookup["text"]

    with sqlite3.connect(str(slovnyk_sources_db)) as conn:
        conn.execute(
            """
            INSERT INTO slovnyk_me_entries (
                query, word, normalized_word, dictionary_slug, dictionary_label,
                source_type, source_url, title, snippet, text, is_modern,
                is_dialect, is_russianism, sovietization_risk,
                sovietization_keywords, fetched_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            db_row_values({
                "query": "вигаданий-термін",
                "word": "вигаданий-термін",
                "normalized_word": normalize_word("вигаданий-термін"),
                "dictionary_slug": "khreshchatyk",
                "dictionary_label": "«Уроки державної мови» з газети «Хрещатик»",
                "source_type": "dictionary",
                "source_url": "https://slovnyk.me/dict/khreshchatyk/вигаданий-термін",
                "title": "вигаданий-термін",
                "snippet": article_body,
                "text": article_body,
                "is_modern": False,
                "is_dialect": False,
                "is_russianism": False,
                "sovietization_risk": 0,
                "sovietization_keywords": "",
                "fetched_at": "2026-05-05T00:00:00+00:00",
            }),
        )

    stored_hits = search_slovnyk_me("вигаданий-термін", dictionaries=["khreshchatyk"], live=False)
    assert len(stored_hits) == 1
    assert stored_hits[0]["text"] == article_body
