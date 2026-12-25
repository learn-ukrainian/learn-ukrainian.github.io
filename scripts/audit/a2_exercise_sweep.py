#!/usr/bin/env python3
"""Check every exercise, lesson text, and plan example of the deployed A2 course (#12272).

Reads ``curriculum/l2-uk-en/a2/*/activities.yaml``, ``curriculum/l2-uk-en/a2/*/module.md``,
and ``curriculum/l2-uk-en/plans/a2/*.yaml``, prints full module/activity/item counts,
and reports mechanical and dictionary-backed defects across all 69 A2 modules (or only
changed modules in CI).

Reuses checks from ``scripts/audit/checks/`` and ``scripts/audit/check_lesson_text.py``,
renderer contracts from ``scripts/build/activity_renderer.py``, and local VESUM/ULIF oracles
from ``scripts/verification/``.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.audit import check_lesson_text as lesson_text
from scripts.audit import check_no_internal_ids as internal_ids
from scripts.audit.checks.activity_format_checks import check_error_correction_hints
from scripts.audit.checks.activity_validation import (
    check_activity_intentional_error_leak,
    check_duplicate_options,
    check_error_correction_stem_quality,
    check_fill_in_answer_in_options,
    check_fill_in_blank_formatting,
    check_indeclinable_case_drills,
    check_quiz_single_correct,
    check_translate_single_correct,
    check_unjumble_empty_jumbled,
    check_unjumble_runon_answer,
    flatten_lesson_activities,
)
from scripts.build.activity_renderer import (
    QuizCorrectnessError,
    error_correction_render_values,
    quiz_correct_indices,
)
from scripts.verification.stress import (
    _count_vowels,
    _stress_positions_in_marked_string,
    _strip_stress,
    check_sentence_stress,
    verify_stress,
)
from scripts.verification.vesum import VesumStoreMissing, verify_words

FINDING_KINDS: tuple[str, ...] = (
    "answer_not_in_choices",
    "multiple_correct_answers",
    "task_contradiction",
    "unknown_word",
    "unknown_distractor_word",
    "stress_error",
    "broken_gap_sentence",
    "duplicate_item",
    "latin_in_ukrainian",
)

# Certainty tiers per kind (AC-04: any kind with <6/10 real share in manual audit is "suspicion").
KIND_TIERS: dict[str, str] = {k: "certain" for k in FINDING_KINDS}

KIND_WEIGHTS: dict[str, int] = {
    "answer_not_in_choices": 10,
    "broken_gap_sentence": 8,
    "task_contradiction": 8,
    "multiple_correct_answers": 7,
    "stress_error": 6,
    "latin_in_ukrainian": 6,
    "unknown_word": 5,
    "unknown_distractor_word": 3,
    "duplicate_item": 2,
}

ACUTE, GRAVE = "\u0301", "\u0300"
STRESS_CHARS = (ACUTE, GRAVE)
UK_VOWELS = frozenset("аеєиіїоуюяАЕЄИІЇОУЮЯ")
TOKEN_RE = re.compile(r"[А-ЯҐЄІЇа-яґєії\u0301\u0300]+(?:['’ʼ-][А-ЯҐЄІЇа-яґєії\u0301\u0300]+)*")
BLANK_RE = re.compile(r"_{2,}|\[blank\]")
STRIKETHROUGH_RE = re.compile(r"~~[^~]+~~")
BAD_TAG_RE = re.compile(r"<!--\s*bad\s*-->.*?<!--\s*/bad\s*-->", re.DOTALL | re.IGNORECASE)
CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
PHONETIC_BRACKET_RE = re.compile(r"\[[^\]]*['’ʼˈ:_а-яґєії]+\]")
QUOTED_UK_RE = re.compile(r"[`«\"]([А-ЯҐЄІЇа-яґєії\u0301\u0300'’ʼ-]+)[`»\"]")
A2_CHANGED_RE = re.compile(
    r"^(?:curriculum/l2-uk-en/a2/([^/]+)/(?:activities\.yaml|module\.md)"
    r"|curriculum/l2-uk-en/plans/a2/([^/]+)\.yaml)$"
)
PRECOMPOSED_LATIN_ACCENT_RE = re.compile(
    r"[А-ЯҐЄІЇа-яґєії\u00c0-\u024f]*[А-ЯҐЄІЇа-яґєії][А-ЯҐЄІЇа-яґєії\u00c0-\u024f]*[\u00c0-\u024f][А-ЯҐЄІЇа-яґєії\u00c0-\u024f]*"
    r"|[\u00c0-\u024f][А-ЯҐЄІЇа-яґєії]+[А-ЯҐЄІЇа-яґєії\u00c0-\u024f]*"
)
STRESS_PAIR_RE = re.compile(
    r"(?<![А-ЯҐЄІЇа-яґєії\u0301\u0300\u00c0-\u024f])"
    r"([А-ЯҐЄІЇа-яґєії\u0301\u0300\u00c0-\u024f'’ʼ]+)\s+(?:та|і|й|чи|або|проти|vs\.?)\s+"
    r"([А-ЯҐЄІЇа-яґєії\u0301\u0300\u00c0-\u024f'’ʼ]+)(?![А-ЯҐЄІЇа-яґєії\u0301\u0300\u00c0-\u024f])",
    re.IGNORECASE,
)
NEGATIVE_INLINE_RE = re.compile(r"(?:не\s+пишіть|не\s+кажіть|типові\s+помилки|замість\s+[А-ЯҐЄІЇа-яґєії'’ʼ]+)", re.IGNORECASE)
WRONG_TABLE_HEADER_RE = re.compile(r"\|\s*(?:Помилка|Неправильно|Типова\s+помилка|Хибно|Не\s+так)", re.IGNORECASE)
INLINE_GRAM_PAREN_RE = re.compile(r"(?:^|[\s,:;—–-])([`«\"]?[А-ЯҐЄІЇа-яґєії\u0301\u0300'’ʼ-]+[`»\"]?)\s*\(([^()]{3,50})\)")
COLON_GRAM_EXAMPLE_RE = re.compile(
    r"(називн\w*|родов\w*|давальн\w*|знахідн\w*|орудн\w*|місцев\w*|кличн\w*)"
    r"(?:\s+відмінк\w*)?(?:\s+(?:однин\w*|множин\w*))?\s*:\s*([`«\"]([А-ЯҐЄІЇа-яґєії\u0301\u0300'’ʼ-]+)[`»\"])",
    re.IGNORECASE,
)
CASE_ENDING_EXAMPLE_RE = re.compile(
    r"(називн\w*|родов\w*|давальн\w*|знахідн\w*|орудн\w*|місцев\w*|кличн\w*)"
    r"[^.\n]{0,80}?закінчення\s+-[а-яґєії/-]+\s*:\s*([`«\"]?[А-ЯҐЄІЇа-яґєії\u0301\u0300'’ʼ-]+[`»\"]?)",
    re.IGNORECASE,
)
CASE_ASK_RE = re.compile(r"(?:оберіть|поставте|утворіть|вставте|напишіть|знайдіть|форму|[ув]\s+\w+\s+відмінк)", re.IGNORECASE)
CASE_MEANING_RE = re.compile(r"(?:означає|показує|відповідає\s+на\s+питання|виражає)", re.IGNORECASE)
_EC_CLEAN_RE = re.compile(r"[^\w\u0300\u0301'’ʼʹ-]", re.UNICODE)

# Правопис 2019 § 35 п. 5.2–5.3 prefixes written solid without a hyphen.
SOLID_PREFIXES = frozenset(
    {"міні", "максі", "мікро", "макро", "екс", "віце", "кібер", "мега", "супер", "анти", "псевдо", "відео", "аудіо", "веб", "еко"}
)
PHONETIC_CITATIONS = frozenset({"дж", "дз", "вч", "льв", "шк", "шч", "йі", "йу", "йа", "йе", "ст", "зн"})
GRAM_ABBREVS = frozenset({"наз", "род", "дав", "знах", "оруд", "місц", "кл", "одн", "мн", "ім", "прикм", "дієсл", "присл", "недок", "док"})
GRAM_METALANGUAGE_LEMMAS = frozenset(
    {
        "відмінок", "дієслово", "іменник", "прикметник", "займенник", "прислівник", "прийменник", "числівник",
        "сполучник", "частка", "форма", "закінчення", "основа", "слово", "фраза", "речення", "питання", "приклад",
        "присвійний", "вказівний", "особовий", "кількісний", "порядковий", "називний", "родовий", "давальний",
        "знахідний", "орудний", "місцевий", "кличний", "один", "багато", "мало", "кілька", "декілька", "скільки",
        "хто", "що", "кого", "чого", "кому", "чому", "ким", "чим",
    }
)
NEGATIVE_LINE_MARKERS = ("❌", "Неправильно:", "НЕПРАВИЛЬНО", "WRONG:", "INCORRECT:", "<!-- deliberate-error")
NONSTANDARD_VESUM_TAGS = frozenset({"rare", "arch", "dialect", "bad", "subst", "alt", "slang", "vulg", "obsc"})

GENITIVE_GOVERNORS = frozenset(
    {
        "без", "для", "від", "біля", "після", "крім", "окрім", "замість", "навколо", "посеред",
        "немає", "нема", "багато", "мало", "кілька", "декілька", "скільки", "чимало", "достатньо",
    }
)
DATIVE_GOVERNORS = frozenset({"завдяки", "всупереч", "наперекір"})
LOCATIVE_GOVERNORS = frozenset({"при"})

CASE_LABELS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("v_naz", "nominative", re.compile(r"\b(?:називн|nominative)\w*", re.IGNORECASE)),
    ("v_rod", "genitive", re.compile(r"\b(?:родов|genitive)\w*", re.IGNORECASE)),
    ("v_dav", "dative", re.compile(r"\b(?:давальн|dative)\w*", re.IGNORECASE)),
    ("v_zna", "accusative", re.compile(r"\b(?:знахідн|accusative)\w*", re.IGNORECASE)),
    ("v_oru", "instrumental", re.compile(r"\b(?:орудн|instrumental)\w*", re.IGNORECASE)),
    ("v_mis", "locative", re.compile(r"\b(?:місцев|locative)\w*", re.IGNORECASE)),
    ("v_kly", "vocative", re.compile(r"\b(?:кличн|vocative)\w*", re.IGNORECASE)),
)
ASPECT_LABELS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("imperf", "imperfective", re.compile(r"\b(?:недоконан|imperfective)\w*", re.IGNORECASE)),
    ("perf", "perfective", re.compile(r"(?<!не)\b(?:доконан|perfective)\w*", re.IGNORECASE)),
)
_GENDER_CONTEXT_RE = re.compile(r"\bр[іо]д\w*\b", re.IGNORECASE)
GENDER_LABELS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("m", "masculine", re.compile(r"\b(?:чоловіч\w*|masculine)\b", re.IGNORECASE)),
    ("f", "feminine", re.compile(r"\b(?:жіноч\w*|feminine)\b", re.IGNORECASE)),
    ("n", "neuter", re.compile(r"\b(?:середн\w*|neuter)\b", re.IGNORECASE)),
)
NUMBER_LABELS: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("s", "singular", re.compile(r"\b(?:однин|singular)\w*", re.IGNORECASE)),
    ("p", "plural", re.compile(r"\b(?:множин|plural)\w*", re.IGNORECASE)),
)


@dataclass(frozen=True)
class Finding:
    """One reported problem or suspicion in an A2 module."""

    module: str
    kind: str
    tier: str
    place: str
    text: str
    reason: str
    source: str


@dataclass
class SweepCounts:
    """Verified coverage counts across checked A2 modules (AC-01)."""

    modules: int = 0
    activities_files: int = 0
    module_md_files: int = 0
    plan_files: int = 0
    plan_example_snippets: int = 0
    activities_by_type: dict[str, int] | None = None
    items_by_type: dict[str, int] | None = None

    def __post_init__(self) -> None:
        self.activities_by_type = self.activities_by_type if self.activities_by_type is not None else {}
        self.items_by_type = self.items_by_type if self.items_by_type is not None else {}

    @property
    def total_activities(self) -> int:
        return sum((self.activities_by_type or {}).values())

    @property
    def total_items(self) -> int:
        return sum((self.items_by_type or {}).values())


@dataclass
class SweepResult:
    """Complete result of an A2 sweep run."""

    counts: SweepCounts
    checked: list[str]
    not_checked: list[str]
    findings: list[Finding]
    module_slugs: list[str]
    elapsed_seconds: float
    vesum_available: bool
    stress_available: bool


class _Emitter:
    """Module-bound collector that builds canonical Finding rows."""

    def __init__(self, module: str, findings: list[Finding]) -> None:
        self.module = module
        self.findings = findings

    def __call__(self, kind: str, place: str, text: str, reason: str, source: str, *, tier: str | None = None) -> None:
        self.findings.append(
            Finding(self.module, kind, tier or KIND_TIERS.get(kind, "suspicion"), place, text.strip()[:160], reason.strip(), source)
        )


class VesumCache:
    """Batched, case-aware read-only VESUM lookup cache."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path
        self.available = True
        self.unavailable_reason: str | None = None
        self._cache: dict[str, list[dict[str, Any]]] = {}

    def preload(self, words: Iterable[str]) -> None:
        if not self.available:
            return
        needed: list[str] = []
        seen: set[str] = set()
        for raw in words:
            clean = _strip_stress(raw).strip()
            if not clean:
                continue
            for variant in (clean, clean.lower()):
                if variant not in self._cache and variant not in seen:
                    seen.add(variant)
                    needed.append(variant)
        if not needed:
            return
        try:
            for idx in range(0, len(needed), 500):
                for key, analyses in verify_words(needed[idx : idx + 500], db_path=self.db_path).items():
                    self._cache[key] = analyses
        except (VesumStoreMissing, FileNotFoundError, OSError, sqlite3.Error) as exc:
            self.available = False
            self.unavailable_reason = str(exc)

    def lookup(self, word: str, *, include_lower: bool = True) -> list[dict[str, Any]]:
        if not self.available:
            return []
        clean = _strip_stress(word).strip(".,!?;:«»\"()—–-`")
        if not clean:
            return []
        if clean not in self._cache or (include_lower and clean.lower() not in self._cache):
            self.preload([clean])
            if not self.available:
                return []
        out = list(self._cache.get(clean) or [])
        if include_lower and clean != clean.lower():
            out.extend(a for a in (self._cache.get(clean.lower()) or []) if a not in out)
        return out

    def is_known(self, word: str) -> bool:
        return bool(self.lookup(word, include_lower=True))

    def is_proper_noun(self, word: str) -> bool:
        return any(
            any(tag in ("prop", "fname", "lname", "patr", "geo") for tag in a.get("tags", "").split(":"))
            for a in self.lookup(word, include_lower=False)
        )


