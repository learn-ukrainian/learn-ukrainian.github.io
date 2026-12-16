#!/usr/bin/env python3
"""Generate the machine-readable level arc YAML from the reviewed arc document.

The arc document (docs/epics/fresh-build-<level>-arc.md) is the reviewed
source of truth. This script parses its position tables deterministically and
emits curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml. No arc content is
typed by hand: every string in the YAML is copied from the document by the
parser, and any table cell the parser cannot read fails generation with the
row quoted.

For non-A1 levels the YAML additionally carries the level's immersion band
mapping, parsed from the document's §7 band table (tables only — prose in §7
fails generation): a top-level ``immersion_bands`` list of
``{start, end, band_key}`` ranges plus a per-position ``band_key`` filled from
those ranges, validated against IMMERSION_POLICIES in scripts/curriculum/pedagogy_config.py.
A1 declares ``a1-orientation`` only at position 1; ordinary positions retain
vocabulary-selected immersion and no per-position key.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path
from typing import NoReturn

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]

ARC_DOC_REL = "docs/epics/fresh-build-{level}-arc.md"
A1_PLAN_V4_DOC_REL = "plans/a1-plan-v4.md"
A1_PLAN_V4_SECTION2_REL = "plans/a1-plan-v4-section-2.md"
LEGACY_A1_ARC_DOC_REL = "docs/epics/fresh-build-a1-arc.md"
ARC_OUT_REL = "curriculum/l2-uk-en/lesson-plans/{level}/_arc.yaml"
MANIFEST_REL = "curriculum/l2-uk-en/curriculum.yaml"
SUPPORTED_LEVELS = ("a1", "a2", "b1", "b2")
CTO_RULING_2026_12_16 = "ruling: claude-cto 2026-12-16"

# Deterministic ASCII slug map keyed by verbatim Ukrainian lesson title in plans/a1-plan-v4.md.
# Moving a lesson in the plan's tables moves its slug and fails --check.
# Trial slugs sounds-letters-and-hello (lesson 1) and my-family (lesson 12, C1 ruling) stay fixed
# to match scripts/build/fresh/a1_trial.yaml.
A1_PLAN_V4_SLUGS: dict[str, str] = {
    # Section 1. Читаємо (Reading), lessons 1–8
    "Перші літери, перші слова": "sounds-letters-and-hello",
    "Уся абетка": "whole-alphabet",
    "Голосні й наголос": "vowels-and-stress",
    "Я, ю, є, ї": "ya-yu-ye-yi",
    "Дзвінкі й глухі": "voiced-and-voiceless",
    "М'які приголосні, м'який знак": "soft-consonants-and-soft-sign",
    "Апостроф. Числа 0–10": "apostrophe-and-numbers-0-10",
    "Повторення: читаю!": "review-reading",
    # Section 2. Знайомство (Meeting people), lessons 9–14
    "Хто я?": "who-am-i",
    "Мова і національність": "language-and-nationality",
    "Хто це? Що це?": "who-and-what",
    "Моя сім'я": "my-family",
    "У мене є…": "i-have",
    "Повторення 2": "review-meeting-people",
    # Section 3. Мій світ (My world), lessons 15–22
    "Він, вона, воно": "things-have-gender",
    "Професії": "professions",
    "Який? Яка? Яке?": "what-is-it-like",
    "Кольори": "colors",
    "Числа до 100": "numbers-to-100",
    "Цей і той": "this-and-that",
    "Багато": "many-things",
    "Повторення 3": "review-my-world",
    # Section 4. Дії (Actions), lessons 23–30
    "Я люблю…": "what-i-like",
    "Що ти робиш?": "verbs-group-one",
    "Я говорю": "verbs-group-two",
    "Хочу і можу": "i-want-i-can",
    "Їсти, пити, спати": "eat-drink-sleep",
    "Питання": "questions",
    "Мій ранок": "my-morning",
    "Повторення 4": "review-actions",
    # Section 5. Час (Time), lessons 31–37
    "Котра година?": "what-time",
    "Дні тижня": "days-of-the-week",
    "Місяці й пори року": "months-and-seasons",
    "Погода": "weather",
    "Мій день": "my-day",
    "Вільний час": "free-time",
    "Повторення 5": "review-time",
    # Section 6. Місця (Places), lessons 38–45
    "Де?": "where-is-it",
    "Мій дім": "my-home",
    "Моє місто": "my-city",
    "Куди?": "where-to",
    "Де чи куди?": "around-the-city",
    "Транспорт": "transport",
    "Звідки?": "where-from",
    "Повторення 6": "review-places",
    # Section 7. Їжа й покупки (Food and shopping), lessons 46–51
    "Їжа і напої": "food-and-drink",
    "Я їм, я п'ю": "i-eat-i-drink",
    "У кафе": "at-the-cafe",
    "Покупки": "shopping",
    "Кого ти бачиш?": "people-around-me",
    "Повторення 7": "review-food-and-shopping",
    # Section 8. Спілкування (Talking to people), lessons 52–57
    "Звертання": "hey-friend",
    "Прохання": "please-do-this",
    "Бо і тому що": "linking-ideas",
    "У магазині": "at-the-shop",
    "Свята": "holidays",
    "Повторення 8": "review-talking-to-people",
    # Section 9. Учора і завтра (Past and future), lessons 58–65
    "Що ти робив?": "what-happened",
    "Учора": "yesterday",
    "Що ти будеш робити?": "what-will-happen",
    "Мої плани": "my-plans",
    "Моя історія": "my-story",
    "Здоров'я": "health",
    "Допоможіть!": "emergencies",
    "Фінал A1": "a1-finale",
}

PLAN_V4_S1_HEADER = ["#", "Lesson", "At the end you can", "Short exchange", "old", "OHO"]
PLAN_V4_MAIN_HEADER = ["#", "Lesson", "At the end you can", "old", "OHO"]
PLAN_V4_SECTION_RE = re.compile(r"^### Section (\d+)\.\s+.+?,\s+lessons\s+(\d+)\s*[–-]\s*(\d+)\s*$")
PLAN_V4_LESSON_DETAIL_RE = re.compile(r"^### Lesson (\d+)\.\s+(.+?)\s*$")
PLAN_V4_TOTAL_RE = re.compile(r"flat list of (\d+) provisional lessons")
UKRAINIAN_ALPHABET_SET = frozenset("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩьЮЯ")
_UK_WORD_RE = re.compile(r"[А-Яа-яЄєЇїІіҐґ]+(?:['-][А-Яа-яЄєЇїІіҐґ]+)*")
_STRESS_MARKS_RE = re.compile(r"[\u0300\u0301]")
_APOSTROPHE_TRANS = str.maketrans({"\u2019": "'", "\u02bc": "'", "\u2018": "'", "\u2010": "-", "\u2011": "-"})
_PROPER_NOUNS = frozenset(
    {
        "Україна",
        "Київ",
        "Києві",
        "Львів",
        "Одеса",
        "Харків",
        "Європа",
        "Тернопіль",
        "Ярина",
        "Бойко",
        "Канади",
        "Англії",
        "Нью-Йорка",
        "США",
    }
)
_TIER_RANK = {"recognise": 0, "use_with_model": 1, "use_alone": 2}

try:
    from scripts.curriculum.pedagogy_config import IMMERSION_POLICIES, _immersion_track_key
except ModuleNotFoundError:  # running as a bare script: repo root not on sys.path yet
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from scripts.curriculum.pedagogy_config import IMMERSION_POLICIES, _immersion_track_key

LITERACY_HEADER = ["Pos", "Slug", "Phase", "Job", "Inventory (letters / signs)", "Skills duty", "Est. lessons"]
MAIN_HEADER = ["Pos", "Slug", "Phase", "One-sentence job", "Skills duty", "L"]
BAND_TABLE_HEADER = ["Positions", "Band key", "Advisory Ukrainian share"]

SKILL_CODES = ("W", "Li", "R")
# Skill-code vocabulary per level, after each document's own §5 legend
# (A1 and B2 add S speaking; A2/B1 use W writing, Li listening, R reading).
LEVEL_SKILL_CODES: dict[str, tuple[str, ...]] = {"a1": ("W", "Li", "R", "S"), "b2": ("W", "Li", "R", "S")}
SKILLS_NONE = "—"
SKILLS_ALL = "all"

TABLE_SEPARATOR_RE = re.compile(r"^\|[\s:|-]*-[\s:|-]*\|?\s*$")
BACKTICK_RE = re.compile(r"`([^`]*)`")
LINE_REF_RE = re.compile(r"^:(\d+)(?:-(\d+))?$")
UNBACKTICKED_LINE_REF_RE = re.compile(r"(?<![\w`]):\d+(?:[-–]\d+)?")
PAREN_GROUP_RE = re.compile(r"\([^)]*\)")
BOLD_LETTER_COUNT_RE = re.compile(r"\*\*(\d+) letters\*\*")
POSITION_INT_RE = re.compile(r"^\d+$")
POSITION_RANGE_RE = re.compile(r"^(\d+)\s*[–-]\s*(\d+)$")
STATED_TOTAL_RE = re.compile(r"orientation only and total (\d+)")
STATED_TOTAL_SENTENCE_RE = re.compile(r"[^.]*orientation only and total \d+\.", re.S)
BAND_SECTION_RE = re.compile(r"^## 7\.\s")
SECTION_HEADING_RE = re.compile(r"^## ")


class ArcGenerationError(Exception):
    """The arc document cannot be parsed deterministically."""


def _fail(raw_row: str, message: str) -> NoReturn:
    raise ArcGenerationError(f"{message}\n  row: {raw_row.strip()}")


def _split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _find_position_tables(doc_text: str, level: str) -> dict[str, list[tuple[str, list[str]]]]:
    """Return {'literacy': rows, 'main': rows} — (raw line, cells) per data row.

    A position table is a Markdown table whose first two header cells are
    ``Pos`` / ``Slug``. Exactly two shapes are known; any other shape fails.
    A literacy table is expected at A1 only: at any other level it fails,
    because letters are an A1-only inventory.
    """
    lines = doc_text.splitlines()
    found: dict[str, list[tuple[str, list[str]]]] = {}
    i = 0
    while i < len(lines):
        if not lines[i].strip().startswith("|") or i + 1 >= len(lines) or not TABLE_SEPARATOR_RE.match(lines[i + 1]):
            i += 1
            continue
        header = _split_row(lines[i])
        rows: list[tuple[str, list[str]]] = []
        j = i + 2
        while j < len(lines) and lines[j].strip().startswith("|"):
            rows.append((lines[j], _split_row(lines[j])))
            j += 1
        i = j
        if header[:2] != ["Pos", "Slug"]:
            continue
        if header == LITERACY_HEADER:
            shape = "literacy"
        elif header == MAIN_HEADER:
            shape = "main"
        else:
            raise ArcGenerationError(f"unknown position-table header: {header!r}")
        if shape == "literacy" and level != "a1":
            raise ArcGenerationError(
                f"literacy position table found, but level {level!r} has no literacy phase; "
                "letters are an A1-only inventory"
            )
        if shape in found:
            raise ArcGenerationError(f"duplicate {shape} position table in the arc document")
        found[shape] = rows
    required = {"literacy", "main"} if level == "a1" else {"main"}
    missing = required - found.keys()
    if missing:
        raise ArcGenerationError(f"position table(s) not found in the arc document: {sorted(missing)}")
    return found


def _stated_lesson_total(doc_text: str) -> tuple[int, str]:
    """The lesson total stated in the sizing paragraph after the main table.

    The paragraph immediately following the main position table must contain
    the sentence "… orientation only and total <N>." exactly once. Returns
    (N, sentence). Any deviation fails generation: the stated total is a
    review anchor, not decoration.
    """
    lines = doc_text.splitlines()
    table_end: int | None = None
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and TABLE_SEPARATOR_RE.match(lines[i + 1]):
            header = _split_row(lines[i])
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            if header == MAIN_HEADER:
                table_end = j
                break
            i = j
        else:
            i += 1
    if table_end is None:
        raise ArcGenerationError("main position table not found; cannot locate the stated lesson total")
    paragraph_lines: list[str] = []
    for line in lines[table_end:]:
        if not line.strip():
            if paragraph_lines:
                break
            continue
        paragraph_lines.append(line)
    paragraph = "\n".join(paragraph_lines)
    matches = list(STATED_TOTAL_RE.finditer(paragraph))
    if not matches:
        raise ArcGenerationError(
            "no stated lesson total (…orientation only and total <N>…) found "
            "in the paragraph after the main position table"
        )
    if len(matches) > 1:
        raise ArcGenerationError(
            f"multiple stated lesson totals in the sizing paragraph: {[m.group(0) for m in matches]!r}"
        )
    sentence_match = STATED_TOTAL_SENTENCE_RE.search(paragraph)
    sentence = " ".join(sentence_match.group(0).split()) if sentence_match else paragraph
    return int(matches[0].group(1)), sentence


def _position_int(cell: str, raw_row: str) -> int:
    if POSITION_INT_RE.match(cell):
        return int(cell)
    if POSITION_RANGE_RE.match(cell):
        _fail(raw_row, f"position cell {cell!r} is a range; position rows must be individual integers")
    _fail(raw_row, f"position cell {cell!r} is not an integer")


def _int_cell(cell: str, raw_row: str, what: str) -> int:
    if not POSITION_INT_RE.match(cell):
        _fail(raw_row, f"{what} cell {cell!r} is not an integer")
    return int(cell)


def _slug(cell: str, raw_row: str) -> str:
    text = cell
    if text.startswith("`") and text.endswith("`") and len(text) >= 2:
        text = text[1:-1]
    if not text or "`" in text:
        _fail(raw_row, f"slug cell {cell!r} is not a single backticked slug")
    return text


def _standard_line_refs(raw_row: str) -> list[list[int]]:
    """All backticked ``:NNN`` / ``:NNN-NNN`` references in the row, in order.

    A backticked span starting with ``:`` in any other form fails, an inverted
    range (start > end) fails, and a ``:NNN`` reference outside backticks
    fails: line references must be backticked.
    """
    refs: list[list[int]] = []
    for span in BACKTICK_RE.findall(raw_row):
        if not span.startswith(":"):
            continue
        match = LINE_REF_RE.match(span)
        if not match:
            _fail(raw_row, f"backticked reference `{span}` is not of the form `:NNN` or `:NNN-NNN` (ASCII hyphen)")
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else start
        if start > end:
            _fail(raw_row, f"backticked reference `{span}` is an inverted range ({start} > {end})")
        refs.append([start, end])
    stray = UNBACKTICKED_LINE_REF_RE.search(BACKTICK_RE.sub("", raw_row))
    if stray:
        _fail(raw_row, f"line reference {stray.group(0)!r} must be backticked")
    return refs


def _parse_skills(cell: str, raw_row: str, skill_codes: tuple[str, ...] = SKILL_CODES) -> list[str]:
    text = PAREN_GROUP_RE.sub("", cell)
    tokens = [token.strip() for token in text.split(",")]
    if any(not token for token in tokens):
        _fail(raw_row, f"skills-duty cell {cell!r} has an empty skill token (trailing, leading, or doubled comma)")
    if tokens == [SKILLS_NONE]:
        return []
    if tokens == [SKILLS_ALL]:
        return list(skill_codes)
    skills: list[str] = []
    for token in tokens:
        if token not in skill_codes:
            _fail(
                raw_row, f"skills-duty token {token!r} is not one of {skill_codes}, {SKILLS_NONE!r}, or {SKILLS_ALL!r}"
            )
        if token in skills:
            _fail(raw_row, f"skills-duty cell {cell!r} repeats skill code {token!r}")
        skills.append(token)
    return skills


def _is_cyrillic_letter(token: str) -> bool:
    return len(token) == 1 and "Ѐ" <= token <= "ӿ"


def _parse_letters(inventory_cell: str, raw_row: str) -> list[str]:
    """Letters of a literacy row, per the arc document's inventory rule.

    No bolded ``**N letters**`` count -> empty list, cell not scanned.
    Otherwise: text after the count, parenthesised groups deleted, cut at the
    first semicolon; keep whitespace-split tokens stripped of ``.,:`` that are
    exactly one Cyrillic letter, first occurrence only. Length must equal N.
    """
    match = BOLD_LETTER_COUNT_RE.search(inventory_cell)
    if not match:
        return []
    expected = int(match.group(1))
    text = PAREN_GROUP_RE.sub("", inventory_cell[match.end() :])
    text = text.split(";", 1)[0]
    letters: list[str] = []
    for token in text.split():
        token = token.strip(".,:")
        if _is_cyrillic_letter(token) and token not in letters:
            letters.append(token)
    if len(letters) != expected:
        _fail(
            raw_row,
            f"bolded count says {expected} letters but the rule extracts {len(letters)}: {letters!r}",
        )
    return letters


def parse_positions(doc_text: str, level: str = "a1") -> list[dict]:
    """Parse each row into its own phase and skills duties; no roll-up rows."""
    tables = _find_position_tables(doc_text, level)
    literacy_rows = tables.get("literacy", [])
    main_rows = tables["main"]
    skill_codes = LEVEL_SKILL_CODES.get(level, SKILL_CODES)
    if level == "a1" and not literacy_rows:
        raise ArcGenerationError("literacy position table has no data rows")
    if not main_rows:
        raise ArcGenerationError("main position table has no data rows")

    records: list[dict] = []
    for raw, cells in literacy_rows:
        if len(cells) != len(LITERACY_HEADER):
            _fail(raw, f"literacy row has {len(cells)} cells, expected {len(LITERACY_HEADER)}")
        records.append({
            "position": _position_int(cells[0], raw),
            "slug": _slug(cells[1], raw),
            "est_lessons": _int_cell(cells[6], raw, "Est. lessons"),
            "job": cells[3],
            "inventory_text": cells[4],
            "phase": cells[2],
            "skills_text": cells[5],
            "skills": _parse_skills(cells[5], raw, skill_codes),
            "standard_line_refs": _standard_line_refs(raw),
            "letters": _parse_letters(cells[4], raw),
        })
    data_rows = main_rows

    for raw, cells in data_rows:
        if len(cells) != len(MAIN_HEADER):
            _fail(raw, f"main row has {len(cells)} cells, expected {len(MAIN_HEADER)}")
        if level != "a1":
            if POSITION_RANGE_RE.match(cells[0]):
                _fail(raw, f"position cell {cells[0]!r} is a range; level {level!r} has no literacy roll-up row")
            if BOLD_LETTER_COUNT_RE.search(raw):
                _fail(raw, f"bolded letters count found, but level {level!r} has no literacy inventory")
        records.append(
            {
                "position": _position_int(cells[0], raw),
                "slug": _slug(cells[1], raw),
                "est_lessons": _int_cell(cells[5], raw, "L"),
                "job": cells[3],
                "inventory_text": None,
                "phase": cells[2],
                "skills_text": cells[4],
                "skills": _parse_skills(cells[4], raw, skill_codes),
                "standard_line_refs": _standard_line_refs(raw),
            }
        )

    positions = [record["position"] for record in records]
    if positions != list(range(1, len(records) + 1)):
        raise ArcGenerationError(f"positions are not contiguous from 1 in document order: {positions!r}")
    slugs = [record["slug"] for record in records]
    if len(set(slugs)) != len(slugs):
        duplicates = sorted({slug for slug in slugs if slugs.count(slug) > 1})
        raise ArcGenerationError(f"duplicate slugs in the arc document: {duplicates!r}")

    stated_total, stated_sentence = _stated_lesson_total(doc_text)
    computed_total = sum(record["est_lessons"] for record in records)
    if computed_total != stated_total:
        raise ArcGenerationError(
            f"the stated lesson total is {stated_total} but the est_lessons cells sum to {computed_total}\n"
            f"  sentence: {stated_sentence}"
        )
    return records


def _band_section_lines(doc_text: str) -> list[str]:
    """Lines of the document's ``## 7.`` section, up to the next ``## `` heading."""
    lines = doc_text.splitlines()
    start: int | None = None
    for i, line in enumerate(lines):
        if BAND_SECTION_RE.match(line):
            start = i + 1
            break
    if start is None:
        raise ArcGenerationError("the arc document has no '## 7.' section with the immersion band mapping")
    section: list[str] = []
    for line in lines[start:]:
        if SECTION_HEADING_RE.match(line):
            break
        section.append(line)
    return section


