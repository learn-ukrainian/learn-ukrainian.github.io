"""Prepare, start, record and check Ukrainian teacher readings and page workflows.

Every public learner page with Ukrainian text across all curricula (current and
future) must carry a settled teacher reading in ``plans/teacher-reads/<page>.json``
and belong to a kind with a workflow file in ``plans/workflow/<kind>.json``.
Pages already public before this check stand in ``plans/teacher-reads/before-check.json``,
which may only shrink. An entry moves to a new fingerprint only when ``_repair_refusal`` finds
that a generated exercise was repaired and no word changed.

For a marked life the fresh reader receives one whole-page brief and no private text.
The original teacher reading hands Gemini Neon three things:
1. the private Ukrainian tutor text (SHA-256 recorded, text never in this repo);
2. the finished page as learner text and tiled phone pictures (<= 8 inputs, <= 8 MiB each;
   recordings are checked by the sound check, not by Neon);
3. the lesson/page plan, what came before and comes later, and standing owner decisions
   (SHA-256 recorded; doubts about the plan are reported apart).
"""

from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import functools
import hashlib
import html
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import unicodedata
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeGuard

import yaml
from bs4 import BeautifulSoup
from bs4.element import Tag

from scripts.a1_course import vowels
from scripts.a1_course.course import teacher_questions, teaching
from scripts.a1_course.immersion import (
    CLOSING_QUESTIONS,
    FIRST_IMMERSION_LESSON,
    immersion_step_for,
    uses_legacy_immersion,
)
from scripts.a1_course.sound import named_listener

# Recordings proven wrong by ear and by sound check: refused by SHA-256 hash everywhere,
# kept in lockstep with scripts/a1_course/check.py (enforced by test_known_bad_recording_hash_*).
BAD_RECORDING_HASHES: dict[str, str] = {
    "f70a1a6ccb7eddb1f609efd220ab2b24ac9374d904e4a66563d2a57dd8cf8156": "known bad recording (dym.mp3: the и of “дим” sounds like і)",
    "ecefb9910ff618abdab225b3ad66b3f2d9d182ed00946717aaa0f66202a8ff2e": "known bad recording (kyiv.mp3: says “кию”, not “Київ”)",
}
SOUND_CHECK_MODELS: tuple[str, ...] = (
    "Yehor/w2v-xls-r-uk",
    "mouseyy/uk_wav2vec2_with_stress_mark",
)
SOUND_RUN_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")
EXPECTED_GITHUB_REPO = ("learn-ukrainian", "learn-ukrainian.github.io")
DEFAULT_OWNER_GITHUB_LOGINS = frozenset({"krisztiankoos"})
GITHUB_COMMENT_URL_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/(issues|pull)/(\d+)#(?:(issuecomment)-|(discussion_r))(\d+)$"
)
AGENT_COMMENT_BODY_RE = re.compile(
    r"(?:<!--\s*(?:mq-keeper|issue-task-quality|ci-recovery-evidence)\b|"
    r"###\s*Cross-family\s+review\b|"
    r"\bposted\s+by\b|"
    r"\bvia\s+(?:agy|claude|codex|opencode|cursor)\b|"
    r"\b(?:agy|claude|codex|opencode|cursor)\s+harness\b|"
    r"\b(?:reviewer|authored)\s+(?:model|by|family)\s*:|"
    r"\b(?:merge-queue-keeper|mq-keeper)\b|"
    r"\bci\s+infrastructure\s+failure\b)",
    re.IGNORECASE,
)
OWNER_APPROVAL_CUE_RE = re.compile(r"^Approved\b", re.IGNORECASE)
OWNER_APPROVAL_NEGATION_RE = re.compile(
    r"\b(?:not|no|never|unapproved|disapproved|pending|cannot|can't|don't|do\s+not|"
    r"if|once|unless|until|yet\s+to\s+be|rejected|refused|changes\s+requested|blocked|withhold|without)\b",
    re.IGNORECASE,
)

ROOT = Path(__file__).resolve().parents[2]
RECORDS_DIR_REL = Path("plans/teacher-reads")
OWNER_READS_SUBDIR = "owner-reads"
LIVE_CHECKS_SUBDIR = "live-checks"
WORKFLOW_DIR_REL = Path("plans/workflow")
WAITING_FILENAME = "before-check.json"
BIO_DIR_REL = Path("site/src/data/bio/entries")
HIST_DIR_REL = Path("site/src/data/history/lessons")
A1_COURSE_DIR_REL = Path("plans/a1-course")
A1_LESSONS_DIR_REL = Path("site/src/data/a1/lessons")
A1_ENTRANCE_PAGE_REL = Path("site/src/pages/a1/index.astro")
DOCS_CONTENT_DIR_REL = Path("site/src/content/docs")
HARDENED_LAUNCHER_REL = Path("site/e2e/support/hardened-browser.mjs")

MAX_INPUTS = 8
MAX_INPUT_BYTES = 8 * 1024 * 1024
MAX_SCREENSHOT_TILES = 5  # leaves 3 slots for tutor.md, page.txt and plan.md (= 8 total)
PHONE_WIDTH = 430
TILE_TARGET_HEIGHT = 4500

TUTOR_ENV = "LU_TEACHER_TUTOR_PATH"
STARTER_ENV = "LU_TEACHER_STARTER_PATH"

TEACHER_MODEL = "gemini-4-neon"
# Reads as the teacher only when TEACHER_MODEL wrote or edited the page.
STAND_IN_TEACHER_MODEL = "claude-opus-5-6"
KNOWN_MODELS = frozenset({TEACHER_MODEL, STAND_IN_TEACHER_MODEL})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SHA256_B64_RE = re.compile(r"^sha256-b64:[A-Za-z0-9_-]{43}$")
SHA256_V2_B64_RE = re.compile(r"^sha256-v2-b64:[A-Za-z0-9_-]{43}$")
MAX_CLOCK_SKEW = dt.timedelta(minutes=5)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
UTC_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|\+00:00)$")
PAGE_RE = re.compile(r"^[a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)*$")
A1_LESSON_DIR_RE = re.compile(r"^lesson-(\d{2,})$")
DEFAULT_OWNER_IDENTITIES = frozenset({"owner", "site-owner", "operator"})
AGENT_IDENTITY_RE = re.compile(
    r"(?:^|[^a-z0-9])("
    r"claude|codex|gemini|agy|cursor|opencode|deepseek|grok|opus|sonnet|haiku|"
    r"sol|astra|luna|neon|hydrogen|gpt|openai|kimi|fable|cto|council|eggbot|bot|"
    r"github-actions|dependabot|reviewer|worker|agent|llm|model|ai"
    r")(?:[^a-z0-9]|$)",
    re.IGNORECASE,
)
NEW_SOUND_REQUIRED_FIELDS = ("word", "said", "instead", "by", "away", "vowels", "stress")
CYRILLIC_RE = re.compile(r"[\u0400-\u04ff]")
CYRILLIC_WORD_RE = re.compile(r"[А-Яа-яЄєІіЇїҐґ\u0301'-]+")
SOUND_FILE_RE = re.compile(r"\.(?:mp3|m4a|og[ag]|opus|wav)$", re.IGNORECASE)
IMAGE_FILE_RE = re.compile(r"\.(?:webp|png|jpe?g|svg|gif|avif)(?:[?#].*)?$", re.IGNORECASE)
IMAGE_PROP_KEYS = frozenset({"image", "img", "src", "picture", "photo", "illustration", "poster", "artwork"})
REDIRECT_META_RE = re.compile(r'http-equiv\s*=\s*["\']?refresh', re.IGNORECASE)
ADDRESS_RE = re.compile(r"(?:https?:|data:|/)\S*$")
SVG_TEXT_RE = re.compile(r"<(text|title|desc)\b[^>]*>([\s\S]*?)</\1>", re.IGNORECASE)
STRIP_HIDDEN_HTML_RE = re.compile(r"<(script|style|template)\b[^>]*>[\s\S]*?</\1>", re.IGNORECASE)
BLOCK_HTML_RE = re.compile(
    r"</?(?:p|li|ul|ol|h\d|div|summary|details|tr|td|th|figcaption|blockquote|br|hr)\b[^>]*>",
    re.IGNORECASE,
)
ANY_TAG_RE = re.compile(r"<[^>]*>")
ACUTE = "\u0301"
UKRAINIAN_VOWELS = frozenset("аеєиіїоуюя")

# Non-curriculum site chrome, auto-generated directory listings and interactive dictionary/app shells.
# Every OTHER built HTML page with Ukrainian text in <main> is covered automatically, including all
# future curricula (A2–C2, folk, literature, etc.), without editing this script.
NON_CURRICULUM_PAGES = frozenset(
    {
        "404",
        "bio/index",
        "empty-reference",
        "empty-reference/index",
        "etymology/index",
        "hist/index",
        "index",
        "lexicon/index",
        "missing-content",
        "missing-content/index",
        "practice/index",
        "preview/a1-clips",
        "preview/first-lines",
        "privacy/index",
        "search/index",
        "whats-new/index",
        "words-of-the-day/index",
    }
)
NON_CURRICULUM_PREFIXES = (
    "atlas/",
    "hist/era/",
    "lexicon/",
    "lexicon-v2/",
)
WORKFLOW_KIND_ALIASES = {"bio": "life", "hist": "history"}
# Biographies (bio -> life.json) and history lessons (hist -> history.json) need only the teacher
# reading record in a tree without their workflow files. check_workflows refuses their deletion.
KINDS_WITHOUT_WORKFLOW_YET = frozenset({"bio", "hist"})
# The old course. Its public pages may be corrected without a workflow file; a new page may not.
OLD_COURSE_KINDS = frozenset({"a2", "b1", "b2"})
SHARED_FRAME_SELECTORS = (
    "nav.lu-breadcrumbs, details.lu-sidebar, aside.lesson-companion, "
    "nav.lesson-next-prev, nav.tp-lesson-crumb, span.lu-badge, [data-i18n]"
)

# What stands in a built page and no learner sees.
UNSEEN_SELECTORS = "[hidden], .hidden, .sr-only, .visually-hidden, noscript"
UNSEEN_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.I)

# Metadata and layout fields in bio/hist JSONs that are not learner-visible text.
NOT_READ_JSON_KEYS = frozenset(
    {
        "across",
        "approved",
        "borrowed",
        "box",
        "duration",
        "era",
        "evidenceRefs",
        "height",
        "id",
        "kind",
        "layer",
        "letters",
        "map",
        "mark",
        "n",
        "page",
        "paragraph",
        "person",
        "pin",
        "published",
        "sha256",
        "square",
        "stop",
        "swatch",
        "to",
        "type",
        "until",
        "updated",
        "width",
        "year",
    }
)
JOINED_JSON_KEYS = frozenset({"text", "sentence"})

HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
BLOCKS = (
    *HEADINGS,
    "p",
    "li",
    "td",
    "th",
    "dt",
    "dd",
    "figcaption",
    "summary",
    "blockquote",
    "div",
    "nav",
    "section",
    "header",
    "footer",
    "article",
    "aside",
    "main",
    "text",
)
LABELS = ("alt", "aria-label", "title", "placeholder")

A1_INDEX_OPEN_LINE_RE = re.compile(
    r"^(?:The course is being written\. The first lesson will open soon\.|"
    r"All lessons are open\.|"
    r"(?:Lesson \d+ is open|Lessons \d+ to \d+ are open|\d+ lessons are open)\."
    r" The course is still being written, and the next lessons open as they are finished\.)\s*"
)
A1_INDEX_UNIT_STATE_RE = re.compile(r",\s*(?:not open yet|open|\d+ of \d+ open)\s*$")
A1_INDEX_COMING_UNIT_RE = re.compile(r":\s*\d+\s+lessons?(?:,\s*not open yet)?\s*$")

