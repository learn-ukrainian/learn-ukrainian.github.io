"""Helpers for bounded slovnyk.me dictionary lookups.

The project deliberately does not bulk-crawl slovnyk.me. The helpers here
support explicit per-word lookup plus a small SQLite table for curated
verification snapshots / URL references.
"""

from __future__ import annotations

import datetime as dt
import html
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

import requests

try:
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection

    from scripts.audit.sum11_sovietization_scan import classify_entry
    from scripts.lib.request_identity import build_user_agent
except ModuleNotFoundError as exc:
    # Script execution puts the script directory on sys.path, so the
    # top-level package is absent (exc.name == "scripts"). Any other
    # import failure must propagate.
    if exc.name != "scripts":
        raise
    _scripts_dir = Path(__file__).resolve().parents[1]
    if str(_scripts_dir) not in sys.path:
        sys.path.insert(0, str(_scripts_dir))
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection  # type: ignore[no-redef]

    from audit.sum11_sovietization_scan import classify_entry  # type: ignore[no-redef]
    from lib.request_identity import build_user_agent  # type: ignore[no-redef]

SLOVNYK_ME_BASE = "https://slovnyk.me"
DEFAULT_USER_AGENT = build_user_agent(
    "learn-ukrainian-slovnyk-me",
    "1.0",
    "noncommercial educational verification",
    "issue 1715",
)

# Canonical slugs are taken from https://slovnyk.me/ direct dictionary links.
SLOVNYK_ME_DICTS: dict[str, str] = {
    "newsum": "Словник української мови у 20 томах (СУМ-20)",
    "sum": "Словник української мови в 11 томах (СУМ-11)",
    "vts": "Великий тлумачний словник сучасної української мови",
    "hrinchenko": "Словник української мови Грінченка",
    "holoskevych": "Правописний словник Голоскевича (1929)",
    "obsolete_words": "Словник застарілих та маловживаних слів",
    "bukovina": "Українська літературна мова на Буковині",
    "franko": "Словник з творів Івана Франка",
    "literary_encyclopedia": "Українська літературна енциклопедія",
    "slang_lviv": "Лексикон львівський: поважно і на жарт",
    "slang": "Словник жарґонної лексики української мови",
    "slang_modern": "Словник сучасного українського сленгу",
    "synonyms_karavansky": "Словник синонімів Караванського",
    "synonyms": "Словник синонімів української мови",
    "phraseology": "Фразеологічний словник української мови",
    "proverbs": "Приповідки або українсько-народня філософія",
    "davydov": "«Як ми говоримо» Антоненка-Давидовича",
    "khreshchatyk": "«Уроки державної мови» з газети «Хрещатик»",
    "linguistic_norm": "Літературне слововживання",
    "voloschak": "Неправильно-правильно",
    "orthography": "Орфографічний словник української мови",
    "orthoepy": "Орфоепічний словник української мови",
    "foreign_melnychuk": "Словник іншомовних слів Мельничука",
    "foreign_shtepa": "Словник чужослів Павла Штепи",
    "polukr": "Польсько-український словник",
    "ukrpol": "Українсько-польський словник",
    "engukr": "Англо-український словник",
    "ukreng": "Українсько-англійський словник",
    "rusukr": "Російсько-український словник",
    "ukrrus": "Українсько-російський словник",
}

SLOVNYK_ME_DICT_ALIASES: dict[str, str] = {
    "antonenko": "davydov",
    "karavansky": "synonyms_karavansky",
    "ukrlit_ency": "literary_encyclopedia",
    "khreshchatyk_lessons": "khreshchatyk",
    "eng_ukr": "engukr",
    "ukr_eng": "ukreng",
    "rus_ukr": "rusukr",
    "ukr_rus": "ukrrus",
    "pol_ukr": "polukr",
    "ukr_pol": "ukrpol",
}

