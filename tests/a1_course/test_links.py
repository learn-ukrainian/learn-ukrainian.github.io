"""An address outside the site that does not open must be found."""

from __future__ import annotations

import io
import json
from http.client import IncompleteRead
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError

import pytest

from scripts.a1_course import links
from scripts.a1_course.page import Page, read_page

SOURCE = "https://commons.wikimedia.org/wiki/File:Uk-кіт.ogg"
VIDEO = "https://www.youtube.com/watch?v=hvB3VpcR3ZE"
PAGE = f"""<main><h1>Hello!</h1><p><a href="{SOURCE}">кіт</a> <a href="/a1/">Course</a></p>
<astro-island opts='{{"name":"LetterGrid"}}' props='{{"letters":[1,[[0,{{"upper":[0,"А"],"video":[0,"hvB3VpcR3ZE"]}}]]]}}'></astro-island></main>"""
OPEN = {"status": 200}


@pytest.fixture
def page(tmp_path: Path) -> Page:
    """A lesson with one link and one video."""
    (tmp_path / "index.html").write_text(PAGE, encoding="utf-8")
    return read_page(tmp_path / "index.html", 1)


@pytest.mark.parametrize(
    ("lost", "error", "fault"),
    [
        ("nothing", None, ""),
        ("commons", HTTPError("", 404, "", {}, None), f"link “кіт”: {SOURCE} does not open (404)"),  # type: ignore[arg-type]
        ("oembed", HTTPError("", 404, "", {}, None), f"LetterGrid: {VIDEO} does not open (404)"),  # type: ignore[arg-type]
        ("commons", URLError("no route"), "does not open (no answer)"),
        ("commons", ConnectionResetError(), "does not open (no answer)"),
        ("oembed", IncompleteRead(b""), "does not open (no answer)"),
    ],
)
def test_a_lost_address_is_caught(
    lost: str,
    error: Exception | None,
    fault: str,
    page: Page,
    monkeypatch: pytest.MonkeyPatch,
    title: str = "How to say А",
) -> None:
    """Defect class: a link or a video that does not open reaches the reader."""

    def answer(request: Any, timeout: int) -> io.BytesIO:
        if error and lost in request.full_url:
            raise error
        body = io.BytesIO(json.dumps({"title": title}).encode())
        body.status = 200  # type: ignore[attr-defined]
        return body

    monkeypatch.setattr(links, "urlopen", answer)
    facts = links.ask_links(page, {})
    faults = "\n".join(map(str, links.link_faults(page, facts)))
    assert facts.keys() == {SOURCE, VIDEO}
    assert (bool(faults), fault in faults) == (bool(fault), True), faults


def test_a_new_address_must_be_opened(page: Page) -> None:
    """Defect class: an address added after the check passes unseen."""
    assert "nobody has opened" in str(links.link_faults(page, {SOURCE: OPEN})[0])
    assert links.ask_links(page, {SOURCE: OPEN, VIDEO: OPEN}) == {SOURCE: OPEN, VIDEO: OPEN}


def test_a_person_can_open_what_refuses_a_machine(page: Page) -> None:
    """Defect class: a good page fails for ever, or what a person has seen is lost at the next run."""
    seen = {SOURCE: {"status": 403, "opened": True}, VIDEO: OPEN}
    assert links.ask_links(page, seen) == seen
    assert links.link_faults(page, seen) == []
    assert "does not open (403)" in str(links.link_faults(page, {**seen, SOURCE: {"status": 403}})[0])


def test_the_video_of_another_letter_is_caught(page: Page, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: two letter cards have changed videos."""
    fault = "letter card А: its video is called “How to say Б”"
    test_a_lost_address_is_caught("nothing", None, fault, page, monkeypatch, "How to say Б")