RECORD_REQUIRED_KEYS = frozenset(
    {"page", "fingerprint", "tutor_sha256", "model", "date", "could_count", "must"}
)
RECORD_OPTIONAL_KEYS = frozenset(
    {
        "plan_sha256",
        "before_plan",
        "sound_sha256",
        "sound_check_run",
        "response_sha256",
        "response",
        "verdicts",
        "must_count",
        "before_fingerprint",
        "writer",
        "editor",
        "reviewer",
        "recordings_checked",
        "about_plan",
        "recorded_at",
        "step_timestamps",
        "owner_question",
        "task",
    }
)
RECORD_ALLOWED_KEYS = RECORD_REQUIRED_KEYS | RECORD_OPTIONAL_KEYS
# Readings of the text judge no recording, so the sound run may come before, between or after them. The receipt binds the run
# to the SHA-256 and the text of each recording on the finished page; a run of another file or text does not count. The final
# reading plays the recordings and names the run, so it still follows.
BESIDE_SOUND = frozenset({"teacher_read", "ukrainian_check", "teacher_repairs", "teacher_reread"})
BESIDE_EDIT = frozenset({"sound", "teacher_read", "ukrainian_check"})
# Writing steps that land together in one commit share its time; judging, repair and publication steps must still follow.
WRITING_STEPS = frozenset(
    {"sources", "scenes", "draft", "fact_check", "edit", "additions", "render", "hidden_page"}
)
OWNER_READ_REQUIRED_KEYS = frozenset({"page", "fingerprint", "approved_by", "recorded_at", "source"})
OWNER_READ_OPTIONAL_KEYS = frozenset({"note", "sound_sha256"})
OWNER_READ_ALLOWED_KEYS = OWNER_READ_REQUIRED_KEYS | OWNER_READ_OPTIONAL_KEYS
LIVE_CHECK_REQUIRED_KEYS = frozenset({"page", "url", "checked_at", "fingerprint"})
LIVE_CHECK_OPTIONAL_KEYS = frozenset({"checked_by", "note"})
LIVE_CHECK_ALLOWED_KEYS = LIVE_CHECK_REQUIRED_KEYS | LIVE_CHECK_OPTIONAL_KEYS
MUST_ALLOWED_KEYS = frozenset({"place", "issue", "quote", "status", "proof", "before_count", "correct_before", "excerpt_counts", "added", "added_before"})
# One quotation of a reader, or the word that marks the ones that count. Straight marks hold any text without a straight
# mark; space or a sign that separates quotations stands around them. Curved and angle marks may hold one more quotation.
QUOTATION_RE = re.compile(
    r'(?<![^\s(\[/|,;:—])"(?!\s)([^"]+)(?<!\s)"(?![^\s)\]/|,;:.!?…—])'
    r'|“((?:[^„“”]|„[^„“”]*[“”]|“[^„“”]*”)+)”|«((?:[^«»]|«[^«»]*»)+)»|Quote:'
)
# What a reader puts between two places of the page: a mark, or a label such as "feedback:" after a bracket.
JOINING = r'(?:[/|—…()\[\]"“”«»]|\.{3}|(?<=[(\[])\w+:)'
MIN_PROOF_LEN = 12
VACUOUS_PROOFS = frozenset(
    {
        "accepted",
        "already fixed",
        "by design",
        "declined",
        "done",
        "fine",
        "fixed",
        "good",
        "ignore",
        "ignored",
        "later",
        "n/a",
        "na",
        "no change",
        "no changes",
        "no need",
        "none",
        "not applicable",
        "not needed",
        "ok",
        "okay",
        "repaired",
        "resolved",
        "skip",
        "skipped",
        "unchanged",
        "won't fix",
        "wontfix",
        "works for me",
    }
)
CONCRETE_REF_RE = re.compile(
    r"(?:https://\S+|#\d+|\b(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b|[A-Za-z0-9_/-]+\.[a-z]{1,4}:\d+)"
)
VACUOUS_PROOF_PHRASE_RE = re.compile(
    r"^(?:no\s+changes?\s+needed(?:\s+here)?|works\s+as\s+intended(?:[\s,]+(?:fine|ok|okay))?|"
    r"looks\s+(?:good|fine)\s+to\s+me|not\s+a\s+real\s+(?:issue|problem|bug)|"
    r"(?:leave|keep)\s+as\s+is|seems\s+fine|all\s+good)$",
    re.IGNORECASE,
)
EDIT_NOTES_ROLE_RE = re.compile(r"^\s*(?:[-*]\s*)?(writer|editor)\s*[:=]\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
MARKDOWN_MARK_RE = re.compile(r"[*`~#>|\[\]]|\b_+|_+\b|^\s*(?:[-+]|\d+[.)])\s")
OWNER_RE = re.compile(r"\b(?:owners?|operators?)\b")
OWNER_ASKING_RE = re.compile(
    r"\?|:$|\b(?:questions?|ask|decide|decision|choose|choice|approve|approval|confirm|needs?|should|must|waiting|whether)\b"
)
OWNER_SETTLED_RE = re.compile(
    r"^(?:questions? for the owner: none|no questions? for the owner)\.?$"
    r"|(?:^|[^\w\s] ?)(?:settled|answered): [^?]*\w[^?]*$"
)
LESSON_HEADER_RE = re.compile(r"^\s*#\s+Lesson\s+(\d+)\b", re.IGNORECASE | re.MULTILINE)
LESSON_HEADER_LINE_RE = re.compile(r"^\s*#\s+Lesson\s+\d+[^\n]*$", re.IGNORECASE | re.MULTILINE)
OWNER_DECISION_LINK_RE = GITHUB_COMMENT_URL_RE

UNCHECKED_BOX_RE = re.compile(r"^\s*[-*]\s*\[\s\]\s*(.+)$", re.MULTILINE)
OPEN_REVIEW_CAVEAT_RE = re.compile(
    r"(?:\bopen\s+items?\b|\bstill\s+open\b|\bremains?\s+(?:open|unverified|accurately\s+noted)\b|"
    r"\bno\s+human\s+having\s+listened\b|\bdocumented\s+limitations?\b|\bnot\s+yet\s+listened\b)",
    re.IGNORECASE,
)
NEGATED_OPEN_CAVEAT_RE = re.compile(
    r"(?:\b(?:zero|0|no|none|without)\s+(?:remaining\s+)?(?:open\s+items?|open\s+points?|documented\s+limitations?)\b|"
    r"\b(?:no|none)\s+remaining\s+open\b|"
    r"\b(?:nothing|none)\s+(?:is\s+)?(?:still\s+open|remains?\s+(?:open|unverified))\b|"
    r"\bno\s+longer\s+(?:open|unverified)\b)",
    re.IGNORECASE,
)
REVIEW_VERDICT_HEAD_RE = re.compile(r"^\s*head\s*:\s*([0-9a-f]{7,40})\b", re.IGNORECASE | re.MULTILINE)
REVIEW_VERDICT_LINE_RE = re.compile(r"^\s*VERDICT\s*:\s*([A-Z_]+)\b", re.MULTILINE)


@dataclass(frozen=True)
class PageContent:
    """Extracted learner-visible text, recordings and deterministic SHA-256 fingerprint."""

    page: str
    lines: tuple[str, ...]
    recordings: tuple[tuple[str, str], ...]
    fingerprint: str
    pictures: tuple[str, ...] = ()


def validate_page_name(page: str) -> str:
    """Return canonical page name or raise ValueError."""
    if not PAGE_RE.fullmatch(page):
        raise ValueError(
            f"Invalid page name {page!r}; expected lowercase slash-separated route segments (e.g. a1/lesson-01)"
        )
    return page


def normalize_model(raw: str) -> str:
    """Normalize a model display or fleet name to its canonical form."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", raw.strip().lower()).strip("-")
    cleaned = re.sub(r"-(?:low|medium|high|xhigh|max)(?:-[a-z])?$", "", cleaned)
    if cleaned not in KNOWN_MODELS:
        raise ValueError(
            f"Unknown teacher model {raw!r}; expected one of: {', '.join(sorted(KNOWN_MODELS))}"
        )
    return cleaned


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _plain_uk(text: str) -> str:
    return unicodedata.normalize("NFC", text).replace(ACUTE, "").lower()


def _clean_space(text: str) -> str:
    normalized = unicodedata.normalize("NFC", text)
    normalized = normalized.replace("\u00ad", "").replace("\u200b", "")
    return re.sub(r" (?=[.,;:!?)])", "", re.sub(r"\s+", " ", normalized)).strip()


def _html_lines(fragment: str) -> list[str]:
    """Extract readable lines from an HTML fragment, preserving Ukrainian stress marks."""
    if "<" not in fragment:
        cleaned = _clean_space(html.unescape(fragment))
        return [cleaned] if cleaned else []
    if fragment.lstrip().startswith("<svg"):
        labels = sorted(
            {
                _clean_space(html.unescape(ANY_TAG_RE.sub(" ", match.group(2))))
                for match in SVG_TEXT_RE.finditer(fragment)
            }
            - {""}
        )
        return ["Написи на карті: " + ", ".join(labels)] if labels else []
    text = STRIP_HIDDEN_HTML_RE.sub("", fragment)
    text = BLOCK_HTML_RE.sub("\n", text)
    text = html.unescape(ANY_TAG_RE.sub("", text))
    out: list[str] = []
    for raw_line in text.splitlines():
        cleaned = _clean_space(raw_line)
        if cleaned:
            out.append(cleaned)
    return out


def _walk_story_json(value: Any, key: str, lines: list[str]) -> None:
    if isinstance(value, str):
        lines.extend(_html_lines(value))
    elif isinstance(value, bool):
        lines.append(f"{key}={str(value).lower()}" if key else str(value).lower())
    elif isinstance(value, int | float):
        lines.append(f"{key}={value}" if key else str(value))
    elif isinstance(value, list):
        if key in JOINED_JSON_KEYS and value:
            joined = "".join(
                item["label"]
                if isinstance(item, dict) and isinstance(item.get("label"), str)
                else str(item)
                for item in value
                if isinstance(item, str)
                or (isinstance(item, dict) and isinstance(item.get("label"), str))
            )
            lines.extend(_html_lines(joined))
        else:
            for item in value:
                _walk_story_json(item, "", lines)
    elif isinstance(value, dict):
        for name, item in value.items():
            if name in NOT_READ_JSON_KEYS or item is None:
                continue
            _walk_story_json(item, name, lines)


def _decode_astro_prop(value: Any) -> Any:
    """Decode Astro's serialized [type, value] island prop representation."""
    if not isinstance(value, list) or not value:
        return value
    kind, content = value[0], value[1] if len(value) > 1 else None
    if kind == 1:
        return [_decode_astro_prop(item) for item in (content or [])]
    if isinstance(content, dict):
        return {k: _decode_astro_prop(v) for k, v in content.items()}
    return content


def _astro_strings_and_sounds(
    value: Any, key: str, strings: list[str], sounds: set[str]
) -> None:
    if isinstance(value, str):
        if SOUND_FILE_RE.search(value) and value.startswith("/"):
            sounds.add(value)
        elif (
            IMAGE_FILE_RE.search(value)
            or value.startswith("data:image/")
            or (key.lower() in IMAGE_PROP_KEYS and ADDRESS_RE.match(value))
        ):
            strings.append(f"img:{value}")
        elif not ADDRESS_RE.match(value):
            cleaned = _clean_space(value)
            if cleaned:
                strings.append(cleaned)
    elif isinstance(value, bool):
        strings.append(f"{key}={str(value).lower()}" if key else str(value).lower())
    elif isinstance(value, int | float):
        strings.append(f"{key}={value}" if key else str(value))
    elif isinstance(value, list):
        for item in value:
            _astro_strings_and_sounds(item, key, strings, sounds)
    elif isinstance(value, dict):
        if key == "groups":
            for group_name in value:
                cleaned = _clean_space(str(group_name))
                if cleaned:
                    strings.append(cleaned)
        for name, item in value.items():
            _astro_strings_and_sounds(item, name, strings, sounds)


def _extract_svg_map_labels(container: Tag) -> list[str]:
    """Extract readable labels from <svg> diagrams/maps inside <main>, including aria-hidden maps."""
    labels: list[str] = []
    for svg in container.find_all("svg"):
        if svg.find_parent("nav") or svg.find_parent(class_="lu-breadcrumbs"):
            continue
        texts: list[str] = []
        seen: set[str] = set()
        for tnode in svg.find_all(["text", "title", "desc"]):
            cleaned = _clean_space(tnode.get_text(" "))
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                texts.append(cleaned)
        if texts:
            labels.append("Написи на карті: " + ", ".join(texts))
    return labels


def _extract_image_addresses(container: Tag) -> list[str]:
    """Extract learner-visible picture addresses (img[src], source[srcset]) outside astro-islands."""
    addrs: list[str] = []
    for tag in container.find_all(["img", "source"]):
        if tag.find_parent("astro-island"):
            continue
        if tag.name == "img":
            src = _clean_space(str(tag.get("src") or ""))
            if src:
                addrs.append(f"img:{src}")
        srcset = _clean_space(str(tag.get("srcset") or ""))
        if srcset:
            addrs.append(f"srcset:{srcset}")
    return addrs


def _own_text(block: Tag) -> str:
    texts = [
        node
        for node in block.find_all(string=True)
        if node.find_parent([*BLOCKS, "astro-island"]) is block
    ]
    return _clean_space("".join(str(t) for t in texts))


def _normalize_a1_index_dom(main: Tag) -> None:
    for p_state in main.select("p.state"):
        replaced = A1_INDEX_OPEN_LINE_RE.sub("", p_state.get_text(" "))
        p_state.clear()
        p_state.append(replaced.strip())
    for small in main.select("nav.rail small"):
        small.string = A1_INDEX_UNIT_STATE_RE.sub("", small.get_text(" "))
    # Normalize closed <details class="coming"> units to the same block structure as open
    # <section class="era"> units so opening the first lesson of a unit preserves a1/index's fingerprint.
    for details in main.select("details.coming"):
        summary = details.find("summary", recursive=False)
        if isinstance(summary, Tag):
            for small in summary.find_all("small", recursive=False):
                cleaned = A1_INDEX_COMING_UNIT_RE.sub("", small.get_text(" "))
                cleaned = A1_INDEX_UNIT_STATE_RE.sub("", cleaned).strip()
                small.string = cleaned
                small.name = "p"
            for span in summary.find_all("span", recursive=False):
                span.name = "p"
            summary.unwrap()
    for node in main.select("section.era p.years em, p.wait, ol.lessons li em"):
        node.decompose()


def _extract_html_main_fast(
    raw_html: str, island_view: Callable[[Tag, dict[str, Any]], dict[str, Any]] | None = None
) -> tuple[list[str], set[str]]:
    """Fast extraction of <main> text (excluding shared site frame) plus images, maps, sounds and <astro-island props>.

    ``island_view`` replaces the props of one island; ``_repair_refusal`` undoes a repair with it.
    """
    main_match = re.search(r"<main\b[^>]*>([\s\S]*?)</main>", raw_html, re.IGNORECASE)
    region = main_match.group(1) if main_match else raw_html
    soup = BeautifulSoup(region, "lxml")
    root_el = soup.find("body")
    container: Tag = root_el if isinstance(root_el, Tag) else soup
    for hidden in container.select(f"script, style, template, {SHARED_FRAME_SELECTORS}"):
        hidden.decompose()
    svg_labels = _extract_svg_map_labels(container)
    for hidden in container.select("[aria-hidden=true]"):
        hidden.decompose()
    img_addrs = _extract_image_addresses(container)
    island_strings: list[str] = []
    island_sounds: set[str] = set()
    for audio in container.select("audio[src], audio source[src]"):
        src = str(audio.get("src") or "").strip()
        if src.startswith("/") and SOUND_FILE_RE.search(src):
            island_sounds.add(src)
    for island in container.find_all("astro-island"):
        raw_attr = island.get("props")
        if isinstance(raw_attr, str) and raw_attr:
            try:
                raw_props = json.loads(raw_attr)
            except ValueError:
                raw_props = None
            if isinstance(raw_props, dict):
                decoded = {k: _decode_astro_prop(v) for k, v in raw_props.items()}
                if island_view is not None:
                    decoded = island_view(island, decoded)
                _astro_strings_and_sounds(decoded, "", island_strings, island_sounds)
    cleaned_region = "".join(str(child) for child in container.contents)
    lines = _html_lines(cleaned_region)
    lines.extend(svg_labels)
    lines.extend(img_addrs)
    lines.extend(island_strings)
    return lines, island_sounds


def _extract_html_main(
    html_path: Path,
    dist: Path,
    *,
    normalize_a1_index: bool = False,
    force_dom: bool = False,
) -> tuple[list[str], list[tuple[str, str]]]:
    raw_html = html_path.read_text(encoding="utf-8")
    if REDIRECT_META_RE.search(raw_html[:1024]):
        raise ValueError(f"{html_path} is a redirect stub, not a rendered page")
    if (
        not force_dom
        and not normalize_a1_index
        and "data-say=" not in raw_html
        and "data-a1-lesson=" not in raw_html
    ):
        fast_lines, fast_sounds = _extract_html_main_fast(raw_html)
        fast_recordings: list[tuple[str, str]] = []
        for address in sorted(fast_sounds):
            audio_file = dist / address.lstrip("/")
            if audio_file.is_file():
                fast_recordings.append((address, sha256_file(audio_file)))
        return fast_lines, fast_recordings

    soup = BeautifulSoup(raw_html, "lxml")
    main = soup.find("main")
    if not isinstance(main, Tag):
        raise ValueError(f"{html_path} has no <main> element")
    for hidden in main.select(f"script, style, template, {SHARED_FRAME_SELECTORS}"):
        hidden.decompose()
    svg_labels = _extract_svg_map_labels(main)
    for hidden in main.select("[aria-hidden=true]"):
        hidden.decompose()
    if normalize_a1_index:
        _normalize_a1_index_dom(main)
    for button in main.find_all("button"):
        button.insert_before(" ")
        button.insert_after(" ")
    for span in main.select("span + span"):
        span.insert_before(" ")

    lines: list[str] = []
    sound_paths: set[str] = set()
    for button in main.select("button[data-say]"):
        say = str(button.get("data-say") or "")
        if say.startswith("/") and SOUND_FILE_RE.search(say):
            sound_paths.add(say)
    for audio in main.select("audio[src], audio source[src]"):
        src = str(audio.get("src") or "").strip()
        if src.startswith("/") and SOUND_FILE_RE.search(src):
            sound_paths.add(src)

    for tag in main.find_all(True):
        if tag.find_parent("astro-island"):
            continue
        for attr in LABELS:
            label = _clean_space(str(tag.get(attr) or ""))
            if label:
                lines.append(label)
        if tag.name == "astro-island":
            raw_props = json.loads(str(tag.get("props") or "{}"))
            decoded = {k: _decode_astro_prop(v) for k, v in raw_props.items()}
            _astro_strings_and_sounds(decoded, "", lines, sound_paths)
        elif tag.name in BLOCKS:
            own = _own_text(tag)
            if own:
                lines.append(own)
    lines.extend(svg_labels)
    lines.extend(_extract_image_addresses(main))

    recordings: list[tuple[str, str]] = []
    for address in sorted(sound_paths):
        audio_file = dist / address.lstrip("/")
        if not audio_file.is_file():
            raise FileNotFoundError(f"Missing recording referenced by {html_path}: {address}")
        recordings.append((address, sha256_file(audio_file)))
    return lines, recordings


def _fingerprint_payload(page: str, lines: list[str]) -> str:
    """Hash canonical learner text, answer keys and pictures as TruffleHog-safe ``sha256-v2-b64:...``."""
    payload = json.dumps(
        {"page": page, "lines": lines},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return "sha256-v2-b64:" + base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def normalize_fingerprint(raw: Any) -> str | None:
    """Normalize a ``sha256-v2-b64:...``, ``sha256-b64:...`` or legacy 64-char hex digest."""
    if not isinstance(raw, str):
        return None
    if SHA256_V2_B64_RE.fullmatch(raw) or SHA256_B64_RE.fullmatch(raw):
        b64 = raw.split(":", 1)[1]
        try:
            decoded = base64.urlsafe_b64decode(b64 + "=")
        except ValueError:
            return None
        return raw if len(decoded) == 32 else None
    if SHA256_RE.fullmatch(raw):
        return "sha256-b64:" + base64.urlsafe_b64encode(bytes.fromhex(raw)).decode("ascii").rstrip("=")
    return None


def sound_section_sha256(a1_receipt: dict[str, Any]) -> str | None:
    """Return a deterministic TruffleHog-safe digest of the ``sound`` section in an A1 receipt.json."""
    sound = a1_receipt.get("sound")
    if not isinstance(sound, dict) or not sound:
        return None
    payload = json.dumps(sound, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return "sha256-b64:" + base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def _a1_sound_sha_for_page(page: str, root: Path) -> str | None:
    m = re.fullmatch(r"a1/lesson-(\d+)", page)
    if not m:
        return None
    receipt_file = root / A1_COURSE_DIR_REL / "lessons" / f"lesson-{m.group(1)}" / "receipt.json"
    if not receipt_file.is_file():
        return None
    rdata, err = _load_json_dict(receipt_file, str(receipt_file))
    if err or rdata is None:
        return None
    return sound_section_sha256(rdata)


def _utc_now(now: dt.datetime | None = None) -> dt.datetime:
    return now if now is not None else dt.datetime.now(dt.UTC)


def _is_future_ts(ts: dt.datetime, now: dt.datetime) -> bool:
    return ts > now + MAX_CLOCK_SKEW


def _is_future_date(d: dt.date, now: dt.datetime) -> bool:
    return d > (now + dt.timedelta(hours=14)).date()


def parse_utc_timestamp(raw: Any) -> dt.datetime | None:
    """Parse an ISO-8601 UTC timestamp string (``YYYY-MM-DDTHH:MM:SSZ`` or ``+00:00``)."""
    if not isinstance(raw, str) or not UTC_TS_RE.fullmatch(raw):
        return None
    try:
        parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def story_source_path(page: str, root: Path = ROOT) -> Path:
    validate_page_name(page)
    kind, slug = page.split("/", 1)
    if kind == "bio":
        return root / BIO_DIR_REL / slug / "entry.json"
    if kind == "hist":
        return root / HIST_DIR_REL / slug / "lesson.json"
    raise ValueError(f"{page} is not a bio or hist page")


def built_html_path(page: str, dist: Path, *, allow_preview: bool = False) -> Path:
    validate_page_name(page)
    if page.startswith("a1/lesson-"):
        nn = page.removeprefix("a1/lesson-")
        public_path = dist / f"a1/lesson-{nn}/index.html"
        if public_path.is_file() or not allow_preview:
            return public_path
        preview_path = dist / f"preview/a1-lesson-{nn}/index.html"
        return preview_path if preview_path.is_file() else public_path
    if page.endswith("/index"):
        return dist / f"{page}.html"
    candidate = dist / page / "index.html"
    if candidate.is_file():
        return candidate
    direct = dist / f"{page}.html"
    return direct if direct.is_file() else candidate


def _raw_route_name_from_html(html_path: Path, dist: Path) -> str | None:
    rel = html_path.relative_to(dist).as_posix()
    if rel == "index.html":
        return "index"
    if rel.endswith("/index.html"):
        stem = rel[: -len("/index.html")]
        return f"{stem}/index" if "/" not in stem else stem
    if rel.endswith(".html"):
        return rel[: -len(".html")]
    return None


def _route_name_from_html(html_path: Path, dist: Path) -> str | None:
    name = _raw_route_name_from_html(html_path, dist)
    if name is None:
        return None
    return name if PAGE_RE.fullmatch(name) else None


def is_non_curriculum_page(page: str) -> bool:
    return page in NON_CURRICULUM_PAGES or page.startswith(NON_CURRICULUM_PREFIXES)


def _html_has_ukrainian_in_main(html_path: Path) -> bool:
    raw = html_path.read_text(encoding="utf-8", errors="ignore")
    if REDIRECT_META_RE.search(raw[:1024]):
        return False
    main_match = re.search(r"<main\b[^>]*>([\s\S]*?)</main>", raw, re.IGNORECASE)
    region = main_match.group(1) if main_match else raw
    region = STRIP_HIDDEN_HTML_RE.sub("", region)
    if CYRILLIC_RE.search(ANY_TAG_RE.sub(" ", region)):
        return True
    return "astro-island" in region and any(CYRILLIC_RE.search(line) for line in _extract_html_main_fast(region)[0])


def _discover_dist_pages_and_faults(dist: Path) -> tuple[list[str], list[str]]:
    """Discover every built non-redirect curriculum page in ``dist`` with Ukrainian text, and report invalid routes."""
    if not dist.is_dir():
        return [], []
    found: list[str] = []
    faults: list[str] = []
    for html_path in sorted(dist.rglob("*.html")):
        raw_name = _raw_route_name_from_html(html_path, dist)
        if raw_name is None or is_non_curriculum_page(raw_name):
            continue
        if not PAGE_RE.fullmatch(raw_name):
            if _html_has_ukrainian_in_main(html_path):
                faults.append(
                    f"{raw_name}: built learner page with Ukrainian text has an invalid route name "
                    "(expected lowercase ASCII letters, digits, hyphens and slashes)"
                )
            continue
        if _html_has_ukrainian_in_main(html_path):
            found.append(raw_name)
    return found, faults


def discover_dist_pages(dist: Path) -> list[str]:
    """Discover every built non-redirect curriculum page in ``dist`` that contains Ukrainian text."""
    found, _ = _discover_dist_pages_and_faults(dist)
    return found


def _story_pictures(src: Path, data: dict[str, Any]) -> list[str]:
    """History illustrations can occur inside nested sections and blocks."""
    def files(value: Any):
        if isinstance(value, list):
            for item in value:
                yield from files(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                if key == "file":
                    yield item
                else:
                    yield from files(item)

    pictures = []
    for stem in files(data):
        if not isinstance(stem, str) or not stem or Path(stem).name != stem:
            raise ValueError("invalid story picture name")
        for suffix in (".webp", "@2x.webp"):
            image = src.with_name(stem + suffix)
            if image.is_symlink() or not image.is_file():
                raise ValueError(f"missing story picture {image.name}")
            pictures.append(f"{image.name}:{sha256_file(image)}")
    return pictures


def extract_page_content(
    page: str,
    *,
    root: Path = ROOT,
    dist: Path | None = None,
    allow_preview: bool = False,
) -> PageContent:
    """Compute canonical learner lines, recording digests and SHA-256 fingerprint."""
    validate_page_name(page)
    pictures: list[str] = []
    use_story_json = page.startswith(("bio/", "hist/")) and page not in ("bio/index", "hist/index")
    if use_story_json and story_source_path(page, root).is_file():
        src = story_source_path(page, root)
        data = json.loads(src.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"{src}: expected a JSON object")
        lines: list[str] = []
        _walk_story_json(data, "", lines)
        pictures = _story_pictures(src, data)
        recordings: list[tuple[str, str]] = []
    else:
        resolved_dist = dist if dist is not None else root / "site/dist"
        html_path = built_html_path(page, resolved_dist, allow_preview=allow_preview)
        if not html_path.is_file():
            raise FileNotFoundError(
                f"Built page missing for {page}: {html_path} (run `npm --prefix site run build:shell`)"
            )
        lines, recordings = _extract_html_main(
            html_path,
            resolved_dist,
            normalize_a1_index=(page == "a1/index"),
        )
    fp = _fingerprint_payload(page, [*lines, *pictures])
    return PageContent(
        page=page,
        lines=tuple(lines),
        recordings=tuple(recordings),
        fingerprint=fp,
        pictures=tuple(pictures),
    )


def public_pages(root: Path = ROOT, *, dist: Path | None = None) -> list[str]:
    """Return every public learner page: from built ``dist`` (all curricula) unioned with known sources."""
    found: set[str] = set()
    bio_dir = root / BIO_DIR_REL
    if bio_dir.is_dir():
        for entry_file in sorted(bio_dir.glob("*/entry.json")):
            data = json.loads(entry_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("published") is True:
                found.add(f"bio/{entry_file.parent.name}")
    hist_dir = root / HIST_DIR_REL
    if hist_dir.is_dir():
        for lesson_file in sorted(hist_dir.glob("*/lesson.json")):
            data = json.loads(lesson_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("published") is True:
                found.add(f"hist/{lesson_file.parent.name}")
    if (root / A1_ENTRANCE_PAGE_REL).is_file():
        found.add("a1/index")
    a1_dir = root / A1_LESSONS_DIR_REL
    if a1_dir.is_dir():
        for lesson_ts in a1_dir.glob("lesson-*/lesson.ts"):
            if A1_LESSON_DIR_RE.fullmatch(lesson_ts.parent.name):
                found.add(f"a1/{lesson_ts.parent.name}")
    if dist is not None and dist.is_dir():
        found.update(discover_dist_pages(dist))
    return sorted(found)


def record_path(page: str, root: Path = ROOT) -> Path:
    validate_page_name(page)
    return root / RECORDS_DIR_REL / f"{page}.json"


def owner_read_path(page: str, root: Path = ROOT) -> Path:
    validate_page_name(page)
    return root / RECORDS_DIR_REL / OWNER_READS_SUBDIR / f"{page}.json"


def waiting_path(root: Path = ROOT) -> Path:
    return root / RECORDS_DIR_REL / WAITING_FILENAME


def workflow_path_for_page(page: str, root: Path = ROOT) -> Path:
    kind = page.split("/", 1)[0]
    mapped = WORKFLOW_KIND_ALIASES.get(kind, kind)
    return root / WORKFLOW_DIR_REL / f"{mapped}.json"


# ---------------------------------------------------------------- A1 plan packet


def _read_tsv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def _render_readable_page_txt(
    html_path: Path,
    *,
    page: str | None = None,
    dist: Path | None = None,
    visible_only: bool = False,
) -> str:
    """Render built HTML <main> (or built bio .md + map labels) as clean Markdown for the teacher reader.

    With ``visible_only``, only what a learner can see on the built page counts: nothing hidden, but each meaning that opens
    when the learner presses a word of a life.
    """
    raw_html = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw_html, "lxml")
    main = soup.find("main")
    if not isinstance(main, Tag):
        return ""
    for hidden in main.select(f"script, style, template, {SHARED_FRAME_SELECTORS}"):
        hidden.decompose()
    glossary: list[dict[str, str]] = []
    if visible_only:
        unseen = [*main.select(UNSEEN_SELECTORS), *(t for t in main.select("[style]") if UNSEEN_STYLE.search(str(t["style"])))]
        for hidden in unseen:
            hidden.decompose()
        for words in main.select("dialog[data-words]"):
            glossary += json.loads(str(words["data-words"]))

    svg_labels = _extract_svg_map_labels(main)

    if not visible_only and page and page.startswith("bio/") and page != "bio/index" and dist is not None:
        bio_md = dist / f"{page}.md"
        if bio_md.is_file():
            md_text = bio_md.read_text(encoding="utf-8").strip()
            extras: list[str] = [lbl for lbl in svg_labels if lbl not in md_text]
            for cap in main.select(".mapcaption, figcaption, summary"):
                cap_txt = _clean_space(cap.get_text(" "))
                if cap_txt and cap_txt not in md_text and cap_txt not in extras:
                    extras.append(cap_txt)
            if extras:
                md_text = md_text + "\n\n## Написи на картах\n\n" + "\n".join(extras)
            return md_text + "\n"

    # Preserve SVG map/diagram labels in document order before stripping aria-hidden decorative elements.
    for svg in list(main.find_all("svg")):
        if svg.find_parent("nav") or svg.find_parent(class_="lu-breadcrumbs"):
            continue
        texts: list[str] = []
        seen: set[str] = set()
        for tnode in svg.find_all(["text", "title", "desc"]):
            cleaned = _clean_space(tnode.get_text(" "))
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                texts.append(cleaned)
        if texts:
            placeholder = soup.new_tag("div")
            placeholder["data-lu-svg-labels"] = "1"
            placeholder.string = "Написи на карті: " + ", ".join(texts)
            svg.replace_with(placeholder)

    for hidden in main.select("[aria-hidden=true], dialog, .bookmark, .only-js"):
        hidden.decompose()

    out: list[str] = []
    if visible_only:
        # A meaning opens only from a shown word that is not disabled; as in reader.ts, the word names its place in the list.
        pressed = {str(word["data-word"]) for word in main.select(".word[data-word]:not(:disabled, [inert] *)")}
        opened = [entry for n, entry in enumerate(glossary) if str(n) in pressed]
        out = [_clean_space(main.get_text(" ")), *(f"{entry['word']} — {entry['meaning']}" for entry in opened)]
    for tag in main.find_all(True):
        if tag.find_parent("astro-island"):
            continue
        if tag.name in HEADINGS:
            level = int(tag.name[1])
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(f"\n{'#' * level} {text}\n")
        elif tag.name == "summary":
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(f"\n### {text}\n")
        elif tag.name == "div" and (
            tag.get("data-lu-svg-labels") == "1"
            or "mapcaption" in (tag.get("class") or [])
            or "start" in (tag.get("class") or [])
            or "era" in (tag.get("class") or [])
        ):
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(text)
        elif tag.name == "strong" and "l-label" in (tag.get("class") or []) and tag.find_parent("figure"):
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(f"[Label] {text}")
        elif tag.name == "astro-island":
            comp_name = json.loads(str(tag.get("opts") or "{}")).get("name", "")
            raw_props = json.loads(str(tag.get("props") or "{}"))
            props = {k: _decode_astro_prop(v) for k, v in raw_props.items()}
            emitted_here: list[str] = []
            if isinstance(props.get("instruction"), str) and props["instruction"].strip():
                emitted_here.append(f"Instruction: {props['instruction'].strip()}")
            if comp_name == "DialogueBox":
                title = props.get("title")
                if title:
                    emitted_here.append(f"Dialogue: {title}")
                for ex in props.get("exchanges", []) or []:
                    if isinstance(ex, dict):
                        spk = ex.get("speaker", "")
                        txt = ex.get("text", "")
                        en = ex.get("translationEn", "")
                        emitted_here.append(f"- **{spk}:** {txt} ({en})" if en else f"- **{spk}:** {txt}")
            elif comp_name == "Quiz":
                for q in props.get("questions", []) or []:
                    if not isinstance(q, dict):
                        continue
                    q_sound = q.get("sound")
                    snd_label = ""
                    if isinstance(q_sound, dict) and q_sound.get("text"):
                        snd_label = f" [audio: {q_sound['text']}]"
                    emitted_here.append(f"- Q: {q.get('question', '')}{snd_label}")
                    reasons = q.get("optionWhy")
                    for n, opt in enumerate(q.get("options", []) or []):
                        if isinstance(opt, dict):
                            mark = " [correct]" if opt.get("correct") else ""
                            why = (
                                f" (feedback: {reasons[n]})"
                                if isinstance(reasons, list) and n < len(reasons) and reasons[n]
                                else ""
                            )
                            emitted_here.append(f"  - {opt.get('text', '')}{mark}{why}")
                    if reasons is None and str(q.get("explanation") or "").strip():
                        emitted_here.append(f"  (feedback: {str(q['explanation']).strip()})")
            elif comp_name == "FillIn":
                for item in props.get("items", []) or []:
                    if isinstance(item, dict):
                        options, reasons = item.get("options") or [], item.get("optionWhy")
                        # As in FillIn.tsx: in these modes a reason for each choice replaces the explanation.
                        own = item.get("mode") in ("form-choice", "orthography") and reasons is not None
                        choice = " / ".join(str(o) for o in options)
                        offered = f" [choice: {choice}]" if choice else ""
                        why = "" if own else f" ({item.get('explanation', '')})"
                        emitted_here.append(f"- Fill in: {item.get('sentence', '')}{offered} -> {item.get('answer', '')}{why}")
                        if own:
                            emitted_here += [f"  - {o} (feedback: {r})" for o, r in zip(options, reasons or [], strict=False)]
            elif comp_name == "CountSyllables":
                for item in props.get("items", []) or []:
                    if isinstance(item, dict):
                        reason = str(item.get("explanation") or "").strip()
                        why = f" (feedback: {reason})" if reason else ""
                        emitted_here.append(
                            f"- Count syllables: {item.get('word', '')} ({item.get('translation', '')}) -> {item.get('correct', '')}{why}"
                        )
            elif comp_name == "MatchUp" or comp_name == "MatchUpAloud":
                for pair in props.get("pairs", []) or []:
                    if isinstance(pair, dict):
                        reason = str(pair.get("why") or "").strip()
                        why = f" (feedback: {reason})" if reason else ""
                        emitted_here.append(f"- Match: {pair.get('left', '')} = {pair.get('right', '')}{why}")
            elif comp_name == "Order":
                items = props.get("items", []) or []
                order_idx = props.get("correct_order", []) or []
                ordered = [items[i] for i in order_idx if isinstance(i, int) and 0 <= i < len(items)]
                explanation = str(props.get("explanation") or "").strip()
                why = f" (feedback: {explanation})" if explanation else ""
                emitted_here.append("- Put in order: " + " → ".join(str(x) for x in ordered) + why)
            elif comp_name == "GroupSort":
                groups = props.get("groups", {}) or {}
                if isinstance(groups, dict):
                    for gname, gitems in groups.items():
                        entries = gitems or []
                        if any(isinstance(x, dict) and str(x.get("why") or "").strip() for x in entries):
                            emitted_here.append(f"- Group {gname}:")
                            for x in entries:
                                text = x.get("text", str(x)) if isinstance(x, dict) else str(x)
                                reason = str(x.get("why") or "").strip() if isinstance(x, dict) else ""
                                why = f" (feedback: {reason})" if reason else ""
                                emitted_here.append(f"  - {text}{why}")
                        else:
                            words_list = [
                                x.get("text", str(x)) if isinstance(x, dict) else str(x)
                                for x in entries
                            ]
                            emitted_here.append(f"- Group {gname}: {', '.join(words_list)}")
            elif comp_name == "LetterGrid":
                letters = props.get("letters", []) or []
                cards_txt = [
                    f"{c.get('upper', '')}/{c.get('lower', '')}: {c.get('key_word', '')} ({c.get('note', '')})"
                    for c in letters
                    if isinstance(c, dict)
                ]
                if cards_txt:
                    emitted_here.append("Alphabet cards: " + "; ".join(cards_txt))
            else:
                strings: list[str] = []
                _astro_strings_and_sounds(props, "", strings, set())
                filtered = [
                    s
                    for s in strings
                    if s not in ("audio", "image", "orthography", "form-choice")
                    and not s.startswith("img:")
                ]
                if filtered:
                    emitted_here.append(f"[{comp_name}] " + " | ".join(filtered))
            # Also include any SSR-rendered visible prose inside the island (e.g. activity headers or guide legend)
            # that did not come from props so no visible learner instruction is dropped.
            emitted_blob = "\n".join(emitted_here)
            for ssr_tag in tag.find_all(["h2", "h3", "h4", "p", "li", "figcaption", "div", "span"]):
                if ssr_tag.find_parent("button"):
                    continue
                if ssr_tag.name == "div":
                    raw_cls = ssr_tag.get("class")
                    classes = [str(c) for c in raw_cls] if isinstance(raw_cls, list) else []
                    if not any(
                        tok in c.lower()
                        for c in classes
                        for tok in ("header", "title", "instruction", "prompt", "credit")
                    ):
                        continue
                elif ssr_tag.name == "span":
                    raw_cls = ssr_tag.get("class")
                    classes = [str(c) for c in raw_cls] if isinstance(raw_cls, list) else []
                    if not any("placeholder" in c.lower() for c in classes):
                        continue
                ssr_txt = _clean_space(ssr_tag.get_text(" "))
                if ssr_txt and ssr_txt not in emitted_blob:
                    emitted_here.append(ssr_txt)
                    emitted_blob += "\n" + ssr_txt
            out.extend(emitted_here)
        elif tag.name == "p":
            if tag.find_parent(["li", "td", "th", "dt", "dd", "figcaption", "summary", "blockquote"]):
                continue
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(text)
        elif tag.name == "li" and not tag.find_parent("nav"):
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(f"- {text}")
        elif tag.name == "dt":
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(f"- **{text}**")
        elif tag.name == "dd":
            text = _clean_space(tag.get_text(" "))
            if text:
                if out and out[-1].startswith("- **") and " — " not in out[-1]:
                    out[-1] = f"{out[-1]} — {text}"
                else:
                    out.append(f"  {text}")
        elif tag.name == "tr":
            cells = [_clean_space(c.get_text(" ")) for c in tag.find_all(["th", "td"], recursive=False)]
            if any(cells):
                out.append("| " + " | ".join(cells) + " |")
        elif tag.name == "blockquote":
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(f"> {text}")
        elif tag.name == "figcaption":
            text = _clean_space(tag.get_text(" "))
            if text:
                out.append(f"[Caption] {text}")
    return "\n".join(out).strip() + "\n"


def _story_plan(folder: Path) -> list[str]:
    """Bind earlier findings without showing them to the independent reader."""
    scenes = folder / "scenes.md"
    facts = folder / "fact-check.md"
    sections = []
    if scenes.is_file():
        sections.append("## scenes.md\n\n" + scenes.read_text(encoding="utf-8"))
    if facts.is_file():
        sections.append(f"fact-check.md SHA-256: {sha256_file(facts)}")
    return sections


# These exact words are part of the plan hashes of the published A1 editions.
LEGACY_A1_OUTLINE_PARAGRAPH = (
    "In units 1–3, English explains the Ukrainian examples and the main text is 15–40 words. "
    "In units 4–6, headings are bilingual and texts grow to 40–70 words. "
    "Familiar instructions become Ukrainian in units 7–9 (70–100 words). "
    "Units 10–12 use easy Ukrainian explanations with English for new grammar (100–150 words). "
    "Units 13–14 use Ukrainian with English support for new words and hard points (150–200 words)."
)


def build_plan_packet(page: str, *, root: Path = ROOT, extra_plan: Path | None = None, edition: str | None = None) -> str:
    """Build a concise plan + prior/next context + standing owner decisions file for the reader."""
    if extra_plan is not None and not re.fullmatch(r"a1/lesson-\d+", page):
        return extra_plan.read_text(encoding="utf-8")

    if page.startswith("a2/") and page != "a2/index" and page.count("/") == 1:
        plan = root / "curriculum/l2-uk-en/plans" / f"{validate_page_name(page)}.yaml"
        try:
            return plan.read_text(encoding="utf-8")
        except FileNotFoundError:
            pass  # A page without a plan keeps the generic packet.

    sections: list[str] = [f"# Plan and standing decisions for `{page}`"]
    if page.startswith("a1/"):
        course_dir = root / A1_COURSE_DIR_REL
        lessons_rows = _read_tsv(course_dir / "lessons.tsv")
        words_rows = _read_tsv(course_dir / "words.tsv")
        immersion = ""
        match = re.fullmatch(r"a1/lesson-(\d+)", page)
        if match:
            num = int(match.group(1))
            nn = match.group(1)
            prior = [r for r in lessons_rows if r.get("lesson", "").isdigit() and int(r["lesson"]) < num]
            current = [r for r in lessons_rows if r.get("lesson") == str(num)]
            upcoming = [r for r in lessons_rows if r.get("lesson", "").isdigit() and num < int(r["lesson"]) <= num + 5]
            if not current:
                raise ValueError(f"lessons.tsv has no lesson {num}, so nothing says what {page} teaches")
            row = current[0]
            edition_errors: list[str] = []
            legacy = uses_legacy_immersion(num, root=root, edition=edition, errors=edition_errors)
            for edition_err in edition_errors:
                print(f"{page}: {edition_err}; using legacy rules", file=sys.stderr)
            sections.append(
                f"## Lesson in the course\n\n"
                f"- Lesson {num} (Unit {row.get('unit')}: {row.get('unit_title')}): "
                f"**{row.get('title')}** — example: {row.get('example')}"
            )
            sections.append(teacher_questions(row, lessons_rows, root=root, edition=edition))
            if prior:
                sections.append(
                    "## Taught before\n\n"
                    + "\n".join(f"- Lesson {r['lesson']}: {r['title']} ({r.get('example', '')})" for r in prior[-6:])
                )
            else:
                sections.append("## Taught before\n\nNone — Lesson 1 is for a complete adult beginner who knows no Ukrainian yet.")
            if upcoming:
                sections.append(
                    "## Comes later\n\n"
                    + "\n".join(f"- Lesson {r['lesson']}: {r['title']} ({r.get('example', '')})" for r in upcoming)
                )
            # Without this list the reader cannot say which words arrive too early.
            met: dict[int, list[str]] = {}
            for r in words_rows:
                if r.get("lesson", "").isdigit() and int(r["lesson"]) < num:
                    met.setdefault(int(r["lesson"]), []).append(r.get("word", ""))
            if met:
                sections.append(
                    "## Words already taught\n\n"
                    + "\n".join(f"- Lesson {n}: {', '.join(found)}" for n, found in sorted(met.items()))
                )
            if legacy:
                immersion = "- Directions are in English in units 1–6; Ukrainian share rises later.\n"
            else:
                if not met and num > 1:
                    raise ValueError(f"words.tsv has no prior words for {page}")
                words_met = sum(len(found) for found in met.values())
                kind = row["kind"]
                step = immersion_step_for(num, words_met, course_dir)
                questions = "\n".join(f"  {n}. {question}" for n, question in enumerate(CLOSING_QUESTIONS, 1))
                step_line = (
                    f"- Immersion step: no step set yet for lessons 1–{FIRST_IMMERSION_LESSON - 1} in immersion.tsv ({words_met:,} words met before).\n"
                    if step is None
                    else f"- Immersion step {f'{step.lessons}, review' if kind == 'review' else step.lessons} ({words_met:,} words met before; lowest limit {step.limit(kind)}% Ukrainian words, no upper limit). {step.guidance}\n"
                )
                immersion = (
                    "- For title words, directions and grammar words, first teach and practise with English. "
                    "Then use them with English beside them. Finally, use them alone.\n"
                    f"{step_line}"
                    "- Explanations of new grammar stay in English through lesson 114; no A1 lesson is wholly in Ukrainian. "
                    "Record a reason when the share falls below the lowest limit.\n"
                    "- Closing reader: each yes stops release. Mark the line.\n"
                    f"{questions}\n"
                )
            lesson_words = [r for r in words_rows if r.get("lesson") == str(num)]
            if lesson_words:
                sections.append(
                    f"## Planned words for Lesson {num}\n\n"
                    + "\n".join(
                        f"- {r.get('stressed') or r.get('word')} — {r.get('english')} ({r.get('status')}, {r.get('first_met')})"
                        for r in lesson_words
                    )
                )
            plan_file = extra_plan or course_dir / "lessons" / f"lesson-{nn}" / "plan.md"
            if extra_plan or plan_file.is_file():
                raw = plan_file.read_bytes()
                excerpt = raw.decode("utf-8").partition("## Changes to the text")[0].strip()
                sections.append(f"## Lesson plan\n\n{excerpt}\n\nFull plan SHA-256: {sha256_bytes(raw)}")
            edit_notes = course_dir / "lessons" / f"lesson-{nn}" / "edit-notes.md"
            if (
                not legacy
                and edit_notes.is_file()
                and (counts := re.search(
                    r"(?m)^English edit word counts: [0-9]+(?:,[0-9]{3})* before, [0-9]+(?:,[0-9]{3})* after\.$",
                    edit_notes.read_text(encoding="utf-8"),
                ))
            ):
                sections.append("## English edit\n\n" + counts[0])
            inputs = [("Course outline", course_dir / "outline.md")]
            unit = _a1_unit_for_lesson(num, root)
            if unit:
                inputs.append(("Unit sources", course_dir / f"sources/unit-{unit}.md"))
            for title, path in inputs:
                if path.is_file():
                    content = path.read_text(encoding="utf-8")
                    if title == "Course outline":
                        paragraph = LEGACY_A1_OUTLINE_PARAGRAPH + "\n\n" if legacy else ""
                        content = re.sub(
                            r"(?ms)^\*\*How much Ukrainian\.\*\* .+?(?=^## )",
                            paragraph,
                            content,
                            count=1,
                        )
                    sections.append(f"## {title}\n\n" + content)
        elif page == "a1/index":
            outline_file = course_dir / "outline.md"
            if outline_file.is_file():
                sections.append("## Course outline\n\n" + outline_file.read_text(encoding="utf-8").strip())

        sections.append(
            "## Standing decisions of the owner (A1)\n\n"
            "- Adult learner: use plain, real grammar terms (e.g. syllable / склад), no nursery words or cheering.\n"
            "- No English sound approximations for how Ukrainian letters sound: learners hear native recordings.\n"
            "- Handwriting and italics are taught from Lesson 1 in every lesson that brings new letters (never optional), "
            "because printed italics have handwriting shapes (т, и, п, д, г).\n"
            f"{immersion}"
            "- Sound priority: Anna Ohoiko's free recordings first, then Wikimedia Commons, then our own computer voice."
        )
    elif page.startswith("bio/") and page != "bio/index":
        slug = page.split("/", 1)[1]
        entry_file = root / BIO_DIR_REL / slug / "entry.json"
        if entry_file.is_file():
            entry, err = _load_json_dict(entry_file, str(entry_file))
            if err is None and entry is not None:
                meta_lines: list[str] = []
                for field, label in (("name", "Person"), ("role", "Role"), ("years", "Years"), ("era", "Era")):
                    val = entry.get(field)
                    if isinstance(val, str) and val.strip():
                        meta_lines.append(f"- **{label}:** {val.strip()}")
                if meta_lines:
                    sections.append("## Biography metadata\n\n" + "\n".join(meta_lines))
        if not new_life(page, root):
            sections.extend(_story_plan(root / "plans/bio-drafts" / slug))
        sections.append(
            "## Standing decisions of the owner (Biographies)\n\n"
            "- Written in natural, plain Ukrainian for learners; every hard or archaic word has a stressed word card.\n"
            "- Historical claims and quotations come from verified primary and academic Ukrainian sources.\n"
            "- Ukrainian historical perspective throughout; never pivot through Russian or imperial framing."
        )
    elif page.startswith("hist/") and page != "hist/index":
        slug = page.split("/", 1)[1]
        lesson_file = root / HIST_DIR_REL / slug / "lesson.json"
        if lesson_file.is_file():
            lesson_data, err = _load_json_dict(lesson_file, str(lesson_file))
            if err is None and lesson_data is not None:
                meta_lines = []
                for field, label in (("title", "Title"), ("subtitle", "Subtitle"), ("year", "Year"), ("era", "Era")):
                    val = lesson_data.get(field)
                    if isinstance(val, (str, int)) and str(val).strip():
                        meta_lines.append(f"- **{label}:** {str(val).strip()}")
                if meta_lines:
                    sections.append("## History lesson metadata\n\n" + "\n".join(meta_lines))
        sections.extend(_story_plan(root / "plans/history-drafts" / slug))
        sections.append(
            "## Standing decisions of the owner (History)\n\n"
            "- Written in natural, clear Ukrainian for learners; glossary terms carry stress marks.\n"
            "- Every historical fact, date and map label is grounded in verified Ukrainian and academic sources.\n"
            "- Ukrainian perspective throughout; never use Russian or imperial framing."
        )
    return "\n\n".join(sections).strip() + "\n"


# ---------------------------------------------------------------- A1 deterministic checks (Point 4)


def _norm_gloss(text: str) -> str:
    cleaned = _clean_space(text).lower().strip("“”\"'()[].,;:!? ")
    cleaned = re.sub(r"^(?:a|an|the)\s+", "", cleaned)
    cleaned = re.sub(r"\s*\([^)]*\)\s*", " ", cleaned)
    return _clean_space(cleaned)


def _words_in_text(text: str) -> list[str]:
    return [w.strip("'-") for w in CYRILLIC_WORD_RE.findall(unicodedata.normalize("NFC", text)) if len(_plain_uk(w)) > 1]


def _a1_homographs(root: Path) -> set[str]:
    """Words that intentionally have >1 row in words.tsv (e.g. мати, ніж)."""
    counts: dict[str, int] = {}
    for row in _read_tsv(root / A1_COURSE_DIR_REL / "words.tsv"):
        w = _plain_uk(row.get("word", ""))
        if w:
            counts[w] = counts.get(w, 0) + 1
    return {w for w, n in counts.items() if n > 1}


def _extract_prose_glosses(text: str) -> list[tuple[str, str]]:
    """Find explicit (ukrainian_word, english_gloss) pairs stated in lesson prose."""
    found: list[tuple[str, str]] = []
    # Pattern 1: `word (“gloss”, ...)` or `word (“gloss”)`, with the whole phrase: the meaning of "Це кіт" is not one of "кіт"
    for m in re.finditer(
        r"([А-Яа-яЄєІіЇїҐґ\u0301'-]+(?:\s+[А-Яа-яЄєІіЇїҐґ\u0301'-]+)*)\s*\(([^)]{1,90})\)",
        text,
    ):
        uk = _plain_uk(m.group(1))
        inside = m.group(2)
        for piece in re.split(r"\s*,\s*", inside):
            gloss = _norm_gloss(piece)
            if gloss and not CYRILLIC_RE.search(gloss) and len(gloss.split()) <= 5:
                found.append((uk, gloss))
    # Pattern 2: `word means “gloss”` or `word, “gloss”` (match whole Cyrillic phrase so "Я тут" != "тут")
    for m in re.finditer(
        r"([А-Яа-яЄєІіЇїҐґ\u0301'-]+(?:\s+[А-Яа-яЄєІіЇїҐґ\u0301'-]+)*)(?:\s+means|\s*,\s*)\s*[“\"]([^”\"]{1,60})[”\"]",
        text,
    ):
        uk = _plain_uk(m.group(1))
        gloss = _norm_gloss(m.group(2))
        if gloss and not CYRILLIC_RE.search(gloss):
            found.append((uk, gloss))
    return found


def check_a1_lesson_html(
    html_path: Path,
    lesson_number: int,
    *,
    root: Path = ROOT,
) -> list[str]:
    """Run the deterministic A1 lesson checks that a program can decide with certainty.

    The first three are for lessons that teach letters or handwriting by the ``teaches`` column of lessons.tsv.
    A lesson whose row is missing, or does not say what it teaches, is a fault.

    1. Every letter shown in a letter strip has an example word in that section.
    2. Every exercise word whose task depends on letters/vowels uses only letters/vowels taught up to there.
    3. Every lesson introducing new letters has both handwriting instruction/practice and italics.
    4. Every Ukrainian word has at most one normalized English meaning on the page (outside homographs).
    """
    raw_html = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw_html, "lxml")
    main = soup.find("main")
    if not isinstance(main, Tag):
        return [f"a1/lesson-{lesson_number:02d}: built HTML has no <main>"]

    for hidden in main.select("script, style, template, [aria-hidden=true]"):
        hidden.decompose()

    faults: list[str] = []
    label = f"a1/lesson-{lesson_number:02d}"
    rows = _read_tsv(root / A1_COURSE_DIR_REL / "lessons.tsv")
    row = next((r for r in rows if r.get("lesson") == str(lesson_number)), None)
    if row is None:
        return [f"{label}: lessons.tsv has no such lesson, so nothing says which checks it needs"]
    try:
        teaches_letters = bool(teaching(row).keys() & {"letters", "handwriting"})
    except ValueError as exc:
        return [f"{label}: {exc}"]

    # Collect headings and their section elements, plus Astro components.
    components: list[tuple[str, str, dict[str, Any]]] = []  # (heading, comp_name, props)
    section_blocks: list[tuple[str, list[Tag]]] = []
    current_heading = "top"
    current_tags: list[Tag] = []

    for tag in main.find_all(True):
        if tag.find_parent("astro-island"):
            continue
        if tag.name in HEADINGS:
            if current_tags:
                section_blocks.append((current_heading, current_tags))
            current_heading = _clean_space(tag.get_text(" "))
            current_tags = []
            continue
        if tag.name == "astro-island":
            comp_name = json.loads(str(tag.get("opts") or "{}")).get("name", "")
            raw_props = json.loads(str(tag.get("props") or "{}"))
            decoded = {k: _decode_astro_prop(v) for k, v in raw_props.items()}
            components.append((current_heading, comp_name, decoded))
        else:
            current_tags.append(tag)
    if current_tags:
        section_blocks.append((current_heading, current_tags))

    # --- Check 1: Shown letter without an example word ---
    shown_letters_all: set[str] = set()
    for heading, tags in section_blocks if teaches_letters else ():
        # Look for letter-showcase strips: container whose own text is strictly >= 3 single
        # uppercase Cyrillic letters (no surrounding prose, no handwriting images).
        strips: list[list[str]] = []
        strip_tags: set[int] = set()
        for tag in tags:
            if tag.name in ("ul", "ol", "div", "p") and not tag.find("img"):
                direct = [c for c in tag.find_all(["li", "span", "b", "strong"], recursive=False)]
                singles = [_clean_space(c.get_text()) for c in direct]
                whole = _clean_space(tag.get_text(" "))
                if (
                    len(singles) >= 3
                    and all(len(s) == 1 and CYRILLIC_RE.fullmatch(s) and s.isupper() for s in singles)
                    and whole == " ".join(singles)
                ):
                    strips.append(singles)
                    strip_tags.add(id(tag))
        if not strips:
            continue
        # Join inline spans/marks inside buttons cleanly so highlighted letters (e.g. `<b>у</b>` in `тут`) stay one word,
        # while excluding the letter-strip container itself so its glued letters never count as an example word.
        section_pieces: list[str] = []
        for t in tags:
            if id(t) in strip_tags:
                continue
            if t.name in ("p", "li", "figcaption"):
                for btn in t.find_all("button"):
                    section_pieces.append(_clean_space(btn.get_text("")))
                section_pieces.append(_clean_space(t.get_text("")))
        example_words = [_plain_uk(w) for piece in section_pieces for w in _words_in_text(piece)]
        for strip in strips:
            for letter in strip:
                low = letter.lower()
                shown_letters_all.add(low)
                if not any(low in word for word in example_words):
                    faults.append(
                        f"{label}: {heading}: shown letter “{letter}” has no example word in this section"
                    )

    # --- Check 2: Exercise word with untaught letters where the exercise needs them ---
    taught_vowels: set[str] = set()
    taught_letters: set[str] = set(shown_letters_all)
    # Vowels explicitly taught in the Vowels section (single vowel letter + words beside it).
    for heading, tags in section_blocks:
        if "vowel" in heading.lower() or "голосн" in heading.lower():
            for tag in tags:
                if tag.name in ("b", "strong", "dt", "h3", "h4", "span"):
                    txt = _clean_space(tag.get_text())
                    if len(txt) == 1 and txt.lower() in UKRAINIAN_VOWELS:
                        # Skip sentences explicitly listing letters that "come later".
                        parent_p = tag.find_parent("p")
                        if parent_p and re.search(r"\bcome later\b|\blater in the course\b", parent_p.get_text(" "), re.I):
                            continue
                        taught_vowels.add(txt.lower())
    # Also include vowels/letters from `words.tsv` with first_met == "read" in lessons <= lesson_number.
    for row in _read_tsv(root / A1_COURSE_DIR_REL / "words.tsv"):
        if (
            row.get("lesson", "").isdigit()
            and int(row["lesson"]) <= lesson_number
            and row.get("first_met") == "read"
        ):
            for ch in _plain_uk(row.get("word", "")):
                if CYRILLIC_RE.fullmatch(ch):
                    taught_letters.add(ch)
                    if ch in UKRAINIAN_VOWELS:
                        taught_vowels.add(ch)
    for heading, comp_name, props in components:
        if comp_name == "HandwritingGuide":
            raw_letters = props.get("letters")
            if not isinstance(raw_letters, list):
                faults.append(f"{label}: {heading}: HandwritingGuide is missing a 'letters' list")
                continue
            for idx, item in enumerate(raw_letters, 1):
                capital = item.get("capital") if isinstance(item, dict) else None
                cyrillic = (
                    [ch for ch in _plain_uk(capital) if CYRILLIC_RE.fullmatch(ch)]
                    if isinstance(capital, str)
                    else []
                )
                if not cyrillic:
                    faults.append(
                        f"{label}: {heading}: HandwritingGuide entry #{idx} is missing a Cyrillic 'capital' letter"
                    )
                    continue
                for ch in cyrillic:
                    taught_letters.add(ch)
                    if ch in UKRAINIAN_VOWELS:
                        taught_vowels.add(ch)
        elif comp_name == "WatchAndRepeat":
            for item in props.get("items", []) or []:
                if isinstance(item, dict) and isinstance(item.get("letter"), str):
                    for ch in _plain_uk(item["letter"]):
                        if ch in UKRAINIAN_VOWELS:
                            taught_vowels.add(ch)
                        if CYRILLIC_RE.fullmatch(ch):
                            taught_letters.add(ch)

    for heading, comp_name, props in components if teaches_letters else ():
        if comp_name == "CountSyllables" and taught_vowels:
            for item in props.get("items", []) or []:
                if not isinstance(item, dict) or not isinstance(item.get("word"), str):
                    continue
                word = item["word"]
                word_vowels = {ch for ch in _plain_uk(word) if ch in UKRAINIAN_VOWELS}
                untaught = sorted(word_vowels - taught_vowels)
                if untaught:
                    faults.append(
                        f"{label}: {heading}: exercise word “{word}” uses untaught vowel letter(s) "
                        f"{', '.join(u.upper() for u in untaught)}"
                    )
        elif comp_name == "FillIn" and taught_vowels:
            for item in props.get("items", []) or []:
                if not isinstance(item, dict) or item.get("mode") != "orthography":
                    continue
                ans = _plain_uk(str(item.get("answer", "")))
                if ans in UKRAINIAN_VOWELS and ans not in taught_vowels:
                    faults.append(
                        f"{label}: {heading}: fill-in answer “{ans}” is an untaught vowel"
                    )

    # --- Check 3: New letters without handwriting or without italics ---
    comp_names = {name for _, name, _ in components}
    if teaches_letters:
        if "HandwritingGuide" not in comp_names or "Handwriting" not in comp_names:
            faults.append(
                f"{label}: lesson introduces new letters but lacks a HandwritingGuide and Handwriting practice"
            )
        # Check whether the page actually teaches or displays Ukrainian letters in italics.
        italic_cyrillic = any(
            CYRILLIC_RE.search(el.get_text())
            for el in main.select("i, em, [class*='italic'], [style*='italic']")
        )
        mentions_italics = bool(re.search(r"\bitalic(?:s)?\b|курсив", main.get_text(" "), re.IGNORECASE))
        if not italic_cyrillic and not mentions_italics:
            faults.append(
                f"{label}: lesson introduces new letters without showing or explaining them in italics"
            )

    # --- Check 4: More than one English meaning for one word ---
    homographs = _a1_homographs(root)
    glosses_by_word: dict[str, dict[str, str]] = {}  # plain_uk -> {norm_gloss: display_gloss}

    def add_gloss(uk_raw: str, en_raw: str) -> None:
        uk = _plain_uk(uk_raw)
        if not uk or len(uk) < 2 or " " in uk or uk in homographs:
            return
        norm = _norm_gloss(en_raw)
        if not norm or CYRILLIC_RE.search(norm):
            return
        glosses_by_word.setdefault(uk, {}).setdefault(norm, _clean_space(en_raw))

    # Prose glosses.
    for p in main.find_all("p"):
        if p.find_parent("astro-island") or p.find_parent("footer"):
            continue
        for uk, gloss in _extract_prose_glosses(_clean_space(p.get_text(" "))):
            add_gloss(uk, gloss)

    # Word list & card items (`<li><button data-say>word</button> gloss</li>`).
    for li in main.find_all("li"):
        if li.find_parent("astro-island") or li.find_parent("footer"):
            continue
        say_btn = li.find("button", attrs={"data-say": True})
        if not isinstance(say_btn, Tag):
            continue
        btn_txt = _clean_space(say_btn.get_text(""))
        # Skip positional stress examples like `at the start`, `in the middle`, `at the end`.
        rest = _clean_space(
            "".join(str(s) for s in li.find_all(string=True) if not s.find_parent("button"))
        )
        if rest and rest.lower() not in ("at the start", "in the middle", "at the end"):
            add_gloss(btn_txt, rest)

    # Quiz correct options for "What does the sign say?" / word meaning items.
    for _, comp_name, props in components:
        if comp_name == "Quiz":
            for q in props.get("questions", []) or []:
                if not isinstance(q, dict):
                    continue
                sounds = q.get("sounds") or []
                opts = q.get("options") or []
                correct_opts = [o.get("text", "") for o in opts if isinstance(o, dict) and o.get("correct")]
                if len(sounds) == 1 and len(correct_opts) == 1 and isinstance(sounds[0], dict):
                    uk_text = str(sounds[0].get("text", ""))
                    if "sign" in str(q.get("question", "")).lower():
                        add_gloss(uk_text, str(correct_opts[0]))
        elif comp_name == "LetterGrid":
            for card in props.get("letters", []) or []:
                if isinstance(card, dict) and isinstance(card.get("key_word"), str) and isinstance(card.get("note"), str):
                    add_gloss(card["key_word"], card["note"])

    for uk, variants in sorted(glosses_by_word.items()):
        if len(variants) > 1:
            shown = ", ".join(f"“{v}”" for v in variants.values())
            faults.append(f"{label}: word “{uk}” has more than one English meaning on the page: {shown}")

    return faults


# ---------------------------------------------------------------- Open conditions / review points (Point 3)


def _parse_review_verdict_comment(body: str) -> tuple[str | None, str] | None:
    """Parse a visible cross-family review summary comment into ``(sha, verdict)``."""
    if "### Cross-family review" in body:
        verdict_m = REVIEW_VERDICT_LINE_RE.search(body)
        if verdict_m:
            head_m = REVIEW_VERDICT_HEAD_RE.search(body)
            return (head_m.group(1).lower() if head_m else None, verdict_m.group(1).upper())
    return None


def fetch_ticket(number: int) -> dict[str, Any]:
    """Use all pages of comments, including tickets larger than gh issue view's first page."""
    endpoint = f"repos/{'/'.join(EXPECTED_GITHUB_REPO)}/issues/{number}"

    def get(path: str, *options: str) -> Any:
        return json.loads(subprocess.check_output(["gh", "api", path, *options], timeout=60))

    issue = get(endpoint)
    if not isinstance(issue, dict) or issue.get("number") != number or "pull_request" in issue or "body" not in issue:
        raise ValueError(f"Expected ticket #{number}, not a PR or incomplete response")
    pages = get(endpoint + "/comments", "--paginate", "--slurp")
    if not isinstance(pages, list) or not pages or not all(isinstance(page, list) for page in pages):
        raise ValueError(f"Missing comments on ticket #{number}")
    issue["comments"] = [comment for page in pages for comment in page]
    return issue


def _changed_page(path: str) -> str | None:
    for pattern, kind in (
        (r"site/src/data/bio/entries/([^/]+)/", "bio"),
        (r"site/src/data/history/lessons/([^/]+)/", "hist"),
        (r"(?:site/src/data/a1|plans/a1-course)/lessons/(lesson-\d+)/", "a1"),
        (r"site/public/audio/a1/(lesson-\d+)/", "a1"),
        (r"plans/bio-drafts/([^/]+)/(?:changes|additions)\.md$", "bio"),
        (r"plans/history-drafts/([^/]+)/(?:changes|additions)\.md$", "hist"),
        (r"site/src/data/(?:language|source)-checks/bio/([^/]+)\.json$", "bio"),
        (r"site/src/data/(?:language|source)-checks/hist/([^/]+)\.json$", "hist"),
    ):
        if match := re.match(pattern, path):
            return f"{kind}/{match[1]}"
    if path == "site/src/pages/a1/index.astro":
        return "a1/index"
    if match := re.fullmatch(r"site/src/content/docs/(.+)\.mdx?", path):
        return match[1]
    if match := re.fullmatch(r"plans/teacher-reads/(?:(?:owner-reads|live-checks)/)?(.+/.+)\.json", path):
        return match[1]
    return None


def _was_on_main(path: Path, root: Path) -> bool:
    """Tell whether main once held exactly these bytes at this path. An unreadable history proves nothing."""
    # The queue keeper passes the record of the reviewed head as a pure path that has only read_text.
    raw = path.read_bytes() if isinstance(path, Path) else path.read_text(encoding="utf-8").encode()
    # The full name: a tag or local branch called origin/main must not stand in for main.
    log = ["git", "log", "--first-parent", "--format=", "--raw", "--no-abbrev", "--no-renames",
           "refs/remotes/origin/main", "--", path.relative_to(root).as_posix()]
    try:
        blob = subprocess.check_output(["git", "hash-object", "--stdin"], input=raw, cwd=root, timeout=30).decode().strip()
        rows = subprocess.check_output(log, cwd=root, timeout=30).decode().splitlines()
    except (OSError, ValueError, subprocess.SubprocessError):
        return False
    return any(row.split()[3] == blob for row in rows if row.startswith(":"))


def check_linked_tickets(pr: dict[str, Any], *, closing_only: bool = False, root: Path = ROOT) -> list[str]:
    """Require a page ticket for each changed page, without inheriting an epic's backlog."""
    from lu_machinery.ci.pr_issue_link import ISSUE_LINK_RE, markdown_prose

    repo = "/".join(EXPECTED_GITHUB_REPO)
    links: dict[int, bool] = {}
    for match in ISSUE_LINK_RE.finditer(markdown_prose(pr.get("body") or "")):
        if (match["url_repo"] or match["slug"] or repo).lower() != repo:
            continue
        number = int(match["url_num"] or match["num"])
        closes = not match["kw"].lower().startswith("ref")
        if closes or not closing_only:
            links[number] = closes or links.get(number, False)
    if not links and not closing_only:
        return ["No linked ticket for this page. Add Refs #N to the pull request body."]
    files = pr.get("files", [] if closing_only else None)
    if not isinstance(files, list) or not all(isinstance(f, dict) and isinstance(f.get("path"), str) for f in files):
        return ["No readable file list of the pull request. Add number,files to gh pr view --json."]
    paths = {f["path"] for f in files}
    tickets: dict[str, set[int]] = {page: set() for path in paths if (page := _changed_page(path))}
    faults = []
    for number, closes in links.items():
        ticket = fetch_ticket(number)
        body = ticket.get("body") or ""
        text = f"{ticket.get('title', '')}\n{body}"
        named = set()
        for page in tickets:
            slug = page if page.endswith("/index") else page.split("/")[-1]
            if re.search(rf"(?<![\w-]){re.escape(slug)}(?![\w-])", text, re.I):
                named.add(page)
        # A reference to a parent epic must not import its backlog. Never skip
        # a closing link or mistake a page's own acceptance list for an epic.
        if not closes and len(links) > 1 and (
            any(isinstance(label, dict) and label.get("name") == "epic" for label in ticket.get("labels") or [])
            or (not named and re.search(r"(?im)^## Acceptance\b", body) and re.search(r"\bAC-\d+", body))
        ):
            continue
        for page in named:
            tickets[page].add(number)
        faults.extend(check_open_conditions(issue_data=ticket, label=f"#{number}"))
    for page, numbers in tickets.items():
        if not numbers:
            faults.append(f"No linked ticket names {page}")
        path = record_path(page, root)
        if path.relative_to(root).as_posix() in paths and path.is_file():
            record, error = _load_json_dict(path, page)
            if error:
                faults.append(error)
            verdicts = (record or {}).get("verdicts")
            if not isinstance(verdicts, dict):
                continue  # The record check requires verdicts according to the page workflow.
            for step, url in verdicts.items():
                parsed = _parse_github_comment_url(url)
                if not parsed or (
                    int(parsed[3]) not in numbers and int(parsed[3]) != pr.get("number")
                    and not _was_on_main(path, root)  # A page that goes back to an edition of main keeps its proofs.
                ):
                    faults.append(f"{page}: {step} verdict must be on this PR or its page ticket")
    return faults


def _open_items(data: dict[str, Any], label: str, kind: str) -> list[str]:
    from lu_machinery.ci.pr_issue_link import markdown_prose

    comments = data.get("comments", [])
    if not isinstance(comments, list):
        return [f"{label}: missing comment list"]
    faults = []
    for item in [{"body": data.get("body") or ""}, *comments]:
        if not isinstance(item, dict) or not isinstance(item.get("body"), str):
            faults.append(f"{label}: unreadable comment")
            continue
        for box in UNCHECKED_BOX_RE.finditer(item["body"]):
            faults.append(f"{label}: open {kind} condition: [ ] {_clean_space(box[1])}")
        for line in markdown_prose(item["body"]).splitlines():
            match = re.match(r"^\s*(?:\[\s*\]\s*|\|\s*)?MUST\b\s*:?\s*(.*)$", line)
            if match and not re.fullmatch(
                r"(?:none|0|resolved|closed|all resolved)(?:\s*\((?:0 findings?|all resolved)\))?[.!]?",
                match[1].strip(), re.I,
            ):
                faults.append(f"{label}: open MUST: {_clean_space(line)[:160]}")
    return faults


def check_open_conditions(
    *,
    issue_data: dict[str, Any] | None = None,
    pr_data: dict[str, Any] | None = None,
    a1_receipt: dict[str, Any] | None = None,
    label: str = "publication",
) -> list[str]:
    """Refuse publication while any ticket condition, review point or unlistened sound doubt is open."""
    faults: list[str] = []

    if issue_data is not None:
        faults.extend(_open_items(issue_data, label, "ticket"))
    if pr_data is not None:
        faults.extend(_open_items(pr_data, label, "PR"))
        # gh pr view omits threads. Only an explicit empty list proves there were none.
        raw_threads = pr_data.get("reviewThreads", pr_data.get("review_threads"))
        if isinstance(raw_threads, list):
            for thread in raw_threads:
                if not isinstance(thread, dict) or not isinstance(thread.get("isResolved"), bool):
                    faults.append(f"{label}: each PR review thread needs a boolean isResolved")
                elif not thread["isResolved"]:
                    path = thread.get("path") or "review thread"
                    faults.append(f"{label}: unresolved review thread on {path}")
        else:
            faults.append(f"{label}: PR reviewThreads must be a list from GitHub GraphQL")
        raw_reviews = pr_data.get("reviews")
        if isinstance(raw_reviews, list):
            latest_by_author: dict[str, str] = {}
            for idx, review in enumerate(raw_reviews):
                if not isinstance(review, dict):
                    continue
                state = review.get("state")
                if isinstance(state, str) and state in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
                    author = (review.get("author") or {}).get("login") or f"reviewer-{idx}"
                    latest_by_author[str(author)] = state
            for author, state in latest_by_author.items():
                if state == "CHANGES_REQUESTED":
                    faults.append(f"{label}: review by {author} requests changes")
        elif raw_reviews is not None:
            faults.append(f"{label}: PR reviews must be a list")
        raw_comments = pr_data.get("comments")
        cf_verdicts: list[tuple[str | None, str]] = []
        if isinstance(raw_comments, list):
            for comment in raw_comments:
                if not isinstance(comment, dict):
                    continue
                cbody = str(comment.get("body") or "")
                # Ignore advisory/infrastructure bot comments.
                if (
                    "<!-- issue-task-quality:v1 -->" in cbody
                    or "<!-- mq-keeper" in cbody
                    or "<!-- ci-recovery-evidence" in cbody
                ):
                    continue
                parsed_verdict = _parse_review_verdict_comment(cbody)
                if parsed_verdict is not None:
                    cf_verdicts.append(parsed_verdict)
                    continue
                for line in cbody.splitlines():
                    remaining = NEGATED_OPEN_CAVEAT_RE.sub("", line)
                    if OPEN_REVIEW_CAVEAT_RE.search(remaining):
                        snippet = _clean_space(line)[:160]
                        faults.append(f"{label}: open review point in PR comment: {snippet}")
                        break
        elif raw_comments is not None:
            faults.append(f"{label}: PR comments must be a list")
        if cf_verdicts:
            head_oid = str(pr_data.get("headRefOid") or "").strip().lower()
            if head_oid:
                matching = [
                    (sha, verdict)
                    for sha, verdict in cf_verdicts
                    if sha and (head_oid.startswith(sha) or sha.startswith(head_oid))
                ]
                if matching and matching[-1][1] != "APPROVED":
                    faults.append(
                        f"{label}: latest cross-family review verdict for current head is {matching[-1][1]}"
                    )
            elif cf_verdicts[-1][1] != "APPROVED":
                faults.append(
                    f"{label}: latest cross-family review verdict is {cf_verdicts[-1][1]}"
                )

    if a1_receipt is not None:
        faults.extend(validate_a1_sound_section(a1_receipt, label=label, require_new_format=False))

    return faults


def validate_a1_sound_section(
    a1_receipt: Any, *, label: str = "a1", require_new_format: bool = True
) -> list[str]:
    """Validate that an A1 lesson ``receipt.json`` carries the new ``sound`` section from #14577.

    Numeric vowel/distance thresholds live exclusively in ``scripts.a1_course.sound.said_faults``
    (run by CI in ``scripts.a1_course.check``) so they cannot drift. Here we enforce that:
    - when ``require_new_format=True``, every sound entry has the six new fields
      (``word``, ``said``, ``instead``, ``by``, ``away``, ``vowels``) with valid types and non-empty
      ``said`` (an old ``heard``-only receipt does not count);
    - when ``require_new_format=False`` (e.g. ``check-conditions`` replay), legacy ``heard``
      mismatches without ``listened: true`` are still reported.
    """
    faults: list[str] = []
    if not isinstance(a1_receipt, dict):
        return [f"{label}: receipt.json must be a JSON object"]
    sound = a1_receipt.get("sound")
    if not isinstance(sound, dict) or not sound:
        return [f"{label}: receipt.json missing non-empty 'sound' section"]

    legacy_missing: list[str] = []
    empty_said: list[str] = []
    unlistened_doubts: list[str] = []

    for addr, fact in sorted(sound.items()):
        if not isinstance(fact, dict):
            faults.append(f"{label}: receipt.json sound entry {addr!r} must be a JSON object")
            continue
        if fact.get("listened") is True and not named_listener(fact.get("listener")):
            faults.append(f"{label}: {addr} listened requires a named listener")
        has_new = all(k in fact for k in NEW_SOUND_REQUIRED_FIELDS)
        if not has_new:
            if require_new_format:
                legacy_missing.append(addr)
                continue
            if fact.get("listened") is True:
                continue
            expected = " ".join(re.findall(r"[\w']+", _plain_uk(str(fact.get("text", "")))))
            heard = " ".join(re.findall(r"[\w']+", _plain_uk(str(fact.get("heard", "")))))
            if expected and heard != expected:
                unlistened_doubts.append(addr)
            continue

        word = fact.get("word")
        said = fact.get("said")
        instead = fact.get("instead")
        by_val = fact.get("by")
        away_val = fact.get("away")
        vowels_val = fact.get("vowels")
        stress_val = fact.get("stress")
        if not isinstance(word, str) or not word.strip():
            faults.append(f"{label}: sound entry {addr} missing non-empty string 'word'")
            continue
        if not isinstance(said, str):
            faults.append(f"{label}: sound entry {addr} field 'said' must be a string")
            continue
        if not said.strip() and vowels.MISHEARD_SOUND.get(fact.get("sha256", "")) != (vowels.letters(word), ""):
            # Only a row in the course README proves a recording in which the letter model hears nothing.
            empty_said.append(addr)
            continue
        if not isinstance(instead, str):
            faults.append(f"{label}: sound entry {addr} field 'instead' must be a string (never null)")
            continue
        if (
            isinstance(by_val, bool)
            or isinstance(away_val, bool)
            or not isinstance(by_val, (int, float))
            or not isinstance(away_val, (int, float))
        ):
            faults.append(f"{label}: sound entry {addr} fields 'by' and 'away' must be numbers")
            continue
        if not isinstance(vowels_val, list):
            faults.append(f"{label}: sound entry {addr} field 'vowels' must be a list")
            continue
        if not isinstance(stress_val, list):
            faults.append(f"{label}: sound entry {addr} field 'stress' must be a list")
            continue
        listener_meta = " ".join(
            str(fact.get(k) or "") for k in ("listened_by", "listener", "listener_mode")
        ).strip()
        if listener_meta and (
            "transcript" in listener_meta.lower() or AGENT_IDENTITY_RE.search(listener_meta)
        ):
            faults.append(
                f"{label}: sound entry {addr} listener {listener_meta!r} does not count "
                "(a model given only a transcript never counts as a listener)"
            )

    if legacy_missing:
        sample = ", ".join(legacy_missing[:5])
        more = f" (+{len(legacy_missing) - 5} more)" if len(legacy_missing) > 5 else ""
        faults.append(
            f"{label}: receipt.json sound section lacks the new sound-check fields "
            f"({', '.join(NEW_SOUND_REQUIRED_FIELDS)}) on {len(legacy_missing)} recording(s) "
            f"({sample}{more}); old receipt does not count"
        )
    if empty_said:
        sample = ", ".join(empty_said[:5])
        more = f" (+{len(empty_said) - 5} more)" if len(empty_said) > 5 else ""
        faults.append(
            f"{label}: {len(empty_said)} recording(s) have empty 'said' in receipt.json "
            f"({sample}{more})"
        )
    if unlistened_doubts:
        sample = ", ".join(unlistened_doubts[:5])
        more = f" (+{len(unlistened_doubts) - 5} more)" if len(unlistened_doubts) > 5 else ""
        faults.append(
            f"{label}: {len(unlistened_doubts)} recording(s) still have unlistened sound doubts "
            f"in receipt.json ({sample}{more})"
        )
    return faults


def _is_entrance_page(page: str) -> bool:
    """Return True for a top-level or two-segment track entrance page (e.g. a1/index), not a nested lesson."""
    return page == "index" or (page.endswith("/index") and page.count("/") == 1)


def _a1_unit_for_lesson(lesson_number: int, root: Path) -> str | None:
    for row in _read_tsv(root / A1_COURSE_DIR_REL / "lessons.tsv"):
        if row.get("lesson") == str(lesson_number):
            unit_raw = row.get("unit", "").strip()
            if unit_raw.isdigit():
                return f"{int(unit_raw):02d}"
    return None


def _resolve_step_proof_path(
    path_template: str, page: str, root: Path
) -> tuple[str | None, str | None]:
    """Resolve ``{slug}`` and ``{unit}`` placeholders in a workflow file proof path."""
    slug = page.split("/", 1)[1] if "/" in page else page
    resolved = path_template.replace("{slug}", slug)
    if "{unit}" in resolved:
        match = re.fullmatch(r"a1/lesson-(\d+)", page)
        unit = _a1_unit_for_lesson(int(match.group(1)), root) if match else None
        if unit is None:
            return None, f"cannot determine unit for {page} from plans/a1-course/lessons.tsv"
        resolved = resolved.replace("{unit}", unit)
    if "{" in resolved or "}" in resolved:
        return None, f"unresolved placeholder in proof path {resolved!r}"
    try:
        candidate = (root / resolved).resolve()
        resolved_root = root.resolve()
    except OSError as exc:
        return None, f"cannot resolve proof path {resolved!r} ({exc})"
    if not candidate.is_relative_to(resolved_root):
        return None, f"proof path {resolved!r} escapes repository root"
    return resolved, None


def _repeated_after_repair(
    steps: list[Any], step_id: str, dep: str, times: dict[str, dt.datetime]
) -> bool:
    """A text repair repeats earlier checks. The first reading keeps its time if another step needs both."""
    return any(
        repair != dep and repair in times and times[step_id] < times[repair] <= times[dep]
        for later in steps
        if isinstance(later, dict) and later.get("id") != step_id
        and isinstance(later.get("needs"), list) and dep in later["needs"]
        for repair in later["needs"]
    )


def _changed_after_reading(record: dict[str, Any]) -> bool:
    """The reader's own answers prove a repair: an earlier one was given for another text than the last."""
    try:
        answers = _read_answers(str(record.get("response") or ""))
    except ValueError:
        return False
    read = [normalize_fingerprint(answer.get("fingerprint")) for answer in answers]
    return any(fingerprint not in (None, read[-1]) for fingerprint in read)


def _nothing_repaired(page: str, record: dict[str, Any]) -> bool:
    """The reader's own answers for an A1 lesson prove it: all are for the recorded text and none holds a MUST."""
    if re.fullmatch(r"a1/lesson-\d+", page) is None:
        return False
    try:
        answers = _read_answers(str(record.get("response") or ""))
    except ValueError:
        return False
    current = normalize_fingerprint(record.get("fingerprint"))
    return (
        current is not None and bool(answers) and not record.get("must") and "before_fingerprint" not in record
        and all(normalize_fingerprint(a.get("fingerprint")) == current and a.get("must") == [] for a in answers)
    )


def _approval_still_counts(
    page: str, owner: dict[str, Any] | None, record: dict[str, Any] | None, *, root: Path, base_ref: str | None
) -> bool:
    """The base already holds this approval, for this text and these recordings.

    Then a repeated final reading does not void it. The approval comment names no recordings, and ``record-owner``
    copies the current digest. So only the record that the base accepted shows which recordings were approved.
    """
    match = re.fullmatch(r"a1/lesson-(\d+)", page)
    if base_ref is None or match is None or not owner or not record:
        return False
    approved = normalize_fingerprint(owner.get("fingerprint"))
    if approved is None or approved != normalize_fingerprint(record.get("fingerprint")):
        return False
    accepted, _ = _git_json_at_ref(root, base_ref, owner_read_path(page, root).relative_to(root).as_posix())
    if accepted is None or any(
        accepted.get(key) != owner.get(key) for key in ("source", "recorded_at", "fingerprint", "sound_sha256")
    ):
        return False
    rel = (A1_COURSE_DIR_REL / "lessons" / f"lesson-{match.group(1)}" / "receipt.json").as_posix()
    base, _ = _git_json_at_ref(root, base_ref, rel)
    sound = sound_section_sha256(base or {})
    return sound is not None and sound == _a1_sound_sha_for_page(page, root) == normalize_fingerprint(owner.get("sound_sha256"))


def _announced_day(story: dict[str, Any] | None) -> str | None:
    """The UTC day of the announcement, in every spelling the site accepts (offsets, fractions of a second)."""
    news = story.get("whats_new") if story else None
    raw = news.get("published") if isinstance(news, dict) else None
    try:
        since = dt.datetime.fromisoformat(raw) if isinstance(raw, str) else None
        return since.astimezone(dt.UTC).date().isoformat() if since and since.tzinfo else None
    except (ValueError, OverflowError):
        return None


def _text_changed_at(src: Path, root: Path, base_ref: str) -> dt.datetime:
    """When the learner text on the base last changed. A switch or a new picture size is no change of text."""
    rel = src.relative_to(root).as_posix()
    log = subprocess.run(
        ["git", "log", "--format=%H %cI", base_ref, "--", rel],
        cwd=root, capture_output=True, text=True, timeout=60, check=True,
    )
    changed: dt.datetime | None = None
    current: list[str] = []
    for commit, stamp in (line.split() for line in log.stdout.split("\n") if line):
        story, err = _git_json_at_ref(root, commit, rel)
        if err is not None:
            raise ValueError(err)
        lines: list[str] = []
        _walk_story_json(story, "", lines)
        if changed is not None and (story is None or lines != current):
            break
        current, changed = lines, dt.datetime.fromisoformat(stamp)
    if changed is None:
        raise ValueError(f"no history of {rel} on {base_ref}")
    return changed


def _check_publication_review(
    page: str, review: dict[str, Any], url: str, *, root: Path, base_ref: str, pull_request: int | None
) -> list[str]:
    """A hidden page goes public on a final review of this publication, not on the one from before it was hidden."""
    label = f"{page}: final_read verdict"
    if pull_request is None:
        return [f"{label} must name the pull request that makes the page public; give its number with --pull-request"]
    faults = []
    parsed = _parse_github_comment_url(url)
    posted_there = parsed is not None and int(parsed[3]) == pull_request
    if not posted_there and not re.search(rf"(?<![\w/])#{pull_request}\b", str(review.get("body") or "")):
        faults.append(f"{label} must stand on pull request #{pull_request} or name it, since that makes the page public")
    src = story_source_path(page, root)
    try:
        base, err = _git_json_at_ref(root, base_ref, src.relative_to(root).as_posix())
        if err is not None:
            raise ValueError(err)
        # Text that is new on this branch needs no date: the verdict already names its fingerprint.
        changed = _text_changed_at(src, root, base_ref) if base is not None else None
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return [*faults, f"{label}: cannot find the last change of the text ({exc})"]
    created = parse_utc_timestamp(review.get("created_at"))
    if changed is not None and (created is None or created <= changed):
        faults.append(f"{label} is older than the last change of the text ({changed.astimezone(dt.UTC):%Y-%m-%dT%H:%M:%SZ})")
    return faults


def new_life(page: str, root: Path) -> bool:
    """The coordinator selects a collection before writing. Older packs have no marker."""
    if not page.startswith("bio/") or page == "bio/index":
        return False
    path, err = _resolve_step_proof_path("plans/bio-drafts/{slug}-sources/sources.md", page, root)
    if not path or err:
        raise ValueError(f"{page}: invalid source collection path")
    try:
        with (root / path).open(encoding="utf-8") as source:
            first = source.readline().strip()
    except FileNotFoundError:
        return False
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"{page}: cannot read the collection in sources.md") from exc
    if first.startswith("<!-- life:") and first != "<!-- life: 2 -->":
        raise ValueError(f"{page}: unknown life workflow in sources.md")
    return first == "<!-- life: 2 -->"


def legacy_life_steps() -> list[dict[str, Any]]:
    """Frozen requirements of 26 December. Keep existing receipts and their archive paths readable."""
    folder = "plans/bio-drafts/{slug}"
    reading = "plans/teacher-reads/bio/{slug}.json"
    prior = [
        ("sources", "file", folder + "-sources/sources.md"),
        ("scenes", "file", folder + "/scenes.md"),
        ("draft", "file", folder + "/draft.md"),
        ("fact_check", "file", folder + "/fact-check.md"),
        ("edit", "file", folder + "/changes.md"),
        ("additions", "file", folder + "/additions.md"),
        ("hidden_page", "file", "site/src/data/bio/entries/{slug}/entry.json"),
        ("language_check", "language_check", "site/src/data/language-checks/bio/{slug}.json"),
        ("source_check", "source_check", "site/src/data/source-checks/bio/{slug}.json"),
        ("teacher_read", "teacher_read", reading),
        ("teacher_repairs", "teacher_read", reading),
        ("teacher_reread", "teacher_read", reading),
        ("final_read", "github_verdict", None),
        ("publish", "json_field", "site/src/data/bio/entries/{slug}/entry.json"),
        ("version", "file", "site/page-versions/bio/{slug}/index.json"),
        ("live_check", "live_check", "plans/teacher-reads/live-checks/bio/{slug}.json"),
    ]
    extra = {"teacher_reread": ["source_check"], "live_check": ["publish"]}
    repeat = {"source_check": ["language_check"], "teacher_repairs": ["language_check", "source_check"]}
    options: dict[str, dict[str, Any]] = {
        "source_check": {"min_checkers": 2, "one_checker_until": "2026-12-24T16:00:00Z"},
        "teacher_repairs": {"require_settled": True},
        "teacher_reread": {"require_exact_fingerprint": True},
        "final_read": {"profile": "ukrainian"},
        "publish": {"field": "published", "equals": True},
        "live_check": {"required_fields": ["page", "url", "checked_at", "fingerprint"]},
    }
    return [
        {
            "id": sid,
            "required_for_publish": sid not in ("version", "live_check"),
            "required_since": "2026-12-26",
            "redo": {"invalidates": repeat.get(sid, []) + [later[0] for later in prior[i + 1:]]},
            "needs": extra.get(sid, []) + ([prior[i - 1][0]] if i else []),
            "proof": {"kind": kind, **({"path": path} if path else {}), **options.get(sid, {})},
        }
        for i, (sid, kind, path) in enumerate(prior)
    ]


def _life_workflow(page: str, root: Path, workflow: dict[str, Any]) -> dict[str, Any]:
    if page.startswith("bio/") and workflow.get("version") == 2 and not new_life(page, root):
        return {**workflow, "version": 1, "steps": legacy_life_steps()}
    return workflow


def _life_checks(page: str, root: Path, workflow: dict[str, Any], *, goes_public: bool) -> list[str]:
    """Use the site's sentence IDs, context and company rules, including the full list beyond its 20-line preview."""
    from scripts.story_checks.page import read_page

    steps = _workflow_step_map(workflow)
    faults = []
    records = {}
    for sid in ("rework", "language_check", "source_check"):
        proof = steps.get(sid, {}).get("proof")
        template = proof.get("path") if isinstance(proof, dict) else None
        if not isinstance(template, str):
            return [f"{page}: the workflow needs a proof path for {sid}"]
        path, err = _resolve_step_proof_path(template, page, root)
        if err or not path:
            return [f"{page}: invalid proof path for {sid}"]
        if sid == "rework":
            try:
                notes = (root / path).read_text(encoding="utf-8")
            except (OSError, ValueError):
                faults.append(f"{page}: cannot read the letter and rework in {path}")
                continue
            letter, _, rework = notes.partition("\n## Rework\n")
            if not letter.startswith("## Gemini Neon\n") or not letter.split("\n", 1)[1].strip() or not rework.strip():
                faults.append(f"{page}: include Gemini Neon's letter and the writer's rework in {path}")
            continue
        record, err = _load_json_dict(root / path, f"{page}: {sid}")
        if err or not record:
            faults.append(f"{page}: missing or unreadable {sid} record at {path}")
        else:
            records[sid] = record
    if "language_check" in records and records["language_check"].get("sha256") != read_page(page, root).digest():
        faults.append(f"{page}: the word check does not cover the current text")
    if "source_check" not in records:
        return faults
    compare = """
        import {readFileSync} from 'node:fs';
        import {problems, uncompared} from './site/scripts/source-check.mjs';
        const [name, story, record, links, first] = JSON.parse(readFileSync(0, 'utf8'));
        const faults = problems(name, story, record, links);
        if (first && record.checks.length > 2) {
            const [original, , repeat] = record.checks;
            const seen = new Set(original.ids.split(' '));
            if (record.checks.length > 3 || repeat.ids.split(' ').some(id => seen.has(id)))
                faults.push(name + ': after two full comparisons, check only changed passages once');
        }
        for (const {id, place, text} of uncompared(story, record, links).slice(20))
            faults.push('[' + id + '] ' + place + ': ' + text);
        console.log(JSON.stringify(faults));
    """
    try:
        story = json.loads(story_source_path(page, root).read_bytes())
        receipt = root / f"plans/link-repairs/{page}.json"
        links = [json.loads(receipt.read_bytes())] if receipt.exists() else []
        result = subprocess.run(
            ["node", "--input-type=module", "-e", compare], cwd=ROOT, timeout=30, check=True,
            input=json.dumps([page, story, records["source_check"], links, goes_public]), capture_output=True, text=True,
        )
        faults.extend(json.loads(result.stdout))
    except (OSError, ValueError, subprocess.SubprocessError):
        faults.append(f"{page}: cannot compare the current sentences with the source record")
    return faults


def _due_workflow(
    page: str, workflow: dict[str, Any], *, root: Path, base_ref: str | None, now: dt.datetime
) -> tuple[dict[str, Any] | None, str | None]:
    """Keep the steps that were in force when this life or history lesson became public.

    The base decides, so a change cannot date its own page back. A page that is not public there
    owes every step in force today. Without a base or a publication time, every step counts.
    The page may not carry an older date itself: the next change and the source test trust it.
    """
    steps = workflow.get("steps")
    chosen = page.startswith("bio/") and workflow.get("version") == 2
    if not isinstance(steps, list) or (base_ref is None and not chosen):
        return workflow, None
    src = story_source_path(page, root)

    def in_force(step: dict[str, Any], on: str) -> bool:
        start = step.get("required_since")
        return not (isinstance(start, str) and DATE_RE.fullmatch(start) and start > on)

    due = _workflow_step_map(workflow)
    err = None
    if not chosen and base_ref is not None:
        base, err = _git_json_at_ref(root, base_ref, src.relative_to(root).as_posix())
        if err is not None:
            return workflow, err
        public = base is not None and base.get("published") is True
        day = _announced_day(base) if public else now.date().isoformat()
        if day is None:
            return workflow, None
        due = {sid: step for sid, step in due.items() if in_force(step, day)}
    story, _ = _load_json_dict(src, page)
    announced = _announced_day(story)
    if due and not (announced and all(in_force(step, announced) for step in due.values())):
        err = (
            f"{page}: 'whats_new.published' ({announced or 'missing or unreadable'}) is older than the steps "
            "this page owes; give the time it goes public"
        )
    kept = [
        {**step, "needs": [dep for dep in step["needs"] if isinstance(dep, str) and dep in due]}
        if isinstance(step.get("needs"), list) else step
        for step in due.values()
    ]
    return ({**workflow, "steps": kept} if kept else None), err


def validate_step_order(
    workflow_data: dict[str, Any],
    step_timestamps: dict[str, str],
    *,
    page: str,
    needs_owner: bool = True,
    root: Path | None = None,
    text_repaired: bool = False,
    approval_counts: bool = False,
    nothing_repaired: bool = False,
) -> list[str]:
    """Require every applicable publish step (timestamp and file proof) and refuse out-of-order steps.

    ``approval_counts``: the owner reading may be older than the final reading and the sound check.
    ``nothing_repaired``: the first teacher reading raised no MUST on the same page digest, so it counts as
    ``teacher_reread`` (and ``teacher_repairs`` if omitted or equal), and an unchanged-digest ``ukrainian_check``
    need not be repeated after ``teacher_read``. ``final_read`` still strictly follows every earlier step.
    ``text_repaired``: the Ukrainian check may follow the repairs; ``_check_verdicts`` then wants its approval of the
    repaired text. The final reading still follows it.
    """
    faults: list[str] = []
    parsed: dict[str, dt.datetime] = {}
    for sid, raw_ts in sorted(step_timestamps.items()):
        ts = parse_utc_timestamp(raw_ts)
        if ts is None:
            faults.append(
                f"{page}: step {sid!r} has invalid UTC timestamp {raw_ts!r} (expected YYYY-MM-DDTHH:MM:SSZ)"
            )
        else:
            parsed[sid] = ts

    steps = workflow_data.get("steps")
    if not isinstance(steps, list):
        return faults
    # When the first teacher reading raised no MUST and the page digest is unchanged,
    # that reading satisfies teacher_reread (and teacher_repairs when omitted).
    effective_parsed = dict(parsed)
    effective_raw = dict(step_timestamps)
    if nothing_repaired and "teacher_read" in parsed:
        for clean_step in ("teacher_repairs", "teacher_reread"):
            if clean_step not in step_timestamps:
                effective_parsed[clean_step] = parsed["teacher_read"]
                effective_raw[clean_step] = step_timestamps["teacher_read"]
    # One replacement word invalidates sound and all later A1 steps, even with
    # identical learner text. The new receipt renews only sound. Compare each
    # downstream proof with it, since the old proofs can still be in order.
    by_id = _workflow_step_map(workflow_data)
    redo = by_id.get("sound", {}).get("redo")
    invalidated = redo.get("invalidates") if isinstance(redo, dict) else None
    for step in steps:
        if not isinstance(step, dict):
            continue
        step_id = step.get("id")
        if not isinstance(step_id, str):
            continue
        is_required = step.get("required_for_publish") is True and not (
            step_id == "owner_read" and not needs_owner
        )
        needs = step.get("needs") or []
        if not isinstance(needs, list):
            continue
        if root is not None and is_required:
            proof = step.get("proof")
            if isinstance(proof, dict) and proof.get("kind") == "file":
                raw_path = proof.get("path")
                if isinstance(raw_path, str) and raw_path.strip():
                    rel_proof, path_err = _resolve_step_proof_path(raw_path.strip(), page, root)
                    if path_err is not None:
                        faults.append(
                            f"{page}: missing file proof for required step '{step_id}': {path_err}"
                        )
                    elif rel_proof is not None:
                        proof_file = root / rel_proof
                        if not proof_file.is_file():
                            faults.append(
                                f"{page}: missing file proof for required step '{step_id}' at {rel_proof}"
                            )
                        else:
                            try:
                                raw_proof = proof_file.read_bytes()
                            except OSError as exc:
                                faults.append(
                                    f"{page}: unreadable file proof for required step '{step_id}' at {rel_proof} ({exc})"
                                )
                            else:
                                if not raw_proof.strip():
                                    faults.append(
                                        f"{page}: empty file proof for required step '{step_id}' at {rel_proof}"
                                    )
        if step_id not in effective_parsed:
            if step_id not in step_timestamps and is_required:
                if step_id == "teacher_read" and "sound" in needs:
                    faults.append(
                        f"{page}: missing required step 'teacher_read' "
                        "(needs a UTC timestamp to prove it followed 'sound')"
                    )
                else:
                    faults.append(
                        f"{page}: missing required step '{step_id}' (no recorded UTC timestamp)"
                    )
            continue
        if not needs_owner and "owner_read" in needs:
            # On an ordinary lesson, publish follows the prerequisites of the
            # skipped owner reading (final_read in the A1 workflow).
            prior_steps = by_id.get("owner_read", {}).get("needs")
            if isinstance(prior_steps, list):
                needs = [dep for dep in needs if dep != "owner_read"] + prior_steps
        if isinstance(invalidated, list) and step_id in invalidated and "sound" not in needs:
            needs = [*needs, "sound"]
        if approval_counts and step_id == "publish":
            needs = [*needs, "final_read"]
        if nothing_repaired:
            # The first reading still precedes both, and the final reading follows them and the Ukrainian check.
            still = {
                "teacher_repairs": ("teacher_read",), "teacher_reread": ("teacher_read",),
                "final_read": ("ukrainian_check", "teacher_repairs", "teacher_read"),
            }.get(step_id, ())
            needs = [*needs, *(dep for dep in still if dep in effective_parsed and dep not in needs)]
        elif text_repaired:
            # The check may follow the repairs. So the repairs name the first reading, and the final reading the check.
            earlier = {"teacher_repairs": "teacher_read", "final_read": "ukrainian_check"}.get(step_id)
            if earlier in effective_parsed and earlier not in needs:
                needs = [*needs, earlier]
        if re.fullmatch(r"a1/lesson-\d+", page):
            # The English edit may stand beside the sound run and the first readings, and the automatic checks run again
            # with each build, also after the final reading. ``check_all`` binds the last reading, both verdicts and the
            # sound run to the finished text and files, and CI runs the checks on them. The repairs, the last reading
            # and the last automatic checks still follow the edit.
            after = by_id.get("edit" if step_id in BESIDE_EDIT else "auto_checks", {}).get("needs")
            after = after if isinstance(after, list) else []
            if step_id in BESIDE_SOUND and "sound" in needs and "sound" in effective_parsed:
                needs = [dep for dep in needs if dep != "sound"] + after
            elif step_id == "sound":
                needs = [dep for dep in needs if dep != "auto_checks"] + after
            elif step_id == "publish":
                needs = [*needs, "auto_checks"]
        for dep in needs:
            if not isinstance(dep, str):
                continue
            if text_repaired and dep in effective_parsed and (step_id, dep) == ("teacher_repairs", "ukrainian_check"):
                continue
            if approval_counts and step_id == "owner_read" and dep in ("final_read", "sound") and dep in effective_parsed:
                continue
            if nothing_repaired and dep in effective_parsed and (step_id, dep) in (
                ("ukrainian_check", "teacher_read"),
                ("teacher_repairs", "ukrainian_check"),
                ("teacher_reread", "teacher_repairs"),
            ):
                continue
            if dep not in effective_parsed:
                dep_step = by_id.get(dep, {})
                dep_required = dep_step.get("required_for_publish") is True and not (
                    dep == "owner_read" and not needs_owner
                )
                if not dep_required and dep in (
                    "sound", "teacher_read", "ukrainian_check", "teacher_repairs",
                    "teacher_reread", "final_read", "review_of_record", "owner_read",
                ):
                    faults.append(
                        f"{page}: step {step_id!r} ({effective_raw[step_id]}) cannot count because "
                        f"earlier needed step {dep!r} has no recorded UTC timestamp"
                    )
                continue
            same_allowed = (
                (step_id in WRITING_STEPS and dep in WRITING_STEPS)
                or (
                    nothing_repaired
                    and dep == "teacher_read"
                    and step_id in ("teacher_repairs", "teacher_reread")
                )
            )
            too_early = (
                effective_parsed[step_id] < effective_parsed[dep]
                if same_allowed
                else effective_parsed[step_id] <= effective_parsed[dep]
            )
            if too_early and not (
                text_repaired and _repeated_after_repair(steps, step_id, dep, effective_parsed)
            ):
                relation = "before" if effective_parsed[step_id] < effective_parsed[dep] else "at the same time as"
                faults.append(
                    f"{page}: step {step_id!r} ({effective_raw[step_id]}) was done {relation} earlier "
                    f"needed step {dep!r} ({effective_raw[dep]}) and does not count"
                )
    return faults


@dataclass(frozen=True)
class StepDecision:
    """Whether a page step should run, be skipped on an unchanged digest, or wait for prerequisites."""

    action: str  # "run", "skip", or "wait"
    reason: str
    missing: tuple[str, ...] = ()


def step_decision(
    step_id: str,
    *,
    page: str,
    fingerprint: str,
    sound_sha256: str | None = None,
    completed: Mapping[str, tuple[str | None, str | None]] | None = None,
    teacher_must_count: int | None = None,
    nothing_repaired: bool | None = None,
    workflow: dict[str, Any] | None = None,
    root: Path = ROOT,
) -> StepDecision:
    """Decide whether ``step_id`` must run, already settled for this digest, or was ordered too early.

    Prerequisites come from the page's workflow file (``plans/workflow/{a1,life,history}.json``), plus
    ``review_of_record`` (which requires ``final_read``). Unknown step IDs raise ``ValueError``.
    ``completed`` maps settled step ids to ``(page_fingerprint, sound_sha256)``.
    A changed text fingerprint invalidates text readings and closing steps; a changed sound digest
    invalidates ``sound``, ``final_read``, ``review_of_record``, and ``publish`` on A1 lessons.
    On an A1 lesson, a clean ``teacher_read`` (``nothing_repaired=True`` or ``teacher_must_count == 0``
    when no prior repair occurred) on the same digest counts as ``teacher_reread`` and ``teacher_repairs``.
    """
    if workflow is None:
        wf_path = workflow_path_for_page(page, root)
        wf_data, err = _load_json_dict(wf_path, str(wf_path))
        if err is not None or wf_data is None:
            raise ValueError(err or f"{page}: cannot load workflow file {wf_path}")
        workflow = _life_workflow(page, root, wf_data)
    by_id = _workflow_step_map(workflow)
    if step_id not in by_id and step_id != "review_of_record":
        valid = ", ".join([*by_id, "review_of_record"])
        raise ValueError(f"{page}: unknown workflow step {step_id!r} (valid: {valid})")

    fp = normalize_fingerprint(fingerprint) or fingerprint.strip()
    snd = (normalize_fingerprint(sound_sha256) or sound_sha256.strip()) if isinstance(sound_sha256, str) and sound_sha256.strip() else None
    is_a1 = re.fullmatch(r"a1/lesson-\d+", page) is not None
    done: dict[str, tuple[str | None, str | None]] = {}
    for sid, pair in (completed or {}).items():
        dfp, dsnd = pair
        norm_fp = (normalize_fingerprint(dfp) or dfp.strip()) if isinstance(dfp, str) and dfp.strip() else None
        norm_snd = (normalize_fingerprint(dsnd) or dsnd.strip()) if isinstance(dsnd, str) and dsnd.strip() else None
        done[sid] = (norm_fp, norm_snd)

    sound_bound = {"final_read", "review_of_record", "publish", "owner_read"}

    def _settled(sid: str) -> bool:
        if sid not in done:
            return False
        dfp, dsnd = done[sid]
        if sid == "sound":
            return snd is not None and dsnd == snd
        if is_a1 and sid in sound_bound:
            return dfp == fp and (snd is None or dsnd == snd)
        return dfp == fp

    if _settled(step_id):
        return StepDecision("skip", f"{page}: step {step_id!r} already settled for this digest")

    clean_ok = (nothing_repaired is True) if nothing_repaired is not None else (teacher_must_count == 0)
    clean_first = is_a1 and clean_ok and _settled("teacher_read")
    if clean_first and step_id in ("teacher_repairs", "teacher_reread"):
        return StepDecision(
            "skip",
            f"{page}: first teacher reading had no MUST on the same digest and counts as {step_id!r}",
        )

    missing: list[str] = []
    if step_id == "teacher_repairs":
        if "teacher_read" not in done:
            missing.append("teacher_read")
    elif step_id == "teacher_reread":
        if "teacher_read" not in done or (clean_ok and not _settled("teacher_read")):
            missing.append("teacher_read")
        if not clean_ok and not _settled("teacher_repairs"):
            missing.append("teacher_repairs")
    elif step_id == "final_read":
        raw_needs = by_id[step_id].get("needs")
        wf_needs = [d for d in raw_needs if isinstance(d, str)] if isinstance(raw_needs, list) else []
        if is_a1 and not _settled("sound"):
            missing.append("sound")
        if "ukrainian_check" in by_id and not _settled("ukrainian_check"):
            missing.append("ukrainian_check")
        for dep in wf_needs:
            if dep == "teacher_reread":
                if not (clean_first or _settled("teacher_reread")):
                    if is_a1 and not _settled("teacher_read") and nothing_repaired is not False and teacher_must_count in (None, 0):
                        missing.append("teacher_read")
                    else:
                        missing.append("teacher_reread")
            elif dep not in missing and not _settled(dep):
                missing.append(dep)
    elif step_id == "review_of_record":
        prior = "teacher_read" if page.startswith("bio/") and workflow.get("version") == 2 else "final_read"
        if not _settled(prior):
            missing.append(prior)
    elif is_a1 and step_id in ("sound", "teacher_read", "ukrainian_check"):
        # On A1, sound, teacher_read, and ukrainian_check may run in any order once the built page exists.
        pass
    else:
        raw_needs = by_id[step_id].get("needs")
        wf_needs = [d for d in raw_needs if isinstance(d, str)] if isinstance(raw_needs, list) else []
        for dep in wf_needs:
            if not _settled(dep):
                missing.append(dep)

    if missing:
        return StepDecision(
            "wait",
            f"{page}: step {step_id!r} ordered too early; waiting for {', '.join(missing)}",
            missing=tuple(missing),
        )
    return StepDecision("run", f"{page}: step {step_id!r} needed for current digest")


# ---------------------------------------------------------------- Workflow file checks (Points 1 & 3)


def _validate_workflow_dict(rel_path: str, data: Any) -> tuple[list[str], set[str]]:
    faults: list[str] = []
    if not isinstance(data, dict):
        return [f"{rel_path}: workflow file must be a JSON object"], set()
    if data.get("schema") != "page-workflow.v1":
        faults.append(f"{rel_path}: schema must be 'page-workflow.v1'")
    for key in ("kind", "title", "url_template"):
        if not isinstance(data.get(key), str) or not str(data[key]).strip():
            faults.append(f"{rel_path}: missing non-empty string field '{key}'")
    steps = data.get("steps")
    step_ids: list[str] = []
    seen: set[str] = set()
    if not isinstance(steps, list) or not steps:
        faults.append(f"{rel_path}: 'steps' must be a non-empty list")
    else:
        for idx, step in enumerate(steps, 1):
            if not isinstance(step, dict):
                faults.append(f"{rel_path}: step #{idx} must be an object")
                continue
            sid = step.get("id")
            if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9_]+", sid):
                faults.append(f"{rel_path}: step #{idx} has invalid id {sid!r}")
                continue
            if sid in seen:
                faults.append(f"{rel_path}: duplicate step id {sid!r}")
            seen.add(sid)
            step_ids.append(sid)
            if not isinstance(step.get("title"), str) or not step["title"].strip():
                faults.append(f"{rel_path}: step '{sid}' needs a non-empty title")
            if not isinstance(step.get("proof"), dict) or not step["proof"].get("kind"):
                faults.append(f"{rel_path}: step '{sid}' needs a proof object with 'kind'")
            needs = step.get("needs", [])
            if not isinstance(needs, list) or not all(isinstance(n, str) for n in needs):
                faults.append(f"{rel_path}: step '{sid}' 'needs' must be a list of step ids")
            else:
                for dep in needs:
                    if dep not in seen or dep == sid:
                        faults.append(f"{rel_path}: step '{sid}' depends on unknown or later step {dep!r}")
        for step in steps:
            if not isinstance(step, dict):
                continue
            step_sid = step.get("id")
            if not isinstance(step_sid, str) or "redo" not in step:
                continue
            redo = step["redo"]
            if not isinstance(redo, dict):
                faults.append(f"{rel_path}: step '{step_sid}' 'redo' must be an object")
                continue
            role = redo.get("role")
            if not isinstance(role, str) or not role.strip():
                faults.append(f"{rel_path}: step '{step_sid}' 'redo.role' must be a non-empty string")
            invs = redo.get("invalidates")
            if not isinstance(invs, list) or not all(isinstance(x, str) for x in invs):
                faults.append(f"{rel_path}: step '{step_sid}' 'redo.invalidates' must be a list of step ids")
            else:
                for inv in invs:
                    if inv not in seen or inv == step_sid:
                        faults.append(
                            f"{rel_path}: step '{step_sid}' 'redo.invalidates' references invalid or self step {inv!r}"
                        )
    return faults, set(step_ids)


def _git_json_at_ref(root: Path, base_ref: str, rel_posix: str) -> tuple[dict[str, Any] | None, str | None]:
    listed = subprocess.run(
        ["git", "ls-tree", "--name-only", base_ref, "--", rel_posix],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if listed.returncode != 0:
        return None, f"{rel_posix}: cannot inspect {base_ref} ({listed.stderr.strip() or 'git error'})"
    if not listed.stdout.strip():
        return None, None
    shown = subprocess.run(
        ["git", "show", f"{base_ref}:{rel_posix}"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if shown.returncode != 0:
        return None, f"{rel_posix}: cannot read {base_ref}:{rel_posix} ({shown.stderr.strip()})"
    try:
        parsed = json.loads(shown.stdout)
    except ValueError as exc:
        return None, f"{rel_posix}: invalid JSON on {base_ref} ({exc})"
    if not isinstance(parsed, dict):
        return None, f"{rel_posix}: expected JSON object on {base_ref}"
    return parsed, None


def _git_text_at_ref(root: Path, base_ref: str, rel_posix: str) -> tuple[str | None, str | None]:
    listed = subprocess.run(
        ["git", "ls-tree", "--name-only", base_ref, "--", rel_posix],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if listed.returncode != 0:
        return None, f"{rel_posix}: cannot inspect {base_ref} ({listed.stderr.strip() or 'git error'})"
    if not listed.stdout.strip():
        return None, None
    shown = subprocess.run(
        ["git", "show", f"{base_ref}:{rel_posix}"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if shown.returncode != 0:
        return None, f"{rel_posix}: cannot read {base_ref}:{rel_posix} ({shown.stderr.strip()})"
    return shown.stdout, None


def _git_list_dir_at_ref(root: Path, base_ref: str, dir_posix: str) -> tuple[list[str], str | None]:
    listed = subprocess.run(
        ["git", "ls-tree", "--name-only", base_ref, "--", f"{dir_posix.rstrip('/')}/"],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if listed.returncode != 0:
        return [], f"{dir_posix}: cannot inspect {base_ref} ({listed.stderr.strip() or 'git error'})"
    return [line.strip() for line in listed.stdout.split("\n") if line.strip().endswith(".json")], None


def _owner_identities_from_workflow(wf_data: dict[str, Any] | None) -> frozenset[str]:
    if not isinstance(wf_data, dict):
        return DEFAULT_OWNER_IDENTITIES
    steps = wf_data.get("steps")
    if not isinstance(steps, list):
        return DEFAULT_OWNER_IDENTITIES
    for step in steps:
        if isinstance(step, dict) and step.get("id") == "owner_read":
            proof = step.get("proof")
            if isinstance(proof, dict) and isinstance(proof.get("allowed_identities"), list):
                cleaned = {
                    str(x).strip().lower()
                    for x in proof["allowed_identities"]
                    if isinstance(x, str) and x.strip()
                }
                if cleaned:
                    return frozenset(cleaned)
    return DEFAULT_OWNER_IDENTITIES


def _workflow_step_map(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    steps = data.get("steps")
    if not isinstance(steps, list):
        return {}
    return {
        s["id"]: s
        for s in steps
        if isinstance(s, dict) and isinstance(s.get("id"), str)
    }


def _allowed_github_logins_from_workflow(wf_data: dict[str, Any] | None) -> frozenset[str]:
    if not isinstance(wf_data, dict):
        return DEFAULT_OWNER_GITHUB_LOGINS
    steps = wf_data.get("steps")
    if not isinstance(steps, list):
        return DEFAULT_OWNER_GITHUB_LOGINS
    for step in steps:
        if isinstance(step, dict) and step.get("id") == "owner_read":
            proof = step.get("proof")
            if isinstance(proof, dict) and isinstance(proof.get("allowed_github_logins"), list):
                cleaned = {
                    str(x).strip().lower()
                    for x in proof["allowed_github_logins"]
                    if isinstance(x, str) and x.strip() and not AGENT_IDENTITY_RE.search(x)
                }
                if cleaned:
                    return frozenset(cleaned)
    return DEFAULT_OWNER_GITHUB_LOGINS


def _parse_github_comment_url(raw: Any) -> tuple[str, str, str, str, str, str] | None:
    """Parse one full repository GitHub comment URL (issues/pull #issuecomment-N or pull #discussion_rN)."""
    if not isinstance(raw, str):
        return None
    match = GITHUB_COMMENT_URL_RE.fullmatch(raw.strip())
    if not match:
        return None
    owner, repo, kind, number, ic_kind, dr_kind, comment_id = match.groups()
    frag_kind = ic_kind or dr_kind
    if kind == "issues" and frag_kind == "discussion_r":
        return None
    if (owner.lower(), repo.lower()) != EXPECTED_GITHUB_REPO:
        return None
    return owner, repo, kind, number, frag_kind, comment_id


def fetch_github_comment(url: str, *, timeout: int = 20) -> dict[str, Any]:
    """Fetch one GitHub issue or PR review comment by full URL and verify it belongs to the linked thread."""
    parsed = _parse_github_comment_url(url)
    if parsed is None:
        raise ValueError(f"Not a full repository GitHub comment URL: {url!r}")
    owner, repo, kind, number, frag_kind, comment_id = parsed
    endpoint = (
        f"https://api.github.com/repos/{owner}/{repo}/issues/comments/{comment_id}"
        if frag_kind == "issuecomment"
        else f"https://api.github.com/repos/{owner}/{repo}/pulls/comments/{comment_id}"
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "learn-ukrainian-teacher-read",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if token.strip():
        headers["Authorization"] = f"Bearer {token.strip()}"
    req = urllib.request.Request(endpoint, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise RuntimeError(f"failed to fetch GitHub comment {url}: {exc}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError(f"unexpected GitHub API response for {url}")
    thread_url = str(payload.get("issue_url") or payload.get("pull_request_url") or payload.get("html_url") or "")
    if not re.search(rf"/(?:issues|pulls|pull)/{re.escape(number)}(?:$|[#/])", thread_url):
        raise RuntimeError(f"GitHub comment {comment_id} does not belong to {kind}/{number}")
    author = (payload.get("user") or {}).get("login")
    return {
        "author": str(author or ""),
        "body": str(payload.get("body") or ""),
        "html_url": str(payload.get("html_url") or url),
        "created_at": str(payload.get("created_at") or ""),
        "performed_via_github_app": bool(payload.get("performed_via_github_app")),
    }


# The verdict is the start of the comment: a title of one fixed form, then these lines with nothing between them. Nothing
# else is read as a verdict, so a quoted text cannot count. One comment may name several pages, each with its text.
VERDICT_TITLES = {"ukrainian_check": "Ukrainian check", "final_read": "final reading"}
VERDICT_HEAD_RE = re.compile(
    r"\A(?P<model>(?:gpt|gemini|claude)-[A-Za-z0-9.-]+) in [A-Z][A-Za-z]*(?: [A-Z][A-Za-z]*)?, (?P<title>Ukrainian check|final reading)\n"
    r"Step: (?P<step>\S+)[ \t]*\n"
    r"(?P<texts>(?:Page: \S+[ \t]*\nFingerprint: \S+[ \t]*\n)+)"
    r"(?:Sound run: (?P<sound>[^\n]*\S)[ \t]*\n)?"
    r"VERDICT: (?P<verdict>\S+)[ \t]*(?:\n|\Z)"
)


def _check_verdicts(
    page: str,
    record: dict[str, Any],
    workflow: dict[str, Any],
    fetch: Callable[[str], dict[str, Any]] | None,
    publication: Callable[[dict[str, Any], str], list[str]] | None = None,
) -> list[str]:
    """A verdict must attest to this step on this page at the recorded GitHub time.

    ``publication`` adds what the final review owes when a change makes the page public.
    """
    faults = []
    links = record.get("verdicts")
    times = record.get("step_timestamps")
    seen = set()
    for step, spec in _workflow_step_map(workflow).items():
        if step not in ("ukrainian_check", "final_read") or not spec.get("required_for_publish"):
            continue
        label = f"{page}: {step} verdict"
        url = links.get(step) if isinstance(links, dict) else None
        parsed = _parse_github_comment_url(url)
        if not isinstance(url, str) or parsed is None:
            faults.append(f"{label} needs a full GitHub comment URL")
            continue
        if parsed[4:] in seen:
            faults.append(f"{label} needs its own verdict comment")
        seen.add(parsed[4:])
        if fetch is None:
            continue
        try:
            comment = fetch(url)
        except Exception as exc:  # noqa: BLE001
            faults.append(f"{label} could not be verified ({exc})")
            continue
        body = str(comment.get("body") or "") if isinstance(comment, dict) else ""
        stamp = parse_utc_timestamp(comment.get("created_at")) if isinstance(comment, dict) else None
        if not stamp or not isinstance(times, dict) or stamp != parse_utc_timestamp(times.get(step)):
            faults.append(f"{label} creation time does not match the recorded step")
        body = body.replace("\r\n", "\n")
        authors = re.findall(r"(?im)^(?:Authored by|Reviewer model):?[ \t]+(\S+)", body)
        if any(not _actor_matches(author, str(record.get("reviewer") or "")) for author in authors):
            faults.append(
                f"{label} names {', '.join(authors)}, not only the recorded reviewer. Link the comment that holds "
                "the reviewer's own answer word for word"
            )
        head = VERDICT_HEAD_RE.match(body)
        if head is None:
            faults.append(
                f"{label} must start with “<model> in <harness>, <Ukrainian check or final reading>” and, line by line, “Step: …”, “Page: …”, “Fingerprint: …”, for a final "
                "reading of an A1 lesson “Sound run: …”, and “VERDICT: …”, with nothing before or between them"
            )
        if head:
            from lu_machinery.review.model_catalog import load_model_catalog

            model = re.sub(r"-(?:low|medium|high|xhigh|max)$", "", head["model"])  # the exact ID; the effort may follow it
            if model not in load_model_catalog()["models"]:
                faults.append(f"{label} is by {head['model']}, which is not in the catalogue of models")
            elif step == "final_read" and model != record.get("reviewer"):
                faults.append(f"{label} is by {head['model']}, not by the recorded reviewer {record.get('reviewer')!r}")
            elif step == "ukrainian_check" and _actor_matches(model, str(record.get("writer") or "")):
                # The record names no model for this step, so any model may do it, except the writer in every version.
                faults.append(f"{label} is by {head['model']}, who wrote the page")
        run = record.get("sound_check_run")
        if head and step == "final_read" and isinstance(run, dict) and head["sound"] != f"{run.get('run_id')} {record.get('sound_sha256')}":
            faults.append(f"{label} must confirm the main-server sound run and sound digest")
        fingerprints = [str(record.get("fingerprint"))]
        must = record.get("must")
        repaired_at = parse_utc_timestamp(times.get("teacher_repairs")) if isinstance(times, dict) else None
        # Only a check that surely came before the repairs may approve the old text, see validate_step_order.
        if step == "ukrainian_check" and isinstance(must, list) and any(
            isinstance(item, dict) and item.get("status") == "repaired" for item in must
        ) and normalize_fingerprint(record.get("before_fingerprint")) and stamp and repaired_at and stamp < repaired_at:
            fingerprints.append(record["before_fingerprint"])
        if head:
            texts = re.findall(r"Page: (\S+)[ \t]*\nFingerprint: (\S+)", head["texts"])
            approved = [text for named, text in texts if named == page]
            if head["step"] != step or head["title"] != VERDICT_TITLES[step] or head["verdict"] != "APPROVED" or len(approved) != 1 or approved[0] not in fingerprints:
                faults.append(f"{label} must approve this step, page and fingerprint")
        if step == "final_read" and publication is not None and isinstance(comment, dict):
            faults.extend(publication(comment, url))
    return faults


def _verify_github_comment_proof(
    url: str,
    *,
    required_exact: list[str],
    required_ci: list[str],
    allowed_logins: frozenset[str],
    label: str,
    comment_fetcher: Callable[[str], dict[str, Any]] | None = None,
    after: dt.datetime | None = None,
    after_step: str = "the final review",
) -> list[str]:
    """Open the GitHub comment and check its owner, creation time and explicit approval.

    Limitation: while automated workers share the owner's GitHub login, this gate rejects
    GitHub App comments, agent-attributed comment bodies, and comments lacking an explicit
    non-negated owner approval containing all required tokens; login
    separation requires workers to post from a separate non-owner account.
    """
    fetcher = comment_fetcher if comment_fetcher is not None else fetch_github_comment
    try:
        comment = fetcher(url)
    except Exception as exc:  # noqa: BLE001
        return [f"{label}: could not verify GitHub comment ({exc})"]
    if not isinstance(comment, dict):
        return [f"{label}: GitHub comment lookup returned non-object response"]
    author = str(comment.get("author") or "").strip()
    body = str(comment.get("body") or "")
    faults: list[str] = []
    if not author or author.lower() not in allowed_logins or AGENT_IDENTITY_RE.search(author):
        faults.append(
            f"{label}: GitHub comment author {author!r} is not an allowlisted owner "
            f"({', '.join(sorted(allowed_logins))})"
        )
    if comment.get("performed_via_github_app"):
        faults.append(f"{label}: GitHub comment was posted via a GitHub App, not directly by the owner")
    if AGENT_COMMENT_BODY_RE.search(body):
        faults.append(
            f"{label}: GitHub comment body carries agent/automation attribution and cannot satisfy owner approval"
        )
    for token in required_exact:
        if token and token not in body:
            faults.append(
                f"{label}: linked GitHub comment does not contain required token {token!r} (fingerprint/page mismatch)"
            )
    body_low = body.lower()
    for token in required_ci:
        if token and token.lower() not in body_low:
            faults.append(
                f"{label}: linked GitHub comment does not mention {token!r}"
            )
    if after is not None:
        created = parse_utc_timestamp(comment.get("created_at"))
        if created is None or created <= after:
            faults.append(f"{label}: owner approval must be posted after {after_step}")
    prose = _clean_space(body).replace("’", "'")
    if required_exact:
        # Match the entire decision so a relay or a condition cannot follow it.
        for token in required_exact:
            prose = prose.replace(token, " ")
        words = _clean_space(re.sub(r"[:.,!*`_–—-]+", " ", prose))
        approved = bool(re.fullmatch(
            r"(?:Approved|OK to publish)"
            r"(?: (?:no changes needed|OK to publish|looks (?:good|great)|thanks|thank you|well done))*",
            words, re.I,
        ))
    else:
        # Workflow decisions also explain which rule changes.
        approved = bool(OWNER_APPROVAL_CUE_RE.match(prose)) and not OWNER_APPROVAL_NEGATION_RE.search(prose)
    if not approved:
        needed = ", ".join(t for t in [*required_exact, *required_ci] if t)
        faults.append(
            f"{label}: linked GitHub comment lacks an explicit non-negated owner approval"
            + (f" naming {needed}" if needed else "")
        )
    return faults


def _validate_concrete_proof(proof: Any) -> str | None:
    """Return None if ``proof`` is a concrete explanation or reference, else an error reason."""
    if not isinstance(proof, str) or not proof.strip():
        return "missing non-empty proof"
    cleaned = _clean_space(proof)
    norm = re.sub(r"[.!?,;:]+$", "", cleaned.lower()).strip()
    if norm in VACUOUS_PROOFS or VACUOUS_PROOF_PHRASE_RE.fullmatch(norm):
        return f"vacuous placeholder proof {cleaned!r} is refused"
    if CONCRETE_REF_RE.search(cleaned):
        return None
    if len(cleaned) < MIN_PROOF_LEN or len(cleaned.split()) < 2:
        return f"proof {cleaned!r} is too short; cite a source, file:line, commit, or concrete reason (min {MIN_PROOF_LEN} chars, 2 words)"
    return None


def _normalize_actor(raw: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", raw.strip().lower()).strip("-")
    cleaned = re.sub(r"-(?:low|medium|high|xhigh|max)(?:-[a-z])?$", "", cleaned)
    if "neon" in cleaned:
        return "gemini-4-neon"
    if "hydrogen" in cleaned:
        return "gemini-4-hydrogen"
    if "opus" in cleaned:
        return "claude-opus"
    if "sonnet" in cleaned:
        return "claude-sonnet"
    if "haiku" in cleaned:
        return "claude-haiku"
    if "astra" in cleaned:
        return "gpt-6-astra"
    if re.search(r"(?:^|-)sol(?:$|-)", cleaned):
        return "gpt-6-sol"
    if "luna" in cleaned:
        return "gpt-6-luna"
    return cleaned


def _actor_matches(left: str, right: str) -> bool:
    a, b = left.strip().lower(), right.strip().lower()
    if not a or not b:
        return False
    if a == b:
        return True
    na, nb = _normalize_actor(a), _normalize_actor(b)
    return bool(na and nb and na == nb)


def _extract_edit_notes_roles(notes_text: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for m in EDIT_NOTES_ROLE_RE.finditer(notes_text):
        role = m.group(1).strip().lower()
        actor = _clean_space(m.group(2))
        if actor:
            found.append((role, actor))
    return found


def _check_stand_in_teacher(page: str, record: dict[str, Any], root: Path) -> list[str]:
    """STAND_IN_TEACHER_MODEL may read only when the page's own change notes prove the recorded roles."""
    if record.get("model") != STAND_IN_TEACHER_MODEL:
        return []
    kind, slug = page.split("/", 1)
    folder = {"a1": A1_COURSE_DIR_REL / "lessons", "bio": Path("plans/bio-drafts"),
              "hist": Path("plans/history-drafts")}.get(kind)
    if folder is None:
        return [f"{page}: only a lesson, life or history page can have {STAND_IN_TEACHER_MODEL!r} as teacher"]
    notes = folder / slug / ("edit-notes.md" if kind == "a1" else "changes.md")
    try:
        named = _extract_edit_notes_roles((root / notes).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return [f"{page}: cannot read {notes.as_posix()}, which must name the writer and the editor"]
    from lu_machinery.review.model_catalog import canonical_model_id

    faults = []
    for role in ("writer", "editor"):
        actors = [actor for note_role, actor in named if note_role == role]
        recorded = str(record.get(role) or "")
        # Exact catalogue IDs: _actor_matches would take one version of a model for another.
        if not recorded or {canonical_model_id(actor) for actor in actors} != {recorded}:
            faults.append(
                f"{page}: {notes.as_posix()} needs a line '{role.capitalize()}: {recorded or '<model>'}' "
                f"and no other {role}, got {actors}"
            )
    return faults


def _a1_sound_run_for_page(page: str, root: Path) -> dict[str, str] | None:
    m = re.fullmatch(r"a1/lesson-(\d+)", page)
    if not m:
        return None
    receipt_file = root / A1_COURSE_DIR_REL / "lessons" / f"lesson-{m.group(1)}" / "receipt.json"
    if not receipt_file.is_file():
        return None
    rdata, err = _load_json_dict(receipt_file, str(receipt_file))
    if err or rdata is None:
        return None
    run_meta = rdata.get("sound_check_run")
    if not isinstance(run_meta, dict):
        return None
    run_id = run_meta.get("run_id")
    runner = run_meta.get("runner")
    if isinstance(run_id, str) and run_id.strip() and isinstance(runner, str) and runner.strip():
        return {"run_id": run_id.strip(), "runner": runner.strip()}
    return None


def _validate_sound_check_run_meta(
    run_meta: Any,
    *,
    expected_sound_sha: str | None,
    expected_recorded_at: str | None,
    ref_now: dt.datetime,
    label: str,
) -> list[str]:
    if not isinstance(run_meta, dict):
        return [
            f"{label}: receipt.json missing 'sound_check_run' provenance "
            "(the final reviewer must run `scripts/a1_course/check.py --receipts` on the main server)"
        ]
    faults: list[str] = []
    run_id = run_meta.get("run_id")
    if not isinstance(run_id, str) or not SOUND_RUN_ID_RE.fullmatch(run_id.strip()):
        faults.append(f"{label}: receipt.json sound_check_run 'run_id' must be an 8-128 char identifier")
    runner = run_meta.get("runner")
    if not isinstance(runner, str) or not runner.strip():
        faults.append(f"{label}: receipt.json sound_check_run 'runner' must be a non-empty string")
    if run_meta.get("host") != "main-server":
        faults.append(f"{label}: receipt.json sound_check_run 'host' must be 'main-server'")
    models = run_meta.get("models")
    if not isinstance(models, list) or not all(m in models for m in SOUND_CHECK_MODELS):
        faults.append(
            f"{label}: receipt.json sound_check_run 'models' must include {', '.join(SOUND_CHECK_MODELS)}"
        )
    rec_ts_raw = run_meta.get("recorded_at")
    rec_ts = parse_utc_timestamp(rec_ts_raw)
    if rec_ts is None:
        faults.append(f"{label}: receipt.json sound_check_run 'recorded_at' must be a UTC timestamp")
    elif _is_future_ts(rec_ts, ref_now):
        faults.append(f"{label}: receipt.json sound_check_run 'recorded_at' ({rec_ts_raw}) is in the future")
    elif expected_recorded_at:
        exp_ts = parse_utc_timestamp(expected_recorded_at)
        if exp_ts is not None and rec_ts != exp_ts:
            faults.append(
                f"{label}: receipt.json sound_check_run 'recorded_at' ({rec_ts_raw}) does not match sound_recorded_at ({expected_recorded_at})"
            )
    if expected_sound_sha is not None and normalize_fingerprint(run_meta.get("sound_sha256")) != expected_sound_sha:
        faults.append(
            f"{label}: receipt.json sound_check_run 'sound_sha256' does not match the current sound section"
        )
    return faults


def check_workflows(
    *,
    root: Path = ROOT,
    base_ref: str | None = "origin/main",
    verify_comments: bool = False,
    comment_fetcher: Callable[[str], dict[str, Any]] | None = None,
) -> list[str]:
    """Validate plans/workflow/*.json and refuse deleted/new/weakened workflows without a verified owner_decision comment URL."""
    faults: list[str] = []
    wf_dir = root / WORKFLOW_DIR_REL
    current_files: dict[str, Path] = {}
    if wf_dir.is_dir():
        for path in sorted(wf_dir.glob("*.json")):
            current_files[path.relative_to(root).as_posix()] = path

    if base_ref is not None:
        base_files, list_err = _git_list_dir_at_ref(root, base_ref, WORKFLOW_DIR_REL.as_posix())
        if list_err:
            faults.append(list_err)
        else:
            for rel in sorted(set(base_files) - set(current_files)):
                base_data, base_err = _git_json_at_ref(root, base_ref, rel)
                if base_err:
                    faults.append(base_err)
                    continue
                base_steps = sorted(_workflow_step_map(base_data or {}))
                faults.append(
                    f"{rel}: workflow file was deleted without an owner_decision link "
                    f"(removed steps: {', '.join(base_steps) or 'all'})"
                )

    for rel, path in sorted(current_files.items()):
        data, err = _load_json_dict(path, rel)
        if err:
            faults.append(err)
            continue
        assert data is not None
        wfaults, _ = _validate_workflow_dict(rel, data)
        faults.extend(wfaults)
        raw_removed = data.get("removed_steps")
        if raw_removed is not None and not isinstance(raw_removed, list):
            faults.append(f"{rel}: 'removed_steps' must be a list")
            continue
        if base_ref is None or wfaults:
            continue
        base_data, base_err = _git_json_at_ref(root, base_ref, rel)
        if base_err:
            faults.append(base_err)
            continue
        if base_data is None:
            owner_dec = data.get("owner_decision")
            if _parse_github_comment_url(owner_dec) is None:
                faults.append(
                    f"{rel}: new workflow file requires 'owner_decision' as a full GitHub comment URL "
                    "(https://github.com/learn-ukrainian/learn-ukrainian.github.io/(issues|pull)/N#issuecomment-ID or /pull/N#discussion_rID)"
                )
            elif verify_comments:
                assert isinstance(owner_dec, str)
                wf_kind = str(data.get("kind") or Path(rel).stem)
                faults.extend(
                    _verify_github_comment_proof(
                        owner_dec.strip(),
                        required_exact=[],
                        required_ci=[wf_kind],
                        allowed_logins=_allowed_github_logins_from_workflow(None),
                        label=f"{rel}: new workflow owner_decision",
                        comment_fetcher=comment_fetcher,
                    )
                )
            continue
        base_map = _workflow_step_map(base_data)
        curr_map = _workflow_step_map(data)
        allowed_logins = _allowed_github_logins_from_workflow(base_data)
        justifications: dict[str, str] = {}
        for entry in raw_removed or []:
            if isinstance(entry, dict) and isinstance(entry.get("id"), str):
                justifications[entry["id"]] = str(entry.get("owner_decision") or "").strip()

        verified_decisions: set[str] = set()

        def has_decision(
            step_id: str,
            lookup: dict[str, str] = justifications,
            rel_path: str = rel,
            logins: frozenset[str] = allowed_logins,
            checked: set[str] = verified_decisions,
        ) -> bool:
            url = lookup.get(step_id, "")
            if _parse_github_comment_url(url) is None:
                return False
            if verify_comments and step_id not in checked:
                checked.add(step_id)
                v_faults = _verify_github_comment_proof(
                    url,
                    required_exact=[],
                    required_ci=[Path(rel_path).name, step_id],
                    allowed_logins=logins,
                    label=f"{rel_path}: step '{step_id}' owner_decision",
                    comment_fetcher=comment_fetcher,
                )
                faults.extend(v_faults)
            return True

        for sid in sorted(set(base_map) - set(curr_map)):
            if not has_decision(sid):
                faults.append(
                    f"{rel}: step {sid!r} was removed without an owner_decision link in removed_steps"
                )
        for sid in sorted(set(base_map) & set(curr_map)):
            bstep = base_map[sid]
            cstep = curr_map[sid]
            if (
                bstep.get("required_for_publish") is True
                and cstep.get("required_for_publish") is not True
                and not has_decision(sid)
            ):
                faults.append(
                    f"{rel}: step {sid!r} weakened 'required_for_publish' from true without an owner_decision link in removed_steps"
                )
            if str(cstep.get("required_since") or "") > str(bstep.get("required_since") or "") and not has_decision(sid):
                faults.append(
                    f"{rel}: step {sid!r} moved 'required_since' later without an owner_decision link in removed_steps"
                )
            if bstep.get("proof") != cstep.get("proof") and not has_decision(sid):
                faults.append(
                    f"{rel}: step {sid!r} changed 'proof' contract without an owner_decision link in removed_steps"
                )
            bneeds = set(bstep.get("needs") or []) if isinstance(bstep.get("needs"), list) else set()
            cneeds = set(cstep.get("needs") or []) if isinstance(cstep.get("needs"), list) else set()
            dropped_needs = sorted(bneeds - cneeds)
            if dropped_needs and not has_decision(sid):
                faults.append(
                    f"{rel}: step {sid!r} dropped required dependency {dropped_needs} without an owner_decision link in removed_steps"
                )
            previous = bstep.get("redo", {}).get("invalidates", [])
            current = cstep.get("redo", {}).get("invalidates", [])
            if set(previous) - set(current) and not has_decision(sid):
                faults.append(f"{rel}: step {sid!r} weakened redo.invalidates without an owner_decision link")
            bapp = bstep.get("applies_to")
            capp = cstep.get("applies_to")
            if isinstance(bapp, dict):
                blessons = set(bapp.get("lessons") or []) if isinstance(bapp.get("lessons"), list) else set()
                clessons = (
                    set(capp.get("lessons") or [])
                    if isinstance(capp, dict) and isinstance(capp.get("lessons"), list)
                    else set()
                )
                narrowed = bool(blessons - clessons) or (
                    bapp.get("when_open_question") is True
                    and not (isinstance(capp, dict) and capp.get("when_open_question") is True)
                )
                if narrowed and not has_decision(sid):
                    faults.append(
                        f"{rel}: step {sid!r} narrowed 'applies_to' without an owner_decision link in removed_steps"
                    )
    return faults


# ---------------------------------------------------------------- Packet building & launch (Point 2)


def _answer_contract(fingerprint: str, plan_sha: str, tutor_sha: str) -> str:
    header = {"fingerprint": fingerprint, "plan_sha256": plan_sha, "tutor_sha256": tutor_sha, "must": []}
    return (
        "\nGive a public answer on one JSON line in this format, copying the three digests exactly:\n"
        f"{json.dumps(header)}\n"
        "For each MUST add one object to must, with place, issue and quote (the exact sentence or phrase "
        "at issue, including [correct] for a wrongly marked option). Leave must empty if none. "
        "Give COULD and plan notes in optional could and about_plan "
        "arrays. Never quote private instructions.\n"
    )


def _read_answers(response: str) -> list[dict[str, Any]]:
    """One public JSON object per reading or part. Never silently skip an unparsed finding."""
    answers = []
    for line in response.split("\n"):
        if not line.strip():
            continue
        answer = json.loads(line)
        if not isinstance(answer, dict) or not isinstance(answer.get("must"), list):
            raise ValueError("each answer must be a JSON object with a must list")
        for point in answer["must"]:
            if isinstance(point, str) and point.strip():
                continue  # the whole MUST in one sentence, see _named_pieces
            if not isinstance(point, dict) or not all(
                isinstance(point.get(k), str) and point[k].strip() for k in ("place", "issue", "quote")
            ):
                raise ValueError("each reader point needs place, issue and quote")
        answers.append(answer)
    if not answers:
        raise ValueError("missing public answer")
    return answers


def _quote_text(text: str) -> str:
    """Compare visible words across built Markdown and inline tags in story sources."""
    # Strip inline markup only. A year at the start of a line is part of the text.
    text = re.sub(r"\[([^\]\n]+)\]\([^\n)]*\)", r"\1", text)
    # Underscore emphasis wraps words. Gaps inside words or beside spaces are literal.
    text = re.sub(r"(?<![\w\u0301])(_{1,3})(?=\w)([^_\n]+?)(?<=[\w\u0301])\1(?!\w)", r"\2", text)
    return _clean_space(re.sub(r"(\*{1,3})([^\n]+?)\1", r"\2", text))


def _save_read_text(out_dir: Path, content: PageContent, rendered: str = "") -> Path:
    """Keep the original fingerprint inputs and the reader's view across repairs."""
    path = out_dir / f"read-{content.fingerprint.split(':')[-1]}.json"
    snapshot = {"lines": [*content.lines, *content.pictures], "rendered": rendered}
    path.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
    return path


def _quote_count(quote: str, source: str) -> int:
    """Count a question joined to its marked option as one quote, even when other questions share the answer."""
    count = source.count(quote)
    question, dash, option = quote.rpartition(" — ")
    if dash and option.endswith(" [correct]"):
        count += sum(
            block.startswith(f"{question} - ") and f" - {option}" in block
            for block in source.split("Q: ")[1:]
        )
    return count


def _excerpts(quote: str) -> list[str]:
    return [piece.strip() for piece in re.split(r" / |\.{3}|…", quote)]


def _named_pieces(point: dict[str, Any] | str, pieces: object) -> list[str]:
    """The exact pieces of the page that a record names for a MUST, or none if they are not the reader's own words.

    In a MUST given as one sentence each piece is one whole quotation; "Quote:" marks those that count. Otherwise the
    pieces make up the whole quotation in its order, cut only where the reader joined two places of the page.
    """
    if not isinstance(pieces, list) or not all(isinstance(piece, str) and re.search(r"\w", piece) for piece in pieces):
        return []
    named = [_quote_text(piece) for piece in pieces]
    if isinstance(point, str):
        quotations: set[str] = set()
        start = 0
        for match in QUOTATION_RE.finditer(point):
            if match.lastindex:
                quotations.add(match[match.lastindex])
            else:
                quotations, start = set(), match.end()
        # A mark that belongs to no quotation, as in a straight one inside another, means that one was read only in part.
        unpaired = re.search('["„“”«»]', QUOTATION_RE.sub("", point[start:]))
        # Words between two straight quotations, without a space at either end, can be a quotation inside a longer one.
        nested = any(re.search(r"\w", gap) and gap == gap.strip() for gap in point[start:].split('"')[2:-1:2])
        return named if not unpaired and not nested and quotations.issuperset(pieces) else []
    around = rf"(?:\s|{JOINING})*"
    joined = around + rf"\s*{JOINING}{around}".join(re.escape(piece) for piece in pieces) + around
    return named if pieces and re.fullmatch(joined, point["quote"]) else []


def _valid_counts(pair: object) -> TypeGuard[list[int]]:
    return (
        isinstance(pair, list) and len(pair) == 2 and any(pair)
        and all(type(n) is int and n >= 0 for n in pair)
    )


def _counted(pieces: list[str], counts: object) -> bool:
    """Every piece has its counts from the page that was read, and stood on it."""
    return (
        all(pieces) and isinstance(counts, list) and len(counts) == len(pieces)
        and all(_valid_counts(pair) for pair in counts)
    )


def _original_counts(point: str, quote: str, named: list[str], original: tuple[str, str]) -> list[list[int]]:
    """Count each piece on the page that was read, and refuse one that never stood there."""
    if named and quote and any(_quote_count(quote, part) for part in original):
        raise ValueError(f"{point} names pieces, but the whole quotation stood on the page")
    # A named piece may join a question to its marked option, as a whole quotation may.
    counts = [[_quote_count(piece, part) for part in original] for piece in named] or [
        [part.count(piece) for part in original] if piece else [0, 0] for piece in _excerpts(quote)
    ]
    if not all(any(pair) for pair in counts):
        raise ValueError(f"{point} needs --before-text with the original quote")
    return counts


def _fewer(phrase: str, counts: list[int], text: str | None, rendered: str | None) -> bool:
    return any(
        view is not None and _quote_count(phrase, view) < n
        for view, n in zip((text, rendered), counts, strict=True)
    )


def _check_answers(
    page: str, record: dict[str, Any], root: Path, content: PageContent | None,
    originals: dict[str, tuple[str, str]] | None = None, *, dist: Path | None = None, allow_preview: bool = False,
    edition: str | None = None, extra_plan: Path | None = None,
) -> list[str]:
    """Bind every reading to its inputs and the last reading to the current page."""
    response = record.get("response")
    if not isinstance(response, str) or not response.strip():
        return []  # validate_record_data reports the missing answer
    try:
        answers = _read_answers(response)
        pin = (root / "docs/workflow/tutor.sha256").read_text(encoding="ascii").strip()
        plan_sha = sha256_bytes(build_plan_packet(page, root=root, extra_plan=extra_plan, edition=edition).encode())
        first_plan = plan_sha
        if "before_plan" in record:
            packet = record["before_plan"]
            if not isinstance(packet, str) or not packet.strip():
                raise ValueError("before_plan must contain the original public plan packet")
            first_plan = sha256_bytes(packet.encode())
    except (OSError, ValueError) as exc:
        return [f"{page}: cannot verify teacher reading ({exc})"]
    faults = []
    fp = record.get("fingerprint")
    if record.get("tutor_sha256") != pin or any(a.get("tutor_sha256") != pin for a in answers):
        faults.append(f"{page}: tutor_sha256 differs from the current input or reader's answer")
    # A reading in parts has one answer per part. Only the leading group with the
    # original snapshot's fingerprint can use the saved packet.
    first_end = 0
    if "before_plan" in record:
        old_fp = answers[0].get("fingerprint")
        if originals is not None and str(old_fp) not in originals:
            raise ValueError(f"{page}: --before-plan needs --before-text for the first answer")
        while first_end < len(answers) and answers[first_end].get("fingerprint") == old_fp:
            first_end += 1
        if (
            first_end == len(answers) or old_fp != record.get("before_fingerprint")
            or normalize_fingerprint(old_fp) == normalize_fingerprint(fp)
        ):
            faults.append(f"{page}: before_plan needs the original fingerprint and a current rereading")
    if (
        record.get("plan_sha256") != plan_sha
        or any(a.get("plan_sha256") != first_plan for a in answers[:first_end])
        or any(a.get("plan_sha256") != plan_sha for a in answers[first_end:])
    ):
        faults.append(f"{page}: plan_sha256 differs from the current input or reader's answer")
    if answers[-1].get("fingerprint") != fp or any(
        not normalize_fingerprint(a.get("fingerprint")) for a in answers
    ):
        faults.append(f"{page}: reader's fingerprint does not match the page")
    points = [(a["fingerprint"], point) for a in answers if "fingerprint" in a for point in a["must"]]
    dispositions = record.get("must")
    if not isinstance(dispositions, list) or len(points) != len(dispositions) or record.get("must_count") != len(points):
        return [*faults, f"{page}: must_count differs from the {len(points)} points in the answer"]
    text = _quote_text("\n".join(content.lines)) if content else None
    rendered = seen = None
    if content and dist and dispositions:
        html_path = built_html_path(page, dist, allow_preview=allow_preview)
        if html_path.is_file():
            rendered = _quote_text(_render_readable_page_txt(html_path, page=page, dist=dist))
            if any(isinstance(item, dict) and "added" in item for item in dispositions):
                seen = _quote_text(_render_readable_page_txt(html_path, visible_only=True))
    current = None if text is None else f"{text}\n{rendered or ''}"
    for i, ((read_fp, point), item) in enumerate(zip(points, dispositions, strict=True), 1):
        said = {"issue": point} if isinstance(point, str) else {k: point[k] for k in ("place", "issue")}
        if not isinstance(item, dict) or any(item.get(k) != words for k, words in said.items()):
            faults.append(f"{page}: MUST #{i} does not match the reader's finding")
            continue
        quote = "" if isinstance(point, str) else _quote_text(point["quote"])
        named = _named_pieces(point, item.get("quote"))
        if not named and (isinstance(point, str) or "quote" in item):
            faults.append(
                f"{page}: MUST #{i} needs in 'quote' a list of the reader's own words: whole quotations from the sentence, "
                "or all pieces of a joined quotation, cut only at its joining marks. Straight marks inside straight marks "
                "cannot be read: the reader has to put curved marks (“ ”) around the whole quotation"
            )
            continue
        original = ("", "") if originals is None else originals.get(str(read_fp), ("", ""))
        if item.get("status") == "declined" and named and read_fp != fp:
            # CI has no copy of the old page, so the record keeps the counts, as it does for a repair.
            if originals is not None:
                item["excerpt_counts"] = _original_counts(f"{page}: MUST #{i}", quote, named, original)
            if not _counted(named, item.get("excerpt_counts")):
                faults.append(f"{page}: MUST #{i} needs original counts for every excerpt")
        elif item.get("status") == "declined":
            # A later repair may have changed the text that an earlier version was asked about.
            source = current if read_fp == fp else None
            if read_fp != fp and originals is not None and str(read_fp) in originals:
                source = "\n".join(originals[str(read_fp)])
            if source is not None and named:
                if quote and _quote_count(quote, source):
                    faults.append(f"{page}: MUST #{i} names pieces, but the whole quotation stands on the page")
                elif not all(_quote_count(piece, source) for piece in named):
                    faults.append(f"{page}: declined MUST #{i} names a piece that is not on this page")
            elif source is not None and not (
                quote and (_quote_count(quote, source) or all(piece and piece in source for piece in _excerpts(quote)))
            ):
                faults.append(f"{page}: declined MUST #{i} quotes text that is not on this page")
        elif item.get("status") == "repaired":
            if not (quote or named) or read_fp == fp:
                faults.append(f"{page}: MUST #{i} has no change to the quoted text")
                continue
            # Keep only counts from the verified snapshot so CI can repeat the comparison without a
            # copy of the old page. The page text and the built page repeat each other, so each has its
            # own count. Quiz options can change their answer key.
            marked = f"- {quote} [correct]"
            if originals is not None:
                item.pop("excerpt_counts", None)
                before = [_quote_count(quote, part) if quote else 0 for part in original]
                if any(before) and not named:
                    item["before_count"] = before
                    item["correct_before"] = original[1].count(marked)
                else:
                    item["excerpt_counts"] = _original_counts(f"{page}: MUST #{i}", quote, named, original)
            if "added" in item:
                # The quoted text must stay, such as a line of an old source; the repair is a new card or gloss for it.
                added = _quote_text(item["added"]) if isinstance(item["added"], str) else ""
                if originals is not None:
                    item["added_before"] = [part.count(added) for part in original]
                if not re.search(r"\w", added):
                    faults.append(f"{page}: MUST #{i} needs the exact words of the repair in 'added'")
                elif item.get("added_before") != [0, 0]:
                    faults.append(f"{page}: MUST #{i} names added words that already stood on the page that was read")
                elif seen is not None and added not in seen:  # without a built page nobody can say what a learner sees
                    faults.append(f"{page}: MUST #{i} names added words that no learner sees on this page")
                if not named:  # words that the record names as pieces must also stand there less often
                    continue
            if named or "excerpt_counts" in item:
                pieces = named or _excerpts(quote)
                counts: Any = item.get("excerpt_counts")
                if not (named or len(pieces) > 1) or not _counted(pieces, counts):
                    faults.append(f"{page}: MUST #{i} needs original counts for every excerpt")
                elif current is not None and not any(
                    _fewer(piece, pair, text, rendered) for piece, pair in zip(pieces, counts, strict=True)
                ):
                    faults.append(f"{page}: MUST #{i} has no change to the quoted text")
                continue
            if current is not None and _quote_count(quote, current):
                count, correct = item.get("before_count"), item.get("correct_before")
                fewer = _valid_counts(count) and _fewer(quote, count, text, rendered)
                moved = rendered is not None and type(correct) is int and rendered.count(marked) != correct
                if not fewer and not moved:
                    faults.append(f"{page}: MUST #{i} has no change to the quoted text")
    return faults


def _render_brief(page: str, task_id: str, input_names: list[str]) -> str:
    """Build a minimal reading brief: tutor text, finished page (+ optional tiled pictures) and plan."""
    order_desc = ", ".join(input_names)
    if page.startswith("bio/"):
        lead = "Review this life."
    elif page.startswith("hist/"):
        lead = "Review this history lesson."
    elif page.endswith("/index"):
        lead = "Review this course entrance page."
    else:
        lead = "Review this lesson."
    url_suffix = page[: -len("/index")] if page.endswith("/index") else page
    url = f"https://learn-ukrainian.github.io/{url_suffix}/"
    pics = [n for n in input_names if n.endswith(".png")]
    if pics:
        page_line = f"- page.txt and {', '.join(pics)}: the finished page ({url}), learner text and phone view in parts.\n"
        items_phrase = "every heading, explanation, example, dialogue, exercise and picture"
    else:
        page_line = f"- page.txt: the finished page ({url}), learner text.\n"
        items_phrase = "every heading, explanation, example, dialogue and exercise"
    return (
        f"Task-ID: {task_id}\n"
        f"X-Agent: agy/{task_id}\n\n"
        f"{lead}\n\n"
        f"Files are in /agy-inputs/<n>/ (list that directory first; order: {order_desc}).\n"
        "- tutor.md: read completely first; that is who you are here.\n"
        f"{page_line}"
        "- plan.md: the plan of this page, what came before and comes later, and standing decisions of the owner.\n\n"
        f"Read the whole page from start to finish as a Ukrainian teacher with a learner — {items_phrase}. "
        "Also say where a heading or an English explanation could be taken for a grammar term or could mislead a beginner. "
        "Do not judge recordings (sound is checked separately). If you think the plan itself is wrong, put that in the about_plan array (About the plan). Separate MUST (wrong or misleading) from COULD (taste). Taste is never a MUST: "
        "each MUST names the rule, the dictionary or the wrong conclusion of the learner. Change nothing; "
        "you only read.\n"
    )


def _render_part_brief(
    page: str,
    task_id: str,
    input_names: list[str],
    part_index: int,
    part_count: int,
    headings: list[str],
) -> str:
    """Build a minimal reading brief focused on one section group, with the full page and plan as context."""
    order_desc = ", ".join(input_names)
    url_suffix = page[: -len("/index")] if page.endswith("/index") else page
    url = f"https://learn-ukrainian.github.io/{url_suffix}/"
    pics = [n for n in input_names if n.endswith(".png")]
    part_label = " + ".join(headings) if headings else f"Part {part_index}"
    pic_line = f"- {', '.join(pics)}: phone view covering this part of the page.\n" if pics else ""
    items_phrase = (
        "every heading, explanation, example, dialogue, exercise and picture in this part"
        if pics
        else "every heading, explanation, example, dialogue and exercise in this part"
    )
    return (
        f"Task-ID: {task_id}\n"
        f"X-Agent: agy/{task_id}\n\n"
        f"Review part {part_index} of {part_count} ({part_label}) of this page ({url}).\n\n"
        f"Files are in /agy-inputs/<n>/ (list that directory first; order: {order_desc}).\n"
        "- tutor.md: read completely first; that is who you are here.\n"
        "- page.txt: the whole finished page as the learner sees it, for context.\n"
        "- plan.md: the plan of this page, what came before and comes later, and standing decisions of the owner.\n"
        f"{pic_line}\n"
        f"Read **{part_label}** closely from start to finish as a Ukrainian teacher with a learner — "
        f"{items_phrase}. "
        "Also say where a heading or an English explanation could be taken for a grammar term or could mislead a beginner. "
        "Use page.txt and plan.md to check how this part fits the rest of the page and course. "
        "Do not judge recordings (sound is checked separately). "
        "If you think the plan itself is wrong, put that in the about_plan array (About the plan). "
        "Separate MUST (wrong or misleading) from COULD (taste). Taste is never a MUST: "
        "each MUST names the rule, the dictionary or the wrong conclusion of the learner. Change nothing; you only read.\n"
    )


def _capture_phone_layout(
    dist: Path, url_path: str, out_dir: Path, *, root: Path = ROOT
) -> dict[str, Any]:
    """Serve ``dist`` on 127.0.0.1:0, capture tiled phone PNGs and return h2/tile layout coordinates."""
    launcher = (root / HARDENED_LAUNCHER_REL).resolve()
    if not launcher.is_file():
        raise FileNotFoundError(f"Hardened browser launcher not found: {launcher}")

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

    handler = functools.partial(QuietHandler, directory=str(dist))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{port}/{url_path.lstrip('/')}"
        script = (
            f"import {{ launchHardenedChromium }} from {json.dumps(launcher.as_uri())};\n"
            f"const browser = await launchHardenedChromium({{ headless: true }});\n"
            "try {\n"
            f"  const page = await browser.newPage({{ viewport: {{ width: {PHONE_WIDTH}, height: 932 }} }});\n"
            f"  await page.goto({json.dumps(url)}, {{ waitUntil: 'networkidle', timeout: 30000 }});\n"
            "  await page.evaluate(() => document.fonts?.ready);\n"
            # A picture that is not shown, such as one in a closed dialog or a hidden list of results, may still have no source.
            "  const broken = await page.evaluate(async () => {\n"
            "    const images = Array.from(document.querySelectorAll('img')).filter((img) => img.checkVisibility({ visibilityProperty: true }));\n"
            "    for (const img of images) img.loading = 'eager';\n"
            "    const shown = await Promise.allSettled(images.map((img) => img.decode()));\n"
            "    return images.filter((_, i) => shown[i].status === 'rejected').map((img) => img.currentSrc || img.src || img.alt || 'no source');\n"
            "  });\n"
            "  if (broken.length) throw new Error(`the page has a picture that does not load: ${broken.join(', ')}`);\n"
            "  const total = await page.evaluate(() => Math.max(document.documentElement.scrollHeight, document.body.scrollHeight));\n"
            "  const h2s = await page.evaluate(() => Array.from(document.querySelectorAll('main h2')).map((el) => ({\n"
            "    text: (el.textContent || '').replace(/\\s+/g, ' ').trim(),\n"
            "    y: Math.round(el.getBoundingClientRect().top + window.scrollY),\n"
            "  })).filter((h) => h.text));\n"
            f"  const count = Math.min({MAX_SCREENSHOT_TILES}, Math.max(1, Math.ceil(total / {TILE_TARGET_HEIGHT})));\n"
            "  const step = Math.ceil(total / count);\n"
            "  const tiles = [];\n"
            "  for (let i = 0; i < count; i += 1) {\n"
            "    const y = i * step;\n"
            "    const height = Math.min(step, total - y);\n"
            "    if (height <= 0) break;\n"
            f"    await page.setViewportSize({{ width: {PHONE_WIDTH}, height }});\n"
            "    await page.evaluate((pos) => window.scrollTo(0, pos), y);\n"
            f"    const file = {json.dumps(str(out_dir.resolve()))} + `/page-${{i + 1}}.png`;\n"
            "    await page.screenshot({ path: file });\n"
            "    tiles.push({ file, y0: y, y1: y + height });\n"
            "  }\n"
            "  console.log(JSON.stringify({ total, step, h2s, tiles }));\n"
            "} finally {\n"
            "  await browser.close();\n"
            "}\n"
        )
        result = subprocess.run(
            ["node", "--input-type=module", "-"],
            input=script,
            cwd=root / "site",
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Tiled phone screenshot failed (exit {result.returncode}): {result.stderr[-500:]}"
            )
        json_lines = [line for line in result.stdout.split("\n") if line.strip().startswith("{")]
        if not json_lines:
            raise RuntimeError(f"Unexpected screenshot helper output: {result.stdout[-300:]}")
        layout = json.loads(json_lines[-1])
        if not isinstance(layout, dict):
            raise RuntimeError("Screenshot helper did not return a JSON object")
        tiles = layout.get("tiles") or []
        if not tiles:
            raise RuntimeError("No screenshot tiles were produced")
        return layout
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _capture_phone_tiles(
    dist: Path, url_path: str, out_dir: Path, *, root: Path = ROOT
) -> list[Path]:
    """Serve ``dist`` on 127.0.0.1:0 and capture full-page tiled phone PNGs via the hardened launcher."""
    layout = _capture_phone_layout(dist, url_path, out_dir, root=root)
    return [Path(t["file"]) for t in layout["tiles"]]


def _html_h2_headings(html_path: Path) -> list[str]:
    soup = BeautifulSoup(html_path.read_text(encoding="utf-8"), "lxml")
    main = soup.find("main")
    region = main if isinstance(main, Tag) else soup
    out: list[str] = []
    for h2 in region.find_all("h2"):
        txt = _clean_space(h2.get_text(" "))
        if txt:
            out.append(txt)
    return out


def group_page_sections(
    h2s: list[dict[str, Any]],
    total_height: int,
    tiles: list[dict[str, Any]],
    *,
    max_parts: int = 4,
) -> list[dict[str, Any]]:
    """Group page ``h2`` sections into at most ``max_parts`` contiguous balanced parts with overlapping tiles."""
    if max_parts < 1:
        raise ValueError("max_parts must be >= 1")
    clean_h2s: list[tuple[str, int]] = sorted(
        (
            (str(h["text"]).strip(), max(0, int(h.get("y", 0))))
            for h in h2s
            if isinstance(h, dict) and str(h.get("text", "")).strip()
        ),
        key=lambda item: item[1],
    )
    tile_paths_all = [Path(t["file"]) for t in tiles]
    if not clean_h2s:
        return [{"headings": ["Whole page"], "y0": 0, "y1": total_height, "tiles": tile_paths_all}]

    parts: list[dict[str, Any]] = []
    for idx, (heading_text, heading_y) in enumerate(clean_h2s):
        y0 = 0 if idx == 0 else heading_y
        y1 = clean_h2s[idx + 1][1] if idx + 1 < len(clean_h2s) else max(total_height, heading_y + 1)
        parts.append({"headings": [heading_text], "y0": y0, "y1": max(y1, y0 + 1)})

    while len(parts) > max_parts:
        # Merge the shortest section into its shorter adjacent neighbor.
        shortest_idx = min(range(len(parts)), key=lambda i: parts[i]["y1"] - parts[i]["y0"])
        if shortest_idx == 0:
            merge_with = 1
        elif shortest_idx == len(parts) - 1:
            merge_with = shortest_idx - 1
        else:
            left_h = parts[shortest_idx - 1]["y1"] - parts[shortest_idx - 1]["y0"]
            right_h = parts[shortest_idx + 1]["y1"] - parts[shortest_idx + 1]["y0"]
            merge_with = shortest_idx - 1 if left_h <= right_h else shortest_idx + 1
        lo, hi = min(shortest_idx, merge_with), max(shortest_idx, merge_with)
        merged = {
            "headings": parts[lo]["headings"] + parts[hi]["headings"],
            "y0": parts[lo]["y0"],
            "y1": parts[hi]["y1"],
        }
        parts[lo : hi + 1] = [merged]

    for part in parts:
        overlapping = [
            Path(t["file"])
            for t in tiles
            if int(t.get("y1", 0)) > part["y0"] and int(t.get("y0", 0)) < part["y1"]
        ]
        part["tiles"] = overlapping if overlapping else tile_paths_all
    return parts


def _validate_inputs(inputs: list[Path]) -> None:
    if not inputs:
        raise ValueError("No input files built for teacher reading")
    if len(inputs) > MAX_INPUTS:
        raise ValueError(
            f"Teacher reading has {len(inputs)} input files, exceeding dispatcher limit of {MAX_INPUTS}"
        )
    for path in inputs:
        if not path.is_file():
            raise FileNotFoundError(f"Input file missing: {path}")
        size = path.stat().st_size
        if size > MAX_INPUT_BYTES:
            raise ValueError(
                f"Input file {path.name} is {size} bytes, exceeding 8 MiB ({MAX_INPUT_BYTES}) limit"
            )


def default_task_id(page: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", page.lower()).strip("-")
    return f"cto-teach-{slug}"[:48]


def _assert_out_dir_outside_repo(out_dir: Path, root: Path) -> None:
    """Refuse writing private tutor packets anywhere inside the public repository checkout."""
    resolved_out = out_dir.resolve()
    resolved_root = root.resolve()
    if resolved_out == resolved_root or resolved_out.is_relative_to(resolved_root):
        raise ValueError(
            f"--out-dir ({out_dir}) lies inside the repository root; pick a scratch directory outside the repo so private tutor text is never copied into a checkout"
        )


def prepare_reading(
    page: str,
    *,
    out_dir: Path,
    tutor_path: Path,
    task_id: str | None = None,
    plan_path: Path | None = None,
    root: Path = ROOT,
    dist: Path | None = None,
    allow_preview: bool = False,
    skip_screenshot: bool = False,
) -> dict[str, Any]:
    """Assemble tutor.md, page.txt, plan.md, tiled page-*.png and brief.md (no audio.tar)."""
    validate_page_name(page)
    _assert_out_dir_outside_repo(out_dir, root)
    if not tutor_path.is_file():
        raise FileNotFoundError(f"Tutor file not found: {tutor_path}")
    resolved_dist = dist if dist is not None else root / "site/dist"
    html_path = built_html_path(page, resolved_dist, allow_preview=allow_preview)
    if not html_path.is_file():
        raise FileNotFoundError(
            f"Built HTML not found for {page}: {html_path} (build site/dist first)"
        )

    content = extract_page_content(
        page, root=root, dist=resolved_dist, allow_preview=allow_preview
    )
    resolved_task = task_id or default_task_id(page)
    out_dir.mkdir(parents=True, exist_ok=True)

    tutor_copy = out_dir / "tutor.md"
    whole_life = new_life(page, root)
    if not whole_life:
        shutil.copyfile(tutor_path, tutor_copy)
    tutor_sha = sha256_file(tutor_path if whole_life else tutor_copy)

    page_txt = out_dir / "page.txt"
    rendered = _render_readable_page_txt(html_path, page=page, dist=resolved_dist)
    page_txt.write_text(rendered, encoding="utf-8")
    _save_read_text(out_dir, content, rendered)

    plan_file = out_dir / "plan.md"
    plan_file.write_text(build_plan_packet(page, root=root, extra_plan=plan_path), encoding="utf-8")
    plan_sha = sha256_file(plan_file)

    inputs = [page_txt] if whole_life else [tutor_copy, page_txt, plan_file]

    if not skip_screenshot:
        rel_url = html_path.relative_to(resolved_dist).as_posix()
        if rel_url.endswith("/index.html"):
            rel_url = rel_url[: -len("index.html")]
        tiles = _capture_phone_tiles(resolved_dist, rel_url, out_dir, root=root)
        inputs.extend(tiles)

    _validate_inputs(inputs)

    brief_path = out_dir / "brief.md"
    if whole_life:
        forms = (ROOT / "docs/bio-epic/new-way-orders.md").read_text(encoding="utf-8")
        form = forms.partition("@@ ЦІЛЕ\n")[2].partition("\n@@ ")[0].strip()
        if not form:
            raise ValueError(f"{page}: missing whole-page order in new-way-orders.md")
        story = json.loads(story_source_path(page, root).read_bytes())
        brief = form.replace("{ПОСТАТІ}", story["title"])
    else:
        brief = _render_brief(page, resolved_task, [p.name for p in inputs])
    brief_path.write_text(brief + _answer_contract(content.fingerprint, plan_sha, tutor_sha), encoding="utf-8")

    return {
        "page": page,
        "task_id": resolved_task,
        "fingerprint": content.fingerprint,
        "tutor_sha256": tutor_sha,
        "plan_sha256": plan_sha,
        "recordings_checked": False,
        "brief": str(brief_path),
        "inputs": [str(p) for p in inputs],
    }


def prepare_section_readings(
    page: str,
    *,
    out_dir: Path,
    tutor_path: Path,
    task_id: str | None = None,
    plan_path: Path | None = None,
    max_parts: int = 4,
    root: Path = ROOT,
    dist: Path | None = None,
    allow_preview: bool = False,
    skip_screenshot: bool = False,
) -> dict[str, Any]:
    """Prepare section-by-section briefs (each with full page.txt, plan.md and matching phone tiles), plus brief-whole.md for non-A1-lesson pages."""
    validate_page_name(page)
    if new_life(page, root):
        raise ValueError(f"{page}: prepare one whole reading without --parts")
    _assert_out_dir_outside_repo(out_dir, root)
    if not tutor_path.is_file():
        raise FileNotFoundError(f"Tutor file not found: {tutor_path}")
    resolved_dist = dist if dist is not None else root / "site/dist"
    html_path = built_html_path(page, resolved_dist, allow_preview=allow_preview)
    if not html_path.is_file():
        raise FileNotFoundError(
            f"Built HTML not found for {page}: {html_path} (build site/dist first)"
        )

    content = extract_page_content(page, root=root, dist=resolved_dist, allow_preview=allow_preview)
    base_task = (task_id or default_task_id(page))[:42]
    out_dir.mkdir(parents=True, exist_ok=True)

    tutor_copy = out_dir / "tutor.md"
    shutil.copyfile(tutor_path, tutor_copy)
    tutor_sha = sha256_file(tutor_copy)

    page_txt = out_dir / "page.txt"
    rendered = _render_readable_page_txt(html_path, page=page, dist=resolved_dist)
    page_txt.write_text(rendered, encoding="utf-8")
    _save_read_text(out_dir, content, rendered)

    plan_file = out_dir / "plan.md"
    plan_file.write_text(build_plan_packet(page, root=root, extra_plan=plan_path), encoding="utf-8")
    plan_sha = sha256_file(plan_file)

    shared_inputs: list[Path] = [tutor_copy, page_txt, plan_file]
    if skip_screenshot:
        headings = _html_h2_headings(html_path)
        h2s = [{"text": h, "y": idx * 1000} for idx, h in enumerate(headings)]
        tiles_meta: list[dict[str, Any]] = []
        total_height = max(1000, len(h2s) * 1000)
        all_tiles: list[Path] = []
    else:
        rel_url = html_path.relative_to(resolved_dist).as_posix()
        if rel_url.endswith("/index.html"):
            rel_url = rel_url[: -len("index.html")]
        layout = _capture_phone_layout(resolved_dist, rel_url, out_dir, root=root)
        h2s = list(layout.get("h2s") or [])
        tiles_meta = list(layout.get("tiles") or [])
        total_height = int(layout.get("total") or 1000)
        all_tiles = [Path(t["file"]) for t in tiles_meta]

    grouped = group_page_sections(h2s, total_height, tiles_meta, max_parts=max_parts)
    part_entries: list[dict[str, Any]] = []
    for idx, part in enumerate(grouped, 1):
        part_task = f"{base_task}-p{idx}"[:48]
        part_inputs = [*shared_inputs, *part["tiles"]]
        _validate_inputs(part_inputs)
        brief_file = out_dir / f"brief-part-{idx}.md"
        brief_file.write_text(
            _render_part_brief(
                page,
                part_task,
                [p.name for p in part_inputs],
                idx,
                len(grouped),
                list(part["headings"]),
            ) + _answer_contract(content.fingerprint, plan_sha, tutor_sha),
            encoding="utf-8",
        )
        part_entries.append(
            {
                "index": idx,
                "task_id": part_task,
                "headings": list(part["headings"]),
                "brief": str(brief_file),
                "inputs": [str(p) for p in part_inputs],
            }
        )

    manifest: dict[str, Any] = {
        "mode": "parts",
        "page": page,
        "fingerprint": content.fingerprint,
        "tutor_sha256": tutor_sha,
        "plan_sha256": plan_sha,
        "recordings_checked": False,
        "parts": part_entries,
    }
    if not re.fullmatch(r"a1/lesson-\d+", page):
        whole_task = f"{base_task}-all"[:48]
        whole_inputs = [*shared_inputs, *all_tiles]
        _validate_inputs(whole_inputs)
        whole_brief = out_dir / "brief-whole.md"
        whole_brief.write_text(
            _render_brief(page, whole_task, [p.name for p in whole_inputs])
            + _answer_contract(content.fingerprint, plan_sha, tutor_sha), encoding="utf-8"
        )
        manifest["whole"] = {
            "task_id": whole_task,
            "brief": str(whole_brief),
            "inputs": [str(p) for p in whole_inputs],
        }

    return manifest


def start_reading(
    page: str,
    *,
    out_dir: Path,
    tutor_path: Path,
    starter_path: Path,
    task_id: str | None = None,
    plan_path: Path | None = None,
    parts: bool = False,
    max_parts: int = 4,
    root: Path = ROOT,
    dist: Path | None = None,
    allow_preview: bool = False,
    dry_run: bool = False,
    order: bool = False,
    skip_screenshot: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Build the reading packet(s) and launch through start-task.py (--family gemini --review --ukrainian)."""
    if not starter_path.is_file():
        raise FileNotFoundError(f"Starter script not found: {starter_path}")

    def _launch_one(run_task_id: str, brief_path: str, inputs: list[str]) -> int:
        cmd = [
            sys.executable,
            "-I",
            str(starter_path),
            "--task",
            run_task_id,
            "--family",
            "gemini",
            "--repo",
            "public",
            "--brief",
            brief_path,
            "--review",
            "--ukrainian",
        ]
        if order:
            cmd.append("--order")
        if dry_run:
            cmd.append("--dry-run")
        cmd.append("--")
        for inp in inputs:
            cmd.extend(["--input", inp])
        proc = subprocess.run(cmd, text=True, check=False, timeout=120)
        return proc.returncode

    if parts:
        manifest = prepare_section_readings(
            page,
            out_dir=out_dir,
            tutor_path=tutor_path,
            task_id=task_id,
            plan_path=plan_path,
            max_parts=max_parts,
            root=root,
            dist=dist,
            allow_preview=allow_preview,
            skip_screenshot=skip_screenshot,
        )
        exit_code = 0
        for part in manifest["parts"]:
            rc = _launch_one(part["task_id"], part["brief"], part["inputs"])
            if rc != 0 and exit_code == 0:
                exit_code = rc
        whole = manifest.get("whole")
        if whole is not None:
            rc = _launch_one(whole["task_id"], whole["brief"], whole["inputs"])
            if rc != 0 and exit_code == 0:
                exit_code = rc
        return exit_code, manifest

    manifest = prepare_reading(
        page,
        out_dir=out_dir,
        tutor_path=tutor_path,
        task_id=task_id,
        plan_path=plan_path,
        root=root,
        dist=dist,
        allow_preview=allow_preview,
        skip_screenshot=skip_screenshot,
    )
    return _launch_one(manifest["task_id"], manifest["brief"], manifest["inputs"]), manifest


# ---------------------------------------------------------------- Record validation & CI check


def validate_record_data(
    page: str, data: Any, *, now: dt.datetime | None = None, whole_life: bool = False
) -> list[str]:
    """Validate one parsed teacher-read record. Empty list means clean and settled."""
    faults: list[str] = []
    if not isinstance(data, dict):
        return [f"{page}: record must be a JSON object"]
    ref_now = _utc_now(now)
    extra = set(data) - RECORD_ALLOWED_KEYS
    missing = RECORD_REQUIRED_KEYS - set(data)
    if missing:
        faults.append(f"{page}: record missing required field(s): {', '.join(sorted(missing))}")
    if extra:
        faults.append(f"{page}: record has unknown field(s): {', '.join(sorted(extra))}")
    if data.get("page") != page:
        faults.append(f"{page}: record 'page' field is {data.get('page')!r}, expected {page!r}")

    fp = data.get("fingerprint")
    if normalize_fingerprint(fp) is None:
        faults.append(f"{page}: 'fingerprint' must be a canonical sha256-b64:... or 64-char hex digest")

    tutor_sha = data.get("tutor_sha256")
    if not isinstance(tutor_sha, str) or not SHA256_RE.fullmatch(tutor_sha):
        faults.append(f"{page}: 'tutor_sha256' must be a 64-char lowercase SHA-256 hex string")

    if "plan_sha256" in data:
        plan_sha = data["plan_sha256"]
        if not isinstance(plan_sha, str) or not SHA256_RE.fullmatch(plan_sha):
            faults.append(f"{page}: 'plan_sha256' must be a 64-char lowercase SHA-256 hex string")

    if "sound_sha256" in data and normalize_fingerprint(data["sound_sha256"]) is None:
        faults.append(
            f"{page}: 'sound_sha256' must be a canonical sha256-b64:... or 64-char hex digest"
        )

    if "sound_check_run" in data:
        scr = data["sound_check_run"]
        if not isinstance(scr, dict):
            faults.append(f"{page}: 'sound_check_run' must be an object with 'run_id' and 'runner'")
        else:
            rid = scr.get("run_id")
            rnr = scr.get("runner")
            if not isinstance(rid, str) or not SOUND_RUN_ID_RE.fullmatch(rid.strip()):
                faults.append(f"{page}: 'sound_check_run.run_id' must be an 8-128 char identifier")
            if not isinstance(rnr, str) or not rnr.strip():
                faults.append(f"{page}: 'sound_check_run.runner' must be a non-empty string")

    response = data.get("response")
    if not isinstance(response, str) or not response.strip():
        faults.append(f"{page}: a non-empty response from Neon is required")
    elif sha256_bytes(response.encode("utf-8")) != data.get("response_sha256"):
        faults.append(f"{page}: response_sha256 does not match Neon's answer")

    if "task" in data:
        names = data["task"]
        answers = sum(bool(line.strip()) for line in response.split("\n")) if isinstance(response, str) else 0
        if not isinstance(names, list) or not 1 <= len(names) <= answers or not all(
            isinstance(name, str) and name.strip() for name in names
        ):
            faults.append(f"{page}: 'task' must list the runs that gave the answers, from one name to one per answer")

    if "response_sha256" in data:
        resp_sha = data["response_sha256"]
        if not isinstance(resp_sha, str) or not SHA256_RE.fullmatch(resp_sha):
            faults.append(f"{page}: 'response_sha256' must be a 64-char lowercase SHA-256 hex string")

    if "must_count" in data:
        mc = data["must_count"]
        if type(mc) is not int or mc < 0:
            faults.append(f"{page}: 'must_count' must be a non-negative integer, got {mc!r}")

    if "before_fingerprint" in data and normalize_fingerprint(data["before_fingerprint"]) is None:
        faults.append(
            f"{page}: 'before_fingerprint' must be a canonical sha256-b64:... or 64-char hex digest"
        )

    from lu_machinery.review.model_catalog import load_model_catalog

    models = load_model_catalog()["models"]
    for role_key in ("writer", "editor", "reviewer"):
        if role_key in data:
            role_val = data[role_key]
            if not isinstance(role_val, str) or not role_val.strip():
                faults.append(f"{page}: '{role_key}' must be a non-empty string")
            elif role_val not in models:
                faults.append(f"{page}: '{role_key}' needs an exact model ID from the catalogue")

    raw_writer = data.get("writer")
    raw_editor = data.get("editor")
    raw_reviewer = data.get("reviewer")
    writer_val = raw_writer if isinstance(raw_writer, str) else ""
    editor_val = raw_editor if isinstance(raw_editor, str) else ""
    reviewer_val = raw_reviewer if isinstance(raw_reviewer, str) else ""
    if reviewer_val in models:
        reviewer = models[reviewer_val]
        if reviewer["lifecycle"] != "active" or "ukrainian_review" not in reviewer["roles"]:
            faults.append(f"{page}: reviewer {reviewer_val!r} is not active for Ukrainian review")
        for role, actor in (("writer", writer_val), ("editor", editor_val)):
            if actor in models and models[actor]["family"] == reviewer["family"]:
                faults.append(f"{page}: reviewer {reviewer_val!r} belongs to the {role}'s family")

    if "recordings_checked" in data and type(data["recordings_checked"]) is not bool:
        faults.append(f"{page}: 'recordings_checked' must be a boolean")

    if "about_plan" in data:
        ap = data["about_plan"]
        if not isinstance(ap, list) or not all(isinstance(x, str) for x in ap):
            faults.append(f"{page}: 'about_plan' must be a list of strings")

    if "owner_question" in data and type(data["owner_question"]) is not bool:
        faults.append(f"{page}: 'owner_question' must be a boolean")

    if "recorded_at" in data:
        rec_ts = parse_utc_timestamp(data["recorded_at"])
        if rec_ts is None:
            faults.append(f"{page}: 'recorded_at' must be an ISO-8601 UTC timestamp (YYYY-MM-DDTHH:MM:SSZ)")
        elif _is_future_ts(rec_ts, ref_now):
            faults.append(f"{page}: 'recorded_at' ({data['recorded_at']}) is in the future")

    if "step_timestamps" in data:
        sts = data["step_timestamps"]
        if not isinstance(sts, dict):
            faults.append(f"{page}: 'step_timestamps' must be a JSON object mapping step_id -> UTC timestamp")
        else:
            for sid, ts_val in sorted(sts.items()):
                if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9_]+", sid):
                    faults.append(f"{page}: 'step_timestamps' has invalid step id {sid!r}")
                    continue
                parsed_ts = parse_utc_timestamp(ts_val)
                if parsed_ts is None:
                    faults.append(f"{page}: 'step_timestamps[{sid}]' must be an ISO-8601 UTC timestamp")
                elif _is_future_ts(parsed_ts, ref_now):
                    faults.append(f"{page}: 'step_timestamps[{sid}]' ({ts_val}) is in the future")

    model = data.get("model")
    if whole_life:
        if not isinstance(model, str) or model not in models:
            faults.append(f"{page}: name the fresh reader with a model ID from the catalogue")
        elif model in (writer_val, editor_val):
            faults.append(f"{page}: the fresh reader cannot be the writer")
        if not isinstance(response, str) or len(response.strip().splitlines()) != 1 or "before_fingerprint" in data:
            faults.append(f"{page}: give one answer from the fresh reader of the whole page")
        if any(isinstance(field, dict) and "final_read" in field for field in (data.get("verdicts"), data.get("step_timestamps"))):
            faults.append(f"{page}: leave final_read to the review of record on the exact commit")
    elif not isinstance(model, str) or model not in KNOWN_MODELS:
        faults.append(
            f"{page}: 'model' must be one of {', '.join(sorted(KNOWN_MODELS))}, got {model!r}"
        )
    else:
        if model == STAND_IN_TEACHER_MODEL and not any(
            _actor_matches(TEACHER_MODEL, actor) for actor in (writer_val, editor_val)
        ):
            faults.append(
                f"{page}: {model!r} may read as the teacher only when {TEACHER_MODEL!r} "
                "is the recorded writer or editor"
            )
        if writer_val.strip() and _actor_matches(model, writer_val):
            faults.append(
                f"{page}: teacher reader model {model!r} cannot also be the writer ({writer_val!r})"
            )
        if editor_val.strip() and _actor_matches(model, editor_val):
            faults.append(
                f"{page}: teacher reader model {model!r} cannot also be the editor ({editor_val!r})"
            )

    date_val = data.get("date")
    if not isinstance(date_val, str) or not DATE_RE.fullmatch(date_val):
        faults.append(f"{page}: 'date' must be YYYY-MM-DD, got {date_val!r}")
    else:
        try:
            parsed_date = dt.date.fromisoformat(date_val)
        except ValueError:
            faults.append(f"{page}: 'date' is not a valid calendar date: {date_val!r}")
        else:
            if _is_future_date(parsed_date, ref_now):
                faults.append(f"{page}: 'date' ({date_val}) is in the future")

    could = data.get("could_count")
    if type(could) is not int or could < 0:
        faults.append(f"{page}: 'could_count' must be a non-negative integer, got {could!r}")

    must = data.get("must")
    has_repaired_must = False
    if not isinstance(must, list):
        faults.append(f"{page}: 'must' must be a list")
    else:
        if "must_count" in data and type(data["must_count"]) is int and data["must_count"] != len(must):
            faults.append(
                f"{page}: 'must_count' ({data['must_count']}) does not match len(must) ({len(must)}); "
                "points from Neon's answer may not be dropped"
            )
        for idx, item in enumerate(must, 1):
            if not isinstance(item, dict):
                faults.append(f"{page}: MUST #{idx} must be an object")
                continue
            bad_keys = set(item) - MUST_ALLOWED_KEYS
            if bad_keys:
                faults.append(f"{page}: MUST #{idx} has unknown field(s): {', '.join(sorted(bad_keys))}")
            place = item.get("place")
            issue = item.get("issue")
            status = item.get("status")
            proof = item.get("proof")
            if not isinstance(place, str) or not place.strip():
                faults.append(f"{page}: MUST #{idx} needs a non-empty 'place'")
            if not isinstance(issue, str) or not issue.strip():
                faults.append(f"{page}: MUST #{idx} needs a non-empty 'issue'")
            if status == "repaired":
                has_repaired_must = True
                proof_err = _validate_concrete_proof(proof)
                if proof_err is not None:
                    faults.append(f"{page}: MUST #{idx} is repaired without concrete proof ({proof_err})")
                continue
            if status == "declined":
                proof_err = _validate_concrete_proof(proof)
                if proof_err is not None:
                    faults.append(f"{page}: MUST #{idx} is declined without concrete proof ({proof_err})")
            else:
                faults.append(
                    f"{page}: MUST #{idx} is open (status={status!r}): {issue or 'unnamed'}"
                )
    if has_repaired_must:
        before_fp = normalize_fingerprint(data.get("before_fingerprint"))
        curr_fp = normalize_fingerprint(fp)
        if before_fp is None:
            faults.append(
                f"{page}: record has repaired MUST item(s) without 'before_fingerprint' proving the page changed"
            )
        elif curr_fp is not None and before_fp == curr_fp:
            faults.append(
                f"{page}: record has repaired MUST item(s) but 'before_fingerprint' equals current fingerprint (page unchanged)"
            )
        sts = data.get("step_timestamps")
        reread_raw = sts.get("teacher_reread") if isinstance(sts, dict) else None
        reread_ts = parse_utc_timestamp(reread_raw)
        if reread_ts is None:
            faults.append(
                f"{page}: record has repaired MUST item(s) without an explicit 'step_timestamps.teacher_reread' UTC timestamp proving a second teacher reading of the changed text"
            )
        else:
            read_raw = (sts.get("teacher_read") if isinstance(sts, dict) else None) or data.get("recorded_at")
            read_ts = parse_utc_timestamp(read_raw)
            if read_ts is not None and reread_ts <= read_ts:
                faults.append(
                    f"{page}: 'step_timestamps.teacher_reread' ({reread_raw}) must follow 'teacher_read'"
                )
    return faults


def validate_owner_read_data(
    page: str,
    data: Any,
    *,
    allowed_identities: frozenset[str] = DEFAULT_OWNER_IDENTITIES,
    now: dt.datetime | None = None,
) -> list[str]:
    """Validate an ``owner_read`` record against an explicit owner allowlist; all other identities are refused."""
    faults: list[str] = []
    if not isinstance(data, dict):
        return [f"{page}: owner_read record must be a JSON object"]
    ref_now = _utc_now(now)
    extra = set(data) - OWNER_READ_ALLOWED_KEYS
    missing = OWNER_READ_REQUIRED_KEYS - set(data)
    if missing:
        faults.append(f"{page}: owner_read record missing required field(s): {', '.join(sorted(missing))}")
    if extra:
        faults.append(f"{page}: owner_read record has unknown field(s): {', '.join(sorted(extra))}")
    if data.get("page") != page:
        faults.append(f"{page}: owner_read 'page' field is {data.get('page')!r}, expected {page!r}")
    if normalize_fingerprint(data.get("fingerprint")) is None:
        faults.append(f"{page}: owner_read 'fingerprint' must be a canonical sha256-b64:... or 64-char hex digest")
    if "sound_sha256" in data and normalize_fingerprint(data["sound_sha256"]) is None:
        faults.append(
            f"{page}: owner_read 'sound_sha256' must be a canonical sha256-b64:... or 64-char hex digest"
        )
    approver = data.get("approved_by")
    if not isinstance(approver, str) or not approver.strip():
        faults.append(f"{page}: owner_read 'approved_by' must be a non-empty owner identity")
    elif approver.strip().lower() not in allowed_identities:
        faults.append(
            f"{page}: owner_read 'approved_by'={approver!r} is not in the allowed owner identities "
            f"({', '.join(sorted(allowed_identities))}); an agent or unrecognized identity can never satisfy owner_read"
        )
    rec_ts = parse_utc_timestamp(data.get("recorded_at"))
    if rec_ts is None:
        faults.append(f"{page}: owner_read 'recorded_at' must be an ISO-8601 UTC timestamp (YYYY-MM-DDTHH:MM:SSZ)")
    elif _is_future_ts(rec_ts, ref_now):
        faults.append(f"{page}: owner_read 'recorded_at' ({data.get('recorded_at')}) is in the future")
    source = data.get("source")
    if _parse_github_comment_url(source) is None:
        faults.append(
            f"{page}: owner_read 'source' must be one full GitHub comment URL "
            "(https://github.com/learn-ukrainian/learn-ukrainian.github.io/(issues|pull)/N#issuecomment-ID or /pull/N#discussion_rID)"
        )
    if "note" in data and not isinstance(data["note"], str):
        faults.append(f"{page}: owner_read 'note' must be a string")
    return faults


def live_check_path(page: str, root: Path = ROOT) -> Path:
    validate_page_name(page)
    return root / RECORDS_DIR_REL / LIVE_CHECKS_SUBDIR / f"{page}.json"


def validate_live_check_data(
    page: str, data: Any, *, now: dt.datetime | None = None
) -> list[str]:
    """Validate a ``live_check`` proof record (public address, UTC time after publication, seen page fingerprint)."""
    faults: list[str] = []
    if not isinstance(data, dict):
        return [f"{page}: live_check record must be a JSON object"]
    ref_now = _utc_now(now)
    extra = set(data) - LIVE_CHECK_ALLOWED_KEYS
    missing = LIVE_CHECK_REQUIRED_KEYS - set(data)
    if missing:
        faults.append(f"{page}: live_check record missing required field(s): {', '.join(sorted(missing))}")
    if extra:
        faults.append(f"{page}: live_check record has unknown field(s): {', '.join(sorted(extra))}")
    if data.get("page") != page:
        faults.append(f"{page}: live_check 'page' field is {data.get('page')!r}, expected {page!r}")
    url = data.get("url")
    if not isinstance(url, str) or not url.startswith("https://"):
        faults.append(f"{page}: live_check 'url' must be a public https:// address, got {url!r}")
    checked_ts = parse_utc_timestamp(data.get("checked_at"))
    if checked_ts is None:
        faults.append(f"{page}: live_check 'checked_at' must be an ISO-8601 UTC timestamp (YYYY-MM-DDTHH:MM:SSZ)")
    elif _is_future_ts(checked_ts, ref_now):
        faults.append(f"{page}: live_check 'checked_at' ({data.get('checked_at')}) is in the future")
    if normalize_fingerprint(data.get("fingerprint")) is None:
        faults.append(f"{page}: live_check 'fingerprint' must be a canonical sha256-b64:... or 64-char hex digest")
    if "checked_by" in data and (not isinstance(data["checked_by"], str) or not data["checked_by"].strip()):
        faults.append(f"{page}: live_check 'checked_by' must be a non-empty string")
    if "note" in data and not isinstance(data["note"], str):
        faults.append(f"{page}: live_check 'note' must be a string")
    return faults


def record_live_check(
    page: str,
    *,
    url: str,
    checked_at: str,
    fingerprint: str | None = None,
    checked_by: str | None = None,
    note: str | None = None,
    root: Path = ROOT,
    dist: Path | None = None,
    allow_preview: bool = False,
) -> tuple[Path, list[str]]:
    """Write ``plans/teacher-reads/live-checks/<page>.json`` recording the live public page check."""
    validate_page_name(page)
    resolved_fp = (
        normalize_fingerprint(fingerprint)
        if fingerprint is not None
        else extract_page_content(page, root=root, dist=dist, allow_preview=allow_preview).fingerprint
    )
    record: dict[str, Any] = {
        "page": page,
        "url": url.strip(),
        "checked_at": checked_at.strip(),
        "fingerprint": resolved_fp or (fingerprint or ""),
    }
    if checked_by:
        record["checked_by"] = checked_by.strip()
    if note:
        record["note"] = note.strip()
    faults = validate_live_check_data(page, record)
    dest = live_check_path(page, root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest, faults


def record_owner_read(
    page: str,
    *,
    approved_by: str,
    recorded_at: str,
    source: str,
    note: str | None = None,
    sound_sha256: str | None = None,
    allowed_identities: frozenset[str] = DEFAULT_OWNER_IDENTITIES,
    root: Path = ROOT,
    dist: Path | None = None,
    allow_preview: bool = False,
) -> tuple[Path, list[str]]:
    """Write ``plans/teacher-reads/owner-reads/<page>.json`` bound to the page's current fingerprint and sound hash."""
    validate_page_name(page)
    content = extract_page_content(page, root=root, dist=dist, allow_preview=allow_preview)
    record: dict[str, Any] = {
        "page": page,
        "fingerprint": content.fingerprint,
        "approved_by": approved_by.strip(),
        "recorded_at": recorded_at.strip(),
        "source": source.strip(),
    }
    resolved_sound_sha = sound_sha256.strip() if sound_sha256 else _a1_sound_sha_for_page(page, root)
    if resolved_sound_sha:
        record["sound_sha256"] = resolved_sound_sha
    if note:
        record["note"] = note.strip()
    faults = validate_owner_read_data(page, record, allowed_identities=allowed_identities)
    dest = owner_read_path(page, root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dest, faults


def record_reading(
    page: str,
    *,
    model: str,
    tutor_sha256: str,
    date_str: str,
    could_count: int,
    must: list[dict[str, Any]],
    read_fingerprint: str | None = None,
    before_fingerprint: str | None = None,
    before_text: list[Path] | None = None,
    before_plan: Path | None = None,
    plan_sha256: str | None = None,
    sound_sha256: str | None = None,
    sound_check_run: dict[str, str] | None = None,
    response: str | None = None,
    verdicts: dict[str, str] | None = None,
    must_count: int | None = None,
    writer: str | None = None,
    editor: str | None = None,
    reviewer: str | None = None,
    about_plan: list[str] | None = None,
    owner_question: bool = False,
    recorded_at: str | None = None,
    step_timestamps: dict[str, str] | None = None,
    task: list[str] | None = None,
    root: Path = ROOT,
    dist: Path | None = None,
    allow_preview: bool = False,
    drop_waiting: bool = True,
) -> tuple[Path, list[str]]:
    """Write ``plans/teacher-reads/<page>.json`` bound to the exact fingerprint that the teacher read."""
    validate_page_name(page)
    whole_life = new_life(page, root)
    if whole_life:
        from lu_machinery.review.model_catalog import canonical_model_id

        canonical_model = canonical_model_id(model) or model
        editor = editor or writer
    else:
        canonical_model = normalize_model(model)
    content = extract_page_content(
        page, root=root, dist=dist, allow_preview=allow_preview
    )
    if read_fingerprint is not None:
        norm_read = normalize_fingerprint(read_fingerprint)
        if norm_read is None:
            raise ValueError(f"Invalid --read-fingerprint {read_fingerprint!r}")
        if norm_read != content.fingerprint:
            raise ValueError(
                f"{page}: text changed after teacher reading (read={norm_read[:18]}, current={content.fingerprint[:18]}); "
                "run a second teacher reading on the current page before recording"
            )
    resolved_plan_sha = (
        plan_sha256.strip().lower()
        if plan_sha256
        else sha256_bytes(build_plan_packet(page, root=root).encode("utf-8"))
    )
    resolved_sound_sha = sound_sha256.strip() if sound_sha256 else _a1_sound_sha_for_page(page, root)
    resolved_sound_run = sound_check_run if sound_check_run is not None else _a1_sound_run_for_page(page, root)
    record: dict[str, Any] = {
        "page": page,
        "fingerprint": content.fingerprint,
        "tutor_sha256": tutor_sha256.strip().lower(),
        "plan_sha256": resolved_plan_sha,
        "model": canonical_model,
        "date": date_str,
        "recordings_checked": False,
        "could_count": could_count,
        "about_plan": list(about_plan or []),
        "must": [dict(m) if isinstance(m, dict) else m for m in must],
    }
    if resolved_sound_sha:
        record["sound_sha256"] = resolved_sound_sha
    if resolved_sound_run:
        record["sound_check_run"] = dict(resolved_sound_run)
    if response is not None:
        record["response"] = response
        record["response_sha256"] = sha256_bytes(response.encode("utf-8"))
    if verdicts:
        record["verdicts"] = verdicts
    if response:
        answers = _read_answers(response)
        record["must_count"] = sum(len(a["must"]) for a in answers)
        if before_plan is not None:
            packet = before_plan.read_bytes()
            if not packet.strip() or sha256_bytes(packet) != answers[0].get("plan_sha256"):
                raise ValueError("--before-plan must match the first answer's plan_sha256")
            record["before_plan"] = packet.decode("utf-8")
    if before_fingerprint:
        record["before_fingerprint"] = before_fingerprint.strip()
    if writer:
        record["writer"] = writer.strip()
    if editor:
        record["editor"] = editor.strip()
    if reviewer:
        record["reviewer"] = reviewer.strip()
    if owner_question:
        record["owner_question"] = True
    if recorded_at:
        record["recorded_at"] = recorded_at.strip()
    if step_timestamps:
        record["step_timestamps"] = dict(step_timestamps)
    if task:
        record["task"] = list(task)
    faults = validate_record_data(page, record, whole_life=whole_life)
    originals = {}
    for path in before_text or []:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
        lines = snapshot.get("lines") if isinstance(snapshot, dict) else None
        if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
            raise ValueError("--before-text needs the original read-*.json file from prepare")
        rendered = snapshot.get("rendered")
        if not isinstance(rendered, str):
            raise ValueError("--before-text needs the original rendered text")
        originals[_fingerprint_payload(page, lines)] = (_quote_text("\n".join(lines)), _quote_text(rendered))
    faults.extend(_check_answers(page, record, root, content, originals,
                                  dist=dist or root / "site/dist", allow_preview=allow_preview))
    if must_count is not None and record.get("must_count") != must_count:
        faults.append(f"{page}: supplied must_count differs from the answer")
    dest = record_path(page, root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if drop_waiting and not faults:
        wpath = waiting_path(root)
        if wpath.is_file():
            waiting = json.loads(wpath.read_text(encoding="utf-8"))
            if isinstance(waiting, dict) and page in waiting:
                del waiting[page]
                wpath.write_text(
                    json.dumps(dict(sorted(waiting.items())), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
    return dest, faults


def _load_json_dict(path: Path, label: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return None, f"{label}: unreadable JSON ({exc})"
    if not isinstance(parsed, dict):
        return None, f"{label}: expected a JSON object"
    return parsed, None


def _parse_waiting(raw: dict[str, Any]) -> tuple[dict[str, str], list[str]]:
    waiting: dict[str, str] = {}
    faults: list[str] = []
    for key, val in raw.items():
        if not isinstance(key, str) or not PAGE_RE.fullmatch(key):
            faults.append(f"before-check.json: invalid page key {key!r}")
            continue
        norm = normalize_fingerprint(val)
        if norm is None:
            faults.append(
                f"before-check.json: {key} baseline fingerprint must be sha256-b64:... or 64-char hex"
            )
            continue
        waiting[key] = norm
    return waiting, faults


def _page_requires_owner_read(
    page: str, workflow_data: dict[str, Any] | None, rec: dict[str, Any] | None
) -> bool:
    """Return True when ``owner_read`` is required for this exact page under its workflow."""
    if not isinstance(workflow_data, dict):
        return False
    steps = workflow_data.get("steps")
    if not isinstance(steps, list):
        return False
    for step in steps:
        if (
            isinstance(step, dict)
            and step.get("id") == "owner_read"
            and step.get("required_for_publish") is True
        ):
            applies = step.get("applies_to")
            if not isinstance(applies, dict):
                return True
            lessons = applies.get("lessons")
            if isinstance(lessons, list):
                m = re.fullmatch(r"a1/lesson-(\d+)", page)
                if m and int(m.group(1)) in lessons:
                    return True
            if applies.get("when_open_question") is True and isinstance(rec, dict):
                if rec.get("owner_question") is True:
                    return True
                about = rec.get("about_plan")
                if isinstance(about, list) and any(isinstance(x, str) and x.strip() for x in about):
                    return True
            return False
    return False


_FRONTMATTER_RE = re.compile(r"^\ufeff?---\r?\n(.*?)\r?\n---(?:\r?\n|$)", re.DOTALL)


def _mdx_frontmatter_is_published(text: str) -> bool:
    """Return True only when an MDX source has valid dict frontmatter not marked draft."""
    match = _FRONTMATTER_RE.match(text)
    if match is None:
        return False
    try:
        frontmatter = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return False
    if not isinstance(frontmatter, dict):
        return False
    draft = frontmatter.get("draft")
    return draft is None or draft is False


def _missing_writer_fault(
    page: str, record: dict[str, Any], *, root: Path, base_ref: str, goes_public: bool
) -> str | None:
    """Keep a legacy reading only while the identical record covers the same public edition."""
    if "writer" in record:
        return None  # validate_record_data checks the model ID and independence.
    previous, err = _git_json_at_ref(root, base_ref, (RECORDS_DIR_REL / f"{page}.json").as_posix())
    if err:
        return err
    if page == "a1/index" and previous == record:
        entrance, err = _git_text_at_ref(root, base_ref, A1_ENTRANCE_PAGE_REL.as_posix())
        if err:
            return err
        goes_public = entrance is None
    if goes_public or previous != record:
        return f"{page}: record the writer with --writer so the teacher reading can be checked for independence"
    return None


def _is_existing_public_old_course_correction(
    page: str,
    *,
    root: Path,
    base_ref: str | None,
    base_waiting: dict[str, str],
) -> tuple[bool, str | None]:
    """Allow corrections to already-public pages of the old course until ``plans/workflow/<level>.json`` exists.

    An A2, B1 or B2 page that was already public on ``base_ref`` (present in ``before-check.json``,
    or carrying both an existing teacher-read record and a published non-draft MDX source at
    ``site/src/content/docs/<page>.mdx`` there) is checked like ``bio`` and ``hist``: it
    requires a matching Gemini Neon teacher reading record, while any new page of these levels stays
    refused. Without ``base_ref`` this fails closed.
    """
    if page.split("/", 1)[0] not in OLD_COURSE_KINDS or base_ref is None or not PAGE_RE.fullmatch(page):
        return False, None
    if page in base_waiting:
        return True, None
    rec_rel = (RECORDS_DIR_REL / f"{page}.json").as_posix()
    base_rec, base_err = _git_json_at_ref(root, base_ref, rec_rel)
    if base_err is not None:
        return False, base_err
    if base_rec is None:
        return False, None
    mdx_rel = (DOCS_CONTENT_DIR_REL / f"{page}.mdx").as_posix()
    base_mdx, mdx_err = _git_text_at_ref(root, base_ref, mdx_rel)
    if mdx_err is not None:
        return False, mdx_err
    if base_mdx is None:
        return False, None
    return _mdx_frontmatter_is_published(base_mdx), None


def _matches_story_baseline(content: PageContent, baseline: str, previous: dict[str, Any]) -> bool:
    lines: list[str] = []
    _walk_story_json(previous, "", lines)
    if tuple(lines) != content.lines:
        return False
    if baseline != _fingerprint_payload(content.page, lines):
        previous.pop("whats_new", None)
        lines.clear()
        _walk_story_json(previous, "", lines)
        if baseline != _fingerprint_payload(content.page, lines):
            return False
    return True


def _unchanged_story(content: PageContent, baseline: str, root: Path, base_ref: str) -> bool:
    """The original waiting list excluded announcements and picture bytes. Compare those with Git."""
    src = story_source_path(content.page, root).relative_to(root)
    previous, error = _git_json_at_ref(root, base_ref, src.as_posix())
    if error or previous is None or not _matches_story_baseline(content, baseline, previous):
        return False
    paths = [str(src.parent / item.rsplit(":", 1)[0]) for item in content.pictures]
    return not paths or subprocess.run(
        ["git", "--literal-pathspecs", "diff", "--quiet", base_ref, "--", *paths],
        cwd=root, timeout=30, check=False,
    ).returncode == 0


# What scripts/yaml_activities.py writes for the exercises it learned to repair. The frozen form held
# the words in a child that Astro made static (#14692). The button language could be missing (#14702).
_UI_LANGUAGE = r"(?: isUkrainian=\{(?P<%s>true|false)\})?"
_EXERCISE_RE = re.compile(
    r"^<MarkTheWords client:only='react'" + _UI_LANGUAGE % "frozen_ui" + r">\n"
    r"  <MarkTheWordsActivity(?P<words> instruction=\"(?P<instruction>[^\"\n]*)\" text=\"(?P<text>[^\"\n]*)\")"
    r" correctWords=\{JSON\.parse\(`(?P<answers>[^`\n]*)`\)\} />\n</MarkTheWords>$"
    r"|^<MarkTheWords client:only='react'" + _UI_LANGUAGE % "mark_ui" + r"(?P<mark> instruction=.*) />$"
    r"|^<Unjumble client:only='react'(?P<order> .*?)" + _UI_LANGUAGE % "order_ui" + r" />$",
    re.MULTILINE,
)
_FROZEN_IMPORT = "import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';\n"


def _exercise_forms(mdx: str) -> tuple[str, list[tuple[str, dict[str, Any], dict[str, Any] | None]]]:
    """Return a page source with these exercises in one form, and what each one looked like before:
    its component, its button language as a prop and, if they were frozen, its words as props."""
    forms: list[tuple[str, dict[str, Any], dict[str, Any] | None]] = []

    def one_form(match: re.Match[str]) -> str:
        name = "Unjumble" if match["order"] is not None else "MarkTheWords"
        language = match["frozen_ui"] or match["mark_ui"] or match["order_ui"]
        props, frozen_words = match["mark"] or match["order"], None
        if match["words"] is not None:
            props = f"{match['words']} answers={{JSON.parse(`{match['answers']}`)}}"
            frozen_words = {key: html.unescape(match[key]) for key in ("instruction", "text")}
            frozen_words["answers"] = json.loads(match["answers"])
        forms.append((name, {"isUkrainian": language == "true"} if language else {}, frozen_words))
        return f"<{name} client:only='react'{props} />"

    return _EXERCISE_RE.sub(one_form, mdx.replace(_FROZEN_IMPORT, "")), forms


def _beyond_repair(moved: list[str], *, root: Path, base_ref: str) -> str | None:
    """Return why entries may not move together with the other changed files, or None.

    The list is closed: the page files of the moved entries, the waiting list and the manifest of hashes.
    So lesson text, activity sources, site code and this check itself equal the base.
    """
    changed = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", base_ref, "--"],
        cwd=root, capture_output=True, text=True, timeout=30, check=False,
    )
    if changed.returncode != 0:
        return f"cannot compare with {base_ref}"
    allowed = {(DOCS_CONTENT_DIR_REL / f"{page}.mdx").as_posix() for page in moved} | {
        (RECORDS_DIR_REL / WAITING_FILENAME).as_posix(),
        "curriculum/l2-uk-en/curriculum_manifest.sha256.json",
    }
    others = sorted(set(changed.stdout.split("\0")) - allowed - {""})
    return f"the same change also touches {', '.join(others[:3])}" if others else None


def _repair_refusal(page: str, baseline: str, *, root: Path, base_ref: str, dist: Path | None) -> str | None:
    """Return why the fingerprint of a pre-check page may not move, or None for a proven repair.

    ``_beyond_repair`` has shown that everything else equals the base. Proven means here: the page source
    equals the base except for the form of a repaired exercise, so its words and answers are the same; the
    built exercise has those same words; and the built page with the repair undone still has the old
    fingerprint. Without ``dist`` the built page is left to the Frontend job, which also
    compares the new entry with it.
    """
    mdx_rel = (DOCS_CONTENT_DIR_REL / f"{page}.mdx").as_posix()
    base_mdx, err = _git_text_at_ref(root, base_ref, mdx_rel)
    if base_mdx is None:
        return err or f"{mdx_rel} is not on the base"
    try:
        base_source, forms = _exercise_forms(base_mdx)
        if _exercise_forms((root / mdx_rel).read_text(encoding="utf-8"))[0] != base_source:
            return f"{mdx_rel} changes more than the form of an exercise"
        if dist is None:
            return None
        raw_html = built_html_path(page, dist).read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        return f"cannot read the page ({exc})"

    def before(island: Tag, props: dict[str, Any]) -> dict[str, Any]:
        if not forms or f'"name":"{forms[0][0]}"' not in str(island.get("opts") or ""):
            return props
        name, language, frozen_words = forms.pop(0)
        words = {k: v for k, v in props.items() if k != "isUkrainian" or not isinstance(v, bool)}
        if frozen_words is not None:
            if words != frozen_words:
                return props
            words = {}
        return language | words if name == "MarkTheWords" else words | language

    lines, _ = _extract_html_main_fast(raw_html, before)
    if forms or _fingerprint_payload(page, lines) != baseline:
        return "the built page changes more than the form of an exercise"
    return None


def _proof_body(text: str) -> tuple[str, set[str]]:
    body = LESSON_HEADER_LINE_RE.sub("", text).strip() or text
    return _clean_space(body), {_clean_space(line) for line in body.splitlines() if line.strip()}


def _open_owner_lines(notes: str) -> list[str]:
    """Read each line alone. A line about the owner is open until it has a settled form."""
    found = []
    for number, raw in enumerate(notes.splitlines(), 1):
        line = _clean_space(MARKDOWN_MARK_RE.sub(" ", raw)).casefold()
        # A line under four words that names the owner is a title such as "For the owner".
        asks = OWNER_RE.search(line) and (OWNER_ASKING_RE.search(line) or len(line.split()) < 4)
        if UNCHECKED_BOX_RE.search(raw) or (asks and not OWNER_SETTLED_RE.search(line)):
            found.append(f"line {number}: “{raw.strip()}”")
    return found


def check_all(
    *,
    root: Path = ROOT,
    dist: Path | None = None,
    no_dist: bool = False,
    base_ref: str | None = "origin/main",
    issue_data: dict[str, Any] | None = None,
    pr_data: dict[str, Any] | None = None,
    now: dt.datetime | None = None,
    verify_comments: bool = False,
    comment_fetcher: Callable[[str], dict[str, Any]] | None = None,
    pull_request: int | None = None,
) -> tuple[list[str], int]:
    """Run the CI teacher-read, workflow and open-condition gate. Returns (faults, page_count)."""
    faults: list[str] = []
    ref_now = _utc_now(now)
    records_dir = root / RECORDS_DIR_REL
    wpath = waiting_path(root)
    waiting_rel = (RECORDS_DIR_REL / WAITING_FILENAME).as_posix()

    faults.extend(
        check_workflows(
            root=root,
            base_ref=base_ref,
            verify_comments=verify_comments,
            comment_fetcher=comment_fetcher,
        )
    )
    if issue_data is not None or pr_data is not None:
        faults.extend(check_open_conditions(issue_data=issue_data, pr_data=pr_data))

    waiting: dict[str, str] = {}
    if wpath.is_file():
        raw_waiting, err = _load_json_dict(wpath, waiting_rel)
        if err:
            faults.append(err)
        elif raw_waiting is not None:
            waiting, wfaults = _parse_waiting(raw_waiting)
            faults.extend(wfaults)

    base_waiting: dict[str, str] = {}
    if base_ref is not None:
        base_raw, base_err = _git_json_at_ref(root, base_ref, waiting_rel)
        if base_err:
            faults.append(base_err)
        elif base_raw is not None:
            base_waiting = {str(k): normalize_fingerprint(v) or str(v) for k, v in base_raw.items()}
            if wpath.is_file():
                for page in sorted(set(waiting) - set(base_waiting)):
                    faults.append(
                        f"before-check.json: cannot add {page} (list of pre-check public pages may only shrink)"
                    )
                moved = [page for page in sorted(set(waiting) & set(base_waiting)) if waiting[page] != base_waiting[page]]
                exercises = [page for page in moved if not page.startswith("bio/")]
                beyond_repair = _beyond_repair(exercises, root=root, base_ref=base_ref) if exercises else None
                for page in moved:
                    if page.startswith("bio/"):
                        from scripts.review.page_versions import text_repair_refusal

                        # The loop over the pages below compares the new fingerprint with the page itself.
                        refusal = text_repair_refusal(root, page, base_ref)
                    else:
                        refusal = beyond_repair or _repair_refusal(
                            page,
                            base_waiting[page],
                            root=root,
                            base_ref=base_ref,
                            dist=None if no_dist else dist or root / "site/dist",
                        )
                    if refusal is not None:
                        faults.append(
                            f"before-check.json: cannot change baseline fingerprint of {page} ({refusal}); "
                            "run teacher_read.py and record a new teacher reading instead"
                        )

    base_owner_identities: dict[Path, frozenset[str]] = {}
    base_owner_github_logins: dict[Path, frozenset[str]] = {}

    def allowed_owners_for_page(page: str) -> frozenset[str]:
        wf_path = workflow_path_for_page(page, root)
        if wf_path in base_owner_identities:
            return base_owner_identities[wf_path]
        identities = DEFAULT_OWNER_IDENTITIES
        logins = DEFAULT_OWNER_GITHUB_LOGINS
        if base_ref is not None:
            rel = wf_path.relative_to(root).as_posix()
            base_wf, base_err = _git_json_at_ref(root, base_ref, rel)
            if base_err is None and base_wf is not None:
                identities = _owner_identities_from_workflow(base_wf)
                logins = _allowed_github_logins_from_workflow(base_wf)
        elif wf_path.is_file():
            loaded, _ = _load_json_dict(wf_path, wf_path.relative_to(root).as_posix())
            identities = _owner_identities_from_workflow(loaded)
            logins = _allowed_github_logins_from_workflow(loaded)
        base_owner_identities[wf_path] = identities
        base_owner_github_logins[wf_path] = logins
        return identities

    def allowed_github_logins_for_page(page: str) -> frozenset[str]:
        allowed_owners_for_page(page)
        wf_path = workflow_path_for_page(page, root)
        return base_owner_github_logins.get(wf_path, DEFAULT_OWNER_GITHUB_LOGINS)

    records: dict[str, dict[str, Any]] = {}
    owner_reads: dict[str, dict[str, Any]] = {}
    live_checks: dict[str, dict[str, Any]] = {}
    owner_reads_dir = records_dir / OWNER_READS_SUBDIR
    live_checks_dir = records_dir / LIVE_CHECKS_SUBDIR
    if records_dir.is_dir():
        for path in sorted(records_dir.rglob("*.json")):
            if path == wpath:
                continue
            if live_checks_dir in path.parents:
                rel_live_page = path.relative_to(live_checks_dir).with_suffix("").as_posix()
                if not PAGE_RE.fullmatch(rel_live_page):
                    faults.append(
                        f"{path.relative_to(root)}: unexpected live_check path {rel_live_page!r}"
                    )
                    continue
                ldata, lerr = _load_json_dict(path, str(path.relative_to(root)))
                if lerr:
                    faults.append(lerr)
                    continue
                assert ldata is not None
                faults.extend(validate_live_check_data(rel_live_page, ldata, now=ref_now))
                live_checks[rel_live_page] = ldata
                continue
            if owner_reads_dir in path.parents:
                rel_owner_page = path.relative_to(owner_reads_dir).with_suffix("").as_posix()
                if not PAGE_RE.fullmatch(rel_owner_page):
                    faults.append(
                        f"{path.relative_to(root)}: unexpected owner_read path {rel_owner_page!r}"
                    )
                    continue
                odata, oerr = _load_json_dict(path, str(path.relative_to(root)))
                if oerr:
                    faults.append(oerr)
                    continue
                assert odata is not None
                faults.extend(
                    validate_owner_read_data(
                        rel_owner_page,
                        odata,
                        allowed_identities=allowed_owners_for_page(rel_owner_page),
                        now=ref_now,
                    )
                )
                owner_reads[rel_owner_page] = odata
                continue
            rel_page = path.relative_to(records_dir).with_suffix("").as_posix()
            if not PAGE_RE.fullmatch(rel_page):
                faults.append(f"{path.relative_to(root)}: unexpected record path {rel_page!r}")
                continue
            data, err = _load_json_dict(path, str(path.relative_to(root)))
            if err:
                faults.append(err)
                continue
            assert data is not None
            whole_life = new_life(rel_page, root)
            faults.extend(validate_record_data(rel_page, data, now=ref_now, whole_life=whole_life))
            # A staged receipt must name the writer before it can become a legacy record.
            if base_ref is not None and _is_entrance_page(rel_page):
                missing_writer = _missing_writer_fault(rel_page, data, root=root, base_ref=base_ref, goes_public=False)
                if missing_writer:
                    faults.append(missing_writer)
            if not whole_life:
                faults.extend(_check_stand_in_teacher(rel_page, data, root))
            records[rel_page] = data
            if rel_page in waiting:
                faults.append(
                    f"{rel_page}: has a teacher-read record and must be removed from before-check.json"
                )

    workflow_cache: dict[Path, dict[str, Any] | None] = {}
    historical_owner_reads: set[str] = set()
    for rel_owner_page, odata in owner_reads.items():
        wf_path = workflow_path_for_page(rel_owner_page, root)
        if wf_path not in workflow_cache and wf_path.is_file():
            workflow_cache[wf_path], _ = _load_json_dict(wf_path, wf_path.relative_to(root).as_posix())
        owner_step = _workflow_step_map(workflow_cache.get(wf_path) or {}).get("owner_read", {})
        prerequisites = owner_step.get("needs")
        post_publish = (
            owner_step.get("required_for_publish") is False
            and isinstance(prerequisites, list) and "publish" in prerequisites
        )
        if post_publish:
            # Keep an accepted receipt for its own edition. The release checker runs against
            # committed HEAD with base comparison disabled, so use HEAD for this lookup only.
            owner_rel = owner_read_path(rel_owner_page, root).relative_to(root).as_posix()
            prior_owner, err = _git_json_at_ref(root, base_ref or "HEAD", owner_rel)
            if err and base_ref is not None:
                faults.append(err)
            if prior_owner == odata:
                historical_owner_reads.add(rel_owner_page)
        if not verify_comments:
            continue
        owner_page_record = records.get(rel_owner_page)
        times = (owner_page_record or {}).get("step_timestamps")
        if rel_owner_page in historical_owner_reads or _approval_still_counts(
            rel_owner_page, odata, owner_page_record, root=root, base_ref=base_ref,
        ):
            times = None
        src_url = odata.get("source")
        owner_fp = normalize_fingerprint(odata.get("fingerprint"))
        prereq = "publish" if post_publish else "final_read"
        if isinstance(src_url, str) and _parse_github_comment_url(src_url) is not None and owner_fp:
            faults.extend(
                _verify_github_comment_proof(
                    src_url.strip(),
                    required_exact=[rel_owner_page, owner_fp],
                    required_ci=[],
                    allowed_logins=allowed_github_logins_for_page(rel_owner_page),
                    label=f"{rel_owner_page}: owner_read",
                    comment_fetcher=comment_fetcher,
                    after=parse_utc_timestamp(times.get(prereq)) if isinstance(times, dict) else None,
                    after_step="publication" if post_publish else "the final review",
                )
            )

    resolved_dist = dist if dist is not None else root / "site/dist"
    if not no_dist:
        _, dist_route_faults = _discover_dist_pages_and_faults(resolved_dist)
        faults.extend(dist_route_faults)
    pages = public_pages(root, dist=None if no_dist else resolved_dist)

    for page in pages:
        uses_story_json = (
            page.startswith(("bio/", "hist/"))
            and page not in ("bio/index", "hist/index")
            and story_source_path(page, root).is_file()
        )
        page_content = None
        current_fp: str | None = None
        current_recordings: tuple[tuple[str, str], ...] = ()
        if uses_story_json or not no_dist:
            try:
                page_content = extract_page_content(page, root=root, dist=resolved_dist)
                current_fp = page_content.fingerprint
                current_recordings = page_content.recordings
            except (FileNotFoundError, ValueError) as exc:
                faults.append(f"{page}: cannot fingerprint page ({exc})")
                continue

        if (
            page not in waiting
            and page.startswith("a1/")
            and page != "a1/index"
            and not re.fullmatch(r"a1/lesson-\d{2,}", page)
        ):
            faults.append(
                f"{page}: unexpected page under /a1/; only a1/index and a1/lesson-NN pages are permitted"
            )

        bad_seen: set[str] = set()
        if page not in waiting:
            for addr, rec_sha in current_recordings:
                bad_reason = BAD_RECORDING_HASHES.get(rec_sha.lower())
                if bad_reason is not None:
                    bad_seen.add(addr)
                    faults.append(f"{page}: {addr}: {bad_reason}")

        goes_public = False
        if uses_story_json and base_ref is not None:
            base_story, base_err = _git_json_at_ref(
                root, base_ref, story_source_path(page, root).relative_to(root).as_posix()
            )
            if base_err is not None:
                faults.append(base_err)
            goes_public = base_story is None or base_story.get("published") is not True
            if goes_public and page in waiting:
                faults.append(
                    f"{page}: goes from hidden to public and needs every step of its workflow; "
                    "record a teacher reading, which removes the page from before-check.json"
                )

        rec = records.get(page)
        if uses_story_json and base_ref and not goes_public and rec is None and page not in waiting and page_content:
            from scripts.review.page_versions import restored_story_baseline

            baseline = restored_story_baseline(root, page, base_ref)
            if baseline:
                story = json.loads(story_source_path(page, root).read_bytes())
                if story.get("published") is True and (
                    baseline == current_fp or _matches_story_baseline(page_content, baseline, story)
                ):
                    continue
        wf_data: dict[str, Any] | None = None
        page_kind = page.split("/", 1)[0]
        if page not in waiting:
            wf_path = workflow_path_for_page(page, root)
            if not wf_path.is_file():
                if page_kind not in KINDS_WITHOUT_WORKFLOW_YET:
                    old_ok, old_err = _is_existing_public_old_course_correction(
                        page,
                        root=root,
                        base_ref=base_ref,
                        base_waiting=base_waiting,
                    )
                    if old_err:
                        faults.append(old_err)
                    if not old_ok:
                        faults.append(
                            f"{page}: kind has no workflow file at {wf_path.relative_to(root).as_posix()}"
                        )
            else:
                if wf_path not in workflow_cache:
                    loaded_wf, _ = _load_json_dict(wf_path, wf_path.relative_to(root).as_posix())
                    workflow_cache[wf_path] = loaded_wf
                wf_data = workflow_cache[wf_path]
                if wf_data is not None and uses_story_json:
                    wf_data = _life_workflow(page, root, wf_data)
                    if page_kind == "bio" and wf_data.get("version") == 2:
                        faults.extend(_life_checks(page, root, wf_data, goes_public=goes_public))
                    wf_data, due_err = _due_workflow(page, wf_data, root=root, base_ref=base_ref, now=ref_now)
                    if due_err is not None:
                        faults.append(due_err)

        if rec is not None:
            # Workflow lessons already require all three roles below.
            if base_ref is not None and wf_data is None and not _is_entrance_page(page):
                missing_writer = _missing_writer_fault(page, rec, root=root, base_ref=base_ref, goes_public=goes_public)
                if missing_writer:
                    faults.append(missing_writer)
            faults.extend(_check_answers(page, rec, root, page_content, dist=None if no_dist else resolved_dist))
            rec_fp = normalize_fingerprint(rec.get("fingerprint"))
            if current_fp is not None and rec_fp != current_fp:
                faults.append(
                    f"{page}: learner text changed since teacher read on "
                    f"{rec.get('date', '?')} (record={str(rec.get('fingerprint', ''))[:16]}, "
                    f"current={current_fp[:16]}); re-run scripts/review/teacher_read.py"
                )
        elif page in waiting:
            if current_fp is not None and waiting[page] != current_fp:
                if uses_story_json and base_ref and page_content and _unchanged_story(
                    page_content, waiting[page], root, base_ref
                ):
                    continue
                faults.append(
                    f"{page}: learner text changed on a pre-check public page "
                    f"(baseline={waiting[page][:16]}, current={current_fp[:16]}); "
                    "run scripts/review/teacher_read.py and record a teacher reading"
                )
        else:
            faults.append(
                f"{page}: public page has no teacher-read record in plans/teacher-reads/{page}.json"
            )

        # Owner-read gate: any non-waiting lesson page to which owner_read applies needs its own
        # owner_read record bound to the exact current fingerprint (allowlisted owner only).
        a1_match = re.fullmatch(r"a1/lesson-(\d+)", page)
        open_owner_lines: list[str] = []
        if a1_match and page not in waiting:
            nn_pre = a1_match.group(1)
            edit_notes_path = root / A1_COURSE_DIR_REL / "lessons" / f"lesson-{nn_pre}" / "edit-notes.md"
            if edit_notes_path.is_file():
                try:
                    edit_notes_text = edit_notes_path.read_text(encoding="utf-8")
                except OSError:
                    faults.append(f"{page}: cannot read edit-notes.md for owner questions")
                else:
                    open_owner_lines = _open_owner_lines(edit_notes_text)
                    for note_role, note_actor in _extract_edit_notes_roles(edit_notes_text):
                        if isinstance(rec, dict):
                            rec_rev = str(rec.get("reviewer") or "")
                            rec_mod = str(rec.get("model") or "")
                            if rec_rev and _actor_matches(rec_rev, note_actor):
                                faults.append(
                                    f"{page}: edit-notes.md names {note_actor!r} as {note_role}, "
                                    f"which conflicts with reviewer {rec_rev!r}"
                                )
                            if rec_mod and _actor_matches(rec_mod, note_actor):
                                faults.append(
                                    f"{page}: edit-notes.md names {note_actor!r} as {note_role}, "
                                    f"so {rec_mod!r} cannot be the teacher reader"
                                )

        owner_rec = owner_reads.get(page)
        requires_reading = _page_requires_owner_read(page, wf_data, rec)
        if page not in waiting and not requires_reading and isinstance(rec, dict) and rec.get("owner_question") is True:
            faults.append(f"{page}: answer the open question for the owner and clear 'owner_question' before publication")
        needs_owner = (
            page not in waiting
            and not _is_entrance_page(page)
            and (requires_reading or bool(open_owner_lines))
        )
        if needs_owner:
            if owner_rec is None:
                extra_q = (
                    f" (open in edit-notes.md: {'; '.join(open_owner_lines)}. Once answered, end the line with "
                    "“settled: <answer>” and tick any open box. With no question write “Questions for the owner: none”)"
                ) if open_owner_lines else ""
                faults.append(
                    f"{page}: missing owner_read record at "
                    f"plans/teacher-reads/{OWNER_READS_SUBDIR}/{page}.json{extra_q}"
                )
            elif current_fp is not None and normalize_fingerprint(owner_rec.get("fingerprint")) != current_fp:
                faults.append(
                    f"{page}: learner text changed since owner_read on "
                    f"{owner_rec.get('recorded_at', '?')}; owner approval must be refreshed"
                )

        # Workflow lesson records must bind Neon's response hash, point count, and distinct writer/editor/reviewer roles.
        if (
            page not in waiting
            and wf_data is not None
            and not _is_entrance_page(page)
            and isinstance(rec, dict)
        ):
            faults.extend(_check_verdicts(
                page, rec, wf_data, (comment_fetcher or fetch_github_comment) if verify_comments else None,
                functools.partial(
                    _check_publication_review, page, root=root, base_ref=base_ref, pull_request=pull_request
                ) if goes_public and base_ref is not None else None,
            ))
            if "must_count" not in rec:
                faults.append(
                    f"{page}: teacher-read record missing 'must_count' (number of MUST points in Neon's answer)"
                )
            roles: tuple[str, ...] = ("writer", "editor", "reviewer")
            if page_kind == "bio" and wf_data.get("version") == 2:
                roles = ("writer", "editor")
            for role_key in roles:
                if role_key not in rec:
                    faults.append(
                        f"{page}: teacher-read record missing '{role_key}'"
                    )

        # New or edited A1 lessons (not waiting unchanged in before-check.json) must pass the
        # deterministic A1 automatic checks and have a receipt.json with the new sound section.
        a1_receipt_data: dict[str, Any] | None = None
        if a1_match:
            lesson_num = int(a1_match.group(1))
            nn = a1_match.group(1)
            if page not in waiting:
                lesson_dir = root / A1_COURSE_DIR_REL / "lessons" / f"lesson-{nn}"
                all_lessons_dir = root / A1_COURSE_DIR_REL / "lessons"
                for proof_name in ("plan.md", "edit-notes.md"):
                    pfile = lesson_dir / proof_name
                    if not pfile.is_file():
                        continue
                    try:
                        ptext = pfile.read_text(encoding="utf-8")
                    except OSError:
                        continue
                    if proof_name == "plan.md":
                        for lesson_id in re.findall(r"Content: *`?site/src/data/a1/lessons/lesson-(\d+)/lesson\.ts", ptext):
                            if int(lesson_id) != lesson_num:
                                faults.append(f"{page}: plan.md points to the source of lesson {lesson_id}")
                    hdr_match = LESSON_HEADER_RE.search(ptext)
                    if hdr_match and int(hdr_match.group(1)) != lesson_num:
                        faults.append(
                            f"{page}: {proof_name} header names Lesson {hdr_match.group(1)}, not Lesson {lesson_num}"
                        )
                    text, body = _proof_body(ptext)
                    for other in sorted(all_lessons_dir.glob(f"lesson-*/{proof_name}")):
                        if other.parent == lesson_dir or not other.is_file():
                            continue
                        try:
                            other_text, other_body = _proof_body(other.read_text(encoding="utf-8"))
                        except OSError:
                            faults.append(f"{page}: cannot compare with {other.relative_to(root)}")
                            continue
                        if text == other_text or len(body & other_body) > 0.7 * len(body | other_body):
                            faults.append(f"{page}: {proof_name} looks like a copy of {other.relative_to(root)}")
                            break
            if page not in waiting and not no_dist:
                html_path = built_html_path(page, resolved_dist)
                if html_path.is_file():
                    faults.extend(check_a1_lesson_html(html_path, lesson_num, root=root))
            receipt_file = root / A1_COURSE_DIR_REL / "lessons" / f"lesson-{nn}" / "receipt.json"
            receipt_rel = receipt_file.relative_to(root).as_posix()
            if receipt_file.is_file():
                rdata, rerr = _load_json_dict(receipt_file, receipt_rel)
                if rerr:
                    faults.append(rerr)
                elif rdata is not None:
                    a1_receipt_data = rdata
                    if page not in waiting:
                        faults.extend(validate_a1_sound_section(rdata, label=page, require_new_format=True))
                        raw_sound = rdata.get("sound")
                        if isinstance(raw_sound, dict):
                            for addr, fact in sorted(raw_sound.items()):
                                if addr in bad_seen or not isinstance(fact, dict):
                                    continue
                                raw_sha = fact.get("sha256")
                                if isinstance(raw_sha, str) and raw_sha.lower() in BAD_RECORDING_HASHES:
                                    faults.append(
                                        f"{page}: {addr}: {BAD_RECORDING_HASHES[raw_sha.lower()]}"
                                    )
                        raw_sound_ts = rdata.get("sound_recorded_at") or rdata.get("recorded_at")
                        receipt_sound_ts = parse_utc_timestamp(raw_sound_ts)
                        if receipt_sound_ts is not None and _is_future_ts(receipt_sound_ts, ref_now):
                            faults.append(
                                f"{page}: receipt.json sound timestamp ({raw_sound_ts}) is in the future"
                            )
                        current_sound_sha = sound_section_sha256(rdata)
                        run_meta = rdata.get("sound_check_run")
                        faults.extend(
                            _validate_sound_check_run_meta(
                                run_meta,
                                expected_sound_sha=current_sound_sha,
                                expected_recorded_at=raw_sound_ts if isinstance(raw_sound_ts, str) else None,
                                ref_now=ref_now,
                                label=page,
                            )
                        )
                        if isinstance(run_meta, dict) and isinstance(rec, dict):
                            run_runner = str(run_meta.get("runner") or "")
                            run_id = str(run_meta.get("run_id") or "")
                            if run_runner:
                                for role_key in ("writer", "editor"):
                                    role_actor = str(rec.get(role_key) or "")
                                    if role_actor and _actor_matches(run_runner, role_actor):
                                        faults.append(
                                            f"{page}: sound_check_run runner {run_runner!r} cannot also be the {role_key} ({role_actor!r})"
                                        )
                            rec_run = rec.get("sound_check_run")
                            if not isinstance(rec_run, dict):
                                faults.append(
                                    f"{page}: teacher-read record missing 'sound_check_run' naming the main-server --receipts run"
                                )
                            elif (
                                str(rec_run.get("run_id") or "").strip() != run_id.strip()
                                or str(rec_run.get("runner") or "").strip() != run_runner.strip()
                            ):
                                faults.append(
                                    f"{page}: teacher-read 'sound_check_run' does not match receipt.json sound_check_run"
                                )
                        if current_sound_sha is not None:
                            if isinstance(rec, dict):
                                rec_sound_sha = normalize_fingerprint(rec.get("sound_sha256"))
                                if rec_sound_sha is None:
                                    faults.append(
                                        f"{page}: teacher-read record missing 'sound_sha256' for the A1 sound section"
                                    )
                                elif rec_sound_sha != current_sound_sha:
                                    faults.append(
                                        f"{page}: sound section changed since teacher read "
                                        f"(record={rec_sound_sha[:16]}, current={current_sound_sha[:16]}); "
                                        "re-run scripts/review/teacher_read.py"
                                    )
                            if needs_owner and isinstance(owner_rec, dict):
                                own_sound_sha = normalize_fingerprint(owner_rec.get("sound_sha256"))
                                if own_sound_sha is None:
                                    faults.append(
                                        f"{page}: owner_read record missing 'sound_sha256' for the A1 sound section"
                                    )
                                elif own_sound_sha != current_sound_sha:
                                    faults.append(
                                        f"{page}: sound section changed since owner_read "
                                        f"(record={own_sound_sha[:16]}, current={current_sound_sha[:16]}); "
                                        "owner approval must be refreshed"
                                    )
            elif page not in waiting:
                faults.append(f"{page}: missing sound/check receipt at {receipt_rel}")
            if base_ref is not None:
                base_receipt, err = _git_json_at_ref(root, base_ref, receipt_rel)
                before = base_receipt or {}
                current = a1_receipt_data or {}
                if err:
                    faults.append(err)
                elif before.get("sound") != current.get("sound"):
                    prior = parse_utc_timestamp(before.get("sound_recorded_at") or before.get("recorded_at"))
                    renewed = parse_utc_timestamp(current.get("sound_recorded_at"))
                    if renewed is None or (prior is not None and renewed <= prior):
                        from scripts.review.page_versions import is_restored_edition

                        if not is_restored_edition(root, page, base_ref):
                            faults.append(f"{page}: changed sound requires a newer sound_recorded_at in the receipt")
                    if page in waiting:
                        faults.append(f"{page}: sound changed on a before-check page; record a teacher reading")

        # Step-ordering and required-step check: applies to lesson pages, not course entrances.
        if page not in waiting and wf_data is not None and not _is_entrance_page(page):
            step_ts: dict[str, str] = {}
            if isinstance(a1_receipt_data, dict):
                sound_ts = a1_receipt_data.get("sound_recorded_at") or a1_receipt_data.get("recorded_at")
                if isinstance(sound_ts, str):
                    step_ts["sound"] = sound_ts
            if isinstance(rec, dict):
                raw_sts = rec.get("step_timestamps")
                if isinstance(raw_sts, dict):
                    for k, v in raw_sts.items():
                        # Only the current receipt proves when A1 sound passed.
                        if isinstance(k, str) and isinstance(v, str) and not (a1_match and k == "sound"):
                            step_ts[k] = v
                rec_ts = rec.get("recorded_at")
                if isinstance(rec_ts, str):
                    step_ts.setdefault("teacher_read", rec_ts)
            if page in historical_owner_reads:
                step_ts.pop("owner_read", None)
            elif isinstance(owner_rec, dict):
                owner_ts = owner_rec.get("recorded_at")
                if isinstance(owner_ts, str):
                    step_ts["owner_read"] = owner_ts
            live_rec = live_checks.get(page)
            # A live check belongs to the published version. Its unchanged
            # record cannot attest to a repair that has yet to go live.
            checked = parse_utc_timestamp(live_rec.get("checked_at")) if live_rec else None
            # The sound run counts too: a new recording may keep the readings of the text.
            later = (parse_utc_timestamp(step_ts.get(step)) for step in ("sound", "teacher_read", "teacher_reread"))
            if checked and base_ref is not None and any(done and checked < done for done in later):
                live_rel = live_check_path(page, root).relative_to(root).as_posix()
                prior_live, err = _git_json_at_ref(root, base_ref, live_rel)
                if err:
                    faults.append(err)
                elif prior_live == live_rec:
                    live_rec = None
                    step_ts.pop("live_check", None)
            if isinstance(live_rec, dict):
                live_ts = live_rec.get("checked_at")
                if isinstance(live_ts, str):
                    step_ts["live_check"] = live_ts
                if current_fp is not None and normalize_fingerprint(live_rec.get("fingerprint")) != current_fp:
                    faults.append(
                        f"{page}: live_check fingerprint does not match current page text; re-check live page"
                    )
            faults.extend(
                validate_step_order(
                    wf_data, step_ts, page=page, needs_owner=needs_owner, root=root,
                    text_repaired=isinstance(rec, dict) and _changed_after_reading(rec),
                    approval_counts=_approval_still_counts(page, owner_rec, rec, root=root, base_ref=base_ref),
                    nothing_repaired=isinstance(rec, dict) and _nothing_repaired(page, rec),
                )
            )

    return faults, len(pages)


# ---------------------------------------------------------------- CLI


def _parse_must_arg(raw: str) -> dict[str, Any]:
    parts = raw.split("|")
    if len(parts) not in (3, 4):
        raise argparse.ArgumentTypeError(
            f"--must must be PLACE|ISSUE|STATUS or PLACE|ISSUE|declined|PROOF, got {raw!r}"
        )
    entry: dict[str, Any] = {
        "place": parts[0].strip(),
        "issue": parts[1].strip(),
        "status": parts[2].strip(),
    }
    if len(parts) == 4 and parts[3].strip():
        entry["proof"] = parts[3].strip()
    return entry


def _resolve_path_or_env(explicit: Path | None, env_name: str, label: str) -> Path:
    if explicit is not None:
        return explicit
    val = os.environ.get(env_name, "").strip()
    if val:
        return Path(val)
    raise ValueError(f"Missing {label}: pass the flag or set {env_name}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.review.teacher_read",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python -m scripts.review.teacher_read check\n"
            "  .venv/bin/python -m scripts.review.teacher_read check --no-dist\n"
            "  .venv/bin/python -m scripts.review.teacher_read check-a1 1\n"
            "  .venv/bin/python -m scripts.review.teacher_read check-conditions --issue-json issue.json --pr-json pr.json\n"
            "  .venv/bin/python -m scripts.review.teacher_read prepare a1/lesson-01 --out-dir \"$TMPDIR/read\" --tutor PATH\n"
            "  .venv/bin/python -m scripts.review.teacher_read start a1/lesson-01 --out-dir \"$TMPDIR/read\" --tutor PATH --starter PATH\n"
            "  .venv/bin/python -m scripts.review.teacher_read record a1/lesson-01 --model gemini-4-neon-high --tutor PATH --response-file answer.txt --read-fingerprint FP\n"
            "Outputs: check/check-a1/check-conditions print one fault per line; prepare/fingerprint print JSON.\n"
            "Exit codes: 0 success / no faults, 1 check fault, 2 wrong usage or missing input/build, 3 held by route.py.\n"
            "Related: plans/workflow/a1.json, plans/teacher-reads/, plans/a1-course/README.md, issue #14150"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Check all public learner pages, workflows and teacher-read records (CI gate).")
    p_check.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
    p_check.add_argument(
        "--no-dist",
        action="store_true",
        help="Skip dist HTML discovery when site/dist is not built; still checks workflows, records, bio/hist and shrink-only list.",
    )
    p_check.add_argument(
        "--base-ref",
        default="origin/main",
        help="Git ref for prior readings, the shrink-only list and workflow steps (default: origin/main).",
    )
    p_check.add_argument(
        "--no-base-compare",
        action="store_true",
        help="Skip git base comparison (for isolated fixtures without git history).",
    )
    p_check.add_argument(
        "--pull-request",
        type=int,
        default=None,
        help="Number of the pull request under check. The final review of a page that it makes public must name it.",
    )
    p_check.add_argument(
        "--verify-github-comments",
        action="store_true",
        help="Open GitHub verdict and owner comments and verify the step, time, page and approval as applicable.",
    )
    p_check.add_argument("--issue-json", type=Path, default=None, help="Optional JSON dump of linked issue to check for open conditions.")
    pr_help = (
        "Combine gh pr view --json title,body,reviews,comments with the reviewThreads list "
        "from gh api graphql --paginate (see plans/a1-course/README.md, step 13)."
    )
    p_check.add_argument("--pr-json", type=Path, default=None, help=pr_help)

    p_a1 = sub.add_parser("check-a1", help="Run the four deterministic A1 lesson checks on built HTML.")
    p_a1.add_argument("lesson", type=int, help="A1 lesson number (e.g. 1)")
    p_a1.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
    p_a1.add_argument("--allow-preview", action="store_true", help="Allow preview HTML for an unpublished lesson.")

    p_cond = sub.add_parser("check-conditions", help="Check ticket/PR JSON and optional A1 receipt for open conditions or review points.")
    p_cond.add_argument("--issue-json", type=Path, default=None, help="JSON file from `gh issue view --json title,body,comments`")
    p_cond.add_argument("--pr-json", type=Path, default=None, help=pr_help)
    p_cond.add_argument("--linked-issues", action="store_true", help="Require a local ticket in --pr-json and fetch every linked ticket and comment via gh.")
    p_cond.add_argument("--closing-issues", action="store_true", help="For workflow-only changes, check tickets closed by the PR.")
    p_cond.add_argument("--receipt", type=Path, default=None, help="Optional A1 lesson receipt.json to check for unlistened sound doubts.")
    p_cond.add_argument("--label", default="publication", help="Label printed in fault lines.")

    p_step = sub.add_parser(
        "check-step",
        help="Decide whether a page workflow step should run, be skipped for an unchanged digest, or wait for prerequisites.",
    )
    p_step.add_argument("page", help="Canonical page name (e.g. a1/lesson-04)")
    p_step.add_argument("--step", required=True, help="Workflow step id (e.g. teacher_read, ukrainian_check, teacher_reread, final_read, review_of_record)")
    p_step.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
    p_step.add_argument("--allow-preview", action="store_true", help="Allow preview HTML for unpublished A1 lessons.")
    p_step.add_argument("--completed-json", type=Path, default=None, help="Optional JSON object mapping step_id -> [fingerprint, sound_sha256].")
    p_step.add_argument("--teacher-must-count", type=int, default=None, help="Override teacher MUST count from the current reading.")

    p_fp = sub.add_parser("fingerprint", help="Print the learner text fingerprint for one or all public pages.")
    p_fp.add_argument("page", nargs="*", help="Page names (e.g. a1/lesson-01, a1/index, bio/danylo-romanovych)")
    p_fp.add_argument("--all-public", action="store_true", help="Fingerprint every currently public learner page.")
    p_fp.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
    p_fp.add_argument("--allow-preview", action="store_true", help="Allow preview HTML for unpublished A1 lessons.")
    p_fp.add_argument("--json", action="store_true", help="Output as a JSON mapping.")

    for cmd_name, cmd_help in (
        ("prepare", "Build tutor.md, page.txt, plan.md, tiled page-*.png and brief.md for a page."),
        ("start", "Prepare the reading packet and launch it via start-task.py (--family gemini --review)."),
    ):
        p_run = sub.add_parser(cmd_name, help=cmd_help)
        p_run.add_argument("page", help="Canonical page name (e.g. a1/lesson-01, bio/<slug>, hist/<slug>)")
        p_run.add_argument("--out-dir", type=Path, required=True, help="Directory for prepared input files and brief.md")
        p_run.add_argument("--task", default=None, help="Explicit task ID (default: derived from page name)")
        p_run.add_argument("--tutor", type=Path, default=None, help=f"Path to tutor text (or set {TUTOR_ENV})")
        p_run.add_argument("--plan", type=Path, default=None, help="Optional explicit plan.md file instead of auto-built plan packet")
        p_run.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
        p_run.add_argument("--allow-preview", action="store_true", help="Allow preview HTML for unpublished A1 lessons.")
        p_run.add_argument("--skip-screenshot", action="store_true", help=argparse.SUPPRESS)
        p_run.add_argument(
            "--parts",
            action="store_true",
            help="Build one focused brief per section group (plus brief-whole.md for non-A1-lesson pages), each with full page.txt and plan.md.",
        )
        p_run.add_argument(
            "--max-parts",
            type=int,
            default=4,
            help="Maximum section groups when --parts is set (default: 4).",
        )
        if cmd_name == "start":
            p_run.add_argument(
                "--starter",
                type=Path,
                default=None,
                help=f"Path to start-task.py (or set {STARTER_ENV})",
            )
            p_run.add_argument("--order", action="store_true", help="Pass --order to start-task.py (owner-ordered run).")
            p_run.add_argument("--dry-run", action="store_true", help="Pass --dry-run to start-task.py.")

    p_rec = sub.add_parser("record", help="Write a settled teacher-read record under plans/teacher-reads/.")
    p_rec.add_argument("page", help="Canonical page name")
    p_rec.add_argument("--model", required=True, help="Fresh reader model ID for a new life. Otherwise gemini-4-neon-high, or claude-opus-5-6 when Neon wrote or edited the page")
    p_rec.add_argument(
        "--read-fingerprint",
        required=True,
        help="Exact fingerprint printed by `prepare` for the text the teacher actually read (refused if current page differs).",
    )
    p_rec.add_argument("--tutor", type=Path, default=None, help=f"Path to tutor text to hash (default: {TUTOR_ENV})")
    p_rec.add_argument("--tutor-sha256", default=None, help="Optional cross-check of the tutor file digest")
    p_rec.add_argument("--plan", type=Path, default=None, help="The same --plan as for `prepare`, if it had one (default: auto-built plan packet)")
    p_rec.add_argument("--plan-sha256", default=None, help="Explicit 64-char SHA-256 of plan packet")
    p_rec.add_argument(
        "--sound-sha256",
        default=None,
        help="Optional explicit digest of the A1 receipt sound section (default: auto-computed from receipt.json).",
    )
    p_rec.add_argument("--response-file", type=Path, required=True, help="UTF-8 public answer from Neon to keep with the record. Never include private instructions.")
    for step in ("ukrainian_check", "final_read"):
        p_rec.add_argument("--" + step.replace("_", "-") + "-url", help=f"Full GitHub verdict comment URL for {step} when required by the workflow.")
    p_rec.add_argument("--task", action="append", help="Name of the run that gave the answers, in their order: one for each answer, or each run once (default: none).")
    p_rec.add_argument("--must-count", type=int, default=None, help="Optional cross-check of the count derived from the reader answers.")
    p_rec.add_argument("--before-fingerprint", default=None, help="Page fingerprint before repairs (required when any MUST is repaired).")
    p_rec.add_argument("--before-text", action="append", type=Path, help="Original read-*.json from prepare, once per repaired version.")
    p_rec.add_argument("--before-plan", type=Path, help="Save the first public plan.md in the record if the plan changed before rereading (default: all answers use the current plan).")
    p_rec.add_argument("--writer", default=None, help="Exact writer model ID, required for new public readings.")
    p_rec.add_argument("--editor", default=None, help="Model or seat that edited the lesson.")
    p_rec.add_argument("--reviewer", default=None, help="Independent reviewer of record (cannot match writer or editor).")
    p_rec.add_argument("--sound-run-id", default=None, help="Run ID of the main-server --receipts run (default: from receipt.json).")
    p_rec.add_argument("--sound-runner", default=None, help="Runner identity of the main-server --receipts run (default: from receipt.json).")
    p_rec.add_argument(
        "--date",
        default=dt.datetime.now(dt.UTC).date().isoformat(),
        help="Reading date YYYY-MM-DD (default: today UTC)",
    )
    p_rec.add_argument("--could", type=int, default=0, help="Count of COULD (taste) items")
    p_rec.add_argument("--about-plan", action="append", default=[], help="Plan doubt to forward to coordinator (repeatable)")
    p_rec.add_argument(
        "--owner-question",
        action="store_true",
        help="Hold publication until the owner answers the question and the mark is cleared.",
    )
    p_rec.add_argument("--must-file", type=Path, default=None, help="JSON file holding the list of MUST objects. If the reader gave a MUST as one sentence, 'issue' repeats it and 'quote' lists the quotations from it that stood on the page. If a quotation joins several places of the page, 'quote' lists all of them.")
    p_rec.add_argument(
        "--must",
        action="append",
        default=[],
        type=_parse_must_arg,
        help="Add one MUST item as PLACE|ISSUE|STATUS[|PROOF]; repeatable",
    )
    p_rec.add_argument(
        "--recorded-at",
        default=None,
        help="Optional ISO-8601 UTC timestamp (YYYY-MM-DDTHH:MM:SSZ) for step-ordering verification.",
    )
    p_rec.add_argument(
        "--step-ts",
        action="append",
        default=[],
        help="Optional STEP_ID=YYYY-MM-DDTHH:MM:SSZ step timestamp (repeatable).",
    )
    p_rec.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
    p_rec.add_argument("--allow-preview", action="store_true", help="Allow preview HTML for unpublished A1 lessons.")
    p_rec.add_argument(
        "--keep-waiting",
        action="store_true",
        help="Do not automatically remove this page from before-check.json.",
    )

    p_own = sub.add_parser(
        "record-owner",
        help="Write an owner_read approval record under plans/teacher-reads/owner-reads/ (rejects agent identities).",
    )
    p_own.add_argument("page", help="Canonical page name (e.g. a1/lesson-01)")
    p_own.add_argument("--approved-by", required=True, help="Human owner identity (agents/bots are refused)")
    p_own.add_argument(
        "--recorded-at",
        default=dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        help="ISO-8601 UTC timestamp YYYY-MM-DDTHH:MM:SSZ (default: now UTC)",
    )
    p_own.add_argument("--source", required=True, help="Full GitHub comment URL of the owner's explicit approval")
    p_own.add_argument("--note", default=None, help="Optional short note")
    p_own.add_argument(
        "--sound-sha256",
        default=None,
        help="Optional explicit digest of the A1 receipt sound section (default: auto-computed from receipt.json).",
    )
    p_own.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
    p_own.add_argument("--allow-preview", action="store_true", help="Allow preview HTML for unpublished A1 lessons.")

    p_live = sub.add_parser(
        "record-live",
        help="Write a live_check proof record under plans/teacher-reads/live-checks/ (public URL, UTC time, seen fingerprint).",
    )
    p_live.add_argument("page", help="Canonical page name (e.g. a1/lesson-01)")
    p_live.add_argument("--url", required=True, help="Public https:// URL checked live")
    p_live.add_argument(
        "--checked-at",
        default=dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        help="ISO-8601 UTC timestamp YYYY-MM-DDTHH:MM:SSZ (default: now UTC)",
    )
    p_live.add_argument("--fingerprint", default=None, help="Seen page fingerprint (default: computed from built page)")
    p_live.add_argument("--checked-by", default=None, help="Seat or actor that checked the live page")
    p_live.add_argument("--note", default=None, help="Optional short note")
    p_live.add_argument("--dist", type=Path, default=None, help="Built site directory (default: site/dist)")
    p_live.add_argument("--allow-preview", action="store_true", help="Allow preview HTML for unpublished A1 lessons.")
    return parser


def _load_cli_json_object(path: Path | None, flag: str) -> dict[str, Any] | None:
    if path is None:
        return None
    parsed = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError(f"{flag} must contain a JSON object")
    return parsed


def _parse_step_ts_args(raw_items: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in raw_items:
        if "=" not in item:
            raise ValueError(f"--step-ts must be STEP_ID=UTC_TIMESTAMP, got {item!r}")
        sid, ts = item.split("=", 1)
        result[sid.strip()] = ts.strip()
    return result


def main(argv: list[str] | None = None, *, root: Path = ROOT) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "check":
            resolved_dist = args.dist if args.dist is not None else root / "site/dist"
            if not args.no_dist and not (resolved_dist / "index.html").is_file():
                print(
                    f"teacher_read: no built site in {resolved_dist}; run `npm --prefix site run build:shell` or pass --no-dist",
                    file=sys.stderr,
                )
                return 2
            issue_data = _load_cli_json_object(args.issue_json, "--issue-json")
            pr_data = _load_cli_json_object(args.pr_json, "--pr-json")
            base_ref = None if args.no_base_compare else args.base_ref
            faults, count = check_all(
                root=root,
                dist=resolved_dist,
                no_dist=args.no_dist,
                base_ref=base_ref,
                issue_data=issue_data,
                pr_data=pr_data,
                verify_comments=args.verify_github_comments,
                pull_request=args.pull_request,
            )
            for fault in faults:
                print(fault)
            print(f"{len(faults)} fault(s) across {count} public page(s)")
            return 1 if faults else 0

        if args.command == "check-a1":
            resolved_dist = args.dist if args.dist is not None else root / "site/dist"
            page = f"a1/lesson-{args.lesson:02d}"
            html_path = built_html_path(page, resolved_dist, allow_preview=args.allow_preview)
            if not html_path.is_file():
                raise FileNotFoundError(f"Built HTML not found for {page}: {html_path}")
            faults = check_a1_lesson_html(html_path, args.lesson, root=root)
            for fault in faults:
                print(fault)
            print(f"{len(faults)} fault(s) in {page}")
            return 1 if faults else 0

        if args.command == "check-conditions":
            issue_data = _load_cli_json_object(args.issue_json, "--issue-json")
            pr_data = _load_cli_json_object(args.pr_json, "--pr-json")
            receipt = _load_cli_json_object(args.receipt, "--receipt")
            faults = check_open_conditions(
                issue_data=issue_data, pr_data=pr_data, a1_receipt=receipt, label=args.label
            )
            if args.linked_issues or args.closing_issues:
                if pr_data is None:
                    raise ValueError("Ticket checks need --pr-json")
                faults.extend(check_linked_tickets(pr_data, closing_only=not args.linked_issues, root=root))
            for fault in faults:
                print(fault)
            print(f"{len(faults)} open condition(s)")
            return 1 if faults else 0

        if args.command == "check-step":
            resolved_dist = args.dist if args.dist is not None else root / "site/dist"
            content = extract_page_content(
                args.page, root=root, dist=resolved_dist, allow_preview=args.allow_preview
            )
            sound_sha = _a1_sound_sha_for_page(args.page, root)
            completed: dict[str, tuple[str | None, str | None]] = {}
            must_count = args.teacher_must_count
            nothing_repaired_flag: bool | None = None
            if sound_sha is not None:
                completed["sound"] = (content.fingerprint, sound_sha)
            rec_file = record_path(args.page, root)
            if rec_file.is_file():
                rec_data, err = _load_json_dict(rec_file, args.page)
                if err is None and isinstance(rec_data, dict):
                    rec_fp = normalize_fingerprint(rec_data.get("fingerprint"))
                    rec_snd = normalize_fingerprint(rec_data.get("sound_sha256"))
                    raw_sts = rec_data.get("step_timestamps")
                    sts: dict[str, Any] = raw_sts if isinstance(raw_sts, dict) else {}
                    if rec_fp is not None:
                        if "teacher_read" in sts or rec_data.get("recorded_at"):
                            completed["teacher_read"] = (rec_fp, None)
                        for sid in sts:
                            if sid in ("final_read", "publish", "owner_read", "review_of_record"):
                                completed[sid] = (rec_fp, rec_snd)
                            elif sid != "sound":
                                completed[sid] = (rec_fp, None)
                    if args.teacher_must_count is None:
                        nothing_repaired_flag = _nothing_repaired(args.page, rec_data)
                        if isinstance(rec_data.get("must"), list):
                            must_count = len(rec_data["must"])
                    elif "before_fingerprint" in rec_data:
                        nothing_repaired_flag = False
            extra = _load_cli_json_object(args.completed_json, "--completed-json")
            if extra is not None:
                for sid, pair in extra.items():
                    if isinstance(pair, list) and len(pair) == 2:
                        completed[str(sid)] = (
                            str(pair[0]) if pair[0] is not None else None,
                            str(pair[1]) if pair[1] is not None else None,
                        )
            decision = step_decision(
                args.step,
                page=args.page,
                fingerprint=content.fingerprint,
                sound_sha256=sound_sha,
                completed=completed,
                teacher_must_count=must_count,
                nothing_repaired=nothing_repaired_flag,
                root=root,
            )
            print(
                json.dumps(
                    {
                        "page": args.page,
                        "step": args.step,
                        "action": decision.action,
                        "reason": decision.reason,
                        "missing": list(decision.missing),
                        "fingerprint": content.fingerprint,
                        "sound_sha256": sound_sha,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 1 if decision.action == "wait" else 0

        if args.command == "fingerprint":
            resolved_dist = args.dist if args.dist is not None else root / "site/dist"
            targets = public_pages(root, dist=resolved_dist) if args.all_public else list(args.page)
            if not targets:
                print("teacher_read: name at least one page or pass --all-public", file=sys.stderr)
                return 2
            result = {
                page: extract_page_content(
                    page, root=root, dist=resolved_dist, allow_preview=args.allow_preview
                ).fingerprint
                for page in targets
            }
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                for page, fp in result.items():
                    print(f"{page} {fp}")
            return 0

        if args.command == "prepare":
            tutor = _resolve_path_or_env(args.tutor, TUTOR_ENV, "--tutor")
            if args.parts:
                manifest = prepare_section_readings(
                    args.page,
                    out_dir=args.out_dir,
                    tutor_path=tutor,
                    task_id=args.task,
                    plan_path=args.plan,
                    max_parts=args.max_parts,
                    root=root,
                    dist=args.dist,
                    allow_preview=args.allow_preview,
                    skip_screenshot=args.skip_screenshot,
                )
            else:
                manifest = prepare_reading(
                    args.page,
                    out_dir=args.out_dir,
                    tutor_path=tutor,
                    task_id=args.task,
                    plan_path=args.plan,
                    root=root,
                    dist=args.dist,
                    allow_preview=args.allow_preview,
                    skip_screenshot=args.skip_screenshot,
                )
            print(json.dumps(manifest, ensure_ascii=False, indent=2))
            return 0

        if args.command == "start":
            tutor = _resolve_path_or_env(args.tutor, TUTOR_ENV, "--tutor")
            starter = _resolve_path_or_env(args.starter, STARTER_ENV, "--starter")
            code, manifest = start_reading(
                args.page,
                out_dir=args.out_dir,
                tutor_path=tutor,
                starter_path=starter,
                task_id=args.task,
                plan_path=args.plan,
                parts=args.parts,
                max_parts=args.max_parts,
                root=root,
                dist=args.dist,
                allow_preview=args.allow_preview,
                dry_run=args.dry_run,
                order=args.order,
                skip_screenshot=args.skip_screenshot,
            )
            print(json.dumps(manifest, ensure_ascii=False, indent=2))
            return code

        if args.command == "record":
            tutor = _resolve_path_or_env(args.tutor, TUTOR_ENV, "--tutor")
            tutor_sha = sha256_file(tutor)
            if args.tutor_sha256 and args.tutor_sha256 != tutor_sha:
                raise ValueError("--tutor-sha256 disagrees with the tutor file")
            plan_sha = (
                args.plan_sha256
                if args.plan_sha256
                else (sha256_bytes(build_plan_packet(args.page, root=root, extra_plan=args.plan).encode("utf-8")) if args.plan else None)
            )
            response = args.response_file.read_text(encoding="utf-8")
            if not response.strip():
                raise ValueError("--response-file must contain a non-empty answer")
            verdicts = {"ukrainian_check": args.ukrainian_check_url, "final_read": args.final_read_url}
            sound_run_arg = (
                {"run_id": args.sound_run_id, "runner": args.sound_runner}
                if args.sound_run_id and args.sound_runner
                else None
            )
            must_items: list[dict[str, Any]] = []
            if args.must_file is not None:
                loaded = json.loads(args.must_file.read_text(encoding="utf-8"))
                if not isinstance(loaded, list):
                    raise ValueError("--must-file must contain a JSON list")
                must_items.extend(loaded)
            must_items.extend(args.must)
            step_ts = _parse_step_ts_args(args.step_ts) if args.step_ts else None
            dest, faults = record_reading(
                args.page,
                model=args.model,
                tutor_sha256=tutor_sha,
                plan_sha256=plan_sha,
                sound_sha256=args.sound_sha256,
                sound_check_run=sound_run_arg,
                response=response,
                verdicts={k: v for k, v in verdicts.items() if v},
                must_count=args.must_count,
                before_fingerprint=args.before_fingerprint,
                before_text=args.before_text,
                before_plan=args.before_plan,
                writer=args.writer,
                editor=args.editor,
                reviewer=args.reviewer,
                read_fingerprint=args.read_fingerprint,
                date_str=args.date,
                could_count=args.could,
                about_plan=args.about_plan,
                owner_question=args.owner_question,
                must=must_items,
                recorded_at=args.recorded_at,
                step_timestamps=step_ts,
                task=args.task,
                root=root,
                dist=args.dist,
                allow_preview=args.allow_preview,
                drop_waiting=not args.keep_waiting,
            )
            for fault in faults:
                print(fault)
            print(f"wrote {dest.relative_to(root)} ({len(faults)} fault(s))")
            return 1 if faults else 0

        if args.command == "record-owner":
            dest, faults = record_owner_read(
                args.page,
                approved_by=args.approved_by,
                recorded_at=args.recorded_at,
                source=args.source,
                note=args.note,
                sound_sha256=args.sound_sha256,
                root=root,
                dist=args.dist,
                allow_preview=args.allow_preview,
            )
            for fault in faults:
                print(fault)
            print(f"wrote {dest.relative_to(root)} ({len(faults)} fault(s))")
            return 1 if faults else 0

        if args.command == "record-live":
            dest, faults = record_live_check(
                args.page,
                url=args.url,
                checked_at=args.checked_at,
                fingerprint=args.fingerprint,
                checked_by=args.checked_by,
                note=args.note,
                root=root,
                dist=args.dist,
                allow_preview=args.allow_preview,
            )
            for fault in faults:
                print(fault)
            print(f"wrote {dest.relative_to(root)} ({len(faults)} fault(s))")
            return 1 if faults else 0
    except (FileNotFoundError, ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"teacher_read: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
