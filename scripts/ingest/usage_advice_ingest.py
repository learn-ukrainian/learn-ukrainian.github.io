#!/usr/bin/env python3
"""Incremental ingest and word/usage-pair extractor for Ukrainian usage sources.

Supported sources:
1. Glavcom «Мовне питання» (Olha Vasylieva column archive)
   Source: https://glavcom.ua/specprojects/movne_pytannya.html
2. Мова – ДНК нації (mova.ua / ukr-mova.in.ua)
   Source: https://ukr-mova.in.ua/

Features:
- Honest identifying User-Agent by default with CLI override
- Immediate circuit-breaker stop on HTTP 403 (does not retry or corrupt state)
- Exponential backoff on HTTP 429 and 5xx, respecting Retry-After headers
- Incremental mode (default) compares fetched HTML with the stored SHA-256
  and extracts pairs only for new or changed articles
- Full fidelity: untruncated raw HTML, article text, content SHA-256, and metadata
- Structured usage-advice pair extraction with linguistic reasoning and provenance
- Summary JSON export for downstream lexicon review and UNLP dataset integration
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import datetime as dt
import email.utils
import hashlib
import json
import logging
import math
import re
import signal
import sqlite3
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from enum import StrEnum
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

try:
    import scripts  # binds the product roots for the installed release
except ModuleNotFoundError:  # run by path: put the repository root on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import scripts  # noqa: F401  (binds the product roots for the installed release)

from scripts.lib.request_identity import build_user_agent

logger = logging.getLogger("usage_advice_ingest")

DEFAULT_USER_AGENT = build_user_agent(
    "learn-ukrainian-usage-ingest",
    "1.0",
    "noncommercial educational research",
    plus_contact=False,
)

DEFAULT_MOVNE_DB = Path("data/movne_pytannya.db")
DEFAULT_MOVAUA_DB = Path("data/movaua.db")

MOVNE_AUTHOR = "Ольга Васильєва, редакторка та мовознавиця, колонка «Мовне питання» (Главком)"
MOVAUA_CREDIT = "Мова – ДНК нації (ukr-mova.in.ua)"
MOVAUA_SOURCE_ID = "movaua_ukr_mova"

# Exit codes following repository standards
EXIT_OK = 0
EXIT_USAGE_ERROR = 2
EXIT_HTTP_403_FORBIDDEN = 3
EXIT_PARSE_ERROR = 4
EXIT_HTTP_SERVER_ERROR = 5

_STOP_REQUESTED = False


def _sig_handler(signum: int, frame: Any) -> None:  # pragma: no cover
    global _STOP_REQUESTED
    logger.info("Signal %s received; finishing current item before graceful exit...", signum)
    _STOP_REQUESTED = True


def interruptible_sleep(seconds: float, step: float = 0.2) -> None:
    """Sleep in small intervals, honoring _STOP_REQUESTED immediately."""
    global _STOP_REQUESTED
    remaining = max(0.0, seconds)
    while remaining > 0:
        if _STOP_REQUESTED:
            raise UsageAdviceIngestError("Operation interrupted by user or supervisor.")
        chunk = min(remaining, step)
        time.sleep(chunk)
        remaining -= chunk
    if _STOP_REQUESTED:
        raise UsageAdviceIngestError("Operation interrupted by user or supervisor.")


class UsageAdviceIngestError(Exception):
    """Base exception for usage advice ingest errors."""


class AccessDeniedError(UsageAdviceIngestError):
    """Raised when an endpoint returns HTTP 403 Forbidden."""


class RateLimitOrServerError(UsageAdviceIngestError):
    """Raised when rate limits (429) or server errors (5xx) exhaust retries."""


class SourceChoice(StrEnum):
    MOVNE = "movne_pytannya"
    MOVAUA = "movaua"
    ALL = "all"


CONSUMER_SOURCES = {"movne": SourceChoice.MOVNE, "mova_ua": SourceChoice.MOVAUA}


@dataclasses.dataclass(slots=True)
class IngestStats:
    source: str
    total_manifest: int = 0
    cached_existing: int = 0
    fetched_new: int = 0
    pairs_extracted: int = 0
    errors: int = 0
    interrupted: bool = False
    changed: int = 0
    unchanged: int = 0


# ---------------------------------------------------------------------------
# HTTP & Retry Utilities
# ---------------------------------------------------------------------------


def parse_retry_after(header_val: str | None) -> float | None:
    """Parse standard HTTP Retry-After header (seconds or HTTP date)."""
    if not header_val or not header_val.strip():
        return None
    val = header_val.strip()
    if val.isascii() and val.isdecimal():
        return float(val)
    try:
        parsed_date = email.utils.parsedate_to_datetime(val)
        if parsed_date is not None:
            now = dt.datetime.now(dt.UTC)
            delta = (parsed_date - now).total_seconds()
            return max(0.0, delta)
    except Exception:
        pass
    return None


def polite_get(
    session: requests.Session,
    url: str,
    *,
    user_agent: str | None = None,
    headers: dict[str, str] | None = None,
    delay: float = 1.0,
    max_retries: int = 3,
    retry_backoff: float = 2.0,
    timeout: float = 20.0,
    sleep_fn: Callable[[float], None] = interruptible_sleep,
    max_redirects: int = 5,
) -> requests.Response:
    """Perform polite HTTP GET with 403 circuit breaker, 429/5xx backoff, and redirect guard.

    - Immediately raises AccessDeniedError on HTTP 403 (never retries).
    - Backs off exponentially on HTTP 429 / 5xx, respecting Retry-After and minimum base delay.
    - Honors graceful termination signal via interruptible sleep.
    - Disallows automated redirects (allow_redirects=False) to prevent SSRF and validates on-host targets.
    """
    global _STOP_REQUESTED
    if _STOP_REQUESTED:
        raise UsageAdviceIngestError("Operation interrupted by user or supervisor.")

    req_headers = dict(headers or {})
    if user_agent:
        req_headers["User-Agent"] = user_agent
    elif "User-Agent" not in req_headers and hasattr(session, "headers") and "User-Agent" in session.headers:
        req_headers["User-Agent"] = session.headers["User-Agent"]

    current_url = url
    redirect_count = 0
    attempt = 0
    parsed_orig = urllib.parse.urlsplit(url)

    while True:
        if _STOP_REQUESTED:
            raise UsageAdviceIngestError("Operation interrupted by user or supervisor.")

        try:
            kwargs: dict[str, Any] = {"timeout": timeout, "allow_redirects": False}
            if req_headers:
                kwargs["headers"] = req_headers
            resp = session.get(current_url, **kwargs)
        except requests.RequestException as exc:
            if attempt >= max_retries:
                raise RateLimitOrServerError(
                    f"Network error requesting {current_url} after {max_retries} retries: {exc}"
                ) from exc
            base_delay = max(delay, 1.0)
            wait_s = base_delay * (retry_backoff**attempt)
            logger.warning("Network error on %s: %s; retrying in %.1fs", current_url, exc, wait_s)
            sleep_fn(wait_s)
            attempt += 1
            continue

        # Handle HTTP redirects explicitly with security boundary checks
        if resp.status_code in (301, 302, 303, 307, 308) and "Location" in resp.headers:
            loc = resp.headers["Location"]
            target_url = urllib.parse.urljoin(current_url, loc)
            parsed_target = urllib.parse.urlsplit(target_url)
            target_scheme = (parsed_target.scheme or "").lower()
            target_host = (parsed_target.hostname or "").lower()
            orig_host = (parsed_orig.hostname or "").lower()
            target_port = parsed_target.port
            orig_port = parsed_orig.port

            if target_scheme not in ("http", "https"):
                raise UsageAdviceIngestError(f"Unsafe redirect scheme refused: {target_url}")
            if not target_host or target_host != orig_host:
                raise UsageAdviceIngestError(f"Off-host redirect refused: {url} -> {target_url}")
            if target_port != orig_port:
                raise UsageAdviceIngestError(f"Off-host redirect refused (port mismatch): {url} -> {target_url}")
            if parsed_target.username or parsed_target.password:
                raise UsageAdviceIngestError(f"Redirect with userinfo refused: {target_url}")
            redirect_count += 1
            if redirect_count > max_redirects:
                raise UsageAdviceIngestError(f"Too many redirects for {url} (> {max_redirects})")
            logger.info("Following on-host redirect: %s -> %s", current_url, target_url)
            current_url = target_url
            continue

        if resp.status_code == 200:
            raw_resp_url = getattr(resp, "url", None)
            resp_url = raw_resp_url if isinstance(raw_resp_url, str) and raw_resp_url else current_url
            parsed_resp = urllib.parse.urlsplit(resp_url)
            resp_scheme = (parsed_resp.scheme or "").lower()
            resp_host = (parsed_resp.hostname or "").lower()
            orig_host = (parsed_orig.hostname or "").lower()
            if resp_scheme not in ("http", "https"):
                raise UsageAdviceIngestError(f"Unsafe response scheme refused: {resp_url}")
            if not resp_host or resp_host != orig_host or parsed_resp.port != parsed_orig.port:
                raise UsageAdviceIngestError(f"Off-host redirect refused: {url} -> {resp_url}")
            if delay > 0:
                sleep_fn(delay)
            return resp

        if resp.status_code == 403:
            logger.error("HTTP 403 Forbidden received for %s. Circuit-breaker stopping.", current_url)
            raise AccessDeniedError(f"HTTP 403 Forbidden for {current_url}")

        if resp.status_code == 429 or 500 <= resp.status_code < 600:
            if attempt >= max_retries:
                raise RateLimitOrServerError(f"HTTP {resp.status_code} for {current_url} after {max_retries} retries.")
            retry_after = parse_retry_after(resp.headers.get("Retry-After"))
            base_delay = max(delay, 1.0)
            if retry_after is not None and retry_after > 60.0:
                raise RateLimitOrServerError(f"HTTP {resp.status_code} for {current_url}: Retry-After exceeds 60s.")
            wait_s = max(retry_after or 0.0, base_delay * (retry_backoff**attempt))
            logger.warning(
                "HTTP %s for %s; retrying in %.1fs (attempt %d/%d)",
                resp.status_code,
                current_url,
                wait_s,
                attempt + 1,
                max_retries,
            )
            sleep_fn(wait_s)
            attempt += 1
            continue

        # For 404 or other 4xx client errors, return without retry
        if delay > 0:
            sleep_fn(delay)
        return resp


# ---------------------------------------------------------------------------
# Schema Management
# ---------------------------------------------------------------------------


def ensure_movne_schema(conn: sqlite3.Connection) -> None:
    """Create schema for Glavcom «Мовне питання»."""
    with conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS movne_pytannya_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                issue_number INTEGER NOT NULL,
                title TEXT NOT NULL,
                date TEXT NOT NULL,
                description TEXT NOT NULL,
                raw_html TEXT NOT NULL,
                article_text TEXT NOT NULL,
                content_sha256 TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                error_status TEXT DEFAULT ''
            );
        """)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(movne_pytannya_issues)").fetchall()]
        if "error_status" not in cols:
            conn.execute("ALTER TABLE movne_pytannya_issues ADD COLUMN error_status TEXT DEFAULT ''")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS movne_word_pairs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                issue_id INTEGER NOT NULL,
                issue_number INTEGER NOT NULL,
                question_num INTEGER NOT NULL,
                reader_name TEXT NOT NULL,
                question_raw TEXT NOT NULL,
                questioned_form TEXT NOT NULL,
                verdict_form TEXT NOT NULL,
                verdict_type TEXT NOT NULL,
                reasoning TEXT NOT NULL,
                url TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (issue_id) REFERENCES movne_pytannya_issues(id) ON DELETE CASCADE
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movne_issues_url ON movne_pytannya_issues(url);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movne_pairs_issue ON movne_word_pairs(issue_number);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movne_pairs_issue_id ON movne_word_pairs(issue_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movne_pairs_questioned ON movne_word_pairs(questioned_form);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movne_pairs_verdict ON movne_word_pairs(verdict_form);")


def ensure_movaua_schema(conn: sqlite3.Connection) -> None:
    """Create schema for Мова – ДНК нації (mova.ua / ukr-mova.in.ua)."""
    with conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS movaua_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                section TEXT NOT NULL,
                title TEXT NOT NULL,
                date TEXT,
                image_url TEXT,
                image_alt TEXT,
                raw_html TEXT NOT NULL,
                article_text TEXT NOT NULL,
                content_sha256 TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                error_status TEXT DEFAULT ''
            );
        """)
        cols = [r[1] for r in conn.execute("PRAGMA table_info(movaua_articles)").fetchall()]
        if "error_status" not in cols:
            conn.execute("ALTER TABLE movaua_articles ADD COLUMN error_status TEXT DEFAULT ''")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS movaua_usage_pairs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id INTEGER NOT NULL,
                url TEXT NOT NULL,
                category TEXT NOT NULL,
                questioned_form TEXT,
                recommended_form TEXT,
                pair_type TEXT NOT NULL,
                reasoning TEXT NOT NULL,
                source_title TEXT NOT NULL,
                credit TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (article_id) REFERENCES movaua_articles(id) ON DELETE CASCADE
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movaua_articles_url ON movaua_articles(url);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movaua_articles_section ON movaua_articles(section);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movaua_pairs_article ON movaua_usage_pairs(article_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movaua_pairs_questioned ON movaua_usage_pairs(questioned_form);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_movaua_pairs_recommended ON movaua_usage_pairs(recommended_form);")


# ---------------------------------------------------------------------------
# Extraction Logic
# ---------------------------------------------------------------------------


def _contains_token(text: str, token: str) -> bool:
    """Check if token appears as a whole word or phrase in text, respecting Ukrainian letters, apostrophes, and hyphens."""
    norm_text = re.sub(r"['’ʼ]", "'", text).lower()
    norm_tok = re.sub(r"['’ʼ]", "'", token).strip(' «"“”».,:;!?-').lower()
    if not norm_tok:
        return False
    pattern = rf"(?<![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:{re.escape(norm_tok)})(?![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])"
    return bool(re.search(pattern, norm_text, re.IGNORECASE))


def _is_negated_token(text: str, token: str) -> bool:
    """Check if token is directly negated in text (e.g. 'не квиток', 'а не квиток', 'і не білет')."""
    norm_ctx = re.sub(r"['’ʼ]", "'", text).lower()
    norm_tgt = re.sub(r"['’ʼ]", "'", token).strip(' «"“”».,:;!?-').lower()
    if not norm_tgt:
        return False
    pat = rf"(?<![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:не|а\s+не|і\s+не|ані|замість)\s+«?{re.escape(norm_tgt)}(?![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])"
    return bool(re.search(pat, norm_ctx, re.IGNORECASE))


def _parse_contrastive_verdict(text: str) -> tuple[str, str] | None:
    """Detect 'не X, а Y' or 'Y, а не X' contrastive recommendations.

    Handles lead-ins like 'Правильно:', 'Для мене правильно:', per-word quotes
    like 'не «X», а «Y»', and returns (questioned_form, recommended_form) or None.
    """
    clean = text.strip()
    m_cue = re.search(
        r"(?<![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:правильно|варто|слід|треба|краще|вжива(?:ти|йте|ємо|ється)|казати|кажемо|писати|пиш(?:емо|іть))(?![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:\s+(?:писати|казати|вживати|слово|вираз|конструкцію|форму))?[:\s—–-]+(.+)$",
        clean,
        re.IGNORECASE,
    )
    if m_cue:
        clean = m_cue.group(1).strip()

    candidates: list[tuple[int, str, str]] = []

    # Pattern 0: Paired / multi-negation:
    #   - "ані X, ані Y, а Z" -> ("X / Y", "Z")
    #   - "ані X, ані Y [не підходять]" -> ("X / Y", "")
    #   - "не X, а не Y, а Z" -> ("X / Y", "Z")
    #   - "не X, а не Y" -> ("X / Y", "")
    #   - "не X і/та не Y, а Z" -> ("X / Y", "Z")
    #   - "не X і/та не Y" -> ("X / Y", "")
    pat_0 = (
        r"(?<![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:не|ані)\s+«?([^»,.\n!?]+?)»?\s*"
        r"(?:,\s*а\s+не\s+|\s+(?:і|та|ані)\s+не\s+|,\s*ані\s+)«?([^»,.\n!?]+?)»?"
        r"(?:\s*(?:—|–|-)?\s*не\s+(?:підход(?:ить|ять)|вжива(?:ється|ються)|є\s+[а-яА-ЯєіїґЄІЇҐ]+|нормативн[іа]|можна|кажуть|пишуть))?"
        r"(?:,\s*(?:а|але)\s+(?:вживайте\s+|казати\s+|писати\s+)?«?([^».\n!?]+)»?|(?=[.,;!\n]|$))"
    )
    m0 = re.search(pat_0, clean, re.IGNORECASE)
    if m0:
        q1 = m0.group(1).strip(' «"“”».,;!?-')
        q2 = m0.group(2).strip(' «"“”».,;!?-')
        raw_r = m0.group(3)
        r = raw_r.strip(' «"“”».,;!?-') if raw_r else ""
        if r:
            r = re.split(r",\s+(?:бо|оскільки|тому що|адже|якщо|а\s+не)\b", r, flags=re.IGNORECASE)[0].strip(
                ' «"“”».,;!?-',
            )
        if q1 and q2 and not re.search(r"^(?:не|ані)\b", r, re.IGNORECASE):
            candidates.append((m0.start(), f"{q1} / {q2}", r))

    # Pattern 1: [не|ані] X, а/але [вживайте...] Y
    pat_1 = r"(?:(?<![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:не|ані)\s+«?([^»,\n.!?]+?)»?,\s*(?:а|але)\s+(?:вживайте\s+|казати\s+|писати\s+)?«?([^»\n.!?]+?)»?)(?:[.,;!\n]|$)"
    m1 = re.search(pat_1, clean, re.IGNORECASE)
    if m1:
        q = m1.group(1).strip(' «"“”».,;!?-')
        r = m1.group(2).strip(' «"“”».,;!?-')
        if r:
            r = re.split(r",\s+(?:бо|оскільки|тому що|адже|якщо|а\s+не)\b", r, flags=re.IGNORECASE)[0].strip(
                ' «"“”».,;!?-',
            )
        if q and r and not re.search(r"^(?:не|ані)\b", r, re.IGNORECASE):
            candidates.append((m1.start(), q, r))

    # Pattern 2a: Quoted «Y», а не «X» anywhere
    pat_2a = r"«([^»\n.!?]+)»,\s*а\s+не\s+«([^»\n.!?]+)»"
    m2a = re.search(pat_2a, clean, re.IGNORECASE)
    if m2a:
        r = m2a.group(1).strip(' «"“”».,;!?-')
        q = m2a.group(2).strip(' «"“”».,;!?-')
        if r:
            r = re.split(r",\s+(?:бо|оскільки|тому що|адже|якщо|а\s+не)\b", r, flags=re.IGNORECASE)[0].strip(
                ' «"“”».,;!?-',
            )
        if re.search(r"\s+(?:і|та|ані)\s+не\s+", q, re.IGNORECASE):
            parts = re.split(r"\s+(?:і|та|ані)\s+не\s+", q, flags=re.IGNORECASE)
            q = " / ".join(p.strip(' «"“”».,;!?-') for p in parts if p.strip(' «"“”».,;!?-'))
        if q and r and not re.search(r"^(?:не|ані)\b", r, re.IGNORECASE):
            candidates.append((m2a.start(), q, r))

    # Pattern 2b: Y, а не X from start of clean text
    pat_2b = r"^(«?[^»\n.!?:]+?»?),\s*а\s+не\s+«?([^»\n.!?]+?)»?(?:[.,;!\n]|$)"
    m2b = re.search(pat_2b, clean, re.IGNORECASE)
    if m2b:
        r = m2b.group(1).strip(' «"“”».,;!?-')
        q = m2b.group(2).strip(' «"“”».,;!?-')
        if r:
            r = re.split(r",\s+(?:бо|оскільки|тому що|адже|якщо|а\s+не)\b", r, flags=re.IGNORECASE)[0].strip(
                ' «"“”».,;!?-',
            )
        if re.search(r"\s+(?:і|та|ані)\s+не\s+", q, re.IGNORECASE):
            parts = re.split(r"\s+(?:і|та|ані)\s+не\s+", q, flags=re.IGNORECASE)
            q = " / ".join(p.strip(' «"“”».,;!?-') for p in parts if p.strip(' «"“”».,;!?-'))
        if q and r and not re.search(r"^(?:не|ані)\b", r, re.IGNORECASE):
            candidates.append((m2b.start(), q, r))

    if not candidates:
        return None

    # Sorting key:
    # 1. Prefer candidates with non-empty recommendation (r != '') over empty recommendation (r == '')
    # 2. Earliest start position in clean text
    candidates.sort(key=lambda c: (0 if c[2] else 1, c[0]))
    best = candidates[0]
    return best[1], best[2]


def extract_movne_word_pairs(
    issue_number: int,
    url: str,
    raw_html: str,
    *,
    created_at: str | None = None,
) -> list[dict[str, Any]]:
    """Parse questions and answers from Glavcom «Мовне питання» article HTML."""
    soup = BeautifulSoup(raw_html, "html.parser")
    body = (
        soup.find("div", class_="post_text")
        or soup.find("div", class_="art_body_uniq")
        or soup.find("article")
        or soup.find("div", class_="article_content")
        or soup.body
    )
    if not body:
        return []

    timestamp = created_at or dt.datetime.now(dt.UTC).isoformat()

    # Robust question marker discovery: handles headings and <p> markers whether direct or in wrapper divs
    # Find all elements in document order
    all_elements = body.find_all(["h2", "h3", "h4", "p"])
    question_sections: list[tuple[int, list[str]]] = []
    current_q_num: int | None = None
    current_paragraphs: list[str] = []

    for el in all_elements:
        txt = el.get_text().strip()
        if not txt:
            continue

        m_marker = None
        if el.name in ("h2", "h3", "h4", "p"):
            # Only match standalone numeric/bullet question markers like "• 1 •", "•1•", "№ 1", "1."
            m_marker = re.match(r"^[•*·–—\-]?\s*(?:№\s*)?(\d+)\s*[•*·–—\-.]?$", txt)

        if m_marker:
            if current_q_num is not None and current_paragraphs:
                question_sections.append((current_q_num, current_paragraphs))
            current_q_num = int(m_marker.group(1))
            current_paragraphs = []
        elif el.name == "p" and current_q_num is not None and el.find_parent("p") is None:
            # Skip a paragraph that is contained in an enclosing <p> (a sub-element)
            current_paragraphs.append(txt)

    if current_q_num is not None and current_paragraphs:
        question_sections.append((current_q_num, current_paragraphs))

    pairs: list[dict[str, Any]] = []

    for q_num, paragraphs in question_sections:
        if not paragraphs:
            continue
        q_text = paragraphs[0]
        ans_parts = paragraphs[1:]
        if not ans_parts:
            continue

        # Extract reader name and clean question prefixes
        reader = ""
        question_body = q_text
        if ":" in q_text:
            parts = q_text.split(":", 1)
            candidate = parts[0].strip()
            # Strip question lead-ins first (e.g. "питання від Петра" -> "Петра")
            cleaned_candidate = re.sub(
                r"^(?:запитує|питає|запитання\s+від|питання\s+від|допис\s+від)\s+",
                "",
                candidate,
                flags=re.IGNORECASE,
            ).strip()
            is_prefix = bool(
                re.search(
                    r"^(?:як\s+правильно|чи\s+правильно|чи\s+можна|скажіть|підкажіть|поясніть|питання|запитання|увага|довідка)\b",
                    cleaned_candidate,
                    re.IGNORECASE,
                )
            )
            if not is_prefix and len(cleaned_candidate) < 80 and not cleaned_candidate.endswith("?"):
                reader = cleaned_candidate
                question_body = parts[1].strip()

        # Parse verdict from answer
        first_ans = ans_parts[0]
        verdict_type = "advice"
        verdict_form = ""
        questioned_form = ""

        def _clean_verdict(raw: str) -> str:
            # Strip trailing explanation clauses (", бо...", ", оскільки...", etc.), but not conjunctions like ", а також"
            truncated = re.split(r",\s+(?:бо|оскільки|тому що|адже|а\s+не|якщо)\b", raw, flags=re.IGNORECASE)[0]
            # Strip trailing unclosed parenthesis clause, preserving balanced parentheses inside alternatives
            truncated = re.sub(r"\s*\([^)]*$", "", truncated)
            return truncated.strip(' «"“”».;,—–-')

        # Check for contrastive verdict first in the entire first answer (e.g. "не «X», а «Y»" or "Y, а не X")
        contrastive = _parse_contrastive_verdict(first_ans)
        if contrastive:
            q_cand, r_cand = contrastive
            if r_cand:
                verdict_form = _clean_verdict(r_cand)
                verdict_type = "preferred"
                questioned_form = _clean_verdict(q_cand)
            else:
                verdict_form = ""
                verdict_type = "incorrect"
                questioned_form = _clean_verdict(q_cand)

        pos_cues: list[str] = []
        neg_cues: list[str] = []
        if not contrastive and not verdict_form:
            for m in re.finditer(
                r"(?<![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:(не\s+)?(правильно|неправильно|варто|слід|треба))(?![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:\s+(?:писати|казати|вживати))?[:\s—–-]+([^.!\n]+)",
                first_ans,
                re.IGNORECASE,
            ):
                has_ne = bool(m.group(1))
                cue_word = m.group(2).lower()
                payload = _clean_verdict(m.group(3))
                if has_ne or cue_word == "неправильно":
                    neg_cues.append(payload)
                else:
                    pos_cues.append(payload)

            if pos_cues:
                verdict_form = pos_cues[0]
                verdict_type = "preferred"
                if neg_cues and not questioned_form:
                    questioned_form = neg_cues[0]
            elif neg_cues:
                verdict_form = neg_cues[0]
                verdict_type = "incorrect"

        first_ans_lower = first_ans.lower()
        if not contrastive and not verdict_form:
            if "обидві" in first_ans_lower or "обидва" in first_ans_lower or "і так, і так" in first_ans_lower:
                verdict_type = "both_valid"
                verdict_form = _clean_verdict(first_ans)
            elif (
                "не є суржиком" in first_ans_lower
                or "не є росіянізмом" in first_ans_lower
                or "не росіянізм" in first_ans_lower
            ):
                verdict_type = "not_russianism"
                verdict_form = _clean_verdict(first_ans)
        elif verdict_type != "preferred" and ("неправильно" in first_ans_lower or "не варто" in first_ans_lower):
            verdict_type = "incorrect"

        # Determine questioned / contrastive form
        quotes = re.findall(r"[«\"“]([^»\"”]+)[»\"”]", question_body)

        if not questioned_form:
            if len(quotes) == 2:
                q1, q2 = quotes[0].strip(), quotes[1].strip()
                if verdict_type == "preferred" and verdict_form:
                    q1_in = _contains_token(verdict_form, q1) or _contains_token(q1, verdict_form)
                    q2_in = _contains_token(verdict_form, q2) or _contains_token(q2, verdict_form)
                    if q1_in and not q2_in:
                        questioned_form = q2
                    elif q2_in and not q1_in:
                        questioned_form = q1
                    else:
                        questioned_form = f"{q1} чи {q2}"
                elif not verdict_form:
                    q1_in = _contains_token(first_ans, q1)
                    q2_in = _contains_token(first_ans, q2)
                    if q1_in and not q2_in:
                        verdict_form = q1
                        verdict_type = "preferred"
                        questioned_form = q2
                    elif q2_in and not q1_in:
                        verdict_form = q2
                        verdict_type = "preferred"
                        questioned_form = q1
                    else:
                        questioned_form = f"{q1} чи {q2}"
                else:
                    questioned_form = f"{q1} чи {q2}"
            elif len(quotes) == 1:
                questioned_form = quotes[0].strip()
            elif quotes:
                questioned_form = ", ".join(quotes[:3])
            elif " чи " in question_body:
                m_chi = re.search(r"([А-Яа-яЄєІіЇїҐґ'’ʼ\-]+)\s+чи\s+([А-Яа-яЄєІіЇїҐґ'’ʼ\-]+)", question_body)
                if m_chi:
                    w1, w2 = m_chi.group(1).strip(), m_chi.group(2).strip()
                    if verdict_type == "preferred" and verdict_form:
                        w1_in = _contains_token(verdict_form, w1) or _contains_token(w1, verdict_form)
                        w2_in = _contains_token(verdict_form, w2) or _contains_token(w2, verdict_form)
                        if w1_in and not w2_in:
                            questioned_form = w2
                        elif w2_in and not w1_in:
                            questioned_form = w1
                        else:
                            questioned_form = f"{w1} чи {w2}"
                    elif not verdict_form:
                        w1_in = _contains_token(first_ans, w1)
                        w2_in = _contains_token(first_ans, w2)
                        if w1_in and not w2_in:
                            verdict_form = w1
                            verdict_type = "preferred"
                            questioned_form = w2
                        elif w2_in and not w1_in:
                            verdict_form = w2
                            verdict_type = "preferred"
                            questioned_form = w1
                        else:
                            questioned_form = f"{w1} чи {w2}"
                    else:
                        questioned_form = f"{w1} чи {w2}"

        if not questioned_form and neg_cues:
            questioned_form = neg_cues[0]

        if not questioned_form:
            questioned_form = question_body[:60].strip()

        if not contrastive and not verdict_form and quotes:
            for q in quotes:
                if _contains_token(first_ans, q) and q != questioned_form:
                    verdict_form = q
                    break

        if not contrastive and not verdict_form:
            verdict_form = first_ans.split(".")[0].strip()[:80]

        reasoning = "\n\n".join(ans_parts)

        pairs.append(
            {
                "issue_number": issue_number,
                "question_num": q_num,
                "reader_name": reader,
                "question_raw": q_text,
                "questioned_form": questioned_form,
                "verdict_form": verdict_form,
                "verdict_type": verdict_type,
                "reasoning": reasoning,
                "url": url,
                "created_at": timestamp,
            }
        )

    return pairs


def clean_movaua_title(title: str) -> str:
    """Strip site branding suffix from title."""
    return re.sub(r"\s*\|\s*Мова\s*[-–—]?\s*ДНК\s*нації.*$", "", title, flags=re.IGNORECASE).strip()


def extract_movaua_usage_pairs(
    article_id: int,
    url: str,
    section: str,
    title: str,
    image_alt: str,
    article_text: str,
    *,
    created_at: str | None = None,
) -> list[dict[str, Any]]:
    """Extract structured usage-advice pairs from mova.ua article content."""
    pairs: list[dict[str, Any]] = []
    timestamp = created_at or dt.datetime.now(dt.UTC).isoformat()
    clean_t = clean_movaua_title(title)
    category = section.split("/")[-1] if "/" in section else section

    sec = section.lower()

    # Helper to check if body explicitly recommends one of the parts
    def _find_body_recommendation(p1: str, p2: str, text: str) -> tuple[str, str]:
        # 1. First, check if text has a contrastive recommendation:
        # e.g. "не «квиток», а «білет»", "білет, а не квиток", "не квиток і не білет, а талон"
        contrastive = _parse_contrastive_verdict(text)
        if contrastive:
            q_cand, r_cand = contrastive
            p1_is_q = _contains_token(q_cand, p1) or _contains_token(p1, q_cand)
            p2_is_q = _contains_token(q_cand, p2) or _contains_token(p2, q_cand)
            p1_is_r = _contains_token(r_cand, p1) or _contains_token(p1, r_cand)
            p2_is_r = _contains_token(r_cand, p2) or _contains_token(p2, r_cand)

            if p1_is_q and p2_is_q:
                return f"{p1} / {p2}", r_cand
            if p1_is_q and not p2_is_q:
                return p1, r_cand if p2_is_r else (r_cand or p2)
            if p2_is_q and not p1_is_q:
                return p2, r_cand if p1_is_r else (r_cand or p1)
            if p1_is_r and not p2_is_r:
                return p2, p1
            if p2_is_r and not p1_is_r:
                return p1, p2

        pos_cues: list[str] = []
        neg_cues: list[str] = []
        for m in re.finditer(
            r"(?<![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:(не\s+)?(правильно|неправильно|варто|слід|треба))(?![а-яА-ЯєіїґЄІЇҐa-zA-Z0-9'\-])(?:\s+(?:писати|казати|вживати))?[:\s—–-]+([^.!?\n]+)",
            text,
            re.IGNORECASE,
        ):
            has_ne = bool(m.group(1))
            cue_word = m.group(2).lower()
            payload = m.group(3).strip(' «"“”».;,—–-')
            if has_ne or cue_word == "неправильно":
                neg_cues.append(payload)
            else:
                pos_cues.append(payload)

        for rec in pos_cues:
            c = _parse_contrastive_verdict(rec)
            if c:
                q_c, r_c = c
                p1_in_q = _contains_token(q_c, p1) or _contains_token(p1, q_c)
                p2_in_q = _contains_token(q_c, p2) or _contains_token(p2, q_c)
                if p1_in_q and p2_in_q:
                    return f"{p1} / {p2}", r_c
                if p1_in_q:
                    return p1, r_c
                if p2_in_q:
                    return p2, r_c

            p1_neg = _is_negated_token(rec, p1)
            p2_neg = _is_negated_token(rec, p2)
            p1_in = _contains_token(rec, p1)
            p2_in = _contains_token(rec, p2)

            # Both negated: e.g. "не квиток і не білет, а талон" or "ані квиток, ані білет"
            if p1_neg and p2_neg:
                m_alt = re.search(r",\s*(?:а|але)\s+(?:вживайте\s+|казати\s+|писати\s+)?«?([^».,;!\n]+)»?", rec)
                if m_alt:
                    alt = m_alt.group(1).strip(' «"“”».,;!?-')
                    return f"{p1} / {p2}", alt
                return f"{p1} / {p2}", ""

            # Only p1 negated
            if p1_neg and not p2_neg:
                if p2_in:
                    return p1, p2
                m_alt = re.search(r",\s*(?:а|але)\s+(?:вживайте\s+|казати\s+|писати\s+)?«?([^».,;!\n]+)»?", rec)
                if m_alt:
                    alt = m_alt.group(1).strip(' «"“”».,;!?-')
                    return p1, alt
                return p1, p2

            # Only p2 negated
            if p2_neg and not p1_neg:
                if p1_in:
                    return p2, p1
                m_alt = re.search(r",\s*(?:а|але)\s+(?:вживайте\s+|казати\s+|писати\s+)?«?([^».,;!\n]+)»?", rec)
                if m_alt:
                    alt = m_alt.group(1).strip(' «"“”».,;!?-')
                    return p2, alt
                return p2, p1

            # Neither negated, simple positive recommendation
            if p1_in and not p2_in:
                return p2, p1
            if p2_in and not p1_in:
                return p1, p2

        return f"{p1} / {p2}", ""

    # 1. Anti-surzhyk
    if any(k in sec for k in ("surzh", "суржик")):
        m = re.match(r"^([^?]+?)\s+чи\s+([^?]+?)(?:\?|$)", clean_t, re.IGNORECASE)
        if m:
            part1 = m.group(1).strip()
            part2 = m.group(2).strip()
            p1_alt = _contains_token(image_alt, part1) if image_alt else False
            p2_alt = _contains_token(image_alt, part2) if image_alt else False
            if p2_alt and not p1_alt:
                q_form, r_form = part1, part2
            elif p1_alt and not p2_alt:
                q_form, r_form = part2, part1
            else:
                q_form, r_form = _find_body_recommendation(part1, part2, article_text)

            pairs.append(
                {
                    "article_id": article_id,
                    "url": url,
                    "category": category,
                    "questioned_form": q_form,
                    "recommended_form": r_form,
                    "pair_type": "anti_surzhyk",
                    "reasoning": article_text or clean_t,
                    "source_title": clean_t,
                    "credit": MOVAUA_CREDIT,
                    "created_at": timestamp,
                }
            )
        else:
            q_form = ""
            r_form = image_alt or clean_t
            m_calque = re.search(r"«([^»]+?)\s*—\s*калька»", article_text)
            if m_calque:
                q_form = m_calque.group(1).strip()
            pairs.append(
                {
                    "article_id": article_id,
                    "url": url,
                    "category": category,
                    "questioned_form": q_form,
                    "recommended_form": r_form,
                    "pair_type": "anti_surzhyk",
                    "reasoning": article_text or clean_t,
                    "source_title": clean_t,
                    "credit": MOVAUA_CREDIT,
                    "created_at": timestamp,
                }
            )

    # 2. Paronyms
    elif any(k in sec for k in ("paronim", "paronym", "паронім")):
        clean_t_no_note = re.sub(r"\s*\([^)]*\)\s*$", "", clean_t).strip()
        m = re.match(r"^([^?.]+?)\s+і\s+([^?.]+?)(?:[.?]|$)", clean_t_no_note, re.IGNORECASE)
        if m:
            w1 = re.sub(r"\s*\([^)]*\)\s*$", "", m.group(1)).strip()
            w2 = re.sub(r"\s*\([^)]*\)\s*$", "", m.group(2)).strip()
            pairs.append(
                {
                    "article_id": article_id,
                    "url": url,
                    "category": category,
                    "questioned_form": f"{w1} / {w2}",
                    "recommended_form": f"{w1} / {w2}",
                    "pair_type": "paronym",
                    "reasoning": article_text or clean_t,
                    "source_title": clean_t,
                    "credit": MOVAUA_CREDIT,
                    "created_at": timestamp,
                }
            )
        else:
            pairs.append(
                {
                    "article_id": article_id,
                    "url": url,
                    "category": category,
                    "questioned_form": "",
                    "recommended_form": image_alt or clean_t,
                    "pair_type": "paronym",
                    "reasoning": article_text or clean_t,
                    "source_title": clean_t,
                    "credit": MOVAUA_CREDIT,
                    "created_at": timestamp,
                }
            )

    # 3. Orthography
    elif any(k in sec for k in ("orfo", "орфограф", "правопис", "pravopys")):
        m = re.match(r"^([^?]+?)\s+чи\s+([^?]+?)(?:\?|$)", clean_t, re.IGNORECASE)
        if m:
            part1 = m.group(1).strip()
            part2 = m.group(2).strip()
            p1_alt = _contains_token(image_alt, part1) if image_alt else False
            p2_alt = _contains_token(image_alt, part2) if image_alt else False
            if p1_alt and not p2_alt:
                q_form, r_form = part2, part1
            elif p2_alt and not p1_alt:
                q_form, r_form = part1, part2
            else:
                q_form, r_form = _find_body_recommendation(part1, part2, article_text)
            pairs.append(
                {
                    "article_id": article_id,
                    "url": url,
                    "category": category,
                    "questioned_form": q_form,
                    "recommended_form": r_form,
                    "pair_type": "orthography",
                    "reasoning": article_text or clean_t,
                    "source_title": clean_t,
                    "credit": MOVAUA_CREDIT,
                    "created_at": timestamp,
                }
            )
        else:
            pairs.append(
                {
                    "article_id": article_id,
                    "url": url,
                    "category": category,
                    "questioned_form": "",
                    "recommended_form": image_alt or clean_t,
                    "pair_type": "orthography",
                    "reasoning": article_text or clean_t,
                    "source_title": clean_t,
                    "credit": MOVAUA_CREDIT,
                    "created_at": timestamp,
                }
            )

    # 4. Stress
    elif any(k in sec for k in ("nagolos", "naholos", "наголос", "stress")):
        m = re.search(r"«([^»]+)»", clean_t)
        word = m.group(1).strip() if m else clean_t
        pairs.append(
            {
                "article_id": article_id,
                "url": url,
                "category": category,
                "questioned_form": word,
                "recommended_form": image_alt or word,
                "pair_type": "stress",
                "reasoning": article_text or clean_t,
                "source_title": clean_t,
                "credit": MOVAUA_CREDIT,
                "created_at": timestamp,
            }
        )

    # 5. Synonyms
    elif any(k in sec for k in ("synonim", "sinonim", "sunonim", "синонім")):
        m = re.search(r"«([^»]+)»", clean_t)
        word = m.group(1).strip() if m else clean_t
        pairs.append(
            {
                "article_id": article_id,
                "url": url,
                "category": category,
                "questioned_form": word,
                "recommended_form": image_alt or word,
                "pair_type": "synonym",
                "reasoning": article_text or clean_t,
                "source_title": clean_t,
                "credit": MOVAUA_CREDIT,
                "created_at": timestamp,
            }
        )

    # 6. Idioms
    elif any(k in sec for k in ("frazeolog", "idiom", "фразеолог", "ідіом")):
        m = re.search(r"«([^»]+)»", clean_t)
        idiom = m.group(1).strip() if m else (image_alt or clean_t)
        pairs.append(
            {
                "article_id": article_id,
                "url": url,
                "category": category,
                "questioned_form": "",
                "recommended_form": idiom,
                "pair_type": "idiom",
                "reasoning": article_text or clean_t,
                "source_title": clean_t,
                "credit": MOVAUA_CREDIT,
                "created_at": timestamp,
            }
        )

    # 7. General rule advice
    else:
        pairs.append(
            {
                "article_id": article_id,
                "url": url,
                "category": category,
                "questioned_form": "",
                "recommended_form": image_alt or clean_t,
                "pair_type": "rule_advice",
                "reasoning": article_text or clean_t,
                "source_title": clean_t,
                "credit": MOVAUA_CREDIT,
                "created_at": timestamp,
            }
        )

    return pairs


# ---------------------------------------------------------------------------
# Manifest Discovery
# ---------------------------------------------------------------------------


def discover_movne_manifest(
    session: requests.Session,
    *,
    pages: list[str] | None = None,
    delay: float = 1.0,
    max_retries: int = 3,
    retry_backoff: float = 2.0,
    user_agent: str = DEFAULT_USER_AGENT,
    sleep_fn: Callable[[float], None] = interruptible_sleep,
) -> list[dict[str, Any]]:
    """Discover all issues from Glavcom archive index pages.

    Enforces host allowlist (glavcom.ua) and parses true issue numbers from title/URL.
    """
    target_pages = pages or [
        "https://glavcom.ua/specprojects/movne_pytannya.html",
        "https://glavcom.ua/specprojects/movne_pytannya/p2.html",
    ]

    raw_items: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    for p_url in target_pages:
        resp = polite_get(
            session,
            p_url,
            delay=delay,
            max_retries=max_retries,
            retry_backoff=retry_backoff,
            user_agent=user_agent,
            sleep_fn=sleep_fn,
        )
        if resp.status_code != 200:
            logger.warning("Failed to fetch archive page %s (HTTP %s)", p_url, resp.status_code)
            continue
        soup = BeautifulSoup(resp.text, "html.parser")
        for a in soup.find_all("div", class_="article_story_list"):
            title_div = a.find("div", class_="article_title")
            link = title_div.find("a") if title_div else None
            desc_div = a.find("div", class_="article_description")
            date_div = a.find("div", class_="article_date")
            if not link:
                continue
            href = link.get("href", "")
            if not href.startswith("http"):
                href = urllib.parse.urljoin("https://glavcom.ua", href)

            # Enforce host allowlist
            parsed = urllib.parse.urlparse(href)
            if parsed.netloc.lower() not in ("glavcom.ua", "www.glavcom.ua"):
                continue

            if href in seen_urls:
                continue
            seen_urls.add(href)

            raw_title = link.get_text().strip()
            raw_items.append(
                {
                    "url": href,
                    "title": raw_title,
                    "description": desc_div.get_text().strip() if desc_div else "",
                    "date": date_div.get_text().strip() if date_div else "",
                }
            )

    # Chronological numbering / true issue numbers
    ordered: list[dict[str, Any]] = []
    for idx, item in enumerate(reversed(raw_items), 1):
        c = dict(item)
        # Attempt to extract true issue number from title or URL
        m_title = re.search(r"(?:випуск|№|#)\s*(?:№\s*)?(\d+)", c["title"], re.IGNORECASE)
        m_url = re.search(r"[-_/](?:vypusk|vyusk|issue|n)?(\d+)\.html", c["url"], re.IGNORECASE)
        if m_title:
            c["issue_number"] = int(m_title.group(1))
        elif m_url:
            c["issue_number"] = int(m_url.group(1))
        else:
            c["issue_number"] = idx
        ordered.append(c)
    if not ordered:
        raise UsageAdviceIngestError("Glavcom archive discovery returned no issues.")
    return ordered


def discover_movaua_manifest(
    session: requests.Session,
    *,
    sitemap_url: str = "https://ukr-mova.in.ua/sitemap.xml",
    delay: float = 1.0,
    max_retries: int = 3,
    retry_backoff: float = 2.0,
    user_agent: str = DEFAULT_USER_AGENT,
    sleep_fn: Callable[[float], None] = interruptible_sleep,
) -> list[dict[str, Any]]:
    """Discover URLs from mova.ua sitemap, supporting nested sitemap indexes."""
    all_urls: set[str] = set()
    visited_sitemaps: set[str] = set()
    to_visit: list[str] = [sitemap_url]

    while to_visit:
        cur_sm = to_visit.pop(0)
        if cur_sm in visited_sitemaps:
            continue
        visited_sitemaps.add(cur_sm)

        resp = polite_get(
            session,
            cur_sm,
            delay=delay,
            max_retries=max_retries,
            retry_backoff=retry_backoff,
            user_agent=user_agent,
            sleep_fn=sleep_fn,
        )
        if resp.status_code != 200:
            continue

        try:
            root = ET.fromstring(resp.content)
            # 1. Nested sitemap index elements
            sitemaps = root.findall(
                ".//{http://www.sitemaps.org/schemas/sitemap/0.9}sitemap/{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
            )
            if not sitemaps:
                sitemaps = root.findall(".//sitemap/loc")
            for sm in sitemaps:
                sm_text = (sm.text or "").strip()
                if sm_text and sm_text not in visited_sitemaps:
                    parsed_sm = urllib.parse.urlsplit(sm_text)
                    if parsed_sm.netloc == "ukr-mova.in.ua" and sm_text.startswith("https://"):
                        to_visit.append(sm_text)
                    else:
                        logger.warning("Ignoring off-host or non-https child sitemap: %s", sm_text)

            # 2. URL loc elements
            url_locs = root.findall(
                ".//{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
            )
            if not url_locs:
                url_locs = root.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
            if not url_locs:
                url_locs = root.findall(".//url/loc")

            for loc in url_locs:
                text = (loc.text or "").strip()
                if text and text.startswith("https://ukr-mova.in.ua/") and not text.endswith(".xml"):
                    all_urls.add(text)
        except ET.ParseError as e:
            logger.warning("Error parsing sitemap XML (%s): %s", cur_sm, e)

    # Filter out RSS and non-content endpoints
    clean_urls: list[dict[str, Any]] = []
    for u in sorted(all_urls):
        if "/rss" in u or u.endswith("/policy") or u.endswith("/policy/"):
            continue
        rel = u.replace("https://ukr-mova.in.ua/", "").strip("/")
        parts = rel.split("/")
        sec = parts[0] if parts and parts[0] else "root"
        if sec == "library" and len(parts) > 1:
            sec = f"library/{parts[1]}"
        clean_urls.append({"url": u, "section": sec})

    if not clean_urls:
        raise UsageAdviceIngestError("mova.ua sitemap discovery returned no articles.")
    return clean_urls


# ---------------------------------------------------------------------------
# Ingest Runners
# ---------------------------------------------------------------------------


def _pending_articles(
    items: list[dict[str, Any]],
    stored: dict[str, tuple[str, str]],
    *,
    incremental: bool,
    retry_errors: bool,
    limit: int | None,
) -> list[dict[str, Any]]:
    pending = []
    seen = set()
    for item in items:
        url = item["url"]
        if url in seen:
            continue
        seen.add(url)
        sha, error = stored.get(url, ("", ""))
        if incremental and not retry_errors and error and (not sha or error == "http_403"):
            continue
        pending.append(item)
    if limit is not None and limit >= 0:
        if incremental:
            # Keep limited runs able to discover new pages even with a large archive.
            pending.sort(key=lambda item: bool(stored.get(item["url"], ("", ""))[0]))
        return pending[:limit]
    return pending


@contextlib.contextmanager
def _article_transaction(conn) -> Iterator[None]:
    """Read the current revision and write the article and pairs atomically."""
    # The savepoint also scopes writes for connections using SQLite autocommit.
    with conn:
        conn.execute("SAVEPOINT usage_advice_article")
        try:
            yield
        except BaseException:
            conn.execute("ROLLBACK TO usage_advice_article")
            raise
        finally:
            conn.execute("RELEASE usage_advice_article")


def ingest_movne_pytannya(
    conn: sqlite3.Connection,
    *,
    session: requests.Session | None = None,
    manifest: list[dict[str, Any]] | None = None,
    incremental: bool = True,
    retry_errors: bool = False,
    limit: int | None = None,
    delay: float = 1.5,
    max_retries: int = 3,
    retry_backoff: float = 2.0,
    user_agent: str = DEFAULT_USER_AGENT,
    sleep_fn: Callable[[float], None] = interruptible_sleep,
    _stats: IngestStats | None = None,
) -> IngestStats:
    """Ingest Glavcom «Мовне питання» issues and extract pairs."""
    global _STOP_REQUESTED
    ensure_movne_schema(conn)

    sess = session or requests.Session()
    if hasattr(sess, "headers"):
        sess.headers["User-Agent"] = user_agent

    items = (
        manifest
        if manifest is not None
        else discover_movne_manifest(
            sess,
            delay=delay,
            max_retries=max_retries,
            retry_backoff=retry_backoff,
            user_agent=user_agent,
            sleep_fn=sleep_fn,
        )
    )
    stored = {
        url: (sha, error)
        for url, sha, error in conn.execute("SELECT url, content_sha256, error_status FROM movne_pytannya_issues")
    }
    stats = _stats if _stats is not None else IngestStats(SourceChoice.MOVNE)
    stats.total_manifest = len(items)
    stats.cached_existing = sum(bool(sha or (error and not retry_errors)) for sha, error in stored.values())
    pending = _pending_articles(items, stored, incremental=incremental, retry_errors=retry_errors, limit=limit)

    for item in pending:
        if _STOP_REQUESTED:
            break

        url = item["url"]
        issue_number = item["issue_number"]

        try:
            resp = polite_get(
                sess,
                url,
                user_agent=user_agent,
                delay=delay,
                max_retries=max_retries,
                retry_backoff=retry_backoff,
                sleep_fn=sleep_fn,
            )
        except AccessDeniedError:
            # Record 403 in SQLite so subsequent incremental runs skip it
            with conn:
                now_iso = dt.datetime.now(dt.UTC).isoformat()
                updated = conn.execute(
                    "UPDATE movne_pytannya_issues SET error_status = 'http_403' WHERE url = ?", (url,)
                )
                if updated.rowcount == 0:
                    conn.execute(
                        """
                        INSERT INTO movne_pytannya_issues
                        (url, issue_number, title, date, description, raw_html, article_text, content_sha256, fetched_at, error_status)
                        VALUES (?, ?, ?, ?, ?, '', '', '', ?, 'http_403')
                        """,
                        (
                            url,
                            issue_number,
                            item.get("title", ""),
                            item.get("date", ""),
                            item.get("description", ""),
                            now_iso,
                        ),
                    )
            raise
        except RateLimitOrServerError:
            raise
        except UsageAdviceIngestError as exc:
            if _STOP_REQUESTED or "interrupted" in str(exc).lower():
                logger.info("Ingest interrupted by signal: %s", exc)
                break
            logger.error("Failed to fetch issue %s (%s): %s", issue_number, url, exc)
            stats.errors += 1
            continue
        except Exception as exc:
            logger.error("Failed to fetch issue %s (%s): %s", issue_number, url, exc)
            stats.errors += 1
            continue

        if resp.status_code != 200:
            logger.warning("Issue %s (%s) returned HTTP %s", issue_number, url, resp.status_code)
            stats.errors += 1
            now_iso = dt.datetime.now(dt.UTC).isoformat()
            with conn:
                updated = conn.execute(
                    "UPDATE movne_pytannya_issues SET error_status = ? WHERE url = ? AND error_status IS NOT 'http_403'",
                    (f"http_{resp.status_code}", url),
                )
                if updated.rowcount == 0:
                    conn.execute(
                        """
                        INSERT INTO movne_pytannya_issues
                        (url, issue_number, title, date, description, raw_html, article_text, content_sha256, fetched_at, error_status)
                        VALUES (?, ?, ?, ?, ?, '', '', '', ?, ?)
                        ON CONFLICT(url) DO NOTHING
                        """,
                        (
                            url,
                            issue_number,
                            item.get("title", ""),
                            item.get("date", ""),
                            item.get("description", ""),
                            now_iso,
                            f"http_{resp.status_code}",
                        ),
                    )
            continue

        html = resp.text
        if not html.strip():
            logger.error("Issue %s (%s) returned an empty HTTP 200 response", issue_number, url)
            stats.errors += 1
            continue
        sha = hashlib.sha256(html.encode("utf-8")).hexdigest()

        with _article_transaction(conn):
            row = conn.execute(
                "SELECT id, issue_number, content_sha256, error_status FROM movne_pytannya_issues WHERE url = ?", (url,)
            ).fetchone()
            same_content = incremental and row and sha == row[2]
            if (row[2:] if row else None) != stored.get(url) and not (same_content and not row[3]):
                logger.error("Issue %s (%s) changed in SQLite during fetch", issue_number, url)
                stats.errors += 1
                continue
            if same_content:
                if row[3]:
                    conn.execute("UPDATE movne_pytannya_issues SET error_status = '' WHERE id = ?", (row[0],))
                stats.unchanged += 1
                continue
            soup = BeautifulSoup(html, "html.parser")
            body_tag = (
                soup.find("div", class_="post_text")
                or soup.find("div", class_="art_body_uniq")
                or soup.find("article")
                or soup.find("div", class_="article_content")
                or soup.body
            )
            art_text = body_tag.get_text(separator="\n").strip() if body_tag else ""
            fetched_at = dt.datetime.now(dt.UTC).isoformat()
            if row:
                issue_id, issue_num = row[0], (item.get("issue_number") or row[1])
                conn.execute(
                    """
                    UPDATE movne_pytannya_issues
                    SET issue_number = ?, title = ?, date = ?, description = ?, raw_html = ?,
                        article_text = ?, content_sha256 = ?, fetched_at = ?, error_status = ''
                    WHERE id = ?
                    """,
                    (
                        issue_num,
                        item.get("title", ""),
                        item.get("date", ""),
                        item.get("description", ""),
                        html,
                        art_text,
                        sha,
                        fetched_at,
                        issue_id,
                    ),
                )
            else:
                issue_num = (
                    item.get("issue_number")
                    or (
                        conn.execute("SELECT COALESCE(MAX(issue_number), 0) + 1 FROM movne_pytannya_issues").fetchone()[
                            0
                        ]
                    )
                )
                cur = conn.execute(
                    """
                    INSERT INTO movne_pytannya_issues
                    (url, issue_number, title, date, description, raw_html, article_text, content_sha256, fetched_at, error_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '')
                    """,
                    (
                        url,
                        issue_num,
                        item.get("title", ""),
                        item.get("date", ""),
                        item.get("description", ""),
                        html,
                        art_text,
                        sha,
                        fetched_at,
                    ),
                )
                issue_id = cur.lastrowid

            pairs = extract_movne_word_pairs(issue_num, url, html, created_at=fetched_at)
            conn.execute("DELETE FROM movne_word_pairs WHERE issue_id = ?", (issue_id,))
            for p in pairs:
                conn.execute(
                    """
                    INSERT INTO movne_word_pairs
                    (issue_id, issue_number, question_num, reader_name, question_raw, questioned_form,
                     verdict_form, verdict_type, reasoning, url, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        issue_id,
                        p["issue_number"],
                        p["question_num"],
                        p["reader_name"],
                        p["question_raw"],
                        p["questioned_form"],
                        p["verdict_form"],
                        p["verdict_type"],
                        p["reasoning"],
                        p["url"],
                        p["created_at"],
                    ),
                )
        stats.pairs_extracted += len(pairs)
        if row and row[2]:
            if sha == row[2]:
                stats.unchanged += 1
            else:
                stats.changed += 1
        else:
            stats.fetched_new += 1

    stats.interrupted = _STOP_REQUESTED
    return stats