DEFAULT_SLOVNYK_ME_DICTS: tuple[str, ...] = (
    "newsum",
    "vts",
    "holoskevych",
    "obsolete_words",
    "bukovina",
    "franko",
    "slang_lviv",
)
HERITAGE_SLOVNYK_ME_DICTS: tuple[str, ...] = (
    "newsum",
    "holoskevych",
    "obsolete_words",
    "bukovina",
    "franko",
    "slang_lviv",
)
MODERN_DICTS: frozenset[str] = frozenset({"newsum", "vts"})
DIALECT_OR_HERITAGE_DICTS: frozenset[str] = frozenset(
    {"holoskevych", "obsolete_words", "bukovina", "franko", "slang_lviv", "slang", "slang_modern"}
)
RUSSIANISM_GUIDE_DICTS: frozenset[str] = frozenset({"davydov", "linguistic_norm", "voloschak"})
# Permissions-register use roles for stored rows. Every other dictionary is a
# plain reference; newsum (СУМ-20 mirror) only seeds candidate discovery, and
# sum (СУМ-11, Soviet-era) is contrast context only (never a norm or a gloss).
DICTIONARY_USE_ROLES: dict[str, str] = {"newsum": "candidate-discovery", "sum": "contrast"}
DEFAULT_USE_ROLE = "reference"
OVERLAP_BLOCKED_DICTS: dict[str, str] = {
    "sum": "query_sum20",  # СУМ-11 is closed to agents; the modern dictionary answers instead.
    "hrinchenko": "search_grinchenko_1907",
    "davydov": "search_style_guide",
    "phraseology": "search_idioms",
    "engukr": "translate_en_uk",
}
QUERY_ALIASES: dict[str, tuple[str, ...]] = {
    # User-facing spelling from #1715. slovnyk.me / СУМ-20 and regional
    # dictionaries index the Ukrainianized Polish loan as кобіта.
    "кобета": ("кобіта",),
}

SLOVNYK_ME_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS slovnyk_me_entries (
    id INTEGER PRIMARY KEY,
    query TEXT NOT NULL DEFAULT '',
    word TEXT NOT NULL,
    normalized_word TEXT NOT NULL DEFAULT '',
    dictionary_slug TEXT NOT NULL,
    dictionary_label TEXT NOT NULL DEFAULT '',
    source_type TEXT NOT NULL DEFAULT 'slovnyk_me',
    source_url TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL DEFAULT '',
    snippet TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL DEFAULT '',
    is_modern INTEGER NOT NULL DEFAULT 0,
    is_dialect INTEGER NOT NULL DEFAULT 0,
    is_russianism INTEGER NOT NULL DEFAULT 0,
    sovietization_risk INTEGER NOT NULL DEFAULT 0,
    sovietization_keywords TEXT NOT NULL DEFAULT '',
    fetched_at TEXT NOT NULL DEFAULT '',
    use_role TEXT NOT NULL DEFAULT 'reference',
    content_sha256 TEXT NOT NULL DEFAULT '',
    cache_path TEXT NOT NULL DEFAULT '',
    importer_version TEXT NOT NULL DEFAULT '',
    UNIQUE(normalized_word, dictionary_slug, source_url)
);
CREATE TABLE IF NOT EXISTS slovnyk_me_lookup_misses (
    id INTEGER PRIMARY KEY,
    query TEXT NOT NULL DEFAULT '',
    lookup_word TEXT NOT NULL,
    normalized_word TEXT NOT NULL,
    dictionary_slug TEXT NOT NULL,
    dictionary_label TEXT NOT NULL DEFAULT '',
    lookup_status TEXT NOT NULL DEFAULT 'not_found',
    http_status INTEGER NOT NULL DEFAULT 404,
    source_url TEXT NOT NULL DEFAULT '',
    fetched_at TEXT NOT NULL DEFAULT '',
    use_role TEXT NOT NULL DEFAULT 'reference',
    content_sha256 TEXT NOT NULL DEFAULT '',
    cache_path TEXT NOT NULL DEFAULT '',
    importer_version TEXT NOT NULL DEFAULT '',
    UNIQUE(normalized_word, dictionary_slug)
);
CREATE VIRTUAL TABLE IF NOT EXISTS slovnyk_me_entries_fts USING fts5(
    word,
    title,
    snippet,
    text,
    dictionary_label,
    content='slovnyk_me_entries',
    content_rowid='id',
    tokenize='unicode61'
);
CREATE TRIGGER IF NOT EXISTS slovnyk_me_entries_ai
AFTER INSERT ON slovnyk_me_entries BEGIN
    INSERT INTO slovnyk_me_entries_fts(rowid, word, title, snippet, text, dictionary_label)
    VALUES (new.id, new.word, new.title, new.snippet, new.text, new.dictionary_label);