def count_activity_items(activity: Mapping[str, Any]) -> int:
    """Count learner items for one A2 activity dict using explicit per-type rules."""
    atype = str(activity.get("type") or "")
    if atype == "match-up":
        return len(activity.get("pairs") or []) if isinstance(activity.get("pairs"), list) else 0
    if atype == "group-sort":
        groups = activity.get("groups")
        return sum(len(g.get("items") or []) for g in groups if isinstance(g, dict)) if isinstance(groups, list) else 0
    if atype == "mark-the-words":
        for key in ("targets", "answers", "correct_words"):
            vals = activity.get(key)
            if isinstance(vals, list) and vals:
                return len(vals)
        return len(re.findall(r"\*([^*]+)\*", str(activity.get("text") or activity.get("passage") or "")))
    if atype == "essay-response":
        return 1
    items = activity.get("items")
    return len(items) if isinstance(items, list) else 0


def _iter_section_activities(data: Any) -> list[tuple[str, int, dict[str, Any]]]:
    if isinstance(data, dict):
        return [
            (sec, idx, act)
            for sec in ("inline", "workbook", "activities")
            if isinstance(data.get(sec), list)
            for idx, act in enumerate(data[sec], 1)
            if isinstance(act, dict)
        ]
    if isinstance(data, list):
        return [("root", idx, act) for idx, act in enumerate(data, 1) if isinstance(act, dict)]
    return []


def _normalize_text_key(text: str) -> str:
    return re.sub(r"\s+", " ", _strip_stress(text).strip().lower())


def _clean_ec_token(word: str) -> str:
    return _EC_CLEAN_RE.sub("", word).strip("-")


def _extract_plan_examples(plan_data: Any) -> list[tuple[str, str]]:
    """Extract learner-facing example strings from a module plan, excluding historical plan_fixes."""
    if not isinstance(plan_data, dict):
        return []
    out: list[tuple[str, str]] = []

    def walk(node: Any, path: str) -> None:
        if isinstance(node, str):
            if node.strip():
                out.append((path, node.strip()))
        elif isinstance(node, list):
            for idx, elem in enumerate(node, 1):
                walk(elem, f"{path}[{idx}]")
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(v, f"{path}.{k}")

    for field in ("title", "subtitle", "objectives", "dialogue_situations", "content_outline", "vocabulary_hints", "grammar", "activity_hints"):
        if field in plan_data:
            walk(plan_data[field], field)
    return out


def _collect_all_tokens_for_vesum(activities_doc: Any, md_text: str | None, plan_examples: Sequence[tuple[str, str]]) -> set[str]:
    tokens: set[str] = set()

    def harvest(text: str) -> None:
        tokens.update(_strip_stress(m.group(0)) for m in TOKEN_RE.finditer(text))

    def walk(node: Any) -> None:
        if isinstance(node, str):
            harvest(node)
        elif isinstance(node, list):
            for elem in node:
                walk(elem)
        elif isinstance(node, dict):
            for val in node.values():
                walk(val)

    walk(activities_doc)
    if md_text:
        harvest(md_text)
    for _, text in plan_examples:
        harvest(text)
    return tokens


def _iter_activity_text_fields(section_acts: Sequence[tuple[str, int, dict[str, Any]]]) -> Iterator[tuple[str, str, str, bool]]:
    """Yield (place, text, unknown_kind, is_standalone) for every checkable text field in activities."""
    for sec, ai, act in section_acts:
        atype = str(act.get("type") or "")
        act_place = f"activities.yaml:{sec}[{ai}]({atype}:{act.get('title') or ''})"
        for key in ("title", "instruction", "prompt", "text", "model_answer"):
            val = act.get(key)
            if isinstance(val, str) and val:
                yield f"{act_place}.{key}", val, "unknown_word", False

        for ii, it in enumerate(act.get("items") or [], 1):
            if isinstance(it, str):
                yield f"{act_place}#{ii}", it, "unknown_word", False
                continue
            if not isinstance(it, dict):
                continue
            item_place = f"{act_place}#{ii}"
            tf_val = it.get("correct") if "correct" in it else it.get("answer")
            is_false_tf = atype == "true-false" and tf_val is False
            err_sub = str(it.get("error") or "") if atype == "error-correction" else ""
            ans_str = str(it.get("answer") or it.get("correction") or "")

            for key in ("sentence", "prompt", "question", "statement", "source", "answer", "correction", "explanation"):
                if is_false_tf and key == "statement":
                    continue
                val = it.get(key)
                if not isinstance(val, str) or not val:
                    continue
                if atype == "error-correction" and key == "sentence" and err_sub and err_sub in val:
                    val = val.replace(err_sub, " ")
                yield f"{item_place}.{key}", val, "unknown_word", key in ("answer", "correction", "source")

            correct_idx = it.get("correct") if type(it.get("correct")) is int else None
            for oi, opt in enumerate(it.get("options") or [], 1):
                if isinstance(opt, dict):
                    opt_text, is_winner = str(opt.get("text") or ""), bool(opt.get("correct"))
                elif isinstance(opt, str):
                    opt_text = opt
                    if atype == "error-correction" and err_sub and err_sub in opt_text and opt_text != ans_str:
                        continue
                    is_winner = (opt_text == ans_str) or (correct_idx == oi - 1)
                else:
                    continue
                if opt_text:
                    yield f"{item_place}.opt[{oi}]", opt_text, ("unknown_word" if is_winner else "unknown_distractor_word"), True

            for wi, w in enumerate(it.get("words") or [], 1):
                yield f"{item_place}.word[{wi}]", str(w), "unknown_word", True

        for pi, pair in enumerate(act.get("pairs") or [], 1):
            if isinstance(pair, dict):
                for side in ("left", "right"):
                    if pair.get(side):
                        yield f"{act_place}#pair[{pi}].{side}", str(pair[side]), "unknown_word", True

        for gi, group in enumerate(act.get("groups") or [], 1):
            if isinstance(group, dict):
                for ii, item in enumerate(group.get("items") or [], 1):
                    yield f"{act_place}#group[{gi}].item[{ii}]", str(item), "unknown_word", True

        for ti, tgt in enumerate(act.get("targets") or [], 1):
            yield f"{act_place}#target[{ti}]", str(tgt), "unknown_word", True