def parse_immersion_bands(doc_text: str) -> list[dict]:
    """Parse the §7 immersion band table into ``{start, end, band_key}`` records.

    Tables only: if §7 holds no band table (a prose mapping), generation stops
    and quotes the prose line — the generator never re-derives a mapping.
    Ranges accept an en dash (U+2013) and an ASCII hyphen; a single position
    ``n`` is ``start: n, end: n``. The band-key cell is backticked in the
    documents and stripped exactly like a slug cell.
    """
    section = _band_section_lines(doc_text)
    band_rows: list[tuple[str, list[str]]] | None = None
    i = 0
    while i < len(section):
        line = section[i]
        if line.strip().startswith("|") and i + 1 < len(section) and TABLE_SEPARATOR_RE.match(section[i + 1]):
            header = _split_row(line)
            j = i + 2
            rows: list[tuple[str, list[str]]] = []
            while j < len(section) and section[j].strip().startswith("|"):
                rows.append((section[j], _split_row(section[j])))
                j += 1
            if header != BAND_TABLE_HEADER:
                raise ArcGenerationError(
                    f"unexpected table in §7 (expected the immersion band table {BAND_TABLE_HEADER!r})\n"
                    f"  row: {line.strip()}"
                )
            if band_rows is not None:
                raise ArcGenerationError("duplicate immersion band table in §7")
            band_rows = rows
            i = j
        else:
            i += 1
    if band_rows is None:
        prose = next((line for line in section if line.strip()), "")
        raise ArcGenerationError(
            "no immersion band table found in §7; the generator parses tables only "
            "and never re-derives a mapping\n"
            f"  line: {prose.strip()}"
        )
    if not band_rows:
        raise ArcGenerationError("immersion band table in §7 has no data rows")

    bands: list[dict] = []
    for raw, cells in band_rows:
        if len(cells) != len(BAND_TABLE_HEADER):
            _fail(raw, f"band-table row has {len(cells)} cells, expected {len(BAND_TABLE_HEADER)}")
        range_cell = cells[0]
        range_match = POSITION_RANGE_RE.match(range_cell)
        if range_match:
            start, end = int(range_match.group(1)), int(range_match.group(2))
        elif POSITION_INT_RE.match(range_cell):
            start = end = int(range_cell)
        else:
            _fail(raw, f"positions cell {range_cell!r} is not a range (1–3 or 1-3) or a single position")
        if start > end:
            _fail(raw, f"positions cell {range_cell!r} is an inverted range ({start} > {end})")
        bands.append({"start": start, "end": end, "band_key": _slug(cells[1], raw)})
    return bands


