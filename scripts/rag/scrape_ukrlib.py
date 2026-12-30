"""Scrape Ukrainian literary canon from ukrlib.com.ua.

Downloads full texts of works, chunks them, and saves as JSONL
compatible with the literary RAG pipeline.

Site structure:
    Author list:  /books/author.php?id={author_id}&page={N}
    Work text:    /books/printit.php?tid={work_id}&page={N}
    Bio text:     /bio/printit.php?tid={work_id}&page={N}
    Encoding:     windows-1251
    Content:      <article class="prose" id="content">

Usage:
    # Scrape all P1 canon authors
    .venv/bin/python scripts/rag/scrape_ukrlib.py --priority P1

    # Scrape a specific author (with bios)
    .venv/bin/python scripts/rag/scrape_ukrlib.py --author franko --include-bios

    # Scrape a single work by tid
    .venv/bin/python scripts/rag/scrape_ukrlib.py --tid 645 --work "Захар Беркут" --author-name "Франко І."

    # List available authors
    .venv/bin/python scripts/rag/scrape_ukrlib.py --list

    # Dry run (show what would be scraped)
    .venv/bin/python scripts/rag/scrape_ukrlib.py --priority P1 --dry-run

    # Audit existing JSONL files (no network)
    .venv/bin/python scripts/rag/scrape_ukrlib.py --audit-only

    # Scrape + audit
    .venv/bin/python scripts/rag/scrape_ukrlib.py --priority P1 --audit
"""

import argparse
import contextlib
import hashlib
import html
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import ClassVar
from urllib.parse import urljoin, urlparse

if __package__:
    from .config import CHUNK_MAX_TOKENS, CHUNK_MIN_TOKENS, LITERARY_DIR
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

    from rag.config import CHUNK_MAX_TOKENS, CHUNK_MIN_TOKENS, LITERARY_DIR

try:
    from scripts.lib.request_identity import build_user_agent
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.lib.request_identity import build_user_agent  # type: ignore[no-redef]

BASE_URL = "https://www.ukrlib.com.ua"
DELAY_BETWEEN_PAGES = 0.3  # seconds
DELAY_BETWEEN_WORKS = 0.5

JSONL_REQUIRED_FIELDS = frozenset({
    "chunk_id",
    "text",
    "source_url",
    "work",
    "author",
    "year",
    "genre",
    "language_period",
})


class JsonlValidationError(RuntimeError):
    """Raised when a staged JSONL artifact is unsafe to publish."""


def _validate_staged_jsonl(path: Path) -> int:
    """Validate a complete staged JSONL artifact before its atomic swap.

    A scraper result is publishable only when it has at least one row, every
    line is valid JSON, and every chunk has the fields consumed by downstream
    literary ingestion. This deliberately validates the staged file rather
    than the live artifact, which is not touched until validation succeeds.
    """
    row_count = 0
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            try:
                chunk = json.loads(line)
            except json.JSONDecodeError as exc:
                raise JsonlValidationError(
                    f"{path.name}: line {line_no} is not valid JSON"
                ) from exc

            if not isinstance(chunk, dict):
                raise JsonlValidationError(
                    f"{path.name}: line {line_no} is not a JSON object"
                )

            missing = JSONL_REQUIRED_FIELDS - set(chunk)
            if missing:
                raise JsonlValidationError(
                    f"{path.name}: line {line_no} is missing required fields: "
                    f"{', '.join(sorted(missing))}"
                )
            row_count += 1

    if row_count == 0:
        raise JsonlValidationError(f"{path.name}: staged JSONL has no rows")
    return row_count


