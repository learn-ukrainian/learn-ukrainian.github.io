"""Find raw record IDs in the learner text of generated fresh lesson MDX."""

from __future__ import annotations

import html
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from markdown_it import MarkdownIt
from markdown_it.token import Token

from scripts.audit.check_no_internal_ids import INTERNAL_ID_PATTERNS
from scripts.build.fresh.prompt import RECORD_ID_RE
from scripts.curriculum.resolver.questions import QUESTIONS_SCHEMA
from scripts.eval.uk_behaviour.scorer import RECEIPT_ID
from scripts.generate_mdx.core import parse_frontmatter

RAW_RECORD_ID = "raw_record_id_in_learner_text"
_QUESTION_ID = json.loads(QUESTIONS_SCHEMA.read_text(encoding="utf-8"))["$defs"]["question"]["properties"]["id"][
    "pattern"
]
_RECORD_ID = re.compile(
    "|".join(
        pattern.pattern
        for pattern in (
            RECORD_ID_RE,
            RECEIPT_ID,
            re.compile(r"\b" + _QUESTION_ID.removeprefix("^").removesuffix("$") + r"\b"),
            *(spec.pattern for spec in INTERNAL_ID_PATTERNS),
        )
    )
)
_MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")

# These are the literal attribute forms emitted by the MDX renderer. Keep an
# entire quoted value together, including `>` and escaped quotes inside JSON.
_DOUBLE = r'"(?:[^"\\]|\\.)*"'
_SINGLE = r"'(?:[^'\\]|\\.)*'"
_TEMPLATE = r"`(?:[^`\\]|\\.)*`"
_QUOTED = rf"(?:{_DOUBLE}|{_SINGLE}|{_TEMPLATE})"
_TAG = re.compile(
    rf"(?P<comment><!--.*?-->|\{{/\*.*?\*/\}})"
    rf"|<(?P<closing>/)?(?P<tag>[A-Za-z][\w.-]*)(?=[\s/>])(?:{_QUOTED}|[^\"'`>])*>",
    re.DOTALL,
)
_PROP = re.compile(
    rf"(?P<name>[\w:-]+)\s*=\s*(?:\{{JSON\.parse\((?P<payload>{_TEMPLATE}|{_SINGLE})\)\}}"
    rf"|\{{(?P<json>{_DOUBLE})\}}|(?P<quoted>{_DOUBLE}|{_SINGLE}))",
    re.DOTALL,
)
_JS_ESCAPE = re.compile(r"\\(.)", re.DOTALL)
_IMPORTS = re.compile(r"\A(?:[ \t]*\n|import [^\n]*\n)*")
_ACCENT = re.compile(r"[\u0300\u0301]")

# Generated activity JSON carries authoring keys alongside the displayed fields.
# Navigation targets, asset identifiers and data attributes also stay out of print.
_METADATA = frozenset(
    {
        "id",
        "ref",
        "record",
        "target_record",
        "option_records",
        "left_record",
        "right_record",
        "record_id",
        "recordId",
        "evidence",
        "explains",
        "kind",
        "tests_feature",
        "requires",
        "provenance",
        "href",
        "atlas_href",
        "atlasHref",
        "src",
        "url",
        "video",
        "videoId",
        "audioUrl",
        "imageUrl",
        "slug",
        "reading_slug",
        "className",
        "syncKey",
        "key",
    }
)


def component_props_from_jsx(jsx: str) -> dict[str, Any]:
    """Decode the literal component props emitted by the generated MDX."""
    props: dict[str, Any] = {}
    if heading := re.match(r"^### ([^\n]+)\n", jsx):
        props["_heading"] = html.unescape(heading[1])
    for prop in _PROP.finditer(jsx):
        if payload := prop["payload"]:
            value = json.loads(_JS_ESCAPE.sub(r"\1", payload[1:-1]))
        elif literal := prop["json"]:
            value = json.loads(literal)
        else:
            value = html.unescape(prop["quoted"][1:-1])
        props[prop["name"]] = value
    return props