def _position_band_map(bands: list[dict], records: list[dict], level: str) -> dict[int, str]:
    """Validate the band ranges against the positions and the immersion policy.

    Every band key must exist in IMMERSION_POLICIES of the level's immersion
    policy family, and every position must be covered by exactly one range.
    Returns the per-position band-key map the generator bakes into positions[].
    """
    family = _immersion_track_key(level)
    known_keys = sorted(band["key"] for band in IMMERSION_POLICIES[family])
    for band in bands:
        if band["band_key"] not in known_keys:
            raise ArcGenerationError(
                f"band key {band['band_key']!r} is not in IMMERSION_POLICIES[{family!r}] "
                f"(the immersion policy family for level {level!r}); known keys: {known_keys!r}"
            )
    last = records[-1]["position"]
    covered: dict[int, str] = {}
    for band in bands:
        if band["start"] < 1 or band["end"] > last:
            raise ArcGenerationError(
                f"band range {band['start']}–{band['end']} ({band['band_key']}) lies outside positions 1–{last}"
            )
        for position in range(band["start"], band["end"] + 1):
            if position in covered:
                raise ArcGenerationError(
                    f"position {position} is covered by more than one band range "
                    f"({covered[position]!r} and {band['band_key']!r}); ranges must not overlap"
                )
            covered[position] = band["band_key"]
    missing = [record["position"] for record in records if record["position"] not in covered]
    if missing:
        raise ArcGenerationError(f"position(s) not covered by any band range in §7: {missing!r}")
    return covered


