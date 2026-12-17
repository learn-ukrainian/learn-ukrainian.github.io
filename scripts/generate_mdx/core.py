"""Core MDX generation logic.

Contains the main generate_mdx function, frontmatter parsing,
pipeline detection, manifest module listing, and CLI entry point.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

import yaml

if TYPE_CHECKING:
    from scripts.atlas.a1_word_cards import LessonCardLinks

from .converters import (
    activity_identity_key,
    edit_convert_bad_form_markers,
    edit_convert_callouts,
    edit_convert_folk_content_blocks,
    edit_normalize_mdx,
    edit_process_dialogues,
    edit_process_story_sections,
    edit_resolve_slug_links,
    fresh_activity_mdx,
    yaml_activity_mdx_parts,
)
from .reading_links import reading_href_for, reading_title_for
from .resources import (
    audio_vocabulary_mdx,
    edit_embed_youtube_video_links,
    format_resources_for_mdx,
    vocab_items_to_components,
)
from .unit_map import Edit, EditLog, LessonUnitMap
from .utils import (
    CURRICULUM_DIR,
    PROJECT_ROOT,
    SCRIPT_DIR,
    STARLIGHT_DOCS_DIR,
    edit_fix_html_for_jsx,
    escape_jsx,
)

# Ensure scripts/ is on sys.path for sibling imports
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from lu_machinery.common.repo_root import project_interpreter

from level_config import base_level
from manifest_utils import Module, get_modules_for_level, load_manifest
from scripts.audit.wiki_completeness_gate import SEMINAR_LEVELS
from slug_utils import to_bare_slug

# Re-export Activity for type annotations used by callers
from yaml_activities import (
    Activity,
    ActivityParser,
)

_VALIDATE_TIMEOUT_SECONDS = 60
_TIMEOUT_RETURN_CODE = 124


def detect_pipeline_info(level_dir: Path, slug: str) -> tuple[str | None, str | None]:
    """Detect pipeline version and build status from orchestration dir.

    Returns (pipeline_version, build_status) where:
      pipeline_version: "v6", "v5", "v3", or None (unbuilt)
      build_status: "draft", "validated", "reviewed", or None
    """
    orch_dir = level_dir / "orchestration" / slug

    # Detect version
    v3_file = orch_dir / "state-v3.json"
    v2_file = orch_dir / "state.json"

    version = None
    phases = {}

    if v3_file.exists():
        version = "v3"
        try:
            data = json.loads(v3_file.read_text()) or {}
            phases = data.get("phases", {})
        except Exception:
            pass
    elif v2_file.exists():
        try:
            data = json.loads(v2_file.read_text()) or {}
            mode = data.get("mode", "")
            if mode == "v6":
                version = "v6"
            elif mode == "v5":
                version = "v5"
            elif mode and mode != "v3":
                return None, None
            elif data:
                version = "v3"
            phases = data.get("phases", {})
        except Exception:
            pass

    if version is None:
        return None, None

    # Determine build_status from phase completion
    build_status = "draft"
    if version == "v6":
        if phases.get("review", {}).get("status") == "complete":
            build_status = "reviewed"
        elif phases.get("verify", {}).get("status") == "complete":
            build_status = "validated"
    elif version == "v5":
        if phases.get("review", {}).get("status") == "complete":
            build_status = "reviewed"
        elif phases.get("validate", {}).get("status") == "complete":
            build_status = "validated"
    else:
        # v3: D = review, audit = validated
        if phases.get("v3-D", {}).get("status") == "complete":
            build_status = "reviewed"
        elif phases.get("v3-audit", {}).get("status") == "complete":
            build_status = "validated"

    return version, build_status


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Extract YAML frontmatter and body from markdown."""
    lines = content.split('\n')
    if not lines or lines[0] != '---':
        return {}, content

    end_idx = -1
    for i, line in enumerate(lines[1:], 1):
        if line == '---':
            end_idx = i
            break

    if end_idx == -1:
        return {}, content

    yaml_content = '\n'.join(lines[1:end_idx])
    body = '\n'.join(lines[end_idx + 1:])

    try:
        fm = yaml.safe_load(yaml_content) or {}
    except yaml.YAMLError:
        fm = {}

    return fm, body


def _activity_plans_to_jsx(plans: list[dict]) -> str:
    """Render activity plans as ActivityPlaceholder JSX components."""
    parts = []
    for plan in plans:
        atype = escape_jsx(plan.get('type', 'unknown'))
        desc = escape_jsx(plan.get('description', ''))
        item_count = plan.get('item_count', '')
        focus = escape_jsx(plan.get('focus', ''))

        attrs = [f'type="{atype}"', f'description="{desc}"']
        if item_count:
            attrs.append(f'itemCount={{{item_count}}}')
        if focus:
            attrs.append(f'focus="{focus}"')
        parts.append(f'<ActivityPlaceholder {" ".join(attrs)} />')
    return '\n\n'.join(parts)


_INJECT_ACTIVITY_RE = re.compile(r'<!--\s*INJECT_ACTIVITY:\s*([A-Za-z0-9_-]+)\s*-->')
_INLINE_SECTION_HEADING_RE = re.compile(r'^#{2,3}\s+(.+?)\s*#*\s*$')
_READING_SECTION_RE = re.compile(r'^(##\s+(?:Читання|Reading)[^\n]*\n)', re.MULTILINE)
_PRIMARY_READING_DIRECTIVE_RE = re.compile(
    r"^:::primary-reading(?P<attrs>[^\n]*)\n(?P<body>.*?)\n:::\s*$",
    re.MULTILINE | re.DOTALL,
)
_DIRECTIVE_ATTR_RE = re.compile(r'([A-Za-z_][\w-]*)\s*=\s*"([^"]*)"')
_PRIMARY_READING_ATTRIBUTION_RE = re.compile(r"^—[^\n]*[«\"“](?P<title>[^»\"”]+)[»\"”]", re.MULTILINE)
_PRIMARY_READING_QUOTED_LINE_RE = re.compile(r"^>\s*(?P<line>\S.*?)\s*$", re.MULTILINE)


def _activity_id(activity: Activity | dict) -> str:
    activity_id = activity.get('id', '') if isinstance(activity, dict) else getattr(activity, 'id', '')
    return '' if activity_id is None else str(activity_id).strip()


def _activity_type(activity: Activity | dict) -> str:
    activity_type = activity.get('type', '') if isinstance(activity, dict) else getattr(activity, 'type', '')
    if activity_type is None:
        return 'unknown'
    return str(activity_type).strip() or 'unknown'