def extract_movaua_article(html: str, url: str = "") -> dict[str, str]:
    """Parse article HTML from mova.ua into structured fields."""
    soup = BeautifulSoup(html, "html.parser")
    title_tag = soup.find("title")
    raw_title = title_tag.get_text().strip() if title_tag else ""

    date_str = ""
    time_tag = soup.find("time")
    if time_tag:
        date_str = time_tag.get("datetime") or time_tag.get_text().strip()
    if not date_str:
        meta_date = soup.find("meta", property="article:published_time") or soup.find("meta", attrs={"name": "date"})
        if meta_date:
            date_str = meta_date.get("content", "").strip()
    if not date_str:
        date_div = soup.find(class_=re.compile(r"\b(?:date|created|published)\b", re.I))
        if date_div:
            date_str = date_div.get_text().strip()

    img_url, img_alt = "", ""
    main_img = soup.find("img", class_="img-responsive") or soup.find("div", class_="illustration")
    if main_img:
        img_tag = main_img if main_img.name == "img" else main_img.find("img")
        if img_tag:
            raw_src = img_tag.get("src", "")
            img_url = urllib.parse.urljoin(url, raw_src) if raw_src else ""
            img_alt = img_tag.get("alt", "").strip()

    content_div = soup.find("div", class_="article-content") or soup.find("div", class_="text") or soup.body
    art_text = content_div.get_text(separator="\n").strip() if content_div else ""

    return {
        "title": raw_title,
        "date": date_str,
        "image_url": img_url,
        "image_alt": img_alt,
        "article_text": art_text,
    }


