#!/usr/bin/env python3
"""Find mechanical mistakes in changed lesson, biography and history text before review.

Joins internal-identifier and seminar language lint (#14258) with four deterministic
language checks (#14219): Ukrainian quotation marks and apostrophe, word-list stress,
forbidden sources (СУМ-11 and Russian-language linguistic sources), and cross-page
proper-name spelling consistency. It reads only new and changed lines by default.
An error is certain; a warning is a suspicion and never blocks.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.audit import check_no_internal_ids as internal
from scripts.validate import lint_seminar_quality as seminar

# Of a history draft only draft.md is learner text; the files beside it are working papers with source identifiers.
SURFACES = re.compile(
    r"site/src/content/(?:docs|readings)/.+\.mdx"
    r"|site/src/data/bio/entries/[^/]+/entry\.json"
    r"|site/src/data/history/lessons/[^/]+/lesson\.json"
    r"|plans/history-drafts/.+/draft\.md"
    r"|curriculum/l2-uk-en/(?:lesson-plans|plans)/.+\.yaml"
    r"|curriculum/l2-uk-en/(?!_archive/)[^/]+/[^/]+/(?:module\.md|(?:activities|vocabulary|resources)\.yaml)"
)
SURFACE_DIRS = (
    "site/src/content", "site/src/data/bio/entries", "site/src/data/history/lessons",
    "plans/history-drafts", "curriculum/l2-uk-en",
)
KNOWN_FINDINGS_REL = Path("scripts/audit/known_text_findings.json")
KNOWN_SCHEMA = "known-text-findings.v1"
PUBLIC_MDX_TRACKS = frozenset({"a1", "a1-v1", "a2", "b1", "b2"})
HIDDEN_MDX_REL = frozenset({"a1-v1/review-clears-needs-human.mdx"})

LATIN, CYRILLIC = "aceiopxyABCEHIKMOPTXY", "асеіорхуАВСЕНІКМОРТХУ"
TO_CYRILLIC, TO_LATIN = str.maketrans(LATIN, CYRILLIC), str.maketrans(CYRILLIC, LATIN)

ACUTE = "\u0301"
LOWER, UPPER = "а-щьюяґєії", "А-ЩЬЮЯҐЄІЇ"
UK = LOWER + UPPER
UK_VOWEL = re.compile("[аеєиіїоуюя]", re.I)
HAS_UK = re.compile(f"[{UK}]")
HAS_LATIN_WORD = re.compile(r"\b[A-Za-z]{2,}\b")

SPLIT_LETTER = re.compile("[иИ]\u0306|[іІ]\u0308")
INVISIBLE = re.compile("[\u00ad\u200b\u200c\u2060\ufeff\ufffd\ue000-\uf8ff]")
TWO_STRESSES = re.compile(f"[{UK}]+{ACUTE}[{UK}]+{ACUTE}[{UK}]*")
CUT_WORD = re.compile(rf"[{UK}][{LOWER}]+- (?!(?:та|чи|або|але|до|ні)\b)[{LOWER}]{{2,}}")
# Author's words and a colon, a quotation closed by ! ? or …, then the next sentence or the end of the value.
NO_FULL_STOP = re.compile(rf"\w:\s*«[^«»]*[!?…]»(?=\s+[{UPPER}]|\s*(?:\",?)?\s*$)")
# Plans are working papers: source identifiers and tool names belong there.
PLAN = re.compile(r"(?:^|/)curriculum/l2-uk-en/(?:lesson-plans|plans)/")
TOOL_NAME = re.compile(r"\b(?:VESUM|ВЕСУМ|ULIF|УЛІФ|PULS)\b")
HUNK = re.compile(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@")
ESCAPE = re.compile(r"\\(?:u([0-9a-fA-F]{4})|(.))")

# --- Check 1: Quotation marks and apostrophe ---
WRONG_APOS_WORD = re.compile(rf"[{UK}{ACUTE}’'ʼ-]*[{UK}]['ʼ][{UK}][{UK}{ACUTE}’'ʼ-]*")
CURLY_QUOTES_UK = re.compile(rf"“([^“”\n]*[{UK}][^“”\n]*)”")
INNER_QUOTES_UK = re.compile(rf"„([^„“”\n]*[{UK}][^„“”\n]*)[“”]")
GUILLEMET_SPAN = re.compile(r"«[^«»]*»")
Q_TAG_SPAN = re.compile(r"<q\b[^>]*>.*?</q>", re.S | re.I)
BLOCKQUOTE_SPAN = re.compile(r"<blockquote\b[^>]*>.*?</blockquote>", re.S | re.I)
_CLASS_QUOTE_SPAN = re.compile(
    r'<(\w+)\b[^>]*\bclass="[^"]*\b(?:say|old|src-w|src-raw)\b[^"]*"[^>]*>[^<]*</\1>', re.I
)
OPEN_STRAIGHT_BAD_BEFORE = re.compile(r"[\w.,!?;:)]")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
CLAUSE_SPLIT_BEFORE = re.compile(r"(?:[.!?]\s+|\s+—\s+|:\s+)")
CLAUSE_SPLIT_AFTER = re.compile(r"(?:[.!?](?:\s|$)|\s+—\s+|:\s+)")
CLAUSE_WORD_RE = re.compile(rf"[A-Za-z]{{2,}}|[{UK}]{{2,}}")

JSON_SKIP_KEYS = frozenset(
    ["file", "id", "to", "era", "approved", "published", "updated", "type", "kind", "layer", "mark", "swatch", "stop", "en", "en_title", "evidenceRefs", "sha256", "page"]
)
JSON_KV_RE = re.compile(r'"([^"\\]+)"\s*:\s*("(?:[^"\\]|\\.)*")')
JSON_SOLO_STR_RE = re.compile(r'^\s*("(?:[^"\\]|\\.)*")\s*,?\s*$')
YAML_KV_RE = re.compile(r"^\s*(?:-\s*)?([A-Za-z0-9_-]+)\s*:\s*(.*)$")
YAML_SKIP_KEYS = frozenset(["slug", "module", "level", "track", "id", "url", "href", "link", "path", "image", "status", "atlas_href"])

# --- Check 2: Word-list stress ---
BAD_STRESS_CHAR = re.compile(r"[\u0300\u0302\u0304\u00b4\u02ca\u02b9]")
UPPER_VOWEL_IN_LOWER = re.compile(r"[а-яєіїґ][АЕЄИІЇОУЮЯ][а-яєіїґ]")
UK_WORD_TOKEN = re.compile(rf"[{UK}{ACUTE}’'ʼ-]+")
DRAFT_WORD_HEADING = re.compile(r"^##\s+(?:Слова|Словник)\b")
DRAFT_WORD_BULLET = re.compile(r"^\s*[-*]\s+\*\*([^*]+)\*\*")
VOCAB_CARD_JSON = re.compile(r"<VocabCard\b[^>]*words=\{JSON\.parse\(`(.*?)`\)\}", re.S)

# --- Check 3: Forbidden sources in citations ---
SUM11_RE = re.compile(
    r"(?<![А-Яа-яЄєІіЇїҐґA-Za-z0-9])(?:СУМ[\s-]*11|SUM[\s-]*11)(?![А-Яа-яЄєІіЇїҐґA-Za-z0-9])"
    r"|https?://(?:www\.)?sum\.in\.ua\b|\bsum\.in\.ua\b|slovnyk\.me/dict/sum-?11\b"
    r"|Словник\w*\s+української\s+мови[^.\n]{0,40}(?:1970\s*[–-]\s*1980|в\s+11\s+том|в\s+11\s+т\.|11-томн)",
    re.I,
)
RU_LINGUISTIC_DOMAIN_RE = re.compile(
    r"(?:https?://)?(?:[\w-]+\.)*(?:gramota\.ru|dic\.academic\.ru|academic\.ru|ru\.wiktionary\.org"
    r"|ru\.wikipedia\.org|slovari\.yandex\.ru|bigenc\.ru|ruscorpora\.ru|gufo\.me|kartaslov\.ru"
    r"|ozhegov\.info|ushakovdictionary\.ru|efremova\.info|slovardalja\.net|vasmer\.lexicography\.online)\b",
    re.I,
)
RU_LINGUISTIC_NAME_RE = re.compile(
    r"(?<![А-Яа-яЄєІіЇїҐґ])(?:"
    r"Слов(?:ник|арь)\s+(?:Ожегова|Ушакова|Даля|Фасмера)"
    r"|Толковый\s+словарь|Этимологический\s+словарь"
    r"|Словарь\s+(?:русского|древнерусского|современного|церковнославянского|живого)"
    r"|Грамота\.ру|Викисловар[а-яєіїґ]*|Википеди[яиюей]"
    r"|Большая\s+(?:советская|российская)\s+энциклопедия|БСЭ|БРЭ)(?![А-Яа-яЄєІіЇїҐґ])",
    re.I,
)
RU_LEXICOGRAPHER_SURNAME_RE = re.compile(
    r"(?<![А-Яа-яЄєІіЇїҐґ])(?:Ожегов[а-яєіїґ]*|Ушаков[а-яєіїґ]*|Фасмер[а-яєіїґ]*)(?![А-Яа-яЄєІіЇїҐґ])",
    re.I,
)
DICT_CONTEXT_RE = re.compile(
    r"(?<![А-Яа-яЄєІіЇїҐґ])(?:словник|словар(?:ь|я|ю|ем|ём|е|и|ей|ям|ями|ях)(?![А-Яа-яЄєІіЇїҐґ])"
    r"|тлумачн|тлумачен(?:н|ь(?![А-Яа-яЄєІіЇїҐґ])))"
    r"|(?<![А-Яа-яЄєІіЇїҐґ])наголос(?:у|ові|ом|і|е|и|ів|ам|ами|ах)?(?![А-Яа-яЄєІіЇїҐґ])",
    re.I,
)
# Uppercase abbreviations are matched case-sensitively so common words like «риб» never match «РИБ».
RU_BOOK_BAN_ABBR_RE = re.compile(
    r"(?<![А-Яа-яЄєІіЇїҐґ])(?:АЮЗР|АЗР|ПСРЛ|ПЛДР|ПСЗРІ|СИРИО|РИБ|ЗОЮР|Записки\s+ЮЗОРГО)(?![А-Яа-яЄєІіЇїҐґ])"
)
RU_BOOK_BAN_TITLE_RE = re.compile(
    r"(?<![А-Яа-яЄєІіЇїҐґ])(?:"
    r"Полное\s+собрание\s+русских\s+летописей|Памятники\s+литературы\s+Древней\s+Руси"
    r"|Акты,\s+относящиеся\s+к\s+истории\s+(?:Южной\s+и\s+)?Западной\s+России"
    r"|Акты\s+(?:ЮЗР|Западной\s+России)|Архив\s+(?:ЮЗР|Юго-Западной\s+России)"
    r"|Полное\s+собрание\s+законов\s+Российской\s+империи|Русская\s+историческая\s+библиотека"
    r"|Киевская\s+старина|Русская\s+старина|Вестник\s+Европы|Отечественные\s+записки"
    r"|Записки\s+о\s+Южной\s+Руси|Новгородская\s+первая\s+летопись|Псковские\s+летописи"
    r"|Письма\s+и\s+бумаги\s+Петра\s+Великого|История\s+Российская)(?![А-Яа-яЄєІіЇїҐґ])",
    re.I,
)
FIRST_PRINT_NOTE_RE = re.compile(r"перш\w*\s+публікаці|першодрук", re.I)
RU_TLD_URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+\.(?:ru|su)(?:/|\b)", re.I)
RU_ONLY_LETTERS = re.compile(r"[ыэёъЫЭЁЪ]")
OLD_ORTHO_LETTERS = re.compile(r"[ѣѢѧѦѫѪѩѨѭѬѱѰѯѮѳѲѵѴѡѠꙋꙊꙗꙖꙑꙐ]")
HRINCHENKO_RE = re.compile(r"Грінченк|Словарь\s+української\s+мови", re.I)

# --- Check 4: Cross-page proper-name spelling consistency ---
MID_CAP_RE = re.compile(r"(?<=[а-яєіїґa-z0-9,)\]])\s+([А-ЯЄІЇҐ][а-яєіїґ']+(?:-[А-ЯЄІЇҐа-яєіїґ][а-яєіїґ']+)*)")
ADJ_CAP_PAIR_RE = re.compile(r"(?<=[а-яєіїґa-z0-9,)\]])\s+([А-ЯЄІЇҐ][а-яєіїґ']+)\s+([А-ЯЄІЇҐ][а-яєіїґ']+)")
TAG_RE = re.compile(r"<[^>]+>")
QUOTED_ALL_RE = re.compile(r"«[^«»]*»|„[^„“”]*[“”]|“[^“”]*”")
OLD_LINE_LETTER = re.compile("[ѣѢъЪыЫэЭёЁѧѦѫѪѩѨѭѬѱѰѯѮѳѲѵѴѡѠꙋꙊꙗꙖꙑꙐ]")
CASE_ENDINGS = tuple(
    sorted(
        ["ові", "еві", "єві", "ами", "ями", "ого", "ому", "ою", "ею", "єю", "ом", "ем", "єм", "ів", "їв", "ам", "ям", "ах", "ях", "им", "ім", "их", "іх", "ої", "ій", "ий", "а", "я", "у", "ю", "і", "ї", "и", "о", "е", "є"],
        key=len,
        reverse=True,
    )
)
# Undo Ukrainian morphological consonant gemination in 3rd-declension feminine -ю (Січчю, Уманню)
# and neuter -я/-і/-ю/-ям/-ями/-ях (Поділля/Поділлі/Поділлю/Поділлям, Запорожжя, Закарпаття),
# while keeping lexical -нна/-нні (Лозанна/Лозанні) intact.
GEMINATED_ENDING = re.compile(r"(?:([лтдзсжшч])\1(я|ю|і|ям|ями|ях)|(н)\3(я|ю|ям|ями|ях))\Z")
DOUBLE_CONS = re.compile(r"([бвгджзклмнпрстфхцчшщ])\1+")
NEW_CHECK_KINDS = frozenset({"apostrophe", "quotes", "word-list-stress", "forbidden-source", "proper-name"})

_STRIP_PUNCT = ".,;:!?()[]{}«»„“”\"—–-…*|`_~•·"
_UK_UPPER_SET = frozenset("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ")
_UK_LOWER_SET = frozenset("абвгґдеєжзиіїйклмнопрстуфхцчшщьюя")
_MID_PREV_END = frozenset("абвгґдеєжзиіїйклмнопрстуфхцчшщьюяabcdefghijklmnopqrstuvwxyz0123456789,)]")
_UK_WORD_FULL = re.compile(r"^[А-ЯЄІЇҐ][а-яєіїґ']+(?:-[А-ЯЄІЇҐа-яєіїґ][а-яєіїґ']+)*\Z")
_UK_SINGLE_CAP = re.compile(r"^[А-ЯЄІЇҐ][а-яєіїґ']+\Z")


@dataclass(frozen=True)
class Finding:
    line: int
    level: str
    problem: str
    repair: str
    kind: str = ""
    text: str = ""


@dataclass(frozen=True)
class ProperNameConflict:
    key: str
    forms: dict[str, tuple[str, ...]]


@dataclass
class ProperNameIndex:
    """Published proper names indexed by spelling stems and exact forms."""

    occurrences: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    space_pairs: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    lowercase_words: set[str] = field(default_factory=set)
    stem_groups: dict[str, dict[str, set[str]]] = field(default_factory=dict)
    vowel_groups: dict[str, set[str]] = field(default_factory=dict)
    prop_forms: dict[str, set[str]] = field(default_factory=dict)

    def finalize(self) -> None:
        self.prop_forms = {
            tok: pages for tok, pages in self.occurrences.items() if tok.lower() not in self.lowercase_words
        }
        stem_groups: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        vowel_groups: dict[str, set[str]] = defaultdict(set)
        for tok in self.prop_forms:
            stem = _rough_stem(tok)
            okey = _orth_key(stem)
            if len(okey) >= 4:
                stem_groups[okey][stem].add(tok)
            if len(tok) >= 5:
                vowel_groups[_vowel_key(tok)].add(tok)
        self.stem_groups = {k: dict(v) for k, v in stem_groups.items()}
        self.vowel_groups = dict(vowel_groups)


def _display_apos(token: str) -> str:
    return token.replace("'", "’")


def _rough_stem(word: str) -> str:
    lw = GEMINATED_ENDING.sub(lambda m: (m[1] + m[2]) if m[1] else (m[3] + m[4]), word.lower())
    for ending in CASE_ENDINGS:
        if lw.endswith(ending) and len(lw) - len(ending) >= (3 if len(ending) >= 2 else 4):
            return lw[: -len(ending)]
    return lw


def _orth_key(stem: str) -> str:
    return DOUBLE_CONS.sub(r"\1", stem.replace("ґ", "г").replace("'", "").replace("-", ""))


def _vowel_key(word: str) -> str:
    s = word.lower()
    if len(s) <= 4:
        return s
    return s[:-2].replace("ї", "і").replace("и", "і").replace("є", "е").replace("ь", "") + s[-2:]


def _plain(line: str, *, is_json: bool) -> str:
    """The text a reader sees: escapes decoded, tags, inline code and addresses blanked."""
    if is_json:
        line = ESCAPE.sub(lambda m: chr(int(m[1], 16)) if m[1] else " " if m[2] in "nrt" else m[2], line)
    else:
        line = re.sub(r"\\[nrt]", " ", line)
    return seminar._sanitize_text_line(re.sub(r"<[^>]+>", " ", line))


def _json_line_values(line: str) -> list[tuple[str, str]]:
    """Extract (key, decoded_string) pairs from a single JSON line; skip technical/English keys."""
    if m := JSON_SOLO_STR_RE.match(line):
        try:
            val = json.loads(m.group(1))
        except ValueError:
            return []
        return [("", val)] if isinstance(val, str) else []
    pairs: list[tuple[str, str]] = []
    for m in JSON_KV_RE.finditer(line):
        if m.group(1) in JSON_SKIP_KEYS:
            continue
        try:
            val = json.loads(m.group(2))
        except ValueError:
            continue
        if isinstance(val, str):
            pairs.append((m.group(1), val))
    return pairs


def _extract_prose_segments(lines_list: list[str], path: Path) -> dict[int, list[tuple[str, str]]]:
    """Return 1-based line -> list of (field_key, raw_text_with_html) for prose lines."""
    suffix = path.suffix.lower()
    result: dict[int, list[tuple[str, str]]] = {}
    if suffix == ".json":
        for n, line in enumerate(lines_list, start=1):
            if vals := _json_line_values(line):
                result[n] = vals
        return result

    if suffix in (".mdx", ".md"):
        in_fm = in_fence = in_open_tag = False
        for n, line in enumerate(lines_list, start=1):
            s = line.strip()
            if n == 1 and s == "---":
                in_fm = True
                continue
            if in_fm:
                in_fm = s != "---"
                continue
            if s.startswith(("```", "~~~")):
                in_fence = not in_fence
                continue
            if in_fence or s.startswith(("import ", "export ")):
                continue
            if in_open_tag:
                in_open_tag = ">" not in s
                continue
            if re.match(r"^<[A-Z][A-Za-z0-9]*\b", s):
                in_open_tag = ">" not in s
                continue
            if re.match(r"^</[A-Z][A-Za-z0-9]*>", s):
                continue
            result[n] = [("", line)]
        return result

    if suffix in (".yaml", ".yml"):
        # Parse YAML scalar nodes with exact line marks so flow lists like `options: ["брат", "брата"]`
        # never leak YAML syntax delimiters into prose checks.
        try:
            root_node = yaml.compose("\n".join(lines_list))
        except yaml.YAMLError:
            root_node = None
        if root_node is not None:
            def _walk_yaml(node: yaml.Node, key: str = "") -> None:
                if isinstance(node, yaml.MappingNode):
                    for k_node, v_node in node.value:
                        k_name = k_node.value if isinstance(k_node, yaml.ScalarNode) else ""
                        if k_name in YAML_SKIP_KEYS:
                            continue
                        _walk_yaml(v_node, str(k_name))
                elif isinstance(node, yaml.SequenceNode):
                    for item in node.value:
                        _walk_yaml(item, key)
                elif isinstance(node, yaml.ScalarNode) and node.tag == "tag:yaml.org,2002:str" and node.value:
                    start_line = node.start_mark.line
                    end_line = node.end_mark.line
                    end_col = node.end_mark.column
                    is_block = node.style in ("|", ">")
                    if not is_block and start_line == end_line:
                        for sub in node.value.split("\n"):
                            sub = sub.rstrip("\r")
                            if sub:
                                result.setdefault(start_line + 1, []).append((key, sub))
                    else:
                        first_idx = start_line + 1 if is_block else start_line
                        last_idx = end_line - 1 if end_col == 0 else end_line
                        for idx in range(max(0, first_idx), min(len(lines_list), last_idx + 1)):
                            seg = lines_list[idx]
                            if not is_block:
                                if idx == start_line:
                                    seg = seg[node.start_mark.column :]
                                if idx == last_idx and end_col > 0:
                                    cut = end_col - (node.start_mark.column if idx == start_line else 0)
                                    seg = seg[:cut]
                                if node.style == '"':
                                    if idx == start_line and seg.startswith('"'):
                                        seg = seg[1:]
                                    if idx == last_idx and seg.endswith('"'):
                                        seg = seg[:-1]
                                    if seg.endswith("\\") and not seg.endswith("\\\\"):
                                        seg = seg[:-1]
                                    seg = ESCAPE.sub(
                                        lambda m: chr(int(m[1], 16)) if m[1] else " " if m[2] in "nrt" else m[2],
                                        seg,
                                    )
                                elif node.style == "'":
                                    if idx == start_line and seg.startswith("'"):
                                        seg = seg[1:]
                                    if idx == last_idx and seg.endswith("'"):
                                        seg = seg[:-1]
                                    seg = seg.replace("''", "'")
                            seg = seg.strip()
                            if seg:
                                result.setdefault(idx + 1, []).append((key, seg))
            _walk_yaml(root_node)
            return result
        for n, line in enumerate(lines_list, start=1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if m := YAML_KV_RE.match(line):
                key, val = m.group(1), m.group(2).strip()
                if key in YAML_SKIP_KEYS or not val:
                    continue
            else:
                key, val = "", s.lstrip("- ").strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            result[n] = [(key, val)]
        return result

    in_fence = False
    for n, line in enumerate(lines_list, start=1):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence:
            result[n] = [("", line)]
    return result


def _clean_for_typography(raw: str) -> str:
    return seminar._sanitize_text_line(INLINE_CODE_RE.sub("_", TAG_RE.sub(" ", raw)))


def _in_english_clause(clean: str, start: int, end: int) -> bool:
    """Return True when the local clause around ``clean[start:end]`` is English prose quoting Ukrainian."""
    b_words = CLAUSE_WORD_RE.findall(CLAUSE_SPLIT_BEFORE.split(clean[:start])[-1])
    a_words = CLAUSE_WORD_RE.findall(CLAUSE_SPLIT_AFTER.split(clean[end:])[0])
    prev_w = b_words[-1] if b_words else ""
    next_w = a_words[0] if a_words else ""
    prev_en, next_en = bool(prev_w) and prev_w.isascii(), bool(next_w) and next_w.isascii()
    if not (prev_en or next_en):
        return False
    if prev_en and next_en:
        return True
    prev_uk, next_uk = bool(prev_w) and not prev_w.isascii(), bool(next_w) and not next_w.isascii()
    local = b_words + a_words
    en_cnt = sum(1 for w in local if w.isascii())
    uk_cnt = len(local) - en_cnt
    if not (prev_uk or next_uk):
        return en_cnt >= uk_cnt and (uk_cnt == 0 or prev_en or en_cnt > uk_cnt)
    return en_cnt >= 3 and en_cnt > uk_cnt


def _find_straight_uk_quotes(clean: str) -> Iterator[tuple[int, int, str]]:
    """Yield (start, end, span) for balanced straight double-quoted spans containing Ukrainian letters."""
    i, length = 0, len(clean)
    while i < length:
        if clean[i] != '"':
            i += 1
            continue
        before = clean[i - 1] if i > 0 else ""
        after = clean[i + 1] if i + 1 < length else ""
        if (before and OPEN_STRAIGHT_BAD_BEFORE.match(before)) or not after or after.isspace():
            i += 1
            continue
        end = clean.find('"', i + 1)
        if end == -1:
            break
        if clean[end - 1].isspace():
            i += 1
            continue
        span = clean[i : end + 1]
        if HAS_UK.search(span):
            yield i, end + 1, span
        i = end + 1


def _short(span: str) -> str:
    return span if len(span) <= 60 else span[:57] + "…"


def _typography_findings(raw: str, *, strict_apostrophe: bool = True) -> Iterator[tuple[str, str, str, str, str]]:
    """Yield (level, problem, repair, kind, matched_text) for Check 1."""
    clean = _clean_for_typography(raw)
    if not HAS_UK.search(clean):
        return

    seen_apos: set[str] = set()
    for m in WRONG_APOS_WORD.finditer(clean):
        word = m.group(0)
        if word in seen_apos:
            continue
        seen_apos.add(word)
        bad_ch = "'" if "'" in word else "ʼ"
        fixed = word.replace("'", "’").replace("ʼ", "’")
        yield (
            "error" if strict_apostrophe else "warning",
            f"wrong apostrophe U+{ord(bad_ch):04X} in «{word}»",
            f"use the Ukrainian apostrophe ’ (U+2019): {fixed}",
            "apostrophe",
            word,
        )

    for q_start, q_end, span in _find_straight_uk_quotes(clean):
        if not _in_english_clause(clean, q_start, q_end):
            yield ("error", f"straight quotation marks around Ukrainian {_short(span)}",
                   "use Ukrainian guillemets «…» (and „…“ inside «…»)", "quotes", span)

    if "“" in clean:
        q_text = "".join(Q_TAG_SPAN.findall(raw)) if "<q" in raw or "<Q" in raw else ""
        for m in CURLY_QUOTES_UK.finditer(clean):
            span = m.group(0)
            before, after = clean[: m.start()], clean[m.end() :]
            if before.count("«") > before.count("»") or (q_text and span in q_text):
                yield ("error", f"English curly quotes inside «…»: {_short(span)}",
                       "use nested Ukrainian quotes „…“ inside «…»", "quotes", span)
            elif not _in_english_clause(clean, m.start(), m.end()) and not (
                HAS_LATIN_WORD.search(before + " " + after) and not HAS_UK.search(before + " " + after)
            ):
                yield ("error", f"English curly quotes around Ukrainian: {_short(span)}",
                       "use Ukrainian guillemets «…»", "quotes", span)

    if "„" in raw:
        without_guill = GUILLEMET_SPAN.sub(" ", _clean_for_typography(Q_TAG_SPAN.sub(" ", raw)))
        for m in INNER_QUOTES_UK.finditer(without_guill):
            before, after = without_guill[: m.start()], without_guill[m.end() :]
            # Skip when „…“ lies inside an outer «…» split across JSON text-array lines (unclosed « before or unmatched » after).
            if before.count("«") <= before.count("»") and after.count("»") <= after.count("«"):
                span = m.group(0)
                yield ("error", f"inner quotes „…“ used outside «…»: {_short(span)}",
                       "use Ukrainian guillemets «…» for outer quotations", "quotes", span)


def _check_word_list_headword(word: str, *, require_stress: bool) -> Iterator[tuple[str, str, str, str, str]]:
    """Validate stress format, vowel placement, monosyllables and missing stress on a word-list entry."""
    plain = TAG_RE.sub("", word).strip()
    if not plain or not HAS_UK.search(plain):
        return
    if BAD_STRESS_CHAR.search(plain):
        yield ("error", f"wrong stress format in word-list entry «{plain}»",
               "use combining acute U+0301 directly after the stressed vowel", "word-list-stress", plain)
        return
    if UPPER_VOWEL_IN_LOWER.search(plain):
        yield ("error", f"wrong stress format (capital vowel) in word-list entry «{plain}»",
               "mark stress with combining acute U+0301, not a capital vowel", "word-list-stress", plain)
        return
    if plain.startswith(ACUTE) or any(not UK_VOWEL.match(m.group(1)) for m in re.finditer(r"(.)\u0301", plain)):
        yield ("error", f"stress mark not on a vowel in word-list entry «{plain}»",
               "place combining acute U+0301 directly after a Ukrainian vowel", "word-list-stress", plain)
        return

    for variant in plain.split(","):
        variant = variant.strip()
        if not variant or "«" in variant:
            continue
        variant = re.sub(r"^\s*також\s+", "", variant)
        for idx, tok in enumerate(UK_WORD_TOKEN.findall(variant)):
            for part in (p for p in tok.split("-") if p):
                base = part.replace(ACUTE, "")
                if not HAS_UK.search(base):
                    continue
                sylls, marks = len(UK_VOWEL.findall(base)), part.count(ACUTE)
                if sylls <= 1 and marks > 0:
                    yield ("error", f"stress mark on one-syllable word «{part}»",
                           f"remove the stress mark: {base}", "word-list-stress", plain)
                elif marks > 1:
                    yield ("error", f"multiple stress marks in word-list entry «{part}»",
                           "keep one stress mark on a vowel (or separate two variants with a comma)",
                           "word-list-stress", plain)
                elif require_stress and sylls > 1 and marks == 0 and not (idx > 0 and base[0].isupper()):
                    yield ("error", f"missing stress mark in word-list entry «{part}»",
                           "add combining acute U+0301 on the stressed vowel", "word-list-stress", plain)


def _iter_word_list_entries(text: str, lines_list: list[str], path: Path) -> Iterator[tuple[int, str, bool]]:
    """Yield (1-based line, headword, require_stress) for word lists in biographies, history, drafts and lessons."""
    posix, suffix = path.as_posix(), path.suffix.lower()
    if suffix == ".json":
        is_bio = posix.endswith("/entry.json") or "/bio/" in posix
        is_hist = posix.endswith("/lesson.json") or "/history/" in posix
        if not (is_bio or is_hist):
            return
        words: list[str] = []
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, dict):
            if is_bio and isinstance(data.get("glossary"), list):
                words = [it["word"] for it in data["glossary"] if isinstance(it, dict) and isinstance(it.get("word"), str)]
            elif is_hist:
                def _walk_hist(node: Any) -> None:
                    if isinstance(node, dict):
                        if node.get("type") == "words" and isinstance(node.get("items"), list):
                            words.extend(it["word"] for it in node["items"] if isinstance(it, dict) and isinstance(it.get("word"), str))
                        for val in node.values():
                            _walk_hist(val)
                    elif isinstance(node, list):
                        for item in node:
                            _walk_hist(item)
                _walk_hist(data)
        if words:
            cursor = 0
            for word in words:
                needle, needle_ascii = json.dumps(word, ensure_ascii=False), json.dumps(word, ensure_ascii=True)
                line_no = 1
                for idx in range(cursor, len(lines_list)):
                    if '"word"' in lines_list[idx] and (needle in lines_list[idx] or needle_ascii in lines_list[idx]):
                        line_no, cursor = idx + 1, idx
                        break
                yield line_no, word, True
        else:
            for n, ln in enumerate(lines_list, start=1):
                pairs = dict(_json_line_values(ln))
                if "word" in pairs and ("meaning" in pairs or "source" in pairs):
                    yield n, pairs["word"], True
        return

    if suffix == ".md":
        in_words = False
        for n, ln in enumerate(lines_list, start=1):
            if DRAFT_WORD_HEADING.match(ln):
                in_words = True
            elif in_words and ln.startswith("## "):
                in_words = False
            elif in_words and (m := DRAFT_WORD_BULLET.match(ln)):
                yield n, m.group(1), True
    elif suffix == ".mdx":
        for n, ln in enumerate(lines_list, start=1):
            if "<VocabCard" not in ln:
                continue
            for m in VOCAB_CARD_JSON.finditer(ln):
                try:
                    items = json.loads(m.group(1))
                except ValueError:
                    continue
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and isinstance(item.get("word"), str):
                            yield n, item["word"], False
    elif path.name in ("vocabulary.yaml", "vocabulary.yml"):
        for n, ln in enumerate(lines_list, start=1):
            if (m := YAML_KV_RE.match(ln)) and m.group(1) in ("word", "lemma"):
                val = m.group(2).strip()
                if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                    val = val[1:-1]
                if val:
                    yield n, val, False


def _strip_historical_quotes(raw: str) -> str:
    """Remove HTML-marked historical quotation spans (<q>, <blockquote>, class=say|old|src-w|src-raw)."""
    if "<" not in raw:
        return raw
    out = Q_TAG_SPAN.sub(" ", raw) if "<q" in raw or "<Q" in raw else raw
    if "<blockquote" in out or "<BLOCKQUOTE" in out:
        out = BLOCKQUOTE_SPAN.sub(" ", out)
    if 'class="' in out:
        out = _CLASS_QUOTE_SPAN.sub(" ", out)
    return out


def _forbidden_source_findings(raw: str, *, key: str, is_plan: bool) -> Iterator[tuple[str, str, str, str, str]]:
    """Yield (level, problem, repair, kind, matched_text) for Check 3."""
    if is_plan:
        return
    plain = TAG_RE.sub(" ", _strip_historical_quotes(raw))
    if m := SUM11_RE.search(plain):
        yield ("error", f"forbidden source СУМ-11 («{m[0]}»)",
               "never cite СУМ-11 as a source; use ULIF («Словники України»), СУМ-20 or ВТС",
               "forbidden-source", m[0])
        return
    for pattern in (RU_LINGUISTIC_DOMAIN_RE, RU_LINGUISTIC_NAME_RE):
        if m := pattern.search(plain):
            yield ("error", f"forbidden Russian-language linguistic source «{m[0]}»",
                   "use Ukrainian authorities (ULIF, VESUM, СУМ-20, ЕСУМ, Правопис 2019)",
                   "forbidden-source", m[0])
            return
    if (key == "source" or DICT_CONTEXT_RE.search(plain)) and (m := RU_LEXICOGRAPHER_SURNAME_RE.search(plain)):
        yield ("error", f"forbidden Russian-language linguistic source «{m[0]}»",
               "use Ukrainian authorities (ULIF, VESUM, СУМ-20, ЕСУМ, Правопис 2019)",
               "forbidden-source", m[0])
        return
    if m := RU_TLD_URL_RE.search(plain):
        yield ("error" if key == "source" else "warning", f"Russian-domain URL «{m[0]}»",
               "replace with a Ukrainian-language source (docs/best-practices/story-sources.md)",
               "forbidden-source", m[0])
        return
    if key == "source":
        no_quotes = GUILLEMET_SPAN.sub(" ", plain)
        if RU_ONLY_LETTERS.search(no_quotes) and not OLD_ORTHO_LETTERS.search(no_quotes) and not HRINCHENKO_RE.search(plain):
            snippet = plain.strip()[:60]
            yield ("error", f"Russian-language text in word-list source «{snippet}»",
                   "cite a Ukrainian-language dictionary (ULIF, СУМ-20, ВТС, ЕСУМ)",
                   "forbidden-source", snippet)
            return
    if not FIRST_PRINT_NOTE_RE.search(plain) and (
        (m := RU_BOOK_BAN_ABBR_RE.search(plain)) or (m := RU_BOOK_BAN_TITLE_RE.search(plain))
    ):
        yield ("warning", f"possible Russian-language source «{m[0]}»",
               "prefer a Ukrainian edition (docs/best-practices/russian-language-books.md)",
               "forbidden-source", m[0])


def _published_pages(root: Path) -> list[Path]:
    """Return every published biography, history lesson and public core MDX lesson."""
    pages: list[Path] = []
    for folder, filename in (("site/src/data/bio/entries", "entry.json"), ("site/src/data/history/lessons", "lesson.json")):
        base = root / folder
        if base.is_dir():
            for p in sorted(base.glob(f"*/{filename}")):
                try:
                    if json.loads(p.read_text(encoding="utf-8")).get("published"):
                        pages.append(p)
                except (OSError, ValueError):
                    continue
    docs_dir = root / "site/src/content/docs"
    if docs_dir.is_dir():
        for p in sorted(docs_dir.rglob("*.mdx")):
            rel = p.relative_to(docs_dir)
            if rel.parts[0] in PUBLIC_MDX_TRACKS and p.name != "index.mdx" and rel.as_posix() not in HIDDEN_MDX_REL:
                pages.append(p)
    return pages


def _extract_own_text_for_names(path: Path) -> str:
    """Fast extraction of a page's own non-quoted Ukrainian text for proper-name indexing."""
    raw = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(raw)
        except ValueError:
            return ""
        parts: list[str] = []

        def _walk(node: Any, key: str = "") -> None:
            if isinstance(node, dict):
                for k, val in node.items():
                    if k not in JSON_SKIP_KEYS and k != "maps":
                        _walk(val, k)
            elif isinstance(node, list):
                if key in ("text", "sentence"):
                    parts.append("".join(x["label"] if isinstance(x, dict) else x for x in node if isinstance(x, (str, dict))))
                else:
                    for item in node:
                        _walk(item)
            elif isinstance(node, str) and not node.startswith("<svg"):
                parts.append(node)

        _walk(data)
        txt = QUOTED_ALL_RE.sub(" ", TAG_RE.sub(" ", _strip_historical_quotes("\n".join(parts))))
        if OLD_LINE_LETTER.search(txt):
            txt = "\n".join(ln for ln in txt.split("\n") if len(OLD_LINE_LETTER.findall(ln)) <= 1)
        return txt

    if path.suffix.lower() == ".mdx":
        if raw.startswith("---\n") and (end := raw.find("\n---\n", 4)) != -1:
            raw = raw[end + 5 :]
        txt = "\n".join(ln for ln in raw.split("\n") if ln and ln[0] not in "<`" and not ln.startswith(("import ", "export ")))
        if "<" in txt:
            txt = TAG_RE.sub(" ", txt)
        if "«" in txt or "„" in txt or "“" in txt:
            txt = QUOTED_ALL_RE.sub(" ", txt)
        return txt

    return QUOTED_ALL_RE.sub(" ", TAG_RE.sub(" ", _strip_historical_quotes(raw)))


