"""Addresses outside the site: every link and every video of an A1 lesson must open. They are asked once, by hand;
the answer stands in the receipt.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from scripts.a1_course.page import Fault, Page
from scripts.lib.request_identity import build_user_agent

USER_AGENT = build_user_agent("learn-ukrainian-a1-links")

WORD_PAGE = re.compile(r"/lexicon/[^/]+/?")  # made on demand by site/src/pages/404.astro, not by the build
VIDEO = re.compile(r"(?:youtu\.be/|[?&]v=|/embed/)([\w-]{11})")


def addresses(page: Page) -> dict[str, str]:
    """Each outside address with its place on the page. A video is always written as its watch page."""
    found: dict[str, str] = {}

    def add(address: str, place: str) -> None:
        if match := VIDEO.search(address):
            address = f"https://www.youtube.com/watch?v={match[1]}"
        if address.startswith("http"):
            found.setdefault(address.split("#")[0], place)

    def walk(value: Any, place: str, key: str = "") -> None:
        if isinstance(value, str):
            add(f"https://youtu.be/{value}" if key == "video" and re.fullmatch(r"[\w-]{11}", value) else value, place)
        elif isinstance(value, dict | list):
            for name, item in value.items() if isinstance(value, dict) else ((key, item) for item in value):
                walk(item, place, name)

    for link in page.soup.select("main a[href]"):
        add(str(link["href"]), f"link “{' '.join(link.get_text().split())}”")
    for part in page.components:
        walk(part.props, part.name)
    return found


def _open(address: str) -> dict[str, Any]:
    """The answer of the other site. YouTube says 200 for a lost video, so its short description is asked instead."""
    video = VIDEO.search(address)
    asked = f"https://www.youtube.com/oembed?format=json&url={quote(address, safe='')}" if video else address
    asked = quote(asked, safe=":/?&=%#+,;@()!*'~$")
    try:
        with urlopen(Request(asked, headers={"User-Agent": USER_AGENT}), timeout=20) as answer:
            return {"status": answer.status, **({"title": json.load(answer)["title"]} if video else {})}
    except HTTPError as error:
        return {"status": error.code}
    except OSError, HTTPException, ValueError:  # no route, too slow, broken off, not an answer
        return {"status": 0}


def _opens(fact: dict[str, Any]) -> bool:
    """Some sites refuse a machine. A person who has opened the page adds "opened": true to its receipt, and for a
    letter's video its "title"."""
    return bool(fact.get("status") == 200 or fact.get("opened"))


def ask_links(page: Page, known: dict[str, Any]) -> dict[str, Any]:
    """Facts about each address. One that opened before is not asked again."""
    new = [address for address in addresses(page) if not _opens(known.get(address, {}))]
    with ThreadPoolExecutor(4) as pool:
        answers = dict(zip(new, pool.map(_open, new), strict=True))
    return {address: answers.get(address) or known[address] for address in sorted(addresses(page))}


def _here(page: Page, dist: Path) -> list[tuple[str, str]]:
    """Links that stay on the site: the page and the part of it they name must exist."""
    found = []
    home = f"/{page.path.parent.relative_to(dist).as_posix()}/"
    for link in page.soup.select("main a[href]"):
        href = str(link["href"])
        address = urlsplit(urljoin(home, href))
        if address.scheme or address.netloc:
            continue
        file = dist / unquote(address.path).lstrip("/")
        file = file / "index.html" if file.is_dir() else file
        place = f"link “{' '.join(link.get_text().split())}”"
        if not file.is_file() and WORD_PAGE.fullmatch(address.path):
            continue
        if not file.is_file():
            found.append((place, f"{href} is not on the site"))
        elif address.fragment not in ("", "top"):  # every page has a top
            target = page.soup if file == page.path else BeautifulSoup(file.read_bytes(), "html.parser")
            if not target.find(id=unquote(address.fragment)):
                found.append((place, f"{href}: the page has no such part"))
    return found


def link_faults(page: Page, dist: Path, facts: dict[str, Any]) -> list[Fault]:
    found = _here(page, dist)
    for address, place in addresses(page).items():
        if address not in facts:
            found.append((place, f"nobody has opened {address}; run the check with --receipts"))
        elif not _opens(facts[address]):
            found.append((place, f"{address} does not open ({facts[address].get('status') or 'no answer'})"))
    for card in (card for part in page.components if part.name == "LetterGrid" for card in part.props["letters"]):
        fact = facts.get(f"https://www.youtube.com/watch?v={card.get('video')}", {})
        title = fact.get("title", "")
        if _opens(fact) and not re.search(rf"\b{card['upper']}\b", title):
            found.append((f"letter card {card['upper']}", f"its video is called “{title}”"))
    return [Fault(page.lesson, place, reason) for place, reason in found]