END;
CREATE TRIGGER IF NOT EXISTS slovnyk_me_entries_ad
AFTER DELETE ON slovnyk_me_entries BEGIN
    INSERT INTO slovnyk_me_entries_fts(
        slovnyk_me_entries_fts, rowid, word, title, snippet, text, dictionary_label
    )
    VALUES ('delete', old.id, old.word, old.title, old.snippet, old.text, old.dictionary_label);
END;
CREATE TRIGGER IF NOT EXISTS slovnyk_me_entries_au
AFTER UPDATE ON slovnyk_me_entries BEGIN
    INSERT INTO slovnyk_me_entries_fts(
        slovnyk_me_entries_fts, rowid, word, title, snippet, text, dictionary_label
    )
    VALUES ('delete', old.id, old.word, old.title, old.snippet, old.text, old.dictionary_label);
    INSERT INTO slovnyk_me_entries_fts(rowid, word, title, snippet, text, dictionary_label)
    VALUES (new.id, new.word, new.title, new.snippet, new.text, new.dictionary_label);
END;
CREATE INDEX IF NOT EXISTS idx_slovnyk_me_word
    ON slovnyk_me_entries(normalized_word COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_slovnyk_me_dict
    ON slovnyk_me_entries(dictionary_slug);
CREATE INDEX IF NOT EXISTS idx_slovnyk_me_modern
    ON slovnyk_me_entries(is_modern) WHERE is_modern = 1;
CREATE INDEX IF NOT EXISTS idx_slovnyk_me_dialect
    ON slovnyk_me_entries(is_dialect) WHERE is_dialect = 1;
"""

_BLOCK_TAGS = {"p", "li", "br", "div", "h1", "h2", "h3", "small"}
_SKIP_TAGS = {"script", "style", "noscript", "template", "nav", "aside", "footer"}
_HEADING_TAGS = {"h2", "h3", "h4"}
_EXTRACT_HEADINGS = frozenset({"значення в інших словниках"})
_ARTICLE_SECTION_ALIASES = {"dictionary-acticle": "dictionary-acticle", "dictionary-article": "dictionary-acticle", "dictionary-more": "dictionary-more"}
_SPACE_RE = re.compile(r"\s+")
_ACUTE_RE = re.compile("[\u0301\u0300]")
_ARTICLE_SOURCE_END_RE = re.compile(r"Джерело:[^\n]*?на\s+Slovnyk\.me\b")
_EXTRACTS_HEADING_RE = re.compile(r"(?:^|\s)Значення в інших словниках(?:\s|$)")
_ADSBYGOOGLE_RE = re.compile(r"\s*\(adsbygoogle\s*=\s*window\.adsbygoogle[\s\S]*$")
_RAW_HTML_BOUNDARY_RE = re.compile(r"</?article\b|<section\b", re.IGNORECASE)

UNATTRIBUTABLE_BOUNDARY_NOTE = (
    "The boundary between the requested article and extracts from other dictionaries "
    "could not be found on this page, so unattributed text was omitted."
)


class SlovnykBoundaryError(RuntimeError):
    """Raised when a slovnyk.me page has no attributable article/extract boundary."""


@dataclass(frozen=True)
class SlovnykArticleExtraction:
    status: Literal["found", "empty", "unattributable"]
    text: str = ""
    headword: str = ""
    title: str = ""
    meta_description: str = ""
    reason: str = ""


class _SlovnykHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.article_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.meta_description = ""
        self._in_title = self._in_h1 = self._in_section = False
        self._article_opened = self._article_closed = self._compromised = False
        self._section_depth = self._article_depth = self._skip_depth = 0
        self._heading_buf: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr = {key.lower(): value or "" for key, value in attrs}
        if tag == "title":
            self._in_title = True
        elif tag == "meta" and attr.get("name", "").lower() == "description":
            self.meta_description = attr.get("content", "")
        if tag == "section":
            section_id = _ARTICLE_SECTION_ALIASES.get(attr.get("id", ""), attr.get("id", ""))
            if section_id == "dictionary-more" and self._article_depth > 0:
                self._compromised, self._article_depth, self._in_section, self._section_depth = True, 0, False, 0
            elif section_id == "dictionary-acticle" and not self._in_section and not self._article_opened:
                self._in_section, self._section_depth = True, 1
            elif self._in_section:
                self._section_depth += 1
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if tag == "article" and self._in_section and not self._compromised:
            if self._article_depth == 0 and self._article_closed:
                self._compromised = True
            else:
                self._article_opened = True
                self._article_depth += 1
        if self._article_depth > 0:
            if tag == "h1":
                self._in_h1 = True
            if tag in _HEADING_TAGS:
                self._heading_buf = []
            if tag in _BLOCK_TAGS:
                self.article_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title":
            self._in_title = False
        if tag in _SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if tag == "h1":
            self._in_h1 = False
        if tag in _HEADING_TAGS and self._heading_buf is not None:
            if _clean_text("".join(self._heading_buf)).casefold() in _EXTRACT_HEADINGS:
                self._compromised = True
            self._heading_buf = None
        if self._article_depth > 0 and self._skip_depth == 0:
            if tag in _BLOCK_TAGS:
                self.article_parts.append("\n")
            if tag == "article":
                self._article_depth -= 1
                if self._article_depth == 0:
                    self._article_closed = True
        if tag == "section" and self._in_section:
            self._section_depth -= 1
            if self._section_depth == 0:
                if self._article_depth > 0:
                    self._compromised, self._article_depth = True, 0
                self._in_section = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._skip_depth > 0 or self._compromised:
            return
        if self._article_depth > 0:
            self.article_parts.append(data)
            if self._heading_buf is not None:
                self._heading_buf.append(data)
        if self._in_h1:
            self.h1_parts.append(data)


def extract_article_from_html(page_html: str) -> SlovnykArticleExtraction:
    """Extract only the requested dictionary article inside its explicit HTML boundary."""
    parser = _SlovnykHTMLParser()
    parser.feed(page_html)
    parser.close()
    title = _clean_text("".join(parser.title_parts))
    if not (parser._article_opened and parser._article_closed and parser._article_depth == 0 and not parser._compromised):
        return SlovnykArticleExtraction(status="unattributable", title=title, reason="unparseable_page")
    text = _clean_text("".join(parser.article_parts))
    headword = _clean_text("".join(parser.h1_parts))
    if not text:
        return SlovnykArticleExtraction(status="empty", headword=headword, title=title)
    return SlovnykArticleExtraction(
        status="found", text=text, headword=headword, title=title,
        meta_description=clean_stored_entry_text(parser.meta_description),
    )


def clean_stored_entry_text(value: str) -> str:
    """Strip trailing slovnyk.me other-dictionary extracts from stored text on read."""
    if not value:
        return ""
    if _RAW_HTML_BOUNDARY_RE.search(value):
        extracted = extract_article_from_html(value)
        return extracted.text if extracted.status == "found" else ""
    cleaned = value
    if (m := _ARTICLE_SOURCE_END_RE.search(cleaned)) and cleaned[m.end():].strip():
        cleaned = cleaned[: m.end()].rstrip()
    if m := _EXTRACTS_HEADING_RE.search(cleaned):
        cleaned = cleaned[: m.start()].rstrip()
    if m := _ADSBYGOOGLE_RE.search(cleaned):
        cleaned = cleaned[: m.start()].rstrip()
    return cleaned


def clean_stored_entry_row(row: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a stored slovnyk.me row with trailing extracts cleaned on read."""
    cleaned = dict(row)
    orig_text = str(cleaned.get("text") or "")
    new_text = clean_stored_entry_text(orig_text)
    if orig_text and new_text != orig_text:
        cleaned["text"] = new_text
    if "snippet" in cleaned:
        orig_snippet = str(cleaned.get("snippet") or "")
        new_snippet = clean_stored_entry_text(orig_snippet)
        if orig_snippet and new_snippet != orig_snippet:
            cleaned["snippet"] = new_snippet or (_truncate(new_text, 500) if new_text else "")
    return cleaned


# Columns added after the first sources.db shipped slovnyk_me_entries.
_PROVENANCE_COLUMNS: dict[str, str] = {
    "use_role": f"TEXT NOT NULL DEFAULT '{DEFAULT_USE_ROLE}'",
    "content_sha256": "TEXT NOT NULL DEFAULT ''",
    "cache_path": "TEXT NOT NULL DEFAULT ''",
    "importer_version": "TEXT NOT NULL DEFAULT ''",
}


def ensure_slovnyk_me_schema(conn: SQLiteConnection) -> None:
    """Create the curated slovnyk.me tables and FTS index; upgrade older tables in place."""
    conn.executescript(SLOVNYK_ME_SCHEMA_SQL)
    existing = {row[1] for row in conn.execute("PRAGMA table_info(slovnyk_me_entries)")}
    for column, ddl in _PROVENANCE_COLUMNS.items():
        if column not in existing:
            conn.execute(f"ALTER TABLE slovnyk_me_entries ADD COLUMN {column} {ddl}")


def dictionary_use_role(slug: str) -> str:
    """Return the permissions-register use role for a dictionary slug or alias."""
    return DICTIONARY_USE_ROLES.get(resolve_dict_slug(slug), DEFAULT_USE_ROLE)


def normalize_word(word: str) -> str:
    """Normalize a Ukrainian headword for lookup keys."""
    normalized = html.unescape(str(word or "")).strip().lower()
    normalized = _ACUTE_RE.sub("", normalized)
    normalized = normalized.replace("’", "'").replace("`", "'")
    return _SPACE_RE.sub(" ", normalized)


def resolve_dict_slug(slug: str) -> str:
    """Return the canonical slovnyk.me dictionary slug for a slug or alias."""
    cleaned = str(slug or "").strip()
    return SLOVNYK_ME_DICT_ALIASES.get(cleaned, cleaned)


def query_variants(query: str) -> list[str]:
    """Return direct-entry lookup variants without using /search."""
    normalized = normalize_word(query)
    variants = [normalized]
    for alias in QUERY_ALIASES.get(normalized, ()):
        normalized_alias = normalize_word(alias)
        if normalized_alias not in variants:
            variants.append(normalized_alias)
    return variants


def _clean_text(value: str) -> str:
    return _SPACE_RE.sub(" ", html.unescape(value)).strip()


def _truncate(value: str, max_chars: int) -> str:
    cleaned = _clean_text(value)
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 1].rstrip() + "…"