def ingest_movaua(
    conn: sqlite3.Connection,
    *,
    session: requests.Session | None = None,
    manifest: list[dict[str, Any]] | None = None,
    incremental: bool = True,
    retry_errors: bool = False,
    limit: int | None = None,
    delay: float = 1.0,
    max_retries: int = 3,
    retry_backoff: float = 2.0,
    user_agent: str = DEFAULT_USER_AGENT,
    sleep_fn: Callable[[float], None] = interruptible_sleep,
    _stats: IngestStats | None = None,
) -> IngestStats:
    """Ingest mova.ua articles and extract usage advice pairs."""
    global _STOP_REQUESTED
    ensure_movaua_schema(conn)

    sess = session or requests.Session()
    if hasattr(sess, "headers"):
        sess.headers["User-Agent"] = user_agent

    items = (
        manifest
        if manifest is not None
        else discover_movaua_manifest(
            sess,
            delay=delay,
            max_retries=max_retries,
            retry_backoff=retry_backoff,
            user_agent=user_agent,
            sleep_fn=sleep_fn,
        )
    )
    stored = {
        url: (sha, error)
        for url, sha, error in conn.execute("SELECT url, content_sha256, error_status FROM movaua_articles")
    }
    stats = _stats if _stats is not None else IngestStats(SourceChoice.MOVAUA)
    stats.total_manifest = len(items)
    stats.cached_existing = sum(bool(sha or (error and not retry_errors)) for sha, error in stored.values())
    pending = _pending_articles(items, stored, incremental=incremental, retry_errors=retry_errors, limit=limit)

    for item in pending:
        if _STOP_REQUESTED:
            break

        url = item["url"]
        section = item.get("section", "root")

        try:
            resp = polite_get(
                sess,
                url,
                user_agent=user_agent,
                delay=delay,
                max_retries=max_retries,
                retry_backoff=retry_backoff,
                sleep_fn=sleep_fn,
            )
        except AccessDeniedError:
            with conn:
                now_iso = dt.datetime.now(dt.UTC).isoformat()
                updated = conn.execute("UPDATE movaua_articles SET error_status = 'http_403' WHERE url = ?", (url,))
                if updated.rowcount == 0:
                    conn.execute(
                        """
                        INSERT INTO movaua_articles
                        (url, section, title, date, image_url, image_alt, raw_html, article_text, content_sha256, fetched_at, error_status)
                        VALUES (?, ?, ?, '', '', '', '', '', '', ?, 'http_403')
                        """,
                        (url, section, item.get("title", ""), now_iso),
                    )
            raise
        except RateLimitOrServerError:
            raise
        except UsageAdviceIngestError as exc:
            if _STOP_REQUESTED or "interrupted" in str(exc).lower():
                logger.info("Ingest interrupted by signal: %s", exc)
                break
            logger.error("Failed to fetch movaua %s: %s", url, exc)
            stats.errors += 1
            continue
        except Exception as exc:
            logger.error("Failed to fetch movaua %s: %s", url, exc)
            stats.errors += 1
            continue

        if resp.status_code != 200:
            logger.warning("movaua %s returned HTTP %s", url, resp.status_code)
            stats.errors += 1
            now_iso = dt.datetime.now(dt.UTC).isoformat()
            with conn:
                updated = conn.execute(
                    "UPDATE movaua_articles SET error_status = ? WHERE url = ? AND error_status IS NOT 'http_403'",
                    (f"http_{resp.status_code}", url),
                )
                if updated.rowcount == 0:
                    conn.execute(
                        """
                        INSERT INTO movaua_articles
                        (url, section, title, date, image_url, image_alt, raw_html, article_text, content_sha256, fetched_at, error_status)
                        VALUES (?, ?, ?, '', '', '', '', '', '', ?, ?)
                        ON CONFLICT(url) DO NOTHING
                        """,
                        (url, section, item.get("title", ""), now_iso, f"http_{resp.status_code}"),
                    )
            continue

        html = resp.text
        if not html.strip():
            logger.error("movaua %s returned an empty HTTP 200 response", url)
            stats.errors += 1
            continue
        sha = hashlib.sha256(html.encode("utf-8")).hexdigest()

        with _article_transaction(conn):
            row = conn.execute(
                "SELECT id, content_sha256, error_status FROM movaua_articles WHERE url = ?", (url,)
            ).fetchone()
            same_content = incremental and row and sha == row[1]
            if (row[1:] if row else None) != stored.get(url) and not (same_content and not row[2]):
                logger.error("movaua %s changed in SQLite during fetch", url)
                stats.errors += 1
                continue
            if same_content:
                if row[2]:
                    conn.execute("UPDATE movaua_articles SET error_status = '' WHERE id = ?", (row[0],))
                stats.unchanged += 1
                continue
            parsed = extract_movaua_article(html, url=url)
            raw_title = parsed["title"]
            date_str = parsed["date"]
            img_url = parsed["image_url"]
            img_alt = parsed["image_alt"]
            art_text = parsed["article_text"]
            fetched_at = dt.datetime.now(dt.UTC).isoformat()
            if row:
                article_id = row[0]
                conn.execute(
                    """
                    UPDATE movaua_articles
                    SET section = ?, title = ?, date = ?, image_url = ?, image_alt = ?,
                        raw_html = ?, article_text = ?, content_sha256 = ?, fetched_at = ?, error_status = ''
                    WHERE id = ?
                    """,
                    (section, raw_title, date_str, img_url, img_alt, html, art_text, sha, fetched_at, article_id),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO movaua_articles
                    (url, section, title, date, image_url, image_alt, raw_html, article_text, content_sha256, fetched_at, error_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '')
                    """,
                    (url, section, raw_title, date_str, img_url, img_alt, html, art_text, sha, fetched_at),
                )
                article_id = cur.lastrowid

            pairs = extract_movaua_usage_pairs(
                article_id,
                url,
                section,
                raw_title,
                img_alt,
                art_text,
                created_at=fetched_at,
            )
            conn.execute("DELETE FROM movaua_usage_pairs WHERE article_id = ?", (article_id,))
            for p in pairs:
                conn.execute(
                    """
                    INSERT INTO movaua_usage_pairs
                    (article_id, url, category, questioned_form, recommended_form,
                     pair_type, reasoning, source_title, credit, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        p["article_id"],
                        p["url"],
                        p["category"],
                        p["questioned_form"],
                        p["recommended_form"],
                        p["pair_type"],
                        p["reasoning"],
                        p["source_title"],
                        p["credit"],
                        p["created_at"],
                    ),
                )
        stats.pairs_extracted += len(pairs)
        if row and row[1]:
            if sha == row[1]:
                stats.unchanged += 1
            else:
                stats.changed += 1
        else:
            stats.fetched_new += 1

    stats.interrupted = _STOP_REQUESTED
    return stats


