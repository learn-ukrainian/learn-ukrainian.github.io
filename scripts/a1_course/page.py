"""Read a built A1 lesson page: its text with the place of each line, and its exercises with their data."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from bs4.element import Tag

ACUTE = "\u0301"
CYRILLIC = re.compile("[\u0400-\u04ff]")
EXERCISE = re.compile(r"Exercise (\d+)\b")
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
# Text belongs to the nearest of these tags around it; other tags stand inside a line.
BLOCKS = (*HEADINGS, "p", "li", "td", "th", "dt", "dd", "figcaption", "summary", "blockquote", "div", "nav", "section",
          "header", "footer", "article", "aside", "main", "text")  # fmt: skip
LABELS = ("alt", "aria-label", "title", "placeholder")
ADDRESS = re.compile(r"(?:https?:|data:|/)\S*$")


@dataclass(frozen=True)
class Fault:
    lesson: int
    place: str
    reason: str

    def __str__(self) -> str:
        return f"lesson {self.lesson}: {self.place}: {self.reason}"


@dataclass(frozen=True)
class Line:
    """One piece of text a learner meets. ``kind`` is text, heading, label or data (inside an exercise component)."""

    text: str
    place: str
    kind: str
    in_exercise: bool
    key: str = ""
    activity: bool = False


@dataclass
class Component:
    """A React component on the page: its name, its data and the HTML that is there before the learner acts."""

    name: str
    props: dict[str, Any]
    html: Tag
    place: str = ""


@dataclass
class Exercise:
    number: int
    title: str
    parts: list[Component] = field(default_factory=list)
    recordings: set[str] = field(default_factory=set)
    text: list[str] = field(default_factory=list)


@dataclass
class Page:
    lesson: int
    path: Path
    soup: BeautifulSoup
    title: str = ""
    lines: list[Line] = field(default_factory=list)
    components: list[Component] = field(default_factory=list)
    exercises: list[Exercise] = field(default_factory=list)
    passage: list[str] | None = None
    meanings: dict[str, str] = field(
        default_factory=dict
    )  # what the lesson presents as new, outside the exercises: word -> English
    root: Path | None = None
    edition: str | None = None
    native: bool = False  # React practice rendered directly, without Astro islands
    transcripts: dict[str, str] = field(default_factory=dict)


def plain(text: str) -> str:
    """A Ukrainian text without stress marks, in small letters."""
    return text.replace(ACUTE, "").lower()


def letter_cards(page: Page) -> list[dict[str, Any]]:
    return [card for part in page.components if part.name == "LetterGrid" for card in part.props["letters"]]


def _decode(value: Any) -> Any:
    """Astro writes each property as [type, value]; 0 is a plain value or an object, 1 is a list."""
    kind, content = value[0], value[1] if len(value) > 1 else None
    if kind == 1:
        return [_decode(item) for item in content or []]
    if isinstance(content, dict):
        return {key: _decode(item) for key, item in content.items()}
    return content


def strings(value: Any, key: str = "") -> list[tuple[str, str]]:
    """Every text in a component's data with the name of its property. Group names are properties and texts."""
    if isinstance(value, str):
        return [] if ADDRESS.match(value) else [(key, value)]
    if isinstance(value, list):
        return [pair for item in value for pair in strings(item, key)]
    if isinstance(value, dict):
        names = [("group", name) for name in value] if key == "groups" else []
        return names + [pair for name, item in value.items() for pair in strings(item, name)]
    return []


def _clean(text: str) -> str:
    return re.sub(r" (?=[.,;:!?)])", "", re.sub(r"\s+", " ", text)).strip()


def _own_text(block: Tag) -> str:
    texts = [node for node in block.find_all(string=True) if node.find_parent([*BLOCKS, "astro-island"]) is block]
    return _clean("".join(texts))