def _feed_names(text: str, page_id: str, index: ProperNameIndex) -> None:
    if "\u0306" in text or "\u0308" in text:
        text = unicodedata.normalize("NFC", text)
    norm = text.replace(ACUTE, "").replace("’", "'").replace("ʼ", "'")
    low_words, occ, space_pairs = index.lowercase_words, index.occurrences, index.space_pairs
    prev_raw = prev2_raw = prev_cap = ""
    for raw_tok in norm.split():
        cleaned = raw_tok.strip(_STRIP_PUNCT)
        if not cleaned:
            prev2_raw, prev_raw, prev_cap = prev_raw, raw_tok, ""
            continue
        first = cleaned[0]
        if first in _UK_LOWER_SET:
            if len(cleaned) >= 3:
                low_words.add(cleaned)
            prev2_raw, prev_raw, prev_cap = prev_raw, raw_tok, ""
            continue
        if first in _UK_UPPER_SET and len(cleaned) >= 3 and prev_raw and prev_raw[-1] in _MID_PREV_END:
            if _UK_WORD_FULL.match(cleaned):
                occ[cleaned].add(page_id)
            if prev_cap and prev2_raw and prev2_raw[-1] in _MID_PREV_END and _UK_SINGLE_CAP.match(cleaned):
                space_pairs[f"{prev_cap} {cleaned}"].add(page_id)
            prev_cap = cleaned if _UK_SINGLE_CAP.match(cleaned) else ""
        else:
            prev_cap = ""
        prev2_raw, prev_raw = prev_raw, raw_tok