def _manifest_slugs(level: str) -> list[str]:
    manifest = yaml.safe_load((REPO_ROOT / MANIFEST_REL).read_text(encoding="utf-8"))
    return list(manifest["levels"][level]["modules"])


def _normalize_uk_token(token: str) -> str:
    clean = _STRESS_MARKS_RE.sub("", token).translate(_APOSTROPHE_TRANS)
    if clean in _PROPER_NOUNS:
        return clean
    return clean.lower()


def _extract_uk_words(text: str) -> list[str]:
    """Extract normalized Ukrainian word forms in order of appearance, skipping lone soft sign."""
    cleaned = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    cleaned = _STRESS_MARKS_RE.sub("", cleaned).translate(_APOSTROPHE_TRANS)
    words: list[str] = []
    for raw in _UK_WORD_RE.findall(cleaned):
        word = _normalize_uk_token(raw)
        if word == "ь":
            continue
        if word not in words:
            words.append(word)
    return words


def _lesson_detail_blocks(doc_text: str) -> dict[int, list[tuple[int, str]]]:
    """Map lesson number -> list of (1-based line_no, raw_line) under ``### Lesson N. ...`` headings."""
    lines = doc_text.splitlines()
    blocks: dict[int, list[tuple[int, str]]] = {}
    current: int | None = None
    for idx, line in enumerate(lines, start=1):
        match = PLAN_V4_LESSON_DETAIL_RE.match(line)
        if match:
            current = int(match.group(1))
            if current in blocks:
                raise ArcGenerationError(f"duplicate detail heading for Lesson {current} at line {idx}")
            blocks[current] = [(idx, line)]
            continue
        if current is not None and (line.startswith("## ") or line.strip() == "---"):
            current = None
            continue
        if current is not None:
            blocks[current].append((idx, line))
    return blocks


def _find_bullet_line(block: list[tuple[int, str]], prefix: str) -> tuple[int, str] | None:
    for line_no, text in block:
        stripped = text.strip()
        if stripped.startswith(prefix):
            return line_no, stripped[len(prefix) :].strip()
    return None


def _parse_section1_letters(
    detail_blocks: dict[int, list[tuple[int, str]]],
) -> tuple[dict[int, list[str]], dict[int, str | None], dict[int, dict[str, str]]]:
    """Deterministically extract Section 1 (L1–L8) taught letters and rulings from plans/a1-plan-v4.md."""
    letters_by_lesson: dict[int, list[str]] = {}
    inventory_by_lesson: dict[int, str | None] = {}
    rulings_by_lesson: dict[int, dict[str, str]] = {}
    seen: set[str] = set()

    for n in range(1, 9):
        if n not in detail_blocks:
            raise ArcGenerationError(f"Section 1 detail missing '### Lesson {n}.' heading")

    # Lesson 1: explicit "**Letters for blending:** А, О, У, Е, І, М, Н, Т, К, Л, С, Р."
    l1_line = _find_bullet_line(detail_blocks[1], "- **Letters for blending:**")
    if l1_line is None:
        raise ArcGenerationError("Lesson 1 detail missing '- **Letters for blending:**' line")
    l1_letters: list[str] = []
    for tok in l1_line[1].split():
        ch = tok.strip(".,;:")
        if _is_cyrillic_letter(ch):
            ch_norm = ch if ch == "ь" else ch.upper()
            if ch_norm not in l1_letters:
                l1_letters.append(ch_norm)
    if not l1_letters:
        raise ArcGenerationError(f"Lesson 1 Letters for blending parsed zero letters: {l1_line[1]!r}")
    letters_by_lesson[1] = l1_letters
    inventory_by_lesson[1] = f"Letters for blending ({len(l1_letters)}): {' '.join(l1_letters)}"
    seen.update(l1_letters)

    # Lesson 2: C2 ruling assigns В (already present in L2 Words to use: вибачте).
    l2_use = _find_bullet_line(detail_blocks[2], "- **Words to use:**")
    if l2_use is None or "в" not in l2_use[1].lower():
        raise ArcGenerationError("Lesson 2 detail missing '- **Words to use:**' containing В")
    letters_by_lesson[2] = ["В"]
    inventory_by_lesson[2] = "Whole alphabet with model; taught letter (ruling): В"
    rulings_by_lesson[2] = {"В": CTO_RULING_2026_12_16}
    seen.add("В")

    # Lesson 3: Goal "hear и against і" introduces И (І already taught in L1).
    l3_goal = _find_bullet_line(detail_blocks[3], "- **Goal:**")
    if l3_goal is None or " и " not in f" {l3_goal[1].lower()} ":
        raise ArcGenerationError("Lesson 3 detail missing '- **Goal:**' introducing и")
    letters_by_lesson[3] = ["И"]
    inventory_by_lesson[3] = "6 vowel sounds, word stress; taught letter: И"
    seen.add("И")

    # Lesson 4: Heading "### Lesson 4. Я, ю, є, ї" + C2 ruling Й.
    l4_heading = detail_blocks[4][0][1]
    l4_match = PLAN_V4_LESSON_DETAIL_RE.match(l4_heading)
    assert l4_match is not None
    l4_letters: list[str] = []
    for tok in re.split(r"[\s,.;:]+", l4_match.group(2)):
        if _is_cyrillic_letter(tok):
            ch_norm = tok if tok == "ь" else tok.upper()
            if ch_norm not in seen and ch_norm not in l4_letters:
                l4_letters.append(ch_norm)
    if l4_letters != ["Я", "Ю", "Є", "Ї"]:
        raise ArcGenerationError(f"Lesson 4 heading expected Я, Ю, Є, Ї, parsed {l4_letters!r}")
    l4_letters.append("Й")
    letters_by_lesson[4] = l4_letters
    inventory_by_lesson[4] = "Iotated vowels Я Ю Є Ї plus Й (ruling)"
    rulings_by_lesson[4] = {"Й": CTO_RULING_2026_12_16}
    seen.update(l4_letters)

    # Lesson 5: Rules "pairs б–п, д–т, з–с, ж–ш, дж–ч, дз–ц, г–х, ґ–к. ... щ is two sounds." + C2 ruling Ф.
    l5_rules = _find_bullet_line(detail_blocks[5], "- **Rules:**")
    if l5_rules is None:
        raise ArcGenerationError("Lesson 5 detail missing '- **Rules:**' line")
    l5_letters: list[str] = []
    for tok in re.split(r"[\s,.;:–-]+", l5_rules[1]):
        if _is_cyrillic_letter(tok):
            ch_norm = tok if tok == "ь" else tok.upper()
            if ch_norm not in seen and ch_norm not in l5_letters:
                l5_letters.append(ch_norm)
    if "Ф" not in seen and "Ф" not in l5_letters:
        l5_letters.append("Ф")
    letters_by_lesson[5] = l5_letters
    inventory_by_lesson[5] = (
        f"Voiced/voiceless pairs, дж/дз, щ, plus Ф (ruling) ({len(l5_letters)} letters): {' '.join(l5_letters)}"
    )
    rulings_by_lesson[5] = {"Ф": CTO_RULING_2026_12_16}
    seen.update(l5_letters)

    # Lesson 6: Goal "read and write ь" introduces ь.
    l6_goal = _find_bullet_line(detail_blocks[6], "- **Goal:**")
    if l6_goal is None or "ь" not in l6_goal[1].lower():
        raise ArcGenerationError("Lesson 6 detail missing '- **Goal:**' introducing ь")
    letters_by_lesson[6] = ["ь"]
    inventory_by_lesson[6] = "Soft consonants and soft sign: ь"
    seen.add("ь")

    # Lessons 7–8: apostrophe sign (no new letter) and Section 1 review.
    letters_by_lesson[7] = []
    inventory_by_lesson[7] = "Apostrophe (sign, no new letters) and numbers 0–10"
    letters_by_lesson[8] = []
    inventory_by_lesson[8] = "Section 1 reading review; no new letters"

    all_letters = [ch for n in range(1, 9) for ch in letters_by_lesson[n]]
    if len(all_letters) != len(set(all_letters)) or set(all_letters) != UKRAINIAN_ALPHABET_SET:
        missing = sorted(UKRAINIAN_ALPHABET_SET - set(all_letters))
        extra = sorted(set(all_letters) - UKRAINIAN_ALPHABET_SET)
        raise ArcGenerationError(
            f"Section 1 letter inventory must cover the 33 Ukrainian letters exactly once "
            f"(got {len(all_letters)}, missing={missing}, extra={extra})"
        )
    return letters_by_lesson, inventory_by_lesson, rulings_by_lesson