def _practice_blocks(main: Tag) -> set[int]:
    """Controls, and the instructions immediately introducing the task. Do not waive a whole section."""
    blocks: set[int] = set()
    task = (
        "fieldset.question, button.sound, button.action, .alphabet button, .pen, .joined, .joins, "
        ".write-here, .read, .reader, .copy-pairs, .trace, .speak-pause, .attempt, .dictation, .dictated, "
        ".blank-card, .paper-card.blank, .gallery, .picture, .neighbours li, .marks, .prints, .spelling, "
        "svg[aria-label][role=img], .photos"
    )
    for tag in main.find_all([*HEADINGS, "p", "ol", "summary", "li", "td", "th", "section", "div"]):
        # A section can contain a cue directly. Its nested paragraphs still get their own checks.
        if tag.name in ("section", "div"):
            if (
                tag.select_one(":scope > .cue, :scope > button.action, :scope > fieldset.question")
                or (tag.css.match(".cue") and tag.select_one("button.sound"))
                or tag.css.match(".sign-line > .picture + div")
            ):
                blocks.add(id(tag))
            continue
        following = tag.find_next_sibling()
        previous = tag.find_previous_sibling()
        # Bridge at most two prompt steps, and only to a practice widget, never to an inline illustration.
        widget = (
            "fieldset.question, .pen, .attempt, .trace, .alphabet, .blank-card, .dictation, .dialogue, "
            ".speak-pause, button.sound.action"
        )
        target = task
        for _ in range(2):
            if not following or following.name not in ("p", "ol", "ul"):
                break
            if following.css.match(target) or following.select_one(target):
                break
            following = following.find_next_sibling()
            target = widget
        context = tag.find_parent(class_="beside") or tag.find_parent("header")
        if (
            tag.select_one(task)
            or tag.css.match(".cards > li:has([lang=uk])")
            or (context and context.select_one(".picture, .turn, .blank-card"))
            or (following and following.name not in (*HEADINGS, "section", "article")
                and (following.css.match(target) or following.select_one(target)))
            or (previous and previous.css.match(".cue, .joins, .reader, .attempt, .dictation, .gallery, .read, .matches"))
            or (previous and previous.css.match(".beside, div.cards, p") and previous.select_one("button.sound.word"))
            or tag.find_parent(class_=["turn", "speaking", "attempt", "pen", "joins", "reader", "trace",
                                      "exercise", "practice", "pen-lesson"])
            or (tag.name in ("th", "td") and tag.parent and tag.parent.select_one("button.sound"))
            or (tag.css.match("tr:first-child > td:empty + td") and tag.parent
                and (example := tag.parent.find_next_sibling("tr")) and CYRILLIC.search(example.get_text())
                and not re.search(r"[.!?]", tag.get_text()))
        ):
            blocks.add(id(tag))
            if tag.name == "ol":
                blocks.update(id(item) for item in tag.find_all("li", recursive=False))
    for control in main.select("nav, button"):
        block = control if control.name == "nav" else control.find_parent(BLOCKS)
        # Only a row of controls, not prose that happens to contain one.
        if (block and block.name in ("nav", "div", "figure", "li", "summary", "article", "section")
                and not any(t.strip() for t in block.find_all(string=True, recursive=False))):
            blocks.add(id(block))
    return blocks


def spoken_line(tag: Tag) -> str:
    """The displayed exchange, excluding speaker, hints and translation."""
    return _clean((tag.select_one(".phrase") or tag).get_text())


def _control_label(tag: Tag, label: str) -> str:
    """Only the sample itself can stand in for a playback or vowel-position label."""
    if tag.name != "button":
        return ""
    if tag.css.match(".sound.listen"):
        return "listen-control"
    printed = _clean(tag.get_text())
    if (
        (tag.css.match(".sound.word") and label == printed)
        or (tag.css.match(".choice[data-index]") and label == printed + str(tag["data-index"]))
        or (tag.css.match("fieldset.stress .choice") and re.fullmatch(rf"{re.escape(printed)} · [1-9]\d*", label))
        or (tag.css.match("[lang=uk] mark .choice") and re.fullmatch(rf"{re.escape(printed)}, [1-9]\d*", label))
    ):
        return "spoken-sample"
    return ""