def _set_activity_id(activity: Activity | dict, activity_id: str) -> None:
    if isinstance(activity, dict):
        activity['id'] = activity_id
    else:
        activity.id = activity_id


def backfill_missing_activity_ids(activities: list[Activity | dict]) -> list[Activity | dict]:
    """Assign deterministic IDs to idless activities without changing existing IDs."""
    used_ids = {
        activity_id
        for activity in activities
        if (activity_id := _activity_id(activity))
    }

    for index, activity in enumerate(activities, start=1):
        if _activity_id(activity):
            continue

        preferred_id = f'act-{index}'
        candidate_id = preferred_id
        if candidate_id in used_ids:
            candidate_id = f'{preferred_id}-{_activity_type(activity)}'

        suffix = 2
        base_id = candidate_id
        while candidate_id in used_ids:
            candidate_id = f'{base_id}-{suffix}'
            suffix += 1

        _set_activity_id(activity, candidate_id)
        used_ids.add(candidate_id)

    return activities


def _inline_activity_section_titles(body: str) -> dict[str, str]:
    """Map inline activity ids to the nearest preceding H2/H3 section title."""
    section_title = ""
    titles: dict[str, str] = {}
    for line in body.splitlines():
        heading_match = _INLINE_SECTION_HEADING_RE.match(line.strip())
        if heading_match:
            section_title = heading_match.group(1).strip()
        for marker_match in _INJECT_ACTIVITY_RE.finditer(line):
            titles[marker_match.group(1)] = section_title
    return titles


def _inject_inline_activities(
    log: EditLog,
    yaml_activities: list[Activity] | None,
    is_ukrainian_forced: bool | None,
    *,
    fresh: bool = False,
) -> tuple[set[str], set[int], set[str], dict[str, str], list[tuple[str, int, int]]]:
    """Replace Tab 1 INJECT_ACTIVITY markers in `log` with matching component JSX.

    Each marker's replacement is reported to the log as one edit. The last element lists
    every injected block as `(activity id, start, end)`, the byte range of its JSX in the
    resulting body (the injector's own marker->output mapping).
    """
    body = log.text
    if not yaml_activities or "INJECT_ACTIVITY" not in body:
        return set(), set(), set(), {}, []

    parser = ActivityParser()
    section_titles = _inline_activity_section_titles(body)
    by_id = {
        _activity_id(activity): (index, activity)
        for index, activity in enumerate(yaml_activities)
        if _activity_id(activity)
    }
    injected_ids: set[str] = set()
    injected_positions: set[int] = set()
    injected_fingerprints: set[str] = set()
    injected_blocks: list[tuple[str, int, int]] = []

    edits: list[Edit] = []
    delta = 0
    for match in _INJECT_ACTIVITY_RE.finditer(body):
        activity_id = match.group(1)
        matched = by_id.get(activity_id)
        if matched is None:
            raise ValueError(f"Unresolved INJECT_ACTIVITY id: {activity_id}")
        index, activity = matched
        injected_ids.add(activity_id)
        injected_positions.add(index)
        injected_fingerprints.add(activity_identity_key(activity))
        jsx = parser._activity_to_mdx(activity, is_ukrainian_forced)
        if fresh:
            jsx = fresh_activity_mdx(activity, jsx)
        edits.append(Edit(match.start(), match.end(), jsx))
        start = match.start() + delta
        injected_blocks.append((activity_id, start, start + len(jsx)))
        delta += len(jsx) - (match.end() - match.start())
    log.apply(edits)

    return (
        injected_ids,
        injected_positions,
        injected_fingerprints,
        section_titles,
        injected_blocks,
    )


def _directive_attrs(raw: str) -> dict[str, str]:
    raw = raw.strip()
    if not raw.startswith("{") or not raw.endswith("}"):
        return {}
    return {match.group(1): match.group(2).strip() for match in _DIRECTIVE_ATTR_RE.finditer(raw[1:-1])}


def _clean_reading_title(title: str) -> str:
    return " ".join(title.split()).strip(" ,.;:")


_INLINE_READING_TITLE_OVERRIDES = {
    "zaporozka-vdacha-nevydymi-kraiovi-voiny": "Запорозька вдача",
    "franko-farbovanyi-lys-strakh-lisa-fragment": "Фарбований Лис: страх лиса",
    "hnatiuk-nai-pan-znaie-hryts-uzhyvav": "Хай пан знає, що Гриць уживав",
    "pro-zorianyi-viz-shchyrist-doshch-fragment": "Про Зоряний віз",
    "kin-z-chorta-zrobyvsia-fragment": "Кінь з чорта зробився",
    "chumatska-pisnia-idut-voly-iz-za-hory": "Ідуть воли із-за гори",
    "vertep-markevych-smert-herod-fragment": "Ірод і Смерть",
}


def _reading_title_from_primary_block(body: str, slug: str, attrs: dict[str, str]) -> str:
    hosted_title = reading_title_for(slug)
    if hosted_title:
        return _clean_reading_title(hosted_title)
    explicit_title = attrs.get("title", "")
    if explicit_title:
        return _clean_reading_title(explicit_title)
    override_title = _INLINE_READING_TITLE_OVERRIDES.get(slug)
    if override_title:
        return override_title
    first_line = _PRIMARY_READING_QUOTED_LINE_RE.search(body)
    if first_line:
        return _clean_reading_title(first_line.group("line"))
    matches = list(_PRIMARY_READING_ATTRIBUTION_RE.finditer(body))
    if matches:
        return _clean_reading_title(matches[-1].group("title"))
    return _clean_reading_title(slug.replace("-", " "))


def _inline_primary_readings_for_mdx(body: str, existing_slugs: set[str]) -> list[dict[str, str]]:
    readings: list[dict[str, str]] = []
    seen = set(existing_slugs)
    for match in _PRIMARY_READING_DIRECTIVE_RE.finditer(body):
        attrs = _directive_attrs(match.group("attrs"))
        slug = attrs.get("reading", "").strip()
        if not slug or slug in seen:
            continue
        seen.add(slug)
        href = reading_href_for(slug) or f"#reading-{slug}"
        readings.append(
            {
                "title": _reading_title_from_primary_block(match.group("body"), slug, attrs),
                "href": href,
                "detail": "уривок на сторінці" if href.startswith("#") else "хрестоматія",
            }
        )
    return readings