@contextlib.contextmanager
def staged_jsonl(output_path: Path):
    """Yield a sibling staging path and atomically publish it after validation.

    The sibling temp file guarantees that ``Path.replace()`` is a same-filesystem
    atomic rename. Any failure, including ``KeyboardInterrupt``, removes only
    the temp file and leaves the previous live artifact intact.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_fd, temp_name = tempfile.mkstemp(
        dir=output_path.parent,
        prefix=f".{output_path.name}.",
        suffix=".building",
    )
    temp_path = Path(temp_name)

    try:
        os.close(temp_fd)
        yield temp_path
        _validate_staged_jsonl(temp_path)
        temp_path.replace(output_path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise


def _copy_existing_jsonl(source: Path, destination: Path) -> None:
    """Copy an existing resume artifact into the staged replacement file."""
    if not source.exists():
        return

    with source.open(encoding="utf-8") as src, destination.open(
        "a", encoding="utf-8"
    ) as dst:
        last_line = ""
        for line in src:
            dst.write(line)
            last_line = line
        if last_line and not last_line.endswith("\n"):
            dst.write("\n")

# ── Author/Work Definitions ─────────────────────────────────────────
# All IDs verified against live ukrlib author.php pages (2026-03-08)
#
# BLACKLISTED IDs — ukrlib database serves wrong works for these author pages.
# The correct data comes from reattributed files (scripts/rag/reattribute_ukrlib.py).
# See #807. Рильський (13) is deliberately not listed: its per-work source
# identity guard below rejects any page whose declared author/title is wrong.
BLACKLISTED_IDS = {8, 9, 10, 15, 16, 38, 65}

# Priority 1: Core school canon (most referenced in curriculum)
P1_AUTHORS = {
    "shevchenko": {
        "id": 1,
        "name": "Шевченко Т.",
        "full_name": "Тарас Шевченко",
        "years": "1814-1861",
        "genre_default": "poetry",
        "period": "modern",
    },
    "franko": {
        "id": 2,
        "name": "Франко І.",
        "full_name": "Іван Франко",
        "years": "1856-1916",
        "genre_default": "prose",
        "period": "modern",
    },
    "lesya": {
        "id": 3,
        "name": "Українка Л.",
        "full_name": "Леся Українка",
        "years": "1871-1913",
        "genre_default": "poetry",
        "period": "modern",
    },
    "skovoroda": {
        "id": 4,
        "name": "Сковорода Г.",
        "full_name": "Григорій Сковорода",
        "years": "1722-1794",
        "genre_default": "prose",
        "period": "early_modern",
    },
    "stefanyk": {
        "id": 11,
        "name": "Стефаник В.",
        "full_name": "Василь Стефаник",
        "years": "1871-1936",
        "genre_default": "prose",
        "period": "modern",
    },
    # kotsyubynsky (id=8) REMOVED — broken ukrlib mapping, data from reattributed files
    # kotlyarevsky (id=10) REMOVED — broken ukrlib mapping, data from reattributed files
}

# Priority 2: Extended canon
P2_AUTHORS = {
    # kvitka (id=65) REMOVED — broken ukrlib mapping, data from reattributed files
    # nechuy (id=16) REMOVED — broken ukrlib mapping, data from reattributed files
    # myrny (id=15) REMOVED — broken ukrlib mapping, data from reattributed files
    # tychyna (id=9) REMOVED — broken ukrlib mapping, data from reattributed files
    "rylsky": {
        "id": 13,
        "name": "Рильський М.",
        "full_name": "Максим Рильський",
        "source_author": "Рильський Максим",
        "years": "1895-1964",
        "genre_default": "poetry",
        "period": "modern",
    },
    "karpenko_karyi": {
        "id": 14,
        "name": "Карпенко-Карий І.",
        "full_name": "Іван Карпенко-Карий",
        "years": "1845-1907",
        "genre_default": "drama",
        "period": "modern",
    },
    "pidmohylny": {
        "id": 87,
        "name": "Підмогильний В.",
        "full_name": "Валер'ян Підмогильний",
        "years": "1901-1937",
        "genre_default": "prose",
        "period": "modern",
    },
    "kostenko": {
        "id": 5,
        "name": "Костенко Л.",
        "full_name": "Ліна Костенко",
        "years": "1930-",
        "genre_default": "poetry",
        "period": "modern",
    },
    "vovchok": {
        "id": 6,
        "name": "Вовчок М.",
        "full_name": "Марко Вовчок",
        "years": "1833-1907",
        "genre_default": "prose",
        "period": "modern",
    },
    "kobylyanska": {
        "id": 7,
        "name": "Кобилянська О.",
        "full_name": "Ольга Кобилянська",
        "years": "1863-1942",
        "genre_default": "prose",
        "period": "modern",
    },
    "zhadan": {
        "id": 358,
        "name": "Жадан С.",
        "full_name": "Сергій Жадан",
        "years": "1974-",
        "genre_default": "poetry",
        "period": "contemporary",
    },
    "andrukhovych": {
        "id": 138,
        "name": "Андрухович Ю.",
        "full_name": "Юрій Андрухович",
        "years": "1960-",
        "genre_default": "prose",
        "period": "contemporary",
    },
    "zabuzhko": {
        "id": 282,
        "name": "Забужко О.",
        "full_name": "Оксана Забужко",
        "years": "1960-",
        "genre_default": "prose",
        "period": "contemporary",
    },
    # vynnychenko (id=38) REMOVED — broken ukrlib mapping, data from reattributed files
}

# Priority 3: Розстріляне відродження + curriculum-referenced authors
P3_AUTHORS = {
    "khvylovy": {
        "id": 20,
        "name": "Хвильовий М.",
        "full_name": "Микола Хвильовий",
        "years": "1893-1933",
        "genre_default": "prose",
        "period": "modern",
    },
    "zerov": {
        "id": 187,
        "name": "Зеров М.",
        "full_name": "Микола Зеров",
        "years": "1890-1937",
        "genre_default": "poetry",
        "period": "modern",
    },
    "pluzhnyk": {
        "id": 244,
        "name": "Плужник Є.",
        "full_name": "Євген Плужник",
        "years": "1898-1936",
        "genre_default": "poetry",
        "period": "modern",
    },
    "antonych": {
        "id": 25,
        "name": "Антонич Б.-І.",
        "full_name": "Богдан-Ігор Антонич",
        "years": "1909-1937",
        "genre_default": "poetry",
        "period": "modern",
    },
    "vyshnya": {
        "id": 17,
        "name": "Вишня О.",
        "full_name": "Остап Вишня",
        "years": "1889-1956",
        "genre_default": "prose",
        "period": "modern",
    },
    "dovzhenko": {
        "id": 21,
        "name": "Довженко О.",
        "full_name": "Олександр Довженко",
        "years": "1894-1956",
        "genre_default": "prose",
        "period": "modern",
    },
    "oles": {
        "id": 18,
        "name": "Олесь О.",
        "full_name": "Олександр Олесь",
        "years": "1878-1944",
        "genre_default": "poetry",
        "period": "modern",
    },
    "stus": {
        "id": 106,
        "name": "Стус В.",
        "full_name": "Василь Стус",
        "years": "1938-1985",
        "genre_default": "poetry",
        "period": "modern",
    },
    "symonenko": {
        "id": 98,
        "name": "Симоненко В.",
        "full_name": "Василь Симоненко",
        "years": "1935-1963",
        "genre_default": "poetry",
        "period": "modern",
    },
    "bahryanyi": {
        "id": 29,
        "name": "Багряний І.",
        "full_name": "Іван Багряний",
        "years": "1906-1963",
        "genre_default": "prose",
        "period": "modern",
    },
    "yanovsky": {
        "id": 128,
        "name": "Яновський Ю.",
        "full_name": "Юрій Яновський",
        "years": "1902-1954",
        "genre_default": "prose",
        "period": "modern",
    },
    "drai_khmara": {
        "id": 199,
        "name": "Драй-Хмара М.",
        "full_name": "Михайло Драй-Хмара",
        "years": "1889-1939",
        "genre_default": "poetry",
        "period": "modern",
    },
    "hrinchenko": {
        "id": 48,
        "name": "Грінченко Б.",
        "full_name": "Борис Грінченко",
        "years": "1863-1910",
        "genre_default": "prose",
        "period": "modern",
    },
    "kulish": {
        "id": 19,
        "name": "Куліш П.",
        "full_name": "Пантелеймон Куліш",
        "years": "1819-1897",
        "genre_default": "prose",
        "period": "modern",
    },
    "sosyura": {
        "id": 104,
        "name": "Сосюра В.",
        "full_name": "Володимир Сосюра",
        "years": "1898-1965",
        "genre_default": "poetry",
        "period": "modern",
    },
    "honchar": {
        "id": 46,
        "name": "Гончар О.",
        "full_name": "Олесь Гончар",
        "years": "1918-1995",
        "genre_default": "prose",
        "period": "modern",
    },
    "tyutyunnyk": {
        "id": 110,
        "name": "Тютюнник Г.",
        "full_name": "Григір Тютюнник",
        "years": "1931-1980",
        "genre_default": "prose",
        "period": "modern",
    },
    "teliha": {
        "id": 107,
        "name": "Теліга О.",
        "full_name": "Олена Теліга",
        "source_author": "Теліга Олена",
        "years": "1906-1942",
        "genre_default": "poetry",
        "period": "modern",
    },
    # New curriculum-referenced authors (verified on ukrlib 2026-03-08)
    "bazhan": {
        "id": 30,
        "name": "Бажан М.",
        "full_name": "Микола Бажан",
        "years": "1904-1983",
        "genre_default": "poetry",
        "period": "modern",
    },
    "vinhranovskyi": {
        "id": 35,
        "name": "Вінграновський М.",
        "full_name": "Микола Вінграновський",
        "years": "1936-2004",
        "genre_default": "poetry",
        "period": "modern",
    },
    "voronyi": {
        "id": 40,
        "name": "Вороний М.",
        "full_name": "Микола Вороний",
        "years": "1871-1938",
        "genre_default": "poetry",
        "period": "modern",
    },
    "lepkyi": {
        "id": 72,
        "name": "Лепкий Б.",
        "full_name": "Богдан Лепкий",
        "years": "1872-1941",
        "genre_default": "prose",
        "period": "modern",
    },
    "malaniuk": {
        "id": 74,
        "name": "Маланюк Є.",
        "full_name": "Євген Маланюк",
        "years": "1897-1968",
        "genre_default": "poetry",
        "period": "modern",
    },
    "malyshko": {
        "id": 76,
        "name": "Малишко А.",
        "full_name": "Андрій Малишко",
        "years": "1912-1970",
        "genre_default": "poetry",
        "period": "modern",
    },
    "olzhych": {
        "id": 84,
        "name": "Ольжич О.",
        "full_name": "Олег Ольжич",
        "years": "1907-1944",
        "genre_default": "poetry",
        "period": "modern",
    },
    "osmachka": {
        "id": 85,
        "name": "Осьмачка Т.",
        "full_name": "Тодось Осьмачка",
        "years": "1895-1962",
        "genre_default": "poetry",
        "period": "modern",
    },
    "samchuk": {
        "id": 95,
        "name": "Самчук У.",
        "full_name": "Улас Самчук",
        "years": "1905-1987",
        "genre_default": "prose",
        "period": "modern",
    },
    "semenko": {
        "id": 96,
        "name": "Семенко М.",
        "full_name": "Михайль Семенко",
        "years": "1892-1937",
        "genre_default": "poetry",
        "period": "modern",
    },
    "khotkevych": {
        "id": 115,
        "name": "Хоткевич Г.",
        "full_name": "Гнат Хоткевич",
        "years": "1877-1938",
        "genre_default": "prose",
        "period": "modern",
    },
    "andiyevska": {
        "id": 137,
        "name": "Андієвська Е.",
        "full_name": "Емма Андієвська",
        "years": "1931-2024",
        "genre_default": "poetry",
        "period": "modern",
    },
    "holoborodko": {
        "id": 142,
        "name": "Голобородько В.",
        "full_name": "Василь Голобородько",
        "years": "1945-",
        "genre_default": "poetry",
        "period": "modern",
    },
    "yohansen": {
        "id": 204,
        "name": "Йогансен М.",
        "full_name": "Майк Йогансен",
        "years": "1895-1937",
        "genre_default": "prose",
        "period": "modern",
    },
    "dziuba": {
        "id": 205,
        "name": "Дзюба І.",
        "full_name": "Іван Дзюба",
        "years": "1931-2022",
        "genre_default": "prose",
        "period": "modern",
    },
    "kalynets": {
        "id": 289,
        "name": "Калинець І.",
        "full_name": "Ігор Калинець",
        "years": "1939-",
        "genre_default": "poetry",
        "period": "modern",
    },
    "prokhasko": {
        "id": 297,
        "name": "Прохасько Т.",
        "full_name": "Тарас Прохасько",
        "years": "1968-",
        "genre_default": "prose",
        "period": "contemporary",
    },
    "kobrynska": {
        "id": 415,
        "name": "Кобринська Н.",
        "full_name": "Наталія Кобринська",
        "years": "1855-1920",
        "genre_default": "prose",
        "period": "modern",
    },
    "matios": {
        "id": 491,
        "name": "Матіос М.",
        "full_name": "Марія Матіос",
        "years": "1959-",
        "genre_default": "prose",
        "period": "contemporary",
    },
}

# Authors with broken ukrlib IDs — excluded from scraping
# Correct IDs TBD (see #807)
# Genre overrides for specific work title patterns
GENRE_PATTERNS = [
    (re.compile(r"вірш|поез|балад|гімн|думк", re.I), "poetry"),
    (re.compile(r"драм|комед|трагед|п['ʼ]єс", re.I), "drama"),
    (re.compile(r"казк|байк|леген", re.I), "fable"),
    (re.compile(r"повіст|оповідан|новел|нарис|роман", re.I), "prose"),
    (re.compile(r"стат|промов|лист|передмов|рецен", re.I), "letters"),
    (re.compile(r"біограф|життя|творч", re.I), "biography"),
]


def guess_genre(title: str, default: str) -> str:
    """Guess genre from work title."""
    for pattern, genre in GENRE_PATTERNS:
        if pattern.search(title):
            return genre
    return default


# ── HTML Parsing ─────────────────────────────────────────────────────

class UkrlibTextExtractor(HTMLParser):
    """Extract text from ukrlib.com.ua article pages.

    Handles both prose (<p> tags) and poetry (<br> line breaks).
    Skips noise divs (ads, "read also") and blockquote.cita (source metadata).
    """

    # CSS classes of noise divs inside <article> that should be skipped
    _NOISE_CLASSES: ClassVar[set[str]] = {"post-right-zagolovok", "google-auto-placed", "readalser",
                                         "movie-fixed", "paginator"}

    def __init__(self):
        super().__init__()
        self.text_parts: list[str] = []
        self._in_content = False
        self._content_depth = 0
        self._skip_depth = 0
        self._noise_depth = 0  # depth inside noise divs (skip their content)
        self._skip_tags = {"script", "style", "noscript", "nav"}

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self._skip_tags:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return

        # Detect content container: <article class="prose" id="content">
        if tag == "article":
            attrs_dict = dict(attrs)
            if "prose" in attrs_dict.get("class", "") or attrs_dict.get("id") == "content":
                self._in_content = True
                self._content_depth = 1
                return

        if not self._in_content:
            return

        # Track noise divs inside content (ads, "read also", etc.)
        if tag == "div":
            self._content_depth += 1
            css_class = dict(attrs).get("class", "")
            if any(nc in css_class for nc in self._NOISE_CLASSES) or self._noise_depth > 0:
                self._noise_depth += 1
            return

        # Skip blockquote.cita (source/edition metadata)
        if tag == "blockquote":
            css_class = dict(attrs).get("class", "")
            if "cita" in css_class:
                self._noise_depth += 1
                return

        if self._noise_depth > 0:
            return

        if tag in ("article", "section"):
            self._content_depth += 1
        elif tag == "br" or tag == "p":
            self.text_parts.append("\n")
        elif tag in ("h1", "h2", "h3", "h4"):
            self.text_parts.append("\n\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self._skip_tags and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if not self._in_content:
            return

        if tag == "div":
            if self._noise_depth > 0:
                self._noise_depth -= 1
            self._content_depth -= 1
            if self._content_depth <= 0:
                self._in_content = False
            return

        if tag == "blockquote" and self._noise_depth > 0:
            self._noise_depth -= 1
            return

        if self._noise_depth > 0:
            return

        if tag in ("article", "section"):
            self._content_depth -= 1
            if self._content_depth <= 0:
                self._in_content = False
        elif tag == "p" or tag in ("h1", "h2", "h3", "h4"):
            self.text_parts.append("\n\n")

    def handle_data(self, data):
        if self._skip_depth > 0 or self._noise_depth > 0:
            return
        if self._in_content:
            self.text_parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self.text_parts)
        raw = re.sub(r"[ \t]+", " ", raw)
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip()


class AuthorPageParser(HTMLParser):
    """Extract work and bio links from author listing page."""

    def __init__(self):
        super().__init__()
        self.works: list[dict] = []
        self.bios: list[dict] = []
        self.page_links: list[int] = []
        self._current_href = ""
        self._in_link = False
        self._link_text = ""
        self._is_bio = False

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            if "printit.php" in href and "tid=" in href:
                self._in_link = True
                self._current_href = href
                self._link_text = ""
                self._is_bio = "/bio/" in href
            elif "author.php" in href and "page=" in href:
                match = re.search(r"page=(\d+)", href)
                if match:
                    self.page_links.append(int(match.group(1)))

    def handle_endtag(self, tag):
        if tag == "a" and self._in_link:
            self._in_link = False
            match = re.search(r"tid=(\d+)", self._current_href)
            if match:
                title = self._link_text.strip()
                if title:
                    entry = {
                        "tid": int(match.group(1)),
                        "title": title,
                    }
                    if self._is_bio:
                        self.bios.append(entry)
                    else:
                        self.works.append(entry)

    def handle_data(self, data):
        if self._in_link:
            self._link_text += data


class SourceContentError(ValueError):
    """Raised when a fetched source page is not the declared author/work."""


class SourceTextParser(HTMLParser):
    """Collect rendered document text while excluding executable and style blocks."""

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag.casefold() in {"script", "style", "noscript"}:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag.casefold() in {"script", "style", "noscript"} and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if not self._skip_depth:
            self.parts.append(data)

    def text(self) -> str:
        return re.sub(r"\s+", " ", html.unescape(" ".join(self.parts))).strip()


def verify_source_content(
    page_html: str,
    *,
    expected_author: str,
    expected_title: str,
    source_url: str,
) -> None:
    """Require the declared author and title to be present in the fetched document.

    A resolving URL is not evidence that it identifies the intended literary
    work. This guard runs before any text from newly added author recipes is
    chunked or written to local JSONL.
    """
    parser = SourceTextParser()
    parser.feed(page_html)
    document_text = parser.text().casefold()
    missing = [
        value
        for value in (expected_author, expected_title)
        if value.casefold() not in document_text
    ]
    if missing:
        raise SourceContentError(
            f"{source_url}: source content is missing declared "
            f"{' and '.join(missing)!r}"
        )


# Local command-line acquisition policy; intentionally no shared network layer.
USER_AGENT = build_user_agent("LearnUkrainianBot")
_access_stopped = False
_robots_delays: dict[str, float] = {}
_robots_states: dict[str, dict | None] = {}
_request_times: dict[str, float] = {}


class AccessStopped(RuntimeError):
    """A source denied acquisition; no later network request is allowed this run."""


def _check_access(status: int, headers: object, body: str = "") -> None:
    global _access_stopped
    fields = {str(k).lower(): str(v).lower().strip() for k, v in headers.items()}
    lowered = body[:8000].lower()
    challenged = fields.get("cf-mitigated") == "challenge" or any(
        marker in lowered for marker in (
            "checking your browser", "cf-browser-verification", "cf_chl_", "cf-chl-",
            "attention required! | cloudflare", "enable javascript and cookies to continue",
        )
    ) or bool(re.search(r"<title[^>]*>\s*just a moment", lowered))
    if _access_stopped or status in {403, 429} or challenged:
        _access_stopped = True
        raise AccessStopped("Source access denied or challenged; acquisition stopped for this run")


def _robots_stop(reason: str) -> None:
    global _access_stopped
    _access_stopped = True
    raise AccessStopped(reason)


def _robots_token(header: str) -> bytes:
    """Derive the RFC product token from the identification actually sent."""
    raw = header.encode("utf-8").lower()
    end = 0
    while end < len(raw) and (97 <= raw[end] <= 122 or raw[end] in b"_-"):
        end += 1
    if not end:
        _robots_stop("robots_configuration")
    return raw[:end]


def _robots_parse(body: bytes, header: str) -> dict:
    """Admit raw records under the adopted #8999 fail-closed contract."""
    token = _robots_token(header)
    product = header.encode("utf-8").split(b"/", 1)[0].lower()
    unresolved = len(body) > 512000 or b"\x00" in body or body.startswith(
        (b"\xff\xfe", b"\xfe\xff", b"\x00\x00\xfe\xff")
    )
    if body.startswith(b"\xef\xbb\xbf"):
        body = body[3:]
    groups, rfc_groups = [], []
    agents, rules, delays = [], [], []
    rfc_agents, rfc_rules, rfc_delays = [], [], []
    rfc_directives = False
    orphan = []
    seen_agent = directives = False
    # Only CR/LF delimit records: bytes.splitlines would also split CTLs.
    for line in body.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n"):
        line = line.split(b"#", 1)[0]
        start = 0
        while start < len(line) and line[start] in b" \t\v\f":
            start += 1
        end = start
        while end < len(line) and (
            65 <= line[end] <= 90 or 97 <= line[end] <= 122 or line[end] in b"_-"
        ):
            end += 1
        key = line[start:end].lower()
        if key not in (b"user-agent", b"allow", b"disallow", b"crawl-delay"):
            continue  # Other records never end a group.
        colon = end
        while colon < len(line) and line[colon] in b" \t":
            colon += 1
        if any(o not in b" \t" for o in line[:start]) or line[colon:colon + 1] != b":":
            unresolved = True  # Structural failure applies to the whole file.
            continue
        value = line[colon + 1:].strip(b" \t")
        if key == b"user-agent":
            seen_agent = True
            if directives:
                groups.append((agents, rules, delays))
                agents, rules, delays, directives = [], [], [], False
            if rfc_directives:
                rfc_groups.append((rfc_agents, rfc_rules, rfc_delays))
                rfc_agents, rfc_rules, rfc_delays, rfc_directives = [], [], [], False
            value = value.lower()
            rfc_agents.append(value)
            leading = 0
            while leading < len(value) and (97 <= value[leading] <= 122 or value[leading] in b"_-"):
                leading += 1
            if value == b"*" or value == token:
                agents.append(value)
            elif value.startswith(b"*") or value[:leading] == token or value in product:
                unresolved = True
                agents.append(value)
            else:
                agents.append(value)
        elif key in (b"allow", b"disallow", b"crawl-delay"):
            directives = bool(agents)
            if key == b"crawl-delay":
                if agents:
                    try:
                        delay = float(value)
                    except ValueError:
                        continue
                    if math.isfinite(delay) and delay >= 0:
                        delays.append(delay)
                        rfc_delays.append(delay)
                continue
            # Only Allow/Disallow end the RFC user-agent run, even if empty or malformed.
            rfc_directives = bool(rfc_agents)
            malformed = False
            if value:
                try:
                    value.decode("utf-8", errors="strict")
                except UnicodeDecodeError:
                    malformed = True
                malformed |= any(o <= 32 or o == 127 for o in value) or value[:1] not in (b"/", b"*")
                malformed |= any(
                    o == 37 and (i + 2 >= len(value) or any(h not in b"0123456789abcdefABCDEF" for h in value[i + 1:i + 3]))
                    for i, o in enumerate(value)
                )
                malformed |= key == b"allow" and b"$" in value[:-1]
            if key == b"allow" and (malformed or not seen_agent):
                continue
            if malformed or value:
                # None records an unresolved Disallow, selected only with its group.
                rule = (key == b"allow", None if malformed else value)
                (rules if seen_agent else orphan).append(rule)
                if seen_agent:
                    rfc_rules.append(rule)
    rfc_groups.append((rfc_agents, rfc_rules, rfc_delays))
    groups.append((agents, rules, delays))
    selected = [g for g in groups if token in g[0]] or [g for g in groups if b"*" in g[0]]
    effective = orphan + [rule for _names, values, _delays in selected for rule in values]
    rfc_selected = [g for g in rfc_groups if token in g[0]] or [g for g in rfc_groups if b"*" in g[0]]
    rfc_effective = orphan + [rule for _names, values, _delays in rfc_selected for rule in values]
    unresolved |= any(value is None for _allow, value in effective + rfc_effective)
    state = {"rules": rfc_effective, "unresolved": unresolved,
             "delay": max((d for _names, _rules, values in rfc_selected for d in values), default=0.0)}
    # Legacy grouping only conserves denials; identical lists need two evaluations.
    if effective != rfc_effective:
        state["legacy_rules"] = effective
    return state