def _text_fields(value: Any, path: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, child in value.items():
            if key not in _METADATA and not key.startswith(("data-", "client:")):
                yield from _text_fields(child, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _text_fields(child, f"{path}[{index}]")


def _inline_text(tokens: list[Token]) -> str:
    return "".join(
        _inline_text(token.children)
        if token.children
        else token.content
        if token.type in {"text", "code_inline", "image"}
        else " "
        if token.type in {"softbreak", "hardbreak"}
        else ""
        for token in tokens
    )


def page_fields(mdx: str, *, lesson_content_only: bool = False) -> Iterator[tuple[str, str]]:
    """Read displayed MDX text, including fields passed to the lesson components."""
    frontmatter, body = parse_frontmatter(mdx)
    sidebar = frontmatter.get("sidebar") or {}
    # The route prints these fields in the page header and navigation.
    yield from _text_fields(
        {
            "title": frontmatter.get("title"),
            "description": frontmatter.get("description"),
            "sidebar.label": sidebar.get("label"),
            **({"job": frontmatter.get("job")} if lesson_content_only else {}),
        },
        "page header",
    )
    first_line = mdx.count("\n", 0, len(mdx) - len(body)) + 1
    tab = "page"
    tabs: dict[int, str] = {}
    pieces: list[str] = []
    imports = _IMPORTS.match(body)
    start = imports.end() if imports else 0
    pieces.append("\n" * body.count("\n", 0, start))
    line = first_line + body.count("\n", 0, start)
    for match in _TAG.finditer(body, start):
        before = body[start : match.start()]
        pieces.append(before)
        line += before.count("\n")
        tag = match["tag"]
        props = component_props_from_jsx(match[0]) if tag and not match["closing"] else {}
        if tag == "TabItem":
            tab = "page" if match["closing"] else props.get("label", "tab")
            tabs[line - first_line] = tab
        if tag and props and not (lesson_content_only and tag == "TabItem"):
            if tag[0].islower():
                props = {key: props[key] for key in ("alt", "title", "aria-label") if key in props}
            location = f"{tab}, line {line}, <{tag}>"
            if lesson_content_only and tag == "GroupSort" and isinstance(groups := props.get("groups"), dict):
                for label in groups:
                    yield f"{location}.group label", label
            yield from _text_fields(props, location)
        # Preserve text adjacency across inline tags and preserve source line numbers.
        newlines = match[0].count("\n")
        pieces.append("\n" * newlines)
        line += newlines
        start = match.end()
    pieces.append(body[start:])
    tab = "page"
    tab_changes = iter(tabs.items())
    change = next(tab_changes, None)
    for token in _MARKDOWN.parse("".join(pieces)):
        if token.map is None:
            continue
        offset = token.map[0]
        while change and change[0] <= offset:
            _, tab = change
            change = next(tab_changes, None)
        if token.type in {"inline", "fence", "code_block"}:
            text = _inline_text(token.children) if token.children else token.content
            if lesson_content_only and tab == "Вправи — Activities":
                # The renderer emits two fixed workbook pointers. A section
                # title interpolated in one of them is still lesson print.
                opening = "(див. розділ, §"
                closing = " — see this section in the lesson)"
                if text == "(див. вкладку «Урок» — see the Lesson tab)":
                    continue
                if text.startswith(opening) and text.endswith(closing):
                    text = text[len(opening):-len(closing)]
            yield f"{tab}, line {first_line + offset}", text


def _plan_print(lesson: dict[str, Any]) -> Iterator[tuple[str, str]]:
    yield from _text_fields({"title": lesson.get("title")})
    for index, reading in enumerate(lesson.get("reading_passages") or []):
        yield from _text_fields({key: reading.get(key) for key in ("title", "genre")}, f"reading_passages[{index}]")
    for step in lesson.get("steps") or []:
        if task := step.get("task"):
            yield from _text_fields(
                {key: task.get(key) for key in ("context_en", "instruction_en", "success_criteria_en")},
                f"step {step['id']}.task",
            )


def _normalized(text: str) -> str:
    return " ".join(_ACCENT.sub("", text).split())


def _origin(text: str, record_id: str, lesson: dict[str, Any], draft: dict[str, Any]) -> tuple[str, str]:
    visible = _normalized(text)
    for layer, fields in (
        ("plan", _plan_print(lesson)),
        ("writer", _text_fields({key: draft.get(key) for key in ("steps", "dialogue", "activities", "consolidation")})),
    ):
        for path, source in fields:
            fragments = _MARKDOWN.parse(source)
            for token in fragments:
                authored = _normalized(_inline_text(token.children) if token.children else token.content)
                if visible == authored or (visible != record_id and visible in authored):
                    return layer, path
    return "engine", ""


@dataclass(frozen=True)
class RecordIdLeak:
    record_id: str
    page_location: str
    layer: str
    source: str

    @property
    def reason(self) -> str:
        origin = f" ({self.source})" if self.source else ""
        return f"{RAW_RECORD_ID}: {self.record_id} in {self.page_location}{origin}"


def find_raw_record_id(mdx: str, *, lesson: dict[str, Any], draft: dict[str, Any]) -> RecordIdLeak | None:
    """Return the first raw record ID in a page's learner-visible text."""
    for location, text in page_fields(mdx):
        if match := _RECORD_ID.search(text):
            record_id = match[0]
            layer, source = _origin(text, record_id, lesson, draft)
            return RecordIdLeak(record_id, location, layer, source)
    return None