def reextract_movne(conn: sqlite3.Connection) -> int:
    """Re-run word pair extraction over stored raw_html for Glavcom «Мовне питання»."""
    ensure_movne_schema(conn)
    rows = conn.execute(
        "SELECT id, issue_number, url, raw_html, fetched_at FROM movne_pytannya_issues WHERE raw_html != '' ORDER BY issue_number"
    ).fetchall()
    total_pairs = 0
    with conn:
        for row in rows:
            issue_id, issue_num, url, html, fetched_at = row
            pairs = extract_movne_word_pairs(issue_num, url, html, created_at=fetched_at)
            conn.execute("DELETE FROM movne_word_pairs WHERE issue_id = ?", (issue_id,))
            for p in pairs:
                conn.execute(
                    """
                    INSERT INTO movne_word_pairs
                    (issue_id, issue_number, question_num, reader_name, question_raw, questioned_form,
                     verdict_form, verdict_type, reasoning, url, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        issue_id,
                        p["issue_number"],
                        p["question_num"],
                        p["reader_name"],
                        p["question_raw"],
                        p["questioned_form"],
                        p["verdict_form"],
                        p["verdict_type"],
                        p["reasoning"],
                        p["url"],
                        p["created_at"],
                    ),
                )
            total_pairs += len(pairs)
    return total_pairs


def reextract_movaua(conn: sqlite3.Connection) -> int:
    """Re-run usage pair extraction over stored raw_html for Мова – ДНК нації."""
    ensure_movaua_schema(conn)
    rows = conn.execute(
        "SELECT id, url, section, title, image_alt, article_text, raw_html, fetched_at FROM movaua_articles WHERE raw_html != '' ORDER BY id"
    ).fetchall()
    total_pairs = 0
    with conn:
        for row in rows:
            article_id, url, section, title, image_alt, article_text, raw_html, fetched_at = row
            parsed = extract_movaua_article(raw_html, url=url)
            new_title = parsed["title"] or title
            new_date = parsed["date"]
            new_img_url = parsed["image_url"]
            new_img_alt = parsed["image_alt"] or image_alt
            new_article_text = parsed["article_text"] or article_text
            conn.execute(
                """
                UPDATE movaua_articles
                SET title = ?, date = ?, image_url = ?, image_alt = ?, article_text = ?
                WHERE id = ?
                """,
                (
                    new_title,
                    new_date,
                    new_img_url,
                    new_img_alt,
                    new_article_text,
                    article_id,
                ),
            )
            pairs = extract_movaua_usage_pairs(
                article_id,
                url,
                section,
                new_title,
                new_img_alt,
                new_article_text,
                created_at=fetched_at,
            )
            conn.execute("DELETE FROM movaua_usage_pairs WHERE article_id = ?", (article_id,))
            for p in pairs:
                conn.execute(
                    """
                    INSERT INTO movaua_usage_pairs
                    (article_id, url, category, questioned_form, recommended_form,
                     pair_type, reasoning, source_title, credit, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        p["article_id"],
                        p["url"],
                        p["category"],
                        p["questioned_form"],
                        p["recommended_form"],
                        p["pair_type"],
                        p["reasoning"],
                        p["source_title"],
                        p["credit"],
                        p["created_at"],
                    ),
                )
            total_pairs += len(pairs)
    return total_pairs