def _robots_crawl_delay(body: str) -> float:
    """The same exact group selection drives both permission and pacing."""
    return _robots_parse(body.encode("utf-8"), USER_AGENT)["delay"]


def _robots_canonical(raw: bytes, *, rule: bool, reading: int) -> tuple[str, bool, int]:
    """R1 uses atomic escape tokens; R2 uses encoded canonical characters."""
    result = []
    anchored = False
    specificity = 0
    i = 0
    unreserved = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~"
    reserved = b":/?#[]@!&'()+,;="
    while i < len(raw):
        octet = raw[i]
        if octet == 37 and i + 2 < len(raw) and all(h in b"0123456789abcdefABCDEF" for h in raw[i + 1:i + 3]):
            octet = int(raw[i + 1:i + 3], 16)
            escaped = octet not in unreserved
            i += 3
        else:
            final = i == len(raw) - 1
            i += 1
            if rule and octet == 42:
                result.append("*")
                specificity += 1
                continue
            if rule and octet == 36 and final:
                anchored = True
                specificity += 1
                continue
            escaped = octet not in unreserved and (reading == 2 or octet not in reserved)
        if escaped:
            result.append(chr(0xE000 + octet) if reading == 1 else f"%{octet:02X}")
            specificity += 3
        else:
            result.append(chr(octet))
            specificity += 1
    return "".join(result), anchored, specificity