def _format_plan_readings_for_mdx(readings: object, body: str = "", *, include_inline: bool = False) -> str:
    """Render the plan-level reading assignment as an integrity-gated MDX list."""
    entries: list[dict[str, str]] = []
    existing_slugs: set[str] = set()

    if isinstance(readings, list):
        for item in readings:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            slug = str(item.get("reading_slug") or "").strip()
            if not title or not slug:
                continue
            href = reading_href_for(slug)
            if not href:
                continue
            existing_slugs.add(slug)
            entries.append(
                {
                    "title": title,
                    "href": href,
                    "detail": str(item.get("genre") or "").strip(),
                }
            )

    if include_inline:
        entries.extend(_inline_primary_readings_for_mdx(body, existing_slugs))

    if not entries:
        return ""

    lines = ["**Тексти для читання**", ""]
    for item in entries:
        suffix = f" — {item['detail']}" if item["detail"] else ""
        lines.append(f"- [{item['title']}]({item['href']}){suffix}")

    return "\n".join(lines) if len(lines) > 2 else ""


def _insert_plan_readings_block(log: EditLog, readings: object, *, include_inline: bool = False) -> None:
    """Insert the reading list into `log`: after the first Reading heading, else in front.

    The heading is the whole match of `_READING_SECTION_RE`, so both cases are one insertion.
    """
    block = _format_plan_readings_for_mdx(readings, log.text, include_inline=include_inline)
    if not block:
        return

    match = _READING_SECTION_RE.search(log.text)
    if match:
        log.insert(match.end(), f"\n{block}\n\n")
    else:
        log.insert(0, f"{block}\n\n")