def collect_published_names(root: Path = PROJECT_ROOT) -> ProperNameIndex:
    """Build the proper-name spelling registry from all published pages under ``root``."""
    index = ProperNameIndex()
    for page in _published_pages(root):
        _feed_names(_extract_own_text_for_names(page), page.relative_to(root).as_posix(), index)
    index.finalize()
    return index


def proper_name_conflicts(index: ProperNameIndex) -> list[ProperNameConflict]:
    """List proper names written in two or more ways across published pages (cases ignored)."""
    conflicts: list[ProperNameConflict] = []
    seen: set[frozenset[str]] = set()

    def _add(key: str, forms: dict[str, tuple[str, ...]]) -> None:
        sig = frozenset(forms)
        if sig not in seen:
            seen.add(sig)
            conflicts.append(ProperNameConflict(key, forms))

    for key, by_stem in sorted(index.stem_groups.items()):
        if len(by_stem) >= 2:
            _add(f"stem:{key}", {
                _display_apos(f): tuple(sorted(index.prop_forms[f]))
                for fs in by_stem.values() for f in sorted(fs)
            })
    for tok in sorted(index.prop_forms):
        if "-" in tok and (spaced := tok.replace("-", " ")) in index.space_pairs:
            _add(f"hyphen:{tok.lower()}", {
                _display_apos(tok): tuple(sorted(index.prop_forms[tok])),
                _display_apos(spaced): tuple(sorted(index.space_pairs[spaced])),
            })
    for key, form_set in sorted(index.vowel_groups.items()):
        if len(form_set) >= 2:
            _add(f"letters:{key}", {_display_apos(f): tuple(sorted(index.prop_forms[f])) for f in sorted(form_set)})
    return conflicts