def _merge_history_entry(
    entries: dict[str, dict],
    *,
    form: str,
    tier: str,
    source: str,
    line: int,
    ruling: str | None = None,
    careful_mark: bool = False,
) -> None:
    """Record a word form in a single lesson's history, keeping the highest earned tier."""
    existing = entries.get(form)
    if existing is not None and _TIER_RANK[existing["tier"]] >= _TIER_RANK[tier]:
        return
    record: dict = {"form": form, "tier": tier, "source": source, "line": line}
    if ruling:
        record["ruling"] = ruling
    if careful_mark:
        record["careful_mark"] = True
    entries[form] = record


def _parse_section1_histories(
    detail_blocks: dict[int, list[tuple[int, str]]],
    s1_table_rows: dict[int, tuple[int, list[str]]],
    source_rel: str,
) -> dict[int, dict]:
    """Parse L1–L8 word histories directly from plans/a1-plan-v4.md, applying claude-cto rulings C3/C4/C6."""
    histories: dict[int, dict] = {}

    # Lesson 1: table Short exchange (use_alone), C3 check-in/reply (use_with_model), Words to read (recognise).
    l1_words: dict[str, dict] = {}
    l1_row_line, l1_cells = s1_table_rows[1]
    for w in _extract_uk_words(l1_cells[3]):
        _merge_history_entry(l1_words, form=w, tier="use_alone", source=source_rel, line=l1_row_line)
    l1_conv = _find_bullet_line(detail_blocks[1], "- **Conversation:**")
    if l1_conv is None:
        raise ArcGenerationError("Lesson 1 detail missing '- **Conversation:**' line")
    for w in ("як", "справи", "добре"):
        _merge_history_entry(
            l1_words,
            form=w,
            tier="use_with_model",
            source=source_rel,
            line=l1_conv[0],
            ruling=CTO_RULING_2026_12_16,
        )
    l1_read = _find_bullet_line(detail_blocks[1], "- **Words to read:**")
    if l1_read is None:
        raise ArcGenerationError("Lesson 1 detail missing '- **Words to read:**' line")
    for w in _extract_uk_words(l1_read[1]):
        _merge_history_entry(
            l1_words, form=w, tier="recognise", source=source_rel, line=l1_read[0], careful_mark=True
        )
    histories[1] = {"words": list(l1_words.values())}

    # Lesson 2: Words to use (use_with_model, careful), Exchange extras + Words to recognise (recognise).
    l2_words: dict[str, dict] = {}
    l2_use = _find_bullet_line(detail_blocks[2], "- **Words to use:**")
    l2_rec = _find_bullet_line(detail_blocks[2], "- **Words to recognise:**")
    l2_ex = _find_bullet_line(detail_blocks[2], "- **Exchange:**")
    if l2_use is None or l2_rec is None or l2_ex is None:
        raise ArcGenerationError("Lesson 2 detail missing Exchange / Words to use / Words to recognise")
    for w in _extract_uk_words(l2_use[1]):
        _merge_history_entry(
            l2_words, form=w, tier="use_with_model", source=source_rel, line=l2_use[0], careful_mark=True
        )
    for w in _extract_uk_words(l2_ex[1]):
        if w not in l2_words and w not in l1_words:
            _merge_history_entry(
                l2_words, form=w, tier="recognise", source=source_rel, line=l2_ex[0], careful_mark=True
            )
    for w in _extract_uk_words(l2_rec[1]):
        _merge_history_entry(l2_words, form=w, tier="recognise", source=source_rel, line=l2_rec[0])
    histories[2] = {"words": list(l2_words.values())}

    # Lesson 3: C3 як справи/добре (use_alone), C6 будь ласка (use_with_model), теж/повторіть (use_with_model),
    # Exchange extras + Rules замок + Ear training only (recognise).
    l3_words: dict[str, dict] = {}
    l3_use = _find_bullet_line(detail_blocks[3], "- **Words to use:**")
    l3_ex = _find_bullet_line(detail_blocks[3], "- **Exchange:**")
    l3_rules = _find_bullet_line(detail_blocks[3], "- **Rules:**")
    l3_ear = _find_bullet_line(detail_blocks[3], "- **Ear training only:**")
    if l3_use is None or l3_ex is None or l3_rules is None or l3_ear is None:
        raise ArcGenerationError("Lesson 3 detail missing Rules / Exchange / Words to use / Ear training only")
    for w in _extract_uk_words(l3_use[1]):
        if w in {"як", "справи", "добре"}:
            _merge_history_entry(
                l3_words, form=w, tier="use_alone", source=source_rel, line=l3_use[0], ruling=CTO_RULING_2026_12_16
            )
        elif w in {"будь", "ласка"}:
            _merge_history_entry(
                l3_words,
                form=w,
                tier="use_with_model",
                source=source_rel,
                line=l3_use[0],
                ruling=CTO_RULING_2026_12_16,
            )
        else:
            _merge_history_entry(
                l3_words, form=w, tier="use_with_model", source=source_rel, line=l3_use[0], careful_mark=True
            )
    for w in _extract_uk_words(l3_ex[1]):
        if w not in l3_words and w not in l2_words:
            _merge_history_entry(
                l3_words, form=w, tier="recognise", source=source_rel, line=l3_ex[0], careful_mark=True
            )
    for w in _extract_uk_words(l3_rules[1]):
        _merge_history_entry(l3_words, form=w, tier="recognise", source=source_rel, line=l3_rules[0])
    for w in _extract_uk_words(l3_ear[1]):
        _merge_history_entry(l3_words, form=w, tier="recognise", source=source_rel, line=l3_ear[0])
    histories[3] = {"words": list(l3_words.values())}

    # Lesson 4: Words to use (use_with_model, careful), Exchange extras (це per C4 + Тернопіль), Words to recognise.
    l4_words: dict[str, dict] = {}
    l4_use = _find_bullet_line(detail_blocks[4], "- **Words to use:**")
    l4_rec = _find_bullet_line(detail_blocks[4], "- **Words to recognise:**")
    l4_ex = _find_bullet_line(detail_blocks[4], "- **Exchange (on a train):**")
    if l4_use is None or l4_rec is None or l4_ex is None:
        raise ArcGenerationError("Lesson 4 detail missing Exchange / Words to use / Words to recognise")
    for w in _extract_uk_words(l4_use[1]):
        _merge_history_entry(
            l4_words, form=w, tier="use_with_model", source=source_rel, line=l4_use[0], careful_mark=True
        )
    for w in _extract_uk_words(l4_rec[1]):
        _merge_history_entry(l4_words, form=w, tier="recognise", source=source_rel, line=l4_rec[0])
    for w in _extract_uk_words(l4_ex[1]):
        if w not in l4_words and w not in l2_words:
            _merge_history_entry(
                l4_words,
                form=w,
                tier="recognise",
                source=source_rel,
                line=l4_ex[0],
                ruling=CTO_RULING_2026_12_16 if w == "це" else None,
                careful_mark=(w != "це"),
            )
    histories[4] = {"words": list(l4_words.values())}

    # Lesson 5: Words to use (use_with_model — modelled café order, C4 for кава/чай), Rules/Exchange/Words to recognise.
    l5_words: dict[str, dict] = {}
    l5_use = _find_bullet_line(detail_blocks[5], "- **Words to use:**")
    l5_rec = _find_bullet_line(detail_blocks[5], "- **Words to recognise:**")
    l5_ex = _find_bullet_line(detail_blocks[5], "- **Exchange (café counter):**")
    l5_rules = _find_bullet_line(detail_blocks[5], "- **Rules:**")
    if l5_use is None or l5_rec is None or l5_ex is None or l5_rules is None:
        raise ArcGenerationError("Lesson 5 detail missing Rules / Exchange / Words to use / Words to recognise")
    for w in _extract_uk_words(l5_use[1]):
        _merge_history_entry(
            l5_words,
            form=w,
            tier="use_with_model",
            source=source_rel,
            line=l5_use[0],
            ruling=CTO_RULING_2026_12_16 if w in {"чай", "кава"} else None,
        )
    for w in _extract_uk_words(l5_rec[1]):
        _merge_history_entry(l5_words, form=w, tier="recognise", source=source_rel, line=l5_rec[0])
    for w in _extract_uk_words(l5_ex[1]):
        if w not in l5_words and w not in l3_words:
            _merge_history_entry(
                l5_words, form=w, tier="recognise", source=source_rel, line=l5_ex[0], careful_mark=True
            )
    for w in _extract_uk_words(l5_rules[1]):
        if len(w) > 2:  # skip single letters and digraphs дж/дз; keep підземний, хліб
            _merge_history_entry(l5_words, form=w, tier="recognise", source=source_rel, line=l5_rules[0])
    histories[5] = {"words": list(l5_words.values())}

    # Lesson 6: greeting/leave-taking turns tested in independent check (use_alone); сьогодні (use_with_model, careful).
    l6_words: dict[str, dict] = {}
    l6_use = _find_bullet_line(detail_blocks[6], "- **Words to use:**")
    if l6_use is None:
        raise ArcGenerationError("Lesson 6 detail missing '- **Words to use:**' line")
    for w in _extract_uk_words(l6_use[1]):
        if w == "сьогодні":
            _merge_history_entry(
                l6_words, form=w, tier="use_with_model", source=source_rel, line=l6_use[0], careful_mark=True
            )
        else:
            _merge_history_entry(l6_words, form=w, tier="use_alone", source=source_rel, line=l6_use[0])
    histories[6] = {"words": list(l6_words.values())}

    # Lesson 7: numbers 0–10 + номер (use_with_model, careful: readback & exchange modelled),
    # Exchange/Rule/Words to recognise (recognise).
    l7_words: dict[str, dict] = {}
    l7_use = _find_bullet_line(detail_blocks[7], "- **Words to use:**")
    l7_rec = _find_bullet_line(detail_blocks[7], "- **Words to recognise:**")
    l7_ex = _find_bullet_line(detail_blocks[7], "- **Exchange:**")
    l7_rule = _find_bullet_line(detail_blocks[7], "- **Rule:**")
    if l7_use is None or l7_rec is None or l7_ex is None or l7_rule is None:
        raise ArcGenerationError("Lesson 7 detail missing Rule / Exchange / Words to use / Words to recognise")
    for w in _extract_uk_words(l7_use[1]):
        _merge_history_entry(
            l7_words, form=w, tier="use_with_model", source=source_rel, line=l7_use[0], careful_mark=True
        )
    for w in _extract_uk_words(l7_rec[1]):
        _merge_history_entry(l7_words, form=w, tier="recognise", source=source_rel, line=l7_rec[0])
    for w in _extract_uk_words(l7_ex[1]):
        if w not in l7_words and w not in l3_words:
            _merge_history_entry(
                l7_words, form=w, tier="recognise", source=source_rel, line=l7_ex[0], careful_mark=True
            )
    for w in _extract_uk_words(l7_rule[1]):
        if len(w) > 1 and w not in l7_words:
            _merge_history_entry(l7_words, form=w, tier="recognise", source=source_rel, line=l7_rule[0])
    histories[7] = {"words": list(l7_words.values())}

    # Lesson 8: review lesson; teaching-reference desk exchange introduces вас, Ярина, Бойко for recognition.
    l8_words: dict[str, dict] = {}
    l8_ref = next(((ln, text) for ln, text in detail_blocks[8] if "Ярина" in text), None)
    if l8_ref is None:
        raise ArcGenerationError("Lesson 8 detail missing desk exchange teaching reference")
    prior_s1 = set(l1_words) | set(l2_words) | set(l3_words) | set(l4_words) | set(l5_words) | set(l6_words) | set(l7_words)
    for w in _extract_uk_words(l8_ref[1]):
        if "-" in w:  # skip hyphenated syllable spelling Я-ри-на Бой-ко
            continue
        if w not in prior_s1:
            _merge_history_entry(
                l8_words, form=w, tier="recognise", source=source_rel, line=l8_ref[0], careful_mark=True
            )
    histories[8] = {"words": list(l8_words.values())}

    return histories