def read_page(path: Path, lesson: int, *, root: Path | None = None, edition: str | None = None) -> Page:
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "lxml")
    page = Page(lesson, path, soup, root=root, edition=edition)
    main = soup.find("main")
    if not isinstance(main, Tag):
        return page
    for hidden in main.select("script, style, template, span[aria-hidden=true]"):
        hidden.decompose()
    page.native = main.css.match(".learning > main[data-a1-lesson]")
    practice = _practice_blocks(main) if page.native else set()
    if page.native:
        for field_tag in main.select("small, option"):
            field_tag.insert_before(" ")
            field_tag.insert_after(" ")
    for button in main.find_all("button"):  # a word button and its English stand side by side without a space
        button.insert_before(" ")
        button.insert_after(" ")
    for span in main.select("span + span"):  # letters shown side by side
        span.insert_before(" ")
    passages = main.select("#main-text")
    if not passages and lesson == 1:  # the original meeting scene predates the shared section name
        passages = main.select("#hello")
    passage = passages[0] if len(passages) == 1 else None
    if passage:
        page.passage = []
    place, exercise, level = "top of the page", None, 0
    for tag in main.find_all(True):
        # Match teacher_read's lesson boundary, but keep the navigation in page.soup for link checks.
        if tag.find_parent("astro-island") or tag.css.match("nav.lesson-next-prev, nav.lesson-next-prev *"):
            continue
        if tag.name in HEADINGS:
            place = _clean(tag.get_text())
            if tag.name == "h1" and not page.title:
                page.title = place
            if match := EXERCISE.match(place):
                exercise, level = Exercise(int(match[1]), place), int(tag.name[1])
                page.exercises.append(exercise)
            elif int(tag.name[1]) <= level:
                exercise = None
        elif tag.name == "footer" or (exercise and tag.name == "section"):
            exercise = None
        if exercise and tag.name == "button" and tag.get("data-say"):
            exercise.recordings.add(str(tag["data-say"]))
        inside = exercise is not None or (page.native and tag.find_parent("fieldset") is not None)
        in_passage = passage is not None and (tag is passage or any(parent is passage for parent in tag.parents))
        if in_passage and page.native and page.passage is not None and not inside and tag.css.match(".turn .line"):
            # Count the displayed exchange once, excluding the speaker, button labels and translation.
            page.passage.append(spoken_line(tag))
        for name in LABELS:
            if label := _clean(str(tag.get(name) or "")):
                key = _control_label(tag, label) if page.native and name == "aria-label" else ""
                page.lines.append(Line(label, place, "label", inside, key))
        if tag.name == "astro-island":
            data = {key: _decode(value) for key, value in json.loads(str(tag["props"])).items()}
            part = Component(json.loads(str(tag["opts"]))["name"], data, tag, place)
            page.components.append(part)
            if in_passage and page.passage is not None and part.name == "DialogueBox":
                page.passage.extend(text for key, text in strings(data.get("exchanges")) if key == "text")
            if exercise:
                exercise.parts.append(part)
            page.lines += [
                Line(_clean(text), place, "data", inside, key) for key, text in strings(data) if text.strip()
            ]
        elif tag.name in BLOCKS and (text := _own_text(tag)):
            key = "instruction" if "task" in (tag.get("class") or ()) else ""
            if page.native and tag.select_one(":scope > button.review-word > small"):
                key = "word-gloss"
            if (
                tag.name in HEADINGS[1:]
                and not inside
                and not tag.find_parent("footer")
                and (tag.name == "h2" or not tag.find_parent(id="words"))
            ):
                key = "lesson-heading"
            kind = "heading" if tag.name in HEADINGS else "text"
            page.lines.append(Line(text, place, kind, inside, key, id(tag) in practice))
            if (
                in_passage and page.passage is not None and not inside and tag.name not in HEADINGS
                and not (page.native and tag.css.match(".turn, .turn *"))
            ):
                page.passage.append(text)
            if exercise and tag.name not in HEADINGS:
                exercise.text.append(text)
    for row in main.select("#words li") + main.find_all("li"):  # the word list first: another list may say “at the end”
        word = row.find("button")
        if (
            word
            and not row.find_parent("astro-island")
            and (english := _own_text(row).removeprefix(_clean(word.get_text())))
        ):
            page.meanings.setdefault(plain(_clean(word.get_text())), english.strip())
    return page