def _proper_name_line_findings(
    raw: str, index: ProperNameIndex, current_page: str
) -> Iterator[tuple[str, str, str, str, str]]:
    """Warn when a mid-sentence proper name on this line conflicts with another published spelling."""
    txt = QUOTED_ALL_RE.sub(" ", TAG_RE.sub(" ", _strip_historical_quotes(raw)))
    if len(OLD_LINE_LETTER.findall(txt)) > 1:
        return
    norm = unicodedata.normalize("NFC", txt).replace(ACUTE, "").replace("’", "'").replace("ʼ", "'")
    seen_tokens: set[str] = set()

    for tok in MID_CAP_RE.findall(norm):
        tok = tok.strip("'-")
        if len(tok) < 3 or tok in seen_tokens or tok.lower() in index.lowercase_words:
            continue
        seen_tokens.add(tok)
        shown = _display_apos(tok)
        stem = _rough_stem(tok)
        okey = _orth_key(stem)
        other_stem = [
            f for st, fs in sorted(index.stem_groups.get(okey, {}).items()) if st != stem for f in sorted(fs)
        ] if len(okey) >= 4 else []
        if other_stem:
            alt = _display_apos(other_stem[0])
            pages = sorted(p for p in index.prop_forms.get(other_stem[0], ()) if p != current_page) or sorted(index.prop_forms.get(other_stem[0], ()))
            yield ("warning", f"proper name «{shown}» is also spelt «{alt}» on {pages[0] if pages else 'another published page'}",
                   "use one spelling across all pages, or confirm these are different names", "proper-name", f"{shown} / {alt}")
            continue
        if "-" in tok and (spaced := tok.replace("-", " ")) in index.space_pairs:
            pages = sorted(index.space_pairs[spaced])
            yield ("warning", f"proper name «{shown}» is also spelt «{_display_apos(spaced)}» on {pages[0]}",
                   "use one spelling (with or without hyphen) across all pages", "proper-name", f"{shown} / {_display_apos(spaced)}")
            continue
        if len(tok) >= 5 and (others := sorted(f for f in index.vowel_groups.get(_vowel_key(tok), ()) if f != tok)):
            alt = _display_apos(others[0])
            pages = sorted(p for p in index.prop_forms.get(others[0], ()) if p != current_page) or sorted(index.prop_forms.get(others[0], ()))
            yield ("warning", f"proper name «{shown}» is also spelt «{alt}» on {pages[0] if pages else 'another published page'}",
                   "use one spelling across all pages, or confirm these are different names", "proper-name", f"{shown} / {alt}")

    for w1, w2 in ADJ_CAP_PAIR_RE.findall(norm):
        joined = f"{w1}-{w2}"
        if joined in index.prop_forms:
            spaced, pages = f"{w1} {w2}", sorted(index.prop_forms[joined])
            yield ("warning", f"proper name «{_display_apos(spaced)}» is also spelt «{_display_apos(joined)}» on {pages[0]}",
                   "use one spelling (with or without hyphen) across all pages", "proper-name", f"{_display_apos(spaced)} / {_display_apos(joined)}")