def _parse_section2_provisional_histories(
    s2_table_rows: dict[int, tuple[int, list[str]]],
    source_rel: str,
) -> dict[int, dict]:
    """Provisional L9–L13 word histories from plans/a1-plan-v4.md table rows until section 2 detail lands."""
    histories: dict[int, dict] = {}
    for n in range(9, 14):
        if n not in s2_table_rows:
            raise ArcGenerationError(f"Section 2 table missing row for Lesson {n}")
        line_no, cells = s2_table_rows[n]
        title_words = _extract_uk_words(cells[1])
        goal_words = _extract_uk_words(cells[2])
        entries: dict[str, dict] = {}
        if n == 9:
            for w in goal_words:  # ти, ви
                _merge_history_entry(entries, form=w, tier="use_alone", source=source_rel, line=line_no)
            for w in title_words:  # хто, я
                if w not in entries:
                    tier = "use_with_model" if w == "я" else "recognise"
                    _merge_history_entry(
                        entries, form=w, tier=tier, source=source_rel, line=line_no, careful_mark=True
                    )
        elif n == 10:
            for w in title_words + goal_words:  # мова, і, національність
                _merge_history_entry(
                    entries, form=w, tier="recognise", source=source_rel, line=line_no, careful_mark=True
                )
        elif n == 11:
            for w in title_words + goal_words:  # хто, що, це
                _merge_history_entry(
                    entries,
                    form=w,
                    tier="use_alone",
                    source=source_rel,
                    line=line_no,
                    ruling=CTO_RULING_2026_12_16 if w == "це" else None,
                )
        elif n == 12:
            for w in goal_words + title_words:  # мій, моя, мої, сім'я
                _merge_history_entry(
                    entries,
                    form=w,
                    tier="use_with_model",
                    source=source_rel,
                    line=line_no,
                    ruling=CTO_RULING_2026_12_16,
                )
        elif n == 13:
            for w in title_words + goal_words:  # у, мене, є
                _merge_history_entry(entries, form=w, tier="use_alone", source=source_rel, line=line_no)
        histories[n] = {"provisional": True, "words": list(entries.values())}
    return histories