def generate_mdx(
    md_content: str,
    module_num: int,
    yaml_activities: list | None = None,
    meta_data: dict | None = None,
    vocab_items: list[dict] | None = None,
    external_resources: dict | None = None,
    level: str = 'a1',
    pipeline_version: str | None = None,
    build_status: str | None = None,
    activity_plans: list[dict] | None = None,
    fresh: bool = False,
    unit_map: LessonUnitMap | None = None,
    vocabulary_source: Path | None = None,
    word_card_links: LessonCardLinks | None = None,
    word_card_link_report: list[dict] | None = None,
    include_activities_tab: bool = True,
    audio_vocabulary: list[dict] | None = None,
    workbook_only: bool = False,
    vocab_deck_first: bool = False,
) -> str:
    """Convert markdown content to MDX.

    Args:
        md_content: Markdown content
        module_num: Module number for sidebar
        yaml_activities: Optional list of activities from ActivityParser (takes precedence over embedded)
        meta_data: Optional metadata from YAML (replaces frontmatter)
        vocab_items: Optional vocab list from YAML
        external_resources: Optional external resources dict (injected from YAML)
        level: Current level (used for specialized formatting like LIT)
        pipeline_version: Optional pipeline version ("v3", "v5", or "v6")
        build_status: Optional build status ("draft", "validated", "reviewed")
        unit_map: Optional renderer mapping of `md_content` (fresh engine). It is carried
            through every transform of the Lesson tab and the final document, and the
            component JSX of every activity is tracked in it (keys `("activity", id, n)`),
            so the caller can verify each unit at its own location in the returned MDX.
        vocabulary_source: Original YAML path for exact-row word-card links.
        word_card_links: Steward-supplied, individually reviewed local preview context.
        word_card_link_report: Optional destination for every linked or unresolved row.
        include_activities_tab: When False (e.g. ``about`` lessons with no activities),
            omit the Activities/Вправи tab instead of rendering an empty placeholder.
        audio_vocabulary: Validated clips for vocabulary taught by ear.
        vocab_deck_first: Show bilingual flashcards before the word reference in the A1 trial.
        workbook_only: Show just the workbook exercises when present.
    """
    def edit(text: str) -> EditLog:
        """A log of one transform's edits; recorded only when a map is carried."""
        return EditLog(text, record=unit_map is not None)

    def carry(transform: str, log: EditLog) -> str:
        if unit_map is not None:
            unit_map.carry_log(log, transform)
        return log.text

    def parse_frontmatter_edit(text: str) -> tuple[dict, str]:
        """`parse_frontmatter`: the body is the suffix after the frontmatter, so one removal."""
        fm, body = parse_frontmatter(text)
        log = edit(text)
        if body != text:
            # `apply` checks that the removal reproduces the parser's body exactly.
            log.apply([Edit(0, len(text) - len(body), "")], body)
        return fm, carry("parse_frontmatter", log)

    if meta_data:
        fm = meta_data
        _, body = parse_frontmatter_edit(md_content)
        # Strip inline YAML preamble when frontmatter delimiters (---) were missing.
        _YAML_META_KEYS = {
            'module', 'level', 'sequence', 'slug', 'version', 'title', 'subtitle',
            'content_outline', 'vocabulary_hints', 'activity_hints', 'focus',
            'pedagogy', 'prerequisites', 'connects_to', 'objectives', 'grammar',
            'register', 'phase', 'persona', 'word_target', 'readings',
        }
        if body and not md_content.lstrip().startswith('---'):
            first_line = body.lstrip().split('\n')[0]
            first_key = first_line.split(':')[0].strip()
            if first_key in _YAML_META_KEYS:
                heading_match = re.search(r'^#{1,2} ', body, flags=re.MULTILINE)
                if heading_match and heading_match.start() > 0:
                    print("  \u26a0\ufe0f  Stripping inline YAML preamble (missing --- delimiters)")
                    log = edit(body)
                    log.replace(0, heading_match.start(), "")
                    body = carry("strip_yaml_preamble", log)
    else:
        fm, body = parse_frontmatter_edit(md_content)

    if yaml_activities:
        yaml_activities = backfill_missing_activity_ids(list(yaml_activities))

    # Determine if Ukrainian headers are forced (tabs / empty-state chrome).
    is_ukrainian_forced = False
    lvl = level.lower()
    is_a1 = lvl.startswith('a1')
    is_a2_2_preview = lvl.startswith('a2') and module_num >= 9
    if (
        lvl in SEMINAR_LEVELS
        or any(lvl.startswith(p) for p in ['b2', 'c1', 'c2', 'lit'])
        or is_a2_2_preview
        or (fresh and lvl.startswith('a2'))
        or lvl.startswith('b1')
    ):
        is_ukrainian_forced = True
    # A1 activity islands read the interface locale when no value is baked.
    activity_chrome_ukrainian = None if is_a1 else is_ukrainian_forced

    # Component imports. Keep the legacy broad preamble stable for existing
    # generated MDX, but gate newer rare components so ordinary A1/A2
    # regeneration does not drift just by importing unused seminar widgets.
    optional_imports = {
        "ClipPlayer": "import ClipPlayer from '@site/src/components/ClipPlayer';",
        "RitualSequencing": "import RitualSequencing from '@site/src/components/RitualSequencing';",
        "VariantComparison": "import VariantComparison from '@site/src/components/VariantComparison';",
        "MotifFormula": "import MotifFormula from '@site/src/components/MotifFormula';",
        "MythBuster": "import MythBuster from '@site/src/components/MythBuster';",
        "PrimaryReading": "import PrimaryReading from '@site/src/components/PrimaryReading';",
        "PhraseTable": "import PhraseTable from '@site/src/components/PhraseTable';",
        "PerformanceActivity": "import PerformanceActivity from '@site/src/components/PerformanceActivity';",
        "HighCultureBridge": "import HighCultureBridge from '@site/src/components/HighCultureBridge';",
    }

    # Frontmatter
    extra_fm_lines = ""
    if pipeline_version:
        extra_fm_lines += f"\npipeline: {pipeline_version}"
    if build_status:
        extra_fm_lines += f"\nbuild_status: {build_status}"
    if fresh:
        if fm.get("evidence") and isinstance(fm["evidence"], dict):
            extra_fm_lines += "\nevidence:"
            for k, v in fm["evidence"].items():
                extra_fm_lines += f"\n  {k}: {json.dumps(str(v), ensure_ascii=False)}"
        if fm.get("immersion"):
            extra_fm_lines += f"\nimmersion: {json.dumps(str(fm['immersion']), ensure_ascii=False)}"
        if fm.get("job"):
            extra_fm_lines += f"\njob: {json.dumps(str(fm['job']), ensure_ascii=False)}"
        if "prev" in fm:
            extra_fm_lines += f"\nprev: {json.dumps(str(fm['prev']), ensure_ascii=False)}" if fm["prev"] else "\nprev: false"
        if "next" in fm:
            extra_fm_lines += f"\nnext: {json.dumps(str(fm['next']), ensure_ascii=False)}" if fm["next"] else "\nnext: false"
    else:
        try:
            from build.prev_next import get_prev_next_links
            prev_link, next_link = get_prev_next_links(level, module_num)
            extra_fm_lines += f"\nprev: {prev_link}" if prev_link else "\nprev: false"
            extra_fm_lines += f"\nnext: {next_link}" if next_link else "\nnext: false"
        except Exception:
            pass

    should_hide_draft = (
        pipeline_version
        and pipeline_version not in ("v5", "v6")
        and not (pipeline_version == "linear-phase-4" and build_status in {"validated", "reviewed"})
        and not (str(pipeline_version).startswith("v7") and build_status in {"validated", "reviewed"})
    )
    explicit_draft = fm.get("draft")
    if isinstance(explicit_draft, bool):
        extra_fm_lines += f"\ndraft: {str(explicit_draft).lower()}"
    elif should_hide_draft:
        extra_fm_lines += "\ndraft: true"

    title = str(fm.get('title', 'Untitled'))
    description = str(fm.get('subtitle', ''))
    if level.lower() in SEMINAR_LEVELS and re.search(r"[A-Za-z]", description):
        description = f"Матеріал до теми «{title}»"

    # Frontmatter is YAML, so JSX/template escaping (e.g. \`) is invalid.
    title_yaml = json.dumps(title, ensure_ascii=False) if fresh else f'"{escape_jsx(title)}"'
    description_yaml = json.dumps(description, ensure_ascii=False) if fresh else f'"{escape_jsx(description)}"'
    label_yaml = (
        json.dumps(f"{str(module_num).zfill(2)}. {title}", ensure_ascii=False)
        if fresh
        else f'"{str(module_num).zfill(2)}. {escape_jsx(title)}"'
    )
    frontmatter = f"""---
title: {title_yaml}
description: {description_yaml}
sidebar:
  order: {module_num}
  label: {label_yaml}{extra_fm_lines}
---
"""

    # 1. Clean up body: Remove existing Vocabulary, Activities, and Resources placeholders
    log = edit(body)
    log.sub(r'(^#{1,2}\s+(?:Activities|Вправи))[\s\S]*?(?=\n#{1,2}|\Z)', '', flags=re.MULTILINE)
    body = carry("strip_activities_section", log)
    log = edit(body)
    log.sub(r'(^#{1,2}\s+(?:Vocabulary|Словник))[\s\S]*?(?=\n#{1,2}|\Z)', '', flags=re.MULTILINE)
    body = carry("strip_vocabulary_section", log)
    log = edit(body)
    log.sub(r'>\s*\[!resources\].*?(\n>.*)*', '', flags=re.MULTILINE | re.IGNORECASE)
    body = carry("strip_resources_callout", log)

    # =========================================================================
    # TABBED LAYOUT: Build 4 separate content blocks
    # =========================================================================

    # --- TAB 1: Lesson (prose only) ---
    lesson_content = body
    log = edit(lesson_content)
    _insert_plan_readings_block(log, fm.get("readings"), include_inline=level.lower() == "folk")
    lesson_content = carry("insert_plan_readings_block", log)
    log = edit(lesson_content)
    edit_embed_youtube_video_links(log)
    lesson_content = carry("embed_youtube_video_links", log)
    log = edit(lesson_content)
    (
        injected_activity_ids,
        _injected_activity_positions,
        _injected_activity_fingerprints,
        _injected_activity_section_titles,
        injected_activity_blocks,
    ) = _inject_inline_activities(log, yaml_activities, activity_chrome_ukrainian, fresh=fresh)
    lesson_content = carry("inject_inline_activities", log)
    if unit_map is not None:
        for occurrence, (activity_id, start, end) in enumerate(injected_activity_blocks):
            unit_map.track(("activity", activity_id, occurrence), start, end, lesson_content[start:end])

    # --- TAB 2: Vocabulary ---
    vocab_content = ""
    if vocab_items:
        vocab_header = "\u0421\u043b\u043e\u0432\u043d\u0438\u043a" if is_ukrainian_forced else "Vocabulary"
        atlas_hrefs = None
        if word_card_links is not None:
            atlas_hrefs, observations = word_card_links.for_vocabulary(vocabulary_source, vocab_items)
            if word_card_link_report is not None:
                word_card_link_report.extend(observations)
        vocab_content = vocab_items_to_components(
            vocab_items, vocab_header, atlas_hrefs=atlas_hrefs, include_card_title=not is_a1,
            deck_first=vocab_deck_first,
        )
        # Strip the H2 header - the tab label serves as the header
        vocab_content = re.sub(r'^## [^\n]+\n+', '', vocab_content)
    if audio_vocabulary:
        vocab_content = "\n\n".join(filter(None, (vocab_content, audio_vocabulary_mdx(audio_vocabulary))))
    if not vocab_content:
        if fresh:
            no_vocab_msg = "Немає словника для цього уроку." if is_ukrainian_forced else "No vocabulary for this lesson."
        else:
            no_vocab_msg = "Немає словника для цього модуля." if is_ukrainian_forced else "No vocabulary for this module."
        vocab_content = f"*{no_vocab_msg}*"

    # --- TAB 3: Activities ---
    tab3_activities = list(yaml_activities or [])
    if not include_activities_tab and (tab3_activities or activity_plans):
        raise ValueError("include_activities_tab=False is incompatible with non-empty activities")
    no_workbook_msg = (
        "Немає окремих вправ у робочому зошиті; дивіться вкладку «Урок»."
        if is_ukrainian_forced
        else "No workbook activities for this module; see the Lesson tab."
    )
    tracked_activity_parts: list[tuple[str, int, int]] = []
    if not include_activities_tab:
        activities_content = ""
    elif tab3_activities:
        activity_parts = yaml_activity_mdx_parts(
            tab3_activities,
            activity_chrome_ukrainian,
            inline_cross_ref_ids=injected_activity_ids,
            inline_cross_ref_positions=_injected_activity_positions,
            inline_cross_ref_fingerprints=_injected_activity_fingerprints,
            inline_cross_ref_section_titles=_injected_activity_section_titles,
            fresh=fresh,
            bilingual_pointers=is_a1,
        )
        if workbook_only and any(activity_id is not None for activity_id, _ in activity_parts):
            activity_parts = [(activity_id, mdx) for activity_id, mdx in activity_parts if activity_id is not None]
        activities_content = '\n\n'.join(mdx for _activity_id_or_none, mdx in activity_parts)
        if not activities_content.strip() and injected_activity_ids:
            activities_content = f"*{no_workbook_msg}*"
        else:
            offset = 0
            for activity_id, mdx in activity_parts:
                if activity_id is not None:
                    tracked_activity_parts.append((activity_id, offset, offset + len(mdx)))
                offset += len(mdx) + 2
    elif activity_plans:
        activities_content = _activity_plans_to_jsx(activity_plans)
    else:
        no_act_msg = "\u041d\u0435\u043c\u0430\u0454 \u0432\u043f\u0440\u0430\u0432 \u0434\u043b\u044f \u0446\u044c\u043e\u0433\u043e \u043c\u043e\u0434\u0443\u043b\u044f." if is_ukrainian_forced else "No activities for this module."
        activities_content = f"*{no_act_msg}*"
    activities_map = LessonUnitMap(activities_content) if (unit_map is not None and include_activities_tab) else None
    if activities_map is not None:
        for activity_id, start, end in tracked_activity_parts:
            activities_map.track(("activity", activity_id, "vpravy"), start, end, activities_content[start:end])

    # --- TAB 4: Resources ---
    resources_content = ""
    if external_resources:
        resources_content = format_resources_for_mdx(external_resources, is_ukrainian_forced)
    if not resources_content:
        no_res_msg = "\u041d\u0435\u043c\u0430\u0454 \u0437\u043e\u0432\u043d\u0456\u0448\u043d\u0456\u0445 \u0440\u0435\u0441\u0443\u0440\u0441\u0456\u0432 \u0434\u043b\u044f \u0446\u044c\u043e\u0433\u043e \u043c\u043e\u0434\u0443\u043b\u044f." if is_ukrainian_forced else "No external resources for this module."
        resources_content = f"*{no_res_msg}*"

    # =========================================================================
    # Process lesson content (Tab 1 only)
    # =========================================================================

    # =========================================================================
    # Apply shared transforms to all content blocks
    # =========================================================================
    def _apply_shared_transforms(
        text: str, strip_bad_forms: bool = False, track: LessonUnitMap | None = None
    ) -> str:
        """Apply callout conversion, slug links, HTML fixes, comments, stories, dialogues.

        Each transform runs on its own `EditLog`; with `track` its edit record is carried.
        """
        def step(transform: str, apply: Callable[[EditLog], None]) -> None:
            nonlocal text
            log = EditLog(text, record=track is not None)
            apply(log)
            if track is not None:
                track.carry_log(log, transform)
            text = log.text

        step("convert_folk_content_blocks", edit_convert_folk_content_blocks)
        step("convert_callouts", lambda log: edit_convert_callouts(log, is_ukrainian_forced))
        step("resolve_slug_links", edit_resolve_slug_links)
        step("convert_bad_form_markers", lambda log: edit_convert_bad_form_markers(log, strip_only=strip_bad_forms))
        step("fix_html_for_jsx", edit_fix_html_for_jsx)
        step("strip_html_comments", lambda log: log.sub(r'<!--.*?-->\n?', '', flags=re.DOTALL))
        step("process_story_sections", edit_process_story_sections)
        step("process_dialogues", edit_process_dialogues)
        return text

    lesson_content = _apply_shared_transforms(lesson_content, track=unit_map)

    # We pass strip_bad_forms=True to vocab and activities because they contain JSON-embedded JSX props.
    # Putting <del> inside a JSON string value would render literal <del> text in a card instead of semantic strikethrough.
    vocab_content = _apply_shared_transforms(vocab_content, strip_bad_forms=True)
    if include_activities_tab:
        activities_content = _apply_shared_transforms(activities_content, strip_bad_forms=True, track=activities_map)

    resources_content = _apply_shared_transforms(resources_content)

    # Remove duplicate H1 title (from lesson tab only)
    log = edit(lesson_content)
    log.sub(r'^#\s+[^\n]+\n', '', count=1, flags=re.MULTILINE)
    lesson_content = carry("remove_duplicate_h1", log)

    # Add emojis to H2 section headings (data-driven)
    _HEADING_RULES = [
        ('\u041f\u0456\u0434\u0441\u0443\u043c\u043e\u043a',            '\U0001f4cb', r'Summary|\u041f\u0456\u0434\u0441\u0443\u043c\u043e\u043a',                                                                  'lesson'),
        ('\u0421\u0430\u043c\u043e\u043e\u0446\u0456\u043d\u043a\u0430',          '\u2705', r'Self-Assessment|\u0421\u0430\u043c\u043e\u043e\u0446\u0456\u043d\u043a\u0430',                                                         'lesson'),
        ('\u0417\u043e\u0432\u043d\u0456\u0448\u043d\u0456 \u0440\u0435\u0441\u0443\u0440\u0441\u0438',    '\U0001f517', r'External Resources?|\u0417\u043e\u0432\u043d\u0456\u0448\u043d\u0456 \u0440\u0435\u0441\u0443\u0440\u0441\u0438|Resources|\u0420\u0435\u0441\u0443\u0440\u0441\u0438',                              'resources'),
        ('\u041a\u0443\u043b\u044c\u0442\u0443\u0440\u0430',            '\U0001f3fa', r'Culture|\u041a\u0443\u043b\u044c\u0442\u0443\u0440\u0430|Cultural Context|\u041a\u0443\u043b\u044c\u0442\u0443\u0440\u043d\u0438\u0439 \u043a\u043e\u043d\u0442\u0435\u043a\u0441\u0442|Folk Culture|\u041d\u0430\u0440\u043e\u0434\u043d\u0430 \u043a\u0443\u043b\u044c\u0442\u0443\u0440\u0430', 'lesson'),
        ('\u0406\u0441\u0442\u043e\u0440\u0438\u0447\u043d\u0438\u0439 \u043a\u043e\u043d\u0442\u0435\u043a\u0441\u0442', '\U0001f570\ufe0f',  r'History|Historical Context|\u0406\u0441\u0442\u043e\u0440\u0438\u0447\u043d\u0438\u0439 \u043a\u043e\u043d\u0442\u0435\u043a\u0441\u0442|Heritage|\u0421\u043f\u0430\u0434\u0449\u0438\u043d\u0430',                   'lesson'),
    ]
    # The heading text itself (`\g<1>`) is reported as kept in place; the marker is the edit.
    content_blocks = {'lesson': edit(lesson_content), 'resources': EditLog(resources_content, record=False)}
    for uk_text, emoji, pattern, target in _HEADING_RULES:
        replacement = uk_text if is_ukrainian_forced else r'\g<1>'
        content_blocks[target].sub(rf'^#{{1,2}} ({pattern})', f'## {emoji} {replacement}', flags=re.MULTILINE)
    lesson_content = carry("heading_emojis", content_blocks['lesson'])
    resources_content = content_blocks['resources'].text

    # =========================================================================
    # Wrap in Tabs
    # =========================================================================
    tabs = [
        ("Lesson",     "\u0423\u0440\u043e\u043a",    lesson_content),
        ("Vocabulary", "\u0421\u043b\u043e\u0432\u043d\u0438\u043a",  vocab_content),
    ]
    if include_activities_tab:
        tabs.append(
            ("Activities", "\u0417\u043e\u0448\u0438\u0442" if is_a2_2_preview else "\u0412\u043f\u0440\u0430\u0432\u0438", activities_content)
        )
    tabs.append(("Resources", "\u0420\u0435\u0441\u0443\u0440\u0441\u0438", resources_content))
    def _tab_label(en: str, uk: str) -> str:
        if is_ukrainian_forced:
            return uk
        # A1 is bilingual: Ukrainian first, English support after.
        if lvl == "a1":
            return f"{uk} — {en}"
        return en

    tabs_open = '\n<Tabs syncKey="module-tab">\n'
    tab_items_list: list[str] = []
    tab_content_offsets: list[int] = []  # where each tab's stripped content starts in `tabbed`
    position = len(tabs_open)
    for en, uk, content in tabs:
        if tab_items_list:
            position += 1  # the newline joining tab items
        opening = f'<TabItem label="{_tab_label(en, uk)}">\n\n'
        tab_content_offsets.append(position + len(opening))
        item = f'{opening}{content.strip()}\n\n</TabItem>'
        tab_items_list.append(item)
        position += len(item)
    tab_items = '\n'.join(tab_items_list)
    tabbed = f'{tabs_open}{tab_items}\n</Tabs>\n\n<HashTabSync />\n'
    if unit_map is not None:
        # The tabs are wrapped from the stripped contents; carry each mapped tab into the
        # wrapped document (its content is at a known offset: the wrapping is two
        # insertions), then keep one map in the document's coordinates.
        def wrap_tab(tab_map: LessonUnitMap, content: str, tab_index: int) -> None:
            log = EditLog(content)
            log.strip()
            tab_map.carry_log(log, "strip_tab_content")
            stripped = log.text
            offset = tab_content_offsets[tab_index]
            log = EditLog(stripped)
            log.apply(
                [Edit(0, 0, tabbed[:offset]), Edit(len(stripped), len(stripped), tabbed[offset + len(stripped):])],
                tabbed,
            )
            tab_map.carry_log(log, "wrap_tabs")

        wrap_tab(unit_map, lesson_content, 0)
        if activities_map is not None:
            wrap_tab(activities_map, activities_content, 2)
            unit_map.adopt(activities_map)

    import_lines = [
        "import Quiz from '@site/src/components/Quiz';",
        "import MatchUp from '@site/src/components/MatchUp';",
        "import FillIn from '@site/src/components/FillIn';",
        "import TrueFalse from '@site/src/components/TrueFalse';",
        "import Unjumble from '@site/src/components/Unjumble';",
        "import GroupSort from '@site/src/components/GroupSort';",
        "import Anagram from '@site/src/components/Anagram';",
        "import ErrorCorrection from '@site/src/components/ErrorCorrection';",
        "import { ErrorCorrectionItem } from '@site/src/components/ErrorCorrection';",
        "import Cloze from '@site/src/components/Cloze';",
        "import Select from '@site/src/components/Select';",
        "import Translate from '@site/src/components/Translate';",
        "import MarkTheWords from '@site/src/components/MarkTheWords';",
        "import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';",
        "import HighlightMorphemes from '@site/src/components/HighlightMorphemes';",
        "import { HighlightMorphemesActivity } from '@site/src/components/HighlightMorphemes';",
    ]
    for component in ("ClipPlayer", "RitualSequencing", "VariantComparison", "MotifFormula", "PerformanceActivity", "PrimaryReading", "PhraseTable"):
        if re.search(rf"<{component}\b", tabbed):
            import_lines.append(optional_imports[component])
    import_lines.extend([
        "import EssayResponse from '@site/src/components/EssayResponse';",
        "import ComparativeStudy from '@site/src/components/ComparativeStudy';",
        "import ReadingActivity from '@site/src/components/ReadingActivity';",
        "import CriticalAnalysis from '@site/src/components/CriticalAnalysis';",
        "import AuthorialIntent from '@site/src/components/AuthorialIntent';",
    ])
    for component in ("MythBuster", "HighCultureBridge"):
        if re.search(rf"<{component}\b", tabbed):
            import_lines.append(optional_imports[component])
    import_lines.extend([
        "import SourceEvaluation from '@site/src/components/SourceEvaluation';",
        "import Debate from '@site/src/components/Debate';",
        "import EtymologyTrace from '@site/src/components/EtymologyTrace';",
        "import GrammarIdentify from '@site/src/components/GrammarIdentify';",
        "import PaleographyAnalysis from '@site/src/components/PaleographyAnalysis';",
        "import DialectComparison from '@site/src/components/DialectComparison';",
        "import TranslationCritique from '@site/src/components/TranslationCritique';",
        "import Transcription from '@site/src/components/Transcription';",
        "import Observe from '@site/src/components/Observe';",
        "import Order from '@site/src/components/Order';",
        "import CountSyllables from '@site/src/components/CountSyllables';",
        "import DivideWords from '@site/src/components/DivideWords';",
        "import OddOneOut from '@site/src/components/OddOneOut';",
        "import PickSyllables from '@site/src/components/PickSyllables';",
        "import LetterGrid from '@site/src/components/LetterGrid';",
        "import FlashcardDeck from '@site/src/components/FlashcardDeck';",
        "import VocabCard from '@site/src/components/VocabCard';",
        "import DialogueBox from '@site/src/components/DialogueBox';",
        "import HashTabSync from '@site/src/components/HashTabSync';",
        "import ActivityHelp from '@site/src/components/ActivityHelp';",
        "import YouTubeVideo from '@site/src/components/YouTubeVideo';",
        "import WatchAndRepeat from '@site/src/components/WatchAndRepeat';",
        "import Classify from '@site/src/components/Classify';",
        "import ImageToLetter from '@site/src/components/ImageToLetter';",
        "import ActivityPlaceholder from '@site/src/components/ActivityPlaceholder';",
        "import { Tabs, TabItem } from '@astrojs/starlight/components';",
    ])
    imports = "\n".join(import_lines)

    # Build MDX: the tabs are preceded by the frontmatter and imports (one insertion).
    parts = [frontmatter, imports, '']
    log = edit(tabbed)
    log.insert(0, '\n'.join(parts) + '\n')
    document = carry("assemble_document", log)

    log = edit(document)
    edit_normalize_mdx(log)
    return carry("normalize_mdx", log)