def primary_synonym_sense_text(text: str, dict_slug: str) -> str:
    """Return only the first synonym sense group from a slovnyk.me row."""
    body = _clean_text(text)
    if resolve_dict_slug(dict_slug) == "synonyms_karavansky":
        return re.split(r";", body, maxsplit=1)[0].strip()
    body = re.split(
        r"\.\s+(?=[А-ЯІЇЄҐ][А-ЯІЇЄҐ'’ʼ\u0300\u0301-]{2,}(?:\s|\(|,))",
        body,
        maxsplit=1,
    )[0]
    body = re.split(r"\)\.\s+", body, maxsplit=1)[0]
    body = re.split(
        r"\b(?:заст|діал|жарт|зах|зневажл|книжн|підсил|рідше|розм|уроч|фам)\.\s+(?=[А-ЯІЇЄҐ])",
        body,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    return re.split(r"\s+\.\s+(?=[А-ЯІЇЄҐ])", body, maxsplit=1)[0].strip()


def _source_type(dict_slug: str, is_modern: bool, is_dialect: bool, is_russianism: bool) -> str:
    if is_russianism:
        return "usage_warning"
    if is_dialect:
        return "heritage_or_regional"
    if is_modern:
        return "modern_explanatory"
    return "dictionary"


def _classify_flags(dict_slug: str, text: str) -> tuple[bool, bool, bool, int, str]:
    lower = text.lower()
    is_modern = dict_slug in MODERN_DICTS
    is_dialect = dict_slug in DIALECT_OR_HERITAGE_DICTS or any(
        marker in lower for marker in (" діал.", " зах.", " заст.", " маловжив", "регіон", "говір", "жарґ", "львів")
    )
    is_russianism = dict_slug in RUSSIANISM_GUIDE_DICTS and any(
        marker in lower for marker in ("росіянізм", "російськ", "кальк", "неправильно", "не слід", "краще")
    )
    risk, keywords = classify_entry("", text)
    return is_modern, is_dialect, is_russianism, risk, ",".join(keywords)


def parse_entry_html(
    page_html: str,
    *,
    query: str,
    word: str,
    dict_slug: str,
    url: str,
    max_text_chars: int = 500,
    raise_on_unattributable: bool = False,
) -> dict[str, Any] | None:
    """Parse one direct slovnyk.me dictionary page into a bounded row."""
    extraction = extract_article_from_html(page_html)
    if extraction.status == "unattributable":
        if raise_on_unattributable:
            raise SlovnykBoundaryError(UNATTRIBUTABLE_BOUNDARY_NOTE)
        return None
    if extraction.status != "found":
        return None

    headword = extraction.headword or normalize_word(word)
    title = extraction.title or headword
    text = _truncate(extraction.text, max_text_chars)
    snippet = _truncate(extraction.meta_description or extraction.text, min(max_text_chars, 500))
    is_modern, is_dialect, is_russianism, risk, keywords = _classify_flags(dict_slug, text)

    return {
        "query": query,
        "word": headword,
        "normalized_word": normalize_word(headword),
        "dictionary_slug": dict_slug,
        "dictionary_label": SLOVNYK_ME_DICTS.get(dict_slug, dict_slug),
        "source_type": _source_type(dict_slug, is_modern, is_dialect, is_russianism),
        # The URL the caller requested. rel=canonical only ever fed source_url,
        # and slovnyk.me now publishes that link as http.
        "source_url": url,
        "title": title,
        "snippet": snippet,
        "text": text,
        "is_modern": is_modern,
        "is_dialect": is_dialect,
        "is_russianism": is_russianism,
        "sovietization_risk": risk,
        "sovietization_keywords": keywords,
        "fetched_at": dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
    }


def _is_cloudflare_challenge(status_code: int, text: str) -> bool:
    """Detect Cloudflare challenge/interstitial page using shared markers (#9016)."""
    try:
        from rag.source_query import is_cloudflare_challenge
    except ImportError:  # pragma: no cover - direct package import fallback
        from scripts.rag.source_query import is_cloudflare_challenge
    return is_cloudflare_challenge(status_code, text)


def fetch_entry(
    word: str,
    dict_slug: str,
    *,
    query: str | None = None,
    user_agent: str = DEFAULT_USER_AGENT,
    timeout: int = 20,
    max_text_chars: int = 500,
    raise_on_unattributable: bool = False,
) -> dict[str, Any] | None:
    """Fetch one direct slovnyk.me dictionary entry.

    This intentionally uses /dict/{slug}/{word}, not /search, because /search
    is disallowed in robots.txt.
    """
    canonical_slug = resolve_dict_slug(dict_slug)
    if canonical_slug not in SLOVNYK_ME_DICTS:
        return None
    if canonical_slug in OVERLAP_BLOCKED_DICTS:
        return None
    url = f"{SLOVNYK_ME_BASE}/dict/{canonical_slug}/{quote(word)}"
    response = requests.get(url, timeout=timeout, headers={"User-Agent": user_agent})
    if _is_cloudflare_challenge(response.status_code, response.text):
        err = requests.HTTPError(
            f"Cloudflare challenge ({response.status_code})",
            response=response,
        )
        raise err
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return parse_entry_html(
        response.text,
        query=query or word,
        word=word,
        dict_slug=canonical_slug,
        url=url,
        max_text_chars=max_text_chars,
        raise_on_unattributable=raise_on_unattributable,
    )


def fetch_entries(
    query: str,
    *,
    dictionaries: list[str] | tuple[str, ...] | None = None,
    limit: int = 10,
    user_agent: str = DEFAULT_USER_AGENT,
    timeout: int = 20,
    max_text_chars: int = 500,
    outages: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Fetch bounded direct-entry rows for a query across selected dictionaries.

    A fetch that fails (network error, timeout, HTTP 403/429/5xx — a Cloudflare challenge
    arrives as one of these) is not a negative result (#9005): when ``outages`` is given, one
    ``{"dictionary_slug", "word", "error"}`` record per failed fetch is appended to it, so a
    caller can report "unavailable" instead of "no entry". A 404 stays a real miss.
    """
    dicts = dictionaries or DEFAULT_SLOVNYK_ME_DICTS
    variants = query_variants(query)
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for slug in dicts:
        canonical_slug = resolve_dict_slug(slug)
        if canonical_slug not in SLOVNYK_ME_DICTS:
            continue
        if canonical_slug in OVERLAP_BLOCKED_DICTS:
            continue
        for variant in variants:
            try:
                row = fetch_entry(
                    variant,
                    canonical_slug,
                    query=query,
                    user_agent=user_agent,
                    timeout=timeout,
                    max_text_chars=max_text_chars,
                    raise_on_unattributable=True,
                )
            except SlovnykBoundaryError:
                if outages is not None:
                    outages.append(
                        {
                            "dictionary_slug": canonical_slug,
                            "word": variant,
                            "error": "unparseable_page",
                        }
                    )
                row = None
            except requests.RequestException as exc:
                if outages is not None:
                    status = getattr(getattr(exc, "response", None), "status_code", None)
                    outages.append(
                        {
                            "dictionary_slug": canonical_slug,
                            "word": variant,
                            "error": f"HTTP {status}" if status else type(exc).__name__,
                        }
                    )
                row = None
            if not row:
                continue
            key = (row["dictionary_slug"], row["source_url"])
            if key in seen:
                continue
            seen.add(key)
            results.append(row)
            break
        if len(results) >= limit:
            break

    results.sort(key=lambda row: score_slovnyk_row(row, query), reverse=True)
    return results[:limit]


def score_slovnyk_row(row: dict[str, Any], query: str) -> float:
    """Rank slovnyk.me rows for direct verification."""
    normalized_query = normalize_word(query)
    normalized_word = normalize_word(str(row.get("normalized_word") or row.get("word") or ""))
    score = 40.0
    if normalized_word == normalized_query or normalized_word in query_variants(normalized_query):
        score += 35.0
    elif normalized_word.startswith(normalized_query):
        score += 20.0
    if bool(row.get("is_modern")):
        score += 15.0
    if bool(row.get("is_dialect")):
        score += 18.0
    if bool(row.get("is_russianism")):
        score -= 45.0
    score -= 5.0 * int(row.get("sovietization_risk") or 0)
    return score


def db_row_values(row: dict[str, Any]) -> tuple[Any, ...]:
    """Return insert values for slovnyk_me_entries."""
    return (
        row.get("query", ""),
        row.get("word", ""),
        row.get("normalized_word") or normalize_word(str(row.get("word", ""))),
        row.get("dictionary_slug", ""),
        row.get("dictionary_label", ""),
        row.get("source_type", "slovnyk_me"),
        row.get("source_url", ""),
        row.get("title", ""),
        row.get("snippet", ""),
        row.get("text", ""),
        int(bool(row.get("is_modern"))),
        int(bool(row.get("is_dialect"))),
        int(bool(row.get("is_russianism"))),
        int(row.get("sovietization_risk") or 0),
        row.get("sovietization_keywords", ""),
        row.get("fetched_at", ""),
    )