def _parse_section2_detail_histories(detail_text: str, source_rel: str) -> dict[int, dict]:
    """Parse L9–L13 word histories directly from plans/a1-plan-v4-section-2.md when present on disk."""
    blocks = _lesson_detail_blocks(detail_text)
    histories: dict[int, dict] = {}
    for n in range(9, 14):
        if n not in blocks:
            raise ArcGenerationError(f"{source_rel} missing '### Lesson {n}.' detail section")
        use_line = _find_bullet_line(blocks[n], "- **Words to use:**")
        rec_line = _find_bullet_line(blocks[n], "- **Words to recognise:**")
        if use_line is None or rec_line is None:
            raise ArcGenerationError(f"{source_rel} Lesson {n} missing Words to use or Words to recognise")
        entries: dict[str, dict] = {}
        use_text = use_line[1]
        rec_text = rec_line[1]
        # Strip non-vocabulary editorial notes at the end of L9/L12/L13 lines.
        if n == 9:
            rec_text = rec_text.split("Mention once", 1)[0]
        elif n == 12:
            rec_text = rec_text.split("An adult who needs", 1)[0]
        elif n == 13:
            rec_text = rec_text.split("The card and the sweater", 1)[0]

        for w in _extract_uk_words(use_text):
            if n == 9:
                if w in {"можна", "на", "непогано"}:
                    _merge_history_entry(
                        entries, form=w, tier="use_with_model", source=source_rel, line=use_line[0], careful_mark=True
                    )
                else:
                    _merge_history_entry(entries, form=w, tier="use_alone", source=source_rel, line=use_line[0])
            elif n == 10:
                if w in {"англійською", "українською"}:
                    _merge_history_entry(
                        entries, form=w, tier="use_with_model", source=source_rel, line=use_line[0], careful_mark=True
                    )
                else:
                    _merge_history_entry(entries, form=w, tier="use_alone", source=source_rel, line=use_line[0])
            elif n == 11:
                _merge_history_entry(
                    entries,
                    form=w,
                    tier="use_alone",
                    source=source_rel,
                    line=use_line[0],
                    ruling=CTO_RULING_2026_12_16 if w == "це" else None,
                )
            elif n == 12:
                _merge_history_entry(
                    entries,
                    form=w,
                    tier="use_with_model",
                    source=source_rel,
                    line=use_line[0],
                    ruling=CTO_RULING_2026_12_16,
                )
            elif n == 13:
                _merge_history_entry(entries, form=w, tier="use_alone", source=source_rel, line=use_line[0])

        for w in _extract_uk_words(rec_text):
            _merge_history_entry(
                entries,
                form=w,
                tier="recognise",
                source=source_rel,
                line=rec_line[0],
                ruling=CTO_RULING_2026_12_16 if (n == 13 and w in {"будь", "ласка"}) else None,
            )
        histories[n] = {"words": list(entries.values())}
    return histories


def parse_a1_plan_v4(
    doc_text: str,
    doc_rel_path: str = A1_PLAN_V4_DOC_REL,
    *,
    section2_text: str | None = None,
    section2_rel_path: str = A1_PLAN_V4_SECTION2_REL,
) -> list[dict]:
    """Parse the 65-lesson A1 Plan 4.1 order and L1–13 histories from plans/a1-plan-v4.md."""
    lines = doc_text.splitlines()
    start_idx = next((idx for idx, line in enumerate(lines) if line.strip() == "## Sections and lessons"), None)
    if start_idx is None:
        raise ArcGenerationError(f"section '## Sections and lessons' not found in {doc_rel_path}")
    end_idx = next(
        (idx for idx in range(start_idx + 1, len(lines)) if lines[idx].startswith("## ")),
        len(lines),
    )

    total_match = PLAN_V4_TOTAL_RE.search(doc_text)
    if total_match is None:
        raise ArcGenerationError(f"stated lesson count ('flat list of <N> provisional lessons') not found in {doc_rel_path}")
    stated_total = int(total_match.group(1))

    records: list[dict] = []
    s1_table_rows: dict[int, tuple[int, list[str]]] = {}
    s2_table_rows: dict[int, tuple[int, list[str]]] = {}
    section_num: int | None = None
    expected_range: tuple[int, int] | None = None
    seen_sections: list[int] = []

    i = start_idx + 1
    while i < end_idx:
        line = lines[i]
        sec_match = PLAN_V4_SECTION_RE.match(line.strip())
        if sec_match:
            section_num = int(sec_match.group(1))
            expected_range = (int(sec_match.group(2)), int(sec_match.group(3)))
            seen_sections.append(section_num)
            i += 1
            continue
        if line.strip().startswith("|") and i + 1 < end_idx and TABLE_SEPARATOR_RE.match(lines[i + 1]):
            if section_num is None or expected_range is None:
                raise ArcGenerationError(f"lesson table at line {i + 1} appears outside a Section heading")
            header = _split_row(line)
            expected_header = PLAN_V4_S1_HEADER if section_num == 1 else PLAN_V4_MAIN_HEADER
            if header != expected_header:
                raise ArcGenerationError(
                    f"unexpected lesson-table header in Section {section_num}: {header!r} (expected {expected_header!r})"
                )
            j = i + 2
            section_positions: list[int] = []
            while j < end_idx and lines[j].strip().startswith("|"):
                raw = lines[j]
                cells = _split_row(raw)
                if len(cells) != len(expected_header):
                    _fail(raw, f"Section {section_num} row has {len(cells)} cells, expected {len(expected_header)}")
                pos = _position_int(cells[0], raw)
                title_uk = cells[1]
                job = cells[2]
                if not title_uk:
                    _fail(raw, "empty Lesson title cell")
                if not job:
                    _fail(raw, "empty 'At the end you can' goal cell")
                slug = A1_PLAN_V4_SLUGS.get(title_uk)
                if slug is None:
                    _fail(raw, f"no slug mapping registered for A1 plan 4.1 lesson title {title_uk!r}")
                row_line = j + 1
                if section_num == 1:
                    s1_table_rows[pos] = (row_line, cells)
                elif section_num == 2:
                    s2_table_rows[pos] = (row_line, cells)
                records.append(
                    {
                        "position": pos,
                        "slug": slug,
                        "title_uk": title_uk,
                        "plan_line": row_line,
                        "est_lessons": 1,
                        "job": job,
                        "inventory_text": None,
                        "phase": f"A1.{section_num}",
                        "skills_text": SKILLS_NONE,
                        "skills": [],
                        "standard_line_refs": [],
                    }
                )
                section_positions.append(pos)
                j += 1
            if section_positions != list(range(expected_range[0], expected_range[1] + 1)):
                raise ArcGenerationError(
                    f"Section {section_num} heading claims lessons {expected_range[0]}–{expected_range[1]} "
                    f"but table rows are {section_positions!r}"
                )
            i = j
            continue
        i += 1

    if seen_sections != list(range(1, 10)):
        raise ArcGenerationError(f"expected Sections 1..9 in {doc_rel_path}, found {seen_sections!r}")

    positions = [r["position"] for r in records]
    if positions != list(range(1, len(records) + 1)):
        raise ArcGenerationError(f"positions are not contiguous from 1 in document order: {positions!r}")
    if len(records) != stated_total:
        raise ArcGenerationError(f"stated lesson total is {stated_total} but parsed {len(records)} rows")

    slugs = [r["slug"] for r in records]
    if len(set(slugs)) != len(slugs):
        duplicates = sorted({s for s in slugs if slugs.count(s) > 1})
        raise ArcGenerationError(f"duplicate slugs in A1 plan 4.1: {duplicates!r}")
    unused_titles = sorted(set(A1_PLAN_V4_SLUGS) - {r["title_uk"] for r in records})
    if unused_titles:
        raise ArcGenerationError(f"unused slug mappings in A1_PLAN_V4_SLUGS: {unused_titles!r}")

    detail_blocks = _lesson_detail_blocks(doc_text)
    s1_letters, s1_inventory, s1_rulings = _parse_section1_letters(detail_blocks)
    s1_histories = _parse_section1_histories(detail_blocks, s1_table_rows, doc_rel_path)
    if section2_text is not None:
        s2_histories = _parse_section2_detail_histories(section2_text, section2_rel_path)
    else:
        s2_histories = _parse_section2_provisional_histories(s2_table_rows, doc_rel_path)
    all_histories = {**s1_histories, **s2_histories}

    for record in records:
        pos = record["position"]
        if pos in s1_letters:
            record["inventory_text"] = s1_inventory[pos]
            record["letters"] = s1_letters[pos]
            if pos in s1_rulings:
                record["letter_rulings"] = s1_rulings[pos]
        if pos in all_histories:
            record["history"] = all_histories[pos]

    return records


