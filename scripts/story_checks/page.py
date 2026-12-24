"""Read a life or a history lesson: its own Ukrainian, line by line, and its word cards.

Quotations are left out. They keep the spelling of their source, which may be five hundred years old.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = {"bio": ("site/src/data/bio/entries", "entry.json"), "hist": ("site/src/data/history/lessons", "lesson.json")}
# Not Ukrainian text: file names, addresses inside the page, layout, the English note.
NOT_READ = {"file", "id", "to", "era", "approved", "published", "updated", "type", "kind", "layer", "mark", "swatch",
            "stop", "en", "en_title", "evidenceRefs"}  # fmt: skip
JOINED = {"text", "sentence"}  # one paragraph in pieces, with a link between them
QUOTE = " ◦ "
EMPTY_TAG = re.compile(r"<(?:img|hr|wbr)\b[^<>]*>|<[^<>]*/>")
INNERMOST = re.compile(r"<(\w+)\b[^<>]*>([^<]*)</\1>")
QUOTED_TAG = re.compile(
    r"<(?:q|blockquote)\b|<\w+\b[^<>]*\bclass=\"(?:[^\"]* )?(?:say|old|src-w|src-raw)(?: [^\"]*)?\""
)
QUOTED = re.compile(r"«[^«»]*»|„[^„“”]*[“”]|“[^“”]*”")
BREAK = re.compile(r"</?(?:p|li|ul|ol|h\d|div|summary|details|tr|td|th|figcaption|text|title|desc|br|small|button|span|footer)\b[^>]*>")  # fmt: skip
OLD_LETTER = re.compile("[ѣѢъЪыЫэЭёЁѧѦѫѪѩѨѭѬѱѰѯѮѳѲѵѴѡѠꙋꙊꙗꙖꙑꙐ]")
FOREIGN = re.compile(r"\S*[A-Za-z\d]\S*")


@dataclass(frozen=True)
class Line:
    place: str
    text: str


@dataclass
class Page:
    name: str
    path: Path
    published: bool
    raw: str
    lines: list[Line] = field(default_factory=list)
    cards: list[Line] = field(default_factory=list)

    def digest(self) -> str:
        text = "\n".join(line.text for part in (self.lines, self.cards) for line in part)
        return hashlib.sha256(text.encode()).hexdigest()

    def line_of(self, word: str) -> int:
        """The first line of the file that has the word outside a quotation; 0 when a link cuts it in two."""
        whole = re.compile(rf"(?<![\w'’-]){re.escape(word).replace("'", "['’ʼ]")}(?![\w'’-])", re.I)
        rows = enumerate(self.raw.splitlines(), 1)
        return next((n for n, row in rows if whole.search(" ".join(_own(row.replace('\\"', '"'))))), 0)


def _without_tag(element: re.Match[str]) -> str:
    if QUOTED_TAG.match(element[0]):
        return QUOTE
    return f"\n{element[2]}\n" if BREAK.match(element[0]) else element[2]


def _own(text: str) -> Iterator[str]:
    """The lines of a text without its quotations. A line with several words in old letters is a quotation too."""
    text = re.sub(r"<br\b[^<>]*>", "\n", unicodedata.normalize("NFC", text))
    text = EMPTY_TAG.sub("", text)
    # From the inside out, so that a tag inside a quotation does not end it.
    while (shorter := INNERMOST.sub(_without_tag, text)) != text:
        text = shorter
    text = html.unescape(re.sub(r"<[^>]*>", "", BREAK.sub("\n", text)))
    while (shorter := QUOTED.sub(QUOTE, text)) != text:
        text = shorter
    for line in text.split("\n"):
        old = [word for word in line.split() if OLD_LETTER.search(word)]
        if len(old) > 1:
            continue
        # One old word is a name, such as «Константинъ» in a credit: the rest of the line is ours.
        line = " ".join(word for word in FOREIGN.sub(" ", line).split() if word not in old)
        if line.strip("◦ ,.;:—–"):
            yield line


def _walk(value: Any, place: str, key: str, page: Page) -> None:
    if isinstance(value, dict):
        if isinstance(value.get("word"), str) and "meaning" in value:
            page.cards.append(Line(place, unicodedata.normalize("NFC", value["word"])))
        for name, item in value.items():
            if name not in NOT_READ:
                _walk(item, f"{place}.{name}" if place else name, name, page)
    elif isinstance(value, list):
        if key in JOINED:
            _walk("".join(part["label"] if isinstance(part, dict) else part for part in value), place, "", page)
        else:
            for number, item in enumerate(value, 1):
                _walk(item, f"{place} {number}", "", page)
    elif isinstance(value, str):
        page.lines += [Line(place, line) for line in _own(value)]


def read_page(name: str, root: Path = ROOT) -> Page:
    kind, slug = name.split("/")
    folder, file = FOLDERS[kind]
    path = root / folder / slug / file
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    page = Page(name, path.relative_to(root), bool(data.get("published")), raw)
    _walk(data, "", "", page)
    return page


def page_names(root: Path = ROOT) -> list[str]:
    return [
        f"{kind}/{path.parent.name}"
        for kind, (folder, file) in FOLDERS.items()
        for path in sorted((root / folder).glob(f"*/{file}"))
    ]