def _quiz_correct_text(item: dict[str, Any]) -> str | None:
    opts = item.get("options") or []
    corr = item.get("correct")
    if type(corr) is int and 0 <= corr < len(opts):
        opt = opts[corr]
        return str(opt.get("text") or "") if isinstance(opt, dict) else str(opt)
    return next((str(o.get("text") or "") for o in opts if isinstance(o, dict) and o.get("correct")), None)


# ---------------------------------------------------------------------------
# Existing checks reuse & missing structural checks (AC-02)
# ---------------------------------------------------------------------------


def _check_existing_activity_validators(activities_doc: Any, vesum: VesumCache, emit: _Emitter) -> None:
    flat = flatten_lesson_activities(activities_doc)
    simple_checks: tuple[tuple[Any, str, str], ...] = (
        (check_fill_in_answer_in_options, "answer_not_in_choices", "check_fill_in_answer_in_options"),
        (check_duplicate_options, "multiple_correct_answers", "check_duplicate_options"),
        (check_unjumble_empty_jumbled, "answer_not_in_choices", "check_unjumble_empty_jumbled"),
        (check_activity_intentional_error_leak, "task_contradiction", "check_activity_intentional_error_leak"),
    )
    for fn, kind, name in simple_checks:
        for v in fn(flat):
            msg = str(v.get("message", ""))
            emit(kind, f"activities.yaml:{v.get('activity', '')}", msg, msg, f"scripts/audit/checks/activity_validation.py:{name}")

    for fn, name in ((check_quiz_single_correct, "check_quiz_single_correct"), (check_translate_single_correct, "check_translate_single_correct")):
        for v in fn(flat):
            msg = str(v.get("message", ""))
            kind = "answer_not_in_choices" if "has 0 " in msg else "multiple_correct_answers"
            emit(kind, f"activities.yaml:{v.get('activity', '')}", msg, msg, f"scripts/audit/checks/activity_validation.py:{name}")

    for v in check_fill_in_blank_formatting(flat):
        msg = str(v.get("message", ""))
        emit(
            "broken_gap_sentence",
            f"activities.yaml:{v.get('activity', 'fill-in')}",
            msg,
            f"{msg} (FillIn.tsx renders only the first blank and drops trailing text)",
            "scripts/audit/checks/activity_validation.py:check_fill_in_blank_formatting",
        )

    for v in check_error_correction_stem_quality(flat, level="a2"):
        msg = str(v.get("message", ""))
        emit("broken_gap_sentence", f"activities.yaml:{v.get('activity', 'error-correction')}", msg, msg, "scripts/audit/checks/activity_validation.py:check_error_correction_stem_quality")

    for v in check_error_correction_hints(flat):
        msg = str(v.get("issue", ""))
        emit("task_contradiction", "activities.yaml:error-correction", msg, msg, "scripts/audit/checks/activity_format_checks.py:check_error_correction_hints")

    if vesum.available:
        for v in check_unjumble_runon_answer(flat):
            msg = str(v.get("message", ""))
            m = re.search(r'capital letter "([^"]+)"', msg)
            if m and vesum.is_proper_noun(m.group(1).rstrip(".,!?:;—»")):
                continue
            emit("broken_gap_sentence", f"activities.yaml:{v.get('activity', 'unjumble')}", str(v.get("answer") or msg), msg, "scripts/audit/checks/activity_validation.py:check_unjumble_runon_answer")

        for v in check_indeclinable_case_drills(flat, db_path=vesum.db_path):
            if v.get("type") == "VESUM_DB_UNAVAILABLE":
                continue
            msg = str(v.get("message", ""))
            m = re.search(r'indeclinable word "([^"]+)"', msg)
            if m and any(a.get("pos") in ("noun", "adj", "numr") and ":nv" not in a.get("tags", "") for a in vesum.lookup(m.group(1))):
                continue
            emit("task_contradiction", f"activities.yaml:{v.get('activity', '')}", msg, msg, "scripts/audit/checks/activity_validation.py:check_indeclinable_case_drills")


def _check_missing_choice_and_structure(section_acts: Sequence[tuple[str, int, dict[str, Any]]], emit: _Emitter) -> None:
    for sec, ai, act in section_acts:
        atype = str(act.get("type") or "")
        act_place = f"activities.yaml:{sec}[{ai}]({atype}:{act.get('title') or ''})"

        if atype == "error-correction":
            for ii, it in enumerate(act.get("items") or [], 1):
                if not isinstance(it, dict):
                    continue
                place = f"{act_place}#{ii}"
                sent, err = str(it.get("sentence") or ""), str(it.get("error") or "")
                corr = str(it.get("correction") or it.get("answer") or "")
                if err:
                    sent_toks = {_clean_ec_token(t).lower() for t in sent.split() if _clean_ec_token(t)}
                    err_toks = {_clean_ec_token(t).lower() for t in err.split() if _clean_ec_token(t)}
                    if err not in sent and not (sent_toks & err_toks):
                        emit(
                            "answer_not_in_choices",
                            place,
                            f"error={err!r} | sentence={sent!r}",
                            f"error-correction target {err!r} has no clickable token in sentence (step 1 unsolvable in ErrorCorrection.tsx)",
                            "site/src/components/ErrorCorrection.tsx:handleWordClick",
                        )
                winner, rendered_opts = error_correction_render_values(sent, err, corr, it.get("options"))
                if isinstance(rendered_opts, list) and rendered_opts and isinstance(winner, str) and winner:
                    if winner not in rendered_opts:
                        emit(
                            "answer_not_in_choices",
                            place,
                            f"correctForm={winner!r} | options={rendered_opts!r}",
                            f"rendered correctForm {winner!r} is not in rendered options {rendered_opts!r}",
                            "scripts/build/activity_renderer.py:error_correction_render_values",
                        )
                    norm_opts = [_normalize_text_key(str(o)) for o in rendered_opts]
                    if len(set(norm_opts)) < len(norm_opts):
                        emit("multiple_correct_answers", place, f"options={rendered_opts!r}", "rendered error-correction options contain duplicate chips", "scripts/build/activity_renderer.py:error_correction_render_values")

        elif atype == "quiz":
            for ii, it in enumerate(act.get("items") or [], 1):
                if not isinstance(it, dict) or not (it.get("options") or []):
                    continue
                opts, quiz_corr = it["options"], it.get("correct")
                if not (type(quiz_corr) is int and not 0 <= quiz_corr < len(opts)):
                    try:
                        quiz_correct_indices(it, ii - 1)
                    except QuizCorrectnessError as exc:
                        if "no correct" not in str(exc).lower() and "multiple" not in str(exc).lower():
                            emit("answer_not_in_choices", f"{act_place}#{ii}", str(it.get("question") or it.get("prompt") or ""), str(exc), "scripts/build/activity_renderer.py:quiz_correct_indices")

        elif atype == "mark-the-words":
            text = str(act.get("text") or act.get("passage") or "")
            for ti, tgt in enumerate(act.get("targets") or act.get("answers") or act.get("correct_words") or [], 1):
                if str(tgt) and str(tgt) not in text:
                    emit("answer_not_in_choices", f"{act_place}#target[{ti}]", f"target={str(tgt)!r} | text={text[:90]!r}", f"mark-the-words target {str(tgt)!r} is not present in text", "a2_exercise_sweep:mark_the_words_targets")

        elif atype == "match-up":
            # MatchUp.tsx:171 grades by right-label equality (PR #12443), so repeated right labels
            # are solvable. Repeated left labels with *different* right labels remain ambiguous.
            seen_left: dict[str, tuple[int, str]] = {}
            for pi, pair in enumerate(act.get("pairs") or [], 1):
                if not isinstance(pair, dict):
                    continue
                left, right = str(pair.get("left") or "").strip(), str(pair.get("right") or "").strip()
                lk, rk = _normalize_text_key(left), _normalize_text_key(right)
                if lk and lk in seen_left:
                    prev_pi, prev_rk = seen_left[lk]
                    if rk != prev_rk:
                        emit("multiple_correct_answers", f"{act_place}#pair[{pi}]", f"left={left!r} (also pair[{prev_pi}])", f"duplicate left tile {left!r} with different right targets makes pairing ambiguous", "a2_exercise_sweep:match_up_left_ambiguity")
                elif lk:
                    seen_left[lk] = (pi, rk)

        elif atype == "group-sort":
            seen_group: dict[str, str] = {}
            for gi, group in enumerate(act.get("groups") or [], 1):
                if not isinstance(group, dict):
                    continue
                label = str(group.get("label") or group.get("name") or f"group[{gi}]")
                for ii, item in enumerate(group.get("items") or [], 1):
                    key = _normalize_text_key(str(item))
                    if not key:
                        continue
                    if key in seen_group:
                        prev = seen_group[key]
                        kind = "duplicate_item" if prev == label else "multiple_correct_answers"
                        reason = f"item {str(item)!r} appears twice in group {label!r}" if prev == label else f"item {str(item)!r} belongs to two different groups ({prev!r} and {label!r})"
                        emit(kind, f"{act_place}#group[{gi}].item[{ii}]", f"{str(item)!r} in {prev!r} and {label!r}", reason, "a2_exercise_sweep:group_sort_membership")
                    else:
                        seen_group[key] = label

        elif atype == "odd-one-out":
            for ii, it in enumerate(act.get("items") or [], 1):
                if isinstance(it, dict):
                    words, ooo_corr = it.get("words") or [], it.get("correct")
                    if not (type(ooo_corr) is int and 0 <= ooo_corr < len(words)):
                        emit("answer_not_in_choices", f"{act_place}#{ii}", f"correct={ooo_corr!r} | words={words!r}", f"odd-one-out correct index {ooo_corr!r} is out of range for {len(words)} words", "a2_exercise_sweep:odd_one_out_index")

        elif atype == "order":
            items_o, co = act.get("items") or [], act.get("correct_order") or []
            if not isinstance(co, list) or sorted(x for x in co if type(x) is int) != list(range(len(items_o))):
                emit("answer_not_in_choices", act_place, f"len(items)={len(items_o)} correct_order={co!r}", "order activity correct_order is not a permutation of 0..len(items)-1", "a2_exercise_sweep:order_permutation")

        elif atype == "unjumble":
            for ii, it in enumerate(act.get("items") or [], 1):
                if not isinstance(it, dict):
                    continue
                words, ans = it.get("words") or [], str(it.get("answer") or "")
                if not words or not ans:
                    continue
                w_toks = Counter(re.sub(r"[.,!?;:«»\"—–-]", "", t).lower() for c in words for t in str(c).split() if re.sub(r"[.,!?;:«»\"—–-]", "", t))
                a_toks = Counter(re.sub(r"[.,!?;:«»\"—–-]", "", t).lower() for t in ans.split() if re.sub(r"[.,!?;:«»\"—–-]", "", t))
                if w_toks != a_toks:
                    emit("answer_not_in_choices", f"{act_place}#{ii}", f"words={words!r} | answer={ans!r}", "unjumble words multiset does not match answer tokens", "a2_exercise_sweep:unjumble_multiset")

        elif atype == "true-false":
            for ii, it in enumerate(act.get("items") or [], 1):
                if isinstance(it, dict):
                    val = it.get("correct") if "correct" in it else it.get("answer")
                    if not isinstance(val, bool):
                        emit("answer_not_in_choices", f"{act_place}#{ii}", f"statement={str(it.get('statement') or '')[:80]!r} val={val!r}", f"true-false item lacks boolean correct/answer (got {val!r})", "a2_exercise_sweep:true_false_boolean")