def _mixed_words(text: str) -> Iterator[tuple[str, str, str]]:
    for token, _severity, _note in seminar._scan_latin_in_cyrillic(text.replace(ACUTE, "")):
        for part in token.split("-"):
            if not seminar._ADJ_MIX.search(part):
                continue
            latin = {c for c in part if seminar._HAS_LAT.match(c)}
            cyrillic = {c for c in part if seminar._HAS_CYR.match(c)}
            if latin <= set(LATIN) and cyrillic <= set(CYRILLIC):
                yield "error", f"Latin and Cyrillic letters inside «{part}»", "retype the word in one alphabet"
            elif latin <= set(LATIN):
                yield "error", f"Latin letters inside «{part}»", f"retype it in Cyrillic: {part.translate(TO_CYRILLIC)}"
            elif cyrillic <= set(CYRILLIC):
                latin_form = part.translate(TO_LATIN)
                level = "error" if len(part) > 2 or seminar._ROMAN_RE.fullmatch(latin_form) else "warning"
                yield level, f"Cyrillic letters inside «{part}»", f"retype it in Latin: {latin_form}"
            else:
                yield "warning", f"«{part}» mixes Latin and Cyrillic", "retype it, or keep it if the name is written so"


def _line_findings(text: str) -> Iterator[tuple[str, str, str]]:
    for m in SPLIT_LETTER.finditer(text):
        whole = unicodedata.normalize("NFC", m[0])
        yield "error", f"«{whole}» is stored as two characters", f"type the single letter {whole}"
    for m in INVISIBLE.finditer(text):
        around = text[max(0, m.start() - 12) : m.end() + 12].replace(m[0], "·").strip()
        yield "error", f"invisible or broken character U+{ord(m[0]):04X} at «{around}»", "delete it and check the word"
    yield from _mixed_words(text)
    if "\u00a0" in text:
        yield "warning", f"{text.count(chr(0xA0))} non-breaking space(s)", "use ordinary spaces"
    for m in TWO_STRESSES.finditer(text):
        yield "warning", f"two stress marks in «{m[0]}»", "if both readings are right, write them as two words"
    for m in CUT_WORD.finditer(text):
        yield "warning", f"«{m[0]}» looks cut by a line-end hyphen", f"join it: {m[0].replace('- ', '')}"
    for m in NO_FULL_STOP.finditer(text):
        yield "warning", f"no full stop after «…{m[0][-20:]}", "add it if the sentence ends here (Правопис § 164)"
    for rule in seminar.RUSSIANISMS:
        if rule.requires_context and not any(c in text for c in rule.requires_context):
            continue
        if hit := rule.pattern.search(text):
            yield "warning", f"possible Russianism «{hit[1]}»", rule.suggestion