# ---------------------------------------------------------------------------
# Export Utilities
# ---------------------------------------------------------------------------


def export_movne_summary_json(conn: sqlite3.Connection, output_path: Path) -> dict[str, Any]:
    """Export summary of Glavcom «Мовне питання» data to JSON."""
    ensure_movne_schema(conn)
    issues_count = conn.execute("SELECT count(*) FROM movne_pytannya_issues").fetchone()[0]
    pairs = conn.execute(
        """
        SELECT issue_number, question_num, reader_name, questioned_form, verdict_form,
               verdict_type, reasoning, url
        FROM movne_word_pairs
        ORDER BY issue_number, question_num
        """
    ).fetchall()

    export_data = {
        "source": "glavcom_movne_pytannya",
        "author": MOVNE_AUTHOR,
        "exported_at": dt.datetime.now(dt.UTC).isoformat(),
        "total_issues": issues_count,
        "total_pairs": len(pairs),
        "pairs": [
            {
                "issue_number": r[0],
                "question_num": r[1],
                "reader_name": r[2],
                "questioned_form": r[3],
                "verdict_form": r[4],
                "verdict_type": r[5],
                "reasoning": r[6],
                "url": r[7],
            }
            for r in pairs
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(export_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return export_data


def export_movaua_summary_json(conn: sqlite3.Connection, output_path: Path) -> dict[str, Any]:
    """Export summary of mova.ua data to JSON."""
    ensure_movaua_schema(conn)
    articles_count = conn.execute("SELECT count(*) FROM movaua_articles").fetchone()[0]
    pairs = conn.execute(
        """
        SELECT article_id, url, category, questioned_form, recommended_form,
               pair_type, reasoning, source_title, credit
        FROM movaua_usage_pairs
        ORDER BY article_id
        """
    ).fetchall()

    export_data = {
        "source": MOVAUA_SOURCE_ID,
        "credit": MOVAUA_CREDIT,
        "exported_at": dt.datetime.now(dt.UTC).isoformat(),
        "total_articles": articles_count,
        "total_pairs": len(pairs),
        "pairs": [
            {
                "article_id": r[0],
                "url": r[1],
                "category": r[2],
                "questioned_form": r[3],
                "recommended_form": r[4],
                "pair_type": r[5],
                "reasoning": r[6],
                "source_title": r[7],
                "credit": r[8],
            }
            for r in pairs
        ],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(export_data, ensure_ascii=False, indent=2), encoding="utf-8")
    return export_data


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="usage_advice_ingest",
        description=(
            "Refresh the Glavcom and mova.ua usage-advice archives and extract word pairs.\n"
            "Use --re-extract when you need to rebuild pairs offline from saved articles."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python -m scripts.ingest.usage_advice_ingest --source movne --incremental
  .venv/bin/python -m scripts.ingest.usage_advice_ingest --source all --re-extract

Outputs: SQLite archives and word pairs, optional export files, and one JSON
object on stdout with source, new, changed, unchanged, pairs_added, and status.
Diagnostics go to stderr. Status is ok, error, or forbidden.
Exit codes for movne and mova_ua: 0 ok, 1 error, 2 HTTP 403.
Exit codes for movne_pytannya, movaua, and all: 0 ok, 3 HTTP 403,
4 unexpected failure, 5 fetch error or interruption. Argparse errors exit 2.
Related: scripts/ingest/README.md and #13293.""",
    )
    parser.add_argument(
        "--source",
        default=SourceChoice.ALL,
        choices=[*SourceChoice, *CONSUMER_SOURCES],
        help="Glavcom (movne or movne_pytannya), mova.ua (mova_ua or movaua), or both (default: all)",
    )
    parser.add_argument(
        "--db-movne",
        type=Path,
        default=DEFAULT_MOVNE_DB,
        help="SQLite database for Glavcom (default: %(default)s)",
    )
    parser.add_argument(
        "--db-movaua",
        type=Path,
        default=DEFAULT_MOVAUA_DB,
        help="SQLite database for mova.ua (default: %(default)s)",
    )
    parser.add_argument(
        "--incremental",
        dest="incremental",
        action="store_true",
        default=True,
        help="Refresh discovered articles and reuse saved pairs when the HTML SHA-256 matches (default)",
    )
    parser.add_argument(
        "--no-incremental",
        dest="incremental",
        action="store_false",
        help="Fetch and re-extract every discovered article, including previously failed URLs",
    )
    parser.add_argument(
        "--re-extract",
        "--reextract",
        dest="re_extract",
        action="store_true",
        default=False,
        help="Rebuild pairs from stored HTML without network access (off by default)",
    )
    parser.add_argument(
        "--retry-errors",
        dest="retry_errors",
        action="store_true",
        default=False,
        help="Include parked error URLs in the incremental run after access is restored (off by default)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum candidate articles per source, with new pages first in incremental mode (default: unlimited)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Polite inter-request delay in seconds (default: 1.0)",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Maximum retries on 429/5xx (default: 3)",
    )
    parser.add_argument(
        "--retry-backoff",
        type=float,
        default=2.0,
        help="Exponential backoff multiplier (default: 2.0)",
    )
    parser.add_argument(
        "--user-agent",
        type=str,
        default=DEFAULT_USER_AGENT,
        help="Override the identifying User-Agent header (default: %(default)s)",
    )
    parser.add_argument(
        "--export-json-movne",
        type=Path,
        default=None,
        help="Export Glavcom pairs to a JSON file, e.g. movne.json (off by default)",
    )
    parser.add_argument(
        "--export-json-movaua",
        type=Path,
        default=None,
        help="Export mova.ua pairs to a JSON file, e.g. movaua.json (off by default)",
    )
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative")
    if not math.isfinite(args.delay) or args.delay < 0:
        parser.error("--delay must be a finite nonnegative number")
    if args.max_retries < 0:
        parser.error("--max-retries must be nonnegative")
    if not math.isfinite(args.retry_backoff) or args.retry_backoff <= 0:
        parser.error("--retry-backoff must be a finite positive number")
    return args


def main(argv: list[str] | None = None) -> int:
    global _STOP_REQUESTED
    _STOP_REQUESTED = False

    args = parse_args(argv)
    source = CONSUMER_SOURCES.get(args.source, args.source)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    orig_sigint = signal.getsignal(signal.SIGINT)
    orig_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGINT, _sig_handler)
    signal.signal(signal.SIGTERM, _sig_handler)

    stats_list: list[IngestStats] = []
    exit_code = EXIT_OK
    sources = (
        (
            SourceChoice.MOVNE,
            args.db_movne,
            ingest_movne_pytannya,
            reextract_movne,
            args.export_json_movne,
            export_movne_summary_json,
        ),
        (
            SourceChoice.MOVAUA,
            args.db_movaua,
            ingest_movaua,
            reextract_movaua,
            args.export_json_movaua,
            export_movaua_summary_json,
        ),
    )

    try:
        for name, db, ingest, reextract, export_path, export in sources:
            if source not in (name, SourceChoice.ALL):
                continue
            if _STOP_REQUESTED:
                break
            db.parent.mkdir(parents=True, exist_ok=True)
            stats = IngestStats(name)
            stats_list.append(stats)
            # Keep both database destinations explicit for the writable-open audit.
            connection = (
                sqlite3.connect(args.db_movne) if name == SourceChoice.MOVNE else sqlite3.connect(args.db_movaua)
            )
            with contextlib.closing(connection) as conn:
                if args.re_extract:
                    stats.pairs_extracted = reextract(conn)
                else:
                    ingest(
                        conn,
                        incremental=args.incremental,
                        retry_errors=args.retry_errors,
                        limit=args.limit,
                        delay=args.delay,
                        max_retries=args.max_retries,
                        retry_backoff=args.retry_backoff,
                        user_agent=args.user_agent,
                        _stats=stats,
                    )
                if stats.interrupted or _STOP_REQUESTED:
                    break
                if export_path is not None:
                    export(conn, export_path)

        if _STOP_REQUESTED or any(s.interrupted for s in stats_list):
            logger.warning("Ingest was interrupted by user or supervisor signal.")
            exit_code = EXIT_HTTP_SERVER_ERROR
        elif any(s.errors > 0 for s in stats_list):
            logger.error("Ingest completed with errors recorded in one or more sources.")
            exit_code = EXIT_HTTP_SERVER_ERROR

    except AccessDeniedError as exc:
        logger.error("HTTP 403 Forbidden encountered: %s", exc)
        exit_code = EXIT_HTTP_403_FORBIDDEN
    except RateLimitOrServerError as exc:
        logger.error("HTTP server/rate-limit error: %s", exc)
        exit_code = EXIT_HTTP_SERVER_ERROR
    except Exception as exc:
        if _STOP_REQUESTED:
            logger.warning("Ingest was interrupted by user or supervisor signal.")
            exit_code = EXIT_HTTP_SERVER_ERROR
        else:
            logger.exception("Unexpected error in usage advice ingest: %s", exc)
            exit_code = EXIT_PARSE_ERROR
    finally:
        with contextlib.suppress(Exception):
            signal.signal(signal.SIGINT, orig_sigint)
            signal.signal(signal.SIGTERM, orig_sigterm)

    status = "ok"
    if exit_code == EXIT_HTTP_403_FORBIDDEN:
        status = "forbidden"
    elif exit_code != EXIT_OK:
        status = "error"
    print(
        json.dumps(
            {
                "source": args.source,
                "new": sum(s.fetched_new for s in stats_list),
                "changed": sum(s.changed for s in stats_list),
                "unchanged": sum(s.unchanged for s in stats_list),
                "pairs_added": sum(s.pairs_extracted for s in stats_list),
                "status": status,
            }
        )
    )
    if args.source in CONSUMER_SOURCES:
        return {"ok": 0, "error": 1, "forbidden": 2}[status]
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
