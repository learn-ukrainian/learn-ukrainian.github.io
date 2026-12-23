"""Addresses outside the site: every link and every video of an A1 lesson must open. They are asked once, by hand;
the answer stands in the receipt.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from scripts.a1_course.page import Fault, Page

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
        with urlopen(Request(asked, headers={"User-Agent": "Mozilla/5.0 (link check)"}), timeout=20) as answer:
            return {"status": answer.status, **({"title": json.load(answer)["title"]} if video else {})}
    except HTTPError as error:
        return {"status": error.code}
    except OSError, HTTPException, ValueError:  # no route, too slow, broken off, not an answer
        return {"status": 0}


def _opens(fact: dict[str, Any]) -> bool:
    """Some sites refuse a machine. A person who has opened the page adds "opened": true to its receipt."""
    return bool(fact.get("status") == 200 or fact.get("opened"))


def ask_links(page: Page, known: dict[str, Any]) -> dict[str, Any]:
    """Facts about each address. One that opened before is not asked again."""
    new = [address for address in addresses(page) if not _opens(known.get(address, {}))]
    with ThreadPoolExecutor(4) as pool:
        answers = dict(zip(new, pool.map(_open, new), strict=True))
    return {address: answers.get(address) or known[address] for address in sorted(addresses(page))}


def link_faults(page: Page, facts: dict[str, Any]) -> list[Fault]:
    found = []
    for address, place in addresses(page).items():
        if address not in facts:
            found.append((place, f"nobody has opened {address}; run the check with --receipts"))
        elif not _opens(facts[address]):
            found.append((place, f"{address} does not open ({facts[address]['status'] or 'no answer'})"))
    for card in (card for part in page.components if part.name == "LetterGrid" for card in part.props["letters"]):
        title = facts.get(f"https://www.youtube.com/watch?v={card.get('video')}", {}).get("title", card["upper"])
        if not re.search(rf"\b{card['upper']}\b", title):
            found.append((f"letter card {card['upper']}", f"its video is called “{title}”"))
    return [Fault(page.lesson, place, reason) for place, reason in found]