def scan_text(
    text: str,
    path: Path,
    lines: set[int] | None = None,
    *,
    published_names: ProperNameIndex | None = None,
    only_new_checks: bool = False,
) -> list[Finding]:
    """Findings on the given 1-based lines of ``text``; every line when ``lines`` is None."""
    is_plan = bool(PLAN.search(path.as_posix()))
    lines_list = [ln.rstrip("\r") for ln in text.split("\n")] if text else []
    try:
        current_page = path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        current_page = path.as_posix()

    found: list[Finding] = []
    if not only_new_checks:
        found = [
            Finding(f.line_no, "error", f"{f.kind}: {f.value}", "remove it or say it in words for the reader")
            for f in ([] if is_plan else internal.scan_text(text, path))
        ]
        for number, line in enumerate(lines_list, start=1):
            if lines is not None and number not in lines:
                continue
            plain = _plain(line, is_json=path.suffix == ".json")
            found += [Finding(number, *f) for f in _line_findings(plain)]
            if not is_plan and (m := TOOL_NAME.search(plain)):
                found.append(Finding(number, "warning", f"tool name {m[0]}", "name the dictionary in words, or drop the note"))

    # scripts/a1_course/text.py passes bare Path("lesson.md") for single HTML/TSV fragments where A1's own
    # words.tsv uses ASCII ' and its tests pin all three apostrophes; CLI files always pass resolved repo paths.
    strict_apostrophe = path != Path("lesson.md")
    for number, segments in _extract_prose_segments(lines_list, path).items():
        if lines is not None and number not in lines:
            continue
        for key, raw in segments:
            if not is_plan:
                found += [Finding(number, *f) for f in _typography_findings(raw, strict_apostrophe=strict_apostrophe)]
            found += [Finding(number, *f) for f in _forbidden_source_findings(raw, key=key, is_plan=is_plan)]
            if published_names is not None and not is_plan:
                found += [Finding(number, *f) for f in _proper_name_line_findings(raw, published_names, current_page)]

    if not is_plan:
        for line_no, word, require_stress in _iter_word_list_entries(text, lines_list, path):
            if lines is None or line_no in lines:
                found += [Finding(line_no, *f) for f in _check_word_list_headword(word, require_stress=require_stress)]

    filtered = list(dict.fromkeys(f for f in found if lines is None or f.line in lines))
    return sorted(filtered, key=lambda f: (f.line, f.level, f.problem))