# ---------------------------------------------------------------------------
# Dictionary-backed grammatical contradictions & dual-valid options (VESUM)
# ---------------------------------------------------------------------------


def _extract_gram_labels(text: str, specs: Sequence[tuple[str, str, re.Pattern[str]]]) -> list[tuple[str, str]]:
    if specs is GENDER_LABELS and not _GENDER_CONTEXT_RE.search(text) and not re.search(r"\b(?:masculine|feminine|neuter)\b", text, re.IGNORECASE):
        return []
    return [(tag, name) for tag, name, pattern in specs if pattern.search(text)]


def _clean_vesum(analyses: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    return [a for a in analyses if not (set(a.get("tags", "").split(":")) & NONSTANDARD_VESUM_TAGS)]


def _gram_tuples_clean(analyses: Sequence[dict[str, Any]]) -> set[tuple[str, str, str | None, str | None, str | None]]:
    out: set[tuple[str, str, str | None, str | None, str | None]] = set()
    for a in _clean_vesum(analyses):
        parts = set(a.get("tags", "").split(":"))
        for c in (parts & {"v_naz", "v_rod", "v_dav", "v_zna", "v_oru", "v_mis", "v_kly"}) or {None}:
            for gn in (parts & {"m", "f", "n", "p"}) or {None}:
                for asp in (parts & {"imperf", "perf"}) or {None}:
                    out.add((str(a.get("lemma", "")), str(a.get("pos", "")), gn, c, asp))
    return out


def _check_words_against_gram(words: Sequence[str], facet: str, req_tag: str, vesum: VesumCache) -> list[str] | None:
    """Return attested tag preview if matching POS tokens exist and NONE satisfies req_tag; else None."""
    if facet == "case":
        an = [a for w in words for a in vesum.lookup(w) if a.get("pos") in ("noun", "adj", "numr") and ":nv" not in a.get("tags", "")]
        ok = any(req_tag in a["tags"].split(":") for a in an)
    elif facet == "aspect":
        an = [a for w in words for a in vesum.lookup(w) if a.get("pos") == "verb"]
        ok = any(req_tag in a["tags"].split(":") for a in an)
    elif facet == "gender":
        all_na = [a for w in words for a in vesum.lookup(w) if a.get("pos") in ("noun", "adj")]
        # Ukrainian plural forms carry :p: without a gender tag in VESUM; do not falsify via a singular homograph (e.g. міст = gen.pl of місто / nom.sg of міст).
        if any("p" in a["tags"].split(":") for a in all_na):
            return None
        an = all_na
        ok = any(req_tag in a["tags"].split(":") for a in an)
    else:  # number
        an = [a for w in words for a in vesum.lookup(w) if a.get("pos") in ("noun", "adj", "verb")]
        ok = any(("p" in a["tags"].split(":") if req_tag == "p" else bool(set(a["tags"].split(":")) & {"s", "m", "f", "n"})) for a in an)
    return sorted({str(a["tags"]) for a in an})[:3] if (an and not ok) else None


def _check_dictionary_contradictions_and_dual_answers(
    slug: str,
    section_acts: Sequence[tuple[str, int, dict[str, Any]]],
    md_text: str | None,
    plan_examples: Sequence[tuple[str, str]],
    vesum: VesumCache,
    emit: _Emitter,
) -> None:
    if not vesum.available:
        return

    for sec, ai, act in section_acts:
        atype = str(act.get("type") or "")
        header = f"{act.get('title') or ''} {act.get('instruction') or ''}"
        act_place = f"activities.yaml:{sec}[{ai}]({atype}:{act.get('title') or ''})"

        if atype == "fill-in":
            h_cases = _extract_gram_labels(header, CASE_LABELS)
            h_asps = _extract_gram_labels(header, ASPECT_LABELS)
            h_gens = _extract_gram_labels(header, GENDER_LABELS)
            h_nums = _extract_gram_labels(header, NUMBER_LABELS)
            for ii, it in enumerate(act.get("items") or [], 1):
                if not isinstance(it, dict):
                    continue
                place = f"{act_place}#{ii}"
                sent, ans = str(it.get("sentence") or ""), str(it.get("answer") or "").strip()
                opts = [str(o).strip() for o in (it.get("options") or [])]
                ans_words = TOKEN_RE.findall(ans) if (ans and "/" not in ans) else []
                if not ans_words:
                    continue

                req_case: tuple[str, str] | None = None
                gov_source = ""
                m_prev = re.search(r"(?<!\w)([А-ЯҐЄІЇа-яґєії'’ʼ]+)\s+(?:_{2,}|\[blank\])", sent)
                if m_prev:
                    pw = m_prev.group(1).lower()
                    if pw in GENITIVE_GOVERNORS:
                        req_case, gov_source = ("v_rod", "genitive"), f"governor «{m_prev.group(1)}» requires genitive"
                    elif pw in DATIVE_GOVERNORS:
                        req_case, gov_source = ("v_dav", "dative"), f"governor «{m_prev.group(1)}» requires dative"
                    elif pw in LOCATIVE_GOVERNORS:
                        req_case, gov_source = ("v_mis", "locative"), f"governor «{m_prev.group(1)}» requires locative"
                if req_case is not None:
                    decl = [a for a in vesum.lookup(ans_words[0]) if a.get("pos") in ("noun", "adj", "numr") and ":nv" not in a.get("tags", "")]
                    if decl and not any(req_case[0] in a["tags"].split(":") for a in decl):
                        emit("task_contradiction", place, f"{sent} [answer={ans!r}]", f"{gov_source}, but VESUM does not attest {req_case[1]} ({req_case[0]}) for «{ans_words[0]}»", "VESUM")

                for facet, labels in (("case", h_cases), ("aspect", h_asps), ("gender", h_gens), ("number", h_nums)):
                    if len(labels) == 1 and (bad := _check_words_against_gram(ans_words, facet, labels[0][0], vesum)):
                        emit("task_contradiction", place, f"{sent} [answer={ans!r}]", f"task asks for {labels[0][1]} ({labels[0][0]}), but VESUM attests only {bad}", "VESUM")

                if (
                    len(ans_words) == 1
                    and len(BLANK_RE.findall(sent)) == 1
                    and (m_next := re.search(r"(?:_{2,}|\[blank\])\s+([А-ЯҐЄІЇа-яґєії'’ʼ-]+)", sent))
                ):
                        a_an, n_an = vesum.lookup(ans_words[0]), vesum.lookup(m_next.group(1))
                        if (
                            a_an and n_an
                            and all(a.get("pos") == "adj" and ":nv" not in a.get("tags", "") for a in a_an)
                            and all(n.get("pos") == "noun" and ":nv" not in n.get("tags", "") for n in n_an)
                        ):
                            gc = lambda rows: {  # noqa: E731
                                (gn, c)
                                for r in rows
                                for gn in (set(r["tags"].split(":")) & {"m", "f", "n", "p"})
                                for c in (set(r["tags"].split(":")) & {"v_naz", "v_rod", "v_dav", "v_zna", "v_oru", "v_mis", "v_kly"})
                            }
                            if gc(a_an) and gc(n_an) and not (gc(a_an) & gc(n_an)):
                                emit("task_contradiction", place, f"{ans_words[0]} {m_next.group(1)} | {sent}", f"adjective «{ans_words[0]}» and noun «{m_next.group(1)}» share no agreeing (gender/number, case) in VESUM", "VESUM")

                if len(ans_words) == 1 and len(opts) >= 2:
                    active_case = req_case[0] if req_case else (h_cases[0][0] if len(h_cases) == 1 else None)
                    ans_tuples = _gram_tuples_clean(vesum.lookup(ans_words[0]))
                    ans_tags = {(a["lemma"], a["pos"], a["tags"].replace(":var", "")) for a in _clean_vesum(vesum.lookup(ans_words[0]))}
                    for opt in opts:
                        if opt == ans or " " in opt:
                            continue
                        opt_an = vesum.lookup(opt)
                        shared = ans_tuples & _gram_tuples_clean(opt_an)
                        if active_case is not None:
                            shared = {t for t in shared if t[3] == active_case}
                        else:
                            opt_tags = {(a["lemma"], a["pos"], a["tags"].replace(":var", "")) for a in _clean_vesum(opt_an)}
                            if not (ans_tags and ans_tags == opt_tags):
                                shared = set()
                        if shared:
                            emit("multiple_correct_answers", place, f"answer={ans!r} vs option={opt!r} | {sent}", f"both «{ans}» and «{opt}» attest the same required VESUM form {sorted(shared)[:2]}", "VESUM")
                            break

        elif atype == "group-sort":
            for gi, group in enumerate(act.get("groups") or [], 1):
                if not isinstance(group, dict):
                    continue
                lbl = str(group.get("label") or group.get("name") or "")
                specs = (
                    ("case", _extract_gram_labels(lbl, CASE_LABELS)),
                    ("aspect", _extract_gram_labels(lbl, ASPECT_LABELS)),
                    ("gender", _extract_gram_labels(lbl, GENDER_LABELS)),
                    ("number", _extract_gram_labels(lbl, NUMBER_LABELS)),
                )
                for ii, item in enumerate(group.get("items") or [], 1):
                    words = TOKEN_RE.findall(str(item))
                    if not words:
                        continue
                    for facet, labels in specs:
                        if len(labels) == 1 and (bad := _check_words_against_gram(words, facet, labels[0][0], vesum)):
                            emit("task_contradiction", f"{act_place}#group[{gi}].item[{ii}]", f"group={lbl!r} item={str(item)!r}", f"group requires {labels[0][1]} ({labels[0][0]}), contradicted by VESUM {bad}", "VESUM")

        elif atype == "quiz":
            for ii, it in enumerate(act.get("items") or [], 1):
                if not isinstance(it, dict):
                    continue
                q, corr_text = str(it.get("question") or it.get("prompt") or ""), _quiz_correct_text(it)
                if not corr_text:
                    continue
                place = f"{act_place}#{ii}"
                quoted = QUOTED_UK_RE.findall(q)
                c_cases, c_asps = _extract_gram_labels(corr_text, CASE_LABELS), _extract_gram_labels(corr_text, ASPECT_LABELS)
                c_gens, c_nums = _extract_gram_labels(corr_text, GENDER_LABELS), _extract_gram_labels(corr_text, NUMBER_LABELS)
                if len(quoted) == 1:
                    for facet, labels in (("case", c_cases), ("aspect", c_asps), ("gender", c_gens), ("number", c_nums)):
                        if len(labels) == 1 and (bad := _check_words_against_gram([quoted[0]], facet, labels[0][0], vesum)):
                            emit("task_contradiction", place, f"{q} -> {corr_text!r}", f"quiz marks «{quoted[0]}» as {labels[0][1]} ({labels[0][0]}), contradicted by VESUM {bad}", "VESUM")
                corr_words = TOKEN_RE.findall(corr_text)
                q_cases, q_asps = _extract_gram_labels(q, CASE_LABELS), _extract_gram_labels(q, ASPECT_LABELS)
                q_gens, q_nums = _extract_gram_labels(q, GENDER_LABELS), _extract_gram_labels(q, NUMBER_LABELS)
                if len(corr_words) == 1 and not CASE_MEANING_RE.search(q):
                    if len(q_cases) == 1 and not c_cases and CASE_ASK_RE.search(q) and (bad := _check_words_against_gram(corr_words, "case", q_cases[0][0], vesum)):
                        emit("task_contradiction", place, f"{q} -> {corr_text!r}", f"quiz asks for {q_cases[0][1]} ({q_cases[0][0]}), contradicted by VESUM {bad}", "VESUM")
                    if len(q_asps) == 1 and not c_asps and (bad := _check_words_against_gram(corr_words, "aspect", q_asps[0][0], vesum)):
                        emit("task_contradiction", place, f"{q} -> {corr_text!r}", f"quiz asks for {q_asps[0][1]} ({q_asps[0][0]}), contradicted by VESUM {bad}", "VESUM")
                    if len(q_gens) == 1 and not c_gens and CASE_ASK_RE.search(q) and (bad := _check_words_against_gram(corr_words, "gender", q_gens[0][0], vesum)):
                        emit("task_contradiction", place, f"{q} -> {corr_text!r}", f"quiz asks for {q_gens[0][1]} ({q_gens[0][0]}), contradicted by VESUM {bad}", "VESUM")
                    if len(q_nums) == 1 and not c_nums and CASE_ASK_RE.search(q) and (bad := _check_words_against_gram(corr_words, "number", q_nums[0][0], vesum)):
                        emit("task_contradiction", place, f"{q} -> {corr_text!r}", f"quiz asks for {q_nums[0][1]} ({q_nums[0][0]}), contradicted by VESUM {bad}", "VESUM")

        elif atype == "mark-the-words":
            for ti, tgt in enumerate(act.get("targets") or act.get("answers") or act.get("correct_words") or [], 1):
                words = TOKEN_RE.findall(str(tgt))
                for facet, labels in (("aspect", _extract_gram_labels(header, ASPECT_LABELS)), ("case", _extract_gram_labels(header, CASE_LABELS))):
                    if words and len(labels) == 1 and (bad := _check_words_against_gram(words, facet, labels[0][0], vesum)):
                        emit("task_contradiction", f"{act_place}#target[{ti}]", f"target={tgt!r} | {header[:70]}", f"mark-the-words asks for {labels[0][1]}, contradicted by VESUM {bad}", "VESUM")

    def _is_meta(word: str) -> bool:
        return word.lower() in GRAM_METALANGUAGE_LEMMAS or any(a.get("lemma", "").lower() in GRAM_METALANGUAGE_LEMMAS for a in vesum.lookup(word))

    def _check_prose_examples(place_prefix: str, text: str) -> None:
        if "vocabulary_hints" in place_prefix:
            return
        cleaned = BAD_TAG_RE.sub(" ", STRIKETHROUGH_RE.sub(" ", CODE_BLOCK_RE.sub(" ", text)))
        for ln, line in enumerate(cleaned.splitlines(), 1):
            if any(marker in line for marker in NEGATIVE_LINE_MARKERS):
                continue
            loc = f"{place_prefix}:{ln}" if place_prefix.endswith("module.md") else place_prefix
            for m in INLINE_GRAM_PAREN_RE.finditer(line):
                word_raw, paren = m.group(1).strip("`«\""), m.group(2)
                if len(word_raw) <= 2 or _is_meta(word_raw) or re.fullmatch(r"[A-Za-z\s,;/—–-]+", paren.strip()) or "+" in paren:
                    continue
                cases, asps = _extract_gram_labels(paren, CASE_LABELS), _extract_gram_labels(paren, ASPECT_LABELS)
                if len(cases) == 1 and (bad := _check_words_against_gram([word_raw], "case", cases[0][0], vesum)):
                    emit("task_contradiction", loc, f"{word_raw} ({paren})", f"example labels «{word_raw}» as {cases[0][1]} ({cases[0][0]}), contradicted by VESUM {bad}", "VESUM")
                if len(asps) == 1 and re.search(r"^(?:недоконан|доконан)", paren.strip(), re.IGNORECASE) and (bad := _check_words_against_gram([word_raw], "aspect", asps[0][0], vesum)):
                    emit("task_contradiction", loc, f"{word_raw} ({paren})", f"example labels «{word_raw}» as {asps[0][1]} ({asps[0][0]}), contradicted by VESUM {bad}", "VESUM")
            for pattern, word_grp in ((COLON_GRAM_EXAMPLE_RE, 3), (CASE_ENDING_EXAMPLE_RE, 2)):
                for m in pattern.finditer(line):
                    if word_grp == 3 and ("→" in line[m.end() : m.end() + 8] or "->" in line[m.end() : m.end() + 8]):
                        continue
                    word_raw = m.group(word_grp).strip("`«\"")
                    cases = _extract_gram_labels(m.group(1), CASE_LABELS)
                    if len(cases) == 1 and len(word_raw) > 2 and not _is_meta(word_raw) and (bad := _check_words_against_gram([word_raw], "case", cases[0][0], vesum)):
                        emit("task_contradiction", loc, m.group(0)[:90], f"example lists «{word_raw}» under {cases[0][1]} ({cases[0][0]}), contradicted by VESUM {bad}", "VESUM")

    if md_text:
        _check_prose_examples("module.md", md_text)
    for field_path, text in plan_examples:
        _check_prose_examples(f"plans/a2/{slug}.yaml:{field_path}", text)


# ---------------------------------------------------------------------------
# Unknown words, stress errors, broken gap sentences, duplicates, mixed script
# ---------------------------------------------------------------------------


def _is_likely_name(raw_token: str, line: str, start: int, *, is_standalone_field: bool) -> bool:
    bare = _strip_stress(raw_token)
    if not bare or not bare[0].isupper():
        return False
    if bare.isupper() and len(bare) <= 5:
        return True
    if not is_standalone_field and start > 0:
        prefix = line[:start]
        if re.fullmatch(r"[\s#>*\-•|`\"«(\[\d.)]+", prefix):
            return False
        if not re.search(r"(?:^|[.!?:—–«\"(\[|*]|\-\s*)\s*$", prefix):
            return True
    return False


def _scan_unknown_words_in_text(
    *, place: str, text: str, vesum: VesumCache, emit: _Emitter, kind: str = "unknown_word", is_standalone_field: bool = False
) -> None:
    if not vesum.available or not text:
        return
    cleaned = PHONETIC_BRACKET_RE.sub(" ", STRIKETHROUGH_RE.sub(" ", BAD_TAG_RE.sub(" ", CODE_BLOCK_RE.sub(" ", text))))
    seen_here: set[str] = set()
    in_wrong_col_table = False

    for ln, line in enumerate(cleaned.splitlines(), 1):
        stripped = line.strip()
        if place == "module.md":
            if stripped.startswith("|") and WRONG_TABLE_HEADER_RE.search(stripped):
                in_wrong_col_table = True
                continue
            if not stripped.startswith("|"):
                in_wrong_col_table = False
            elif in_wrong_col_table and len(cells := line.split("|")) >= 3:
                line = "|" + " " * len(cells[1]) + "|" + "|".join(cells[2:])
        if any(m in line for m in NEGATIVE_LINE_MARKERS) or NEGATIVE_INLINE_RE.search(line):
            continue
        loc = f"{place}:{ln}" if place == "module.md" else place
        for m in TOKEN_RE.finditer(line):
            start, end, raw = m.start(), m.end(), m.group(0)
            if (start > 0 and line[start - 1] in ("-", "*")) or (end < len(line) and line[end] == "-"):
                continue
            if (start > 0 and "\u00c0" <= line[start - 1] <= "\u024f") or (end < len(line) and "\u00c0" <= line[end] <= "\u024f"):
                continue
            bare = _strip_stress(raw)
            if end < len(line) and line[end] in (".", "/") and len(bare) <= 6:
                continue
            if bare.lower() in GRAM_ABBREVS and ((start > 0 and line[start - 1] in ("(", "/")) or (end < len(line) and line[end] in (")", "/"))):
                continue
            if len(bare) <= 1 or bare.lower() in PHONETIC_CITATIONS or bare.lower() in seen_here or vesum.is_known(bare):
                continue
            if "-" not in bare:
                low = bare.lower()
                if any(low.startswith(p) and len(low) - len(p) >= 3 and vesum.is_known(low[len(p) :]) for p in SOLID_PREFIXES):
                    continue
            else:
                parts = bare.split("-")
                if parts[0].lower() not in SOLID_PREFIXES:
                    if len(parts) == 2 and len(parts[0]) == 1 and parts[1].lower().startswith("подібн"):
                        continue
                    if (all(len(p) >= 2 for p in parts) and all(vesum.is_known(p) for p in parts)) or vesum.is_known("".join(parts)):
                        continue
            if _is_likely_name(raw, line, start, is_standalone_field=is_standalone_field):
                continue
            seen_here.add(bare.lower())
            extra = " (Правопис 2019 §35 writes prefix solid without hyphen)" if "-" in bare and bare.split("-")[0].lower() in SOLID_PREFIXES else ""
            emit(kind, loc, f"«{bare}» in: {line.strip()[:90]}", f"word «{bare}» is not attested in VESUM{extra}", "VESUM")


def _fold_latin_accent_to_cyrillic_bare(word: str) -> str:
    return _strip_stress(word.translate(str.maketrans("áéíóúýÁÉÍÓÚÝ", "аеіоуиАЕІОУИ"))).lower()


def _has_any_stress_mark(word: str) -> bool:
    return any(ch in word for ch in STRESS_CHARS) or any("\u00c0" <= ch <= "\u024f" for ch in word)


def _check_stress_in_text(
    *, place: str, text: str, stress_cache: dict[str, dict[str, Any]], emit: _Emitter, check_oracle: bool = True
) -> None:
    if not text or (ACUTE not in text and GRAVE not in text and not PRECOMPOSED_LATIN_ACCENT_RE.search(text)):
        return
    for ln, line in enumerate(BAD_TAG_RE.sub(" ", STRIKETHROUGH_RE.sub(" ", text)).splitlines(), 1):
        has_stress = ACUTE in line or GRAVE in line
        if (not has_stress and not PRECOMPOSED_LATIN_ACCENT_RE.search(line)) or any(m in line for m in NEGATIVE_LINE_MARKERS):
            continue
        loc = f"{place}:{ln}" if place == "module.md" else place

        for pm in STRESS_PAIR_RE.finditer(line):
            w1, w2 = pm.group(1), pm.group(2)
            s1, s2 = _has_any_stress_mark(w1), _has_any_stress_mark(w2)
            b1, b2 = _fold_latin_accent_to_cyrillic_bare(w1), _fold_latin_accent_to_cyrillic_bare(w2)
            if b1 == b2 and _count_vowels(b1) >= 2:
                if s1 != s2:
                    emit("stress_error", loc, pm.group(0), f"missing stress mark on «{w2 if s1 else w1}» in stress contrast «{pm.group(0)}»", "a2_exercise_sweep:missing_contrast_stress")
                elif not s1 and not s2 and "наголос" in line.lower():
                    emit("stress_error", loc, pm.group(0), f"missing stress marks on both words in stress contrast «{pm.group(0)}»", "a2_exercise_sweep:missing_contrast_stress")

        if not has_stress:
            continue
        for m in lesson_text.TWO_STRESSES.finditer(line):
            if "-" not in m.group(0):
                emit("stress_error", loc, m.group(0), f"two stress marks in single word «{m.group(0)}»", "scripts/audit/check_lesson_text.py:TWO_STRESSES")

        for m in TOKEN_RE.finditer(line):
            tok = m.group(0)
            if ACUTE not in tok and GRAVE not in tok:
                continue
            bare, indices = _stress_positions_in_marked_string(tok)
            if not bare or not indices:
                continue
            if any(idx < 0 or idx >= len(bare) or bare[idx] not in UK_VOWELS for idx in indices):
                emit("stress_error", loc, tok, f"stress mark on non-vowel in «{tok}»", "a2_exercise_sweep:stress_on_vowel")
                continue
            if not check_oracle or _count_vowels(bare) < 2:
                continue
            res = stress_cache.setdefault(bare.lower(), verify_stress(bare))
            matches = res.get("matches") or []
            if res.get("status") in ("ok", "ambiguous") and matches:
                allowed: set[tuple[int, ...]] = set()
                expected: list[str] = []
                for match in matches:
                    v_idxs = tuple(int(i) for i in (match.get("vowel_indices") or []))
                    if v_idxs:
                        allowed.add(v_idxs)
                        if match.get("dual_stress") and len(v_idxs) > 1:
                            allowed.update((single,) for single in v_idxs)
                    if (sf := match.get("stressed_form")) and str(sf) not in expected:
                        expected.append(str(sf))
                if tuple(indices) not in allowed:
                    emit("stress_error", loc, tok, f"wrong stress «{tok}»; attested: {', '.join(expected[:3])}", f"scripts/verification/stress.py:verify_stress ({res.get('stress_source') or 'ULIF'})")

        if check_oracle:
            for sf in check_sentence_stress(line):
                emit("stress_error", loc, str(sf.get("phrase") or sf.get("word") or ""), str(sf.get("reason") or "sentence-context stress shift"), "scripts/verification/stress.py:check_sentence_stress")


def _check_missing_sibling_stress(section_acts: Sequence[tuple[str, int, dict[str, Any]]], emit: _Emitter) -> None:
    for sec, ai, act in section_acts:
        act_place = f"activities.yaml:{sec}[{ai}]({act.get('type') or ''}:{act.get('title') or ''})"
        for ii, it in enumerate(act.get("items") or [], 1):
            if not isinstance(it, dict):
                continue
            opt_texts = [str(o.get("text") or "") if isinstance(o, dict) else str(o) for o in (it.get("options") or [])]
            if any(ACUTE in o or GRAVE in o for o in opt_texts):
                missing = [o for o in opt_texts if ACUTE not in o and GRAVE not in o and any(_count_vowels(_strip_stress(t)) >= 2 for t in TOKEN_RE.findall(o))]
                if missing:
                    emit("stress_error", f"{act_place}#{ii}", f"options={opt_texts!r}", f"missing stress mark on sibling option(s) {missing!r} where stress marks are given", "a2_exercise_sweep:missing_sibling_stress")


def _check_fill_in_substituted_sentences(section_acts: Sequence[tuple[str, int, dict[str, Any]]], emit: _Emitter) -> None:
    for sec, ai, act in section_acts:
        if act.get("type") != "fill-in":
            continue
        act_place = f"activities.yaml:{sec}[{ai}](fill-in:{act.get('title') or ''})"
        for ii, it in enumerate(act.get("items") or [], 1):
            if not isinstance(it, dict):
                continue
            sent, ans = str(it.get("sentence") or ""), str(it.get("answer") or "")
            if len(BLANK_RE.findall(sent)) != 1:
                continue
            place = f"{act_place}#{ii}"
            filled = BLANK_RE.sub(ans, sent, count=1).strip()
            # Preserve normal ellipsis ('...', '?..', '!..') and interrobang ('?!', '!?') before checking doubled punctuation.
            punct_check = re.sub(r"\.\.\.|[?!]\.\.|\?!|!\?", ".", filled)
            if dup_m := re.search(r"\b([А-ЯҐЄІЇа-яґєії]{2,})\s+\1\b", filled, re.IGNORECASE):
                emit("broken_gap_sentence", place, filled, f"substituting answer duplicates adjacent word «{dup_m.group(1)}»", "a2_exercise_sweep:gap_substitution")
            elif re.search(r"[.!?]{2,}|\s+[.,!?;:]", punct_check):
                emit("broken_gap_sentence", place, filled, "substituting answer produces broken punctuation", "a2_exercise_sweep:gap_substitution")
            elif re.search(r"[.!?]\s+[А-ЯҐЄІЇA-Z]", ans):
                emit("broken_gap_sentence", place, filled, "answer contains a sentence break inside a single-sentence gap", "a2_exercise_sweep:gap_substitution")
            elif re.search(r"\b(?:Оберіть|Виберіть|Поставте|Напишіть)\b.*(?:->|→|:)", sent):
                emit("broken_gap_sentence", place, filled, "gap prompt mixes a meta-instruction with the sentence instead of forming one sentence", "a2_exercise_sweep:gap_substitution")
            elif re.search(r"[.!?]\s+[а-яґєіїa-z]", filled):
                emit("broken_gap_sentence", place, filled, "substituting answer places terminal punctuation before lowercase continuation", "a2_exercise_sweep:gap_substitution")


def _item_dedup_key(atype: str, item: Any) -> tuple[str, str] | None:
    if isinstance(item, str):
        norm = _normalize_text_key(item)
        return (norm, norm) if norm else None
    if not isinstance(item, dict):
        return None
    stem = item.get("sentence") or item.get("prompt") or item.get("question") or item.get("statement") or item.get("source") or " ".join(str(w) for w in (item.get("words") or []))
    stem_k = _normalize_text_key(str(stem or ""))
    if not stem_k:
        return None
    ans = item.get("answer") if "answer" in item else item.get("correction")
    if ans is None and atype == "quiz":
        ans = _quiz_correct_text(item)
    if ans is None and "correct" in item:
        ans = item.get("correct")
    return stem_k, f"{stem_k}||{_normalize_text_key(str(ans if ans is not None else ''))}"


def _check_duplicate_items(section_acts: Sequence[tuple[str, int, dict[str, Any]]], emit: _Emitter) -> None:
    module_seen: dict[tuple[str, str], str] = {}
    for sec, ai, act in section_acts:
        atype = str(act.get("type") or "")
        act_place = f"activities.yaml:{sec}[{ai}]({atype}:{act.get('title') or ''})"
        if atype == "match-up":
            seen_pair: dict[tuple[str, str], int] = {}
            for pi, pair in enumerate(act.get("pairs") or [], 1):
                if isinstance(pair, dict):
                    pk = (_normalize_text_key(str(pair.get("left") or "")), _normalize_text_key(str(pair.get("right") or "")))
                    if pk[0] and pk[1] and pk in seen_pair:
                        emit("duplicate_item", f"{act_place}#pair[{pi}]", f"{pair.get('left')!r} <-> {pair.get('right')!r}", f"identical match-up pair repeated (first at pair[{seen_pair[pk]}])", "a2_exercise_sweep:duplicate_item")
                    elif pk[0] and pk[1]:
                        seen_pair[pk] = pi
            continue

        act_seen_full: dict[str, str] = {}
        act_seen_stem: dict[str, str] = {}
        for ii, it in enumerate(act.get("items") or [], 1):
            keys = _item_dedup_key(atype, it)
            if keys is None:
                continue
            stem_k, full_k = keys
            place = f"{act_place}#{ii}"
            if full_k in act_seen_full:
                emit("duplicate_item", place, stem_k[:100], f"identical item (same prompt and answer) repeated in same activity (first at {act_seen_full[full_k]})", "a2_exercise_sweep:duplicate_item")
            else:
                act_seen_full[full_k] = place
                if stem_k in act_seen_stem and len(stem_k.split()) >= 4:
                    emit("duplicate_item", place, stem_k[:100], f"same prompt repeated in same activity (first at {act_seen_stem[stem_k]})", "a2_exercise_sweep:duplicate_item")
                elif stem_k not in act_seen_stem:
                    act_seen_stem[stem_k] = place
            mod_key = (atype, full_k)
            if mod_key in module_seen and not module_seen[mod_key].startswith(act_place + "#"):
                emit("duplicate_item", place, stem_k[:100], f"identical {atype} item duplicated across activities in same module (first at {module_seen[mod_key]})", "a2_exercise_sweep:duplicate_item")
            else:
                module_seen.setdefault(mod_key, place)


def _check_latin_and_char_defects(rel_name: str, text: str, emit: _Emitter) -> None:
    for ln, line in enumerate(text.splitlines(), 1):
        plain = lesson_text._plain(line, is_json=False)
        for level, problem, repair in lesson_text._mixed_words(plain):
            if level == "error" or "Latin" in problem:
                emit("latin_in_ukrainian", f"{rel_name}:{ln}", line.strip()[:100], f"{problem} ({repair})", "scripts/audit/check_lesson_text.py:_mixed_words")
        for m in PRECOMPOSED_LATIN_ACCENT_RE.finditer(plain):
            tok = m.group(0)
            chars = ", ".join(sorted({f"U+{ord(c):04X} ({c})" for c in tok if "\u00c0" <= c <= "\u024f"}))
            emit("latin_in_ukrainian", f"{rel_name}:{ln}", f"«{tok}» in: {line.strip()[:80]}", f"precomposed Latin accented character {chars} inside Ukrainian word «{tok}»", "a2_exercise_sweep:precomposed_latin_accent")
        for m in lesson_text.SPLIT_LETTER.finditer(plain):
            emit("latin_in_ukrainian", f"{rel_name}:{ln}", line.strip()[:100], f"decomposed Ukrainian letter «{m.group(0)}» stored as two characters", "scripts/audit/check_lesson_text.py:SPLIT_LETTER")
        for m in lesson_text.INVISIBLE.finditer(plain):
            emit("latin_in_ukrainian", f"{rel_name}:{ln}", line.strip()[:100], f"invisible or broken character U+{ord(m.group(0)):04X}", "scripts/audit/check_lesson_text.py:INVISIBLE")


# ---------------------------------------------------------------------------
# Discovery, orchestration, reporting, CLI (AC-01, AC-05, AC-06)
# ---------------------------------------------------------------------------


def discover_a2_modules(curriculum_root: Path) -> list[str]:
    a2_dir = curriculum_root / "a2"
    if not a2_dir.is_dir():
        raise FileNotFoundError(f"A2 curriculum directory not found: {a2_dir}")
    return sorted(p.parent.name for p in a2_dir.glob("*/activities.yaml") if p.is_file())


def changed_a2_modules(base_ref: str) -> list[str]:
    merge_base = internal_ids._git_output(["merge-base", base_ref, "HEAD"]).strip()
    diff_out = internal_ids._git_output(["-c", "core.quotepath=off", "diff-index", "--name-only", merge_base, "--", "curriculum/l2-uk-en/a2", "curriculum/l2-uk-en/plans/a2"])
    untracked = internal_ids._git_output(["ls-files", "-z", "--others", "--exclude-standard", "--", "curriculum/l2-uk-en/a2", "curriculum/l2-uk-en/plans/a2"]).split("\0")
    slugs: set[str] = set()
    for rel in [*diff_out.splitlines(), *untracked]:
        if m := A2_CHANGED_RE.match(rel.strip()):
            slugs.add(m.group(1) or m.group(2))
    return sorted(slugs)


def _probe_stress_oracle() -> tuple[bool, str | None]:
    try:
        res = verify_stress("студентка")
        return (True, None) if res.get("status") in ("ok", "ambiguous") else (False, f"verify_stress returned status={res.get('status')!r}")
    except (FileNotFoundError, OSError, sqlite3.Error, RuntimeError, ValueError) as exc:
        return False, str(exc)


def run_sweep(
    curriculum_root: Path,
    *,
    modules: Sequence[str] | None = None,
    vesum_db: Path | None = None,
    enable_stress: bool = True,
    require_dictionaries: bool = False,
) -> SweepResult:
    t0 = time.perf_counter()
    all_slugs = discover_a2_modules(curriculum_root)
    if modules is not None:
        selected = sorted(set(modules))
        if missing_slugs := [s for s in selected if s not in all_slugs]:
            raise FileNotFoundError(f"Unknown A2 module slug(s): {', '.join(missing_slugs)}")
    else:
        selected = all_slugs

    a2_dir, plans_dir = curriculum_root / "a2", curriculum_root / "plans" / "a2"
    counts = SweepCounts()
    act_by_type: Counter[str] = Counter()
    items_by_type: Counter[str] = Counter()
    loaded: list[tuple[str, str, Any, str | None, str | None, list[tuple[str, str]]]] = []
    all_tokens: set[str] = set()
    missing_md: list[str] = []
    missing_plans: list[str] = []

    for slug in selected:
        act_raw = (a2_dir / slug / "activities.yaml").read_text(encoding="utf-8")
        act_data = yaml.safe_load(act_raw)
        counts.modules += 1
        counts.activities_files += 1
        for _, _, act in _iter_section_activities(act_data):
            atype = str(act.get("type") or "<missing>")
            act_by_type[atype] += 1
            items_by_type[atype] += count_activity_items(act)

        md_path, plan_path = a2_dir / slug / "module.md", plans_dir / f"{slug}.yaml"
        md_text = md_path.read_text(encoding="utf-8") if md_path.is_file() else None
        if md_text is not None:
            counts.module_md_files += 1
        else:
            missing_md.append(slug)

        plan_raw = plan_path.read_text(encoding="utf-8") if plan_path.is_file() else None
        plan_examples = _extract_plan_examples(yaml.safe_load(plan_raw)) if plan_raw is not None else []
        if plan_raw is not None:
            counts.plan_files += 1
            counts.plan_example_snippets += len(plan_examples)
        else:
            missing_plans.append(slug)

        all_tokens.update(_collect_all_tokens_for_vesum(act_data, md_text, plan_examples))
        loaded.append((slug, act_raw, act_data, md_text, plan_raw, plan_examples))

    counts.activities_by_type = dict(sorted(act_by_type.items()))
    counts.items_by_type = dict(sorted(items_by_type.items()))

    vesum = VesumCache(db_path=vesum_db)
    vesum.preload(all_tokens)
    if require_dictionaries and not vesum.available:
        raise FileNotFoundError(f"VESUM dictionary required but unavailable: {vesum.unavailable_reason}")

    stress_available, stress_reason = _probe_stress_oracle() if enable_stress else (False, "disabled by --no-stress")
    if require_dictionaries and not stress_available:
        raise FileNotFoundError(f"ULIF/stress oracle required but unavailable: {stress_reason}")

    findings: list[Finding] = []
    stress_cache: dict[str, dict[str, Any]] = {}
    for slug, act_raw, act_data, md_text, plan_raw, plan_examples in loaded:
        emit = _Emitter(slug, findings)
        section_acts = _iter_section_activities(act_data)

        _check_existing_activity_validators(act_data, vesum, emit)
        _check_missing_choice_and_structure(section_acts, emit)
        _check_dictionary_contradictions_and_dual_answers(slug, section_acts, md_text, plan_examples, vesum, emit)
        _check_fill_in_substituted_sentences(section_acts, emit)
        _check_duplicate_items(section_acts, emit)
        _check_missing_sibling_stress(section_acts, emit)

        for place, text, unk_kind, standalone in _iter_activity_text_fields(section_acts):
            _scan_unknown_words_in_text(place=place, text=text, vesum=vesum, emit=emit, kind=unk_kind, is_standalone_field=standalone)
            _check_stress_in_text(place=place, text=text, stress_cache=stress_cache, emit=emit, check_oracle=stress_available)
        if md_text is not None:
            _scan_unknown_words_in_text(place="module.md", text=md_text, vesum=vesum, emit=emit)
            _check_stress_in_text(place="module.md", text=md_text, stress_cache=stress_cache, emit=emit, check_oracle=stress_available)
        for field_path, text in plan_examples:
            p_loc = f"plans/a2/{slug}.yaml:{field_path}"
            _scan_unknown_words_in_text(place=p_loc, text=text, vesum=vesum, emit=emit)
            _check_stress_in_text(place=p_loc, text=text, stress_cache=stress_cache, emit=emit, check_oracle=stress_available)

        _check_latin_and_char_defects("activities.yaml", act_raw, emit)
        if md_text is not None:
            _check_latin_and_char_defects("module.md", md_text, emit)
        if plan_raw is not None:
            _check_latin_and_char_defects(f"plans/a2/{slug}.yaml", plan_raw, emit)

    seen_f: set[tuple[str, str, str, str]] = set()
    deduped: list[Finding] = []
    for f in findings:
        key = (f.module, f.kind, f.place, f.reason)
        if key not in seen_f:
            seen_f.add(key)
            deduped.append(f)
    deduped.sort(key=lambda f: (f.module, FINDING_KINDS.index(f.kind) if f.kind in FINDING_KINDS else 99, f.place))

    checked = [
        f"activities.yaml ({counts.activities_files}/{counts.modules} modules, {counts.total_activities} activities, {counts.total_items} items)",
        f"module.md ({counts.module_md_files}/{counts.modules} modules)",
        f"plans/a2/*.yaml examples ({counts.plan_files}/{counts.modules} modules, {counts.plan_example_snippets} snippets; plan_fixes excluded)",
        "existing checks: scripts/audit/checks/activity_validation.py, activity_format_checks.py, scripts/audit/check_lesson_text.py",
        "renderer contracts: ErrorCorrection clickability + error_correction_render_values, FillIn single-blank substitution",
    ]
    if vesum.available:
        checked.append("VESUM dictionary: unknown words, grammatical contradictions (case/number/gender/aspect), dual-valid options")
    if stress_available:
        checked.append("ULIF/verify_stress + check_sentence_stress: stress mark placement and sentence-context shifts")

    not_checked = [
        "semantic truthfulness of true-false statements and factual accuracy of explanations (requires human/LLM language review)",
        "pedagogical naturalness, style, and register of essay-response model answers and free prose",
        "proper names (mid-sentence capitalized tokens absent from VESUM are excluded per AC-02)",
        "deliberate negative examples (error-correction.error, false true-false statements, strikethrough ~~...~~, <!-- bad -->)",
    ]
    if not vesum.available:
        not_checked.append(f"VESUM-dependent checks skipped (VESUM unavailable: {vesum.unavailable_reason})")
    if not stress_available:
        not_checked.append(f"ULIF/dictionary stress verification skipped ({stress_reason})")
    if missing_md:
        not_checked.append(f"missing module.md for {len(missing_md)} module(s): {', '.join(missing_md)}")
    if missing_plans:
        not_checked.append(f"missing plans/a2/*.yaml for {len(missing_plans)} module(s): {', '.join(missing_plans)}")

    return SweepResult(counts, checked, not_checked, deduped, selected, time.perf_counter() - t0, vesum.available, stress_available)


def propose_repair_order(result: SweepResult) -> list[tuple[str, int, int, int]]:
    by_mod: dict[str, list[Finding]] = defaultdict(list)
    for f in result.findings:
        by_mod[f.module].append(f)
    ranked = [
        (slug, sum(KIND_WEIGHTS.get(f.kind, 1) * (2 if f.tier == "certain" else 1) for f in mod_f), sum(1 for f in mod_f if f.tier == "certain"), len(mod_f))
        for slug in result.module_slugs
        if (mod_f := by_mod.get(slug))
    ]
    ranked.sort(key=lambda row: (-row[1], -row[2], -row[3], row[0]))
    return ranked


def render_markdown_report(result: SweepResult, *, findings_file_ref: str | None = None) -> str:
    c = result.counts
    certain_total = sum(1 for f in result.findings if f.tier == "certain")
    lines = [
        "# A2 Exercise & Content Sweep Report (#12272)",
        "",
        f"- **Modules checked:** {c.modules} (`activities.yaml`: {c.activities_files}, `module.md`: {c.module_md_files}, `plans/a2/*.yaml`: {c.plan_files}, plan snippets: {c.plan_example_snippets})",
        f"- **Total activities:** {c.total_activities}",
        f"- **Total items:** {c.total_items}",
        f"- **Total findings:** {len(result.findings)} ({certain_total} certain, {len(result.findings) - certain_total} suspicion)",
        f"- **Elapsed:** {result.elapsed_seconds:.2f}s",
    ]
    if findings_file_ref:
        lines.append(f"- **Full findings list:** `{findings_file_ref}`")

    lines.extend(["", "## Counts by Activity Type", "", "| Activity type | Activities | Items |", "| --- | ---: | ---: |"])
    for atype in sorted(set((c.activities_by_type or {}).keys()) | set((c.items_by_type or {}).keys())):
        lines.append(f"| `{atype}` | {(c.activities_by_type or {}).get(atype, 0)} | {(c.items_by_type or {}).get(atype, 0)} |")
    lines.append(f"| **Total** | **{c.total_activities}** | **{c.total_items}** |")

    lines.extend(["", "## What Was Checked", "", *(f"- {x}" for x in result.checked)])
    lines.extend(["", "## What Was Not Checked", "", *(f"- {x}" for x in result.not_checked)])

    kind_counts = Counter(f.kind for f in result.findings)
    lines.extend(["", "## Findings by Kind", "", "| Kind | Tier | Count |", "| --- | --- | ---: |"])
    lines.extend(f"| `{k}` | {KIND_TIERS.get(k, 'suspicion')} | {kind_counts.get(k, 0)} |" for k in FINDING_KINDS)
    lines.append(f"| **Total** | | **{len(result.findings)}** |")

    matrix: dict[str, Counter[str]] = defaultdict(Counter)
    for f in result.findings:
        matrix[f.module][f.kind] += 1
    lines.extend([
        "", "## Module by Kind Table", "",
        "| Module | " + " | ".join(f"`{k}`" for k in FINDING_KINDS) + " | Total |",
        "| --- | " + " | ".join("---:" for _ in FINDING_KINDS) + " | ---: |",
    ])
    for slug in result.module_slugs:
        mc = matrix.get(slug, Counter())
        lines.append(f"| `{slug}` | " + " | ".join(str(mc.get(k, 0)) for k in FINDING_KINDS) + f" | {sum(mc.values())} |")
    lines.append("| **Total** | " + " | ".join(str(kind_counts.get(k, 0)) for k in FINDING_KINDS) + f" | **{len(result.findings)}** |")

    clean = [s for s in result.module_slugs if not matrix.get(s)]
    lines.extend(["", f"## Clean Modules ({len(clean)}/{len(result.module_slugs)})", "", ", ".join(f"`{s}`" for s in clean) if clean else "None."])

    ranked = propose_repair_order(result)
    lines.extend(["", f"## Proposed Repair Order (Worst First, {len(ranked)} Modules)", ""])
    if ranked:
        lines.extend(["| Priority | Module | Score | Certain | Total | Kinds |", "| ---: | --- | ---: | ---: | ---: | --- |"])
        for idx, (slug, score, certain, total) in enumerate(ranked, 1):
            kinds_str = ", ".join(f"{k}:{matrix[slug][k]}" for k in FINDING_KINDS if matrix[slug].get(k))
            lines.append(f"| {idx} | `{slug}` | {score} | {certain} | {total} | {kinds_str} |")
    else:
        lines.append("No repairs needed.")
    lines.append("")
    return "\n".join(lines)


def write_findings_tsv(findings: Sequence[Finding], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
    writer.writerow(["module", "kind", "tier", "place", "text", "reason", "source"])
    for f in findings:
        writer.writerow([f.module, f.kind, f.tier, f.place, f.text, f.reason, f.source])
    path.write_text(buf.getvalue(), encoding="utf-8")


def write_findings_json(result: SweepResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "counts": {
            "modules": result.counts.modules,
            "activities_files": result.counts.activities_files,
            "module_md_files": result.counts.module_md_files,
            "plan_files": result.counts.plan_files,
            "plan_example_snippets": result.counts.plan_example_snippets,
            "total_activities": result.counts.total_activities,
            "total_items": result.counts.total_items,
            "activities_by_type": result.counts.activities_by_type,
            "items_by_type": result.counts.items_by_type,
        },
        "vesum_available": result.vesum_available,
        "stress_available": result.stress_available,
        "elapsed_seconds": round(result.elapsed_seconds, 3),
        "checked": result.checked,
        "not_checked": result.not_checked,
        "clean_modules": [s for s in result.module_slugs if all(f.module != s for f in result.findings)],
        "repair_order": [{"module": m, "score": sc, "certain": cert, "total": tot} for m, sc, cert, tot in propose_repair_order(result)],
        "findings": [asdict(f) for f in result.findings],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check every activity, lesson text, and plan example in the deployed A2 course.\n"
            "Prints full module/activity/item counts, module-by-kind findings, clean modules, and repair order."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  .venv/bin/python scripts/audit/a2_exercise_sweep.py\n"
            "  .venv/bin/python scripts/audit/a2_exercise_sweep.py --changed-vs-base origin/main --fail-on-certain\n"
            "  .venv/bin/python scripts/audit/a2_exercise_sweep.py --modules a2-bridge genitive-intro\n"
            "Outputs: Markdown report on stdout (or --report-md); optional full list via --findings-tsv / --findings-json.\n"
            "Exit codes: 0 ok, 1 certain findings present (with --fail-on-certain), 2 invalid input or missing source.\n"
            "Related: #12272"
        ),
    )
    parser.add_argument("--curriculum-root", type=Path, default=PROJECT_ROOT / "curriculum" / "l2-uk-en", help="Path to curriculum/l2-uk-en directory (default: repo curriculum/l2-uk-en)")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--modules", nargs="+", metavar="SLUG", help="Only check the named A2 module slug(s)")
    scope.add_argument("--changed-vs-base", metavar="REF", help="CI mode: only check A2 modules changed since merge-base with REF")
    parser.add_argument("--vesum-db", type=Path, default=None, help="Explicit path to VESUM SQLite DB (default: storage topology resolution)")
    parser.add_argument("--no-stress", action="store_true", help="Skip ULIF/dictionary stress verification (reports it under What Was Not Checked)")
    parser.add_argument("--require-dictionaries", action="store_true", help="Exit 2 if VESUM or ULIF/stress oracle is unavailable")
    parser.add_argument("--report-md", type=Path, default=None, help="Write Markdown report to PATH")
    parser.add_argument("--findings-tsv", type=Path, default=None, help="Write full findings TSV to PATH")
    parser.add_argument("--findings-json", type=Path, default=None, help="Write full findings JSON to PATH")
    parser.add_argument("--fail-on-certain", action="store_true", help="Exit 1 when any certain-tier finding is present (useful for CI gates)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        modules: list[str] | None = args.modules
        if args.changed_vs_base:
            modules = changed_a2_modules(args.changed_vs_base)
            if not modules:
                print("No A2 modules changed vs base; 0 modules checked.")
                return 0
        result = run_sweep(
            args.curriculum_root,
            modules=modules,
            vesum_db=args.vesum_db,
            enable_stress=not args.no_stress,
            require_dictionaries=args.require_dictionaries,
        )
    except (FileNotFoundError, OSError, subprocess.SubprocessError, yaml.YAMLError) as exc:
        print(f"a2_exercise_sweep: {exc}", file=sys.stderr)
        return 2

    findings_ref = str(args.findings_tsv or args.findings_json) if (args.findings_tsv or args.findings_json) else None
    report = render_markdown_report(result, findings_file_ref=findings_ref)
    if args.findings_tsv:
        write_findings_tsv(result.findings, args.findings_tsv)
    if args.findings_json:
        write_findings_json(result, args.findings_json)
    if args.report_md:
        args.report_md.parent.mkdir(parents=True, exist_ok=True)
        args.report_md.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)
    return 1 if (args.fail_on_certain and any(f.tier == "certain" for f in result.findings)) else 0


if __name__ == "__main__":
    raise SystemExit(main())