def _robots_match(pattern: str, anchored: bool, target: str) -> bool:
    """Leftmost segment matching, O(pattern length * target length), no backtracking."""
    segments = pattern.split("*")
    if not target.startswith(segments[0]):
        return False
    position = len(segments[0])
    if len(segments) == 1:
        return not anchored or position == len(target)
    for segment in segments[1:-1]:
        found = target.find(segment, position)
        if found < 0:
            return False
        position = found + len(segment)
    last = segments[-1]
    if anchored:
        return len(target) - len(last) >= position and target.endswith(last)
    return target.find(last, position) >= 0


def _robots_target(url: str) -> bytes:
    # Preserve params, a bare question mark, and the exact query; remove fragment.
    target = url.split("#", 1)[0]
    if "://" in target:
        target = target.split("://", 1)[1]
        cut = min((p for p in (target.find("/"), target.find("?")) if p >= 0), default=len(target))
        target = target[cut:]
    if not target.startswith("/"):
        target = "/" + target
    return target.encode("utf-8")


def _robots_check_target(url: str) -> None:
    _check_access(0, {})
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    state = _robots_states.get(origin)
    if state is None or state["unresolved"]:
        _robots_stop("robots_unresolved")
    target = _robots_target(url)
    path = target.split(b"?", 1)[0]
    if _robots_canonical(path, rule=False, reading=1)[0] == "/robots.txt":
        return
    decisions = []
    rule_sets = [state["rules"]]
    if "legacy_rules" in state:
        rule_sets.append(state["legacy_rules"])
    for rules in rule_sets:
        for reading in (1, 2):
            canonical = _robots_canonical(target, rule=False, reading=reading)[0]
            top = []
            best = -1
            for allow, value in rules:
                pattern, anchored, specificity = _robots_canonical(value, rule=True, reading=reading)
                if _robots_match(pattern, anchored, canonical):
                    if specificity > best:
                        top, best = [], specificity
                    if specificity == best:
                        top.append((allow, pattern, anchored))
            allows = {(pattern, anchored) for allow, pattern, anchored in top if allow}
            denies = {(pattern, anchored) for allow, pattern, anchored in top if not allow}
            decisions.append("allow" if not top or (allows and denies <= allows) else "disallow" if not allows else "ambiguous")
    if not all(d == "allow" for d in decisions):
        _robots_stop("robots_disallowed" if all(d == "disallow" for d in decisions) else "robots_ambiguous")