def changed_lines(base: str) -> dict[str, set[int] | None]:
    """New and changed lines since the merge base, uncommitted work included; None for a whole new file."""
    merge_base = internal._git_output(["merge-base", base, "HEAD"]).strip()
    diff = internal._git_output(
        ["-c", "core.quotepath=off", "diff-index", "-p", "-U0", merge_base, "--", *SURFACE_DIRS]
    )
    untracked = internal._git_output(["ls-files", "-z", "--others", "--exclude-standard"]).split("\0")
    changed: dict[str, set[int] | None] = {name: None for name in untracked if SURFACES.fullmatch(name)}
    path, in_header = "", False
    for line in diff.split("\n"):
        if line.startswith("diff --git "):
            path, in_header = "", True
        elif in_header and line.startswith("+++ "):
            path = line.removeprefix("+++ b/")
        elif hunk := HUNK.match(line):
            in_header = False
            if SURFACES.fullmatch(path):
                start, count = int(hunk[1]), int(hunk[2] or 1)
                changed[path] = (changed.get(path) or set()) | set(range(start, start + count))
    return changed


def _known_key(entry: dict[str, Any]) -> tuple[str, int, str, str, str]:
    """Full display/sort key including line number."""
    return (str(entry["page"]), int(entry["line"]), str(entry["kind"]), str(entry["level"]), str(entry["text"]))


def _ratchet_key(entry: dict[str, Any]) -> tuple[str, str, str, str]:
    """Line-independent identity for ratchet comparisons so line shifts never block pruning."""
    return (str(entry["page"]), str(entry["kind"]), str(entry["level"]), str(entry["text"]))


def _error_counts(entries: list[dict[str, Any]]) -> Counter[tuple[str, str, str, str]]:
    return Counter(_ratchet_key(e) for e in entries if str(e.get("level")) == "error")


def _load_known_entries(raw: str) -> list[dict[str, Any]]:
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("schema") != KNOWN_SCHEMA or not isinstance(data.get("findings"), list):
        raise ValueError(f"expected schema {KNOWN_SCHEMA} with a findings list")
    entries = [entry for entry in data["findings"] if isinstance(entry, dict)]
    if len(entries) != len(data["findings"]):
        raise ValueError("each known finding must be a JSON object")
    return entries