def _is_a1_plan_v4_doc(doc_text: str, doc_rel_path: str) -> bool:
    return (
        doc_rel_path.startswith("plans/")
        or doc_rel_path.endswith("a1-plan-v4.md")
        or "## Sections and lessons" in doc_text
    )


def _default_doc_path(level: str) -> Path:
    if level == "a1":
        return REPO_ROOT / A1_PLAN_V4_DOC_REL
    return REPO_ROOT / ARC_DOC_REL.format(level=level)


def render_arc_yaml(
    doc_bytes: bytes,
    doc_rel_path: str,
    level: str = "a1",
    *,
    section2_bytes: bytes | None = None,
    section2_rel_path: str = A1_PLAN_V4_SECTION2_REL,
) -> str:
    """Render the full _arc.yaml text for an arc or A1 plan 4.1 document (bytes + repo-relative path)."""
    doc_text = doc_bytes.decode("utf-8")
    if level == "a1" and _is_a1_plan_v4_doc(doc_text, doc_rel_path):
        section2_text = section2_bytes.decode("utf-8") if section2_bytes is not None else None
        records = parse_a1_plan_v4(
            doc_text,
            doc_rel_path,
            section2_text=section2_text,
            section2_rel_path=section2_rel_path,
        )
        source_meta: dict = {
            "path": doc_rel_path,
            "sha256": hashlib.sha256(doc_bytes).hexdigest(),
        }
        if section2_bytes is not None:
            source_meta["section_details"] = [
                {
                    "path": section2_rel_path,
                    "sha256": hashlib.sha256(section2_bytes).hexdigest(),
                }
            ]
        data: dict = {
            "arc_schema": 1,
            "level": level,
            "source": source_meta,
            "est_lessons_total": sum(record["est_lessons"] for record in records),
            "positions": records,
        }
        return str(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10**6))

    records = parse_positions(doc_text, level)
    data = {
        "arc_schema": 1,
        "level": level,
        "source": {
            "path": doc_rel_path,
            "sha256": hashlib.sha256(doc_bytes).hexdigest(),
        },
        "est_lessons_total": sum(record["est_lessons"] for record in records),
    }
    if level == "a1":
        records[0]["band_key"] = "a1-orientation"
    else:
        manifest_slugs = _manifest_slugs(level)
        document_slugs = [record["slug"] for record in records]
        if document_slugs != manifest_slugs:
            raise ArcGenerationError(
                f"slug order in the arc document does not equal the manifest order in {MANIFEST_REL} "
                f"for level {level!r}:\n  document: {document_slugs!r}\n  manifest: {manifest_slugs!r}"
            )
        bands = parse_immersion_bands(doc_text)
        band_map = _position_band_map(bands, records, level)
        data["immersion_bands"] = bands
        for record in records:
            record["band_key"] = band_map[record["position"]]
    data["positions"] = records
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10**6)


def generate_yaml(
    doc_path: Path,
    level: str = "a1",
    *,
    section2_path: Path | None = None,
) -> str:
    """Generate the _arc.yaml text from an arc or A1 plan 4.1 document path."""
    doc_bytes = doc_path.read_bytes()
    try:
        rel_path = doc_path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        rel_path = doc_path.as_posix()
    section2_bytes: bytes | None = None
    section2_rel = A1_PLAN_V4_SECTION2_REL
    if level == "a1" and _is_a1_plan_v4_doc(doc_bytes.decode("utf-8"), rel_path):
        candidate = section2_path if section2_path is not None else doc_path.parent / "a1-plan-v4-section-2.md"
        if candidate.is_file():
            section2_bytes = candidate.read_bytes()
            try:
                section2_rel = candidate.resolve().relative_to(REPO_ROOT).as_posix()
            except ValueError:
                section2_rel = candidate.as_posix()
        elif section2_path is not None:
            raise FileNotFoundError(f"explicit section 2 detail file not found: {section2_path}")
    return render_arc_yaml(
        doc_bytes,
        rel_path,
        level,
        section2_bytes=section2_bytes,
        section2_rel_path=section2_rel,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml from the active source document:\n"
            "  a1: plans/a1-plan-v4.md (Plan 4.1 tables + Section 1 detail, plus plans/a1-plan-v4-section-2.md when present)\n"
            "  a2, b1, b2: docs/epics/fresh-build-<level>-arc.md (position tables + §7 immersion band table)\n"
            "Supported levels: a1, a2, b1, b2.\n"
            "Use it after the source document changes; never edit _arc.yaml by hand — the committed YAML must be "
            "byte-identical to a fresh run of this generator."
        ),
        epilog="""Examples:
  .venv/bin/python scripts/curriculum/arc/generate_arc.py --level a1 --write
  .venv/bin/python scripts/curriculum/arc/generate_arc.py --level a1 --check
  .venv/bin/python scripts/curriculum/arc/generate_arc.py --level a2 --check

Outputs:
  --write   writes curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml (overwrites)
  --check   writes nothing; compares a fresh generation against the committed file,
            re-verifying the tables, lesson totals, slugs, letters/histories (A1),
            and manifest order + §7 band table (A2–B2)
Exit codes:
  0  generation succeeded / committed file is byte-identical
  1  --check found the committed file missing or different
  2  the source document could not be parsed (the offending row is quoted), or bad CLI usage
Related:
  Loader: scripts/curriculum/arc/loader.py (load_arc for active order; load_published_arc for published landing)
  Schema: schemas/arc.schema.json; A1 plan: plans/a1-plan-v4.md; issues #8411, #8424, #13975
""",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--level",
        default="a1",
        choices=SUPPORTED_LEVELS,
        help="Level whose arc is generated; selects plans/a1-plan-v4.md for a1 or "
        "docs/epics/fresh-build-<level>-arc.md for a2/b1/b2 (default: a1)",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check",
        action="store_true",
        help="Compare a fresh generation against the committed _arc.yaml; exit 1 if missing or different",
    )
    mode.add_argument(
        "--write",
        action="store_true",
        help="Write the generated YAML to curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml, overwriting it",
    )
    parser.add_argument(
        "--doc",
        type=Path,
        default=None,
        help="Override the source document path (default: plans/a1-plan-v4.md for a1, "
        "docs/epics/fresh-build-<level>-arc.md for a2/b1/b2)",
    )
    parser.add_argument(
        "--section2-doc",
        type=Path,
        default=None,
        help="Optional override path to plans/a1-plan-v4-section-2.md for A1 L9–13 histories",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Override the _arc.yaml path that --write writes and --check compares against "
        "(default: curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    doc_path = args.doc or _default_doc_path(args.level)
    out_path = args.output or REPO_ROOT / ARC_OUT_REL.format(level=args.level)
    try:
        generated = generate_yaml(doc_path, args.level, section2_path=args.section2_doc)
    except (ArcGenerationError, FileNotFoundError, UnicodeDecodeError) as exc:
        print(f"error: cannot generate the arc from {doc_path}: {exc}", file=sys.stderr)
        return 2
    if args.write:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(generated, encoding="utf-8")
        print(f"wrote {out_path} ({len(generated.splitlines())} lines)")
        return 0
    if not out_path.exists():
        print(f"error: {out_path} does not exist; run with --write", file=sys.stderr)
        return 1
    committed = out_path.read_text(encoding="utf-8")
    if committed == generated:
        print(f"ok: {out_path} is byte-identical to a fresh generation from {doc_path}")
        return 0
    print(
        f"error: {out_path} differs from a fresh generation from {doc_path}; "
        "regenerate with --write (never edit _arc.yaml by hand)",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
