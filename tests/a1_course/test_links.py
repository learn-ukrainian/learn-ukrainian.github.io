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
OPEN = {"status": 200, "title": "How to say А"}


@pytest.fixture
def page(tmp_path: Path) -> Page:
    """A lesson with one link and one video."""
    (tmp_path / "index.html").write_text(PAGE, encoding="utf-8")
    (tmp_path / "a1").mkdir()
    (tmp_path / "a1/index.html").write_text("", encoding="utf-8")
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
    faults = "\n".join(map(str, links.link_faults(page, page.path.parent, facts)))
    assert facts.keys() == {SOURCE, VIDEO}
    assert (bool(faults), fault in faults) == (bool(fault), True), faults


@pytest.mark.parametrize(
    ("link", "fault"),
    [
        ("/a1/", ""),
        ("/a1/#words", ""),
        ("#here", ""),
        ("/lexicon/кіт/", ""),  # made on demand
        ("mailto:a@example.org", ""),
        ("#top", ""),
        ("/lexicon/a1/kit/", ""),
        ("/lexicon/a1/gone/", "link “There”: /lexicon/a1/gone/ is not on the site"),
        ("/lexicon/a1/kit/#gone", "the page has no such part"),
        ("/a2/", "link “There”: /a2/ is not on the site"),
        ("#gone", "link “There”: #gone: the page has no such part"),
        ("/a1/#gone", "link “There”: /a1/#gone: the page has no such part"),
    ],
)
def test_a_lost_place_on_the_site_is_caught(link: str, fault: str, tmp_path: Path) -> None:
    """Defect class: a page or a part of a page got another name, and the link to it did not."""
    lesson = f"<main><h1 id='here'>Hi</h1><a href='{link}'>There</a>"
    for name, text in (("a1", "<h2 id='words'>"), ("lexicon/a1/kit", "<h1>кіт</h1>"), ("lesson", lesson)):
        (tmp_path / name).mkdir(parents=True)
        (tmp_path / name / "index.html").write_text(text, encoding="utf-8")
    page = read_page(tmp_path / "lesson/index.html", 1)
    faults = "\n".join(map(str, links.link_faults(page, tmp_path, {})))
    assert (bool(faults), fault in faults) == (bool(fault), True), faults


def test_a_new_address_must_be_opened(page: Page) -> None:
    """Defect class: an address added after the check passes unseen."""
    assert "nobody has opened" in str(links.link_faults(page, page.path.parent, {SOURCE: OPEN})[0])
    assert links.ask_links(page, {SOURCE: OPEN, VIDEO: OPEN}) == {SOURCE: OPEN, VIDEO: OPEN}


def test_a_person_can_open_what_refuses_a_machine(page: Page) -> None:
    """Defect class: a good page fails for ever, or what a person has seen is lost at the next run."""
    seen = {SOURCE: {"status": 403, "opened": True}, VIDEO: OPEN}
    assert links.ask_links(page, seen) == seen
    assert links.link_faults(page, page.path.parent, seen) == []
    untitled = {SOURCE: OPEN, VIDEO: {"status": 403, "opened": True}}
    assert "letter card А: its video is called “”" in str(links.link_faults(page, page.path.parent, untitled)[0])
    assert "does not open (403)" in str(links.link_faults(page, page.path.parent, {**seen, SOURCE: {"status": 403}})[0])


def test_the_video_of_another_letter_is_caught(page: Page, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect class: two letter cards have changed videos."""
    fault = "letter card А: its video is called “How to say Б”"
    test_a_lost_address_is_caught("nothing", None, fault, page, monkeypatch, "How to say Б")


def test_link_check_sends_project_identity_and_stops_on_refusal_without_browser_fallback(
    page: Page,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Defect class: link checker impersonates a browser or retries a 403 refusal with a browser User-Agent."""
    from scripts.lib.request_identity import PROJECT_CONTACT_URL, contains_browser_token

    seen_headers: list[str] = []

    def refuse(request: Any, timeout: int) -> io.BytesIO:
        seen_headers.append(request.get_header("User-agent") or "")
        raise HTTPError(request.full_url, 403, "Forbidden", {}, None)  # type: ignore[arg-type]

    monkeypatch.setattr(links, "urlopen", refuse)
    facts = links.ask_links(page, {VIDEO: OPEN})
    assert facts[SOURCE] == {"status": 403}
    assert len(seen_headers) == 1
    assert PROJECT_CONTACT_URL in seen_headers[0]
    assert contains_browser_token(seen_headers[0]) is None
    assert "@" not in seen_headers[0]
    faults = "\n".join(map(str, links.link_faults(page, page.path.parent, facts)))
    assert "does not open (403)" in faults