def _wait_for_request(url: str, floor: float = 0.0) -> None:
    _check_access(0, {})
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    delay = max(floor, _robots_delays.get(origin, 0.0))
    previous = _request_times.get(origin)
    if previous is not None:
        remaining = delay - (time.monotonic() - previous)
        if remaining > 0:
            time.sleep(remaining)
    _request_times[origin] = time.monotonic()


# ── Fetching ─────────────────────────────────────────────────────────

def _curl_response(url: str) -> tuple[int, dict[str, str], bytes, int]:
    """Capture status/headers separately so source bytes retain their encoding.

    curl performs one hop and no internal retry: Python must inspect every
    response before another request. Temporary metadata is never corpus data.
    """
    with tempfile.TemporaryDirectory() as scratch:
        headers_path = Path(scratch) / "headers"
        body_path = Path(scratch) / "body"
        try:
            result = subprocess.run(
                ["curl", "-sS", "--globoff", "--path-as-is", "--proto", "=http,https",
                 "--max-time", "30", "--dump-header", str(headers_path),
                 "--output", str(body_path), "--write-out", "%{http_code}",
                 "-H", "Accept-Charset: windows-1251,utf-8",
                 "-H", f"User-Agent: {USER_AGENT}", url],
                capture_output=True, timeout=60,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"curl timed out for {url}") from exc
        headers: dict[str, str] = {}
        if headers_path.exists():
            # Frame bytes before decoding: obs-text (notably NEL) is opaque.
            for raw_line in headers_path.read_bytes().splitlines():
                line = raw_line.decode("iso-8859-1")
                if line.startswith("HTTP/"):
                    headers = {}
                elif ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.strip(" \t").lower()] = value.strip(" \t")
        status = int(result.stdout.strip() or b"0")
        body = body_path.read_bytes() if body_path.exists() else b""
        return status, headers, body, result.returncode


def _curl_request(url: str, *, robots: bool = True) -> tuple[int, bytes, int]:
    _check_access(0, {})
    _robots_token(USER_AGENT)
    for _hop in range(9 if robots else 11):
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            _robots_stop("robots_unreachable: unsupported scheme")
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if robots and origin not in _robots_states:
            _robots_states[origin] = None
            _robots_delays[origin] = 0.0
            try:
                status, body, rc = _curl_request(f"{origin}/robots.txt", robots=False)
                state = _robots_parse(body if 200 <= status < 300 else b"", USER_AGENT)
                _robots_states[origin] = state
                _robots_delays[origin] = state["delay"]
            except AccessStopped:
                raise
            except RuntimeError as exc:
                _robots_stop(f"robots_unreachable: {type(exc).__name__}")
        if robots:
            _robots_check_target(url)
        _wait_for_request(url, DELAY_BETWEEN_PAGES)
        status, headers, body, rc = _curl_response(url)
        _check_access(status, headers, body.decode("utf-8", errors="replace"))
        if rc == 0 and status in {301, 302, 303, 307, 308} and headers.get("location"):
            url = urljoin(url, headers["location"])
            continue
        if not robots and (rc != 0 or not (200 <= status < 300 or 400 <= status < 500)):
            _robots_stop("robots_unreachable")
        return status, body, rc
    if not robots:
        _robots_stop("robots_unreachable: redirect limit")
    raise RuntimeError("Acquisition exceeded redirect limit")


def fetch_page(url: str, retries: int = 3) -> str:
    """Fetch windows-1251 content; denial stops instead of retrying or parsing."""
    for attempt in range(1, retries + 1):
        status, body, rc = _curl_request(url)
        if rc == 0 and status < 400 and body:
            break
        if 400 <= status < 500:
            raise RuntimeError(f"HTTP {status} for {url}")
        if attempt < retries:
            wait = attempt * 3
            print(f"    Retry {attempt}/{retries} for {url} (rc={rc}), waiting {wait}s...")
            time.sleep(wait)
    else:
        raise RuntimeError(f"curl failed for {url} after {retries} attempts: rc={rc} HTTP {status}")

    try:
        return body.decode("windows-1251")
    except UnicodeDecodeError:
        return body.decode("utf-8", errors="replace")


def get_author_works(author_id: int) -> tuple[list[dict], list[dict]]:
    """Get all works and bios for an author (handles pagination).

    Returns (works, bios) — both deduplicated by tid.
    """
    all_works = []
    all_bios = []
    page = 1
    max_pages_seen = 1

    while page <= max_pages_seen:
        url = f"{BASE_URL}/books/author.php?id={author_id}&page={page}"
        print(f"  Fetching author page {page}...", flush=True)
        html = fetch_page(url)

        parser = AuthorPageParser()
        parser.feed(html)

        all_works.extend(parser.works)
        all_bios.extend(parser.bios)

        if parser.page_links:
            max_pages_seen = max(max_pages_seen, max(parser.page_links))

        page += 1
        if page <= max_pages_seen:
            time.sleep(DELAY_BETWEEN_PAGES)

    # Deduplicate by tid
    def dedup(items):
        seen = set()
        unique = []
        for w in items:
            if w["tid"] not in seen:
                seen.add(w["tid"])
                unique.append(w)
        return unique

    return dedup(all_works), dedup(all_bios)


def scrape_work_text(
    tid: int,
    max_pages: int = 50,
    is_bio: bool = False,
    *,
    expected_author: str = "",
    expected_title: str = "",
) -> tuple[str, str]:
    """Scrape the full text of a work or bio. Returns (text, source_url)."""
    path_prefix = "bio" if is_bio else "books"
    all_text = ""
    source_url = f"{BASE_URL}/{path_prefix}/printit.php?tid={tid}"
    page = 1

    while page <= max_pages:
        url = f"{BASE_URL}/{path_prefix}/printit.php?tid={tid}&page={page}"
        html = fetch_page(url)
        if page == 1 and expected_author and expected_title:
            verify_source_content(
                html,
                expected_author=expected_author,
                expected_title=expected_title,
                source_url=source_url,
            )

        extractor = UkrlibTextExtractor()
        extractor.feed(html)
        page_text = extractor.get_text()

        if not page_text or len(page_text) < 50:
            if page > 1:
                break
            if not page_text:
                print(f"    Page {page}: no content found")
                break

        all_text += page_text + "\n\n"

        if f"page={page + 1}" not in html:
            break

        page += 1
        time.sleep(DELAY_BETWEEN_PAGES)

    return all_text.strip(), source_url


# ── Chunking (reused from scrape_litopys.py) ─────────────────────────