def get_modules_from_manifest(target_level: str | None = None) -> list[Module]:
    """Get list of modules to process from manifest."""
    return [
        module
        for level in load_manifest().get("levels", {})
        if target_level is None or level == target_level
        for module in get_modules_for_level(level)
    ]


def main(word_card_links: LessonCardLinks | None = None, word_card_link_report: list[dict] | None = None):
    """CLI entry point for MDX generation."""
    args = sys.argv[1:]

    # Parse --validate flag
    validate_after = '--validate' in args
    args = [a for a in args if a != '--validate']

    print('\n\U0001f680 MDX Generator (Manifest-Driven)\n', flush=True)

    target_level = None
    target_module = None
    lang_pair = 'l2-uk-en'

    if args:
        if args[0].endswith('.md'):
            # Specific file logic: extract level and slug from path
            file_path = Path(args[0])
            level_from_path = file_path.parent.name
            slug = to_bare_slug(file_path.stem)

            # Find all modules with this slug from manifest
            all_available_modules = get_modules_from_manifest()
            matching_modules = [m for m in all_available_modules if m.slug == slug]

            if not matching_modules:
                print(f"  \u26a0\ufe0f  Could not find module with slug '{slug}' in manifest for: {args[0]}")
                sys.exit(1)

            # Filter by level from path
            mod_obj = None
            for m in matching_modules:
                if m.level.lower() == level_from_path.lower():
                    mod_obj = m
                    break

            # If no level match, take the first one (fallback)
            if not mod_obj:
                mod_obj = matching_modules[0]
                print(f"  \u2139\ufe0f  Using fallback module mapping: {mod_obj.level}/{mod_obj.slug}")

            process_modules = [mod_obj]
        else:
            lang_pair = args[0]
            target_level = args[1].lower() if len(args) > 1 else None
            target_module = int(args[2]) if len(args) > 2 else None
            process_modules = get_modules_from_manifest(target_level)
    else:
        process_modules = get_modules_from_manifest()

    print(f'Source: curriculum/{lang_pair}/', flush=True)
    print('Output: site/src/content/docs/\n', flush=True)

    # Load EXTERNAL RESOURCES
    external_resources_file = PROJECT_ROOT / 'docs' / 'resources' / 'external_resources.yaml'
    all_resources = {}
    if external_resources_file.exists():
        with open(external_resources_file, encoding='utf-8') as f:
            resources_data = yaml.safe_load(f)
            all_resources = resources_data.get('resources', {})
        print(f'\U0001f4da Loaded {len(all_resources)} modules with external resources\n', flush=True)

    current_level = None
    for mod in process_modules:
        if target_module and mod.local_num != target_module:
            continue

        if mod.level != current_level:
            print(f'\U0001f4c1 Level {mod.level.upper()}')
            current_level = mod.level
            output_dir = STARLIGHT_DOCS_DIR / mod.level
            output_dir.mkdir(parents=True, exist_ok=True)

        # Find the physical file. Newer v7 modules use a folder layout:
        # a1/<slug>/module.md with sibling activities/vocabulary/resources YAML.
        level_dir = CURRICULUM_DIR / lang_pair / mod.level
        md_file = level_dir / f"{mod.slug}.md"
        module_dir = level_dir / mod.slug

        if not md_file.exists():
            folder_md_file = module_dir / "module.md"
            if folder_md_file.exists():
                md_file = folder_md_file
            else:
                print(f"DEBUG: Checked path {md_file.absolute()}")
                print(f"DEBUG: Checked path {folder_md_file.absolute()}")
                print(f"  \u26a0\ufe0f  Physical file not found for slug '{mod.slug}' in {mod.level}")
                continue

        # Read and convert
        md_content = md_file.read_text(encoding='utf-8')

        # Load META
        meta_file = level_dir / 'meta' / f"{mod.slug}.yaml"

        meta_data = None
        if meta_file.exists():
            try:
                with open(meta_file, encoding='utf-8') as f:
                    meta_data = yaml.safe_load(f)
            except Exception as e:
                print(f'\n\u274c CRITICAL: Error parsing YAML metadata for {mod.slug}: {e}')
                sys.exit(1)

        # Load PLAN file for title/subtitle
        plan_data = None
        plan_level = base_level(mod.level, manifest=CURRICULUM_DIR / lang_pair / 'curriculum.yaml')
        plan_file = CURRICULUM_DIR / lang_pair / 'plans' / plan_level / f"{mod.slug}.yaml"
        if plan_file.exists():
            try:
                with open(plan_file, encoding='utf-8') as f:
                    plan_data = yaml.safe_load(f)
                    if meta_data is None:
                        meta_data = {}
                    if plan_data and 'title' in plan_data and 'title' not in meta_data:
                        meta_data['title'] = plan_data['title']
                    if plan_data and 'subtitle' in plan_data and 'subtitle' not in meta_data:
                        meta_data['subtitle'] = plan_data['subtitle']
                    if plan_data and 'readings' in plan_data:
                        meta_data['readings'] = plan_data['readings']
            except Exception as e:
                print(f'\n\u274c CRITICAL: Error parsing plan file for {mod.slug}: {e}')
                sys.exit(1)

        # Load VOCABULARY
        vocab_file = level_dir / 'vocabulary' / f"{mod.slug}.yaml"
        if not vocab_file.exists():
            folder_vocab_file = module_dir / "vocabulary.yaml"
            if folder_vocab_file.exists():
                vocab_file = folder_vocab_file

        vocab_items = None
        if vocab_file.exists():
            try:
                with open(vocab_file, encoding='utf-8') as f:
                    v_data = yaml.safe_load(f)
                    if isinstance(v_data, list):
                        vocab_items = v_data
                    elif isinstance(v_data, dict) and 'items' in v_data:
                        vocab_items = v_data['items']
            except Exception as e:
                print(f'\n\u274c CRITICAL: Error parsing YAML vocabulary for {mod.slug}: {e}')
                sys.exit(1)

        # Load ACTIVITIES
        yaml_file = level_dir / 'activities' / f"{mod.slug}.yaml"
        if not yaml_file.exists():
            folder_yaml_file = module_dir / "activities.yaml"
            if folder_yaml_file.exists():
                yaml_file = folder_yaml_file

        yaml_activities = None
        if yaml_file.exists():
            parser = ActivityParser()
            try:
                yaml_activities = parser.parse(yaml_file)
            except Exception as e:
                print(f'\n\u274c CRITICAL: Error parsing YAML activities for {mod.slug}: {e}')
                sys.exit(1)

        # Load ACTIVITY PLANS (fallback when activities not yet built)
        plans_file = level_dir / 'activities' / f"{mod.slug}-plans.yaml"
        loaded_activity_plans = None
        if not yaml_activities and plans_file.exists():
            try:
                with open(plans_file, encoding='utf-8') as f:
                    p_data = yaml.safe_load(f)
                    if isinstance(p_data, list):
                        loaded_activity_plans = p_data
            except Exception as e:
                print(f'  \u26a0\ufe0f  Error parsing activity plans for {mod.slug}: {e}')

        # EXTERNAL RESOURCES
        module_id = f"{mod.level}-{mod.slug}"
        module_resources = all_resources.get(module_id, {})

        folder_resources_file = module_dir / "resources.yaml"
        if folder_resources_file.exists():
            try:
                with open(folder_resources_file, encoding='utf-8') as f:
                    resource_data = yaml.safe_load(f)
                if isinstance(resource_data, list | dict):
                    module_resources = resource_data
            except Exception as e:
                print(f'\n❌ CRITICAL: Error parsing YAML resources for {mod.slug}: {e}')
                sys.exit(1)

        # Add pronunciation videos from plan to resources
        if isinstance(module_resources, dict) and plan_data and plan_data.get("pronunciation_videos"):
            pv = plan_data["pronunciation_videos"]
            yt_resources = module_resources.get("youtube", [])
            if pv.get("overview"):
                yt_resources.append({"title": "Alphabet Overview", "url": pv["overview"],
                                     "source": pv.get("credit", "")})
            if pv.get("poster"):
                yt_resources.append({"title": "Alphabet Poster", "url": pv["poster"],
                                     "source": pv.get("credit", "")})
            if pv.get("playlist"):
                yt_resources.append({"title": "Letter Pronunciation Playlist", "url": pv["playlist"],
                                     "source": pv.get("credit", "")})
            for letter, url in (pv.get("letters") or {}).items():
                yt_resources.append({"title": f"Літера {letter}", "url": url,
                                     "source": pv.get("credit", "")})
            if yt_resources:
                module_resources["youtube"] = yt_resources

        # Detect pipeline version and build status
        pv, bs = detect_pipeline_info(level_dir, mod.slug)
        output_file = output_dir / f'{mod.slug}.mdx'
        if output_file.exists() and (pv is None or bs is None):
            existing_fm, _ = parse_frontmatter(output_file.read_text(encoding='utf-8'))
            if pv is None and isinstance(existing_fm.get("pipeline"), str):
                pv = existing_fm["pipeline"]
            if bs is None and isinstance(existing_fm.get("build_status"), str):
                bs = existing_fm["build_status"]

        mdx_content = generate_mdx(md_content, mod.local_num, yaml_activities, meta_data, vocab_items, module_resources, mod.level, pipeline_version=pv, build_status=bs, activity_plans=loaded_activity_plans,
                                   vocabulary_source=vocab_file, word_card_links=word_card_links,
                                   word_card_link_report=word_card_link_report)

        # Write output
        output_file.write_text(mdx_content, encoding='utf-8')  # codeql[py/clear-text-storage-sensitive-data] - .mdx curriculum content, never sensitive data

    print('\n\u2705 MDX generation complete!')

    # Run validation if --validate flag was set
    if validate_after:
        print('\n' + '=' * 50)
        print('Running MDX validation...\n')
        import subprocess
        validate_args = [str(project_interpreter()), str(SCRIPT_DIR / 'validate_mdx.py'), lang_pair]
        if target_level:
            validate_args.append(target_level)
        if target_module:
            validate_args.append(str(target_module))
        try:
            result = subprocess.run(validate_args, timeout=_VALIDATE_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired as exc:
            print(f"MDX validation timed out after {exc.timeout}s", file=sys.stderr)
            sys.exit(_TIMEOUT_RETURN_CODE)
        sys.exit(result.returncode)