def _check_known_ratchet(base: str) -> list[str]:
    """Ensure known errors in scripts/audit/known_text_findings.json only shrink compared to ``base``."""
    merge_base = internal._git_output(["merge-base", base, "HEAD"]).strip()
    listed = internal._git_output(["ls-tree", "--name-only", merge_base, "--", KNOWN_FINDINGS_REL.as_posix()]).strip()
    known_path = PROJECT_ROOT / KNOWN_FINDINGS_REL
    if not known_path.is_file():
        return [f"{KNOWN_FINDINGS_REL}: missing (keep an empty findings list instead of deleting)"] if listed else []
    try:
        current_entries = _load_known_entries(known_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f"{KNOWN_FINDINGS_REL}: unreadable or invalid ({exc})"]
    if not listed:
        return []
    try:
        base_entries = _load_known_entries(internal._git_output(["show", f"{merge_base}:{KNOWN_FINDINGS_REL.as_posix()}"]))
    except (ValueError, KeyError, TypeError) as exc:
        return [f"{KNOWN_FINDINGS_REL} at {merge_base[:10]}: invalid ({exc})"]
    base_counts = _error_counts(base_entries)
    current_counts = _error_counts(current_entries)
    return [
        f"{KNOWN_FINDINGS_REL}: added known error {page} ({kind}: {text}); the list may only get shorter"
        for (page, kind, level, text), count in sorted(current_counts.items())
        if count > base_counts[(page, kind, level, text)]
    ]


def scan_all_published(root: Path = PROJECT_ROOT) -> list[dict[str, Any]]:
    """Run the four new language checks across all published pages, sorted by page and line."""
    index = collect_published_names(root)
    rows = [
        {"page": page.relative_to(root).as_posix(), "line": f.line, "kind": f.kind, "level": f.level, "text": f.text or f.problem}
        for page in _published_pages(root)
        for f in scan_text(page.read_text(encoding="utf-8"), page, lines=None, published_names=index, only_new_checks=True)
        if f.kind in NEW_CHECK_KINDS
    ]
    rows.sort(key=_known_key)
    return rows


def _format_known_json(rows: list[dict[str, Any]]) -> str:
    body = [f"    {json.dumps(r, ensure_ascii=False)}{',' if i + 1 < len(rows) else ''}" for i, r in enumerate(rows)]
    return "\n".join(['{', f'  "schema": "{KNOWN_SCHEMA}",', '  "findings": [', *body, '  ]', '}']) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Find mechanical mistakes in lesson, biography and history text.\n"
        "Run it before you ask for a review. It does not judge facts, meaning or teaching.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python scripts/audit/check_lesson_text.py\n"
        "  .venv/bin/python scripts/audit/check_lesson_text.py --files plans/history-drafts/sofia-walls/draft.md\n"
        "  .venv/bin/python scripts/audit/check_lesson_text.py --all-published\n"
        "  .venv/bin/python scripts/audit/check_lesson_text.py --proper-names\n"
        "Outputs: one line per finding on stdout (file:line: level: problem -> repair); no files are written\n"
        "unless --write-known is passed.\n"
        "Exit codes: 0 no errors (warnings may be listed), 1 at least one error, 2 wrong use or git failure.\n"
        "Related: #14258, #14219, docs/runbooks/language-checks.md",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--changed-vs-base", metavar="REF", default="origin/main",
                       help="Read only lines that are new or changed since the merge base with REF (default: origin/main)")
    group.add_argument("--files", nargs="+", type=Path, help="Read these files completely, e.g. a draft that is not in git yet")
    group.add_argument("--all-published", action="store_true",
                       help="Scan all published pages for the four language checks and compare against known_text_findings.json")
    group.add_argument("--proper-names", action="store_true",
                       help="List proper names written in two or more ways across all published pages")
    parser.add_argument("--write-known", action="store_true",
                        help="With --all-published: prune fixed findings from known_text_findings.json (refuses growth)")
    parser.add_argument("--bootstrap-known", action="store_true", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.proper_names:
            conflicts = proper_name_conflicts(collect_published_names(PROJECT_ROOT))
            for c in conflicts:
                print(f"{c.key}: " + " vs ".join(f"«{f}» ({len(ps)}p: {ps[0]})" for f, ps in c.forms.items()))
            print(f"{len(conflicts)} proper-name spelling conflict(s) across published pages")
            return 0

        if args.all_published:
            rows = scan_all_published(PROJECT_ROOT)
            known_path = PROJECT_ROOT / KNOWN_FINDINGS_REL
            by_kind: dict[tuple[str, str], int] = defaultdict(int)
            for r in rows:
                by_kind[(r["kind"], r["level"])] += 1
            for (kind, level), count in sorted(by_kind.items()):
                print(f"{kind} ({level}): {count}")
            if args.write_known:
                if known_path.is_file() and not args.bootstrap_known:
                    old_counts = _error_counts(_load_known_entries(known_path.read_text(encoding="utf-8")))
                    new_counts = _error_counts(rows)
                    added = [
                        (page, kind, text)
                        for (page, kind, level, text), count in sorted(new_counts.items())
                        if count > old_counts[(page, kind, level, text)]
                    ]
                    if added:
                        for page, kind, text in added[:20]:
                            print(f"{page}: error: new finding not in known list: {kind}: {text}")
                        print(f"{len(added)} new error(s); known_text_findings.json may only get shorter")
                        return 1
                known_path.write_text(_format_known_json(rows), encoding="utf-8")
                print(f"Wrote {len(rows)} known finding(s) to {KNOWN_FINDINGS_REL}")
                return 0
            if not known_path.is_file():
                print(f"{KNOWN_FINDINGS_REL}: missing", file=sys.stderr)
                return 1
            known_counts = _error_counts(_load_known_entries(known_path.read_text(encoding="utf-8")))
            current_counts = _error_counts(rows)
            new_errors = [
                (page, kind, text)
                for (page, kind, level, text), count in sorted(current_counts.items())
                if count > known_counts[(page, kind, level, text)]
            ]
            stale_count = sum((known_counts - current_counts).values())
            for page, kind, text in new_errors:
                print(f"{page}: error: new {kind}: {text}")
            if stale_count:
                print(f"{stale_count} fixed error(s) still in {KNOWN_FINDINGS_REL}; run with --all-published --write-known to prune")
            print(f"{len(new_errors)} new error(s), {len(rows)} total finding(s) across published pages")
            return 1 if new_errors or stale_count else 0

        ratchet_errors = [] if args.files else _check_known_ratchet(args.changed_vs_base)
        for msg in ratchet_errors:
            print(msg)
        targets: dict[str, set[int] | None] = {str(p): None for p in args.files} if args.files else changed_lines(args.changed_vs_base)
        published_names = collect_published_names(PROJECT_ROOT) if targets else None
        errors, warnings = len(ratchet_errors), 0
        for name, lines in sorted(targets.items()):
            path = Path(name) if Path(name).is_absolute() else PROJECT_ROOT / name
            for f in scan_text(path.read_text(encoding="utf-8"), path, lines, published_names=published_names):
                errors += f.level == "error"
                warnings += f.level == "warning"
                print(f"{name}:{f.line}: {f.level}: {f.problem} -> {f.repair}")
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        print(f"check_lesson_text: {exc}", file=sys.stderr)
        return 2
    print(f"{errors} error(s), {warnings} warning(s) in {len(targets)} file(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