def chunk_text(
    text: str,
    work: str,
    source_url: str,
    min_tokens: int = CHUNK_MIN_TOKENS,
    max_tokens: int = CHUNK_MAX_TOKENS,
) -> list[dict]:
    """Split text into chunks at paragraph boundaries."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return []

    chunks = []
    current_text = ""
    chunk_idx = 0

    for para in paragraphs:
        current_tokens = len(current_text) // 4

        if current_tokens + len(para) // 4 > max_tokens and current_text:
            chunk_id = f"{hashlib.md5(work.encode(), usedforsecurity=False).hexdigest()[:8]}_c{chunk_idx:04d}"
            chunks.append({
                "chunk_id": chunk_id,
                "text": current_text.strip(),
                "source_url": source_url,
                "token_count": len(current_text.strip()) // 4,
            })
            chunk_idx += 1
            current_text = ""

        current_text += para + "\n\n"

    # Last chunk
    if current_text.strip() and len(current_text.strip()) // 4 >= min_tokens:
        chunk_id = f"{hashlib.md5(work.encode(), usedforsecurity=False).hexdigest()[:8]}_c{chunk_idx:04d}"
        chunks.append({
            "chunk_id": chunk_id,
            "text": current_text.strip(),
            "source_url": source_url,
            "token_count": len(current_text.strip()) // 4,
        })

    return chunks


# ── Progress Tracking ────────────────────────────────────────────────

PROGRESS_DIR = LITERARY_DIR / ".ukrlib_progress"


def is_done(author_slug: str) -> bool:
    return (PROGRESS_DIR / f"{author_slug}.done").exists()


def mark_done(author_slug: str, work_count: int = 0):
    PROGRESS_DIR.mkdir(parents=True, exist_ok=True)
    (PROGRESS_DIR / f"{author_slug}.done").write_text(f"works={work_count}")


def get_done_tids(output_path: Path) -> set[int]:
    """Extract already-scraped tids from existing JSONL file."""
    tids = set()
    if not output_path.exists():
        return tids
    with open(output_path, encoding="utf-8") as f:
        for line in f:
            try:
                chunk = json.loads(line)
                url = chunk.get("source_url", "")
                match = re.search(r"tid=(\d+)", url)
                if match:
                    tids.add(int(match.group(1)))
            except json.JSONDecodeError:
                continue
    return tids


# ── Audit ────────────────────────────────────────────────────────────

def audit_jsonl(path: Path, author_info: dict | None = None) -> tuple[bool, list[str]]:
    """Audit a JSONL file for data quality issues.

    Returns (passed, list_of_errors).
    """
    errors = []
    chunk_ids = set()
    total_chars = 0
    works = set()
    genres = set()
    chunk_count = 0

    with open(path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            try:
                chunk = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"Line {line_no}: invalid JSON: {e}")
                continue

            chunk_count += 1
            chunk_id = chunk.get("chunk_id", f"line_{line_no}")

            # Check required fields
            missing = JSONL_REQUIRED_FIELDS - set(chunk.keys())
            if missing:
                errors.append(f"Chunk {chunk_id}: missing fields: {missing}")

            # Check for empty text
            text = chunk.get("text", "")
            if not text or len(text) < 10:
                errors.append(f"Chunk {chunk_id}: empty or very short text ({len(text)} chars)")

            # Check alphabetic ratio (skip very short chunks)
            # Some authors (Skovoroda) wrote in Latin and Greek, so we check
            # total alphabetic content, not just Cyrillic
            if len(text) > 200:
                alpha = sum(1 for c in text if c.isalpha())
                alpha_ratio = alpha / len(text) if text else 0
                if alpha_ratio < 0.3:
                    errors.append(f"Chunk {chunk_id}: low alphabetic ratio ({alpha_ratio:.1%}) — possible HTML garbage")

            # Check for duplicate chunk_ids
            if chunk_id in chunk_ids:
                errors.append(f"Chunk {chunk_id}: duplicate chunk_id")
            chunk_ids.add(chunk_id)

            # Check author metadata matches
            if author_info:
                expected_author = author_info["name"]
                actual_author = chunk.get("author", "")
                if actual_author != expected_author:
                    errors.append(f"Chunk {chunk_id}: author mismatch: '{actual_author}' != '{expected_author}'")

            total_chars += len(text)
            works.add(chunk.get("work", ""))
            genres.add(chunk.get("genre", ""))

    # Print summary
    print(f"\n── Audit: {path.name} ──")
    print(f"   Chunks: {chunk_count}")
    print(f"   Works:  {len(works)}")
    print(f"   Genres: {', '.join(sorted(genres))}")
    print(f"   Chars:  {total_chars:,}")

    if errors:
        print(f"   ❌ FAIL ({len(errors)} errors):")
        for e in errors[:20]:
            print(f"      - {e}")
        if len(errors) > 20:
            print(f"      ... and {len(errors) - 20} more")
    else:
        print("   ✅ PASS")

    return len(errors) == 0, errors


def audit_cross_contamination(data_dir: Path) -> tuple[bool, list[str]]:
    """Detect cross-author contamination across all JSONL files.

    Flags files where >50% of work titles also appear in another author's file.
    Returns (passed, list_of_errors).
    """
    # Build work-title → set of filenames
    work_files: dict[str, set[str]] = {}
    file_works: dict[str, set[str]] = {}

    for path in sorted(data_dir.glob("ukrlib-*.jsonl")):
        titles = set()
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    c = json.loads(line)
                    w = c.get("work", "")
                    if ". " in w:
                        title = w.split(". ", 1)[1]
                        titles.add(title)
                        if title not in work_files:
                            work_files[title] = set()
                        work_files[title].add(path.name)
                except json.JSONDecodeError:
                    continue
        file_works[path.name] = titles

    errors = []
    for fname, titles in sorted(file_works.items()):
        if not titles:
            continue
        foreign = 0
        for title in titles:
            other_files = work_files[title] - {fname}
            if other_files:
                foreign += 1
        pct = 100 * foreign / len(titles)
        if pct > 50:
            errors.append(f"{fname}: {foreign}/{len(titles)} works ({pct:.0f}%) also appear in other author files — likely contaminated")

    print("\n── Cross-Author Contamination Check ──")
    if errors:
        print(f"   ❌ FAIL ({len(errors)} contaminated files):")
        for e in errors:
            print(f"      - {e}")
    else:
        print("   ✅ PASS — no cross-contamination detected")

    return len(errors) == 0, errors


# ── Main Scraping Logic ─────────────────────────────────────────────

def scrape_author(slug: str, author_info: dict, dry_run: bool = False,
                  include_bios: bool = False) -> int:
    """Scrape all works for one author with work-level resume.

    Returns total chunks in the output file (not just new ones).
    """
    author_id = author_info["id"]
    if author_id in BLACKLISTED_IDS:
        print(f"\n[{slug}] SKIPPED — author id={author_id} is blacklisted (broken ukrlib mapping)")
        return 0
    author_name = author_info["name"]
    source_author = author_info.get("source_author", "")
    genre_default = author_info["genre_default"]
    period = author_info["period"]

    output_path = LITERARY_DIR / f"ukrlib-{slug}.jsonl"

    if is_done(slug) and not dry_run:
        existing = 0
        if output_path.exists():
            with open(output_path, encoding="utf-8") as f:
                existing = sum(1 for _ in f)
        print(f"\n[{slug}] Already done ({existing} chunks). Use --force to re-scrape.")
        return existing

    print(f"\n{'='*60}")
    print(f"[{slug}] {author_info['full_name']} ({author_info['years']})")
    print(f"{'='*60}")

    # Get work list
    works, bios = get_author_works(author_id)
    print(f"  Found {len(works)} works, {len(bios)} bios")

    if dry_run:
        for w in works:
            print(f"    tid={w['tid']:6d}  {w['title']}")
        if include_bios:
            for b in bios:
                print(f"    tid={b['tid']:6d}  [BIO] {b['title']}")
        return 0

    # Work-level resume: check which tids are already scraped
    done_tids = get_done_tids(output_path)
    pending_works = [w for w in works if w["tid"] not in done_tids]
    pending_bios = [b for b in bios if b["tid"] not in done_tids] if include_bios else []

    if done_tids:
        print(f"  Resume: {len(done_tids)} tids already scraped, {len(pending_works)} works + {len(pending_bios)} bios pending")

    total_items = pending_works + pending_bios
    if not total_items:
        existing = 0
        if output_path.exists():
            with open(output_path, encoding="utf-8") as f:
                existing = sum(1 for _ in f)
        print(f"  All works already scraped ({existing} chunks in file)")
        mark_done(slug, len(works) + len(bios))
        return existing

    new_chunks = 0

    # Resume data and new chunks both go through a sibling staging file. The
    # current output remains untouched until every newly acquired row validates.
    with staged_jsonl(output_path) as staged_path:
        _copy_existing_jsonl(output_path, staged_path)
        with staged_path.open("a", encoding="utf-8") as f:
            for i, work_info in enumerate(total_items, 1):
                tid = work_info["tid"]
                title = work_info["title"]
                is_bio = work_info in pending_bios
                genre = "biography" if is_bio else guess_genre(title, genre_default)

                label = "[BIO] " if is_bio else ""
                print(f"\n  [{i}/{len(total_items)}] {label}{title} (tid={tid}, genre={genre})")
                try:
                    text, source_url = scrape_work_text(
                        tid,
                        is_bio=is_bio,
                        expected_author=source_author,
                        expected_title=title,
                    )
                except AccessStopped:
                    raise
                except Exception as e:
                    print(f"    ERROR: {e}")
                    continue

                if not text or len(text) < 100:
                    print(f"    Skipped: too short ({len(text)} chars)")
                    continue

                work_title = f"{author_info['full_name']}. {title}"
                chunks = chunk_text(text, work_title, source_url)

                for chunk in chunks:
                    # `author_info["years"]` is a lifespan, not a work date.
                    # JSON null is the loader unknown (`_coerce_year` → NULL).
                    # Work listings carry tid and title only, so there is no
                    # source work-date to copy. Resumed rows are left as-is.
                    chunk.update({
                        "work": work_title,
                        "author": author_name,
                        "year": None,
                        "genre": genre,
                        "language_period": period,
                    })
                    f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

                print(f"    {len(text):,} chars → {len(chunks)} chunks")
                new_chunks += len(chunks)

                if i < len(total_items):
                    time.sleep(DELAY_BETWEEN_WORKS)

    # Count total chunks in file
    total_in_file = 0
    if output_path.exists():
        with open(output_path, encoding="utf-8") as f:
            total_in_file = sum(1 for _ in f)

    if new_chunks > 0:
        print(f"\n  Added {new_chunks} new chunks (total in file: {total_in_file})")
    mark_done(slug, len(works) + (len(bios) if include_bios else 0))

    return total_in_file


# ── Folk / народна творчість (/narod/ section) ───────────────────────
# ukrlib's folklore lives under a DIFFERENT URL scheme than /books/:
#   genre listing: /narod/book.php?id={genre_id}
#   work text:     /narod/printout.php?id={genre_id}&bookid={bookid}  (full text)
# Folk texts are anonymous → attributed to «Народна творчість» (consistent
# attribution so verify_quote resolves cleanly; sidesteps the #804 author-poison
# failure class). Curated allowlist (NOT whole-genre) so we never ingest the
# Велесова книга forgery (genre 11 / bookid 0) or the prose казки mixed into
# Народний епос. Reuses the shared windows-1251 fetch + <article> extractor.
NAROD_AUTHOR = "Народна творчість"
NAROD_PERIOD = "middle_ukrainian"  # Cossack-era oral epos (XVI–XVIII)
NAROD_YEAR = 1600  # approximate composition era; oral tradition, no fixed date

# Authentic-folk genre coverage on ukrlib /narod/.
# Song genres are crawled WHOLESALE (every work listed under them is an authentic
# folk song). Two genres need curation and are NOT crawled wholesale:
#   • genre 11 (Народний епос) mixes in the «Велесова книга» FORGERY (bookid 0)
#     and prose казки (bookids 11–14) → INCLUDE-list the authentic думи/пісні only.
#   • Веснянки live under id=0, which `book.php?id=0` does NOT enumerate (id=0 is
#     falsy server-side) → explicit allowlist (bookids verified from the /narod/ index).
# genre_id → (label, genre_tag) for the wholesale-crawled song genres:
NAROD_SONG_GENRES = {
    2: ("Жниварські пісні", "harvest_song"),
    3: ("Історичні пісні та коломийки", "historical_song"),
    5: ("Колядки", "carol"),
    6: ("Колядки й щедрівки", "carol"),
    10: ("Народна лірика", "lyric_song"),
    13: ("Народні балади", "ballad"),
    14: ("Народні думи", "duma"),
    18: ("Народні пісні", "folk_song"),
    19: ("Обжинкові пісні", "harvest_song"),
    23: ("Пісні-балади", "ballad"),
    26: ("Соціально-побутові пісні", "lyric_song"),
    27: ("Щедрівки", "carol"),
}
# Curated / non-enumerable genres: explicit (bookid, title) allowlists.
NAROD_CURATED = [
    {"genre_id": 0, "label": "Веснянки", "genre_tag": "spring_song", "works": [
        (0, "Ой весна, весна, ти красна"),
        (1, "Веснянки"),
        (2, "Ой виорю я нивку широкую"),
    ]},
    {"genre_id": 11, "label": "Народний епос", "genre_tag": "duma", "works": [
        (1, "Втеча трьох братів з Азова"),
        (2, "Дума про Олексія Поповича (Гей, не дивуйте, добрії люди)"),
        (3, "Зажурилась Україна"),
        (4, "Максим козак Залізняк"),
        (5, "Ой на горі да женці жнуть"),
    ]},
]
# Per-work hard exclusions (genre_id, bookid) — belt-and-braces against any
# forgery/prose that a future listing change could surface in a song genre.
NAROD_EXCLUDE = {(11, 0), (11, 11), (11, 12), (11, 13), (11, 14)}


def _discover_narod_bookids(genre_id: int) -> list[tuple[int, str]]:
    """Crawl `/narod/book.php?id=N` → sorted [(bookid, title), …] for every work.

    Handles both single- and double-quoted `href` (ukrlib mixes the two).
    """
    html = fetch_page(f"{BASE_URL}/narod/book.php?id={genre_id}")
    rx = re.compile(rf"printout\.php\?id={genre_id}&bookid=(\d+)['\"]>([^<]+)<")
    seen: dict[int, str] = {}
    for bid_s, title in rx.findall(html):
        bid = int(bid_s)
        seen.setdefault(bid, title.strip())
    return sorted(seen.items())


def _build_narod_worklist() -> list[dict]:
    """Assemble the full folk worklist: song genres crawled + curated allowlists."""
    works: list[dict] = []
    for gid, (label, tag) in NAROD_SONG_GENRES.items():
        for bid, title in _discover_narod_bookids(gid):
            if (gid, bid) in NAROD_EXCLUDE:
                continue
            works.append({"genre_id": gid, "bookid": bid, "title": title,
                          "genre": tag, "genre_label": label})
    for cfg in NAROD_CURATED:
        for bid, title in cfg["works"]:
            if (cfg["genre_id"], bid) in NAROD_EXCLUDE:
                continue
            works.append({"genre_id": cfg["genre_id"], "bookid": bid, "title": title,
                          "genre": cfg["genre_tag"], "genre_label": cfg["label"]})
    return works


def scrape_narod_work(genre_id: int, bookid: int) -> tuple[str, str]:
    """Scrape one folk work from the /narod/ printout (full-text) page.

    Returns (text, source_url). The printout page renders the complete text in a
    single <article>, so a single fetch suffices (no pagination).
    """
    source_url = f"{BASE_URL}/narod/printout.php?id={genre_id}&bookid={bookid}"
    html = fetch_page(source_url)
    extractor = UkrlibTextExtractor()
    extractor.feed(html)
    return extractor.get_text(), source_url


def scrape_narod(dry_run: bool = False) -> int:
    """Scrape the full ukrlib /narod/ folk worklist into one JSONL.

    Song genres are crawled wholesale; Народний епос and веснянки use curated
    allowlists (forgery/prose-safe). Idempotent: rewrites ukrlib-narod-dumy.jsonl
    each run. Folk songs are short, so chunk with a low min_tokens floor so short
    texts aren't dropped; any work whose printout page is empty (<50 chars) is
    skipped so a stale curated bookid silently drops out.
    """
    output_path = LITERARY_DIR / "ukrlib-narod-dumy.jsonl"
    worklist = _build_narod_worklist()
    n = len(worklist)
    print(f"\n{'='*60}\n[narod] {NAROD_AUTHOR} — {n} works\n{'='*60}")

    if dry_run:
        for w in worklist:
            print(f"    genre={w['genre_id']:>2} bookid={w['bookid']:>3}  [{w['genre']:<15}]  {w['title']}")
        return 0

    total_chunks = 0
    with staged_jsonl(output_path) as staged_path, staged_path.open(
        "w", encoding="utf-8"
    ) as f:
        for i, w in enumerate(worklist, 1):
            print(f"\n  [{i}/{n}] {w['title']} (genre={w['genre_id']}, bookid={w['bookid']})")
            try:
                text, source_url = scrape_narod_work(w["genre_id"], w["bookid"])
            except AccessStopped:
                raise
            except Exception as e:
                print(f"    ERROR: {e}")
                continue
            if not text or len(text) < 50:
                print(f"    Skipped: too short ({len(text)} chars)")
                continue
            work_title = f"{NAROD_AUTHOR}. {w['title']}"
            chunks = chunk_text(text, work_title, source_url, min_tokens=20)
            for chunk in chunks:
                chunk.update({
                    "work": work_title,
                    "author": NAROD_AUTHOR,
                    "year": NAROD_YEAR,
                    "genre": w["genre"],
                    "language_period": NAROD_PERIOD,
                })
                f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
            print(f"    {len(text):,} chars → {len(chunks)} chunks  [{w['genre']}]")
            total_chunks += len(chunks)
            if i < n:
                time.sleep(DELAY_BETWEEN_WORKS)

    print(f"\n  [narod] {total_chunks} chunks from {n} works → {output_path.name}")
    return total_chunks


def main():
    parser = argparse.ArgumentParser(description="Scrape Ukrainian literary canon from ukrlib.com.ua")
    parser.add_argument("--priority", choices=["P1", "P2", "P3", "all"], help="Scrape authors by priority")
    parser.add_argument("--author", type=str, help="Scrape a specific author by slug")
    parser.add_argument("--tid", type=int, help="Scrape a single work by tid")
    parser.add_argument("--work", type=str, help="Work title (for --tid)")
    parser.add_argument("--author-name", type=str, help="Author name (for --tid)")
    parser.add_argument("--list", action="store_true", help="List available authors")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be scraped")
    parser.add_argument("--force", action="store_true", help="Re-scrape even if already done")
    parser.add_argument("--include-bios", action="store_true", help="Also scrape biography pages")
    parser.add_argument("--audit", action="store_true", help="Run audit after scraping")
    parser.add_argument("--audit-only", action="store_true", help="Audit existing files (no network)")
    parser.add_argument("--narod", action="store_true",
                        help="Scrape the curated народна творчість (folk) allowlist from /narod/")
    args = parser.parse_args()

    all_defined = {**P1_AUTHORS, **P2_AUTHORS, **P3_AUTHORS}

    if args.list:
        for label, authors in [("P1 (Core Canon)", P1_AUTHORS), ("P2 (Extended Canon)", P2_AUTHORS),
                                ("P3 (Розстріляне відродження + curriculum)", P3_AUTHORS)]:
            print(f"\n{label}:")
            for slug, info in authors.items():
                done = " [DONE]" if is_done(slug) else ""
                print(f"  {slug:20s} id={info['id']:3d}  {info['full_name']} ({info['years']}){done}")
        print(f"\nTotal: {len(all_defined)} authors")
        return

    # Audit-only mode: no network, just validate existing JSONL files
    if args.audit_only:
        files = sorted(LITERARY_DIR.glob("ukrlib-*.jsonl"))
        if not files:
            print("No ukrlib JSONL files found.")
            return

        passed = 0
        failed = 0
        for path in files:
            slug = path.stem.replace("ukrlib-", "")
            author_info = all_defined.get(slug)
            ok, _ = audit_jsonl(path, author_info)
            if ok:
                passed += 1
            else:
                failed += 1

        # Cross-contamination check
        cross_ok, _ = audit_cross_contamination(LITERARY_DIR)
        if not cross_ok:
            failed += 1

        print(f"\n{'='*60}")
        print(f"Audit complete: {passed} passed, {failed} failed out of {len(files)} files")
        print(f"{'='*60}")
        return

    if args.narod:
        scrape_narod(dry_run=args.dry_run)
        return

    if args.force and PROGRESS_DIR.exists():
        for f in PROGRESS_DIR.glob("*.done"):
            f.unlink()
        print("Cleared progress markers.")

    if args.tid:
        # Single work mode
        if not args.work:
            args.work = f"Невідомий твір (tid={args.tid})"
        if not args.author_name:
            args.author_name = "Невідомий"

        print(f"Scraping single work: {args.work} (tid={args.tid})")
        text, source_url = scrape_work_text(args.tid)
        if not text:
            print("No text extracted!")
            return

        chunks = chunk_text(text, args.work, source_url)
        for chunk in chunks:
            chunk.update({
                "work": args.work,
                "author": args.author_name,
                "year": 0,
                "genre": "prose",
                "language_period": "modern",
            })

        slug = re.sub(r"[^\w\s-]", "", args.work.lower())
        slug = re.sub(r"[\s]+", "-", slug)[:60]
        output_path = LITERARY_DIR / f"ukrlib-single-{slug}.jsonl"
        with staged_jsonl(output_path) as staged_path, staged_path.open(
            "w", encoding="utf-8"
        ) as f:
            for chunk in chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
        print(f"\n{len(text):,} chars → {len(chunks)} chunks → {output_path.name}")
        return

    # Determine which authors to scrape
    target_authors = {}
    if args.author:
        if args.author not in all_defined:
            print(f"Unknown author '{args.author}'. Use --list to see available.")
            return
        target_authors = {args.author: all_defined[args.author]}
    elif args.priority == "P1":
        target_authors = P1_AUTHORS
    elif args.priority == "P2":
        target_authors = P2_AUTHORS
    elif args.priority == "P3":
        target_authors = P3_AUTHORS
    elif args.priority == "all":
        target_authors = all_defined
    else:
        parser.print_help()
        return

    # Scrape
    t0 = time.time()
    grand_total = 0
    for slug, info in target_authors.items():
        n = scrape_author(slug, info, dry_run=args.dry_run, include_bios=args.include_bios)
        grand_total += n

    elapsed = time.time() - t0
    if not args.dry_run:
        print(f"\n{'='*60}")
        print(f"Grand total: {grand_total:,} chunks in {elapsed:.0f}s")
        print(f"{'='*60}")

    # Post-scrape audit
    if args.audit and not args.dry_run:
        print(f"\n{'='*60}")
        print("Running post-scrape audit...")
        print(f"{'='*60}")
        passed = 0
        failed = 0
        for slug in target_authors:
            path = LITERARY_DIR / f"ukrlib-{slug}.jsonl"
            if path.exists():
                ok, _ = audit_jsonl(path, target_authors[slug])
                if ok:
                    passed += 1
                else:
                    failed += 1

        # Cross-contamination check
        cross_ok, _ = audit_cross_contamination(LITERARY_DIR)
        if not cross_ok:
            failed += 1

        print(f"\nAudit: {passed} passed, {failed} failed")


if __name__ == "__main__":
    main()
